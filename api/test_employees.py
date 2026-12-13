import tempfile
import unittest

import server
from database import Database


class EmployeeApiTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        server.db = Database(self.directory.name + "/hotel.db")
        server.active_tokens.clear()
        server.db.add_account(1, "admin_test", "test-password", is_admin=True)
        server.db.add_account(2, "guest_test", "test-password")
        self.admin = self.headers("admin_test")
        self.guest = self.headers("guest_test")
        self.client = server.app.test_client()
        self.employee = {"full_name": "Jan Testowy", "position": "Recepcjonista",
                         "email": "jan@example.invalid", "phone": "+48 123 456 789"}

    def headers(self, login):
        response = server.app.test_client().post("/api/user-login", json={
            "acc_login": login, "acc_password": "test-password"
        })
        self.assertEqual(response.status_code, 200)
        return {"Authorization": "Bearer " + response.json["data"]["token"]}

    def create(self):
        response = self.client.post("/api/employees", headers=self.admin, json=self.employee)
        self.assertEqual(response.status_code, 201, response.json)
        return response.json["data"]

    def test_staff_data_requires_admin_for_every_operation(self):
        employee = self.create()
        for headers, status in (({}, 401), (self.guest, 403)):
            self.assertEqual(self.client.get("/api/employees", headers=headers).status_code, status)
            self.assertEqual(self.client.post("/api/employees", headers=headers, json=self.employee).status_code, status)
            self.assertEqual(self.client.patch("/api/employees/" + str(employee["id"]),
                headers=headers, json={"active": False}).status_code, status)
        self.assertTrue(server.db.get_employee(employee["id"])["active"])
        self.assertEqual(len(server.db.get_employees()), 1)

    def test_create_edit_archive_restore_and_persistence(self):
        employee = self.create()
        path = "/api/employees/" + str(employee["id"])
        self.assertTrue(employee["active"])
        self.assertNotIn("password", employee)
        self.assertEqual(len(server.db.get_accounts()), 2)
        edited = self.client.patch(path, headers=self.admin, json={
            "position": "  Kierownik recepcji  ", "phone": ""
        })
        self.assertEqual(edited.status_code, 200)
        self.assertEqual(edited.json["data"]["position"], "Kierownik recepcji")
        self.assertEqual(edited.json["data"]["full_name"], "Jan Testowy")
        self.assertEqual(edited.json["data"]["phone"], "")
        self.assertEqual(self.client.patch(path, headers=self.admin, json={"active": False}).status_code, 200)
        self.assertEqual(self.client.get("/api/employees", headers=self.admin).json["data"], [])
        archived = self.client.get("/api/employees?include_inactive=true", headers=self.admin).json["data"]
        self.assertEqual(len(archived), 1)
        self.assertFalse(archived[0]["active"])
        self.assertEqual(self.client.patch(path, headers=self.admin, json={"active": True}).status_code, 200)
        reopened = Database(server.db.path)
        self.assertTrue(reopened.get_employee(employee["id"])["active"])
        self.assertEqual(len(reopened.get_employees()), 1)

    def test_invalid_payloads_and_missing_employee(self):
        for payload in ({}, [], {"full_name": "A", "position": "B"},
                        {**self.employee, "email": "invalid"}, {**self.employee, "phone": "letters"},
                        {**self.employee, "full_name": None}, {**self.employee, "position": "x" * 101},
                        {**self.employee, "is_admin": True}):
            self.assertEqual(self.client.post("/api/employees", headers=self.admin, json=payload).status_code, 400)
        employee = self.create()
        path = "/api/employees/" + str(employee["id"])
        for payload in ({}, [], {"active": "false"}, {"id": 999}, {"active": 0}):
            self.assertEqual(self.client.patch(path, headers=self.admin, json=payload).status_code, 400)
        self.assertEqual(self.client.patch("/api/employees/9999", headers=self.admin,
                                         json={"active": False}).status_code, 404)

    def test_employee_creation_does_not_change_rooms_reservations_or_accounts(self):
        server.db.add_room(100, 4050)
        server.db.add_reservation(100, "Test Guest", "2026-12-20T14:00:00", "2026-12-21T11:00:00")
        self.create()
        Database(server.db.path)
        self.assertEqual(server.db.get_room(100).price_per_night, 4050)
        self.assertEqual(len(server.db.find_reservation()), 1)
        self.assertEqual(len(server.db.get_accounts()), 2)

    def test_registration_cannot_grant_admin_or_replace_existing_account(self):
        payload = {"id": 3, "acc_login": "new_admin", "acc_password": "new-password", "is_admin": True}
        self.assertEqual(self.client.post("/api/user-create", json=payload).status_code, 401)
        self.assertEqual(self.client.post("/api/user-create", headers=self.guest, json=payload).status_code, 403)
        self.assertEqual(self.client.post("/api/user-create", headers=self.admin, json=payload).status_code, 201)
        for duplicate in (
            {"id": 1, "acc_login": "replacement"},
            {"id": 4, "acc_login": "admin_test"},
        ):
            self.assertEqual(self.client.post("/api/user-create", json={
                **duplicate, "acc_password": "new-password"
            }).status_code, 409)
        self.assertTrue(server.db.authentification("admin_test", "test-password").is_admin)
        self.assertEqual(self.client.post("/api/user-create", json={
            "id": 5, "acc_login": "new_guest", "acc_password": "guest-password"
        }).status_code, 201)
        self.assertFalse(server.db.authentification("new_guest", "guest-password").is_admin)


if __name__ == "__main__":
    unittest.main()

import importlib
import tempfile
import unittest
from unittest.mock import patch

from api.app import create_app
from api.database import Database


class HotelApiTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.db = Database(self.directory.name + "/test.db")
        self.app = create_app(self.db)
        self.db.add_room(100, 4050)
        self.db.add_account(1, "guest_test", "test-password")
        self.db.add_account(2, "admin_test", "test-password", is_admin=True)
        self.client = self.app.test_client()

    def login(self, name):
        response = self.client.post("/api/user-login", json={
            "acc_login": name, "acc_password": "test-password"
        })
        self.assertEqual(response.status_code, 200)
        return response.json["data"]

    def test_room_prices_and_reservation_dates(self):
        self.assertEqual(self.client.get("/api/rooms").json["data"], [
            {"room_number": 100, "price_per_night": 40.5}
        ])
        payload = {"room_number": 100, "guest_name": "Test Guest",
                   "check_in": "2026-12-20T14:00:00", "check_out": "2026-12-22T11:00:00"}
        response = self.client.post("/api/reservation-create", json=payload)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json["data"]["price_per_night"], 40.5)
        self.assertEqual(self.client.post("/api/reservation-create", json=payload).status_code, 409)
        self.assertEqual(self.client.post("/api/reservation-create", json={
            **payload, "check_in": "2026-12-22T14:00:00", "check_out": "2026-12-23T11:00:00"
        }).status_code, 201)
        for invalid in (
            {"room_number": 999}, {"guest_name": "   "},
            {"check_out": "2026-12-19T11:00:00"}, {"check_in": "invalid"},
        ):
            expected = 404 if "room_number" in invalid else 400
            self.assertEqual(self.client.post("/api/reservation-create", json={
                **payload, **invalid
            }).status_code, expected)

    def test_app_module_import_does_not_initialize_the_default_database(self):
        from api.database import Database

        with patch.object(Database, "connect", side_effect=AssertionError("database initialized")):
            importlib.reload(importlib.import_module("api.app"))

    def test_reservation_management_requires_admin_but_booking_is_public(self):
        payload = {
            "room_number": 100,
            "guest_name": "Test Guest",
            "check_in": "2026-12-20T14:00:00",
            "check_out": "2026-12-21T11:00:00",
        }
        created = self.client.post("/api/reservation-create", json=payload)
        self.assertEqual(created.status_code, 201)

        self.assertEqual(self.client.get("/api/reservations").status_code, 401)
        self.assertEqual(self.client.post("/api/reservation-destroy", json={
            "id": created.json["data"]["id"]
        }).status_code, 401)

        guest = self.login("guest_test")
        guest_headers = {"Authorization": "Bearer " + guest["token"]}
        self.assertEqual(self.client.get("/api/reservations", headers=guest_headers).status_code, 403)
        self.assertEqual(self.client.post("/api/reservation-destroy", headers=guest_headers, json={
            "id": created.json["data"]["id"]
        }).status_code, 403)

        admin = self.login("admin_test")
        admin_headers = {"Authorization": "Bearer " + admin["token"]}
        self.assertEqual(self.client.get("/api/reservations", headers=admin_headers).status_code, 200)
        self.assertEqual(self.client.post("/api/reservation-destroy", headers=admin_headers, json={
            "id": created.json["data"]["id"]
        }).status_code, 200)

    def test_session_roles_and_logout(self):
        for name, admin in (("guest_test", False), ("admin_test", True)):
            user = self.login(name)
            self.assertEqual(user["is_admin"], admin)
            self.assertNotIn("password", user)
            headers = {"Authorization": "Bearer " + user["token"]}
            session = self.client.get("/api/session", headers=headers)
            self.assertEqual(session.status_code, 200)
            self.assertEqual(session.json["data"]["is_admin"], admin)
            create = self.client.post("/api/room-create", headers=headers, json={
                "room_number": 200, "price_per_night": 100
            })
            self.assertEqual(create.status_code, 201 if admin else 403)
            self.assertEqual(self.client.post("/api/user-logout", headers=headers).status_code, 200)
            self.assertEqual(self.client.get("/api/session", headers=headers).status_code, 401)

    def test_invalid_integer_and_admin_flag_inputs_are_rejected(self):
        admin = self.login("admin_test")
        headers = {"Authorization": "Bearer " + admin["token"]}

        for invalid_number in (True, 3.8, 3.0, "3.8", "2 OR 1=1", 2**63):
            response = self.client.post("/api/room-create", headers=headers, json={
                "room_number": invalid_number,
                "price_per_night": 100,
            })
            self.assertEqual(response.status_code, 400, invalid_number)

        valid_string_number = self.client.post("/api/room-create", headers=headers, json={
            "room_number": "201",
            "price_per_night": 100,
        })
        self.assertEqual(valid_string_number.status_code, 201)

        invalid_flag = self.client.post("/api/user-create", json={
            "id": 3,
            "acc_login": "invalid_admin_flag",
            "acc_password": "test-password",
            "is_admin": "sometimes",
        })
        self.assertEqual(invalid_flag.status_code, 400)

    def test_timezone_offsets_are_normalized_before_booking_checks(self):
        payload = {
            "room_number": 100,
            "guest_name": "Offset Guest",
            "check_in": "2026-12-20T14:00:00+02:00",
            "check_out": "2026-12-21T11:00:00+02:00",
        }
        self.assertEqual(self.client.post("/api/reservation-create", json=payload).status_code, 201)

        same_instant = {
            **payload,
            "guest_name": "Second Guest",
            "check_in": "2026-12-20T12:00:00+00:00",
            "check_out": "2026-12-21T09:00:00+00:00",
        }
        self.assertEqual(self.client.post("/api/reservation-create", json=same_instant).status_code, 409)

    def test_invalid_credentials_and_tokens(self):
        self.assertEqual(self.client.post("/api/user-login", json={
            "acc_login": "guest_test", "acc_password": "wrong"
        }).status_code, 401)
        self.assertEqual(self.client.get("/api/session").status_code, 401)
        self.assertEqual(self.client.get("/api/session", headers={
            "Authorization": "Bearer invalid"
        }).status_code, 401)


if __name__ == "__main__":
    unittest.main()

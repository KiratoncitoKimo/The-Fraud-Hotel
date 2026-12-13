import tempfile
import unittest

import server
from database import Database


class HotelApiTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        server.db = Database(self.directory.name + "/test.db")
        server.active_tokens.clear()
        server.db.add_room(100, 4050)
        server.db.add_account(1, "guest_test", "test-password")
        server.db.add_account(2, "admin_test", "test-password", is_admin=True)
        self.client = server.app.test_client()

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

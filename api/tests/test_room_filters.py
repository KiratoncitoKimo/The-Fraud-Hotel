import tempfile
import unittest

from api.app import create_app
from api.database import Database


class RoomFilterTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.db = Database(self.directory.name + "/hotel.db")
        self.app = create_app(self.db)
        for number, price in ((100, 4050), (101, 10000), (102, 0), (103, 4051)):
            self.db.add_room(number, price)
        self.db.add_reservation(100, "Test Guest", "2026-12-20T14:00:00", "2026-12-22T11:00:00")
        self.client = self.app.test_client()

    def numbers(self, **query):
        response = self.client.get("/api/rooms", query_string=query)
        self.assertEqual(response.status_code, 200, response.json)
        return [room["room_number"] for room in response.json["data"]]

    def test_default_and_inclusive_price_boundaries(self):
        self.assertEqual(self.numbers(), [100, 101, 102, 103])
        self.assertEqual(self.numbers(price_min="40.50", price_max="40.50"), [100])
        self.assertEqual(self.numbers(price_min="40.51"), [101, 103])
        self.assertEqual(self.numbers(price_max="0"), [102])
        self.assertEqual(self.numbers(price_min="200"), [])

    def test_overlapping_stays_excluded_and_adjacent_allowed(self):
        self.assertEqual(self.numbers(check_in="2026-12-21T14:00:00", check_out="2026-12-23T11:00:00"), [101, 102, 103])
        self.assertEqual(self.numbers(check_in="2026-12-22T11:00:00", check_out="2026-12-23T11:00:00"), [100, 101, 102, 103])
        self.assertEqual(self.numbers(check_in="2026-12-19T14:00:00", check_out="2026-12-20T14:00:00"), [100, 101, 102, 103])
        self.assertEqual(self.numbers(check_in="2026-12-19T14:00:00", check_out="2026-12-23T11:00:00"), [101, 102, 103])

    def test_combined_filters_and_refresh_after_booking(self):
        query = {"price_min": "40", "price_max": "50",
                 "check_in": "2026-12-21T14:00:00", "check_out": "2026-12-23T11:00:00"}
        self.assertEqual(self.numbers(**query), [103])
        response = self.client.post("/api/reservation-create", json={
            "room_number": 103, "guest_name": "Another Test Guest",
            "check_in": query["check_in"], "check_out": query["check_out"]
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.numbers(**query), [])

    def test_invalid_prices_return_400(self):
        for query in (
            {"price_min": "-1"}, {"price_max": "NaN"}, {"price_min": "Infinity"},
            {"price_min": "0.001"}, {"price_min": "1e100"},
            {"price_min": "100", "price_max": "20"}, {"price_max": "0 OR 1=1"},
        ):
            self.assertEqual(self.client.get("/api/rooms", query_string=query).status_code, 400, query)
        self.assertEqual(self.numbers(), [100, 101, 102, 103])

    def test_invalid_or_incomplete_dates_return_400(self):
        for query in (
            {"check_in": "2026-12-21"}, {"check_out": "2026-12-22"},
            {"check_in": "", "check_out": ""}, {"check_in": "invalid", "check_out": "2026-12-22"},
            {"check_in": "2026-12-22", "check_out": "2026-12-22"},
            {"check_in": "2026-12-23", "check_out": "2026-12-22"},
        ):
            self.assertEqual(self.client.get("/api/rooms", query_string=query).status_code, 400, query)


if __name__ == "__main__":
    unittest.main()

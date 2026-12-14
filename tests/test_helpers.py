import unittest

from hotel_receptionist import (
    extract_records,
    parse_deadline_minutes,
    parse_room_numbers,
)


class ExtractRecordsTests(unittest.TestCase):
    def test_extracts_direct_list(self):
        self.assertEqual(extract_records([{"id": 1}, "ignored"]), [{"id": 1}])

    def test_extracts_nested_data(self):
        self.assertEqual(
            extract_records({"data": {"bookings": [{"id": "B-1"}]}}),
            [{"id": "B-1"}],
        )

    def test_invalid_shape_returns_empty_list(self):
        self.assertEqual(extract_records(None), [])


class RoomNumberTests(unittest.TestCase):
    def test_extracts_explicit_room_numbers(self):
        self.assertEqual(
            parse_room_numbers("Water leak in room 201; check room 301."),
            {201, 301},
        )

    def test_does_not_treat_arbitrary_numbers_as_rooms(self):
        self.assertEqual(parse_room_numbers("Evacuate by 17:03, booking 12345."), set())


class DeadlineTests(unittest.TestCase):
    def test_midnight_is_valid_zero(self):
        self.assertEqual(parse_deadline_minutes("00:00"), 0)

    def test_regular_time(self):
        self.assertEqual(parse_deadline_minutes("17:03"), 1023)

    def test_invalid_time(self):
        self.assertIsNone(parse_deadline_minutes("25:70"))


if __name__ == "__main__":
    unittest.main()

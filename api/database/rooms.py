from contextlib import closing

from api.structures import Room, RoomReservation


class RoomOperations:
	def add_room(self, room_number: int, price_per_night: int) -> Room:
		with closing(self._get_connection()) as conn, conn:
			conn.execute(
				"INSERT INTO rooms (room_number, price_per_night) VALUES (?, ?)",
				(room_number, price_per_night),
			)
		return Room(room_number, price_per_night)

	def set_room_price(self, room_number: int, price_per_night: int) -> bool:
		with closing(self._get_connection()) as conn, conn:
			cursor = conn.execute(
				"UPDATE rooms SET price_per_night = ? WHERE room_number = ?",
				(price_per_night, room_number),
			)
			return cursor.rowcount > 0

	def get_room(self, room_number: int) -> Room | None:
		with closing(self._get_connection()) as conn:
			row = conn.execute(
				"SELECT room_number, price_per_night FROM rooms WHERE room_number = ?",
				(room_number,),
			).fetchone()
			if row is None:
				return None
			return Room(row["room_number"], row["price_per_night"])

	def get_rooms(self, price_min=None, price_max=None, check_in=None, check_out=None) -> list[Room]:
		query = "SELECT room_number, price_per_night FROM rooms WHERE 1=1"
		params = []
		if price_min is not None:
			query += " AND price_per_night >= ?"
			params.append(price_min)
		if price_max is not None:
			query += " AND price_per_night <= ?"
			params.append(price_max)
		if check_in is not None and check_out is not None:
			query += """ AND NOT EXISTS (
				SELECT 1 FROM reservations r WHERE r.room_number = rooms.room_number
				AND r.check_in < ? AND r.check_out > ?
			)"""
			params.extend((check_out, check_in))
		query += " ORDER BY room_number"

		with closing(self._get_connection()) as conn:
			rows = conn.execute(query, params).fetchall()
		return [Room(row["room_number"], row["price_per_night"]) for row in rows]

	def get_available_rooms(self, check_in: str, check_out: str) -> list[Room]:
		with closing(self._get_connection()) as conn:
			rows = conn.execute(
				"""
				SELECT rm.room_number, rm.price_per_night
				FROM rooms rm
				WHERE NOT EXISTS (
					SELECT 1 FROM reservations r
					WHERE r.room_number = rm.room_number
					  AND r.check_in < ?
					  AND r.check_out > ?
				)
				ORDER BY rm.room_number
				""",
				(check_out, check_in),
			).fetchall()
		return [Room(row["room_number"], row["price_per_night"]) for row in rows]

	@staticmethod
	def _reservation_dict(row, price_per_night: int | None) -> dict | None:
		if row is None:
			return None
		return RoomReservation(
			id=row["id"],
			room_number=row["room_number"],
			guest_name=row["guest_name"],
			check_in=row["check_in"],
			check_out=row["check_out"],
			price_per_night=price_per_night,
		).to_dict()

	def get_room_status(self, room_number: int, now_iso: str) -> dict | None:
		room = self.get_room(room_number)
		if room is None:
			return None

		with closing(self._get_connection()) as conn:
			current_row = conn.execute(
				"""
				SELECT id, room_number, guest_name, check_in, check_out
				FROM reservations
				WHERE room_number = ? AND check_in <= ? AND check_out > ?
				ORDER BY check_in ASC
				LIMIT 1
				""",
				(room_number, now_iso, now_iso),
			).fetchone()
			upcoming_rows = conn.execute(
				"""
				SELECT id, room_number, guest_name, check_in, check_out
				FROM reservations
				WHERE room_number = ? AND check_out > ?
				ORDER BY check_in ASC, id ASC
				""",
				(room_number, now_iso),
			).fetchall()
			next_row = conn.execute(
				"""
				SELECT id, room_number, guest_name, check_in, check_out
				FROM reservations
				WHERE room_number = ? AND check_in > ?
				ORDER BY check_in ASC, id ASC
				LIMIT 1
				""",
				(room_number, now_iso),
			).fetchone()

		current_reservation = self._reservation_dict(current_row, room.price_per_night)
		next_reservation = self._reservation_dict(next_row, room.price_per_night)
		upcoming_reservations = [
			self._reservation_dict(row, room.price_per_night) for row in upcoming_rows
		]
		is_occupied = current_reservation is not None

		return {
			"room_number": room.room_number,
			"price_per_night": room.price_per_night / 100,
			"is_occupied": is_occupied,
			"status": "occupied" if is_occupied else "available",
			"occupied_until": current_reservation["check_out"] if current_reservation else None,
			"free_until": (
				next_reservation["check_in"]
				if not is_occupied and next_reservation
				else None
			),
			"current_reservation": current_reservation,
			"next_reservation": next_reservation,
			"upcoming_reservations": upcoming_reservations,
		}

	def has_reservations(self, room_number: int) -> bool:
		with closing(self._get_connection()) as conn:
			row = conn.execute(
				"SELECT 1 FROM reservations WHERE room_number = ? LIMIT 1",
				(room_number,),
			).fetchone()
		return row is not None

	def delete_room(self, room_number: int) -> bool:
		with closing(self._get_connection()) as conn, conn:
			cursor = conn.execute("DELETE FROM rooms WHERE room_number = ?", (room_number,))
		return cursor.rowcount > 0

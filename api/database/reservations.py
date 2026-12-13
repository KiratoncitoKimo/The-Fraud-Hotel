from contextlib import closing

from api.structures import RoomReservation


class ReservationOperations:
	def is_room_available(self, room_number: int, check_in: str, check_out: str) -> bool:
		with closing(self._get_connection()) as conn:
			row = conn.execute(
				"""
				SELECT 1 FROM reservations
				WHERE room_number = ? AND check_in < ? AND check_out > ?
				LIMIT 1
				""",
				(room_number, check_out, check_in),
			).fetchone()
		return row is None

	def add_reservation(
		self, room_number: int, guest_name: str, check_in: str, check_out: str
	) -> RoomReservation:
		with closing(self._get_connection()) as conn, conn:
			cursor = conn.execute(
				"""
				INSERT INTO reservations (room_number, guest_name, check_in, check_out)
				VALUES (?, ?, ?, ?)
				""",
				(room_number, guest_name, check_in, check_out),
			)
			reservation_id = cursor.lastrowid
		return RoomReservation(
			room_number=room_number,
			guest_name=guest_name,
			check_in=check_in,
			check_out=check_out,
			id=reservation_id,
		)

	def delete_reservation(
		self, reservation_id: int | None = None, room_number: int | None = None
	) -> bool:
		if reservation_id is None and room_number is None:
			return False

		with closing(self._get_connection()) as conn, conn:
			if reservation_id is not None:
				cursor = conn.execute(
					"DELETE FROM reservations WHERE id = ?", (reservation_id,)
				)
			else:
				cursor = conn.execute(
					"DELETE FROM reservations WHERE room_number = ?", (room_number,)
				)
		return cursor.rowcount > 0

	def find_reservation(
		self, room_number: int | None = None, guest_name: str = ""
	) -> list[RoomReservation]:
		query = """
			SELECT r.id, r.room_number, r.guest_name, r.check_in, r.check_out,
				   rm.price_per_night
			FROM reservations r
			LEFT JOIN rooms rm ON rm.room_number = r.room_number
			WHERE 1=1
		"""
		params = []
		if room_number is not None:
			query += " AND r.room_number = ?"
			params.append(room_number)
		if guest_name:
			query += " AND r.guest_name LIKE ?"
			params.append(f"%{guest_name}%")
		query += " ORDER BY r.check_in ASC, r.id ASC"

		with closing(self._get_connection()) as conn:
			rows = conn.execute(query, params).fetchall()
		return [
			RoomReservation(
				id=row["id"],
				room_number=row["room_number"],
				guest_name=row["guest_name"],
				check_in=row["check_in"],
				check_out=row["check_out"],
				price_per_night=row["price_per_night"],
			)
			for row in rows
		]

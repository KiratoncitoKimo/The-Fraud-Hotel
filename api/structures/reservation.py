class RoomReservation:
	def __init__(
		self,
		room_number: int,
		guest_name: str,
		check_in: str,
		check_out: str,
		id: int | None = None,
		price_per_night: int | None = None,
	):
		self.id = id
		self.room_number = room_number
		self.guest_name = guest_name
		self.check_in = check_in
		self.check_out = check_out
		self.price_per_night = price_per_night

	def to_dict(self):
		data = {
			"id": self.id,
			"room_number": self.room_number,
			"guest_name": self.guest_name,
			"check_in": self.check_in,
			"check_out": self.check_out,
		}
		if self.price_per_night is not None:
			data["price_per_night"] = self.price_per_night / 100
		return data

	def __repr__(self):
		return (
			f"RoomReservation(id={self.id}, number={self.room_number}, "
			f"guest='{self.guest_name}', check_in='{self.check_in}', check_out='{self.check_out}')"
		)

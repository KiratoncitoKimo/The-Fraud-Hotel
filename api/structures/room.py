class Room:
	def __init__(self, room_number: int, price_per_night: int):
		self.room_number = room_number
		self.price_per_night = price_per_night

	def to_dict(self):
		return {
			"room_number": self.room_number,
			"price_per_night": self.price_per_night / 100,
		}

	def __repr__(self):
		return f"Room(number={self.room_number}, price={self.price_per_night / 100:.2f} PLN)"

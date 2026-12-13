import os
from pathlib import Path


class Config:
	DATABASE_PATH = os.environ.get(
		"HOTEL_DATABASE_PATH",
		str(Path(__file__).with_name("database.db")),
	)
	PORT = int(os.environ.get("PORT", "5001"))
	DEBUG = True

import sqlite3
from contextlib import closing

from api.database.accounts import AccountOperations
from api.database.employees import EmployeeOperations
from api.database.reservations import ReservationOperations
from api.database.rooms import RoomOperations


class Database(
	RoomOperations,
	ReservationOperations,
	EmployeeOperations,
	AccountOperations,
):
	def __init__(self, path: str = "database.db"):
		self.path = path
		self._init_db()

	def _get_connection(self):
		conn = sqlite3.connect(self.path)
		conn.row_factory = sqlite3.Row
		conn.execute("PRAGMA foreign_keys = ON")
		return conn

	def _init_db(self):
		with closing(self._get_connection()) as conn, conn:
			conn.execute(
				"""
				CREATE TABLE IF NOT EXISTS rooms (
					room_number INTEGER PRIMARY KEY,
					price_per_night INTEGER NOT NULL CHECK (price_per_night >= 0)
				)
				"""
			)
			conn.execute(
				"""
				CREATE TABLE IF NOT EXISTS reservations (
					id INTEGER PRIMARY KEY AUTOINCREMENT,
					room_number INTEGER NOT NULL,
					guest_name TEXT NOT NULL,
					check_in TEXT NOT NULL,
					check_out TEXT NOT NULL,
					FOREIGN KEY (room_number) REFERENCES rooms(room_number) ON DELETE RESTRICT
				)
				"""
			)
			conn.execute(
				"""
				CREATE TABLE IF NOT EXISTS users (
					id INTEGER PRIMARY KEY,
					login TEXT NOT NULL UNIQUE,
					password TEXT NOT NULL,
					is_admin INTEGER NOT NULL DEFAULT 0
				)
				"""
			)
			conn.execute(
				"CREATE UNIQUE INDEX IF NOT EXISTS users_login_unique ON users(login)"
			)
			conn.execute(
				"""
				CREATE TABLE IF NOT EXISTS employees (
					id INTEGER PRIMARY KEY AUTOINCREMENT,
					full_name TEXT NOT NULL,
					position TEXT NOT NULL,
					email TEXT NOT NULL DEFAULT '',
					phone TEXT NOT NULL DEFAULT '',
					active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1))
				)
				"""
			)

	@classmethod
	def connect(cls, path: str = "database.db"):
		return cls(path)

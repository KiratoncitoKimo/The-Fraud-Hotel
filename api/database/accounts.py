import hashlib
from contextlib import closing

from api.structures import Account


class AccountOperations:
	def add_account(self, id: int, acc_login: str, acc_password: str, is_admin: bool = False):
		with closing(self._get_connection()) as conn, conn:
			conn.execute("BEGIN IMMEDIATE")
			existing = conn.execute(
				"SELECT 1 FROM users WHERE id = ? OR login = ?",
				(id, acc_login),
			).fetchone()
			if existing:
				raise ValueError("Account id or login already exists")

			password_hash = hashlib.md5(acc_password.encode()).hexdigest()
			conn.execute(
				"INSERT INTO users (id, login, password, is_admin) VALUES (?, ?, ?, ?)",
				(id, acc_login, password_hash, int(bool(is_admin))),
			)
		return Account(id, acc_login, acc_password, is_admin=bool(is_admin))

	def delete_account(self, id: int) -> bool:
		with closing(self._get_connection()) as conn, conn:
			cursor = conn.execute("DELETE FROM users WHERE id = ?", (id,))
		return cursor.rowcount > 0

	def get_accounts(self) -> list[Account]:
		with closing(self._get_connection()) as conn:
			rows = conn.execute("SELECT id, login, is_admin FROM users").fetchall()
		return [
			Account(
				id=row["id"],
				login=row["login"],
				password="",
				is_admin=bool(row["is_admin"]),
			)
			for row in rows
		]

	def authentification(self, acc_login: str, acc_password: str) -> Account | None:
		hashed_password = hashlib.md5(acc_password.encode()).hexdigest()
		with closing(self._get_connection()) as conn:
			row = conn.execute(
				"SELECT id, login, password, is_admin FROM users WHERE login = ? AND password = ?",
				(acc_login, hashed_password),
			).fetchone()
		if row is None:
			return None

		return Account(
			id=row["id"],
			login=row["login"],
			password=row["password"],
			is_admin=bool(row["is_admin"]),
		)

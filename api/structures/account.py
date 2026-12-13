class Account:
	def __init__(self, id: int, login: str, password: str, is_admin: bool = False):
		self.id = id
		self.login = login
		self.password = password
		self.is_admin = bool(is_admin)

	def to_dict(self):
		return {"id": self.id, "login": self.login, "is_admin": self.is_admin}

	def __repr__(self):
		return f"Account(id={self.id}, login='{self.login}', is_admin={self.is_admin})"

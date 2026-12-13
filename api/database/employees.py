from contextlib import closing


class EmployeeOperations:
	@staticmethod
	def _employee_dict(row):
		if row is None:
			return None
		employee = dict(row)
		employee["active"] = bool(employee["active"])
		return employee

	def get_employees(self, include_inactive=False):
		query = "SELECT * FROM employees"
		if not include_inactive:
			query += " WHERE active = 1"
		query += " ORDER BY full_name COLLATE NOCASE, id"
		with closing(self._get_connection()) as conn:
			rows = conn.execute(query).fetchall()
		return [self._employee_dict(row) for row in rows]

	def get_employee(self, employee_id):
		with closing(self._get_connection()) as conn:
			row = conn.execute(
				"SELECT * FROM employees WHERE id = ?", (employee_id,)
			).fetchone()
		return self._employee_dict(row)

	def add_employee(self, full_name, position, email="", phone=""):
		with closing(self._get_connection()) as conn, conn:
			cursor = conn.execute(
				"INSERT INTO employees (full_name, position, email, phone) VALUES (?, ?, ?, ?)",
				(full_name, position, email, phone),
			)
			employee_id = cursor.lastrowid
		return self.get_employee(employee_id)

	def update_employee(self, employee_id, full_name, position, email, phone, active):
		with closing(self._get_connection()) as conn, conn:
			conn.execute(
				"""
				UPDATE employees
				SET full_name = ?, position = ?, email = ?, phone = ?, active = ?
				WHERE id = ?
				""",
				(full_name, position, email, phone, int(active), employee_id),
			)
		return self.get_employee(employee_id)

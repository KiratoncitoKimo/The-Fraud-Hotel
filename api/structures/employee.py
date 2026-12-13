from typing import TypedDict


class Employee(TypedDict):
	id: int
	full_name: str
	position: str
	email: str
	phone: str
	active: bool

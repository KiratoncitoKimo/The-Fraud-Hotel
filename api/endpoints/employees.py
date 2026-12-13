import re

from flask import Blueprint, current_app, jsonify, request

from api.auth import require_admin

employees = Blueprint("employees", __name__)


def validate_employee(data, current=None):
	if not isinstance(data, dict) or not data:
		return None, "Provide employee data."

	allowed_fields = {"full_name", "position", "email", "phone"}
	if current is not None:
		allowed_fields.add("active")
	if set(data) - allowed_fields:
		return None, "Unknown employee fields."

	values = {**(current or {}), **data}
	for field, limit in (("full_name", 120), ("position", 100), ("email", 254), ("phone", 40)):
		value = values.get(field, "")
		if not isinstance(value, str) or len(value.strip()) > limit:
			return None, "Invalid value for field: " + field
		values[field] = value.strip()

	if len(values["full_name"]) < 2 or len(values["position"]) < 2:
		return None, "Enter a full name and position of at least 2 characters."
	if values["email"] and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", values["email"]):
		return None, "Enter a valid email address."
	if values["phone"] and not re.fullmatch(r"[+()0-9 .-]{3,40}", values["phone"]):
		return None, "Enter a valid phone number."
	if "active" in values and not isinstance(values["active"], bool):
		return None, "The active status must be a boolean value."
	return values, None


@employees.route("/api/employees", methods=["GET", "POST"])
def employees_endpoint():
	_, auth_error = require_admin()
	if auth_error:
		return auth_error

	database = current_app.config["DATABASE"]
	if request.method == "GET":
		include_inactive = request.args.get("include_inactive", "false").lower() == "true"
		return jsonify({
			"status": "success",
			"data": database.get_employees(include_inactive),
		}), 200

	values, error = validate_employee(request.get_json(silent=True))
	if error:
		return jsonify({"status": "failure", "message": error}), 400
	employee = database.add_employee(
		values["full_name"], values["position"], values["email"], values["phone"]
	)
	return jsonify({"status": "success", "data": employee}), 201


@employees.patch("/api/employees/<int:employee_id>")
def update_employee_endpoint(employee_id):
	_, auth_error = require_admin()
	if auth_error:
		return auth_error

	database = current_app.config["DATABASE"]
	current = database.get_employee(employee_id)
	if current is None:
		return jsonify({"status": "failure", "message": "Employee not found."}), 404

	values, error = validate_employee(request.get_json(silent=True), current)
	if error:
		return jsonify({"status": "failure", "message": error}), 400

	employee = database.update_employee(
		employee_id,
		values["full_name"],
		values["position"],
		values["email"],
		values["phone"],
		values["active"],
	)
	return jsonify({"status": "success", "data": employee}), 200

import secrets
import re

from flask import Blueprint, current_app, jsonify, request

from api.auth import get_session_from_request, get_token_from_request, require_admin
from api.validation import parse_bool, parse_integer

accounts = Blueprint("accounts", __name__)

MAX_LOGIN_LENGTH = 20
MIN_LOGIN_LENGTH = 5
MAX_PASSWORD_LENGTH = 16
MIN_PASSWORD_LENGTH = 7
SPECIAL_CHAR_PATTERN = re.compile(r"[!@#$%^&*(),.?\":{}|<>]")

def validate_login_password(login, password):
	if(len(login) < MIN_LOGIN_LENGTH or len(login) > MAX_LOGIN_LENGTH):
		return f"Login must be between {MIN_LOGIN_LENGTH} and {MAX_LOGIN_LENGTH} in length"
	if(len(password) < MIN_PASSWORD_LENGTH or len(password) > MAX_PASSWORD_LENGTH):
		return f"Password must be between {MIN_PASSWORD_LENGTH} and {MAX_PASSWORD_LENGTH} in length"
	if (SPECIAL_CHAR_PATTERN.search(login)):
		return "Login cannot contain special characters"
	digits = sum(ch.isdigit() for ch in password)
	if(digits < 2):
		return "Password must contain at least 2 digits"
	if(not any(ch.isupper() for ch in password)):
		return "Password must contain at least one uppercase letter"
	if (not SPECIAL_CHAR_PATTERN.search(password)):
		return "Password must contain at least one special character"
	return None
	

@accounts.post("/api/user-create")
def add_account_endpoint():
	data = request.get_json(silent=True)
	required_fields = ("id", "acc_login", "acc_password")
	if not data or any(field not in data for field in required_fields):
		return jsonify({"status": "failure", "message": "Missing id, login or password"}), 400

	account_id = parse_integer(data["id"])
	if account_id is None:
		return jsonify({"status": "failure", "message": "id must be an integer"}), 400

	login = str(data["acc_login"]).strip()
	if not login:
		return jsonify({"status": "failure", "message": "login cannot be empty"}), 400
	password = str(data["acc_password"]).strip()
	if not password:
		return jsonify({"status": "failure", "message": "password cannot be empty"}), 400

	validation_error = validate_login_password(login, password)
	if validation_error:
		return jsonify({"status": "failure", "message": validation_error}), 400

	if "is_admin" in data:
		is_admin = parse_bool(data["is_admin"])
		if is_admin is None:
			return jsonify({"status": "failure", "message": "is_admin must be a boolean value"}), 400
	else:
		is_admin = False

	if is_admin:
		_, auth_error = require_admin()
		if auth_error:
			return auth_error

	try:
		current_app.config["DATABASE"].add_account(
			account_id, login, password, is_admin=is_admin
		)
	except ValueError:
		return jsonify({"status": "failure", "message": "Account id or login already exists"}), 409
	return jsonify({
		"status": "success",
		"message": f"Added account for {login}, id: {account_id} (admin = {is_admin})",
	}), 201


@accounts.post("/api/user-destroy")
def delete_account_endpoint():
	_, auth_error = require_admin()
	if auth_error:
		return auth_error

	data = request.get_json(silent=True)
	if not data or "id" not in data:
		return jsonify({"status": "failure", "message": "Missing id"}), 400

	account_id = parse_integer(data["id"])
	if account_id is None:
		return jsonify({"status": "failure", "message": "id must be an integer"}), 400

	if not current_app.config["DATABASE"].delete_account(account_id):
		return jsonify({
			"status": "failure",
			"message": f"Account with id {account_id} cannot be found",
		}), 404

	tokens = current_app.config["ACTIVE_TOKENS"]
	tokens_to_revoke = [
		token for token, session in tokens.items()
		if session.get("user_id") == account_id
	]
	for token in tokens_to_revoke:
		tokens.pop(token, None)

	return jsonify({
		"status": "success",
		"message": f"Account with id {account_id} has been deleted",
	}), 200


@accounts.get("/api/users")
def list_accounts_endpoint():
	_, auth_error = require_admin()
	if auth_error:
		return auth_error

	found_accounts = current_app.config["DATABASE"].get_accounts()
	return jsonify({
		"status": "success",
		"data": [account.to_dict() for account in found_accounts],
	}), 200


@accounts.post("/api/user-login")
def authentification_endpoint():
	data = request.get_json(silent=True)
	if not data or "acc_login" not in data or "acc_password" not in data:
		return jsonify({"status": "failure", "message": "Missing login or password"}), 400

	login = str(data["acc_login"]).strip()
	password = str(data["acc_password"]).strip()
	user = current_app.config["DATABASE"].authentification(login, password)
	if not user:
		return jsonify({"status": "failure", "message": "Invalid login or password"}), 401

	token = secrets.token_hex(32)
	current_app.config["ACTIVE_TOKENS"][token] = {
		"user_id": user.id,
		"login": user.login,
		"is_admin": user.is_admin,
	}
	payload = user.to_dict()
	payload["token"] = token
	return jsonify({
		"status": "success",
		"message": f"User: {user.login} logged in",
		"data": payload,
	}), 200


@accounts.post("/api/user-logout")
def logout_endpoint():
	token = get_token_from_request()
	if token:
		current_app.config["ACTIVE_TOKENS"].pop(token, None)
	return jsonify({"status": "success", "message": "User logged out"}), 200


@accounts.get("/api/session")
def session_endpoint():
	session = get_session_from_request()
	if not session:
		return jsonify({"status": "failure", "message": "Missing or invalid token"}), 401
	return jsonify({
		"status": "success",
		"data": {
			"id": session["user_id"],
			"login": session["login"],
			"is_admin": session["is_admin"],
		},
	}), 200

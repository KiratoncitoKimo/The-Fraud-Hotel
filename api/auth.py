from flask import current_app, jsonify, request


def get_token_from_request() -> str | None:
	auth_header = request.headers.get("Authorization", "")
	if auth_header.startswith("Bearer "):
		return auth_header.removeprefix("Bearer ").strip()
	data = request.get_json(silent=True) or {}
	return data.get("token")


def get_session_from_request() -> dict | None:
	token = get_token_from_request()
	if not token:
		return None
	return current_app.config["ACTIVE_TOKENS"].get(token)


def require_admin() -> tuple[dict | None, tuple | None]:
	session = get_session_from_request()
	if not session:
		return None, (jsonify({"status": "failure", "message": "Missing or invalid token"}), 401)
	if not session.get("is_admin"):
		return None, (jsonify({"status": "failure", "message": "Admin privileges required"}), 403)
	return session, None

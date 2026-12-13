import sqlite3
import secrets
from datetime import datetime, timedelta

from flask import Flask, jsonify, request
from flask_cors import CORS
from database import Database

try:
    db = Database.connect("api/database.db")
except sqlite3.OperationalError:
    db = Database.connect("database.db")

app = Flask(__name__)
CORS(app)

active_tokens: dict[str, dict] = {}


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
    return active_tokens.get(token)


def require_admin() -> tuple[dict | None, tuple | None]:
    session = get_session_from_request()
    if not session:
        return None, (jsonify({"status": "failure", "message": "Missing or invalid token"}), 401)
    if not session.get("is_admin"):
        return None, (jsonify({"status": "failure", "message": "Admin privileges required"}), 403)
    return session, None


def parse_bool(value, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value != 0
    if isinstance(value, str):
        return value.strip().lower() in ("true", "1", "yes", "on")
    return default


def parse_iso_datetime(value) -> datetime | None:
    if not isinstance(value, str):
        return None

    cleaned = value.strip()
    if not cleaned:
        return None

    try:
        dt = datetime.fromisoformat(cleaned)
        if dt.tzinfo is not None:
            dt = dt.replace(tzinfo=None)
        return dt
    except ValueError:
        return None


@app.route("/api/test", methods=["GET"])
def test_endpoint():
    name = request.args.get("name")

    if not name:
        return jsonify({"status": "failure", "message": 'Missing parameter "name"'}), 400

    return jsonify({"status": "success", "message": f"Hello, {name}!"}), 200


# ---------- POKOJE ----------

@app.route("/api/rooms", methods=["GET"])
def list_rooms_endpoint():
    rooms = db.get_rooms()
    return jsonify({"status": "success", "data": [r.to_dict() for r in rooms]}), 200


@app.route("/api/rooms/available", methods=["GET"])
def available_rooms_endpoint():
    check_in_param = request.args.get("check_in")
    check_out_param = request.args.get("check_out")

    if not check_in_param and not check_out_param:
        now = datetime.now()
        check_in_dt = now
        check_out_dt = now + timedelta(hours=1)
    elif check_in_param and check_out_param:
        check_in_dt = parse_iso_datetime(check_in_param)
        check_out_dt = parse_iso_datetime(check_out_param)
        if not check_in_dt or not check_out_dt:
            return jsonify(
                {
                    "status": "failure",
                    "message": "check_in and check_out must be valid ISO datetimes (e.g. 2026-12-10T14:00)",
                }
            ), 400
        if check_out_dt <= check_in_dt:
            return jsonify(
                {"status": "failure", "message": "check_out must be after check_in"}
            ), 400
    else:
        return jsonify(
            {
                "status": "failure",
                "message": "Provide both check_in and check_out, or neither to check current availability",
            }
        ), 400

    check_in_str = check_in_dt.isoformat(timespec="seconds")
    check_out_str = check_out_dt.isoformat(timespec="seconds")

    rooms = db.get_available_rooms(check_in_str, check_out_str)
    return jsonify(
        {
            "status": "success",
            "check_in": check_in_str,
            "check_out": check_out_str,
            "data": [r.to_dict() for r in rooms],
        }
    ), 200


@app.route("/api/rooms/<int:room_number>/status", methods=["GET"])
def room_status_endpoint(room_number: int):
    now_str = datetime.now().isoformat(timespec="seconds")
    status_info = db.get_room_status(room_number, now_str)

    if not status_info:
        return jsonify(
            {"status": "failure", "message": f"Room {room_number} does not exist"}
        ), 404

    return jsonify(
        {
            "status": "success",
            "checked_at": now_str,
            "data": status_info,
        }
    ), 200


@app.route("/api/room-create", methods=["POST"])
def add_room_endpoint():
    _, auth_error = require_admin()
    if auth_error:
        return auth_error

    data = request.get_json(silent=True)
    if not data or "room_number" not in data or "price_per_night" not in data:
        return jsonify(
            {"status": "failure", "message": "Missing room_number or price_per_night"}
        ), 400

    try:
        room_number = int(data["room_number"])
        price_grosze = round(float(data["price_per_night"]) * 100)
    except (ValueError, TypeError):
        return jsonify(
            {"status": "failure", "message": "room_number must be int and price_per_night must be a number"}
        ), 400

    if price_grosze < 0:
        return jsonify({"status": "failure", "message": "price_per_night cannot be negative"}), 400

    room = db.add_room(room_number, price_grosze)
    return jsonify(
        {
            "status": "success",
            "message": f"Saved room {room_number} ({room.price_per_night / 100:.2f} PLN/night)",
            "data": room.to_dict(),
        }
    ), 201


@app.route("/api/room-destroy", methods=["POST"])
def delete_room_endpoint():
    _, auth_error = require_admin()
    if auth_error:
        return auth_error

    data = request.get_json(silent=True)
    if not data or "room_number" not in data:
        return jsonify({"status": "failure", "message": "Missing room_number"}), 400

    try:
        room_number = int(data["room_number"])
    except (ValueError, TypeError):
        return jsonify({"status": "failure", "message": "room_number must be an integer"}), 400

    if db.has_reservations(room_number):
        return jsonify(
            {
                "status": "failure",
                "message": f"Cannot delete room {room_number} because it has existing reservations",
            }
        ), 409

    try:
        deleted = db.delete_room(room_number)
    except sqlite3.IntegrityError:
        return jsonify(
            {
                "status": "failure",
                "message": f"Cannot delete room {room_number} because it has existing reservations",
            }
        ), 409

    if deleted:
        return jsonify({"status": "success", "message": f"Deleted room {room_number}"}), 200
    else:
        return jsonify({"status": "failure", "message": f"Room {room_number} not found"}), 404


# ---------- REZERWACJE ----------

@app.route("/api/reservation-create", methods=["POST"])
def add_reservation_endpoint():
    data = request.get_json(silent=True)

    required_fields = ("room_number", "guest_name", "check_in", "check_out")
    if not data or any(field not in data for field in required_fields):
        return jsonify(
            {
                "status": "failure",
                "message": "Missing room_number, guest_name, check_in, or check_out",
            }
        ), 400

    try:
        room_number = int(data["room_number"])
    except (ValueError, TypeError):
        return jsonify({"status": "failure", "message": "room_number must be an integer"}), 400

    room = db.get_room(room_number)
    if not room:
        return jsonify(
            {"status": "failure", "message": f"Room {room_number} does not exist"}
        ), 404

    guest_name = str(data["guest_name"]).strip()
    if not guest_name:
        return jsonify({"status": "failure", "message": "guest_name cannot be empty"}), 400

    check_in_dt = parse_iso_datetime(data["check_in"])
    check_out_dt = parse_iso_datetime(data["check_out"])

    if not check_in_dt or not check_out_dt:
        return jsonify(
            {
                "status": "failure",
                "message": "check_in and check_out must be valid ISO datetimes (e.g. 2026-11-10T14:00)",
            }
        ), 400

    if check_out_dt <= check_in_dt:
        return jsonify(
            {
                "status": "failure",
                "message": "check_out must be after check_in",
            }
        ), 400

    check_in_str = check_in_dt.isoformat(timespec="seconds")
    check_out_str = check_out_dt.isoformat(timespec="seconds")

    if not db.is_room_available(room_number, check_in_str, check_out_str):
        return jsonify(
            {
                "status": "failure",
                "message": f"Room {room_number} is already booked during {check_in_str} – {check_out_str}",
            }
        ), 409

    try:
        reservation = db.add_reservation(room_number, guest_name, check_in_str, check_out_str)
    except sqlite3.IntegrityError:
        return jsonify(
            {"status": "failure", "message": f"Room {room_number} does not exist"}
        ), 404

    reservation.price_per_night = room.price_per_night

    return jsonify(
        {
            "status": "success",
            "message": f"Reserved room {room_number} for {guest_name} ({check_in_str} to {check_out_str})",
            "data": reservation.to_dict(),
        }
    ), 201


@app.route("/api/reservation-destroy", methods=["POST"])
def delete_reservation_endpoint():
    data = request.get_json(silent=True)

    if not data or ("id" not in data and "room_number" not in data):
        return jsonify({"status": "failure", "message": "Missing id or room_number"}), 400

    if "id" in data and data["id"] is not None:
        try:
            reservation_id = int(data["id"])
        except (ValueError, TypeError):
            return jsonify({"status": "failure", "message": "id must be an integer"}), 400

        deleted = db.delete_reservation(reservation_id=reservation_id)
        target_label = f"Reservation #{reservation_id}"
    else:
        try:
            room_number = int(data["room_number"])
        except (ValueError, TypeError):
            return jsonify({"status": "failure", "message": "room_number must be an integer"}), 400

        deleted = db.delete_reservation(room_number=room_number)
        target_label = f"Room {room_number}"

    if deleted:
        return jsonify({"status": "success", "message": f"Deleted {target_label}"}), 200
    else:
        return jsonify({"status": "failure", "message": f"{target_label} not found"}), 404


@app.route("/api/reservations", methods=["GET"])
def list_reservations_endpoint():
    room_param = request.args.get("room")
    name_param = request.args.get("name", "")

    room_number = int(room_param) if room_param and room_param.isdigit() else None

    results = db.find_reservation(room_number=room_number, guest_name=name_param)
    return jsonify({"status": "success", "data": [r.to_dict() for r in results]}), 200


# ---------- KONTA I AUTORYZACJA ----------

@app.route("/api/user-create", methods=["POST"])
def add_account_endpoint():
    data = request.get_json(silent=True)

    if not data or "id" not in data or "acc_login" not in data or "acc_password" not in data:
        return jsonify({"status": "failure", "message": "Missing id, login or password"}), 400

    try:
        id = int(data["id"])
    except (ValueError, TypeError):
        return jsonify({"status": "failure", "message": "id must be an integer"}), 400

    acc_login = str(data["acc_login"]).strip()
    if not acc_login:
        return jsonify({"status": "failure", "message": "login cannot be empty"}), 400

    acc_password = str(data["acc_password"]).strip()
    if not acc_password:
        return jsonify({"status": "failure", "message": "password cannot be empty"}), 400

    is_admin = parse_bool(data.get("is_admin", False))

    db.add_account(id, acc_login, acc_password, is_admin=is_admin)
    return jsonify(
        {
            "status": "success",
            "message": f"Added account for {acc_login}, id: {id} (admin = {is_admin})",
        }
    ), 201


@app.route("/api/user-destroy", methods=["POST"])
def delete_account_endpoint():
    _, auth_error = require_admin()
    if auth_error:
        return auth_error

    data = request.get_json(silent=True)
    if not data or "id" not in data:
        return jsonify({"status": "failure", "message": "Missing id"}), 400

    try:
        id = int(data["id"])
    except (ValueError, TypeError):
        return jsonify({"status": "failure", "message": "id must be an integer"}), 400

    deleted = db.delete_account(id)

    if deleted:
        tokens_to_revoke = [t for t, s in active_tokens.items() if s.get("user_id") == id]
        for t in tokens_to_revoke:
            active_tokens.pop(t, None)

        return jsonify({"status": "success", "message": f"Account with id {id} has been deleted"}), 200
    else:
        return jsonify({"status": "failure", "message": f"Account with id {id} cannot be found"}), 404


@app.route("/api/users", methods=["GET"])
def list_accounts_endpoint():
    accounts = db.get_accounts()
    return jsonify({"status": "success", "data": [a.to_dict() for a in accounts]}), 200


@app.route("/api/user-login", methods=["POST"])
def authentification_endpoint():
    data = request.get_json(silent=True)

    if not data or "acc_login" not in data or "acc_password" not in data:
        return jsonify({"status": "failure", "message": "Missing login or password"}), 400

    acc_login = str(data["acc_login"]).strip()
    acc_password = str(data["acc_password"]).strip()

    user = db.authentification(acc_login, acc_password)

    if user:
        token = secrets.token_hex(32)
        active_tokens[token] = {"user_id": user.id, "login": user.login, "is_admin": user.is_admin}
        payload = user.to_dict()
        payload["token"] = token
        return jsonify(
            {"status": "success", "message": f"User: {user.login} logged in", "data": payload}
        ), 200
    else:
        return jsonify({"status": "failure", "message": "Invalid login or password"}), 401


@app.route("/api/user-logout", methods=["POST"])
def logout_endpoint():
    token = get_token_from_request()
    if token:
        active_tokens.pop(token, None)
    return jsonify({"status": "success", "message": "User logged out"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)

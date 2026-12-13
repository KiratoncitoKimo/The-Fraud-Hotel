import os
import re
import secrets
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from decimal import Decimal, InvalidOperation

from flask import Flask, jsonify, request
from flask_cors import CORS


from database import Database

db = Database.connect(os.environ.get("HOTEL_DATABASE_PATH", str(Path(__file__).with_name("database.db"))))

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
    if isinstance(value, int) and value in (0, 1):
        return value == 1
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in ("true", "1", "yes", "on"):
            return True
        if normalized in ("false", "0", "no", "off"):
            return False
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


def parse_price_grosze(value, max_grosze: int | None = None) -> int | None:
    try:
        price = Decimal(str(value))
        if not price.is_finite() or price < 0:
            return None

        price_grosze = price * 100
        if price_grosze != price_grosze.to_integral_value():
            return None

        result = int(price_grosze)
        if max_grosze is not None and result > max_grosze:
            return None
        return result
    except (InvalidOperation, ValueError, TypeError):
        return None


def parse_integer(value) -> int | None:
    try:
        return int(value)
    except (ValueError, TypeError):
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
    prices = {}
    for field in ("price_min", "price_max"):
        raw = request.args.get(field)
        if raw is None or raw == "":
            prices[field] = None
            continue
        price_grosze = parse_price_grosze(raw, max_grosze=9223372036854775807)
        if price_grosze is None:
            return jsonify({"status": "failure", "message": "Podaj poprawną cenę z maksymalnie 2 miejscami po przecinku."}), 400
        prices[field] = price_grosze
    if prices["price_min"] is not None and prices["price_max"] is not None and prices["price_min"] > prices["price_max"]:
        return jsonify({"status": "failure", "message": "Cena minimalna nie może być wyższa od maksymalnej."}), 400
    start = request.args.get("check_in")
    end = request.args.get("check_out")
    if start is not None or end is not None:
        start_dt, end_dt = parse_iso_datetime(start), parse_iso_datetime(end)
        if not start_dt or not end_dt or end_dt <= start_dt:
            return jsonify({"status": "failure", "message": "Podaj obie daty; wymeldowanie musi być późniejsze od zameldowania."}), 400
        start, end = start_dt.isoformat(timespec="seconds"), end_dt.isoformat(timespec="seconds")
    rooms = db.get_rooms(**prices, check_in=start, check_out=end)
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

    room_number = parse_integer(data["room_number"])
    price_grosze = parse_price_grosze(data["price_per_night"], max_grosze=9223372036854775807)
    if room_number is None or price_grosze is None:
        return jsonify(
            {"status": "failure", "message": "room_number must be int and price_per_night must be a number with at most 2 decimal places"}
        ), 400

    if db.get_room(room_number):
        return jsonify({"status": "failure", "message": f"Room {room_number} already exists"}), 409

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

    room_number = None
    if room_param:
        try:
            room_number = int(room_param)
        except (ValueError, TypeError):
            return jsonify({"status": "failure", "message": "room must be an integer"}), 400

    results = db.find_reservation(room_number=room_number, guest_name=name_param)
    return jsonify({"status": "success", "data": [r.to_dict() for r in results]}), 200


# ---------- PRACOWNICY (TYLKO ADMIN) ----------

def validate_employee(data, current=None):
    if not isinstance(data, dict) or not data:
        return None, "Podaj dane pracownika."
    allowed = {"full_name", "position", "email", "phone"}
    if current is not None:
        allowed.add("active")
    if set(data) - allowed:
        return None, "Nieznane pola pracownika."
    values = {**(current or {}), **data}
    for field, limit in (("full_name", 120), ("position", 100), ("email", 254), ("phone", 40)):
        value = values.get(field, "")
        if not isinstance(value, str) or len(value.strip()) > limit:
            return None, "Nieprawidłowa wartość pola: " + field
        values[field] = value.strip()
    if len(values["full_name"]) < 2 or len(values["position"]) < 2:
        return None, "Podaj imię i nazwisko oraz stanowisko (co najmniej 2 znaki)."
    if values["email"] and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", values["email"]):
        return None, "Podaj poprawny adres e-mail."
    if values["phone"] and not re.fullmatch(r"[+()0-9 .-]{3,40}", values["phone"]):
        return None, "Podaj poprawny numer telefonu."
    if "active" in values and not isinstance(values["active"], bool):
        return None, "Status active musi być wartością logiczną."
    return values, None


@app.route("/api/employees", methods=["GET", "POST"])
def employees_endpoint():
    _, auth_error = require_admin()
    if auth_error:
        return auth_error
    if request.method == "GET":
        include_inactive = request.args.get("include_inactive", "false").lower() == "true"
        return jsonify({"status": "success", "data": db.get_employees(include_inactive)}), 200
    values, error = validate_employee(request.get_json(silent=True))
    if error:
        return jsonify({"status": "failure", "message": error}), 400
    employee = db.add_employee(values["full_name"], values["position"], values["email"], values["phone"])
    return jsonify({"status": "success", "data": employee}), 201


@app.route("/api/employees/<int:employee_id>", methods=["PATCH"])
def update_employee_endpoint(employee_id):
    _, auth_error = require_admin()
    if auth_error:
        return auth_error
    current = db.get_employee(employee_id)
    if current is None:
        return jsonify({"status": "failure", "message": "Nie znaleziono pracownika."}), 404
    values, error = validate_employee(request.get_json(silent=True), current)
    if error:
        return jsonify({"status": "failure", "message": error}), 400
    employee = db.update_employee(employee_id, values["full_name"], values["position"],
                                  values["email"], values["phone"], values["active"])
    return jsonify({"status": "success", "data": employee}), 200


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

    if is_admin:
        _, auth_error = require_admin()
        if auth_error:
            return auth_error
    try:
        db.add_account(id, acc_login, acc_password, is_admin=is_admin)
    except ValueError:
        return jsonify({"status": "failure", "message": "Account id or login already exists"}), 409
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

    if not deleted:
        return jsonify({"status": "failure", "message": f"Account with id {id} cannot be found"}), 404

    tokens_to_revoke = [
        token
        for token, session in active_tokens.items()
        if session.get("user_id") == id
    ]
    for token in tokens_to_revoke:
        active_tokens.pop(token, None)

    return jsonify({"status": "success", "message": f"Account with id {id} has been deleted"}), 200


@app.route("/api/users", methods=["GET"])
def list_accounts_endpoint():
    _, auth_error = require_admin()
    if auth_error:
        return auth_error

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

    if not user:
        return jsonify({"status": "failure", "message": "Invalid login or password"}), 401

    token = secrets.token_hex(32)
    active_tokens[token] = {
        "user_id": user.id,
        "login": user.login,
        "is_admin": user.is_admin,
    }
    payload = user.to_dict()
    payload["token"] = token
    return jsonify(
        {"status": "success", "message": f"User: {user.login} logged in", "data": payload}
    ), 200


@app.route("/api/user-logout", methods=["POST"])
def logout_endpoint():
    token = get_token_from_request()
    if token:
        active_tokens.pop(token, None)
    return jsonify({"status": "success", "message": "User logged out"}), 200


@app.route("/api/session", methods=["GET"])
def session_endpoint():
    session = get_session_from_request()
    if not session:
        return jsonify({"status": "failure", "message": "Missing or invalid token"}), 401
    return jsonify({"status": "success", "data": {
        "id": session["user_id"], "login": session["login"], "is_admin": session["is_admin"]
    }}), 200


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5001")), debug=True)

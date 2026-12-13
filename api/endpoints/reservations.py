import sqlite3

from flask import Blueprint, current_app, jsonify, request

from api.auth import require_admin
from api.validation import parse_integer, parse_iso_datetime

reservations = Blueprint("reservations", __name__)


@reservations.post("/api/reservation-create")
def add_reservation_endpoint():
	data = request.get_json(silent=True)
	required_fields = ("room_number", "guest_name", "check_in", "check_out")
	if not data or any(field not in data for field in required_fields):
		return jsonify({
			"status": "failure",
			"message": "Missing room_number, guest_name, check_in, or check_out",
		}), 400

	room_number = parse_integer(data["room_number"])
	if room_number is None:
		return jsonify({"status": "failure", "message": "room_number must be an integer"}), 400

	database = current_app.config["DATABASE"]
	room = database.get_room(room_number)
	if room is None:
		return jsonify({"status": "failure", "message": f"Room {room_number} does not exist"}), 404

	guest_name = str(data["guest_name"]).strip()
	if not guest_name:
		return jsonify({"status": "failure", "message": "guest_name cannot be empty"}), 400

	check_in_dt = parse_iso_datetime(data["check_in"])
	check_out_dt = parse_iso_datetime(data["check_out"])
	if not check_in_dt or not check_out_dt:
		return jsonify({
			"status": "failure",
			"message": "check_in and check_out must be valid ISO datetimes (e.g. 2026-11-10T14:00)",
		}), 400
	if check_out_dt <= check_in_dt:
		return jsonify({"status": "failure", "message": "check_out must be after check_in"}), 400

	check_in = check_in_dt.isoformat(timespec="seconds")
	check_out = check_out_dt.isoformat(timespec="seconds")
	if not database.is_room_available(room_number, check_in, check_out):
		return jsonify({
			"status": "failure",
			"message": f"Room {room_number} is already booked during {check_in} – {check_out}",
		}), 409

	try:
		reservation = database.add_reservation(room_number, guest_name, check_in, check_out)
	except sqlite3.IntegrityError:
		return jsonify({"status": "failure", "message": f"Room {room_number} does not exist"}), 404

	reservation.price_per_night = room.price_per_night
	return jsonify({
		"status": "success",
		"message": f"Reserved room {room_number} for {guest_name} ({check_in} to {check_out})",
		"data": reservation.to_dict(),
	}), 201


@reservations.post("/api/reservation-destroy")
def delete_reservation_endpoint():
	_, auth_error = require_admin()
	if auth_error:
		return auth_error

	data = request.get_json(silent=True)
	if not data or ("id" not in data and "room_number" not in data):
		return jsonify({"status": "failure", "message": "Missing id or room_number"}), 400

	database = current_app.config["DATABASE"]
	if data.get("id") is not None:
		reservation_id = parse_integer(data["id"])
		if reservation_id is None:
			return jsonify({"status": "failure", "message": "id must be an integer"}), 400
		deleted = database.delete_reservation(reservation_id=reservation_id)
		target_label = f"Reservation #{reservation_id}"
	else:
		room_number = parse_integer(data.get("room_number"))
		if room_number is None:
			return jsonify({"status": "failure", "message": "room_number must be an integer"}), 400
		deleted = database.delete_reservation(room_number=room_number)
		target_label = f"Room {room_number}"

	if not deleted:
		return jsonify({"status": "failure", "message": f"{target_label} not found"}), 404
	return jsonify({"status": "success", "message": f"Deleted {target_label}"}), 200


@reservations.get("/api/reservations")
def list_reservations_endpoint():
	_, auth_error = require_admin()
	if auth_error:
		return auth_error

	room_param = request.args.get("room")
	room_number = None
	if room_param:
		room_number = parse_integer(room_param)
		if room_number is None:
			return jsonify({"status": "failure", "message": "room must be an integer"}), 400

	database = current_app.config["DATABASE"]
	found_reservations = database.find_reservation(
		room_number=room_number,
		guest_name=request.args.get("name", ""),
	)
	return jsonify({
		"status": "success",
		"data": [reservation.to_dict() for reservation in found_reservations],
	}), 200

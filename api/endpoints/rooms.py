import sqlite3
from datetime import datetime, timedelta

from flask import Blueprint, current_app, jsonify, request

from api.auth import require_admin
from api.validation import parse_iso_datetime, parse_integer, parse_price_grosze

rooms = Blueprint("rooms", __name__)


@rooms.get("/api/rooms")
def list_rooms_endpoint():
	prices = {}
	max_grosze = 9223372036854775807
	for field in ("price_min", "price_max"):
		raw = request.args.get(field)
		if raw is None or raw == "":
			prices[field] = None
			continue

		price_grosze = parse_price_grosze(raw, max_grosze=max_grosze)
		if price_grosze is None:
			return jsonify({
				"status": "failure",
				"message": "Enter a valid price with no more than 2 decimal places.",
			}), 400
		prices[field] = price_grosze

	if (
		prices["price_min"] is not None
		and prices["price_max"] is not None
		and prices["price_min"] > prices["price_max"]
	):
		return jsonify({
			"status": "failure",
			"message": "Minimum price cannot be greater than maximum price.",
		}), 400

	check_in = request.args.get("check_in")
	check_out = request.args.get("check_out")
	if check_in is not None or check_out is not None:
		check_in_dt = parse_iso_datetime(check_in)
		check_out_dt = parse_iso_datetime(check_out)
		if not check_in_dt or not check_out_dt or check_out_dt <= check_in_dt:
			return jsonify({
				"status": "failure",
				"message": "Provide both dates; check-out must be later than check-in.",
			}), 400
		check_in = check_in_dt.isoformat(timespec="seconds")
		check_out = check_out_dt.isoformat(timespec="seconds")

	database = current_app.config["DATABASE"]
	found_rooms = database.get_rooms(**prices, check_in=check_in, check_out=check_out)
	return jsonify({"status": "success", "data": [room.to_dict() for room in found_rooms]}), 200


@rooms.get("/api/rooms/available")
def available_rooms_endpoint():
	check_in_param = request.args.get("check_in")
	check_out_param = request.args.get("check_out")

	if not check_in_param and not check_out_param:
		check_in_dt = datetime.now()
		check_out_dt = check_in_dt + timedelta(hours=1)
	elif check_in_param and check_out_param:
		check_in_dt = parse_iso_datetime(check_in_param)
		check_out_dt = parse_iso_datetime(check_out_param)
		if not check_in_dt or not check_out_dt:
			return jsonify({
				"status": "failure",
				"message": "check_in and check_out must be valid ISO datetimes (e.g. 2026-12-10T14:00)",
			}), 400
		if check_out_dt <= check_in_dt:
			return jsonify({"status": "failure", "message": "check_out must be after check_in"}), 400
	else:
		return jsonify({
			"status": "failure",
			"message": "Provide both check_in and check_out, or neither to check current availability",
		}), 400

	check_in = check_in_dt.isoformat(timespec="seconds")
	check_out = check_out_dt.isoformat(timespec="seconds")
	database = current_app.config["DATABASE"]
	found_rooms = database.get_available_rooms(check_in, check_out)
	return jsonify({
		"status": "success",
		"check_in": check_in,
		"check_out": check_out,
		"data": [room.to_dict() for room in found_rooms],
	}), 200


@rooms.get("/api/rooms/<int:room_number>/status")
def room_status_endpoint(room_number: int):
	now = datetime.now().isoformat(timespec="seconds")
	status_info = current_app.config["DATABASE"].get_room_status(room_number, now)
	if status_info is None:
		return jsonify({"status": "failure", "message": f"Room {room_number} does not exist"}), 404
	return jsonify({"status": "success", "checked_at": now, "data": status_info}), 200


@rooms.post("/api/room-create")
def add_room_endpoint():
	_, auth_error = require_admin()
	if auth_error:
		return auth_error

	data = request.get_json(silent=True)
	if not data or "room_number" not in data or "price_per_night" not in data:
		return jsonify({"status": "failure", "message": "Missing room_number or price_per_night"}), 400

	room_number = parse_integer(data["room_number"])
	price_grosze = parse_price_grosze(
		data["price_per_night"], max_grosze=9223372036854775807
	)
	if room_number is None or price_grosze is None:
		return jsonify({
			"status": "failure",
			"message": "room_number must be int and price_per_night must be a number with at most 2 decimal places",
		}), 400

	database = current_app.config["DATABASE"]
	if database.get_room(room_number):
		return jsonify({"status": "failure", "message": f"Room {room_number} already exists"}), 409

	room = database.add_room(room_number, price_grosze)
	return jsonify({
		"status": "success",
		"message": f"Saved room {room_number} ({room.price_per_night / 100:.2f} PLN/night)",
		"data": room.to_dict(),
	}), 201


@rooms.post("/api/room-destroy")
def delete_room_endpoint():
	_, auth_error = require_admin()
	if auth_error:
		return auth_error

	data = request.get_json(silent=True)
	if not data or "room_number" not in data:
		return jsonify({"status": "failure", "message": "Missing room_number"}), 400

	room_number = parse_integer(data["room_number"])
	if room_number is None:
		return jsonify({"status": "failure", "message": "room_number must be an integer"}), 400

	database = current_app.config["DATABASE"]
	if database.has_reservations(room_number):
		return jsonify({
			"status": "failure",
			"message": f"Cannot delete room {room_number} because it has existing reservations",
		}), 409

	try:
		deleted = database.delete_room(room_number)
	except sqlite3.IntegrityError:
		return jsonify({
			"status": "failure",
			"message": f"Cannot delete room {room_number} because it has existing reservations",
		}), 409

	if not deleted:
		return jsonify({"status": "failure", "message": f"Room {room_number} not found"}), 404
	return jsonify({"status": "success", "message": f"Deleted room {room_number}"}), 200

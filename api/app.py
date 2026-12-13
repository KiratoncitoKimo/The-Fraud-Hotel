from flask import Flask, jsonify, request
from flask_cors import CORS

from api.config import Config
from api.database import Database
from api.endpoints.accounts import accounts
from api.endpoints.employees import employees
from api.endpoints.reservations import reservations
from api.endpoints.rooms import rooms


def create_app(database=None):
	app = Flask(__name__)
	app.config.from_object(Config)
	app.config["DATABASE"] = (
		database if database is not None else Database.connect(app.config["DATABASE_PATH"])
	)
	app.config["ACTIVE_TOKENS"] = {}
	CORS(app)

	@app.get("/api/test")
	def test_endpoint():
		name = request.args.get("name")
		if not name:
			return jsonify({"status": "failure", "message": 'Missing parameter "name"'}), 400
		return jsonify({"status": "success", "message": f"Hello, {name}!"}), 200

	app.register_blueprint(rooms)
	app.register_blueprint(reservations)
	app.register_blueprint(employees)
	app.register_blueprint(accounts)
	return app

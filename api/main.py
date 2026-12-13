from api.app import create_app
from api.config import Config


def main():
	app = create_app()
	app.run(host="127.0.0.1", port=Config.PORT, debug=Config.DEBUG)


if __name__ == "__main__":
	main()

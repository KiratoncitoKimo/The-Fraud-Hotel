import sqlite3
import hashlib


class Room:
    def __init__(self, room_number: int, price_per_night: int):
        self.room_number = room_number
        self.price_per_night = price_per_night  # w groszach

    def to_dict(self):
        return {
            "room_number": self.room_number,
            "price_per_night": self.price_per_night / 100,  # w PLN
        }

    def __repr__(self):
        return f"Room(number={self.room_number}, price={self.price_per_night / 100:.2f} PLN)"


class RoomReservation:
    def __init__(self, room_number: int, guest_name: str, price_per_night: int | None = None):
        self.room_number = room_number
        self.guest_name = guest_name
        self.price_per_night = price_per_night  # w groszach, None jeśli pokój nie ma ceny

    def to_dict(self):
        data = {"room_number": self.room_number, "guest_name": self.guest_name}
        if self.price_per_night is not None:
            data["price_per_night"] = self.price_per_night / 100
        return data

    def __repr__(self):
        price = f", price={self.price_per_night / 100:.2f} PLN" if self.price_per_night is not None else ""
        return f"RoomReservation(number={self.room_number}, guest='{self.guest_name}'{price})"


class Account:
    def __init__(self, id: int, login: str, password: str):
        self.id = id
        self.login = login
        self.password = password

    def to_dict(self):
        return {"id": self.id, "login": self.login}

    def __repr__(self):
        return f"Account(id={self.id}, login='{self.login}', password='{self.password}')"


class Database:
    def __init__(self, path: str = "database.db"):
        self.path = path
        self._init_db()

    def _get_connection(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row

        return conn

    def _init_db(self):
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS rooms (
                    room_number INTEGER PRIMARY KEY,
                    price_per_night INTEGER NOT NULL CHECK (price_per_night >= 0)
                )""")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS reservations (
                    room_number INTEGER PRIMARY KEY,
                    guest_name TEXT NOT NULL
                )""")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY,
                    login TEXT NOT NULL,
                    password TEXT NOT NULL
                )""")

    @classmethod
    def connect(cls, path: str = "database.db"):
        return cls(path)

    # ---------- POKOJE ----------

    def add_room(self, room_number: int, price_per_night: int) -> Room:
        with self._get_connection() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO rooms (room_number, price_per_night) VALUES (?, ?)",
                (room_number, price_per_night)
            )

        return Room(room_number, price_per_night)

    def set_room_price(self, room_number: int, price_per_night: int) -> bool:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "UPDATE rooms SET price_per_night = ? WHERE room_number = ?",
                (price_per_night, room_number)
            )
            return cursor.rowcount > 0

    def get_room(self, room_number: int) -> Room | None:
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT room_number, price_per_night FROM rooms WHERE room_number = ?",
                (room_number,)
            ).fetchone()

            return Room(row["room_number"], row["price_per_night"]) if row else None

    def get_rooms(self) -> list[Room]:
        with self._get_connection() as conn:
            rows = conn.execute(
                "SELECT room_number, price_per_night FROM rooms ORDER BY room_number"
            ).fetchall()

            return [Room(r["room_number"], r["price_per_night"]) for r in rows]

    def delete_room(self, room_number: int) -> bool:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "DELETE FROM rooms WHERE room_number = ?",
                (room_number,)
            )
            return cursor.rowcount > 0

    # ---------- REZERWACJE ----------

    def add_reservation(self, room_number: int, guest_name: str):
        room = self.get_room(room_number)
        if room is None:
            raise ValueError(f"Pokój {room_number} nie istnieje")

        with self._get_connection() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO reservations (room_number, guest_name) VALUES (?, ?)",
                (room_number, guest_name)
            )

        return RoomReservation(room_number, guest_name, room.price_per_night)

    def delete_reservation(self, room_number: int) -> bool:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "DELETE FROM reservations WHERE room_number = ?",
                (room_number,)
            )
            return cursor.rowcount > 0

    def find_reservation(self, room_number: int = None, guest_name: str = "") -> list[RoomReservation]:
        query = """
            SELECT r.room_number, r.guest_name, rm.price_per_night
            FROM reservations r
            LEFT JOIN rooms rm ON rm.room_number = r.room_number
            WHERE 1=1
        """
        params = []

        if room_number is not None:
            query += " AND r.room_number = ?"
            params.append(room_number)

        if guest_name:
            query += " AND r.guest_name LIKE ?"
            params.append(f"%{guest_name}%")

        with self._get_connection() as conn:
            cursor = conn.execute(query, params)
            rows = cursor.fetchall()
            return [
                RoomReservation(row["room_number"], row["guest_name"], row["price_per_night"])
                for row in rows
            ]

    # ---------- KONTA ----------

    def add_account(self, id: int, acc_login: str, acc_password: str):
        with self._get_connection() as conn:
            password_hash = hashlib.md5(acc_password.encode()).hexdigest()
            conn.execute(
                "INSERT OR REPLACE INTO users (id, login, password) VALUES (?, ?, ?)",
                (id, acc_login, password_hash)
            )
            return Account(id, acc_login, acc_password)

    def delete_account(self, id: int) -> bool:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "DELETE FROM users WHERE id = ?",
                (id,)
            )
            return cursor.rowcount > 0

    def get_accounts(self) -> list[Account]:
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT id, login FROM users")
            rows = cursor.fetchall()
            return [Account(id=row["id"], login=row["login"], password="") for row in rows]

    def authentification(self, acc_login: str, acc_password: str) -> Account | None:
        with self._get_connection() as conn:
            hashed_password = hashlib.md5(acc_password.encode()).hexdigest()
            cursor = conn.execute(
                "SELECT id, login, password FROM users WHERE login = ? AND password = ?",
                (acc_login, hashed_password)
            )
            row = cursor.fetchone()

            if row:
                return Account(id=row["id"], login=row["login"], password=row["password"])

            return None

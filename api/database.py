import sqlite3
import hashlib
from contextlib import closing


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
    def __init__(
        self,
        room_number: int,
        guest_name: str,
        check_in: str,
        check_out: str,
        id: int | None = None,
        price_per_night: int | None = None,
    ):
        self.id = id
        self.room_number = room_number
        self.guest_name = guest_name
        self.check_in = check_in
        self.check_out = check_out
        self.price_per_night = price_per_night  # w groszach

    def to_dict(self):
        data = {
            "id": self.id,
            "room_number": self.room_number,
            "guest_name": self.guest_name,
            "check_in": self.check_in,
            "check_out": self.check_out,
        }
        if self.price_per_night is not None:
            data["price_per_night"] = self.price_per_night / 100  # w PLN
        return data

    def __repr__(self):
        return (
            f"RoomReservation(id={self.id}, number={self.room_number}, "
            f"guest='{self.guest_name}', check_in='{self.check_in}', check_out='{self.check_out}')"
        )


class Account:
    def __init__(self, id: int, login: str, password: str, is_admin: bool = False):
        self.id = id
        self.login = login
        self.password = password
        self.is_admin = bool(is_admin)

    def to_dict(self):
        return {"id": self.id, "login": self.login, "is_admin": self.is_admin}

    def __repr__(self):
        return f"Account(id={self.id}, login='{self.login}', is_admin={self.is_admin})"


class Database:
    def __init__(self, path: str = "database.db"):
        self.path = path
        self._init_db()

    def _get_connection(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_db(self):
        with closing(self._get_connection()) as conn, conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS rooms (
                    room_number INTEGER PRIMARY KEY,
                    price_per_night INTEGER NOT NULL CHECK (price_per_night >= 0)
                )""")

            conn.execute("""
                CREATE TABLE IF NOT EXISTS reservations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    room_number INTEGER NOT NULL,
                    guest_name TEXT NOT NULL,
                    check_in TEXT NOT NULL,
                    check_out TEXT NOT NULL,
                    FOREIGN KEY (room_number) REFERENCES rooms(room_number) ON DELETE RESTRICT
                )""")

            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY,
                    login TEXT NOT NULL UNIQUE,
                    password TEXT NOT NULL,
                    is_admin INTEGER NOT NULL DEFAULT 0
                )""")

            conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS users_login_unique ON users(login)")

            conn.execute("""
                CREATE TABLE IF NOT EXISTS employees (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    position TEXT NOT NULL,
                    email TEXT NOT NULL DEFAULT '',
                    phone TEXT NOT NULL DEFAULT '',
                    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1))
                )""")

    @classmethod
    def connect(cls, path: str = "database.db"):
        return cls(path)

    # ---------- PRACOWNICY ----------

    @staticmethod
    def _employee_dict(row):
        if row is None:
            return None
        employee = dict(row)
        employee["active"] = bool(employee["active"])
        return employee

    def get_employees(self, include_inactive=False):
        query = "SELECT * FROM employees"
        if not include_inactive:
            query += " WHERE active = 1"
        query += " ORDER BY full_name COLLATE NOCASE, id"
        with closing(self._get_connection()) as conn:
            return [self._employee_dict(row) for row in conn.execute(query)]

    def get_employee(self, employee_id):
        with closing(self._get_connection()) as conn:
            row = conn.execute("SELECT * FROM employees WHERE id = ?", (employee_id,)).fetchone()
            return self._employee_dict(row)

    def add_employee(self, full_name, position, email="", phone=""):
        with closing(self._get_connection()) as conn, conn:
            cursor = conn.execute(
                "INSERT INTO employees (full_name, position, email, phone) VALUES (?, ?, ?, ?)",
                (full_name, position, email, phone),
            )
            employee_id = cursor.lastrowid
        return self.get_employee(employee_id)

    def update_employee(self, employee_id, full_name, position, email, phone, active):
        with closing(self._get_connection()) as conn, conn:
            conn.execute(
                "UPDATE employees SET full_name = ?, position = ?, email = ?, phone = ?, active = ? WHERE id = ?",
                (full_name, position, email, phone, int(active), employee_id),
            )
        return self.get_employee(employee_id)

    # ---------- POKOJE ----------

    def add_room(self, room_number: int, price_per_night: int) -> Room:
        with closing(self._get_connection()) as conn, conn:
            conn.execute(
                "INSERT INTO rooms (room_number, price_per_night) VALUES (?, ?)",
                (room_number, price_per_night),
            )
        return Room(room_number, price_per_night)

    def set_room_price(self, room_number: int, price_per_night: int) -> bool:
        with closing(self._get_connection()) as conn, conn:
            cursor = conn.execute(
                "UPDATE rooms SET price_per_night = ? WHERE room_number = ?",
                (price_per_night, room_number),
            )
            return cursor.rowcount > 0

    def get_room(self, room_number: int) -> Room | None:
        with closing(self._get_connection()) as conn:
            row = conn.execute(
                "SELECT room_number, price_per_night FROM rooms WHERE room_number = ?",
                (room_number,),
            ).fetchone()
            return Room(row["room_number"], row["price_per_night"]) if row else None

    def get_rooms(self, price_min=None, price_max=None, check_in=None, check_out=None) -> list[Room]:
        query = "SELECT room_number, price_per_night FROM rooms WHERE 1=1"
        params = []
        if price_min is not None:
            query += " AND price_per_night >= ?"
            params.append(price_min)
        if price_max is not None:
            query += " AND price_per_night <= ?"
            params.append(price_max)
        if check_in is not None and check_out is not None:
            query += """ AND NOT EXISTS (
                SELECT 1 FROM reservations r WHERE r.room_number = rooms.room_number
                AND r.check_in < ? AND r.check_out > ?
            )"""
            params.extend((check_out, check_in))
        query += " ORDER BY room_number"
        with closing(self._get_connection()) as conn:
            rows = conn.execute(query, params).fetchall()
            return [Room(r["room_number"], r["price_per_night"]) for r in rows]

    def get_available_rooms(self, check_in: str, check_out: str) -> list[Room]:
        with closing(self._get_connection()) as conn:
            rows = conn.execute(
                """
                SELECT rm.room_number, rm.price_per_night
                FROM rooms rm
                WHERE NOT EXISTS (
                    SELECT 1 FROM reservations r
                    WHERE r.room_number = rm.room_number
                      AND r.check_in < ?
                      AND r.check_out > ?
                )
                ORDER BY rm.room_number
                """,
                (check_out, check_in),
            ).fetchall()
            return [Room(r["room_number"], r["price_per_night"]) for r in rows]

    def get_room_status(self, room_number: int, now_iso: str) -> dict | None:
        room = self.get_room(room_number)
        if not room:
            return None

        with closing(self._get_connection()) as conn:
            current_row = conn.execute(
                """
                SELECT id, room_number, guest_name, check_in, check_out
                FROM reservations
                WHERE room_number = ?
                  AND check_in <= ?
                  AND check_out > ?
                ORDER BY check_in ASC
                LIMIT 1
                """,
                (room_number, now_iso, now_iso),
            ).fetchone()

            upcoming_rows = conn.execute(
                """
                SELECT id, room_number, guest_name, check_in, check_out
                FROM reservations
                WHERE room_number = ?
                  AND check_out > ?
                ORDER BY check_in ASC, id ASC
                """,
                (room_number, now_iso),
            ).fetchall()

            next_row = conn.execute(
                """
                SELECT id, room_number, guest_name, check_in, check_out
                FROM reservations
                WHERE room_number = ?
                  AND check_in > ?
                ORDER BY check_in ASC, id ASC
                LIMIT 1
                """,
                (room_number, now_iso),
            ).fetchone()

        current_res = (
            RoomReservation(
                id=current_row["id"],
                room_number=current_row["room_number"],
                guest_name=current_row["guest_name"],
                check_in=current_row["check_in"],
                check_out=current_row["check_out"],
                price_per_night=room.price_per_night,
            ).to_dict()
            if current_row
            else None
        )

        next_res = (
            RoomReservation(
                id=next_row["id"],
                room_number=next_row["room_number"],
                guest_name=next_row["guest_name"],
                check_in=next_row["check_in"],
                check_out=next_row["check_out"],
                price_per_night=room.price_per_night,
            ).to_dict()
            if next_row
            else None
        )

        upcoming_list = [
            RoomReservation(
                id=r["id"],
                room_number=r["room_number"],
                guest_name=r["guest_name"],
                check_in=r["check_in"],
                check_out=r["check_out"],
                price_per_night=room.price_per_night,
            ).to_dict()
            for r in upcoming_rows
        ]

        is_occupied = current_res is not None

        return {
            "room_number": room.room_number,
            "price_per_night": room.price_per_night / 100,
            "is_occupied": is_occupied,
            "status": "occupied" if is_occupied else "available",
            "occupied_until": current_res["check_out"] if current_res else None,
            "free_until": next_res["check_in"] if (not is_occupied and next_res) else None,
            "current_reservation": current_res,
            "next_reservation": next_res,
            "upcoming_reservations": upcoming_list,
        }

    def has_reservations(self, room_number: int) -> bool:
        with closing(self._get_connection()) as conn:
            row = conn.execute(
                "SELECT 1 FROM reservations WHERE room_number = ? LIMIT 1",
                (room_number,),
            ).fetchone()
            return row is not None

    def delete_room(self, room_number: int) -> bool:
        with closing(self._get_connection()) as conn, conn:
            cursor = conn.execute(
                "DELETE FROM rooms WHERE room_number = ?",
                (room_number,),
            )
            return cursor.rowcount > 0

    # ---------- REZERWACJE ----------

    def is_room_available(self, room_number: int, check_in: str, check_out: str) -> bool:
        with closing(self._get_connection()) as conn:
            cursor = conn.execute(
                """
                SELECT 1 FROM reservations
                WHERE room_number = ?
                  AND check_in < ?
                  AND check_out > ?
                LIMIT 1
                """,
                (room_number, check_out, check_in),
            )
            return cursor.fetchone() is None

    def add_reservation(
        self, room_number: int, guest_name: str, check_in: str, check_out: str
    ) -> RoomReservation:
        with closing(self._get_connection()) as conn, conn:
            cursor = conn.execute(
                """
                INSERT INTO reservations (room_number, guest_name, check_in, check_out)
                VALUES (?, ?, ?, ?)
                """,
                (room_number, guest_name, check_in, check_out),
            )
            return RoomReservation(
                room_number=room_number,
                guest_name=guest_name,
                check_in=check_in,
                check_out=check_out,
                id=cursor.lastrowid,
            )

    def delete_reservation(
        self, reservation_id: int | None = None, room_number: int | None = None
    ) -> bool:
        with closing(self._get_connection()) as conn, conn:
            if reservation_id is not None:
                cursor = conn.execute(
                    "DELETE FROM reservations WHERE id = ?",
                    (reservation_id,),
                )
            elif room_number is not None:
                cursor = conn.execute(
                    "DELETE FROM reservations WHERE room_number = ?",
                    (room_number,),
                )
            else:
                return False
            return cursor.rowcount > 0

    def find_reservation(
        self, room_number: int | None = None, guest_name: str = ""
    ) -> list[RoomReservation]:
        query = """
            SELECT r.id, r.room_number, r.guest_name, r.check_in, r.check_out, rm.price_per_night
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

        query += " ORDER BY r.check_in ASC, r.id ASC"

        with closing(self._get_connection()) as conn:
            cursor = conn.execute(query, params)
            rows = cursor.fetchall()
            return [
                RoomReservation(
                    id=row["id"],
                    room_number=row["room_number"],
                    guest_name=row["guest_name"],
                    check_in=row["check_in"],
                    check_out=row["check_out"],
                    price_per_night=row["price_per_night"],
                )
                for row in rows
            ]

    # ---------- KONTA ----------

    def add_account(self, id: int, acc_login: str, acc_password: str, is_admin: bool = False):
        with closing(self._get_connection()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            if conn.execute("SELECT 1 FROM users WHERE id = ? OR login = ?", (id, acc_login)).fetchone():
                raise ValueError("Account id or login already exists")
            password_hash = hashlib.md5(acc_password.encode()).hexdigest()
            admin_flag = 1 if is_admin else 0
            conn.execute(
                "INSERT INTO users (id, login, password, is_admin) VALUES (?, ?, ?, ?)",
                (id, acc_login, password_hash, admin_flag),
            )
            return Account(id, acc_login, acc_password, is_admin=bool(is_admin))

    def delete_account(self, id: int) -> bool:
        with closing(self._get_connection()) as conn, conn:
            cursor = conn.execute("DELETE FROM users WHERE id = ?", (id,))
            return cursor.rowcount > 0

    def get_accounts(self) -> list[Account]:
        with closing(self._get_connection()) as conn:
            cursor = conn.execute("SELECT id, login, is_admin FROM users")
            rows = cursor.fetchall()
            return [
                Account(
                    id=row["id"],
                    login=row["login"],
                    password="",
                    is_admin=bool(row["is_admin"]),
                )
                for row in rows
            ]

    def authentification(self, acc_login: str, acc_password: str) -> Account | None:
        with closing(self._get_connection()) as conn:
            hashed_password = hashlib.md5(acc_password.encode()).hexdigest()
            cursor = conn.execute(
                "SELECT id, login, password, is_admin FROM users WHERE login = ? AND password = ?",
                (acc_login, hashed_password),
            )
            row = cursor.fetchone()

            if row:
                return Account(
                    id=row["id"],
                    login=row["login"],
                    password=row["password"],
                    is_admin=bool(row["is_admin"]),
                )

            return None

import re
from datetime import datetime
from decimal import Decimal, InvalidOperation


def parse_bool(value) -> bool | None:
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
	return None


def parse_iso_datetime(value) -> datetime | None:
	if not isinstance(value, str):
		return None

	cleaned = value.strip()
	if not cleaned:
		return None

	try:
		parsed = datetime.fromisoformat(cleaned)
	except ValueError:
		return None

	if parsed.tzinfo is not None:
		# Store local-naive timestamps while preserving the offset-aware instant.
		return parsed.astimezone().replace(tzinfo=None)
	return parsed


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
	sqlite_integer_min = -(1 << 63)
	sqlite_integer_max = (1 << 63) - 1

	if isinstance(value, bool):
		return None
	if isinstance(value, int):
		parsed = value
	elif isinstance(value, str):
		cleaned = value.strip()
		if not re.fullmatch(r"[+-]?[0-9]+", cleaned):
			return None
		try:
			parsed = int(cleaned)
		except ValueError:
			return None
	else:
		return None

	if not sqlite_integer_min <= parsed <= sqlite_integer_max:
		return None
	return parsed

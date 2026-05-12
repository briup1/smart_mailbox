import re
from typing import Optional


CONTAINER_PATTERN = re.compile(r"^[A-Z]{4}\d{7}$")
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def validate_container_number(container: str) -> bool:
    return bool(CONTAINER_PATTERN.match(container.upper()))


def validate_date(date_str: str) -> bool:
    return bool(DATE_PATTERN.match(date_str))


def extract_container_numbers(text: str) -> list[str]:
    pattern = re.compile(r"\b[A-Z]{4}\d{7}\b", re.IGNORECASE)
    return [m.upper() for m in pattern.findall(text)]


def normalize_vessel_name(name: str) -> str:
    return " ".join(name.split()).strip().upper()


def parse_port_name(raw: str) -> str:
    raw = raw.strip()
    if "(" in raw:
        raw = raw.split("(")[0].strip()
    return raw.title()

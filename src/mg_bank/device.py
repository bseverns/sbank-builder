"""Device contract. No file-system side effects."""
import re
import string
from pathlib import Path

RATE = 22050
MAX_SECONDS = 240  # Conservative application policy; Bastl says approximately 4 min.
SYMBOLS = string.digits + string.ascii_uppercase
ADDRESS = re.compile(r"[A-Z][0-9A-Z]")
SAMPLE_FILE = re.compile(r"[0-9A-Z]{2}\.WAV")
BANKS = {"A": "Atmosphere", "B": "Bass", "C": "Mechanical", "D": "Drone",
         "E": "Environment", "G": "Glitch", "I": "Impact", "N": "Noise",
         "R": "Rhythm", "V": "Voice", "X": "Experimental"}


def check_address(address: str) -> str:
    if not ADDRESS.fullmatch(address):
        raise ValueError(f"Invalid imported sample address: {address!r} (use A0–ZZ)")
    return address


def allocate(bank: str, used: set[str]) -> str:
    if len(bank) != 1 or bank not in string.ascii_uppercase:
        raise ValueError("Bank must be one letter A–Z")
    for suffix in SYMBOLS:
        candidate = bank + suffix
        if candidate not in used:
            return candidate
    raise ValueError(f"Bank {bank} is full (36 addresses)")


def occupied_names(directory: Path) -> set[str]:
    if not directory.is_dir():
        raise ValueError(f"Not a directory: {directory}")
    return {p.stem.upper() for p in directory.iterdir()
            if SAMPLE_FILE.fullmatch(p.name.upper()) and ADDRESS.fullmatch(p.stem.upper())}

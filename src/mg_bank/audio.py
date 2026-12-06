"""FFmpeg adapter and byte-level PCM output contract."""
import hashlib
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path
from .device import RATE, MAX_SECONDS

EXTENSIONS = {".wav", ".aif", ".aiff", ".flac", ".mp3", ".ogg", ".m4a", ".aac", ".opus"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def executable(name: str) -> str:
    found = shutil.which(name)
    if not found:
        raise ValueError(f"{name} not found. Install FFmpeg (macOS: brew install ffmpeg).")
    return found


def inspect_wav(path: Path, bits: int | None = None) -> dict:
    with wave.open(str(path), "rb") as f:
        actual = f.getsampwidth() * 8
        n = f.getnframes()
        if (f.getcomptype() != "NONE" or f.getnchannels() != 1 or f.getframerate() != RATE
                or actual not in (8, 16) or (bits is not None and actual != bits)):
            raise ValueError(f"Noncompliant WAV: {path.name}")
        if not 0 < n <= RATE * MAX_SECONDS:
            raise ValueError(f"Empty sample or longer than {MAX_SECONDS}s: {path.name}")
        if len(f.readframes(n)) != n * f.getsampwidth():
            raise ValueError(f"Truncated PCM: {path.name}")
        return {"seconds": round(n / RATE, 6), "frames": n, "bits": actual,
                "rate": RATE, "channels": 1}


def convert(source: Path, output: Path, bits: int = 16) -> dict:
    if bits not in (8, 16):
        raise ValueError("Bit depth must be 8 or 16")
    # Decode at most 240 seconds + 1 output frame. Reject rather than silently trim.
    # A temporary raw stream lets Python emit a minimal RIFF/WAVE PCM header.
    codec, fmt = ("pcm_s16le", "s16le") if bits == 16 else ("pcm_u8", "u8")
    with tempfile.TemporaryDirectory() as temp:
        raw = Path(temp) / "decoded.raw"
        cmd = [executable("ffmpeg"), "-nostdin", "-v", "error", "-xerror", "-i", str(source),
               "-map", "0:a:0", "-ac", "1", "-ar", str(RATE), "-c:a", codec,
               "-t", str(MAX_SECONDS + 0.01), "-f", fmt, str(raw)]
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        data = raw.read_bytes()
        if len(data) > MAX_SECONDS * RATE * (bits // 8):
            raise ValueError(f"{source.name}: exceeds {MAX_SECONDS}s; trim source explicitly")
        if not data or len(data) % (bits // 8):
            raise ValueError(f"Empty or incomplete audio: {source.name}")
        with wave.open(str(output), "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(bits // 8)
            f.setframerate(RATE)
            f.writeframes(data)
    return inspect_wav(output, bits)


def audition(path: Path) -> None:
    subprocess.run([executable("ffplay"), "-autoexit", "-nodisp", "-loglevel", "error", str(path)], check=True)

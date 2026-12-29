from pathlib import Path
import os
from cryptography.fernet import Fernet

ROOT = Path(__file__).resolve().parents[1]
KEY_DIR = ROOT / "security" / "private"
KEY_FILE = KEY_DIR / "fernet.key"

def get_cipher():
    KEY_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(KEY_DIR, 0o700)

    if not KEY_FILE.exists():
        key = Fernet.generate_key()
        try:
            fd = os.open(
                str(KEY_FILE),
                os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                0o600
            )
            with os.fdopen(fd, "wb") as f:
                f.write(key)
        except FileExistsError:
            pass

    os.chmod(KEY_FILE, 0o600)
    return Fernet(KEY_FILE.read_bytes())

def encrypt_secret(secret):
    if not isinstance(secret, str) or not secret:
        raise ValueError("Secret must be a non-empty string")
    return get_cipher().encrypt(secret.encode()).decode()

def decrypt_secret(token):
    return get_cipher().decrypt(token.encode()).decode()

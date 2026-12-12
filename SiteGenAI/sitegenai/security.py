"""Utilitaires de sécurité SiteGenAI : scrypt, TOTP 2FA (RFC 6238), jetons HMAC, anti-XSS & anti-bruteforce."""

from __future__ import annotations

import base64
import hashlib
import hmac
import html
import os
import re
import secrets
import struct
import time
from typing import Any
from urllib.parse import quote, urlparse

SAFE_URL_SCHEMES = ("http", "https", "mailto", "tel")
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
MIN_ADMIN_PASSWORD_LENGTH = 12
MAX_UPLOAD_IMAGE_BYTES = 2 * 1024 * 1024


def constant_time_equals(a: str, b: str) -> bool:
    """Compare deux chaînes en temps constant pour prévenir les attaques temporelles."""
    return hmac.compare_digest(str(a or "").encode("utf-8"), str(b or "").encode("utf-8"))


def enforce_password_strength(password: str, min_len: int = MIN_ADMIN_PASSWORD_LENGTH) -> str | None:
    """Valide la robustesse d'un mot de passe administrateur (retourne un message d'erreur ou None)."""
    pw = str(password or "")
    if len(pw) < min_len:
        return f"Le mot de passe doit contenir au moins {min_len} caractères."
    if len(pw) > 256:
        return "Le mot de passe est trop long (256 caractères maximum)."
    return None


def get_trusted_client_ip(remote_addr: str | None, x_forwarded_for: str | None = None) -> str:
    """Retourne l'adresse IP client ; n'utilise X-Forwarded-For que si TRUSTED_PROXY est explicitement activé."""
    trust_proxy = os.environ.get("TRUSTED_PROXY", "").strip().lower() in ("1", "true", "yes")
    if trust_proxy and x_forwarded_for:
        first = x_forwarded_for.split(",")[0].strip()
        if first and len(first) <= 64:
            return first
    addr = str(remote_addr or "").strip()
    return addr[:64] if addr else "127.0.0.1"


def validate_uploaded_image(data: bytes, max_bytes: int = MAX_UPLOAD_IMAGE_BYTES) -> tuple[str, str]:
    """Valide une image uploadée uniquement par ses octets magiques (PNG, JPEG, GIF, WebP)."""
    if not data:
        raise ValueError("Fichier image vide.")
    if len(data) > max_bytes:
        raise ValueError(f"Image trop volumineuse (maximum {max_bytes // (1024 * 1024)} Mo).")
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png", "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg", "image/jpeg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return ".gif", "image/gif"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp", "image/webp"
    raise ValueError("Format d'image non autorisé. Formats acceptés : PNG, JPEG, WebP ou GIF.")


def safe_upload_target(uploads_root: str | os.PathLike[str], filename: str) -> str:
    """Résout un chemin d'upload en garantissant le confinement strict sous uploads_root."""
    from pathlib import Path

    root = Path(uploads_root).resolve()
    clean_name = Path(str(filename or "")).name
    if not clean_name or clean_name in (".", ".."):
        raise ValueError("Nom de fichier invalide.")
    target = (root / clean_name).resolve()
    target.relative_to(root)
    return str(target)


def is_valid_email(email: str) -> bool:
    """Valide un format d'adresse email standard."""
    return bool(email and len(email) <= 254 and EMAIL_RE.match(email.strip()))


def sanitize_url(raw: str, default: str = "#") -> str:
    """Autorise uniquement les URLs sûres (http/https/mailto/tel/ancre #/chemin relatif /)."""
    val = str(raw or "").strip()
    if not val:
        return default
    if val.startswith(("#", "/")):
        if val.startswith("//"):
            return default
        return val
    parsed = urlparse(val)
    if parsed.scheme and parsed.scheme.lower() not in SAFE_URL_SCHEMES:
        return default
    if not parsed.scheme:
        return val
    return val


def is_safe_url(raw: str) -> bool:
    """Retourne False si l'URL utilise un protocole dangereux (ex: javascript:, vbscript:, data:)."""
    val = str(raw or "").strip()
    if not val or val.startswith(("#", "/")):
        return not val.startswith("//")
    parsed = urlparse(val)
    if parsed.scheme:
        return parsed.scheme.lower() in SAFE_URL_SCHEMES
    return True


def escape_html(text: Any) -> str:
    """Échappe strictement les caractères HTML dangereux."""
    return html.escape(str(text or ""), quote=True)


def hash_password(password: str, salt: bytes | None = None) -> str:
    """Hache un mot de passe avec scrypt (n=16384, r=8, p=1) et sel aléatoire."""
    salt_bytes = salt or os.urandom(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt_bytes, n=16384, r=8, p=1)
    return base64.b64encode(salt_bytes).decode("ascii") + ":" + base64.b64encode(dk).decode("ascii")


def verify_password(password: str, stored_hash: str) -> bool:
    """Vérifie un mot de passe contre son empreinte scrypt en temps constant."""
    try:
        b64_salt, b64_dk = stored_hash.split(":", 1)
        salt_bytes = base64.b64decode(b64_salt)
        expected = base64.b64decode(b64_dk)
        actual = hashlib.scrypt(password.encode("utf-8"), salt=salt_bytes, n=16384, r=8, p=1)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def generate_totp_secret(length_bytes: int = 20) -> str:
    """Génère un secret Base32 pour l'authentification 2FA TOTP (RFC 6238)."""
    raw = secrets.token_bytes(length_bytes)
    return base64.b32encode(raw).decode("ascii").rstrip("=")


def _totp_at(secret_b32: str, counter: int, digits: int = 6) -> str:
    padded = secret_b32.strip().upper().replace(" ", "")
    while len(padded) % 8 != 0:
        padded += "="
    key = base64.b32decode(padded)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = (struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF) % (10 ** digits)
    return str(code_int).zfill(digits)


def totp_code(secret_b32: str, for_time: int | None = None, period: int = 30) -> str:
    """Calcule le code TOTP 6 chiffres à l'instant donné."""
    ts = int(time.time()) if for_time is None else int(for_time)
    return _totp_at(secret_b32, ts // period)


def verify_totp_step(
    secret_b32: str,
    code: str,
    last_used_step: int = -1,
    window: int = 1,
    for_time: int | None = None,
    period: int = 30,
) -> tuple[bool, int]:
    """Vérifie un code TOTP avec protection anti-rejeu (retourne (valide, step_accepte))."""
    cleaned = re.sub(r"\s+", "", str(code or ""))
    if not re.fullmatch(r"\d{6}", cleaned) or not secret_b32:
        return False, -1
    ts = int(time.time()) if for_time is None else int(for_time)
    current_step = ts // period
    try:
        for delta in range(-window, window + 1):
            step = current_step + delta
            if step <= int(last_used_step):
                continue
            expected = _totp_at(secret_b32, step)
            if hmac.compare_digest(cleaned, expected):
                return True, step
    except Exception:
        return False, -1
    return False, -1


def verify_totp(secret_b32: str, code: str, window: int = 1, for_time: int | None = None, period: int = 30) -> bool:
    """Vérifie un code TOTP avec une fenêtre de tolérance +/- window pas de 30s."""
    ok, _step = verify_totp_step(secret_b32, code, last_used_step=-1, window=window, for_time=for_time, period=period)
    return ok


def build_otpauth_uri(
    secret_b32: str,
    account_email: str = "",
    issuer: str = "SiteGenAI",
    email: str | None = None,
) -> str:
    """Construit l'URI otpauth:// compatible Google Authenticator, Authy et 1Password."""
    target_email = (email if email is not None else account_email).strip() or "admin@example.com"
    safe_issuer = quote(issuer.strip() or "SiteGenAI")
    safe_account = quote(target_email)
    return f"otpauth://totp/{safe_issuer}:{safe_account}?secret={secret_b32}&issuer={safe_issuer}&algorithm=SHA1&digits=6&period=30"


def issue_session_token(
    secret: bytes,
    user_id: int = 0,
    token_version: int = 1,
    email: str = "admin@local",
    role: str = "owner",
    session_version: int | None = None,
    ttl_sec: int | None = None,
    ttl_seconds: int = 43200,
) -> str:
    """Émet un jeton signé HMAC-SHA256 avec version de session pour révocation immédiate."""
    ttl = ttl_sec if ttl_sec is not None else ttl_seconds
    ver = session_version if session_version is not None else token_version
    exp = int(time.time()) + int(ttl)
    nonce = secrets.token_hex(8)
    safe_email = base64.urlsafe_b64encode(email.encode("utf-8")).decode("ascii")
    payload = f"{exp}:{nonce}:{int(user_id)}:{safe_email}:{role}:{int(ver)}".encode("utf-8")
    sig = hmac.new(secret, payload, hashlib.sha256).hexdigest()
    raw = f"{exp}:{nonce}:{int(user_id)}:{safe_email}:{role}:{int(ver)}:{sig}".encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii")


def verify_session_token(
    secret: bytes,
    token: str,
    min_version: int | None = None,
) -> dict[str, Any] | None:
    """Vérifie strictement la signature, l'expiration et la version d'un jeton à 7 champs."""
    try:
        decoded = base64.urlsafe_b64decode(str(token or "").encode("ascii")).decode("utf-8")
        parts = decoded.split(":")
        if len(parts) != 7:
            return None

        exp_str, nonce, uid_str, safe_email, role, ver_str, sig = parts
        if not nonce or not sig:
            return None
        uid = int(uid_str)
        exp = int(exp_str)
        if exp < int(time.time()):
            return None
        ver = int(ver_str)
        if min_version is not None and ver < int(min_version):
            return None
        payload = f"{exp_str}:{nonce}:{uid}:{safe_email}:{role}:{ver_str}".encode("utf-8")
        expected = hmac.new(secret, payload, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        email = base64.urlsafe_b64decode(safe_email.encode("ascii")).decode("utf-8")
        return {"uid": uid, "ver": ver, "email": email, "role": role, "version": ver, "exp": exp}
    except Exception:
        return None


def is_honeypot_triggered(payload: dict[str, Any]) -> bool:
    """Détecte les bots remplissant le champ piège caché (website_url / hp_field)."""
    for key in ("_hp", "website_hp", "company_hp"):
        val = str(payload.get(key, "") or "").strip()
        if val:
            return True
    return False

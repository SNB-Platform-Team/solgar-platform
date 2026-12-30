"""
accounts app — TOTP (iki faktorlu dogrulama) yardimcilari.

30.12.2026: admin paneli girisi icin ikinci faktor. Standart TOTP (RFC 6238),
Google Authenticator / Microsoft Authenticator ile uyumlu. pyotp kullanir.

Akis:
  1. Admin bir kullanici icin generate_secret() ile secret uretir ve
     provisioning_uri()'den QR gosterir (bir kez; secret cihaza eklenince
     tekrar gosterilmez).
  2. Kullanici uygulamadaki 6 haneli kodu girer; verify_code() dogrularsa
     totp_enabled = True yapilir.
  3. Sonraki admin girislerinde sifre dogruysa kod istenir; verify_code()
     geciyorsa giris tamamlanir.

Secret yalniz sunucuda (DB) tutulur. Kod dogrulamasi zaman-pencereli: saat
kaymasina karsi bir adim tolerans (valid_window=1).
"""

from __future__ import annotations

import pyotp

# Authenticator uygulamasinda hesabin yanINDA gorunecek yayinci adi.
ISSUER = "ForteMira"


def generate_secret() -> str:
    """Yeni bir base32 TOTP secret uretir."""
    return pyotp.random_base32()


def provisioning_uri(secret: str, account_name: str) -> str:
    """otpauth:// URI (QR'a gomulur). account_name genelde kullanici adi/eposta."""
    return pyotp.totp.TOTP(secret).provisioning_uri(
        name=account_name or "user", issuer_name=ISSUER
    )


def verify_code(secret: str, code: str) -> bool:
    """Girilen 6 haneli kodu dogrular. Bos secret/kod -> False.

    valid_window=1: onceki/sonraki 30 sn penceresini de kabul eder (saat
    kaymasi toleransi). Kod icindeki bosluk/tire temizlenir."""
    if not secret or not code:
        return False
    cleaned = str(code).replace(" ", "").replace("-", "").strip()
    if not cleaned.isdigit():
        return False
    try:
        return pyotp.TOTP(secret).verify(cleaned, valid_window=1)
    except Exception:
        return False

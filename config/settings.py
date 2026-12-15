"""
Solgar Internal Platform — Django settings.

Secrets are never hardcoded; they are read from the .env file via get_secret().
Database access goes through the Django ORM only — no raw SQL anywhere.
"""

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

BASE_DIR: Path = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

_SENTINEL = object()

def get_secret(key: str, default: Any = _SENTINEL) -> str:
    """
    Read a configuration value from the environment.

    Args:
        key: Environment variable name.
        default: Fallback value; if omitted, a missing key raises.

    Returns:
        The value as a string.

    Raises:
        KeyError: If the key is missing and no default was given.
    """
    value = os.environ.get(key)
    if value is not None:
        return value
    if default is _SENTINEL:
        raise KeyError(f"Missing required environment variable: {key}")
    return default

#  Core
SECRET_KEY: str = get_secret("DJANGO_SECRET_KEY")
DEBUG: bool = get_secret("DJANGO_DEBUG", "False") == "True"
ALLOWED_HOSTS: list[str] = [
    h.strip() for h in get_secret("ALLOWED_HOSTS", "").split(",") if h.strip()
]
# Azure App Service'in deploy/health-check prob'u, container'in ic IP'sine
# (ornek 169.254.x.x) istek atar; bu IP ALLOWED_HOSTS'ta olmadigi icin Django
# 400 doner ve deploy 'site baslamadi' diye duser. Cozum: ALLOWED_HOSTS'a IP
# eklemek YERINE, saglik-kontrolu YOLUNU host dogrulamasindan muaf tutan bir
# middleware (accounts.middleware.HealthCheckHostMiddleware) kullaniriz. Boylece
# gercek trafik (fortemira.org/.ru) siki host kontrolu altinda kalir; yalnizca
# bu yol muaf olur. Muaf tutulacak yol asagidaki ayarla belirlenir.
# Azure portalinda App Service -> Health check yolu bununla AYNI olmalidir.
HEALTH_CHECK_PATH: str = get_secret("HEALTH_CHECK_PATH", "/healthz/")

#  Applications
INSTALLED_APPS: list[str] = [
    "unfold",
    "unfold.contrib.filters",
    "unfold.contrib.forms",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "accounts",
    "employees",
    "authorization",
    "approvals",
    "sales",
    "rest_framework",
    "corsheaders"
]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
}

MIDDLEWARE: list[str] = [
    # EN USTTE: Azure saglik-kontrolu yolunu host dogrulamasindan once yakalar
    # (deploy prob'u container ic IP'sine Host basligi ile gelir; aksi halde
    # DisallowedHost -> 400 -> 'site baslamadi'). Sadece HEALTH_CHECK_PATH'i
    # kisa devre yapar; diger tum trafik normal ALLOWED_HOSTS kontrolunden gecer.
    "accounts.middleware.HealthCheckHostMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    # GUVENLIK: login brute-force kilidi. CSRF'ten sonra (CSRF gecerli
    # istekleri degerlendirsin), auth'tan once. /login/ ve /admin/login/
    # POST'larini IP+kullanici sayacindan gecirir.
    "accounts.middleware.LoginRateLimitMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "accounts.middleware.ActivityLogMiddleware",

]

ROOT_URLCONF: str = "config.urls"

TEMPLATES: list[dict[str, Any]] = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "authorization.context_processors.accessible_screens",
                "authorization.context_processors.accessible_screens",
                "approvals.context_processors.pending_approvals_count",
            ],
        },
    },
]

WSGI_APPLICATION: str = "config.wsgi.application"

# --- Connection pooling ---
# Cok-kullanicili ortamda (hedef: ~500 kullanici) her HTTP isteginde yeni DB
# baglantisi acmak pahalidir. CONN_MAX_AGE ile baglanti belirli sure canli
# tutulup yeniden kullanilir. 60 sn guvenli: Azure Entra token suresinden
# (saatler) cok kisa, dis sunucunun bosta-timeout'undan buyuk ihtimalle kisa.
DB_CONN_MAX_AGE: int = int(get_secret("DB_CONN_MAX_AGE", "60"))

# --- Database ---
# USE_AZURE_MYSQL=True  → Azure MySQL with Entra ID token auth (production)
# otherwise             → local Docker MySQL with a static password
USE_AZURE_MYSQL: bool = get_secret("USE_AZURE_MYSQL", "False") == "True"

# External reference database (solgar_tst on Olga's server) — read-only,
# feeds the product-category and geographic report filters.
# Azure App Service, bu degiskenleri EXTERNAL_DB_* isimleriyle sagliyor;
# lokal .env ise REFDB_* kullanabilir. Once EXTERNAL_DB_*, yoksa REFDB_* okunur.
def _ref_secret(ext_key: str, ref_key: str, default: str = "") -> str:
    """Prefer the Azure EXTERNAL_DB_* name, fall back to the local REFDB_* name."""
    val = os.environ.get(ext_key)
    if val is not None and val != "":
        return val
    return get_secret(ref_key, default)

REFERENCE_DB = {
    "ENGINE": "django.db.backends.mysql",
    "HOST": _ref_secret("EXTERNAL_DB_HOST", "REFDB_HOST", ""),
    "PORT": _ref_secret("EXTERNAL_DB_PORT", "REFDB_PORT", "3306"),
    "NAME": _ref_secret("EXTERNAL_DB_NAME", "REFDB_NAME", ""),
    "USER": _ref_secret("EXTERNAL_DB_USER", "REFDB_USER", ""),
    "PASSWORD": _ref_secret("EXTERNAL_DB_PASSWORD", "REFDB_PASSWORD", ""),
    "OPTIONS": {"charset": "utf8mb4"},
    "CONN_MAX_AGE": DB_CONN_MAX_AGE,
}

if USE_AZURE_MYSQL:
    DATABASES: dict[str, dict[str, Any]] = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": get_secret("DB_NAME"),
            "USER": get_secret("DB_USER"),
            "PASSWORD": "",  # injected as an Entra ID token by config.db_token
            "HOST": get_secret("DB_HOST"),
            "PORT": get_secret("DB_PORT", "3306"),
            "OPTIONS": {"charset": "utf8mb4", "ssl": {"ssl-mode": "REQUIRED"}},
            "CONN_MAX_AGE": DB_CONN_MAX_AGE,
        },
        "refdb": REFERENCE_DB,
    }
else:
    DATABASES: dict[str, dict[str, Any]] = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": get_secret("DB_NAME"),
            "USER": get_secret("DB_USER"),
            "PASSWORD": get_secret("DB_PASSWORD"),
            "HOST": get_secret("DB_HOST", "127.0.0.1"),
            "PORT": get_secret("DB_PORT", "3307"),
            "OPTIONS": {
                "charset": "utf8mb4",
            },
            "CONN_MAX_AGE": DB_CONN_MAX_AGE,
        },
        "refdb": REFERENCE_DB,
    }

DATABASE_ROUTERS = ["config.routers.ReferenceRouter"]

#  Custom user model
AUTH_USER_MODEL: str = "accounts.User"


# GUVENLIK NOTU: Rate-limit / hesap-kilitleme sayaclari bu cache'te tutulur.
# LocMemCache her gunicorn worker'inda AYRIDIR -> cok-worker'li prod'da
# sayaclar paylasilmaz ve brute-force korumasi guvenilmez olur. Bu yuzden
# REDIS_URL set edilmisse Redis kullanilir (tum worker'lar ayni sayaci gorur);
# yoksa LocMem'e duser (local dev / tek-worker). Azure'da REDIS_URL set edince
# kod degismeden Redis'e gecer.
_REDIS_URL: str = get_secret("REDIS_URL", "")
if _REDIS_URL:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": _REDIS_URL,
        }
    }
else:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "sono-cache",
            "OPTIONS": {"MAX_ENTRIES": 500},
        }
    }


#  Password validation
AUTH_PASSWORD_VALIDATORS: list[dict[str, str]] = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

#  Auth redirects
LOGIN_URL: str = "accounts:login"
LOGIN_REDIRECT_URL: str = "accounts:home"
LOGOUT_REDIRECT_URL: str = "accounts:login"

# --- Oturum guvenligi: hareketsizlik zaman asimi + tarayici kapaninca cikis ---
# GUVENLIK: Kullanici bir sure hicbir sey yapmazsa oturum dusmeli; ayrica
# tarayici kapaninca oturum bitmeli (ortak/paylasilan bilgisayarlarda onemli).
#   - SESSION_COOKIE_AGE: oturumun azami yasi (saniye). 30 dk = 1800.
#   - SESSION_SAVE_EVERY_REQUEST: her istekte oturum yeniden kaydedilir, boylece
#     sayac SIFIRLANIR. Sonuc: kullanici AKTIFSE oturum uzar; 30 dk HAREKETSIZ
#     kalirsa (istek gelmezse) oturum dolar -> "idle timeout" davranisi.
#   - SESSION_EXPIRE_AT_BROWSER_CLOSE: cerez oturum-cerezi olur; tarayici
#     kapaninca silinir -> yeniden acinca tekrar giris (ve Microsoft MFA) gerekir.
# Idle suresini degistirmek icin SESSION_IDLE_TIMEOUT_SECONDS env'ini ayarla.
SESSION_COOKIE_AGE: int = int(get_secret("SESSION_IDLE_TIMEOUT_SECONDS", "1800"))
SESSION_SAVE_EVERY_REQUEST: bool = True
SESSION_EXPIRE_AT_BROWSER_CLOSE: bool = True

#  reCAPTCHA v3 (disabled locally while keys are empty)
RECAPTCHA: dict[str, str] = {
    "SITE_KEY": get_secret("RECAPTCHA_SITE_KEY", ""),
    "SECRET_KEY": get_secret("RECAPTCHA_SECRET_KEY", ""),
    "MIN_SCORE": get_secret("RECAPTCHA_MIN_SCORE", "0.5"),
}
# GUVENLIK: CAPTCHA zorunlulugu (fail-closed).
# Onceden verify_recaptcha, SECRET_KEY bos oldugunda True donuyordu; prod'da
# anahtar set edilmezse CAPTCHA fiilen devre disi kaliyordu (pentest: "bos
# token'la gectim"). Artik:
#   - RECAPTCHA_ENFORCE=True  -> CAPTCHA ZORUNLU. Secret yoksa ya da token
#     bos/gecersizse login REDDEDILIR (fail-closed).
#   - RECAPTCHA_ENFORCE ayarlanmazsa: prod'da (DEBUG kapali) otomatik True,
#     local'de (DEBUG acik) False (gelistirme bloke olmasin).
# Boylece canlida anahtarin set edildigini varsayar; set edilmemisse giris
# acilmaz, sessizce bypass OLMAZ.
RECAPTCHA_ENFORCE: bool = (
    get_secret("RECAPTCHA_ENFORCE", "True" if not DEBUG else "False") == "True"
)

#  Azure AD (filled in when SSO is wired up)
AZURE_AD: dict[str, str] = {
    "CLIENT_ID": get_secret("AZURE_AD_CLIENT_ID", ""),
    "TENANT_ID": get_secret("AZURE_AD_TENANT_ID", ""),
    "CLIENT_SECRET": get_secret("AZURE_AD_CLIENT_SECRET", ""),
    "REDIRECT_URI": get_secret("AZURE_AD_REDIRECT_URI", ""),
}

#  Internationalization
LANGUAGE_CODE: str = "en-us"
TIME_ZONE: str = "Europe/Istanbul"
USE_I18N: bool = True
USE_TZ: bool = True

#  Static files
STATIC_URL: str = "/static/"
STATICFILES_DIRS: list[Path] = [BASE_DIR / "static"]
STATIC_ROOT: Path = BASE_DIR / "staticfiles"

STORAGES: dict[str, dict[str, str]] = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

DEFAULT_AUTO_FIELD: str = "django.db.models.BigAutoField"

# --- Production security (enabled only when DEBUG is off) ---
if not DEBUG:
    SECURE_SSL_REDIRECT: bool = True
    SESSION_COOKIE_SECURE: bool = True
    CSRF_COOKIE_SECURE: bool = True
    SECURE_HSTS_SECONDS: int = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS: bool = True
    SECURE_HSTS_PRELOAD: bool = True
    SECURE_PROXY_SSL_HEADER: tuple[str, str] = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_CONTENT_TYPE_NOSNIFF: bool = True
    X_FRAME_OPTIONS: str = "DENY"
    CSRF_TRUSTED_ORIGINS: list[str] = [
        f"https://{host}" for host in ALLOWED_HOSTS if host
    ]

# Load the Azure MySQL token injector (no-op unless USE_AZURE_MYSQL=True)
if USE_AZURE_MYSQL:
    import config.db_token  # noqa: F401
# ---------------------------------------------------------------------------
# SQL Server (1C stock data) - read-only, accessed via pymssql (not the ORM).
# Populated from environment variables so credentials stay out of the code.
# ---------------------------------------------------------------------------
SQLSERVER_CONFIG = {
    "HOST": get_secret("SQLSERVER_HOST", ""),
    "PORT": get_secret("SQLSERVER_PORT", "1433"),
    "USER": get_secret("SQLSERVER_USER", ""),
    "PASSWORD": get_secret("SQLSERVER_PASSWORD", ""),
    "NAME": get_secret("SQLSERVER_NAME", ""),
}


# --- CORS (React frontend erişimi) ---
CORS_ALLOWED_ORIGINS = [
    "http://127.0.0.1:5173",
    "http://localhost:5173",
    "http://127.0.0.1:3000",
    "http://localhost:3000",
]
CORS_ALLOW_CREDENTIALS = True

# --- CSRF trusted origins (React dev frontend) ---
# Dev'de React (localhost:5173) POST istekleri icin origin guveni.
# Production'da yukaridaki `if not DEBUG` blogundaki https origin'ler gecerli.
if DEBUG:
    CSRF_TRUSTED_ORIGINS = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


GEOCODE_PROVIDER = get_secret("GEOCODE_PROVIDER", "dadata")
DADATA_KEY = get_secret("DADATA_KEY", "")
DADATA_SECRET = get_secret("DADATA_SECRET", "")
YANDEX_GEOCODE_KEY = get_secret("YANDEX_GEOCODE_KEY", "")

# --- Logging ---
# Tum loglar stdout'a (console) yazilir; Azure App Service bunlari otomatik
# yakalar ve Portal > Log stream ile /home/LogFiles/ docker loglarinda gosterir.
# Upload hatalari (sales.pharmacy_upload / sales.depo_upload) try/except icinde
# _log.exception(...) ile tam traceback olarak buraya duser -> yonetici gorebilir.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "[{asctime}] {levelname} {name}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        # Django'nun kendi request hatalari (500'ler) da console'a dusesin.
        "django.request": {
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,
        },
        # Upload hata loglari (try/except icindeki _log.exception).
        "sales.pharmacy_upload": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
        "sales.depo_upload": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
    },
}


# --- Azure Blob Storage (ekipman fotograflari) ---
# Zafer tarafindan App Settings'e eklendi. Bos ise blob devre disi
# (sales.blob_storage.blob_configured() False doner).
AZURE_STORAGE_CONNECTION_STRING: str = get_secret("AZURE_STORAGE_CONNECTION_STRING", "")
AZURE_STORAGE_CONTAINER: str = get_secret("AZURE_STORAGE_CONTAINER", "equipment-photos")


# --- Unfold admin teması ---
# Tüm admin görünümü (sidebar dahil) buradan yönetilir. Renkler Tailwind
# ölçeğinde (50 en açık → 950 en koyu) RGB "r g b" formatında verilir.
# primary = vurgu rengi (teal/turkuaz). base  = nötr gri/zemin (soğuk slate).
# Bu paleti değiştirmek için tek yer burasıdır; templates/admin/*.html ve
# static/admin/css/solgar_admin.css yalnızca küçük eklemeler yapar.
UNFOLD = {
    "SITE_TITLE": "Solgar Platform",
    "SITE_HEADER": "Solgar Platform",
    "SHOW_HISTORY": True,
    "COLORS": {
        # Vurgu — teal (turkuaz). Butonlar, linkler, aktif menü, vurgular.
        "primary": {
            "50":  "240 253 250",
            "100": "204 251 241",
            "200": "153 246 228",
            "300": "94 234 212",
            "400": "45 212 191",
            "500": "20 184 166",
            "600": "13 148 136",
            "700": "15 118 110",
            "800": "17 94 89",
            "900": "19 78 74",
            "950": "4 47 46",
        },
        # Nötr zemin — soğuk slate. Sidebar, kart, kenarlık, metin tonları.
        "base": {
            "50":  "248 250 252",
            "100": "241 245 249",
            "200": "226 232 240",
            "300": "203 213 225",
            "400": "148 163 184",
            "500": "100 116 139",
            "600": "71 85 105",
            "700": "51 65 85",
            "800": "30 41 59",
            "900": "15 23 42",
            "950": "8 15 30",
        },
    },
}

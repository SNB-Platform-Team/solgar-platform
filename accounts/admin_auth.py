"""
accounts app — admin paneli (/admin/login/) icin guclendirilmis giris.

30.12.2026: Django admin'in varsayilan login formunda ne CAPTCHA ne de 2FA
vardi (pentest: admin brute-force ile alinmis). Bu modul /admin/login/'i
override eder ve su katmanlari ekler:

  1. reCAPTCHA v3 (login_view ile ayni verify_recaptcha; RECAPTCHA_ENFORCE'a
     gore fail-closed).
  2. TOTP ikinci faktor: kullanici totp_enabled ise sifre dogru olsa bile
     6 haneli kod istenir.

Brute-force hiz siniri zaten LoginRateLimitMiddleware tarafindan /admin/login/
POST'larina uygulaniyor; burada tekrar edilmez.

Tasarim: Django'nun AdminAuthenticationForm'u (is_staff vb. kontrolleri korur)
genisletilir. Akis iki asamalidir:
  - 1. asama: username + password (+ CAPTCHA). Dogruysa ve kullanicida 2FA
    varsa, oturuma gecici bir "2fa bekliyor" isareti konup kod ekrani gosterilir.
  - 2. asama: 6 haneli TOTP kodu. Dogruysa login tamamlanir.
Kod dogrulanana kadar login() CAGRILMAZ (yani oturum acilmaz).
"""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.contrib import admin, messages
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth import authenticate, login
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from . import ratelimit, totp
from .models import LoginLog, User
from .views import verify_recaptcha

# Oturumda 2FA bekleyen kullanicinin pk'sini tutan anahtar.
_PENDING_2FA_KEY = "admin_2fa_pending_user_pk"


@never_cache
@require_http_methods(["GET", "POST"])
def admin_login(request: HttpRequest) -> HttpResponse:
    """Guclendirilmis admin girisi (CAPTCHA + opsiyonel TOTP 2FA)."""
    # Zaten girisli ve yetkiliyse dogrudan admin'e.
    if request.user.is_authenticated and request.user.is_active and request.user.is_staff:
        return redirect(request.GET.get("next") or "admin:index")

    next_url = request.GET.get("next") or request.POST.get("next") or "/admin/"
    ctx: dict[str, Any] = {
        **admin.site.each_context(request),
        "title": "Вход в админку",
        "next": next_url,
        "recaptcha_site_key": settings.RECAPTCHA["SITE_KEY"],
    }

    # --- 2. ASAMA: 2FA kodu bekleniyor mu? --------------------------------
    pending_pk = request.session.get(_PENDING_2FA_KEY)
    if pending_pk and request.method == "POST" and "otp_code" in request.POST:
        user = User.objects.filter(pk=pending_pk).first()
        if user is None:
            request.session.pop(_PENDING_2FA_KEY, None)
            messages.error(request, "Сессия истекла. Войдите заново.")
            return redirect(request.path)

        code = request.POST.get("otp_code", "")
        if totp.verify_code(user.totp_secret, code):
            request.session.pop(_PENDING_2FA_KEY, None)
            ratelimit.reset(request, user.get_username())
            request._login_source = LoginLog.LoginSource.ADMIN
            login(request, user)
            return redirect(next_url)

        # Yanlis kod: deneme say ve kod ekranini tekrar goster.
        ratelimit.register_failure(request, user.get_username())
        messages.error(request, "Неверный код. Попробуйте ещё раз.")
        ctx["await_2fa"] = True
        return render(request, "admin/login_2fa.html", ctx)

    # --- 1. ASAMA: username + password (+ CAPTCHA) ------------------------
    if request.method == "POST":
        form = AdminAuthenticationForm(request, data=request.POST)
        username = (request.POST.get("username") or "").strip()

        # Kilit kontrolu (middleware de kontrol eder; burada mesaji netlestirir).
        if ratelimit.is_locked(request, username):
            messages.error(request, "Слишком много попыток входа. Попробуйте позже.")
            return render(request, "admin/login.html", ctx, status=429)

        # CAPTCHA (fail-closed).
        token = request.POST.get("recaptcha_token", "")
        if not verify_recaptcha(token, ratelimit.client_ip(request)):
            ratelimit.register_failure(request, username)
            messages.error(request, "Проверка reCAPTCHA не пройдена.")
            ctx["form"] = form
            return render(request, "admin/login.html", ctx)

        if form.is_valid():
            user = form.get_user()  # is_staff/active dogrulamasini form yapar

            # 2FA kuruluysa: henuz login() CAGIRMA; kod ekranina gec.
            if user.totp_enabled and user.totp_secret:
                request.session[_PENDING_2FA_KEY] = user.pk
                ctx["await_2fa"] = True
                return render(request, "admin/login_2fa.html", ctx)

            # 2FA yoksa dogrudan gir.
            ratelimit.reset(request, username)
            request._login_source = LoginLog.LoginSource.ADMIN
            login(request, user)
            return redirect(next_url)

        # Form gecersiz (yanlis kimlik / is_staff degil).
        ratelimit.register_failure(request, username)
        ctx["form"] = form
        return render(request, "admin/login.html", ctx)

    # GET
    ctx["form"] = AdminAuthenticationForm(request)
    return render(request, "admin/login.html", ctx)

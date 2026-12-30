"""accounts app — admin registration."""

import base64
import io

from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.urls import path, reverse
from django.utils.html import format_html

from . import totp
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin configuration for the custom User model."""

    list_display = ("username", "email", "user_type", "access_level", "country", "country_mode", "department", "is_enabled", "is_staff", "twofa_badge")
    list_filter = ("user_type", "country", "country_mode", "is_enabled", "is_staff", "is_active", "totp_enabled")
    search_fields = ("username", "email", "first_name", "last_name")
    actions = ("action_disable_2fa",)

    @admin.display(description="2FA", boolean=True, ordering="totp_enabled")
    def twofa_badge(self, obj):
        return obj.totp_enabled

    fieldsets = BaseUserAdmin.fieldsets + (
        (
            "Solgar Platform",
            {"fields": ("user_type", "access_level", "manager", "azure_object_id", "department", "phone", "is_enabled")},
        ),
        (
            "Ограничение по странам",
            {
                "fields": ("country", "country_mode", "allowed_countries"),
                "description": (
                    "Один страна: заполните «country», оставьте «Режим стран» = "
                    "«Нет». Несколько/кроме: «Режим стран» = «Только…»/«Все, "
                    "кроме…» и впишите список в «Разрешённые страны» (JSON-массив, "
                    "напр. [\"Belarusian\",\"Russia\",\"Ukraine\"]). is_staff "
                    "видит все страны."
                ),
            },
        ),
        (
            "Территория (territory_manager)",
            {
                "fields": ("allowed_districts", "allowed_regions"),
                "description": (
                    "Для пользователей уровня territory_manager: их территория. "
                    "«Разрешённые округа» — список district (напр. [\"South\"]); "
                    "«Разрешённые регионы» — список region (напр. "
                    "[\"Rostov\",\"Krasnodar\"]). Можно заполнить оба. Дашборд "
                    "территориального менеджера показывает только аптеки этой "
                    "территории."
                ),
            },
        ),
        (
            "Двухфакторная аутентификация (2FA / TOTP)",
            {
                "fields": ("totp_enabled", "twofa_setup_link"),
                "description": (
                    "2FA требуется только при входе в админку (/admin/). Вход "
                    "через Microsoft (SSO) её не использует. Чтобы включить: "
                    "нажмите «Настроить 2FA», отсканируйте QR в приложении "
                    "(Google/Microsoft Authenticator) и подтвердите кодом. "
                    "«totp_enabled» ставится автоматически после подтверждения."
                ),
            },
        ),
    )
    readonly_fields = ("twofa_setup_link",)

    def get_fieldsets(self, request, obj=None):
        """Yeni kullanici ekleme (obj=None) sayfasinda BaseUserAdmin'in
        add_fieldsets'i kullanilir (sade: username+password). 2FA/Solgar
        fieldset'leri yalniz mevcut kullanici DUZENLENIRKEN gosterilir; cunku
        twofa_setup_link pk ister."""
        if obj is None:
            return self.add_fieldsets
        return super().get_fieldsets(request, obj)

    @admin.display(description="Настройка 2FA")
    def twofa_setup_link(self, obj):
        """Kullanici duzenleme sayfasinda '2FA kur' baglantisi."""
        if obj is None or not obj.pk:
            return "— (сначала сохраните пользователя)"
        url = reverse("admin:accounts_user_setup_2fa", args=[obj.pk])
        label = "Перенастроить 2FA" if obj.totp_enabled else "Настроить 2FA"
        return format_html('<a class="button" href="{}">{}</a>', url, label)

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "<int:user_id>/setup-2fa/",
                self.admin_site.admin_view(self.setup_2fa_view),
                name="accounts_user_setup_2fa",
            ),
        ]
        return custom + urls

    def setup_2fa_view(self, request, user_id):
        """Bir kullanici icin TOTP secret uretir, QR gosterir ve kodla onaylar.

        GET: yeni (veya oturumda bekleyen) secret icin QR gosterir.
        POST: girilen kod dogruysa secret'i kaydeder ve totp_enabled=True yapar.
        Secret, onaylanana kadar yalniz oturumda tutulur (DB'ye yazilmaz)."""
        user = User.objects.filter(pk=user_id).first()
        if user is None:
            messages.error(request, "Пользователь не найден.")
            return HttpResponseRedirect(reverse("admin:accounts_user_changelist"))

        sess_key = f"setup_2fa_secret_{user_id}"

        if request.method == "POST":
            secret = request.session.get(sess_key, "")
            code = request.POST.get("otp_code", "")
            if secret and totp.verify_code(secret, code):
                user.totp_secret = secret
                user.totp_enabled = True
                user.save(update_fields=["totp_secret", "totp_enabled"])
                request.session.pop(sess_key, None)
                messages.success(
                    request, f"2FA включена для «{user.get_username()}».")
                return HttpResponseRedirect(
                    reverse("admin:accounts_user_change", args=[user_id]))
            messages.error(request, "Неверный код. Попробуйте ещё раз.")
            # secret oturumda kalir, ayni QR tekrar gosterilir.

        # Secret uret (oturumda yoksa) ve QR hazirla.
        secret = request.session.get(sess_key) or totp.generate_secret()
        request.session[sess_key] = secret
        uri = totp.provisioning_uri(secret, user.get_username() or user.email)

        qr_data_uri = _qr_png_data_uri(uri)

        ctx = {
            **self.admin_site.each_context(request),
            "title": f"Настройка 2FA — {user.get_username()}",
            "target_user": user,
            "secret": secret,
            "qr_data_uri": qr_data_uri,
            "opts": self.model._meta,
        }
        return render(request, "admin/setup_2fa.html", ctx)

    @admin.action(description="Отключить 2FA у выбранных пользователей")
    def action_disable_2fa(self, request, queryset):
        """Secili kullanicilarin 2FA'sini kapatir ve secret'i siler."""
        n = queryset.update(totp_enabled=False, totp_secret="")
        self.message_user(
            request, f"2FA отключена у {n} пользователь(ей).", messages.SUCCESS)


def _qr_png_data_uri(data: str) -> str:
    """Verilen metni QR PNG'ye cevirip base64 data-URI dondurur.

    qrcode kutuphanesi yoksa bos string doner (sablon secret'i metin olarak
    gostermeye duser)."""
    try:
        import qrcode
    except Exception:
        return ""
    img = qrcode.make(data)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode()
    return f"data:image/png;base64,{b64}"


from .models import LoginLog, ActivityLog

@admin.register(LoginLog)
class LoginLogAdmin(admin.ModelAdmin):
    """Read-only view of login / logout / failed-login audit records."""

    list_display = (
        "timestamp", "event_type", "source_label", "who", "ip_address",
        "short_agent",
    )
    list_filter = ("event_type", "login_source", "timestamp")
    search_fields = ("user__username", "username_tried", "ip_address")
    readonly_fields = (
        "user", "username_tried", "event_type", "login_source", "ip_address",
        "user_agent", "timestamp",
    )
    ordering = ("-timestamp",)
    list_per_page = 50
    date_hierarchy = "timestamp"

    @admin.display(description="Источник", ordering="login_source")
    def source_label(self, obj):
        """Giris kaynagini okunur gosterir (Microsoft / Пароль / Админка).
        LOGIN disi olaylarda (LOGOUT/FAILED) kaynak anlamli degilse '—'."""
        if obj.event_type != LoginLog.EventType.LOGIN:
            return "—"
        return obj.get_login_source_display()

    @admin.display(description="Пользователь / попытка")
    def who(self, obj):
        """Basarili girislerde kullanici; basarisizda denenen kullanici adi.

        Yanlis kullanici adi girildiginde user bos kalir; o zaman girilen adi
        gosteririz ki 'kim denedi' gorunur olsun."""
        if obj.user_id and obj.user:
            return obj.user.get_username()
        return obj.username_tried or "—"

    @admin.display(description="User agent")
    def short_agent(self, obj):
        ua = obj.user_agent or ""
        return (ua[:60] + "…") if len(ua) > 60 else ua

    def has_add_permission(self, request):
        """Logs are created by the system, not manually."""
        return False

    def has_change_permission(self, request, obj=None):
        """Loglar degistirilemez (salt-okunur)."""
        return False

@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    """Read-only admin view of user activity."""

    list_display = ("timestamp", "user", "action_type", "screen", "method", "path", "ip_address")
    list_filter = ("action_type", "method", "timestamp", "user")
    search_fields = ("user__username", "path", "screen", "detail")
    date_hierarchy = "timestamp"
    ordering = ("-timestamp",)
    list_per_page = 50

    def has_add_permission(self, request):
        """Activity logs are written by middleware, not added by hand."""
        return False

    def has_change_permission(self, request, obj=None):
        """Logs are immutable."""
        return False


# SOC (guvenlik) paneli admin'ini yukle — menude 'SOC Панель' gorunur,
# changelist ozel dashboard'a yonlendirir (accounts/soc_admin.py).
from . import soc_admin  # noqa: E402,F401

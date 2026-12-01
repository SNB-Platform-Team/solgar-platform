"""accounts app — admin registration."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin configuration for the custom User model."""

    list_display = ("username", "email", "user_type", "access_level", "country", "country_mode", "department", "is_enabled", "is_staff")
    list_filter = ("user_type", "country", "country_mode", "is_enabled", "is_staff", "is_active")
    search_fields = ("username", "email", "first_name", "last_name")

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
    )


from .models import LoginLog, ActivityLog

@admin.register(LoginLog)
class LoginLogAdmin(admin.ModelAdmin):
    """Read-only view of login / logout / failed-login audit records."""

    list_display = (
        "timestamp", "event_type", "who", "ip_address", "short_agent",
    )
    list_filter = ("event_type", "timestamp")
    search_fields = ("user__username", "username_tried", "ip_address")
    readonly_fields = (
        "user", "username_tried", "event_type", "ip_address",
        "user_agent", "timestamp",
    )
    ordering = ("-timestamp",)
    list_per_page = 50
    date_hierarchy = "timestamp"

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

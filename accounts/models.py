"""
accounts app — user model.

Extends AbstractUser with fields needed for Azure AD integration later.
All queries against this model go through the ORM.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models


class UserType(models.TextChoices):
    """Where the account comes from."""

    EMPLOYEE = "EMPLOYEE", "Employee (Azure AD)"
    LOCAL = "LOCAL", "Local Account"


class User(AbstractUser):
    """
    Solgar internal platform user.

    Local accounts sign in with a password. Employees signing in through
    Azure AD are matched by `azure_object_id` once SSO is enabled.
    """

    azure_object_id = models.CharField(
        "Azure Object ID",
        max_length=64,
        unique=True,
        null=True,
        blank=True,
        help_text="Azure AD 'oid' claim. Empty for local accounts.",
    )

    access_level = models.ForeignKey(
        "authorization.AccessLevel",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users",
        verbose_name="Access level",
    )

    manager = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="subordinates",
        verbose_name="Manager",
        help_text="This user's direct manager, for approval routing.",
    )

    user_type = models.CharField(
        "User Type",
        max_length=10,
        choices=UserType.choices,
        default=UserType.LOCAL,
    )
    department = models.CharField("Department", max_length=100, blank=True)
    phone = models.CharField("Phone", max_length=20, blank=True)
    country = models.CharField(
        "Country",
        max_length=45,
        blank=True,
        help_text="Tek ulke kisiti (eski alan, geriye uyumlu). Bos = tek-ulke "
                  "kisiti yok. is_staff ise tum ulkeler. Coklu kisit icin "
                  "allowed_countries + country_mode kullanin.",
    )
    # Coklu ulke kisiti (Olga: "su ulkeler haric" / "sadece su ulkeler").
    # allowed_countries = ulke adlari listesi (JSON); country_mode bunun
    # nasil yorumlanacagini soyler:
    #   "only"   -> SADECE listedeki ulkeler gorunur (ornek: sadece Kazakhistan)
    #   "except" -> listedeki ulkeler HARIC hepsi gorunur (ornek: BY/RU/UA haric)
    # allowed_countries bos VEYA country_mode "none" ise bu katman devre disi
    # ve eski tek-ulke 'country' alani (varsa) gecerli olur. is_staff her zaman
    # tum ulkeleri gorur (hicbir ulke kisiti uygulanmaz).
    class CountryMode(models.TextChoices):
        NONE = "none", "Нет (один country ниже)"
        ONLY = "only", "Только эти страны"
        EXCEPT = "except", "Все, кроме этих стран"

    allowed_countries = models.JSONField(
        "Разрешённые страны (список)",
        default=list,
        blank=True,
        help_text="Список названий стран (как в данных, напр. "
                  "['Belarusian','Russia','Ukraine']). Работает вместе с "
                  "country_mode.",
    )
    country_mode = models.CharField(
        "Режим стран",
        max_length=10,
        choices=CountryMode.choices,
        default=CountryMode.NONE,
        help_text="only = только allowed_countries; except = все, кроме "
                  "allowed_countries; none = использовать одно поле country.",
    )
    # Territory manager kapsami (teritori bolgesi). solgar_address_group
    # hiyerarsisi: district (buyuk: South, Ural, Volga, Siberia, Moscow...) ->
    # region (alt: Rostov, Krasnodar, Kazan...). territory_manager seviyesindeki
    # kullanicinin dashboard'u SADECE bu kapsamdaki eczaneleri gosterir.
    # allowed_districts bos VE allowed_regions bos ise kapsam yok demektir
    # (admin/is_staff tumunu gorur; sira disi bir TM icin bos = veri yok).
    # Ikisi birlikte kullanilabilir: district verilince o district'in TUM
    # region'lari; region verilince yalniz o region'lar. (Olga: ikisi de.)
    allowed_districts = models.JSONField(
        "Разрешённые округа (district, список)",
        default=list,
        blank=True,
        help_text="Список district'ов (как в solgar_address_group.district, "
                  "напр. ['South','Ural']). Для territory_manager: его "
                  "территория. Работает вместе с allowed_regions.",
    )
    allowed_regions = models.JSONField(
        "Разрешённые регионы (region, список)",
        default=list,
        blank=True,
        help_text="Список region'ов (как в solgar_address_group.region, "
                  "напр. ['Rostov','Krasnodar']). Для territory_manager: его "
                  "территория. Работает вместе с allowed_districts.",
    )
    is_enabled = models.BooleanField(
        "Is enabled",
        default=True,
        help_text="Disabled users cannot sign in.",
    )

    # --- Iki faktorlu dogrulama (TOTP) -------------------------------------
    # 30.12.2026: admin paneli girisi icin ikinci faktor. TOTP (Google
    # Authenticator / Microsoft Authenticator uyumlu). totp_enabled True ise
    # /admin/login/ sifre dogru olsa bile 6 haneli kod ister. Secret base32'dir
    # ve yalniz sunucuda tutulur; QR ile cihaza aktarilir. SSO (Microsoft)
    # girisi 2FA'yi Azure tarafinda yaptigi icin bu katmani atlar.
    totp_secret = models.CharField(
        "TOTP secret (base32)", max_length=64, blank=True, default="",
        help_text="pyotp base32 secret. Bos = 2FA kurulmamis.",
    )
    totp_enabled = models.BooleanField(
        "2FA (TOTP) включена", default=False,
        help_text="Включено = при входе в админку требуется код из приложения.",
    )

    created_at = models.DateTimeField("Created at", auto_now_add=True)
    updated_at = models.DateTimeField("Updated at", auto_now=True)

    class Meta:
        verbose_name = "User"
        verbose_name_plural = "Users"
        db_table = "accounts_user"

    def __str__(self) -> str:
        """Readable representation for admin and logs."""
        return f"{self.get_full_name() or self.username} ({self.get_user_type_display()})"


class LoginLog(models.Model):
    """Audit record of a user login or logout event."""

    class EventType(models.TextChoices):
        """Type of authentication event."""

        LOGIN = "LOGIN", "Вход"
        LOGOUT = "LOGOUT", "Выход"
        LOGIN_FAILED = "FAILED", "Неудачный вход"

    class LoginSource(models.TextChoices):
        """Girisin geldigi yol. 30.12.2026: admin panelde Microsoft (Azure SSO)
        girisini sifreyle (username/password) girisinden ayirabilmek icin
        eklendi. Eski kayitlar ve kaynagi bilinmeyen girisler UNKNOWN kalir."""

        PASSWORD = "PASSWORD", "Пароль"            # username + sifre (/login/)
        AZURE = "AZURE", "Microsoft (SSO)"         # Azure AD / Microsoft SSO
        ADMIN = "ADMIN", "Админка (пароль)"        # Django admin /admin/login/
        UNKNOWN = "UNKNOWN", "Неизвестно"          # eski/belirsiz

    # Basarisiz girislerde dogru kullanici bilinmeyebilir (yanlis kullanici
    # adi girildiginde user=None). Bu yuzden user null olabilir ve denenen
    # kullanici adi ayrica username_tried alaninda metin olarak tutulur.
    user = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="login_logs",
        verbose_name="User",
        null=True,
        blank=True,
    )
    username_tried = models.CharField(
        "Denenen kullanici adi", max_length=254, blank=True
    )
    event_type = models.CharField(
        "Event type", max_length=10, choices=EventType.choices
    )
    ip_address = models.GenericIPAddressField("IP address", null=True, blank=True)
    user_agent = models.CharField("User agent", max_length=300, blank=True)
    # Girisin geldigi yol (sifre / Microsoft SSO / admin). LOGIN olaylarinda
    # anlamli; LOGOUT ve FAILED icin UNKNOWN birakilabilir.
    login_source = models.CharField(
        "Источник входа",
        max_length=10,
        choices=LoginSource.choices,
        default=LoginSource.UNKNOWN,
    )
    timestamp = models.DateTimeField("Timestamp", auto_now_add=True)

    class Meta:
        verbose_name = "Login log"
        verbose_name_plural = "Login logs"
        db_table = "accounts_login_log"
        ordering = ["-timestamp"]

    def __str__(self) -> str:
        """Readable representation."""
        return f"{self.user} — {self.get_event_type_display()} — {self.timestamp}"

class ActivityLog(models.Model):
    """
    Records user activity across the platform: page views and actions
    (create/update/delete/report/upload). Populated automatically by
    ActivityLogMiddleware. Separate from LoginLog, which only tracks
    authentication events.
    """

    ACTION_CHOICES = [
        ("VIEW", "Просмотр"),        # sayfa goruntuleme (GET)
        ("CREATE", "Создание"),      # kayit ekleme
        ("UPDATE", "Изменение"),     # kayit guncelleme
        ("DELETE", "Удаление"),      # kayit silme
        ("REPORT", "Отчёт"),         # rapor calistirma
        ("UPLOAD", "Загрузка"),      # dosya yukleme
        ("ACTION", "Действие"),      # diger POST islemleri
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="activity_logs",
        verbose_name="Пользователь",
    )
    action_type = models.CharField(
        "Тип действия", max_length=12, choices=ACTION_CHOICES, default="VIEW"
    )
    screen = models.CharField("Экран", max_length=120, blank=True)
    path = models.CharField("Путь", max_length=255)
    method = models.CharField("Метод", max_length=8, blank=True)
    detail = models.CharField("Детали", max_length=255, blank=True)
    ip_address = models.GenericIPAddressField("IP-адрес", null=True, blank=True)
    timestamp = models.DateTimeField("Время", auto_now_add=True, db_index=True)
    # HTTP yanit kodu. Eskiden yalniz 2xx loglaniyordu; SOC paneli icin 403
    # (yetki ihlali) ve 500 (sistem hatasi) de kaydedilir. Eski satirlarda
    # NULL (o zaman tutulmuyordu); yeni satirlarda dolu. 2xx normal akista
    # bos birakilabilir (middleware sadece anlamli kodu yazar).
    status_code = models.PositiveSmallIntegerField(
        "HTTP-код", null=True, blank=True, db_index=True)

    class Meta:
        db_table = "accounts_activity_log"
        ordering = ["-timestamp"]
        verbose_name = "Журнал активности"
        verbose_name_plural = "Журнал активности"

    def __str__(self):
        return f"{self.user} · {self.action_type} · {self.screen or self.path}"


class SocPanel(LoginLog):
    """SOC (Security Operations) paneli — admin menusunde gorunmesi icin
    PROXY model. Kendi DB tablosu YOKTUR (LoginLog'un proxy'si); yalnizca
    admin changelist'ini ozel bir guvenlik dashboard'una yonlendirmek icin
    var. Veri LoginLog + ActivityLog'tan CANLI okunur (yeni tablo/migration
    yok). Bkz. accounts/soc_admin.py."""

    class Meta:
        proxy = True
        verbose_name = "SOC Панель"
        verbose_name_plural = "SOC Панель (безопасность)"

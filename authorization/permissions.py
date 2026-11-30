"""
authorization app — DRF permission classes for screen-based API access.

Mirrors the @require_screen view decorator, but for Django REST Framework
API views. Attach one screen code to an endpoint; a user may call it only
if their access level includes that screen (superusers bypass).

Usage (function-based DRF view):

    from authorization.permissions import HasScreen

    @api_view(["GET"])
    @permission_classes([HasScreen("PHARMACY")])
    def pharmacy_api(request):
        ...

Note: `permission_classes` expects classes, not instances. `HasScreen(code)`
returns a dynamically built subclass (a class), so it plugs in directly.
"""

from rest_framework.permissions import BasePermission


def _user_screen_codes(user) -> set:
    """Return the set of active screen codes this user can access.

    Superusers implicitly get everything. A user with an access level gets
    that level's active screens. Anyone else gets an empty set. Mirrors
    authorization.context_processors.accessible_screens."""
    if not user or not user.is_authenticated:
        return set()
    if user.is_superuser:
        from .models import Screen
        return set(
            Screen.objects.filter(is_active=True).values_list("code", flat=True)
        )
    level = getattr(user, "access_level", None)
    if level is None:
        return set()
    return level.screen_codes()


def HasScreen(screen_code: str):
    """Build a DRF permission class requiring `screen_code`.

    Returns a BasePermission subclass so it can be passed straight into
    @permission_classes([...])."""

    class _HasScreen(BasePermission):
        message = "У вас нет доступа к этому разделу."
        required_screen = screen_code

        def has_permission(self, request, view) -> bool:
            user = getattr(request, "user", None)
            if not user or not user.is_authenticated:
                return False
            if user.is_superuser:
                return True
            return screen_code in _user_screen_codes(user)

    _HasScreen.__name__ = f"HasScreen_{screen_code}"
    return _HasScreen


def HasAnyScreen(*screen_codes: str):
    """Build a DRF permission class requiring ANY of `screen_codes`.

    Kullanici verilen ekranlardan EN AZ BIRINE erisebiliyorsa gecer. Ortak
    araclar icin: ornek 'Найти адрес' (geocode) hem Doktor hem Apteka ekraninda
    kullanilir; o yuzden DOCTOR *veya* PHARMACY yeten biri cagirabilmeli —
    tek-ekran HasScreen('DOCTOR') sadece eczane yetkisi olan medrep'i 403'le
    engelliyordu."""

    codes = tuple(screen_codes)

    class _HasAnyScreen(BasePermission):
        message = "У вас нет доступа к этому разделу."
        required_screens = codes

        def has_permission(self, request, view) -> bool:
            user = getattr(request, "user", None)
            if not user or not user.is_authenticated:
                return False
            if user.is_superuser:
                return True
            have = _user_screen_codes(user)
            return any(c in have for c in codes)

    _HasAnyScreen.__name__ = "HasAnyScreen_" + "_".join(codes)
    return _HasAnyScreen


class IsSuperOrStaff(BasePermission):
    """Sadece superuser ya da is_staff (admin/menecer) erisebilir.

    Henuz hazir olmayan/gelistirilmekte olan bolumleri (ornek: Оборудование)
    gecici olarak yalniz yoneticilere acmak icin. Ekran yetkisi (HasScreen)
    yetmez; acikca is_staff/is_superuser gerekir."""

    message = "Этот раздел временно доступен только администраторам."

    def has_permission(self, request, view) -> bool:
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            return False
        return bool(getattr(user, "is_superuser", False)
                    or getattr(user, "is_staff", False))


# Оборудование (ekipman) DEMO: ozellik henuz demo asamasinda, sadece bu iki
# hesap ekleyip/cikartip gorebilsin — diger kullanicilar (admin/menecer dahil)
# goremesin. Mail adresleri kucuk harfe cevrilip karsilastirilir. Demo bitince
# bu liste genisletilir ya da endpoint'ler HasScreen'e dondurulur.
EQUIPMENT_DEMO_EMAILS = frozenset({
    "ofedorova@solgarvitamin.ru",
    "ccevik@solgarvitamin.ru",
    # Yonetici (iki hesabi da: hangisiyle girerse Оборудование'yi gorsun).
    "hkayakutlu@solgarvitamin.ru",
    "h.kayakutlu@aztekteknoloji.com",
    # 30.11.2026: territory_manager saha ekibine acildi (Оборудование'yi
    # tablodan secip ekle/duzenle/sil yapabilsinler). Email whitelist ile
    # secici erisim; demo bitince HasScreen('EQUIPMENT') desenine donulebilir.
    "tmulinova@solgarvitamin.ru",
    "vsergeenkova@naturesbounty.ru",
    "asaltikov@solgarvitamin.ru",
    "ynechaeva@solgarvitamin.ru",
    "dikbolov@naturesbounty.ru",
    "iomilaeva@solgarvitamin.ru",
    "sreshneva@solgarvitamin.ru",
    "akiseleva@solgarvitamin.ru",
    "vstepanova@solgarvitamin.ru",
    "dselivanova@solgarvitamin.ru",
    "mchumak@solgarvitamin.ru",
    "atikhomirova@solgarvitamin.ru",
    "ishcherbatykh@solgarvitamin.ru",
    "tdrozdova@solgarvitamin.ru",
    "ymrasova@solgarvitamin.ru",
    "smarchenkov@solgarvitamin.ru",
})


class IsEquipmentDemoUser(BasePermission):
    """Оборудование demo: yalniz EQUIPMENT_DEMO_EMAILS'deki hesaplar erisebilir.

    is_staff/is_superuser TEK BASINA yetmez — demo kasten yalniz Olga ve
    Caner'e aciktir. (Superuser'a yine de izin verilir ki yonetim/bakim
    kilitlenmesin.)"""

    message = "Раздел «Оборудование» пока доступен только в демо-режиме."

    def has_permission(self, request, view) -> bool:
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            return False
        if getattr(user, "is_superuser", False):
            return True
        email = (getattr(user, "email", "") or "").strip().lower()
        return email in EQUIPMENT_DEMO_EMAILS

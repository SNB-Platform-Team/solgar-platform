"""
SOC (Security Operations Center) paneli — Django admin icinde CANLI guvenlik
dashboard'u.

Veri yeni bir tablo tutmaz: her acilista LoginLog + ActivityLog'tan son
24s / 7g pencereleri hesaplanir (timestamp indexli -> hizli). Gosterilen:
  - Durum kartlari (basarisiz giris, brute-force IP, yeni IP, veri hareketi)
  - Kritik uyari (brute-force suphesi -> kirmizi kart)
  - Grafikler (Chart.js CDN): gunluk basarisiz giris trendi, saatlik dagilim
  - Tablolar: son basarisiz girisler, brute-force IP'leri, yeni IP girisleri,
    son veri hareketi (upload/delete/export)

NOT: 403/500 izleme bu MVP'de YOK (ActivityLog status_code tutmuyor).
Bildirim (Telegram) sonra ayni veriden eklenir. Periyodik ozet de sonra.
"""

from datetime import timedelta

from django.contrib import admin
from django.db.models import Count
from django.template.response import TemplateResponse
from django.utils import timezone

from .models import SocPanel, LoginLog, ActivityLog


# --- Esikler (sonra admin'den ayarlanabilir yapilabilir) ---
BRUTE_FORCE_FAILS = 5          # ayni IP'den bu kadar+ basarisiz = brute-force suphesi
BRUTE_FORCE_WINDOW_H = 24      # kac saatlik pencerede
OFF_HOURS = range(0, 6)        # calisma saati disi (MSK 00:00-05:59)
NEW_IP_LOOKBACK_DAYS = 30      # "yeni IP": son 30 gunde o hesapta hic gorulmemis


def _since(hours=None, days=None):
    now = timezone.now()
    if days is not None:
        return now - timedelta(days=days)
    return now - timedelta(hours=hours or 24)


def _brute_force_ips(since):
    """since'ten beri IP basina basarisiz giris sayisi >= esik olanlar."""
    qs = (
        LoginLog.objects
        .filter(event_type="FAILED", timestamp__gte=since,
                ip_address__isnull=False)
        .values("ip_address")
        .annotate(fails=Count("id"))
        .filter(fails__gte=BRUTE_FORCE_FAILS)
        .order_by("-fails")
    )
    return list(qs)


def _new_ip_logins(since, lookback_days=NEW_IP_LOOKBACK_DAYS):
    """since'ten beri BASARILI girisler; o kullanicinin onceki
    lookback penceresinde HIC kullanmadigi IP'den geldiyse 'yeni IP'.
    (user bazli; user=None olan basarisizlar haric.)"""
    prior_start = _since(days=lookback_days)
    recent = (
        LoginLog.objects
        .filter(event_type="LOGIN", timestamp__gte=since,
                user__isnull=False, ip_address__isnull=False)
        .select_related("user")
        .order_by("-timestamp")
    )
    out = []
    # Her (user, ip) icin, since ONCESI o kullanici+ip gorulmus mu?
    seen_cache = {}
    for ev in recent[:500]:  # makul ust sinir
        key = (ev.user_id, ev.ip_address)
        if key not in seen_cache:
            seen_cache[key] = (
                LoginLog.objects
                .filter(user_id=ev.user_id, ip_address=ev.ip_address,
                        timestamp__gte=prior_start, timestamp__lt=since)
                .exists()
            )
        if not seen_cache[key]:   # once gorulmemis -> yeni IP
            out.append(ev)
    return out


def _off_hours_logins(since):
    """since'ten beri calisma saati disi (gece) basarili girisler."""
    out = []
    qs = (
        LoginLog.objects
        .filter(event_type="LOGIN", timestamp__gte=since)
        .select_related("user")
        .order_by("-timestamp")
    )
    for ev in qs[:500]:
        local = timezone.localtime(ev.timestamp)
        if local.hour in OFF_HOURS:
            out.append(ev)
    return out


def _daily_failed_trend(days=14):
    """Son N gun icin gunluk basarisiz giris sayisi (grafik verisi)."""
    since = _since(days=days)
    rows = (
        LoginLog.objects
        .filter(event_type="FAILED", timestamp__gte=since)
        .order_by("timestamp")
        .values_list("timestamp", flat=True)
    )
    buckets = {}
    for ts in rows:
        d = timezone.localtime(ts).date().isoformat()
        buckets[d] = buckets.get(d, 0) + 1
    # tum gunleri sirala (bos gunler 0)
    labels, data = [], []
    start = timezone.localtime(since).date()
    today = timezone.localtime().date()
    cur = start
    while cur <= today:
        k = cur.isoformat()
        labels.append(k[5:])  # MM-DD
        data.append(buckets.get(k, 0))
        cur += timedelta(days=1)
    return labels, data


def _hourly_login_dist(days=7):
    """Son N gunde saatlik giris dagilimi (0-23) — gece anomalisi gorunur."""
    since = _since(days=days)
    rows = (
        LoginLog.objects
        .filter(event_type="LOGIN", timestamp__gte=since)
        .values_list("timestamp", flat=True)
    )
    hours = [0] * 24
    for ts in rows:
        hours[timezone.localtime(ts).hour] += 1
    return [f"{h:02d}" for h in range(24)], hours


# --- Risk skoru agirliklari (sinyal basina puan) ---
RISK_W = {
    "failed": 2,      # her basarisiz giris
    "new_ip": 15,     # yeni IP'den giris (ele gecirme sinyali — agir)
    "off_hours": 5,   # gece saati basarili giris
    "forbidden": 8,   # 403 denemesi (yetki zorlama)
    "delete": 3,      # kayit silme
    "export": 1,      # export (veri cekme)
}
RISK_HIGH = 40        # bu ve ustu -> YUKSEK
RISK_MED = 15         # bu ve ustu -> ORTA


def _risk_scores(days=7, top=10):
    """Kullanici bazli risk skoru (son N gun). Sinyaller RISK_W ile puanlanir;
    her kullanici icin toplanip en yuksekten siralanir. Donen: en riskli 'top'
    kullanicinin [{user, score, level, breakdown}] listesi. user=None olan
    (anonim basarisiz) satirlar bir hesaba atfedilemedigi icin bu skora
    girmez — onlar brute-force/IP tablolarinda zaten gorunur."""
    since = _since(days=days)
    scores = {}   # user_id -> {username, failed, new_ip, off_hours, forbidden, delete, export}

    def _slot(uid, uname):
        if uid not in scores:
            scores[uid] = {"username": uname, "failed": 0, "new_ip": 0,
                           "off_hours": 0, "forbidden": 0, "delete": 0,
                           "export": 0}
        return scores[uid]

    # Basarisiz girisler (user dolu olanlar)
    for ev in (LoginLog.objects.filter(event_type="FAILED", timestamp__gte=since,
                                       user__isnull=False)
               .select_related("user")):
        _slot(ev.user_id, ev.user.username)["failed"] += 1

    # Yeni IP girisleri
    for ev in _new_ip_logins(since):
        _slot(ev.user_id, ev.user.username)["new_ip"] += 1

    # Gece girisleri
    for ev in _off_hours_logins(since):
        if ev.user_id:
            _slot(ev.user_id, ev.user.username)["off_hours"] += 1

    # 403 denemeleri
    for a in (ActivityLog.objects.filter(status_code=403, timestamp__gte=since,
                                         user__isnull=False)
              .select_related("user")):
        _slot(a.user_id, a.user.username)["forbidden"] += 1

    # Silme + export
    for a in (ActivityLog.objects.filter(timestamp__gte=since, user__isnull=False)
              .filter(action_type="DELETE").select_related("user")):
        _slot(a.user_id, a.user.username)["delete"] += 1
    for a in (ActivityLog.objects.filter(timestamp__gte=since, user__isnull=False,
                                         path__contains="/export/")
              .select_related("user")):
        _slot(a.user_id, a.user.username)["export"] += 1

    out = []
    for uid, s in scores.items():
        score = (s["failed"] * RISK_W["failed"]
                 + s["new_ip"] * RISK_W["new_ip"]
                 + s["off_hours"] * RISK_W["off_hours"]
                 + s["forbidden"] * RISK_W["forbidden"]
                 + s["delete"] * RISK_W["delete"]
                 + s["export"] * RISK_W["export"])
        if score <= 0:
            continue
        level = "high" if score >= RISK_HIGH else ("med" if score >= RISK_MED else "low")
        # Okunur kirilim (sadece dolu sinyaller)
        parts = []
        if s["failed"]:    parts.append(f"{s['failed']} неуд.входов")
        if s["new_ip"]:    parts.append(f"{s['new_ip']} нов.IP")
        if s["off_hours"]: parts.append(f"{s['off_hours']} ночью")
        if s["forbidden"]: parts.append(f"{s['forbidden']} отказ 403")
        if s["delete"]:    parts.append(f"{s['delete']} удал.")
        if s["export"]:    parts.append(f"{s['export']} экспорт")
        out.append({
            "username": s["username"],
            "score": score,
            "level": level,
            "breakdown": ", ".join(parts),
        })
    out.sort(key=lambda x: x["score"], reverse=True)
    return out[:top]


def _access_violations(since, limit=30):
    """403 yaniti alan istekler — yetki ihlali denemeleri. status_code=403
    middleware tarafindan yazilir (eski satirlarda NULL, gorunmez)."""
    qs = (
        ActivityLog.objects
        .filter(timestamp__gte=since, status_code=403)
        .select_related("user")
        .order_by("-timestamp")
    )
    return [{
        "user": getattr(a.user, "username", None) or "—",
        "path": a.path or "",
        "screen": a.screen or "",
        "method": a.method or "",
        "ip": a.ip_address or "",
        "time": timezone.localtime(a.timestamp),
    } for a in qs[:limit]]


def _server_errors(since, limit=30):
    """500 yaniti alan istekler — sistem hatalari. Deploy/kod sorunu erken
    gorunur (ornek: migration unutulunca tum site 500 verir)."""
    qs = (
        ActivityLog.objects
        .filter(timestamp__gte=since, status_code=500)
        .select_related("user")
        .order_by("-timestamp")
    )
    return [{
        "user": getattr(a.user, "username", None) or "—",
        "path": a.path or "",
        "method": a.method or "",
        "ip": a.ip_address or "",
        "time": timezone.localtime(a.timestamp),
    } for a in qs[:limit]]


def _top_error_paths(since, limit=10):
    """En cok 500 veren path'ler (hangi endpoint patliyor)."""
    qs = (
        ActivityLog.objects
        .filter(timestamp__gte=since, status_code=500)
        .values("path")
        .annotate(n=Count("id"))
        .order_by("-n")[:limit]
    )
    return list(qs)


def _recent_data_moves(since, limit=40):
    """Son veri hareketi: UPLOAD / DELETE + export (path'te /export/)."""
    qs = (
        ActivityLog.objects
        .filter(timestamp__gte=since)
        .select_related("user")
        .order_by("-timestamp")
    )
    out = []
    for a in qs[:300]:
        is_export = "/export/" in (a.path or "")
        if a.action_type in ("UPLOAD", "DELETE", "CREATE") or is_export:
            out.append({
                "user": getattr(a.user, "username", None) or "—",
                "action": "EXPORT" if is_export else a.action_type,
                "screen": a.screen or "",
                "path": a.path or "",
                "ip": a.ip_address or "",
                "time": timezone.localtime(a.timestamp),
            })
        if len(out) >= limit:
            break
    return out


# --- Veri hareketi periyot filtresi (24s / 7g / 30g) ---
# SOC panelindeki "Движение данных" bolumu artik secilebilir pencere kullanir.
# Giris/brute-force kartlari GERCEK-ZAMANLI guvenlik sinyali oldugu icin 24s
# sabit kalir; yalniz veri-hareketi bolumu bu filtreye uyar (?dm_period=).
DM_PERIODS = {
    "24h": {"label": "24 часа", "hours": 24, "days": None},
    "7d":  {"label": "7 дней",  "hours": None, "days": 7},
    "30d": {"label": "30 дней", "hours": None, "days": 30},
}
DM_PERIOD_DEFAULT = "24h"


def _data_movement(period_key):
    """Secili pencere icin veri-hareketi ozeti: загрузки/удаления/экспорт/
    создания sayilari + detay tablosu. period_key DM_PERIODS anahtari."""
    pk = period_key if period_key in DM_PERIODS else DM_PERIOD_DEFAULT
    spec = DM_PERIODS[pk]
    since = _since(hours=spec["hours"], days=spec["days"])

    base = ActivityLog.objects.filter(timestamp__gte=since)
    uploads = base.filter(action_type="UPLOAD").count()
    deletes = base.filter(action_type="DELETE").count()
    creates = base.filter(action_type="CREATE").count()
    # export: action_type REPORT/VIEW olabilir ama path'te /export/ var -> ayri say.
    exports = base.filter(path__contains="/export/").count()

    # Pencere buyudukce tabloyu biraz daha uzun goster (30g'de daha cok satir).
    tbl_limit = 40 if pk == "24h" else (80 if pk == "7d" else 150)

    return {
        "period": pk,
        "period_label": spec["label"],
        "periods": [{"key": k, "label": v["label"]} for k, v in DM_PERIODS.items()],
        "uploads": uploads,
        "deletes": deletes,
        "creates": creates,
        "exports": exports,
        "total": uploads + deletes + creates + exports,
        "rows": _recent_data_moves(since, limit=tbl_limit),
    }


def _soc_context(dm_period=DM_PERIOD_DEFAULT):
    """Paneldeki tum verileri hesapla (CANLI). dm_period: veri-hareketi
    bolumunun zaman penceresi (24h/7d/30d); diger kartlar 24s sabit."""
    s24 = _since(hours=24)
    s7d = _since(days=7)

    failed_24 = LoginLog.objects.filter(
        event_type="FAILED", timestamp__gte=s24).count()
    failed_7d = LoginLog.objects.filter(
        event_type="FAILED", timestamp__gte=s7d).count()
    bf = _brute_force_ips(_since(hours=BRUTE_FORCE_WINDOW_H))
    new_ips = _new_ip_logins(s24)
    off_hours = _off_hours_logins(s24)

    uploads_24 = ActivityLog.objects.filter(
        action_type="UPLOAD", timestamp__gte=s24).count()
    deletes_24 = ActivityLog.objects.filter(
        action_type="DELETE", timestamp__gte=s24).count()

    # 403 (yetki ihlali) + 500 (sistem hatasi) — status_code middleware'den.
    forbidden_24 = ActivityLog.objects.filter(
        status_code=403, timestamp__gte=s24).count()
    errors_24 = ActivityLog.objects.filter(
        status_code=500, timestamp__gte=s24).count()
    access_violations = _access_violations(s24)
    server_errors = _server_errors(s24)
    top_error_paths = _top_error_paths(s7d)

    recent_failed = (
        LoginLog.objects.filter(event_type="FAILED")
        .select_related("user").order_by("-timestamp")[:25]
    )

    trend_labels, trend_data = _daily_failed_trend(14)
    hour_labels, hour_data = _hourly_login_dist(7)

    # Risk skorlari (son 7 gun) — en riskli hesaplar
    risk_scores = _risk_scores(days=7, top=10)

    # Kritik uyari metinleri (kirmizi kart)
    alerts = []
    if bf:
        total = sum(b["fails"] for b in bf)
        alerts.append(
            f"Подозрение на подбор пароля: {len(bf)} IP с "
            f"{total}+ неудачными входами за {BRUTE_FORCE_WINDOW_H}ч."
        )
    if new_ips:
        alerts.append(f"Входы с новых IP за 24ч: {len(new_ips)}.")
    if errors_24:
        alerts.append(
            f"Ошибки сервера (500) за 24ч: {errors_24}. "
            f"Проверьте деплой/логи."
        )
    if forbidden_24:
        alerts.append(
            f"Отказы доступа (403) за 24ч: {forbidden_24} — попытки доступа "
            f"без прав."
        )
    # Yuksek riskli hesap uyarisi (en tepedeki hesap high ise)
    if risk_scores and risk_scores[0]["level"] == "high":
        top_r = risk_scores[0]
        alerts.append(
            f"Учётная запись высокого риска: «{top_r['username']}» "
            f"(риск-балл {top_r['score']}). {top_r['breakdown']}."
        )

    return {
        "kpi": {
            "failed_24": failed_24,
            "failed_7d": failed_7d,
            "brute_force_ips": len(bf),
            "new_ips": len(new_ips),
            "off_hours": len(off_hours),
            "uploads_24": uploads_24,
            "deletes_24": deletes_24,
            "forbidden_24": forbidden_24,
            "errors_24": errors_24,
        },
        "alerts": alerts,
        "risk_scores": risk_scores,
        "risk_high": sum(1 for r in risk_scores if r["level"] == "high"),
        "risk_med": sum(1 for r in risk_scores if r["level"] == "med"),
        "brute_force": bf[:20],
        "new_ip_logins": new_ips[:20],
        "off_hours_logins": off_hours[:20],
        "recent_failed": recent_failed,
        "data_movement": _data_movement(dm_period),
        "access_violations": access_violations,
        "server_errors": server_errors,
        "top_error_paths": top_error_paths,
        "trend_labels": trend_labels,
        "trend_data": trend_data,
        "hour_labels": hour_labels,
        "hour_data": hour_data,
        "brute_fail_threshold": BRUTE_FORCE_FAILS,
    }


@admin.register(SocPanel)
class SocPanelAdmin(admin.ModelAdmin):
    """Menude 'SOC Панель' olarak gorunur; changelist yerine ozel guvenlik
    dashboard'u gosterir. Salt-okunur, kayit ekleme/degistirme kapali."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        # Listeyi (dashboard) staff gorebilsin; obj-degistirme yok.
        return request.user.is_active and request.user.is_staff

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        import json as _json
        # Veri-hareketi bolumu icin secili periyot (?dm_period=24h/7d/30d).
        dm_period = (request.GET.get("dm_period") or DM_PERIOD_DEFAULT).strip()
        if dm_period not in DM_PERIODS:
            dm_period = DM_PERIOD_DEFAULT
        ctx = {
            **self.admin_site.each_context(request),
            "title": "SOC Панель — безопасность",
            "soc": _soc_context(dm_period=dm_period),
        }
        soc = ctx["soc"]
        # Chart.js verilerini JSON olarak template'e gec.
        ctx["trend_labels_json"] = _json.dumps(soc["trend_labels"])
        ctx["trend_data_json"] = _json.dumps(soc["trend_data"])
        ctx["hour_labels_json"] = _json.dumps(soc["hour_labels"])
        ctx["hour_data_json"] = _json.dumps(soc["hour_data"])
        return TemplateResponse(request, "admin/soc_panel.html", ctx)

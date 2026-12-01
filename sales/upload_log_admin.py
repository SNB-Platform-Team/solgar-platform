"""Загрузки — yukleme gecmisi paneli (SOC paneliyle ayni desen).

Her dosya yuklemesi bir batch_id tasir. Bu panel SalesRecord ve
DistributorRecord'u batch_id'ye gore gruplayarak her yuklemeyi TEK satir
olarak ozetler: kim, ne zaman, hangi tip, hangi set (zincir/distributor),
hangi rapor tarihi, hangi ulke, kac satir, onaylanmis mi.

Yeni tablo/migration YOK — mevcut kayitlardan canli hesaplanir.
Batch_id bos olan eski kayitlar 'tek parti' gibi degerlendirilemeyecegi
icin, batch_id bos olanlar gun+kullanici+zincir'e gore gruplanir (fallback).
"""

from collections import defaultdict
from datetime import timedelta

from django.contrib import admin
from django.db.models import Count, Min, Max
from django.template.response import TemplateResponse
from django.utils import timezone

from .models import UploadLog, SalesRecord, DistributorRecord


# Kac gunluk gecmis gosterilsin (varsayilan pencere).
UPLOAD_LOOKBACK_DAYS = 60
# Panelde en fazla kac batch satiri listelensin.
MAX_ROWS = 300


def _fmt_dates(dates):
    """Rapor tarihleri kumesini okunur araliga cevirir."""
    ds = sorted(d for d in dates if d)
    if not ds:
        return "—"
    if len(ds) == 1:
        return ds[0].strftime("%d.%m.%Y")
    return f"{ds[0].strftime('%d.%m.%Y')} – {ds[-1].strftime('%d.%m.%Y')}"


def _sales_batches(since):
    """SalesRecord'u batch_id'ye gore grupla. Eczane + zincir satislari.
    batch_id bos olanlar (eski/tek-seferlik) gun+kullanici+zincir anahtarina
    duser, boylece yine makul bir 'yukleme' satiri olusur."""
    rows = (
        SalesRecord.objects
        .filter(created_at__gte=since)
        .values("batch_id", "chain_name", "country", "uploaded_by",
                "uploaded_by__username", "is_confirmed")
        .annotate(
            n=Count("id"),
            first_at=Min("created_at"),
            last_at=Max("created_at"),
            rd_min=Min("report_date"),
            rd_max=Max("report_date"),
        )
    )
    out = []
    for r in rows:
        bid = r["batch_id"] or ""
        # Anahtar: batch varsa batch; yoksa gun+kullanici+zincir
        if bid:
            key = ("S", bid)
        else:
            day = r["first_at"].date() if r["first_at"] else None
            key = ("S", f"{day}|{r['uploaded_by']}|{r['chain_name']}")
        out.append({
            "key": key,
            "kind": "Продажи",            # eczane/zincir satis
            "set_name": r["chain_name"] or "—",
            "country": r["country"] or "—",
            "user": r["uploaded_by__username"] or "—",
            "at": r["first_at"],
            "report": _fmt_dates([r["rd_min"], r["rd_max"]]),
            "n": r["n"],
            "confirmed": r["is_confirmed"],
            "batch_id": bid,
        })
    return out


def _distributor_batches(since):
    """DistributorRecord'u batch_id'ye gore grupla."""
    rows = (
        DistributorRecord.objects
        .filter(created_at__gte=since)
        .values("batch_id", "distributor", "country", "uploaded_by",
                "uploaded_by__username", "is_confirmed")
        .annotate(
            n=Count("id"),
            first_at=Min("created_at"),
            bd_min=Min("begin_date"),
            ed_max=Max("end_date"),
        )
    )
    out = []
    for r in rows:
        bid = r["batch_id"] or ""
        if bid:
            key = ("D", bid)
        else:
            day = r["first_at"].date() if r["first_at"] else None
            key = ("D", f"{day}|{r['uploaded_by']}|{r['distributor']}")
        out.append({
            "key": key,
            "kind": "Дистрибьютор",
            "set_name": r["distributor"] or "—",
            "country": r["country"] or "—",
            "user": r["uploaded_by__username"] or "—",
            "at": r["first_at"],
            "report": _fmt_dates([r["bd_min"], r["ed_max"]]),
            "n": r["n"],
            "confirmed": r["is_confirmed"],
            "batch_id": bid,
        })
    return out


def _all_batches(since):
    """Iki kaynagi birlestir, en yeni yukleme ustte olacak sekilde sirala."""
    rows = _sales_batches(since) + _distributor_batches(since)
    rows.sort(key=lambda x: (x["at"] or timezone.now()), reverse=True)
    return rows


def _upload_context():
    """Panel verisi (canli)."""
    since = timezone.now() - timedelta(days=UPLOAD_LOOKBACK_DAYS)
    s24 = timezone.now() - timedelta(hours=24)
    s7d = timezone.now() - timedelta(days=7)

    batches = _all_batches(since)

    # KPI'lar
    uploads_24 = sum(1 for b in batches if b["at"] and b["at"] >= s24)
    uploads_7d = sum(1 for b in batches if b["at"] and b["at"] >= s7d)
    pending = sum(1 for b in batches if not b["confirmed"])
    rows_24 = sum(b["n"] for b in batches if b["at"] and b["at"] >= s24)

    # En aktif yukleyici (7g) — batch sayisina gore
    by_user = defaultdict(int)
    for b in batches:
        if b["at"] and b["at"] >= s7d:
            by_user[b["user"]] += 1
    top_user = max(by_user.items(), key=lambda kv: kv[1]) if by_user else None

    # Zincir/set bazli 7g ozet (en cok yuklenen setler)
    by_set = defaultdict(int)
    for b in batches:
        if b["at"] and b["at"] >= s7d:
            by_set[b["set_name"]] += 1
    top_sets = sorted(by_set.items(), key=lambda kv: kv[1], reverse=True)[:10]

    return {
        "kpi": {
            "uploads_24": uploads_24,
            "uploads_7d": uploads_7d,
            "pending": pending,
            "rows_24": rows_24,
            "top_user": top_user[0] if top_user else "—",
            "top_user_n": top_user[1] if top_user else 0,
        },
        "batches": batches[:MAX_ROWS],
        "top_sets": top_sets,
        "lookback_days": UPLOAD_LOOKBACK_DAYS,
        "shown": min(len(batches), MAX_ROWS),
        "total": len(batches),
    }


@admin.register(UploadLog)
class UploadLogAdmin(admin.ModelAdmin):
    """Menude 'Загрузки (история)' olarak gorunur; changelist yerine ozel
    yukleme-gecmisi dashboard'u gosterir. Salt-okunur."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return request.user.is_active and request.user.is_staff

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        ctx = {
            **self.admin_site.each_context(request),
            "title": "Загрузки — история",
            "ul": _upload_context(),
        }
        return TemplateResponse(request, "admin/upload_log.html", ctx)

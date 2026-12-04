"""Загрузки — yukleme gecmisi paneli (KALICI UploadHistory tablosundan).

Her basarili onayda api.py `_record_upload_history` bir UploadHistory satiri
yazar (eczane satis/stok ve distributor). Onizleme tablolari (SalesRecord/
DistributorRecord) onay sonrasi SILINDIGI icin gecmis orada tutulamaz; bu
panel kalici tablodan okudugu icin TUM yuklemeleri eksiksiz gosterir.

Filtreler: tip (Продажи/Сток/Дистрибьютор), kullanici. Sayfalama DB tarafinda
(LIMIT/OFFSET) — buyuk gecmiste bile hafif.
"""

from collections import defaultdict
from datetime import timedelta

from django.contrib import admin
from django.template.response import TemplateResponse
from django.utils import timezone

from .models import UploadLog, UploadHistory


PAGE_SIZE = 25     # tabloda sayfa basina satir
KIND_LABELS = {"SALES": "Продажи", "STOCK": "Сток", "DISTR": "Дистрибьютор"}


def _fmt_range(a, b):
    """Rapor tarih araligini okunur yap."""
    if not a and not b:
        return "—"
    if a and b and a != b:
        return f"{a:%d.%m.%Y} – {b:%d.%m.%Y}"
    d = a or b
    return f"{d:%d.%m.%Y}"


def _upload_context(kind="", user_id="", page=1):
    """Panel verisi — KALICI UploadHistory'den, filtre + sayfalama DB'de."""
    now = timezone.now()
    s24 = now - timedelta(hours=24)
    s7d = now - timedelta(days=7)

    # KPI'lar — tum gecmis uzerinden (filtreden bagimsiz), hepsi DB count.
    base = UploadHistory.objects.all()
    uploads_24 = base.filter(created_at__gte=s24).count()
    uploads_7d = base.filter(created_at__gte=s7d).count()
    rows_24 = sum(
        base.filter(created_at__gte=s24).values_list("row_count", flat=True)
    )
    total_all = base.count()

    # En aktif yukleyici (7g)
    by_user = defaultdict(int)
    for uname in (base.filter(created_at__gte=s7d, uploaded_by__isnull=False)
                  .values_list("uploaded_by__username", flat=True)):
        by_user[uname] += 1
    top_user = max(by_user.items(), key=lambda kv: kv[1]) if by_user else None

    # En cok yuklenen setler (7g)
    by_set = defaultdict(int)
    for sname in base.filter(created_at__gte=s7d).values_list("set_name", flat=True):
        by_set[sname or "—"] += 1
    top_sets = sorted(by_set.items(), key=lambda kv: kv[1], reverse=True)[:10]

    # --- Tablo (filtre + sayfalama, DB tarafinda) ---
    qs = base.select_related("uploaded_by")
    if kind in KIND_LABELS:
        qs = qs.filter(kind=kind)
    if user_id:
        try:
            qs = qs.filter(uploaded_by_id=int(user_id))
        except (ValueError, TypeError):
            user_id = ""
    qs = qs.order_by("-created_at")

    total_filtered = qs.count()
    num_pages = max(1, (total_filtered + PAGE_SIZE - 1) // PAGE_SIZE)
    try:
        page = int(page)
    except (ValueError, TypeError):
        page = 1
    page = max(1, min(page, num_pages))
    off = (page - 1) * PAGE_SIZE

    rows = []
    for h in qs[off:off + PAGE_SIZE]:
        rows.append({
            "kind": h.get_kind_display(),
            "set_name": h.set_name or "—",
            "country": h.country or "—",
            "user": getattr(h.uploaded_by, "username", None) or "—",
            "at": timezone.localtime(h.created_at),
            "report": _fmt_range(h.report_from, h.report_to),
            "n": h.row_count,
            "batch_id": h.batch_id or "",
        })

    # Dropdown kullanici secenekleri (gecmiste yuklemesi olanlar)
    user_opts = list(
        base.filter(uploaded_by__isnull=False)
        .values_list("uploaded_by_id", "uploaded_by__username")
        .distinct().order_by("uploaded_by__username")
    )

    # Sayfalama icin filtreleri koruyan query-string
    qs_keep = ""
    if kind:
        qs_keep += f"&ul_kind={kind}"
    if user_id:
        qs_keep += f"&ul_user={user_id}"

    return {
        "kpi": {
            "uploads_24": uploads_24,
            "uploads_7d": uploads_7d,
            "rows_24": rows_24,
            "total_all": total_all,
            "top_user": top_user[0] if top_user else "—",
            "top_user_n": top_user[1] if top_user else 0,
        },
        "top_sets": top_sets,
        "rows": rows,
        # filtre durumu + secenekler
        "kind": kind,
        "kind_opts": [{"key": k, "label": v} for k, v in KIND_LABELS.items()],
        "user_id": str(user_id),
        "user_opts": [{"id": uid, "name": uname} for uid, uname in user_opts],
        # sayfalama
        "page": page,
        "num_pages": num_pages,
        "total_filtered": total_filtered,
        "page_size": PAGE_SIZE,
        "has_prev": page > 1,
        "has_next": page < num_pages,
        "prev_page": page - 1,
        "next_page": page + 1,
        "qs_keep": qs_keep,
        "page_range": list(range(1, num_pages + 1)) if num_pages <= 12 else None,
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
        kind = (request.GET.get("ul_kind") or "").strip().upper()
        if kind not in KIND_LABELS:
            kind = ""
        user_id = (request.GET.get("ul_user") or "").strip()
        page = request.GET.get("ul_page") or 1
        ctx = {
            **self.admin_site.each_context(request),
            "title": "Загрузки — история",
            "ul": _upload_context(kind=kind, user_id=user_id, page=page),
        }
        return TemplateResponse(request, "admin/upload_log.html", ctx)

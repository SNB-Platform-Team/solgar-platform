"""
sales app — business logic for parsing and classifying chain sales files.

The parser reads a chain Excel export, locates the header row by column
names, extracts each product line, and classifies it as Solgar or Bounty
by inspecting the product name. This mirrors the logic of the legacy
desktop parser but is written for openpyxl.
"""

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any

from openpyxl import load_workbook

from .models import SalesRecord

# Keywords that classify a product by its name (case-insensitive).
SOLGAR_KEYWORDS = ("солгар", "solgar", "Solgar", "SOLGAR", "Solgar vitamin") #if there's no any key, then return Solgar

@dataclass
class ParsedRow:
    """One parsed product line, before saving."""

    product_name: str
    brand: str
    pharmacy: str
    city: str
    count: int
    amount: Decimal
    remaining_count: int
    remaining_amount: Decimal

@dataclass
class ParseResult:
    """Outcome of parsing a file: rows plus computed totals."""

    rows: list[ParsedRow] = field(default_factory=list)
    solgar_count: int = 0
    solgar_amount: Decimal = Decimal("0")
    bounty_count: int = 0
    bounty_amount: Decimal = Decimal("0")
    product_types: int = 0

    @property
    def total_rows(self) -> int:
        """Number of parsed rows."""
        return len(self.rows)     

class SalesParseError(Exception):
    """Raised when a file cannot be parsed (e.g. header not found)."""
#admin panelden
class ChainParser:                                                      
    """
    Single parametric parser for all chains/distributors.

    Instead of one parser per chain, this reads a ChainDefinition (column 
    mapping, orientation, country) and parses accordingly. Adding a chain
    means adding a ChainDefinition row, not new code.
    """

    def __init__(self, definition) -> None:
        """
        Args:
            definition: A ChainDefinition instance describing this chain.
        """
        self.definition = definition
        self.column_map = definition.column_map or {}

    def classify(self, product_name: str) -> str:
        """
        Classify a product by its name using the active BrandDefinition
        records. Active brands are checked in priority order; the first
        whose keyword appears in the name wins. If none match, the default
        brand is used. Fully parametric — no brand is hard-coded.

        ISTISNA (Olga 18.11.2026): urun adinda NEREDE olursa olsun 'Остео' /
        'Osteo' geciyorsa marka HER ZAMAN OS'tur — urun adinda 'Нэйчес Баунти'
        gecse bile (orn. "Нэйчес Баунти Остео Би-Флекс таб.№120" -> OS, BN degil).
        Bu kural kesindir, bu yuzden BrandDefinition priority/keyword
        taramasindan ONCE, sabit olarak uygulanir. Donen kod: varsa DB'deki
        OS-kodlu BrandDefinition'un kodu, yoksa duz 'OS'.
        """
        name = product_name.lower()
        for apo in ("’", "‘", "`", "'"):
            name = name.replace(apo, "")

        brands = self._active_brands()

        # --- Остео/Osteo -> HER ZAMAN OS (DB taramasindan once, kesin kural) ---
        if "остео" in name or "osteo" in name:
            for brand in brands:
                if str(brand.code).upper() == "OS":
                    return brand.code
            return "OS"

        default_code = SalesRecord.Brand.SOLGAR  # fallback if no default set
        for brand in brands:
            if brand.is_default:
                default_code = brand.code
            for kw in brand.keywords:
                if kw and str(kw).lower() in name:
                    return brand.code

        return default_code

    def _active_brands(self):
        """
        Return active brand definitions in priority order, cached on the
        instance so we hit the database once per file, not once per row.
        """
        if not hasattr(self, "_brands_cache"):
            from .models import BrandDefinition

            self._brands_cache = list(
                BrandDefinition.objects.filter(is_active=True).order_by("priority", "name")
            )
        return self._brands_cache

    def _to_int(self, value) -> int:
        """Best-effort convert a cell value to int; 0 on failure."""
        if value is None or value == "":
            return 0
        try:
            s = str(value).replace(",", ".").strip()
            return int(float(s))
        except (ValueError, TypeError):
            return 0

    def _to_decimal(self, value) -> Decimal:
        """Best-effort convert a cell value to Decimal; 0 on failure."""
        if value is None or value == "":
            return Decimal("0")
        try:
            s = str(value).replace(",", ".").strip()
            return Decimal(s).quantize(Decimal("0.01"))
        except (InvalidOperation, ValueError, TypeError):
            return Decimal("0")

    def _read_sheet(self, file_obj, filename: str = "") -> list[list]:
        
        name = (filename or getattr(file_obj, "name", "")).lower()

        if name.endswith(".xls"): 
            try:
                import xlrd

                file_obj.seek(0)
                data = file_obj.read()
                book = xlrd.open_workbook(file_contents=data)
                sheet = book.sheet_by_index(0)
                return [
                    [sheet.cell_value(r, c) for c in range(sheet.ncols)]
                    for r in range(sheet.nrows)
                ]
            except ImportError as exc:
                raise SalesParseError("Для чтения .xls требуется xlrd.") from exc
            except Exception as exc:
                raise SalesParseError(f"Не удалось открыть .xls: {exc}") from exc
        else:
            try:
                file_obj.seek(0)
                wb = load_workbook(file_obj, data_only=True, read_only=True)
            except Exception as exc:
                raise SalesParseError(f"Не удалось открыть файл: {exc}") from exc
            ws = wb.active
            return [list(row) for row in ws.iter_rows(values_only=True)]

    def _find_header(self, rows: list[list]) -> tuple[int, dict[str, int]]:
        """
        Locate the header row and map logical fields to column indexes,
        using this chain's column_map. The 'product' field is mandatory.
        """
        # Lowercased target header text for each logical field.
        wanted = {
            field: str(header).strip().lower()
            for field, header in self.column_map.items()
        }
        limit = self.definition.header_search_limit or 30

        for row_idx in range(min(len(rows), limit)):
            found: dict[str, int] = {}
            for col_idx, value in enumerate(rows[row_idx]):
                if value is None:
                    continue
                cell_text = str(value).strip().lower()
                for field, header in wanted.items():
                    if cell_text == header:
                        found[field] = col_idx
            if "product" in found:
                return row_idx, found

        product_header = self.column_map.get("product", "?")
        raise SalesParseError(
            f"Не удалось найти заголовок «{product_header}» в файле."
        )

    def parse(self, file_obj, filename: str = "") -> "ParseResult":
        """
        Parse a file into a ParseResult using this chain's definition.

        Currently supports vertical layout; horizontal can be added later
        by branching on self.definition.orientation.
        """
        rows = self._read_sheet(file_obj, filename)
        if not rows:
            return ParseResult()

                # VitaLain ozel format (pivot/toplam kolon) - ayri parser
        if self.definition.name == "ВИТАЛАЙНСАМАРА":
            return self._parse_vitalain(rows)    

        header_row, cols = self._find_header(rows)

        result = ParseResult()
        seen_products: set[str] = set()

        for row_idx in range(header_row + 1, len(rows)):
            row = rows[row_idx]

            def cell(field: str):
                col = cols.get(field)
                if col is None or col >= len(row):
                    return None
                return row[col]

            product = cell("product")
            if product is None or str(product).strip() == "":
                continue
            product_name = str(product).strip()

            brand = self.classify(product_name)
            count = self._to_int(cell("count"))
            amount = self._to_decimal(cell("amount"))
            remaining_count = self._to_int(cell("remaining_count"))
            pharmacy = str(cell("pharmacy") or "").strip()
            city = str(cell("city") or "").strip()

            parsed = ParsedRow(
                product_name=product_name,
                brand=brand,
                pharmacy=pharmacy,
                city=city,
                count=count,
                amount=amount,
                remaining_count=remaining_count,
                remaining_amount=Decimal("0"),
            )
            result.rows.append(parsed)
            seen_products.add(product_name)

            if brand == SalesRecord.Brand.SOLGAR:
                result.solgar_count += count
                result.solgar_amount += amount
            elif brand == SalesRecord.Brand.BOUNTY:
                result.bounty_count += count
                result.bounty_amount += amount

        result.product_types = len(seen_products)
        return result

class SalesUploadService:
    """Business operations for uploading and saving sales data."""

    def __init__(self) -> None:
        """Wire up dependencies."""
        from .repositories import SalesRepository

        self.repository = SalesRepository()

    def preview(self, file_obj, chain_definition, filename: str = "") -> ParseResult:
        """Parse a file using a chain definition and return the result."""
        parser = ChainParser(chain_definition)
        return parser.parse(file_obj, filename)

    def save_records(
        self, parse_result: ParseResult, report_date, chain_name: str,
        country: str, user,
    ) -> int:
        """
        Persist parsed rows as SalesRecord objects.

        Args:
            parse_result: The parsed rows to save.
            report_date: The report date for these records.
            chain_name: The chain these records belong to.
            country: The country.
            user: The uploading user.

        Returns:
            The number of records created.
        """
        records = [
            SalesRecord(
                report_date=report_date,
                chain_name=chain_name,
                country=country,
                product_name=row.product_name,
                brand=row.brand,
                pharmacy=row.pharmacy,
                city=row.city,
                count=row.count,
                amount=row.amount,
                remaining_count=row.remaining_count,
                remaining_amount=row.remaining_amount,
                uploaded_by=user,
            )
            for row in parse_result.rows
        ]
        # Batched insert: büyük raporlar (ör. ASNA ~14 bin satır) tek INSERT
        # olarak gönderilince Azure MySQL max_allowed_packet / wait_timeout
        # sınırına takılıp "Ошибка сохранения" veriyordu. 500'erlik partiler
        # her INSERT'i ~<1 MB tutar, hepsi tek transaction'da yazılır
        # (hata olursa yarım veri kalmaz).
        from django.db import transaction

        with transaction.atomic():
            SalesRecord.objects.bulk_create(records, batch_size=500)
        return len(records)

class SalesViewService:
    """Business operations for viewing and aggregating saved sales data."""

    def __init__(self) -> None:
        """Wire up the repository."""
        from .repositories import SalesRepository

        self.repository = SalesRepository()

    def export_to_excel(self, **filters):
        """
        Build an .xlsx workbook of the filtered sales records.

        Returns:
            An openpyxl Workbook ready to be streamed to the client.
        """
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill

        records = self.repository.filter_records(**filters)

        wb = Workbook()
        ws = wb.active
        ws.title = "Продажи"

        headers = [
            "Бренд", "Товар", "Сеть", "Дата", "Страна",
            "Город", "Аптека", "Кол-во", "Сумма", "Остаток",
        ]
        ws.append(headers)

        # Header styling.
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill("solid", fgColor="1F4E79")
        for cell in ws[1]:
            cell.font = header_font
            cell.fill = header_fill

        # Data rows.
        for rec in records.iterator():
            ws.append([
                rec.get_brand_display(),
                rec.product_name,
                rec.chain_name,
                rec.report_date.strftime("%d.%m.%Y") if rec.report_date else "",
                rec.country,
                rec.city,
                rec.pharmacy,
                rec.count,
                float(rec.amount),
                rec.remaining_count,
            ])

        # Reasonable column widths.
        widths = [16, 45, 12, 12, 14, 18, 30, 10, 12, 10]
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[chr(64 + i)].width = w

        return wb

    def query(self, **filters) -> dict:
        """
        Run a filtered query and compute brand totals.

        Returns a dict with the records and aggregated totals.
        """
        from django.db.models import Sum

        records = self.repository.filter_records(**filters)

        solgar = records.filter(brand=SalesRecord.Brand.SOLGAR).aggregate(
            c=Sum("count"), a=Sum("amount")
        )
        bounty = records.filter(brand=SalesRecord.Brand.BOUNTY).aggregate(
            c=Sum("count"), a=Sum("amount")
        )

        return {
            "records": records,
            "total_rows": records.count(),
            "solgar_count": solgar["c"] or 0,
            "solgar_amount": solgar["a"] or 0,
            "bounty_count": bounty["c"] or 0,
            "bounty_amount": bounty["a"] or 0,
        }

    #bu
    def filter_options(self, country: str = "") -> dict:
        """Return distinct values for the filter dropdowns."""
        options = {
            "report_dates": self.repository.distinct_report_dates(),
            "chains": self.repository.distinct_chains(country=country),
        }
        options.update(self.repository.group_options(country=country))
        return options

    # API/UI brand filtre kodu ('SL'/'BN') <-> model degeri (SOLGAR/BOUNTY)
    # ve legacy product_type kodu. Tek kaynaktan reconcile edilir.
    _BRAND_API_TO_MODEL = {"SL": SalesRecord.Brand.SOLGAR,
                           "BN": SalesRecord.Brand.BOUNTY}
    _BRAND_API_TO_LEGACY = {"SL": "SL", "BN": "BN"}

    def chain_report(self, main_group="", sub_group="", region="", district="",
                     stock_sales="SALES",
                     page: int = 1, page_size: int = 200, **filters) -> dict:
        """
        Date-range chain-sales report combining BOTH sources:
          - legacy solgar_tst.sales_pharmacy (historical, read via refdb)
          - sales_record (new platform uploads)
        Brand totals + a single paginated page across both. A date range
        (date_from AND date_to) is MANDATORY — without it nothing is queried
        (the 45M-row legacy table must never be scanned unbounded).

        Returns a normalized dict:
          rows (one page of dicts), total_rows, page, num_pages, has_prev,
          has_next, per-brand totals, needs_date_range (bool). The legacy
          "records" QuerySet key is kept (empty) for backward compat with the
          unused HTML view so it never raises.
        """
        from django.db.models import Sum
        from django.db.models.functions import Lower

        # SALES (default) / STOCK. STOCK modunda count/amount yerine
        # remaining_count/remaining_amount kullanilir ve stok=0 satirlar elenir.
        is_stock = (str(stock_sales or "SALES").strip().upper() == "STOCK")
        _cnt_field = "remaining_count" if is_stock else "count"
        _amt_field = "remaining_amount" if is_stock else "amount"

        date_from = filters.get("date_from")
        date_to = filters.get("date_to")

        empty = {
            "records": SalesRecord.objects.none(),
            "rows": [], "total_rows": 0, "page": 1, "num_pages": 1,
            "has_prev": False, "has_next": False,
            "solgar_count": 0, "solgar_amount": 0,
            "bounty_count": 0, "bounty_amount": 0,
        }

        # --- mandatory date range guard ---
        if not (date_from and date_to):
            empty["needs_date_range"] = True
            return empty
        empty["needs_date_range"] = False

        if page < 1:
            page = 1
        size = page_size

        # --- brand reconciliation ---
        api_brand = (filters.get("brand") or "").strip()
        legacy_brand = self._BRAND_API_TO_LEGACY.get(api_brand, "")

        # ================= sales_record (new) side =================
        sr_filters = dict(filters)
        # SalesRecord.brand stores SOLGAR/BOUNTY, not SL/BN -> translate.
        if api_brand:
            sr_filters["brand"] = self._BRAND_API_TO_MODEL.get(api_brand, "")
            if not sr_filters["brand"]:
                sr_filters.pop("brand", None)
        else:
            sr_filters.pop("brand", None)

        records = self.repository.filter_by_range(**sr_filters)

        # STOCK modu: yalnizca stok > 0 satirlar (SALES modunda degismez).
        if is_stock:
            records = records.filter(remaining_count__gt=0)

        # Product-category filter (via ProductGroup product names).
        product_names = None
        if main_group or sub_group:
            product_names = self.repository.product_names_for_group(main_group, sub_group)
            records = records.annotate(pn_lower=Lower("product_name")).filter(
                pn_lower__in=product_names)

        # Geographic filter (via AddressGroup cities, normalized).
        city_keys = None
        if region or district:
            city_keys = self.repository.cities_for_region(region, district)
            id_city = list(
                SalesRecord.objects.filter(id__in=records.values("id"))
                .values_list("id", "city")
            )
            matching_ids = [
                rid for rid, city in id_city
                if self._normalize_city(city) in city_keys
            ]
            records = records.filter(id__in=matching_ids)

        sr_solgar = records.filter(brand=SalesRecord.Brand.SOLGAR).aggregate(
            c=Sum(_cnt_field), a=Sum(_amt_field))
        sr_bounty = records.filter(brand=SalesRecord.Brand.BOUNTY).aggregate(
            c=Sum(_cnt_field), a=Sum(_amt_field))
        sr_count = records.count()

        # ================= legacy sales_pharmacy side =================
        legacy_filters = {
            "date_from": date_from, "date_to": date_to,
            "chain_name": filters.get("chain_name", ""),
            "country": filters.get("country", ""),
            "brand_code": legacy_brand,
            "city": filters.get("city", ""),
            "search": filters.get("search", ""),
            "product_names": product_names,   # None = filtre yok
            "cities": city_keys,              # None = filtre yok
            "is_stock": is_stock,             # STOCK modu: remaining kolonlari
        }
        legacy_count = self.repository.legacy_count(**legacy_filters)
        legacy_tot = self.repository.legacy_totals(**legacy_filters)

        # ================= combined totals =================
        total_rows = legacy_count + sr_count
        num_pages = max(1, (total_rows + size - 1) // size)
        if page > num_pages:
            page = num_pages

        # ================= one page of rows (legacy first, then sr) ==
        start = (page - 1) * size
        end = start + size
        rows: list[dict] = []

        # legacy slice
        if start < legacy_count:
            l_limit = min(size, legacy_count - start)
            rows.extend(self.repository.legacy_page(
                limit=l_limit, offset=start, **legacy_filters))

        # sales_record slice (continues after the legacy block)
        if end > legacy_count and sr_count > 0:
            sr_offset = max(0, start - legacy_count)
            sr_take = size - len(rows)
            if sr_take > 0:
                for rec in records.order_by("chain_name", "product_name")[sr_offset:sr_offset + sr_take]:
                    rows.append({
                        "brand_label": rec.get_brand_display(),
                        "product_name": rec.product_name or "",
                        "chain_name": rec.chain_name or "",
                        "report_date": rec.report_date,
                        "city": rec.city or "",
                        "pharmacy": rec.pharmacy or "",
                        "count": (rec.remaining_count if is_stock else rec.count) or 0,
                        "amount": (rec.remaining_amount if is_stock else rec.amount) or 0,
                    })

        return {
            "records": SalesRecord.objects.none(),  # backward compat (HTML view)
            "rows": rows,
            "total_rows": total_rows,
            "page": page,
            "num_pages": num_pages,
            "has_prev": page > 1,
            "has_next": page < num_pages,
            "needs_date_range": False,
            "solgar_count": (sr_solgar["c"] or 0) + legacy_tot["solgar_count"],
            "solgar_amount": (sr_solgar["a"] or 0) + legacy_tot["solgar_amount"],
            "bounty_count": (sr_bounty["c"] or 0) + legacy_tot["bounty_count"],
            "bounty_amount": (sr_bounty["a"] or 0) + legacy_tot["bounty_amount"],
        }

    @staticmethod
    def _normalize_city(city: str) -> str:
        """
        Normalize a sales city name for matching against reference data:
        lowercase and strip trailing settlement-type suffixes.
        """
        if not city:
            return ""
        name = city.lower().strip()
        # Remove common trailing settlement markers.
        for suffix in (" г", " с", " пгт", " д", " п", " рп", " ст", " х"):
            if name.endswith(suffix):
                name = name[: -len(suffix)].strip()
                break
        return name

class DistributorUploadService:
    """Upload and save distributor sales/stock data (parametric parser)."""

    def preview(self, file_obj, chain_definition, filename: str = "") -> ParseResult:
        """Parse a distributor file using its chain definition."""
        parser = ChainParser(chain_definition)
        return parser.parse(file_obj, filename)

    def save_records(
        self, parse_result: ParseResult, distributor: str, operation_type: str,
        country: str, begin_date, end_date, user,
    ) -> int:
        """Persist parsed rows as DistributorRecord objects."""
        from .models import DistributorRecord

        records = [
            DistributorRecord(
                distributor=distributor,
                operation_type=operation_type,
                country=country,
                begin_date=begin_date,
                end_date=end_date,
                product_name=row.product_name,
                brand=row.brand,
                count=row.count,
                amount=row.amount,
                city=row.city,
                client=row.pharmacy,  # parser's 'pharmacy' field maps to client
            )
            for row in parse_result.rows
        ]
        for rec in records:
            rec.uploaded_by = user
        # Batched insert (aynı max_allowed_packet gerekçesi — bkz. save_records).
        from django.db import transaction

        with transaction.atomic():
            DistributorRecord.objects.bulk_create(records, batch_size=500)
        return len(records)

class DistributorViewService:
    """View and aggregate saved distributor records."""

    def __init__(self) -> None:
        """Wire up the repository."""
        from .repositories import DistributorRepository
        #python manage.py runserver

        self.repository = DistributorRepository()

    def query(self, **filters) -> dict:
        """Filtered query with Solgar/Bounty totals."""
        from django.db.models import Sum
        from .models import DistributorRecord

        records = self.repository.filter_records(**filters)
        solgar = records.filter(brand=DistributorRecord.Brand.SOLGAR).aggregate(
            c=Sum("count"), a=Sum("amount")
           # c=sum("count"), a=sum("amount")
        )
        bounty = records.filter(brand=DistributorRecord.Brand.BOUNTY).aggregate(
            c=Sum("count"), a=Sum("amount")
        )
        return {
            "records": records,
            "total_rows": records.count(),
            "solgar_count": solgar["c"] or 0,
            "solgar_amount": solgar["a"] or 0,
            "bounty_count": bounty["c"] or 0,
            "bounty_amount": bounty["a"] or 0,
            
        }

    def filter_options(self) -> dict:
        """Distinct values for filter dropdowns."""
        return {"distributors": self.repository.distinct_distributors()}


class DoctorViewService:
    """
    Read/query service for the Doctor Entry & Update screen.

    Wraps DoctorRepository for cascading options and provides the filtered
    doctor list behind the Java 'List Doctor' (Список врачей) button.
    """

    def __init__(self):
        from .repositories import DoctorRepository

        self.repository = DoctorRepository()

    def address_options(self, country: str = "", area: str = "", region: str = "") -> dict:
        """Bundle all cascading dropdown options for the initial page load."""
        return {
            "countries": self.repository.countries(),
            "areas": self.repository.areas(country=country),
            "regions": self.repository.regions(country=country, area=area),
            "cities": self.repository.cities(country=country, area=area, region=region),
            "districts": self.repository.districts(country=country, area=area, region=region),
            "medreps": self.repository.medreps(),
            "specialties": self.repository.specialties(),
            "unified_specialties": self.repository.unified_specialties(),
        }

    PAGE_SIZE = 200

    def _paginate(self, qs, page, total):
        """Slice the queryset to the requested page and return a result dict."""
        try:
            page = int(page)
        except (TypeError, ValueError):
            page = 1
        if page < 1:
            page = 1
        size = self.PAGE_SIZE
        start = (page - 1) * size
        records = list(qs[start:start + size])
        num_pages = max(1, (total + size - 1) // size)
        return {
            "records": records,
            "total_rows": total,
            "page": page,
            "num_pages": num_pages,
            "page_size": size,
            "has_prev": page > 1,
            "has_next": page < num_pages,
        }

    def _paged_count_doctor(self, qs, has_filter):
        """Total doctor count; cache the unfiltered count for 5 minutes."""
        if has_filter:
            return qs.count()
        from django.core.cache import cache
        total = cache.get("doctor_total")
        if total is None:
            total = qs.count()
            cache.set("doctor_total", total, 300)
        return total

    def query(
        self,
        brand: str = "", country: str = "", area: str = "", region: str = "",
        city: str = "", medrep: str = "", specialty: str = "",
        unified_specialty: str = "", category: str = "", activeness: str = "",
        doctor_name: str = "", clinic_status: str = "", search: str = "",
        country_in=None, country_not_in=None,
        page: int = 1,
    ) -> dict:
        """
        Return doctor rows matching the given filters (all optional, empty
        ignored). Mirrors the Java getDoctorInfo query. Only active rows
        (status=1) are listed.

        country_in / country_not_in: kullanici-bazli ulke kisiti (coklu).
        """
        from .models import Doctor

        qs = Doctor.objects.filter(status=1)

        # Kullanici-bazli ulke kisiti (coklu) — dropdown country'den once.
        if country_in:
            qs = qs.filter(country__in=list(country_in))
        if country_not_in:
            qs = qs.exclude(country__in=list(country_not_in))

        if brand:
            qs = qs.filter(brand=brand)
        if country:
            qs = qs.filter(country=country)
        if area:
            qs = qs.filter(area=area)
        if region:
            qs = qs.filter(region=region)
        if city:
            qs = qs.filter(city=city)
        if medrep:
            qs = qs.filter(medrep=medrep)
        if specialty:
            qs = qs.filter(specialty=specialty)
        if unified_specialty:
            qs = qs.filter(unified_specialty=unified_specialty)
        if category:
            qs = qs.filter(category=category)
        if activeness:
            qs = qs.filter(activeness=activeness)
        if doctor_name:
            qs = qs.filter(doctor_name__icontains=doctor_name)
        if clinic_status:
            qs = qs.filter(clinic_status=clinic_status)

        # Genis arama (tek kutu): tabloda gorunen TUM sutunlari kapsar.
        # ID sayisal oldugu icin ayrica tam esitlikle aranir.
        if search:
            from django.db.models import Q
            cond = (
                Q(doctor_name__icontains=search)
                | Q(city__icontains=search)
                | Q(clinic_name__icontains=search)
                | Q(clinic_name1__icontains=search)
                | Q(clinic_address__icontains=search)
                | Q(full_address__icontains=search)
                | Q(medrep__icontains=search)
                | Q(specialty__icontains=search)
                | Q(unified_specialty__icontains=search)
                | Q(position_regalia__icontains=search)
                | Q(category__icontains=search)
                | Q(region__icontains=search)
                | Q(area__icontains=search)
                | Q(country__icontains=search)
                | Q(district__icontains=search)
                | Q(clinic_status__icontains=search)
                | Q(key_person__icontains=search)
                | Q(doctor_tel__icontains=search)
                | Q(doctor_email__icontains=search)
                | Q(clinic_tel__icontains=search)
                | Q(activeness__icontains=search)
            )
            _s = search.strip()
            if _s.isdigit():
                cond = cond | Q(id=int(_s)) | Q(doctor_id=int(_s))
            qs = qs.filter(cond)

        qs = qs.order_by("country", "area", "region", "city", "doctor_name")

        has_filter = any([
            brand, country, area, region, city, medrep, specialty,
            unified_specialty, category, activeness, doctor_name,
            clinic_status, search, country_in, country_not_in,
        ])
        total = self._paged_count_doctor(qs, has_filter)
        return self._paginate(qs, page, total)


class DoctorWriteService:
    """
    Create / update / soft-delete service for the Doctor screen.

    Web-native: each action hits the DB immediately (no client-side batch
    like the Java JTable). Deletes are soft (status=0), matching the Java
    behaviour where a deleted row is flagged rather than physically removed.
    """

    EDITABLE_FIELDS = (
        "brand", "country", "area", "region", "district", "city",
        "activeness", "medrep", "doctor_date", "doctor_name",
        "unified_specialty", "specialty", "position_regalia", "category",
        "clinic_name", "clinic_name1", "clinic_status", "clinic_address",
        "clinic_count", "key_person", "doctor_tel", "doctor_email",
        "full_address", "building_type", "country_code",
        "administrative_area_name", "sub_administrative_area_name",
        "street", "homenumber", "point_y", "point_x",
    )

    def _clean(self, data: dict) -> dict:
        """Keep only known fields; coerce clinic_count to int or None."""
        cleaned = {}
        for f in self.EDITABLE_FIELDS:
            if f in data:
                cleaned[f] = data[f]
        if "clinic_count" in cleaned:
            raw = str(cleaned["clinic_count"]).strip()
            cleaned["clinic_count"] = int(raw) if raw.isdigit() else None
        return cleaned

    def create(self, data: dict, user_name: str = ""):
        """Insert a new doctor row (status=1)."""
        from django.utils import timezone

        from .models import Doctor

        fields = self._clean(data)
        fields["status"] = 1
        fields["entry_user"] = user_name
        fields["entry_date"] = timezone.now()
        return Doctor.objects.create(**fields)

    def update(self, doctor_id: int, data: dict, user_name: str = "") -> int:
        """Update an existing doctor row. Returns number of rows updated."""
        from django.utils import timezone

        from .models import Doctor

        fields = self._clean(data)
        fields["entry_user"] = user_name
        fields["entry_date"] = timezone.now()
        return Doctor.objects.filter(pk=doctor_id).update(**fields)

    def soft_delete(self, doctor_id: int) -> int:
        """Soft-delete: flag status=0 so the row drops out of the active list."""
        from .models import Doctor

        return Doctor.objects.filter(pk=doctor_id).update(status=0)


class PharmacyValidationError(Exception):
    """Raised when a pharmacy record fails a business rule (e.g. corner)."""


class PharmacyViewService:
    """
    Read/query service for the Pharmacy Entry & Update screen.

    Brand drives everything: the Java screen picks the company (SOLGAR /
    NATURES BOUNTY / OBF) first, then every other dropdown and the list are
    loaded for that brand's table. So `brand` is threaded through all calls.
    """

    def __init__(self):
        from .repositories import PharmacyRepository

        self.repository = PharmacyRepository()

    def dropdown_options(self, brand: str = "", country: str = "", area: str = "",
                         region: str = "", city: str = "") -> dict:
        """All dropdown lists for the initial page load, for one brand."""
        r = self.repository
        return {
            "countries": r.countries(brand),
            "areas": r.areas(brand, country=country),
            "regions": r.regions(brand, country=country, area=area),
            "cities": r.cities(brand, country=country, area=area, region=region),
            "metros": r.metros(brand, city=city),
            "districts": r.districts(brand, country=country, area=area, region=region),
            "chains": r.chains(brand),
            "subchains": r.subchains(brand),
            "pharmacy_categories": r.pharmacy_categories(brand),
            "pharmacy_types": r.pharmacy_types(brand),
            "promos": r.promos(brand),
            "assortiments": r.assortiments(brand),
            "pharmacy_groups": r.pharmacy_groups(brand),
            "marketing_staff": r.marketing_staff(brand),
        }

    PAGE_SIZE = 200

    def _paginate(self, qs, page, total):
        """Slice the queryset to the requested page and return a result dict."""
        try:
            page = int(page)
        except (TypeError, ValueError):
            page = 1
        if page < 1:
            page = 1
        size = self.PAGE_SIZE
        start = (page - 1) * size
        records = list(qs[start:start + size])
        num_pages = max(1, (total + size - 1) // size)
        return {
            "records": records,
            "total_rows": total,
            "page": page,
            "num_pages": num_pages,
            "page_size": size,
            "has_prev": page > 1,
            "has_next": page < num_pages,
        }

    def _paged_count(self, qs, model, has_filter, brand):
        """
        Total row count for pagination. Filtered results are counted directly
        (cheap, small). The unfiltered full-table count is cached for 5 minutes
        so that many concurrent users don't each scan the whole table.
        """
        if has_filter:
            return qs.count()
        from django.core.cache import cache
        key = f"pharm_total_{model.__name__}_{brand}"
        total = cache.get(key)
        if total is None:
            total = qs.count()
            cache.set(key, total, 300)  # 5 dk
        return total

    def query(self, brand: str = "", country: str = "", area: str = "", region: str = "",
              city: str = "", group_company: str = "", subgroup_company: str = "",
              pharmacy_category: str = "", pharmacy_type: str = "", promo: str = "",
              marketing_staff: str = "", pharmacy_activeness: str = "",
              pharmacy_address: str = "", search: str = "",
              country_in=None, country_not_in=None,
              id_in=None, id_not_in=None,
              region_in=None,
              promo_in=None, promo_or_ids=None,
              page: int = 1) -> dict:
        """
        Return pharmacy rows for a brand matching the filters (empty ignored).
        Mirrors the Java getPharmInfo query. Only active rows (status=1).

        country_in / country_not_in: kullanici-bazli ulke kisiti (coklu).
          country_in     -> SADECE bu ulkeler (liste).
          country_not_in -> bu ulkeler HARIC (liste).
        Bunlar dropdown 'country' filtresinden ayridir ve onunla birlikte
        uygulanir (ikisi de daraltir).

        id_in / id_not_in: PK id kisiti (coklu). «Оборудование» filtresi icin —
        cagiran taraf (api.py) ekipmani OLAN aptekalarin PK id kumesini hesaplar
        ve 'Есть' icin id_in, 'Нет' icin id_not_in olarak gecer. Bos kume ile
        id_in -> hicbir satir (dogru: ekipmanli apteka yok demek).
        """
        model = self.repository._model_for(brand)
        qs = model.objects.filter(status=1)

        # Kullanici-bazli ulke kisiti (coklu) — dropdown country'den once.
        if country_in:
            qs = qs.filter(country__in=list(country_in))
        if country_not_in:
            qs = qs.exclude(country__in=list(country_not_in))

        # Territory-manager KAPSAM kisiti (coklu region). region_in None -> kisit
        # yok (sinirsiz: is_staff / TM olmayan). region_in=[] (bos liste) ->
        # HICBIR satir (TM'nin kapsami bos -> veri gostermeme, guvenli taraf).
        # TM dashboard ile AYNI kural (region__in=scope). Dropdown 'region'
        # filtresinden ayridir; ikisi birlikte daraltir.
        if region_in is not None:
            qs = qs.filter(region__in=list(region_in))

        # PK id kisiti (Оборудование filtresi). id_in None -> filtre yok;
        # id_in=[] (bos liste) -> hicbir satir (ekipmanli apteka yok).
        if id_in is not None:
            qs = qs.filter(id__in=list(id_in))
        if id_not_in:
            qs = qs.exclude(id__in=list(id_not_in))

        if country:
            qs = qs.filter(country=country)
        if area:
            qs = qs.filter(area=area)
        if region:
            qs = qs.filter(region=region)
        if city:
            qs = qs.filter(city=city)
        if group_company:
            qs = qs.filter(group_company=group_company)
        if subgroup_company:
            qs = qs.filter(subgroup_company=subgroup_company)
        if pharmacy_category:
            qs = qs.filter(pharmacy_category=pharmacy_category)
        if pharmacy_type:
            qs = qs.filter(pharmacy_type=pharmacy_type)
        # PROMO filtresi — coklu secim (VEYA). Uc kaynak OR'lanir:
        #   promo        : tekli secim (geri uyum; dolu ise)
        #   promo_in     : coklu normal promo degerleri (Баннер/Стойка...)
        #   promo_or_ids : 'UPDATED' secildiyse, ekipmani olan eczanelerin PK'leri
        #                  (UPDATED gercek bir promo degeri degil; id ile OR'lanir)
        # Hepsi birlikte: promo IN (secilenler) VEYA id IN (UPDATED eczaneleri).
        # Hicbiri yoksa promo filtresi uygulanmaz.
        _promo_vals = []
        if promo:
            _promo_vals.append(promo)
        if promo_in:
            _promo_vals.extend([p for p in promo_in if p])
        _promo_vals = list(dict.fromkeys(_promo_vals))  # benzersiz, sira korunur
        if _promo_vals or promo_or_ids is not None:
            from django.db.models import Q
            cond = Q()
            any_cond = False
            if _promo_vals:
                cond |= Q(promo__in=_promo_vals)
                any_cond = True
            if promo_or_ids is not None:
                # bos liste -> hicbir ekipmanli eczane; yine de OR'a dahil et
                cond |= Q(id__in=list(promo_or_ids))
                any_cond = True
            if any_cond:
                qs = qs.filter(cond)
        if marketing_staff:
            qs = qs.filter(marketing_staff=marketing_staff)
        if pharmacy_activeness:
            qs = qs.filter(pharmacy_activeness=pharmacy_activeness)
        if pharmacy_address:
            qs = qs.filter(pharmacy_address__icontains=pharmacy_address)

        # Genis arama (tek kutu): tabloda gorunen TUM sutunlari kapsar.
        # ID sayisal oldugu icin __icontains yerine tam esitlik (search sayi
        # ise) ayrica eklenir — Olga: "herhangi bir id yazinca aramiyor".
        if search:
            from django.db.models import Q
            cond = (
                Q(group_company__icontains=search)
                | Q(subgroup_company__icontains=search)
                | Q(marketing_staff__icontains=search)
                | Q(pharmacy_address__icontains=search)
                | Q(full_address__icontains=search)
                | Q(city__icontains=search)
                | Q(region__icontains=search)
                | Q(area__icontains=search)
                | Q(country__icontains=search)
                | Q(district__icontains=search)
                | Q(pharmacy_no__icontains=search)
                | Q(metro__icontains=search)
                | Q(pharmacy_response_person__icontains=search)
                | Q(pharmacy_tel__icontains=search)
                | Q(pharmacy_email__icontains=search)
                | Q(pharmacy_category__icontains=search)
                | Q(pharmacy_type__icontains=search)
                | Q(promo__icontains=search)
                | Q(pharmacy_activeness__icontains=search)
            )
            # ID / sayisal alanlar: search tam sayi ise esitlikle de ara.
            _s = search.strip()
            if _s.isdigit():
                cond = cond | Q(id=int(_s)) | Q(pharmacy_id=int(_s))
            qs = qs.filter(cond)

        qs = qs.order_by("country", "area", "region", "city", "group_company")

        # --- Sayfalama (200/sayfa) + dengeli sayim ---
        # Filtre/arama varsa sonuc kucuk -> count ucuz.
        # Filtresiz ham liste -> toplam sayiyi cache'le (5 dk), boylece 500
        # kullanici her acilista 77K saymaz.
        has_filter = any([
            country, area, region, city, group_company, subgroup_company,
            pharmacy_category, pharmacy_type, promo, marketing_staff,
            pharmacy_activeness, pharmacy_address, search,
            country_in, country_not_in,
            id_in is not None, id_not_in,
            region_in is not None,   # TM kapsam kisiti de bir filtre (cache'i atla)
            promo_in, promo_or_ids is not None,   # coklu promo da filtre (cache'i atla)
        ])
        total = self._paged_count(qs, model, has_filter, brand)
        return self._paginate(qs, page, total)


class PharmacyWriteService:
    """
    Create / update / soft-delete for pharmacies. Writes go to the brand's
    table (Solgar/OBF -> solgar, Bounty -> bounty). Web-native: each action
    hits the DB immediately. Deletes are soft (status=0).
    """

    EDITABLE_FIELDS = (
        "country", "area", "region", "city", "city_region", "district", "metro",
        "group_company", "subgroup_company", "pharmacy_no", "pharmacy_address",
        "pharmacy_category", "assortiment", "pharmacy_type", "promo",
        "marketing_staff", "pharmacy_response_person", "pharmacy_tel",
        "pharmacy_email", "pharmacy_activeness", "pharmacy_activation_date",
        "comments", "pharmacy_number_sale",
        "full_address", "building_type", "country_code",
        "administrative_area_name", "sub_administrative_area_name",
        "street", "homenumber", "point_y", "point_x",
        "assortiment1", "pharmacy_group",
        "pharmacist_name_1", "pharmacy_home_tel",
        "pharmacist_name_2", "pharmacy_work_tel",
    )
    INT_FIELDS = ("marketing_staff_no", "found_no", "sku", "cornerNo", "pharmacy_id")

    def __init__(self):
        from .repositories import PharmacyRepository

        self.repository = PharmacyRepository()

    def _clean(self, data: dict) -> dict:
        """Keep known fields; coerce int fields.

        Статус eslemesi: formdaki 'status' alani (VIP/GOLD/STANDARD) DB'de
        pharmacy_group kolonuna yazilir. Not: model'deki 'status' INTEGER bir
        soft-delete bayragidir (1/0) — formun metin statusu oraya ASLA yazilmaz,
        pharmacy_group'a gider."""
        cleaned = {}
        for f in self.EDITABLE_FIELDS:
            if f in data:
                cleaned[f] = data[f]
        for f in self.INT_FIELDS:
            if f in data:
                raw = str(data.get(f, "")).strip()
                cleaned[f] = int(raw) if raw.lstrip("-").isdigit() else 0
        # Form 'status' (VIP/GOLD/STANDARD) -> pharmacy_group. Form explicit bir
        # pharmacy_group gondermediyse status'u oraya yaz.
        status_val = str(data.get("status", "")).strip()
        if status_val and not cleaned.get("pharmacy_group"):
            cleaned["pharmacy_group"] = status_val
        return cleaned

    def _check_corner(self, data: dict) -> None:
        """
        Java cornerControl: in Russia, if promo contains 'Корнер', a Corner No
        is required. Raises PharmacyValidationError otherwise.
        """
        country = (data.get("country") or "").strip()
        promo = (data.get("promo") or "")
        corner_raw = str(data.get("cornerNo", "")).strip()
        corner_no = int(corner_raw) if corner_raw.lstrip("-").isdigit() else 0
        if country == "Russia" and "Корнер" in promo and corner_no == 0:
            raise PharmacyValidationError(
                "Для промо «Корнер» в России необходимо указать Corner No."
            )

    def create(self, brand: str, data: dict, user_name: str = ""):
        """Insert a new pharmacy row (status=1) into the brand's table."""
        from django.utils import timezone

        self._check_corner(data)
        model = self.repository._model_for(brand)
        fields = self._clean(data)
        fields["status"] = 1
        fields["entry_user"] = user_name
        fields["entry_date"] = timezone.now()
        # Bounty tablosunda brand kolonu var — doldur
        if model.__name__ == "PharmacyBounty":
            fields["brand"] = "BN"
        return model.objects.create(**fields)

    def update(self, brand: str, pharmacy_id: int, data: dict, user_name: str = "") -> int:
        """Update an existing pharmacy row in the brand's table."""
        from django.utils import timezone

        self._check_corner(data)
        model = self.repository._model_for(brand)
        fields = self._clean(data)
        fields["entry_user"] = user_name
        fields["entry_date"] = timezone.now()
        return model.objects.filter(pk=pharmacy_id).update(**fields)

    def soft_delete(self, brand: str, pharmacy_id: int) -> int:
        """Soft-delete: status=0 so the row drops out of the active list."""
        model = self.repository._model_for(brand)
        return model.objects.filter(pk=pharmacy_id).update(status=0)


# ============================ SERVICE ============================

class ReportService:
    """
    Orchestrates the Sales Report Observation screen (Phase 1: CHAIN_SALES,
    monthly). Wraps ReportRepository: provides filter dropdowns and runs the
    report.
    """

    COMP_TYPES = [("SL", "SOLGAR"), ("OS", "OBF"), ("BN", "NATURES BOUNTY")]

    def __init__(self):
        from .repositories import ReportRepository

        self.repository = ReportRepository()

    def dropdown_options(self, comp_type: str = "SL") -> dict:
        """Top-level filter dropdowns for the given brand (initial page load)."""
        groups = {}
        try:
            from .repositories import SalesRepository
            groups = SalesRepository().group_options()
        except Exception:
            groups = {}
        return {
            "chains": self.repository.filter_chains(comp_type),
            "countries": self.repository.filter_countries(comp_type),
            "main_groups": list(groups.get("main_groups", [])),
            "sub_groups": list(groups.get("sub_groups", [])),
        }

    def cascade_options(self, level: str, country: str = "", area: str = "",
                        region: str = "") -> list:
        """
        One cascading geographic list for the Country -> Area -> Region -> City
        cascade, narrowed by the parent selections.

        level: 'area' | 'region' | 'city'
        """
        if level == "area":
            return self.repository.filter_areas(country=country)
        if level == "region":
            return self.repository.filter_regions(country=country, area=area)
        if level == "city":
            return self.repository.filter_cities(country=country, area=area, region=region)
        return []

    def product_names(self, main_group: str = "", sub_group: str = "") -> list:
        """Product names for the selected main/sub group (cascading)."""
        try:
            from .repositories import SalesRepository
            names = SalesRepository().product_names_for_group(main_group, sub_group)
            return sorted(names) if names else []
        except Exception:
            return []

    def run_chain_sales(self, comp_type: str, begin: str, end: str,
                        chain: str = "", country: str = "", area: str = "",
                        region: str = "", city: str = "", medrep: str = "",
                        main_group: str = "", sub_group: str = "",
                        product_name: str = "") -> dict:
        """Run the CHAIN_SALES monthly report. Returns {columns, rows, total_rows}."""
        result = self.repository.chain_sales_monthly(
            comp_type=comp_type, begin=begin, end=end, chain=chain, country=country,
            area=area, region=region, city=city, medrep=medrep,
            main_group=main_group, sub_group=sub_group, product_name=product_name,
        )
        return {
            "columns": result["columns"],
            "rows": result["rows"],
            "total_rows": len(result["rows"]),
        }

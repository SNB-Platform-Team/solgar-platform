#1c api
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from authorization.permissions import HasScreen, HasAnyScreen, IsSuperOrStaff
from .views import OneCService


ONEC_API_TABS = [
    {"key": "orders", "label": "Заказы"},
    {"key": "shipments", "label": "Поставки"},
    {"key": "sales", "label": "Продажи"},
    {"key": "residues", "label": "Свободные остатки"},
]


@api_view(["GET"])
@permission_classes([HasScreen("ONEC_STOCK")])
def onec_api(request):
    """
    1C stock data API (read-only). Returns a paginated, optionally filtered
    slice of one table (tab) as JSON for the React frontend.

    Query params:
      tab    - one of orders/shipments/sales/residues (default: orders)
      page   - 1-based page number (default: 1)
      search - product description / SAP filter (optional)

    Response:
      {
        tabs: [{key, label}, ...],
        tab, columns, rows, total_rows, page, num_pages, has_prev, has_next
      }
    """
    service = OneCService()

    valid = {t["key"] for t in ONEC_API_TABS}
    tab = (request.GET.get("tab") or "orders").strip().lower()
    if tab not in valid:
        tab = "orders" 

    search = (request.GET.get("search") or "").strip()
    try:
        page = int(request.GET.get("page", "1"))
    except (TypeError, ValueError):
        page = 1

    try:
        result = service.get_table(tab, page=page, search=search)
    except Exception as exc:
        return Response({"error": f"Ошибка загрузки данных: {exc}"}, status=500)

    # rows tuple listesi -> JSON icin liste listesine cevir (zaten serializable
    # ama Decimal/date gibi tipler icin str guvenli). DRF cogunu halleder;
    # yine de tarih/decimal karisik olabilecegi icin satirlari normalize et.
    columns = result["columns"]
    raw_rows = result["rows"]
    rows = []
    for r in raw_rows:
        rows.append([_json_safe(v) for v in r])

    return Response({
        "tabs": ONEC_API_TABS,
        "tab": tab,
        "columns": columns,
        "rows": rows,
        "total_rows": result["total_rows"],
        "page": result["page"],
        "num_pages": result["num_pages"],
        "has_prev": result["has_prev"],
        "has_next": result["has_next"],
        "search": search,
    })


def _json_safe(value):
    """Convert DB values (Decimal, date, datetime) to JSON-friendly types."""
    import datetime
    from decimal import Decimal

    if value is None:
        return None
    if isinstance(value, Decimal):
        # tam sayiysa int, degilse float
        return int(value) if value == value.to_integral_value() else float(value)
    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()
    return value



DOC_MGR_COMP_TYPES_API = [
    {"value": "", "label": "—"},
    {"value": "SOLGAR", "label": "SOLGAR"},
    {"value": "OBF", "label": "OBF"},
    {"value": "BOUNTY", "label": "NATURES BOUNTY"},
]
DOC_MGR_REP_TYPES_API = ["REGIONS", "MAIN_DISTRICT", "CITY", "MAIN_SPECIALITY",
                         "SUB_SPECIALITY", "MED_REPS", "CLINIC_NAME", "ACTIVATION_DATE"]
DOC_MGR_PARAMETERS_API = ["TOTAL_QUANTITY", "TOTAL_CATEGORY"]


@api_view(["GET"])
@permission_classes([HasScreen("DOCTOR_MGR")])
def doctor_managerial_api(request):
    """
    Doctor Managerial report API. Returns dropdown options plus, when run=1,
    a grouped/counted report (columns + rows) as JSON for the React frontend.

    Query params (all optional):
      run        - "1" to actually run the report (otherwise only options)
      brand, rep_type, parameter
      country, district, region, city, speciality, sub_speciality, clinic,
      medrep, activeness, begin, end

    Response:
      {
        options: {comp_types, rep_types, parameters},
        report: {columns, rows, total_rows} | null,
        error: str,
        f: {...echoed filters...}
      }
    """
    from .views import DoctorManagerialService

    service = DoctorManagerialService()

    brand = (request.GET.get("brand") or "").strip()
    rep_type = (request.GET.get("rep_type") or "REGIONS").strip()
    parameter = (request.GET.get("parameter") or "TOTAL_QUANTITY").strip()
    country = (request.GET.get("country") or "").strip()
    district = (request.GET.get("district") or "").strip()
    region = (request.GET.get("region") or "").strip()
    city = (request.GET.get("city") or "").strip()
    speciality = (request.GET.get("speciality") or "").strip()
    sub_speciality = (request.GET.get("sub_speciality") or "").strip()
    clinic = (request.GET.get("clinic") or "").strip()
    medrep = (request.GET.get("medrep") or "").strip()
    activeness = (request.GET.get("activeness") or "").strip()
    begin = (request.GET.get("begin") or "").strip()
    end = (request.GET.get("end") or "").strip()

    report = None
    error = ""
    if request.GET.get("run"):
        try:
            result = service.run(
                brand=brand, rep_type=rep_type, parameter=parameter,
                country=country, district=district, region=region, city=city,
                speciality=speciality, sub_speciality=sub_speciality,
                clinic=clinic, medrep=medrep, activeness=activeness,
                begin=begin.replace("-", ""), end=end.replace("-", ""),
            )
            rows = [[_json_safe(v) for v in r] for r in result["rows"]]
            report = {
                "columns": result["columns"],
                "rows": rows,
                "total_rows": result.get("total_rows", len(rows)),
            }
        except Exception as exc:
            error = f"Ошибка отчета: {exc}"

    return Response({
        "options": {
            "comp_types": DOC_MGR_COMP_TYPES_API,
            "rep_types": DOC_MGR_REP_TYPES_API,
            "parameters": DOC_MGR_PARAMETERS_API,
        },
        "report": report,
        "error": error,
        "f": {
            "brand": brand, "rep_type": rep_type, "parameter": parameter,
            "country": country, "district": district, "region": region, "city": city,
            "speciality": speciality, "sub_speciality": sub_speciality,
            "clinic": clinic, "medrep": medrep, "activeness": activeness,
            "begin": begin, "end": end,
        },
    })



PHARM_MGR_COMP_TYPES_API = [
    {"value": "SOLGAR", "label": "SOLGAR"},
    {"value": "OBF", "label": "OBF"},
    {"value": "BOUNTY", "label": "NATURES BOUNTY"},
]
PHARM_MGR_REP_TYPES_API = ["REGIONS", "MAIN_DISTRICT", "CITY", "MED_REPS",
                           "CHAINS", "ACTIVATION_DATE"]
PHARM_MGR_PARAMETERS_API = ["TOTAL_QUANTITY", "TOTAL_CATEGORY", "TOTAL_ACTIVENESS"]

@api_view(["GET"])
@permission_classes([HasScreen("PHARM_MGR")])
def pharm_managerial_api(request):
    """
    Pharmacy Managerial report API. Returns dropdown options plus, when run=1,
    a grouped/counted report (columns + rows) as JSON for the React frontend.

    Query params (all optional):
      run        - "1" to actually run the report (otherwise only options)
      brand, rep_type, parameter
      country, region, city, chain, medrep, activeness, begin, end

    Response:
      {
        options: {comp_types, rep_types, parameters},
        report: {columns, rows, total_rows} | null,
        error: str,
        f: {...echoed filters...}
      }
    """
    from .views import PharmManagerialService

    service = PharmManagerialService()

    brand = (request.GET.get("brand") or "SOLGAR").strip()
    rep_type = (request.GET.get("rep_type") or "REGIONS").strip()
    parameter = (request.GET.get("parameter") or "TOTAL_QUANTITY").strip()
    country = (request.GET.get("country") or "").strip()
    region = (request.GET.get("region") or "").strip()
    city = (request.GET.get("city") or "").strip()
    chain = (request.GET.get("chain") or "").strip()
    medrep = (request.GET.get("medrep") or "").strip()
    activeness = (request.GET.get("activeness") or "").strip()
    begin = (request.GET.get("begin") or "").strip()
    end = (request.GET.get("end") or "").strip()
    # Repository bu filtreleri de destekliyor; API katmani okumuyordu -> bu
    # dropdownlar secilince sonuc degismiyordu. Artik backend'e gecirilir.
    district = (request.GET.get("district") or "").strip()
    subchain = (request.GET.get("subchain") or "").strip()
    assortiment = (request.GET.get("assortiment") or "").strip()
    pharmacy_type = (request.GET.get("pharmacy_type") or "").strip()
    promo = (request.GET.get("promo") or "").strip()

    report = None
    error = ""
    if request.GET.get("run"):
        try:
            result = service.run(
                brand=brand, rep_type=rep_type, parameter=parameter,
                country=country, region=region, city=city, chain=chain,
                medrep=medrep, activeness=activeness,
                district=district, subchain=subchain, assortiment=assortiment,
                pharmacy_type=pharmacy_type, promo=promo,
                begin=begin.replace("-", ""), end=end.replace("-", ""),
            )
            rows = [[_json_safe(v) for v in r] for r in result["rows"]]
            report = {
                "columns": result["columns"],
                "rows": rows,
                "total_rows": result.get("total_rows", len(rows)),
            }
        except Exception as exc:
            error = f"Ошибка отчета: {exc}"

    return Response({
        "options": {
            "comp_types": PHARM_MGR_COMP_TYPES_API,
            "rep_types": PHARM_MGR_REP_TYPES_API,
            "parameters": PHARM_MGR_PARAMETERS_API,
        },
        "report": report,
        "error": error,
        "f": {
            "brand": brand, "rep_type": rep_type, "parameter": parameter,
            "country": country, "region": region, "city": city, "chain": chain,
            "medrep": medrep, "activeness": activeness,
            "begin": begin, "end": end,
        },
    })


@api_view(["GET"])
@permission_classes([HasScreen("PHARM_MGR")])
def pharm_managerial_export_api(request):
    """Аптеки Обзор raporunu (ekrandaki ayni filtrelerle) .xlsx indirir."""
    from .views import PharmManagerialService

    service = PharmManagerialService()
    g = request.GET.get
    try:
        result = service.run(
            brand=(g("brand") or "SOLGAR").strip(),
            rep_type=(g("rep_type") or "REGIONS").strip(),
            parameter=(g("parameter") or "TOTAL_QUANTITY").strip(),
            country=(g("country") or "").strip(), region=(g("region") or "").strip(),
            city=(g("city") or "").strip(), chain=(g("chain") or "").strip(),
            medrep=(g("medrep") or "").strip(),
            activeness=(g("activeness") or "").strip(),
            district=(g("district") or "").strip(),
            subchain=(g("subchain") or "").strip(),
            assortiment=(g("assortiment") or "").strip(),
            pharmacy_type=(g("pharmacy_type") or "").strip(),
            promo=(g("promo") or "").strip(),
            begin=(g("begin") or "").strip().replace("-", ""),
            end=(g("end") or "").strip().replace("-", ""),
        )
    except Exception as exc:
        return Response({"error": f"Ошибка выгрузки: {exc}"}, status=500)

    rows = [[_json_safe(v) for v in r] for r in result["rows"]]
    return _rows_to_xlsx_response(result["columns"], rows, "apteki_obzor")


@api_view(["GET"])
@permission_classes([HasScreen("DOCTOR_MGR")])
def doctor_managerial_export_api(request):
    """Врачи Обзор raporunu (ekrandaki ayni filtrelerle) .xlsx indirir."""
    from .views import DoctorManagerialService

    service = DoctorManagerialService()
    g = request.GET.get
    try:
        result = service.run(
            brand=(g("brand") or "").strip(),
            rep_type=(g("rep_type") or "REGIONS").strip(),
            parameter=(g("parameter") or "TOTAL_QUANTITY").strip(),
            country=(g("country") or "").strip(),
            district=(g("district") or "").strip(),
            region=(g("region") or "").strip(), city=(g("city") or "").strip(),
            speciality=(g("speciality") or "").strip(),
            sub_speciality=(g("sub_speciality") or "").strip(),
            clinic=(g("clinic") or "").strip(), medrep=(g("medrep") or "").strip(),
            activeness=(g("activeness") or "").strip(),
            begin=(g("begin") or "").strip().replace("-", ""),
            end=(g("end") or "").strip().replace("-", ""),
        )
    except Exception as exc:
        return Response({"error": f"Ошибка выгрузки: {exc}"}, status=500)

    rows = [[_json_safe(v) for v in r] for r in result["rows"]]
    return _rows_to_xlsx_response(result["columns"], rows, "vrachi_obzor")



# Tabloda gosterilecek kolonlar (entry ekranindaki ana alanlar).
# match_key bir @property (DB kolonu degil), o yuzden liste disinda.
_PHARMACY_API_COLUMNS = [
    ("id", "Id"),
    ("brand", "BRAND"),
    ("country", "Country"),
    ("area", "Area"),
    ("region", "Region"),
    ("city", "City"),
    ("district", "District"),
    ("metro", "METRO"),
    # PHARMACY_ID GROUP COMPANY'nin ONUNDE (Olga: ilk sayfada gorunsun).
    # Eski yeri (cornerNo'dan sonra, tablonun cok saginda) idi.
    ("pharmacy_id", "PHARMACY_ID"),
    ("group_company", "GROUP COMPANY"),
    ("subgroup_company", "SUBGROUP COMPANY"),
    ("marketing_staff", "Marketing Staff"),
    ("pharmacy_address", "PHARMACY ADDRESS"),
    ("assortiment", "ASSORTMENT"),
    ("pharmacy_category", "PHARMACY CATEGORY"),
    ("pharmacy_type", "PHARMACY_TYPE"),
    ("promo", "PROMO"),
    ("pharmacy_activeness", "Pharmacy Activeness"),
    ("pharmacy_activation_date", "Pharmacy Activation Date"),
    ("pharmacy_response_person", "PHARM HEAD NAME"),
    ("pharmacy_tel", "Pharmacy Tel"),
    ("pharmacy_email", "Pharmacy Email"),
    ("comments", "Comments"),
    ("full_address", "Full Address"),
    ("building_type", "Building Type"),
    ("country_code", "Country Code"),
    ("administrative_area_name", "Administrative Area Name"),
    ("sub_administrative_area_name", "Sub Administrative Area Name"),
    ("street", "Street"),
    ("homenumber", "Home Number"),
    ("point_y", "point_y"),
    ("point_x", "point_x"),
    ("assortiment1", "OBF"),
    ("pharmacy_group", "Pharm Group"),
    ("sku", "SKU"),
    ("cornerNo", "Corner No"),
    ("entry_user", "Entry User"),
    ("entry_date", "Entry Date"),
    ("pharmacist_name_1", "Pharmacist Name 1"),
    ("pharmacy_home_tel", "Pharmacist1 Tel"),
    ("pharmacist_name_2", "Pharmacist Name 2"),
    ("pharmacy_work_tel", "Pharmacist2 Tel"),
]

PHARMACY_API_BRANDS = [
    {"value": "SOLGAR", "label": "SOLGAR"},
    {"value": "BOUNTY", "label": "NATURES BOUNTY"},
]


@api_view(["GET"])
@permission_classes([HasScreen("PHARMACY")])
def pharmacy_api(request):
    """
    Pharmacy entry list API (read-only, paginated, searchable).

    Query params:
      brand   - SOLGAR / BOUNTY (default SOLGAR)
      page    - 1-based page (default 1)
      search  - name / city / address filter (optional)

    Response:
      {
        brands, brand, columns, rows, total_rows,
        page, num_pages, has_prev, has_next, search
      }
    """
    from .services import PharmacyViewService

    service = PharmacyViewService()

    brand = (request.GET.get("brand") or "SOLGAR").strip()
    search = (request.GET.get("search") or "").strip()
    try:
        page = int(request.GET.get("page", "1"))
    except (TypeError, ValueError):
        page = 1

    fkeys = [
        "country", "area", "region", "city", "group_company",
        "subgroup_company", "pharmacy_category", "pharmacy_type", "promo",
        "marketing_staff", "pharmacy_activeness", "pharmacy_address",
    ]
    filters = {k: (request.GET.get(k) or "").strip() for k in fkeys}

    # PROMO COKLU secim: ?promo=Баннер&promo=Стойка (getlist) VEYA tek '?promo='
    # (geri uyum). Secilenler VEYA mantigiyla filtrelenir (herhangi birine uyan).
    # 'UPDATED' OZELDIR: gercek bir promo degeri degil, оборудование girilmis +
    # eski PROMO'su dolu eczaneleri gosteren turetilmis isaret. Coklu secimde
    # UPDATED diger degerlerle birlikte secilebilir -> normal degerler promo_in,
    # UPDATED ise ekipmanli eczane PK kumesi (promo_or_ids) olarak OR'lanir.
    _promo_raw = [p.strip() for p in request.GET.getlist("promo") if p.strip()]
    if not _promo_raw and filters.get("promo"):
        _promo_raw = [filters["promo"]]
    _promo_updated = PROMO_UPDATED_LABEL in _promo_raw
    _promo_normal = [p for p in _promo_raw if p != PROMO_UPDATED_LABEL]
    # Tekli 'promo' db-filtresini devre disi birak; artik promo_in/promo_or_ids
    # uzerinden yurutuluyor (asagida service'e gecilir).
    filters["promo"] = ""

    # Satir-seviyesi guvenlik: SADECE saf saha temsilcisi (medrep) kendi
    # aptekalarini gorur. Yonetici/menecer — "Аптеки Обзор" (PHARM_MGR) ekrani
    # olan ya da is_staff/superuser — TUM aptekalari gorur. Ayrim is_staff'a
    # degil ekran yetkisine bagli: menecerin hesabi is_staff=False olsa da
    # PHARM_MGR ekrani varsa hepsini gormeli. Kisit SERVER tarafinda zorunlu —
    # panel kaldirmak tek basina yetmez, API dogrudan cagrilabilir. Eslesme
    # yoksa bos liste (guvenli taraf). Apteka tablosunda temsilci kolonu
    # 'marketing_staff'.
    # Medrep-adi (marketing_staff) kisiti SADECE gercek medrep'e. Territory
    # manager medrep DEGILDIR (kendi adina apteka yok -> liste BOSALIYORDU);
    # TM zaten asagida ULKE + BOLGE ile sinirlanir. 25.12.2026: TM -> atla.
    user = getattr(request, "user", None)
    if _is_row_restricted(user, "PHARM_MGR") and not _tm_is_territory_manager(user):
        name = ""
        try:
            name = _medrep_name_from_email(getattr(user, "email", "") or "")
        except Exception:
            name = ""
        filters["marketing_staff"] = name or "\x00__no_medrep_match__"

    # Kullanici-bazli ulke kisiti (coklu): service'e country_in/country_not_in
    # olarak gecir (is_staff/superuser -> kisit yok).
    _cmode, _ccountries = _user_country_filter(user)
    _country_kw = {}
    if _cmode == "only":
        _country_kw["country_in"] = _ccountries
    elif _cmode == "except":
        _country_kw["country_not_in"] = _ccountries

    # TERRITORY-MANAGER kapsam kisiti: TM kullanici bu tabloda da YALNIZ kendi
    # bolgesini (admin panelde girilen allowed_districts/allowed_regions) gorsun
    # — TM dashboard ile ayni kapsam. _tm_scope_regions:
    #   None     -> sinirsiz (is_staff): kisit yok.
    #   set(...) -> yalniz bu region'lar -> region_in.
    #   set()    -> kapsam yok -> region_in=[] -> hicbir satir (guvenli taraf).
    # Kisit SERVER tarafinda: API dogrudan cagrilsa da gecerli. is_staff zaten
    # None aldigi icin yonetici/superuser etkilenmez.
    # 25.12.2026 KARAR: TM apteka LISTESINDE kendi ulkesinin TUM aptekalarini
    # gorur — bolge (region) kisiti UYGULANMAZ (ulke kisiti _country_kw yeterli).
    # Ornegin Kazakhstan TM -> butun Kazakhstan aptekalari. (TM dashboard ve
    # yazma yetkisi kendi _tm_scope_regions kapsamini ayri kullanmaya devam eder;
    # burada SADECE goruntuleme kapsamini ulke seviyesine aciyoruz.)
    _tm_kw = {}

    # POS-class (оборудование class) filtresi — coklu, OR mantigi. Frontend
    # virgulle ayrilmis gonderir (pos_class=Стойка,Корнер). Secilen class'lardan
    # HERHANGI BIRINE sahip ekipmani olan aptekalarin PK id kumesi -> id_in.
    # Bos secim -> filtre yok. Secim var ama eslesen apteka yok -> id_in=[] ->
    # hicbir satir (dogru: o class'ta ekipmanli apteka yok). Sadece YENI
    # platform ekipmani (intern_pharmacy_equipment); eski corner_info disarida.
    _pos_class_kw = {}
    _pos_class_raw = (request.GET.get("pos_class") or "").strip()
    if _pos_class_raw:
        _classes = [c.strip() for c in _pos_class_raw.split(",") if c.strip()]
        if _classes:
            try:
                _pk_ids = _pharmacy_pk_ids_by_pos_class(brand, _classes)
            except Exception:
                _pk_ids = set()
            _pos_class_kw["id_in"] = list(_pk_ids)

    # PROMO coklu secim -> service kw. Normal degerler promo_in; 'UPDATED'
    # secildiyse ekipmani olan + eski PROMO'su DOLU eczanelerin PK kumesi
    # promo_or_ids olarak (satir gosterimiyle ayni kural: bos PROMO UPDATED
    # sayilmaz). Service bunlari VEYA'lar: promo IN (secilenler) OR id IN (UPDATED).
    _promo_kw = {}
    if _promo_normal:
        _promo_kw["promo_in"] = _promo_normal
    if _promo_updated:
        from .repositories import PharmacyRepository
        _upd_legacy = _equipment_legacy_ids(brand)
        _cleared_legacy = _promo_cleared_legacy_ids(brand)
        _upd_pk = set()
        try:
            _model = PharmacyRepository()._model_for(brand)
            # (a) ekipmani olan + eski PROMO'su DOLU eczaneler.
            if _upd_legacy:
                _upd_pk |= set(
                    _model.objects.filter(status=1,
                                          pharmacy_id__in=list(_upd_legacy))
                    .exclude(promo__isnull=True).exclude(promo="")
                    .values_list("id", flat=True)
                )
            # (b) eski promo'su ELLE TEMIZLENMIS eczaneler (promo bos; isaretli).
            if _cleared_legacy:
                _upd_pk |= set(
                    _model.objects.filter(status=1,
                                          pharmacy_id__in=list(_cleared_legacy))
                    .values_list("id", flat=True)
                )
        except Exception:
            _upd_pk = set()
        _promo_kw["promo_or_ids"] = list(_upd_pk)   # bos kume -> UPDATED eslesmez

    try:
        result = service.query(brand=brand, search=search, page=page,
                               **_country_kw, **_tm_kw, **_pos_class_kw,
                               **_promo_kw, **filters)
    except Exception as exc:
        return Response({"error": f"Ошибка загрузки: {exc}"}, status=500)

    # Model instance'larini satir listesine cevir (secili kolonlar)
    col_keys = [c[0] for c in _PHARMACY_API_COLUMNS]
    col_labels = [c[1] for c in _PHARMACY_API_COLUMNS]
    # PROMO='UPDATED': YENI platformdan (оборудование) giris yapilmis eczanelerin
    # legacy pharmacy_id kumesi. Satirin pharmacy_id'si bu kumedeyse PROMO
    # hucresi eski deger yerine 'UPDATED' gosterir.
    _equip_ids = _equipment_legacy_ids(brand)
    # 'Удалить старое промо' ile eski promo'su ELLE TEMIZLENMIS eczaneler: promo
    # DB'de bos ama tablo yine 'UPDATED' gostermeli (isaret platform tablosunda).
    _cleared_ids = _promo_cleared_legacy_ids(brand)
    # BRAND kolonu: PharmacySolgar modelinde 'brand' alani YOK (sadece Bounty'de
    # var) -> getattr bos/None doner, kolon bos gorunurdu (Olga). Bu ekran zaten
    # brand'e gore filtreli (sagdaki dropdown), yani hangi marka oldugu bellidir:
    # satir brand'i bos ise secili brand'i goster (SOLGAR/OBF/BOUNTY).
    rows = []
    for rec in result["records"]:
        _rec_pid = getattr(rec, "pharmacy_id", None)
        _has_equip = bool(_rec_pid) and _rec_pid in _equip_ids
        _is_cleared = bool(_rec_pid) and _rec_pid in _cleared_ids
        # 'UPDATED' iki durumda yazilir:
        #  (a) PROMO zaten DOLU (eski deger var) VE оборудование girilmis, ya da
        #  (b) eski promo 'Удалить старое промо' ile temizlenmis (promo bos ama
        #      isaretli) — Olga: temizlenen satir UPDATED gosterir.
        # PROMO bos VE isaretsiz ise dokunulmaz (bos kalir — hic promo yok).
        _old_promo = (getattr(rec, "promo", "") or "").strip()
        _is_updated = (_has_equip and bool(_old_promo)) or _is_cleared
        row = []
        for k in col_keys:
            v = getattr(rec, k, "")
            if k == "brand" and not (v or "").strip():
                v = brand
            # оборудование girilmis + PROMO doluysa -> 'UPDATED' (eski degeri gizler).
            elif k == "promo" and _is_updated:
                v = PROMO_UPDATED_LABEL
            row.append(_json_safe(v))
        rows.append(row)

    return Response({
        "brands": PHARMACY_API_BRANDS,
        "brand": brand,
        "columns": col_labels,
        "rows": rows,
        "total_rows": result["total_rows"],
        "page": result["page"],
        "num_pages": result["num_pages"],
        "has_prev": result["has_prev"],
        "has_next": result["has_next"],
        "search": search,
        "filters": filters,
    })



def _rows_to_xlsx_response(columns, rows, filename):
    """Kolon basliklari + satir listesini .xlsx indirmesine cevir.

    columns: ["ID","Country",...] (etiketler). rows: [[v,v,...], ...].
    filename: indirilecek dosya adi (uzantisiz; .xlsx eklenir).
    Tum export endpoint'leri (Аптеки/Врачи/raporlar) bunu kullanir -> tutarli.
    """
    from io import BytesIO
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from django.http import HttpResponse

    wb = Workbook()
    ws = wb.active
    ws.title = "Данные"

    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill("solid", fgColor="4F6F8F")
    ws.append([str(c) for c in columns])
    for cell in ws[1]:
        cell.font = header_font
        cell.fill = header_fill

    for r in rows:
        ws.append(["" if v is None else v for v in r])

    # Basit kolon genisligi (okunur olsun).
    for i, _c in enumerate(columns, start=1):
        from openpyxl.utils import get_column_letter
        ws.column_dimensions[get_column_letter(i)].width = 20

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    resp = HttpResponse(
        buf.read(),
        content_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
    )
    safe_name = (filename or "export").strip() or "export"
    resp["Content-Disposition"] = f'attachment; filename="{safe_name}.xlsx"'
    return resp


def _report_export_via(report_api_fn, request, filename):
    """Bir rapor API fonksiyonunu (chain_sales_report_api / distributor_report_api
    gibi, DRF Response donen) ic cagiriyla calistirip dondugu report.columns +
    report.rows'u .xlsx'e cevirir. Boylece export, EKRANDAKI raporun BIREBIR
    aynisini uretir — rapor mantigi kopyalanmaz. 'run=1' garanti edilir."""
    # Ayni GET parametreleriyle ama run=1 zorunlu: query'i kopyalayip set et.
    # report_api_fn de @api_view — DRF Request degil, alttaki HttpRequest'i
    # bekler (yoksa AssertionError -> her zaman 500). GET'i de onun uzerinde
    # degistiriyoruz ki ic Request run=1'i gorsun.
    http_req = getattr(request, "_request", request)
    try:
        http_req.GET = http_req.GET.copy()
        http_req.GET["run"] = "1"
    except Exception:
        pass
    try:
        resp = report_api_fn(http_req)
        data = getattr(resp, "data", None) or {}
    except Exception as exc:
        return Response({"error": f"Ошибка выгрузки: {exc}"}, status=500)
    if data.get("error"):
        return Response({"error": data["error"]}, status=400)
    report = data.get("report") or {}
    columns = report.get("columns", []) or []
    rows = report.get("rows", []) or []
    return _rows_to_xlsx_response(columns, rows, filename)


@api_view(["GET"])
@permission_classes([HasScreen("CHAIN_REPORT")])
def chain_sales_report_export_api(request):
    """Просмотр АС (chain_sales_report_api) ekrandaki raporu .xlsx indirir.

    Sayfanin GERCEKTE kullandigi rapor (chain_sales_report_api, ay-ay matris)
    ic cagiriyla uretilir; ekrandakiyle birebir."""
    return _report_export_via(chain_sales_report_api, request, "prosmotr_as")


@api_view(["GET"])
@permission_classes([HasScreen("SALES_OBS")])
def distributor_report_export_api(request):
    """Просмотр Дистр (distributor_report_api) ekrandaki raporu .xlsx indirir.

    Sayfanin GERCEKTE kullandigi distributor raporu (haftalik pivot) ic
    cagiriyla uretilir; ekrandakiyle birebir."""
    return _report_export_via(distributor_report_api, request, "prosmotr_distr")


@api_view(["GET"])
@permission_classes([HasScreen("PHARMACY")])
def pharmacy_export_api(request):
    """Аптеки listesini (filtrelenmis, TUM satirlar) .xlsx olarak indirir.

    pharmacy_api ile AYNI filtre + satir-guvenlik mantigini kullanir; tek fark
    sayfalama YOK — tum eslesen kayitlar tek dosyada. 'Скачать в Excel' butonu
    bunu cagirir."""
    from .services import PharmacyViewService

    service = PharmacyViewService()
    brand = (request.GET.get("brand") or "SOLGAR").strip()
    search = (request.GET.get("search") or "").strip()
    fkeys = [
        "country", "area", "region", "city", "group_company",
        "subgroup_company", "pharmacy_category", "pharmacy_type", "promo",
        "marketing_staff", "pharmacy_activeness", "pharmacy_address",
    ]
    filters = {k: (request.GET.get(k) or "").strip() for k in fkeys}
    # PROMO coklu secim (pharmacy_api ile AYNI mantik): ?promo=... getlist,
    # VEYA'li filtre; 'UPDATED' promo_or_ids, normal degerler promo_in.
    _promo_raw = [p.strip() for p in request.GET.getlist("promo") if p.strip()]
    if not _promo_raw and filters.get("promo"):
        _promo_raw = [filters["promo"]]
    _promo_updated = PROMO_UPDATED_LABEL in _promo_raw
    _promo_normal = [p for p in _promo_raw if p != PROMO_UPDATED_LABEL]
    filters["promo"] = ""

    # Medrep-adi (marketing_staff) kisiti SADECE gercek medrep'e. Territory
    # manager medrep DEGILDIR (kendi adina apteka yok -> liste BOSALIYORDU);
    # TM zaten asagida ULKE + BOLGE ile sinirlanir. 25.12.2026: TM -> atla.
    user = getattr(request, "user", None)
    if _is_row_restricted(user, "PHARM_MGR") and not _tm_is_territory_manager(user):
        name = ""
        try:
            name = _medrep_name_from_email(getattr(user, "email", "") or "")
        except Exception:
            name = ""
        filters["marketing_staff"] = name or "\x00__no_medrep_match__"

    # Excel export, tablodaki (pharmacy_api) ile AYNI satir-guvenligini
    # uygulamali — yoksa TM/ulke-kisitli kullanici 'Скачать' ile tum veriyi
    # cekebilir. Ulke kisiti (coklu). 25.12.2026: TM icin bolge (region) kisiti
    # UYGULANMAZ — TM kendi ulkesinin TUM aptekalarini gorur (yukaridaki ana
    # liste ile ayni kural).
    _cmode, _ccountries = _user_country_filter(user)
    _sec_kw = {}
    if _cmode == "only":
        _sec_kw["country_in"] = _ccountries
    elif _cmode == "except":
        _sec_kw["country_not_in"] = _ccountries

    # оборудование girilmis eczanelerin legacy pharmacy_id kumesi (hem 'UPDATED'
    # satir etiketi hem de UPDATED filtresi icin).
    _equip_ids = _equipment_legacy_ids(brand)

    # POS-class (Оборудование) filtresi — pharmacy_api ile AYNI. Eksikse 'Скачать'
    # bu filtreyi yok sayip TUM veriyi indiriyordu (tablo daraliyor ama Excel
    # tum veriyi veriyordu). pos_class coklu, OR: secilen class'lardan birine
    # sahip ekipmanli eczanelerin PK kumesi -> id_in. Secim var ama eslesme yok
    # -> id_in=[] -> hicbir satir (dogru). service.query'ye asagida gecilir.
    _pos_class_kw = {}
    _pos_class_raw = (request.GET.get("pos_class") or "").strip()
    if _pos_class_raw:
        _classes = [c.strip() for c in _pos_class_raw.split(",") if c.strip()]
        if _classes:
            try:
                _pk_ids = _pharmacy_pk_ids_by_pos_class(brand, _classes)
            except Exception:
                _pk_ids = set()
            _pos_class_kw["id_in"] = list(_pk_ids)

    _extra_kw = {}
    if _promo_normal:
        _extra_kw["promo_in"] = _promo_normal
    if _promo_updated:
        from .repositories import PharmacyRepository
        _upd_pk = set()
        if _equip_ids:
            try:
                _model = PharmacyRepository()._model_for(brand)
                _upd_pk = set(
                    _model.objects.filter(status=1,
                                          pharmacy_id__in=list(_equip_ids))
                    .exclude(promo__isnull=True).exclude(promo="")
                    .values_list("id", flat=True)
                )
            except Exception:
                _upd_pk = set()
        _extra_kw["promo_or_ids"] = list(_upd_pk)

    col_keys = [c[0] for c in _PHARMACY_API_COLUMNS]
    col_labels = [c[1] for c in _PHARMACY_API_COLUMNS]
    rows = []
    try:
        page = 1
        while True:
            result = service.query(brand=brand, search=search, page=page,
                                   **_sec_kw, **_extra_kw, **_pos_class_kw,
                                   **filters)
            for rec in result["records"]:
                _rec_pid = getattr(rec, "pharmacy_id", None)
                _has_equip = bool(_rec_pid) and _rec_pid in _equip_ids
                # 'UPDATED' sadece PROMO dolu + оборудование girilmisse (pharmacy_api
                # ile ayni kural); bos PROMO'ya dokunulmaz.
                _old_promo = (getattr(rec, "promo", "") or "").strip()
                _is_updated = _has_equip and bool(_old_promo)
                row = []
                for k in col_keys:
                    v = getattr(rec, k, "")
                    if k == "promo" and _is_updated:
                        v = PROMO_UPDATED_LABEL
                    row.append(_json_safe(v))
                rows.append(row)
            if not result.get("has_next"):
                break
            page += 1
            if page > 2000:  # guvenlik siniri (cok buyuk veri)
                break
    except Exception as exc:
        return Response({"error": f"Ошибка выгрузки: {exc}"}, status=500)

    return _rows_to_xlsx_response(col_labels, rows, f"apteki_{brand.lower()}")


# Tabloda gosterilecek kolonlar (doctor entry ana alanlari).
_DOCTOR_API_COLUMNS = [
    ("id", "ID"),
    ("brand", "Brand"),
    ("country", "Country"),
    ("area", "Area"),
    ("region", "Region"),
    ("district", "District"),
    ("city", "City"),
    ("activeness", "Activeness"),
    ("medrep", "Medrep"),
    ("doctor_date", "Activation Date"),
    ("doctor_name", "Doctor Name"),
    ("unified_specialty", "Унифицированная спец."),
    ("specialty", "Специальность"),
    ("position_regalia", "Должность"),
    ("category", "Category"),
    ("clinic_name", "Clinic Name"),
    ("clinic_status", "Clinic Category"),
    ("clinic_address", "Clinic Address"),
    ("clinic_count", "Clinic Count"),
    ("key_person", "Key Person"),
    ("doctor_tel", "Doctor Tel"),
    ("doctor_email", "Doctor Email"),
    ("full_address", "Full Address"),
    ("building_type", "Building Type"),
    ("country_code", "Country Code"),
    ("administrative_area_name", "Administrative Area Name"),
    ("sub_administrative_area_name", "Sub Administrative Area Name"),
    ("street", "Street"),
    ("homenumber", "Home Number"),
    ("point_y", "point_y"),
    ("point_x", "point_x"),
    ("entry_user", "Entry User"),
    ("entry_date", "Entry Date"),
    ("clinic_name1", "Clinic Name 1"),
]

# doctor_data'da brand tam isim olarak saklanir (SOLGAR / NATURES BOUNTY).
DOCTOR_API_BRANDS = [
    {"value": "", "label": "Все"},
    {"value": "SOLGAR", "label": "SOLGAR"},
    {"value": "NATURES BOUNTY", "label": "NATURES BOUNTY"},
]


@api_view(["GET"])
@permission_classes([HasScreen("DOCTOR")])
def doctor_api(request):
    """
    Doctor entry list API (read-only, paginated, searchable).

    Query params:
      brand   - "" (all) / SOLGAR / "NATURES BOUNTY"
      page    - 1-based page (default 1)
      search  - name / city / clinic filter (optional)

    Response:
      {
        brands, brand, columns, rows, total_rows,
        page, num_pages, has_prev, has_next, search
      }
    """
    from .services import DoctorViewService

    service = DoctorViewService()

    brand = (request.GET.get("brand") or "").strip()
    search = (request.GET.get("search") or "").strip()
    try:
        page = int(request.GET.get("page", "1"))
    except (TypeError, ValueError):
        page = 1

    # Ustteki parametre dropdownlari -> tablo filtreleri. Secince tablo dinamik
    # daralir (pharmacy_api ile ayni mantik). DoctorViewService.query hepsini
    # destekliyor; bos olanlar yok sayilir.
    dkeys = [
        "country", "area", "region", "city", "medrep", "specialty",
        "unified_specialty", "category", "activeness", "clinic_status",
    ]
    filters = {k: (request.GET.get(k) or "").strip() for k in dkeys}

    # Satir-seviyesi guvenlik: SADECE saf saha temsilcisi (medrep) kendi
    # doktorlarini gorur (medrep = kendi adi). Yonetici/menecer — "Врачи Обзор"
    # (DOCTOR_MGR) ekrani olan ya da is_staff/superuser — TUM doktorlari gorur.
    # Ayrim is_staff'a degil ekran yetkisine bagli: menecerin hesabi
    # is_staff=False olsa da DOCTOR_MGR ekrani varsa hepsini gormeli. Kisit
    # SERVER tarafinda zorunlu — frontend panelini kaldirmak tek basina yetmez,
    # API dogrudan cagrilabilir. Eslesme yoksa bos liste (guvenli taraf).
    # Medrep-adi kisiti SADECE gercek medrep'e. TM medrep degil -> atla
    # (TM ulke+bolge ile zaten sinirli; aksi halde doktor listesi bosaliyordu).
    user = getattr(request, "user", None)
    if _is_row_restricted(user, "DOCTOR_MGR") and not _tm_is_territory_manager(user):
        name = ""
        try:
            name = _medrep_name_from_email(getattr(user, "email", "") or "")
        except Exception:
            name = ""
        # Eslesme yoksa: eslesmeyecek bir sentinel -> bos liste (guvenli taraf).
        filters["medrep"] = name or "\x00__no_medrep_match__"

    # Kullanici-bazli ulke kisiti (coklu).
    _cmode, _ccountries = _user_country_filter(user)
    _country_kw = {}
    if _cmode == "only":
        _country_kw["country_in"] = _ccountries
    elif _cmode == "except":
        _country_kw["country_not_in"] = _ccountries

    try:
        result = service.query(brand=brand, search=search, page=page,
                               **_country_kw, **filters)
    except Exception as exc:
        return Response({"error": f"Ошибка загрузки: {exc}"}, status=500)

    col_keys = [c[0] for c in _DOCTOR_API_COLUMNS]
    col_labels = [c[1] for c in _DOCTOR_API_COLUMNS]
    rows = []
    for rec in result["records"]:
        rows.append([_json_safe(getattr(rec, k, "")) for k in col_keys])

    return Response({
        "brands": DOCTOR_API_BRANDS,
        "brand": brand,
        "columns": col_labels,
        "rows": rows,
        "total_rows": result["total_rows"],
        "page": result["page"],
        "num_pages": result["num_pages"],
        "has_prev": result["has_prev"],
        "has_next": result["has_next"],
        "search": search,
    })


@api_view(["GET"])
@permission_classes([HasScreen("DOCTOR")])
def doctor_export_api(request):
    """Врачи listesini (filtrelenmis, TUM satirlar) .xlsx olarak indirir.

    doctor_api ile AYNI filtre + satir-guvenlik mantigi; sayfalama YOK.
    'Скачать в Excel' butonu bunu cagirir."""
    from .services import DoctorViewService

    service = DoctorViewService()
    brand = (request.GET.get("brand") or "").strip()
    search = (request.GET.get("search") or "").strip()
    dkeys = [
        "country", "area", "region", "city", "medrep", "specialty",
        "unified_specialty", "category", "activeness", "clinic_status",
    ]
    filters = {k: (request.GET.get(k) or "").strip() for k in dkeys}

    # Medrep-adi kisiti SADECE gercek medrep'e. TM medrep degil (kendi adina
    # doktor yok -> liste bosaliyordu); TM zaten ulke+bolge ile sinirlanir.
    user = getattr(request, "user", None)
    if _is_row_restricted(user, "DOCTOR_MGR") and not _tm_is_territory_manager(user):
        name = ""
        try:
            name = _medrep_name_from_email(getattr(user, "email", "") or "")
        except Exception:
            name = ""
        filters["medrep"] = name or "\x00__no_medrep_match__"

    # Kullanici-bazli ulke kisiti (export de ana liste ile ayni kapsamda olsun;
    # TM -> kendi ulkesinin tum doktorlari). 25.12.2026.
    _cmode, _ccountries = _user_country_filter(user)
    _country_kw = {}
    if _cmode == "only":
        _country_kw["country_in"] = _ccountries
    elif _cmode == "except":
        _country_kw["country_not_in"] = _ccountries

    col_keys = [c[0] for c in _DOCTOR_API_COLUMNS]
    col_labels = [c[1] for c in _DOCTOR_API_COLUMNS]
    rows = []
    try:
        page = 1
        while True:
            result = service.query(brand=brand, search=search, page=page,
                                   **_country_kw, **filters)
            for rec in result["records"]:
                rows.append([_json_safe(getattr(rec, k, "")) for k in col_keys])
            if not result.get("has_next"):
                break
            page += 1
            if page > 2000:
                break
    except Exception as exc:
        return Response({"error": f"Ошибка выгрузки: {exc}"}, status=500)

    return _rows_to_xlsx_response(col_labels, rows, "vrachi")



import datetime as _dt

CHAIN_REPORT_BRANDS_API = [
    {"value": "", "label": "Все"},
    {"value": "SL", "label": "SOLGAR"},
    {"value": "BN", "label": "NATURES BOUNTY"},
#   {"value": "OFB", "label": "OTHERS"},     
    ]

_CHAIN_REPORT_PAGE_SIZE = 200


@api_view(["GET"])
@permission_classes([HasScreen("CHAIN_REPORT")])
def chain_report_api(request):
    """
    Chain sales report API (Аптечная сеть продаж). Date-range chain sales with
    brand totals, paginated table.

    Query params (all optional):
      brand, chain_name, country, city, date_from, date_to, search (q)
      main_group, sub_group, region, district
      page

    Response:
      {
        brands, columns, rows, total_rows, page, num_pages, has_prev, has_next,
        totals: {solgar_count, solgar_amount, bounty_count, bounty_amount},
        f: {...echoed filters...}
      }
    """
    from .services import SalesViewService

    service = SalesViewService()

    filters = {}
    date_from = (request.GET.get("date_from") or "").strip()
    date_to = (request.GET.get("date_to") or "").strip()
    if date_from:
        try:
            filters["date_from"] = _dt.datetime.strptime(date_from, "%Y-%m-%d").date()
        except ValueError:
            pass
    if date_to:
        try:
            filters["date_to"] = _dt.datetime.strptime(date_to, "%Y-%m-%d").date()
        except ValueError:
            pass
    for key in ("chain_name", "country", "brand", "city"):
        val = (request.GET.get(key) or "").strip()
        if val:
            filters[key] = val
    search = (request.GET.get("q") or request.GET.get("search") or "").strip()
    if search:
        filters["search"] = search

    main_group = (request.GET.get("main_group") or "").strip()
    sub_group = (request.GET.get("sub_group") or "").strip()
    region = (request.GET.get("region") or "").strip()
    district = (request.GET.get("district") or "").strip()

    # SALES (default) / STOCK. STOCK secilince rapor stok (remaining)
    # degerlerini gosterir.
    stock_sales = (request.GET.get("stock_sales") or "SALES").strip().upper()
    if stock_sales not in ("SALES", "STOCK"):
        stock_sales = "SALES"

    try:
        page = int(request.GET.get("page", "1"))
    except (TypeError, ValueError):
        page = 1
    if page < 1:
        page = 1

    try:
        result = service.chain_report(
            main_group=main_group, sub_group=sub_group,
            region=region, district=district, stock_sales=stock_sales,
            page=page, page_size=_CHAIN_REPORT_PAGE_SIZE, **filters
        )
    except Exception as exc:
        return Response({"error": f"Ошибка отчета: {exc}"}, status=500)

    columns = ["Компания", "Наименование", "Сеть", "Дата", "Город",
               "Аптека", "Кол-во", "Сумма"]

    # Tarih araligi zorunlu — secilmemisse bos sonuc + bilgi mesaji.
    if result.get("needs_date_range"):
        return Response({
            "brands": CHAIN_REPORT_BRANDS_API,
            "columns": columns,
            "rows": [],
            "total_rows": 0,
            "page": 1, "num_pages": 1,
            "has_prev": False, "has_next": False,
            "message": "Выберите период (дата с и дата по) для формирования отчёта.",
            "needs_date_range": True,
            "totals": {"solgar_count": 0, "solgar_amount": 0,
                       "bounty_count": 0, "bounty_amount": 0},
            "f": {
                "brand": request.GET.get("brand", ""), "chain_name": request.GET.get("chain_name", ""),
                "country": request.GET.get("country", ""), "city": request.GET.get("city", ""),
                "date_from": date_from, "date_to": date_to, "search": search,
                "stock_sales": stock_sales,
            },
        })

    # service dict satirlari (kaynak-agnostik) -> tablo satirlari.
    rows = []
    for r in result["rows"]:
        rd = r.get("report_date")
        rows.append([
            _json_safe(r.get("brand_label", "")),
            _json_safe(r.get("product_name", "")),
            _json_safe(r.get("chain_name", "")),
            rd.strftime("%d.%m.%Y") if rd else "",
            _json_safe(r.get("city", "") or ""),
            _json_safe(r.get("pharmacy", "") or ""),
            _json_safe(r.get("count", 0)),
            _json_safe(r.get("amount", 0)),
        ])

    return Response({
        "brands": CHAIN_REPORT_BRANDS_API,
        "columns": columns,
        "rows": rows,
        "total_rows": result["total_rows"],
        "page": result["page"],
        "num_pages": result["num_pages"],
        "has_prev": result["has_prev"],
        "has_next": result["has_next"],
        "totals": {
            "solgar_count": _json_safe(result.get("solgar_count", 0)),
            "solgar_amount": _json_safe(result.get("solgar_amount", 0)),
            "bounty_count": _json_safe(result.get("bounty_count", 0)),
            "bounty_amount": _json_safe(result.get("bounty_amount", 0)),
        },
        "f": {
            "brand": request.GET.get("brand", ""), "chain_name": request.GET.get("chain_name", ""),
            "country": request.GET.get("country", ""), "city": request.GET.get("city", ""),
            "date_from": date_from, "date_to": date_to, "search": search,
            "stock_sales": stock_sales,
        },
    })


@api_view(["GET"])
@permission_classes([HasScreen("CHAIN_REPORT")])
def chain_report_export_api(request):
    """Просмотр АС (zincir satis raporu) ekrandaki filtrelerle .xlsx indirir.

    chain_report_api ile AYNI filtreler; sayfalama YOK (tum sayfalar birlesir).
    Tarih araligi zorunlu — secilmemisse bos dosya doner."""
    from .services import SalesViewService

    service = SalesViewService()
    filters = {}
    date_from = (request.GET.get("date_from") or "").strip()
    date_to = (request.GET.get("date_to") or "").strip()
    for key, dstr in (("date_from", date_from), ("date_to", date_to)):
        if dstr:
            try:
                filters[key] = _dt.datetime.strptime(dstr, "%Y-%m-%d").date()
            except ValueError:
                pass
    for key in ("chain_name", "country", "brand", "city"):
        val = (request.GET.get(key) or "").strip()
        if val:
            filters[key] = val
    search = (request.GET.get("q") or request.GET.get("search") or "").strip()
    if search:
        filters["search"] = search
    main_group = (request.GET.get("main_group") or "").strip()
    sub_group = (request.GET.get("sub_group") or "").strip()
    region = (request.GET.get("region") or "").strip()
    district = (request.GET.get("district") or "").strip()

    # SALES (default) / STOCK — ekrandaki secimle tutarli dis aktarim.
    stock_sales = (request.GET.get("stock_sales") or "SALES").strip().upper()
    if stock_sales not in ("SALES", "STOCK"):
        stock_sales = "SALES"

    columns = ["Компания", "Наименование", "Сеть", "Дата", "Город",
               "Аптека", "Кол-во", "Сумма"]
    rows = []
    try:
        page = 1
        while True:
            result = service.chain_report(
                main_group=main_group, sub_group=sub_group,
                region=region, district=district, stock_sales=stock_sales,
                page=page, page_size=_CHAIN_REPORT_PAGE_SIZE, **filters
            )
            if result.get("needs_date_range"):
                # Tarih araligi yoksa bos dosya (ekranla tutarli).
                return _rows_to_xlsx_response(columns, [], "prosmotr_as")
            for r in result["rows"]:
                rd = r.get("report_date")
                rows.append([
                    _json_safe(r.get("brand_label", "")),
                    _json_safe(r.get("product_name", "")),
                    _json_safe(r.get("chain_name", "")),
                    rd.strftime("%d.%m.%Y") if rd else "",
                    _json_safe(r.get("city", "") or ""),
                    _json_safe(r.get("pharmacy", "") or ""),
                    _json_safe(r.get("count", 0)),
                    _json_safe(r.get("amount", 0)),
                ])
            if not result.get("has_next"):
                break
            page += 1
            if page > 5000:
                break
    except Exception as exc:
        return Response({"error": f"Ошибка выгрузки: {exc}"}, status=500)

    return _rows_to_xlsx_response(columns, rows, "prosmotr_as")



SALES_OBS_COMP_TYPES_API = [
    {"value": "SL", "label": "SOLGAR"},
    {"value": "OS", "label": "OBF"},
    {"value": "BN", "label": "NATURES BOUNTY"},
]


@api_view(["GET"])
@permission_classes([HasScreen("SALES_OBS")])
def sales_obs_api(request):
    """
    Sales Report Observation API (Просмотр Сток и Продажа). Monthly CHAIN_SALES
    pivot report. Returns filter options plus, when a valid date range is given,
    the pivot (columns + rows).

    Query params:
      comp_type  - SL / OS / BN (default SL)
      begin, end - YYYY-MM-DD (both required to run)
      chain, country - optional filters

    Response:
      {
        comp_types, options: {chains, countries},
        report: {columns, rows, total_rows} | null,
        error, f
      }
    """
    from .services import ReportService

    service = ReportService()

    comp_type = (request.GET.get("comp_type") or "SL").strip()
    begin = (request.GET.get("begin") or "").strip()
    end = (request.GET.get("end") or "").strip()
    chain = (request.GET.get("chain") or "").strip()
    country = (request.GET.get("country") or "").strip()
    area = (request.GET.get("area") or "").strip()
    region = (request.GET.get("region") or "").strip()
    city = (request.GET.get("city") or "").strip()
    medrep = (request.GET.get("medrep") or "").strip()
    main_group = (request.GET.get("main_group") or "").strip()
    sub_group = (request.GET.get("sub_group") or "").strip()
    product_name = (request.GET.get("product_name") or "").strip()

    try:
        options = service.dropdown_options(comp_type)
    except Exception:
        options = {"chains": [], "countries": [], "main_groups": [], "sub_groups": []}

    report = None
    error = ""
    if begin and end:
        # Tarih araligi limiti: distributör raporlari max 3 ay.
        _rng_err = _date_range_error(begin, end, 3)
        if _rng_err:
            error = _rng_err
        b = begin.replace("-", "")
        e = end.replace("-", "")
        if not error and len(b) == 8 and len(e) == 8 and b.isdigit() and e.isdigit():
            try:
                result = service.run_chain_sales(
                    comp_type, b, e, chain=chain, country=country,
                    area=area, region=region, city=city, medrep=medrep,
                    main_group=main_group, sub_group=sub_group,
                    product_name=product_name,
                )
                rows = [[_json_safe(v) for v in r] for r in result["rows"]]
                report = {
                    "columns": result["columns"],
                    "rows": rows,
                    "total_rows": result.get("total_rows", len(rows)),
                }
            except Exception as exc:
                error = f"Ошибка отчета: {exc}"
        else:
            error = "Неверный формат даты."

    return Response({
        "comp_types": SALES_OBS_COMP_TYPES_API,
        "options": {
            "chains": list(options.get("chains", [])),
            "countries": list(options.get("countries", [])),
            "main_groups": list(options.get("main_groups", [])),
            "sub_groups": list(options.get("sub_groups", [])),
        },
        "report": report,
        "error": error,
        "f": {"comp_type": comp_type, "begin": begin, "end": end,
              "chain": chain, "country": country, "area": area,
              "region": region, "city": city, "medrep": medrep,
              "main_group": main_group, "sub_group": sub_group,
              "product_name": product_name},
    })


@api_view(["GET"])
@permission_classes([HasScreen("SALES_OBS")])
def sales_obs_export_api(request):
    """Просмотр Дистр (aylik pivot raporu) ekrandaki filtrelerle .xlsx indirir.

    sales_obs_api ile AYNI filtreler. Tarih araligi (begin+end) zorunlu —
    yoksa bos dosya doner."""
    from .services import ReportService

    service = ReportService()
    g = request.GET.get
    comp_type = (g("comp_type") or "SL").strip()
    begin = (g("begin") or "").strip()
    end = (g("end") or "").strip()

    if not (begin and end):
        return _rows_to_xlsx_response([], [], "prosmotr_distr")

    b = begin.replace("-", "")
    e = end.replace("-", "")
    _rng_err = _date_range_error(begin, end, 3)
    if _rng_err or not (len(b) == 8 and len(e) == 8 and b.isdigit() and e.isdigit()):
        return _rows_to_xlsx_response([], [], "prosmotr_distr")

    try:
        result = service.run_chain_sales(
            comp_type, b, e,
            chain=(g("chain") or "").strip(), country=(g("country") or "").strip(),
            area=(g("area") or "").strip(), region=(g("region") or "").strip(),
            city=(g("city") or "").strip(), medrep=(g("medrep") or "").strip(),
            main_group=(g("main_group") or "").strip(),
            sub_group=(g("sub_group") or "").strip(),
            product_name=(g("product_name") or "").strip(),
        )
    except Exception as exc:
        return Response({"error": f"Ошибка выгрузки: {exc}"}, status=500)

    rows = [[_json_safe(v) for v in r] for r in result["rows"]]
    return _rows_to_xlsx_response(result["columns"], rows, "prosmotr_distr")


# ==================== Sales Obs Filter Options API (cascading geo) ====================

@api_view(["GET"])
@permission_classes([HasScreen("SALES_OBS")])
def sales_obs_filter_options_api(request):
    """
    Cascading geographic dropdown for the Sales Report Observation screen.
    Country -> Area -> Region -> City, each level narrowed by parents.

    Query params: level (area/region/city), country, area, region
    """
    from .services import ReportService

    level = (request.GET.get("level") or "").strip()
    country = (request.GET.get("country") or "").strip()
    area = (request.GET.get("area") or "").strip()
    region = (request.GET.get("region") or "").strip()

    # Ürün kademesi: level=product_name, main_group + sub_group parametreleriyle.
    if level == "product_name":
        main_group = (request.GET.get("main_group") or "").strip()
        sub_group = (request.GET.get("sub_group") or "").strip()
        # Grup secilmeden TUM urunleri dondurmek cok agir (binlerce) ve
        # tarayiciyi kilitler. En az bir grup filtresi sart.
        if not main_group and not sub_group:
            return Response({"level": level, "options": []})
        try:
            options = ReportService().product_names(main_group, sub_group)
        except Exception:
            options = []
        return Response({"level": level, "options": list(options[:500])})

    try:
        options = ReportService().cascade_options(
            level, country=country, area=area, region=region
        )
    except Exception:
        options = []

    return Response({"level": level, "options": list(options)})



import datetime as _dt_dash
from django.core.cache import cache as _dash_cache


def _dash_int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


def _dashboard_my_cards(request):
    """Giris yapan medrep'in KENDI apteka + doktor kayit sayilari.

    Sadece medrep (Сотрудник, is_staff=False) icin dondurulur; admin/menecer
    icin None (frontend kartlari gostermez). Sayim medrep satir-filtresiyle
    birebir ayni: apteka marketing_staff = kendi adi, doctor medrep = kendi
    adi, status=1. Isim solgar_org.employees'ten (me_api ile ayni kaynak).
    Kullaniciya ozel oldugu icin dashboard'in global cache'inden BAGIMSIZ,
    her istekte hesaplanir. Eslesme yoksa (ad bos) 0."""
    user = getattr(request, "user", None)
    if not (user and user.is_authenticated) or user.is_staff:
        return None

    try:
        name = _medrep_name_from_email(getattr(user, "email", "") or "")
    except Exception:
        name = ""
    if not name:
        return {"medrep_name": "", "pharmacies": 0, "doctors": 0}

    from django.db.models import Count

    def _norm(v):
        """Bos/None degerleri tek bir '—' etiketinde topla."""
        s = (str(v).strip() if v is not None else "")
        return s or "—"

    # --- Apteka: toplam + region x category kirilimi (SOLGAR+BOUNTY birlesik) ---
    # Yoneticinin SQL'i: union all (solgar+bounty) -> group by region, category.
    pharmacies = 0
    ph_breakdown = {}  # (region, category) -> count
    try:
        from .repositories import PharmacyRepository
        pr = PharmacyRepository()
        for brand in ("SOLGAR", "BOUNTY"):
            model = pr._model_for(brand)
            qs = (model.objects.filter(status=1, marketing_staff=name)
                  .values("region", "pharmacy_category")
                  .annotate(c=Count("*")))
            for row in qs:
                key = (_norm(row["region"]), _norm(row["pharmacy_category"]))
                ph_breakdown[key] = ph_breakdown.get(key, 0) + row["c"]
                pharmacies += row["c"]
    except Exception:
        pharmacies = 0
        ph_breakdown = {}

    # --- Doktor: toplam + region x category kirilimi ---
    doctors = 0
    dr_breakdown = {}
    try:
        from .models import Doctor
        qs = (Doctor.objects.filter(status=1, medrep=name)
              .values("region", "category")
              .annotate(c=Count("*")))
        for row in qs:
            key = (_norm(row["region"]), _norm(row["category"]))
            dr_breakdown[key] = dr_breakdown.get(key, 0) + row["c"]
            doctors += row["c"]
    except Exception:
        doctors = 0
        dr_breakdown = {}

    def _rows(bd):
        # category'ye gore sirala (SQL'deki 'order by category'), sonra region.
        return [
            {"region": r, "category": cat, "count": n}
            for (r, cat), n in sorted(bd.items(), key=lambda kv: (kv[0][1], kv[0][0]))
        ]

    return {
        "medrep_name": name,
        "pharmacies": pharmacies,
        "doctors": doctors,
        "pharmacy_breakdown": _rows(ph_breakdown),
        "doctor_breakdown": _rows(dr_breakdown),
    }


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def dashboard_api(request):
    """
    Dashboard summary API: headline counters, top chains, monthly sales trend.
    Cached 10 minutes.

    `my_cards` (medrep'in kendi apteka/doktor sayisi) kullaniciya ozeldir ve
    global cache disinda, her istekte hesaplanir; admin/menecer icin None.
    """
    from .services import ReportService, PharmacyViewService, DoctorViewService

    cached = _dash_cache.get("dashboard_summary_v1")
    if cached is not None:
        payload = dict(cached)
        payload["my_cards"] = _dashboard_my_cards(request)
        return Response(payload)

    year = _dt_dash.date.today().year
    begin = f"{year}0101"
    end = f"{year}1231"
    comp_type = "SL"

    report = None
    try:
        service = ReportService()
        report = service.run_chain_sales(comp_type, begin, end, chain="", country="")
    except Exception:
        report = None

    top_chains = []
    monthly = []
    sales_total = 0

    if report and report.get("rows"):
        columns = report["columns"]
        rows = report["rows"]
        try:
            chain_idx = columns.index("chain")
        except ValueError:
            chain_idx = 1
        try:
            total_idx = columns.index("Total")
        except ValueError:
            total_idx = len(columns) - 1

        month_cols = [(i, c) for i, c in enumerate(columns)
                      if "_" in c and c.split("_")[0].isdigit()]

        chain_totals = []
        for r in rows:
            name = str(r[chain_idx])
            total = _dash_int(r[total_idx])
            chain_totals.append((name, total))
            sales_total += total
        chain_totals.sort(key=lambda x: x[1], reverse=True)
        top_chains = [{"name": n, "total": t} for n, t in chain_totals[:10]]

        _MONTH_RU = {
            "Jan": "Янв", "Feb": "Фев", "Mar": "Мар", "Apr": "Апр",
            "May": "Май", "Jun": "Июн", "Jul": "Июл", "Aug": "Авг",
            "Sep": "Сен", "Oct": "Окт", "Nov": "Ноя", "Dec": "Дек",
        }
        for i, cname in month_cols:
            msum = sum(_dash_int(r[i]) for r in rows)
            label = cname.split("_")[-1]
            monthly.append({"month": _MONTH_RU.get(label, label), "total": msum})

    pharmacies = 0
    doctors = 0
    try:
        pv = PharmacyViewService()
        res_s = pv.query(brand="SOLGAR", search="", page=1)
        res_b = pv.query(brand="BOUNTY", search="", page=1)
        pharmacies = _dash_int(res_s.get("total_rows", 0)) + _dash_int(res_b.get("total_rows", 0))
    except Exception:
        pharmacies = 0
    try:
        dv = DoctorViewService()
        res_d = dv.query(brand="", search="", page=1)
        doctors = _dash_int(res_d.get("total_rows", 0))
    except Exception:
        doctors = 0

    chains_count = len(report["rows"]) if (report and report.get("rows")) else 0

    payload = {
        "cards": {
            "pharmacies": pharmacies,
            "doctors": doctors,
            "chains": chains_count,
            "sales_total": sales_total,
        },
        "top_chains": top_chains,
        "monthly": monthly,
        "period": {"begin": begin, "end": end, "comp_type": comp_type},
    }

    _dash_cache.set("dashboard_summary_v1", payload, 600)
    payload = dict(payload)
    payload["my_cards"] = _dashboard_my_cards(request)
    return Response(payload)


#faq
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def faq_api(request):
    """Rule-based FAQ: user's accessible screens + static Q/A."""
    from authorization.models import Screen
    from authorization.context_processors import accessible_screens as _acc

    codes = _acc(request).get("accessible_screens", set())
    name_by_code = dict(Screen.objects.values_list("code", "name"))
    my_screens = sorted({name_by_code.get(c, c) for c in codes if c in name_by_code})

    faq = [
        {"q": "Что это за платформа?",
         "a": ("Внутренняя платформа Solgar — веб-версия системы Solgar Intern. "
               "Она объединяет отчёты по продажам, справочники аптек и врачей, "
               "данные 1С-склада и аналитику в одном месте.")},
        {"q": "Какие разделы мне доступны?",
         "a": ("Ниже перечислены экраны, к которым у вас есть доступ. "
               "Если нужного раздела нет в списке, обратитесь к администратору.")},
        {"q": "Откуда берутся данные?",
         "a": ("Справочные данные (аптеки, врачи, регионы) поступают из внешней "
               "базы; данные о продажах загружаются из Excel-файлов; складские "
               "остатки и заказы — напрямую из 1С.")},
        {"q": "Как сформировать отчёт?",
         "a": ("Откройте нужный экран отчёта, выберите фильтры (компания, период, "
               "регион и т.д.) и нажмите «Сформировать отчёт». Результат появится "
               "в виде таблицы.")},
    ]

    # Kullanim dokumanlari (admin panelden yuklenir), klasore gore gruplanir.
    # Her dokuman document endpoint'inden acilir/indirilir (tipe gore).
    from authorization.models import Document, DocumentCategory

    def _doc_json(d):
        return {
            "id": d.id,
            "title": d.title,
            "url": f"/sales/api/faq/document/{d.id}/",
            "size": d.size,
            "content_type": d.content_type or "",
            "inline": d.is_inline,   # PDF/resim -> tarayicida acilir
        }

    docs = list(
        Document.objects.filter(is_active=True)
        .select_related("category")
        .order_by("order", "title")
    )
    # Klasorlere gore grupla (klasorsuz dokumanlar 'Прочее' altinda).
    cats = list(DocumentCategory.objects.filter(is_active=True).order_by("order", "name"))
    by_cat = {c.id: [] for c in cats}
    uncategorized = []
    for d in docs:
        if d.category_id and d.category_id in by_cat:
            by_cat[d.category_id].append(_doc_json(d))
        else:
            uncategorized.append(_doc_json(d))

    # Tum aktif klasorler gosterilir (bos olanlar dahil) -> yonetici olusturdugu
    # klasoru FAQ'da gorsun, icini doldurabilsin.
    document_folders = [
        {"id": c.id, "name": c.name, "documents": by_cat[c.id]}
        for c in cats
    ]
    if uncategorized:
        document_folders.append(
            {"id": None, "name": "Прочее", "documents": uncategorized}
        )

    # Geriye donuk: duz 'documents' listesi de gonderilir (eski frontend icin).
    documents = [_doc_json(d) for d in docs]

    return Response({
        "user_display": request.user.get_full_name() or request.user.username,
        "my_screens": my_screens,
        "faq": faq,
        "documents": documents,
        "document_folders": document_folders,
    })


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def faq_document_api(request, doc_id):
    """
    FAQ dokumanini servis et. Icerik DB'de (BinaryField) saklanir.

    PDF ve resimler tarayicida acilir (inline); diger turler (Word/Excel/zip...)
    indirilir (attachment). Sadece aktif dokumanlar; giris yapmis herkes erisir.
    """
    from django.http import HttpResponse, Http404
    from authorization.models import Document

    try:
        doc = Document.objects.get(pk=doc_id, is_active=True)
    except Document.DoesNotExist:
        raise Http404("Документ не найден")

    data = bytes(doc.content or b"")
    ct = doc.content_type or "application/octet-stream"
    resp = HttpResponse(data, content_type=ct)

    # Dosya adi: orijinal ad (uzantisi dahil), yoksa baslik. RFC 5987 (UTF-8).
    import os
    from urllib.parse import quote
    name = (doc.original_name or "").strip()
    if not name:
        # orijinal ad yoksa basliga uzanti ekle (icerik tipinden tahmin)
        import mimetypes
        ext = mimetypes.guess_extension(ct) or ""
        name = f"{doc.title}{ext}"
    fname = quote(name)

    # PDF/resim -> inline (tarayicida ac); digerleri -> attachment (indir).
    disposition = "inline" if doc.is_inline else "attachment"
    resp["Content-Disposition"] = f"{disposition}; filename*=UTF-8''{fname}"
    resp["X-Content-Type-Options"] = "nosniff"
    return resp



from django.http import JsonResponse as _CsrfJsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie as _ensure_csrf_cookie
from django.contrib.auth.decorators import login_required as _csrf_login_required


@_ensure_csrf_cookie
@_csrf_login_required
def csrf_api(request):
    """Sets the csrftoken cookie so React can send X-CSRFToken on POSTs."""
    from django.middleware.csrf import get_token
    return _CsrfJsonResponse({"csrfToken": get_token(request)})



from decimal import Decimal as _UL_Decimal
from datetime import datetime as _ul_datetime


@api_view(["GET"])
@permission_classes([HasScreen("SALES_UPLOAD")])
def sales_upload_options_api(request):
    """Dropdown options for the sales upload screen: active chains + countries."""
    from .models import ChainDefinition
    try:
        from .views import COUNTRIES
    except Exception:
        COUNTRIES = []
    chains = list(
        ChainDefinition.objects.filter(is_active=True, source_type=ChainDefinition.SourceType.PHARMACY).values_list("name", flat=True)
    )
    return Response({"chains": sorted(chains), "countries": list(COUNTRIES)})


@api_view(["POST"])
@permission_classes([HasScreen("SALES_UPLOAD")])
def sales_upload_preview_api(request):
    """Parse an uploaded chain sales Excel file and return parsed rows (stateless)."""
    if _user_is_readonly(request.user):  # Rusya/Belarus disi medrep -> read-only
        return Response({"error": "Только просмотр для вашей страны."}, status=403)
    from .models import ChainDefinition
    from .services import SalesUploadService, SalesParseError

    report_date = (request.POST.get("report_date") or "").strip()
    chain_name = (request.POST.get("chain_name") or "").strip()
    country = (request.POST.get("country") or "").strip()
    excel_file = request.FILES.get("excel_file")

    if not excel_file:
        return Response({"error": "Выберите файл Excel."}, status=400)
    if not report_date or not chain_name or not country:
        return Response({"error": "Заполните дату, сеть и страну."}, status=400)
    try:
        _ul_datetime.strptime(report_date, "%Y-%m-%d")
    except ValueError:
        return Response({"error": "Неверный формат даты (ГГГГ-ММ-ДД)."}, status=400)

    try:
        definition = ChainDefinition.objects.get(name=chain_name, is_active=True)
    except ChainDefinition.DoesNotExist:
        return Response({"error": f"Определение для сети «{chain_name}» не найдено."}, status=400)

    service = SalesUploadService()
    try:
        result = service.preview(excel_file, definition, excel_file.name)
    except SalesParseError as exc:
        return Response({"error": str(exc)}, status=400)

    if result.total_rows == 0:
        return Response({"error": "В файле не найдено ни одной строки с данными."}, status=400)

    rows = []
    for r in result.rows:
        rows.append({
            "product_name": r.product_name, "brand": r.brand,
            "pharmacy": r.pharmacy, "city": r.city,
            "count": _json_safe(r.count), "amount": _json_safe(r.amount),
            "remaining_count": _json_safe(r.remaining_count),
            "remaining_amount": _json_safe(r.remaining_amount),
        })

    solgar_remaining = sum(
        r.remaining_amount for r in result.rows if r.brand == "SOLGAR"
    )
    bounty_remaining = sum(
        r.remaining_amount for r in result.rows if r.brand != "SOLGAR"
    )

    return Response({
        "rows": rows,
        "total_rows": result.total_rows,
        "summary": {
            "solgar_count": _json_safe(result.solgar_count),
            "solgar_amount": _json_safe(result.solgar_amount),
            "bounty_count": _json_safe(result.bounty_count),
            "bounty_amount": _json_safe(result.bounty_amount),
            "solgar_remaining": _json_safe(solgar_remaining),
            "bounty_remaining": _json_safe(bounty_remaining),
            "product_types": _json_safe(result.product_types),
        },
        "meta": {"report_date": report_date, "chain_name": chain_name, "country": country},
        "error": "",
    })


@api_view(["POST"])
@permission_classes([HasScreen("SALES_UPLOAD")])
def sales_upload_save_api(request):
    """Save previously previewed sales rows sent back by the frontend."""
    if _user_is_readonly(request.user):  # Rusya/Belarus disi medrep -> read-only
        return Response({"error": "Только просмотр для вашей страны."}, status=403)
    from .services import SalesUploadService, ParsedRow, ParseResult

    data = request.data or {}
    rows_in = data.get("rows") or []
    report_date_str = (data.get("report_date") or "").strip()
    chain_name = (data.get("chain_name") or "").strip()
    country = (data.get("country") or "").strip()

    if not rows_in:
        return Response({"error": "Нет строк для сохранения."}, status=400)
    if not report_date_str or not chain_name or not country:
        return Response({"error": "Отсутствуют дата, сеть или страна."}, status=400)

    try:
        report_date = _ul_datetime.strptime(report_date_str, "%Y-%m-%d").date()
    except ValueError:
        return Response({"error": "Неверный формат даты."}, status=400)

    try:
        rows = [
            ParsedRow(
                product_name=r["product_name"], brand=r["brand"],
                pharmacy=r["pharmacy"], city=r["city"],
                count=int(r["count"]), amount=_UL_Decimal(str(r["amount"])),
                remaining_count=int(r["remaining_count"]),
                remaining_amount=_UL_Decimal(str(r["remaining_amount"])),
            )
            for r in rows_in
        ]
    except (KeyError, ValueError, TypeError) as exc:
        return Response({"error": f"Некорректные данные строк: {exc}"}, status=400)

    result = ParseResult(rows=rows)
    service = SalesUploadService()
    try:
        created = service.save_records(result, report_date, chain_name, country, request.user)
    except Exception as exc:
        return Response({"error": f"Ошибка сохранения: {exc}"}, status=500)

    return Response({"created": created, "error": ""})



@api_view(["GET"])
@permission_classes([HasScreen("DIST_UPLOAD")])
def distributor_upload_options_api(request):
    """Dropdown options: active distributors, countries, operation types."""
    from .models import ChainDefinition, DistributorRecord
    try:
        from .views import COUNTRIES
    except Exception:
        COUNTRIES = []
    distributors = list(
        ChainDefinition.objects.filter(
            is_active=True, source_type=ChainDefinition.SourceType.DISTRIBUTOR
        ).values_list("name", flat=True)
    )
    operations = [{"value": v, "label": l} for v, l in DistributorRecord.Operation.choices]
    return Response({
        "distributors": sorted(distributors),
        "countries": list(COUNTRIES),
        "operations": operations,
    })


@api_view(["POST"])
@permission_classes([HasScreen("DIST_UPLOAD")])
def distributor_upload_preview_api(request):
    """Parse a distributor Excel file, return parsed rows as JSON (stateless)."""
    if _user_is_readonly(request.user):  # Rusya/Belarus disi medrep -> read-only
        return Response({"error": "Только просмотр для вашей страны."}, status=403)
    from .models import ChainDefinition
    from .services import DistributorUploadService, SalesParseError

    distributor = (request.POST.get("distributor") or "").strip()
    operation_type = (request.POST.get("operation_type") or "").strip()
    country = (request.POST.get("country") or "").strip()
    begin_date = (request.POST.get("begin_date") or "").strip()
    end_date = (request.POST.get("end_date") or "").strip()
    excel_file = request.FILES.get("excel_file")

    if not excel_file:
        return Response({"error": "Выберите файл Excel."}, status=400)
    if not distributor or not operation_type or not country:
        return Response({"error": "Заполните дистрибьютора, тип операции и страну."}, status=400)

    try:
        definition = ChainDefinition.objects.get(
            name=distributor, is_active=True,
            source_type=ChainDefinition.SourceType.DISTRIBUTOR,
        )
    except ChainDefinition.DoesNotExist:
        return Response({"error": f"Определение для «{distributor}» не найдено."}, status=400)

    try:
        result = DistributorUploadService().preview(excel_file, definition, excel_file.name)
    except SalesParseError as exc:
        return Response({"error": str(exc)}, status=400)

    if result.total_rows == 0:
        return Response({"error": "В файле не найдено ни одной строки с данными."}, status=400)

    rows = []
    for r in result.rows:
        rows.append({
            "product_name": r.product_name, "brand": r.brand,
            "client": r.pharmacy, "city": r.city,
            "count": _json_safe(r.count), "amount": _json_safe(r.amount),
        })

    return Response({
        "rows": rows, "total_rows": result.total_rows,
        "meta": {"distributor": distributor, "operation_type": operation_type,
                 "country": country, "begin_date": begin_date, "end_date": end_date},
        "error": "",
    })


@api_view(["POST"])
@permission_classes([HasScreen("DIST_UPLOAD")])
def distributor_upload_save_api(request):
    """Save previously previewed distributor rows."""
    if _user_is_readonly(request.user):  # Rusya/Belarus disi medrep -> read-only
        return Response({"error": "Только просмотр для вашей страны."}, status=403)
    from .services import DistributorUploadService, ParsedRow, ParseResult
    from decimal import Decimal as _DL_Decimal
    from datetime import datetime as _dl_datetime

    data = request.data or {}
    rows_in = data.get("rows") or []
    distributor = (data.get("distributor") or "").strip()
    operation_type = (data.get("operation_type") or "").strip()
    country = (data.get("country") or "").strip()
    begin_date_str = (data.get("begin_date") or "").strip()
    end_date_str = (data.get("end_date") or "").strip()

    if not rows_in:
        return Response({"error": "Нет строк для сохранения."}, status=400)
    if not distributor or not operation_type or not country:
        return Response({"error": "Отсутствуют дистрибьютор, тип операции или страна."}, status=400)

    begin_date = None
    end_date = None
    try:
        if begin_date_str:
            begin_date = _dl_datetime.strptime(begin_date_str, "%Y-%m-%d").date()
        if end_date_str:
            end_date = _dl_datetime.strptime(end_date_str, "%Y-%m-%d").date()
    except ValueError:
        return Response({"error": "Неверный формат даты."}, status=400)

    # Bitis tarihi baslangictan ONCE olamaz (bozuk rep_end < rep_begin kaydini
    # engelle).
    if begin_date and end_date and end_date < begin_date:
        return Response(
            {"error": "Дата окончания не может быть раньше даты начала."},
            status=400)

    try:
        rows = [
            ParsedRow(
                product_name=r["product_name"], brand=r["brand"],
                pharmacy=r["client"], city=r["city"],
                count=int(r["count"]), amount=_DL_Decimal(str(r["amount"])),
                remaining_count=0, remaining_amount=_DL_Decimal("0"),
            )
            for r in rows_in
        ]
    except (KeyError, ValueError, TypeError) as exc:
        return Response({"error": f"Некорректные данные строк: {exc}"}, status=400)

    result = ParseResult(rows=rows)
    try:
        created = DistributorUploadService().save_records(
            result, distributor, operation_type, country, begin_date, end_date, request.user
        )
    except Exception as exc:
        return Response({"error": f"Ошибка сохранения: {exc}"}, status=500)

    return Response({"created": created, "error": ""})



@api_view(["GET"])
@permission_classes([HasScreen("PHARMACY")])
def pharmacy_filter_options_api(request):
    """
    Dropdown data for the Pharmacy screen filters. Brand-scoped.

    Two modes:
      1) No `level` param: returns ALL top-level lists at once (initial load) --
         countries, chains, categories, types, promos, marketing_staff. Cached.
      2) With `level` param: returns ONE cascading list based on parent values
         (level=area/region/city/metro/subchain), mirroring the Java AJAX
         cascade. Used when the user picks a parent value.

    Query params:
      brand (SOLGAR/BOUNTY), level, country, area, region, city, group_company
    """
    from .repositories import PharmacyRepository
    from django.core.cache import cache

    repo = PharmacyRepository()
    brand = (request.GET.get("brand") or "SOLGAR").strip()
    level = (request.GET.get("level") or "").strip()
    country = (request.GET.get("country") or "").strip()
    area = (request.GET.get("area") or "").strip()
    region = (request.GET.get("region") or "").strip()
    city = (request.GET.get("city") or "").strip()
    group_company = (request.GET.get("group_company") or "").strip()

    if level:
        if level == "area":
            options = repo.areas(brand, country=country)
        elif level == "region":
            options = repo.regions(brand, country=country, area=area)
        elif level == "city":
            options = repo.cities(brand, country=country, area=area, region=region)
        elif level == "metro":
            options = repo.metros(brand, city=city)
        elif level == "subchain":
            options = repo.subchains(brand, group_company=group_company, country=country)
        else:
            options = []
        return Response({"level": level, "options": list(options)})

    # Мед. представитель listesi kullanicinin ULKE kisitina gore daralir:
    # ulke-kisitli kullanici (orn. territory_manager_kazakhstan -> only
    # Kazakhstan) SADECE kendi ulkesinin medrep'lerini gorur; kisitsiz
    # (staff/admin) hepsini gorur (25.12.2026). _user_country_filter tek
    # kaynaktir. _distinct tek ulke string'i aldigindan: mode 'only' + TEK
    # ulke ise o ulke; coklu/except/all ise bos (hepsi) -> dropdown'da ulke
    # secimi olmayan tek-ulke kullanicilarda dar, digerlerinde genis kalir.
    _cmode, _ccountries = _user_country_filter(request.user)
    _ms_country = (_ccountries[0] if (_cmode == "only" and len(_ccountries) == 1)
                  else "")

    # Level'siz tam liste: en agir kisim (6 distinct), cache'le (15 dk).
    # Cache key'e _ms_country da girmeli: aksi halde bir kullanicinin daraltilmis
    # medrep listesi baska kullaniciya cache'ten donebilir.
    cache_key = f"pharm_filter_opts_{brand}_{country}_ms{_ms_country}"
    cached = cache.get(cache_key)
    if cached is not None:
        return Response(cached)

    def _safe(fn, *a, **kw):
        try:
            return list(fn(*a, **kw))
        except Exception:
            return []

    # Hiyerarsisiz filtre (Olga): kullanici ust dropbox'u secmeden de dogrudan
    # Область/Регион/Город/Метро ile filtreleyebilsin diye bu listeleri
    # level-siz TAM (kaskadsiz) olarak dondururuz. country verilmisse (medrep
    # kendi ulkesi) o ulkeye gore, verilmemisse tum ulkeler icin distinct.
    result = {
        "countries": _safe(repo.countries, brand),
        "chains": _safe(repo.chains, brand, country=country),
        "categories": _safe(repo.pharmacy_categories, brand),
        "types": _safe(repo.pharmacy_types, brand),
        # promos: eski PROMO degerleri (стойка/баннер/...) + 'UPDATED'. UPDATED,
        # оборудование girilmis eczaneleri filtrelemek icin eklenir (en basta).
        "promos": [PROMO_UPDATED_LABEL] + _safe(repo.promos, brand),
        "marketing_staff": _safe(repo.marketing_staff, brand, country=_ms_country),
        "assortiments": _safe(repo.assortiments, brand),
        "skus": _safe(repo.skus, brand),
        "statuses": _safe(repo.pharmacy_statuses, brand, country=country),
        # Активность (Актив / Не Актив / Закрыта) — Olga: Аптека Управление
        # данными filtre grubuna eklendi. pharmacy_activeness distinct.
        "activenesses": _safe(repo.pharmacy_activenesses, brand),
        # Kaskadsiz tam cografi listeler (ust secime bagli degil):
        # metros() country/area/region almaz (prm_sales_district tam liste).
        "areas": _safe(repo.areas, brand, country=country),
        "regions": _safe(repo.regions, brand, country=country),
        "cities": _safe(repo.cities, brand, country=country),
        "metros": _safe(repo.metros, brand),
        # POS-class (оборудование class) filtresi secenekleri: prm_pos_
        # classification.class distinct (Стойка/Корнер/Хардпостер...). Coklu
        # secilebilir (frontend), OR mantigi. Brand'e bagli degil — tam liste.
        "pos_classes": _safe(_pos_class_options),
    }
    cache.set(cache_key, result, 900)
    return Response(result)


def _pos_class_options():
    """prm_pos_classification.class distinct listesi (POS-class filtresi
    dropdown'u). Bos/NULL atlanir, sirali doner."""
    from django.db import connections
    with connections["refdb"].cursor() as cur:
        cur.execute(
            "SELECT DISTINCT class FROM solgar_prm.prm_pos_classification "
            "WHERE class IS NOT NULL AND class <> '' ORDER BY class"
        )
        return [r[0] for r in cur.fetchall()]




# ==================== Doctor Filter Options API (cascading dropdowns) ====================

@api_view(["GET"])
@permission_classes([HasScreen("DOCTOR")])
def doctor_filter_options_api(request):
    """
    Dropdown data for the Doctor screen filters.

    Two modes:
      1) No `level`: all top-level lists (countries, specialties,
         unified_specialties, medreps). Cached.
      2) With `level` (area/region/city): one cascading list narrowed by
         parent selections (country -> area -> region -> city).

    Query params: level, country, area, region
    """
    from .repositories import DoctorRepository
    from django.core.cache import cache

    repo = DoctorRepository()
    level = (request.GET.get("level") or "").strip()
    country = (request.GET.get("country") or "").strip()
    area = (request.GET.get("area") or "").strip()
    region = (request.GET.get("region") or "").strip()

    if level:
        if level == "area":
            options = repo.areas(country=country)
        elif level == "region":
            options = repo.regions(country=country, area=area)
        elif level == "city":
            options = repo.cities(country=country, area=area, region=region)
        elif level == "metro":
            # Метро/Округ — prm_sales_district (filtresiz tum liste).
            options = repo.metros(country=country, area=area, region=region)
        else:
            options = []
        return Response({"level": level, "options": list(options)})

    # Мед. представитель listesi kullanicinin ulke kisitina gore daralir
    # (eczane tarafiyla ayni kural): tek-ulke kisitli kullanici (orn.
    # territory_manager_kazakhstan) sadece kendi ulkesinin medrep'lerini gorur.
    _cmode, _ccountries = _user_country_filter(request.user)
    _ms_country = (_ccountries[0] if (_cmode == "only" and len(_ccountries) == 1)
                  else "")

    # Level'siz tam liste: cache'le (15 dk). Cache key'e _ms_country girmeli,
    # yoksa daraltilmis liste baska kullaniciya cache'ten doner.
    cache_key = f"doctor_filter_opts_ms{_ms_country}"
    cached = cache.get(cache_key)
    if cached is not None:
        return Response(cached)

    def _safe(fn, *a, **kw):
        try:
            return list(fn(*a, **kw))
        except Exception:
            return []

    # Hiyerarsisiz filtre (Olga): ust dropbox secilmeden de dogrudan
    # Область/Регион/Город/Округ ile filtrelenebilsin diye bu cografi
    # listeleri level-siz TAM (kaskadsiz) dondururuz.
    result = {
        "countries": _safe(repo.countries),
        "specialties": _safe(repo.specialties),
        "unified_specialties": _safe(repo.unified_specialties),
        "medreps": _safe(repo.medreps, country=_ms_country),
        "clinics": _safe(repo.clinic_names),
        # Активность (Актив / Не Актив / Закрыта) — Olga: Врачи Управление
        # данными filtre grubuna eklendi (eczane ile ayni). activeness distinct.
        "activenesses": _safe(repo.activenesses),
        # Kaskadsiz tam cografi listeler (ust secime bagli degil):
        "areas": _safe(repo.areas),
        "regions": _safe(repo.regions),
        "cities": _safe(repo.cities),
        "metros": _safe(repo.metros),
    }
    cache.set(cache_key, result, 900)
    return Response(result)

# ==================== Current user (auth check) API ====================


def _medrep_name_from_email(email: str) -> str:
    """SSO mailinden medrep adini dondur (solgar_org.employees).

    Eslesme: LOWER(TRIM(EMPLOYEE_EMAIL)) = LOWER(TRIM(email)), sadece
    EMPLOYEE_ACTIVE='ACTIVE'. Birden fazla eslesirse ilk (id'ye gore).
    Bulunamazsa ''. solgar_org'a solgar_app'in SELECT yetkisi olmayabilir,
    bu yuzden solgar_prm gibi refdb baglantisindan okunur."""
    email = (email or "").strip().lower()
    if not email or "@" not in email:
        return ""
    from django.db import connections
    sql = (
        "SELECT EMPLOYEE_NAME FROM solgar_org.employees "
        "WHERE LOWER(TRIM(EMPLOYEE_EMAIL)) = %s "
        "AND UPPER(TRIM(EMPLOYEE_ACTIVE)) = 'ACTIVE' "
        "AND EMPLOYEE_NAME IS NOT NULL AND EMPLOYEE_NAME <> '' "
        "ORDER BY id LIMIT 1"
    )
    with connections["refdb"].cursor() as cur:
        cur.execute(sql, [email])
        row = cur.fetchone()
    return str(row[0]).strip() if row and row[0] else ""


def _entry_user_name(user) -> str:
    """Kayit 'entry_user' adi: giris yapan kullanicinin mailinden
    solgar_org.employees.employee_name. Boylece apteka/doktor kaydinda
    'Entry User' kolonu employees tablosundaki resmi isimle dolar.

    Once ACTIVE calisan aranir (_medrep_name_from_email); bulunamazsa
    aktiflik sarti olmadan maile gore tekrar denenir; o da yoksa Django
    kullanicisinin adi/kullanici adina geri dusulur (isim bos kalmasin)."""
    email = (getattr(user, "email", "") or "").strip()
    # 1) ACTIVE calisan (mevcut yardimci).
    try:
        name = _medrep_name_from_email(email)
        if name:
            return name
    except Exception:
        pass
    # 2) Aktiflik sarti olmadan maile gore (ornek: kayit giren ama ACTIVE
    #    isaretlenmemis calisan) — kullanicinin SQL'iyle ayni mantik.
    if email and "@" in email:
        try:
            from django.db import connections
            with connections["refdb"].cursor() as cur:
                cur.execute(
                    "SELECT EMPLOYEE_NAME FROM solgar_org.employees "
                    "WHERE LOWER(TRIM(EMPLOYEE_EMAIL)) = %s "
                    "AND EMPLOYEE_NAME IS NOT NULL AND EMPLOYEE_NAME <> '' "
                    "ORDER BY id LIMIT 1",
                    [email.lower()],
                )
                row = cur.fetchone()
            if row and row[0]:
                return str(row[0]).strip()
        except Exception:
            pass
    # 3) Fallback: Django kullanici adi (eski davranis) — isim bos kalmasin.
    try:
        return user.get_full_name() or user.username
    except Exception:
        return ""


def _user_can_equipment(user) -> bool:
    """Оборудование (ekipman) ozelligi bu kullaniciya acik mi?

    KARAR (23.12.2026): ekipman SIMDILIK sadece RUSYA icin. Diger ulkelere
    acilmasi planlanmiyor. Kural:
      - superuser / staff  -> HER ZAMAN acik (IT/yonetim/test; country'leri bos
        olabilir, onlardan bagimsiz gorur).
      - digerleri          -> SADECE country == Russia (Россия/russia normalize).
    Hem me_api UI flag'inde (can_equipment) hem yazma uclarinda (save/update/
    delete/promo-clear) kullanilir, boylece API dogrudan cagrilsa da korunur.
    Ileride cok ulkeye acilirsa bu tek fonksiyon gevsetilir."""
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if getattr(user, "is_superuser", False) or getattr(user, "is_staff", False):
        return True
    c = (getattr(user, "country", "") or "").strip().lower()
    return c in ("russia", "россия", "rusya")


# Medreplerin TAM yetkili (ekle/sil/duzenle/yukle) oldugu ulkeler. Diger
# ulkelerin medrepleri SADECE просмотр (read-only): filtre/arama/goruntuleme
# acik, yazma kapali. Latin + Kiril yazimlar birlikte (employees.country'den
# gelen deger ne olursa olsun eslesmesi icin). KARAR 24.12.2026: Russia +
# Belarus. Ileride ulke eklemek icin SADECE bu listeyi genislet.
_EDIT_COUNTRIES = (
    "russia", "россия", "rusya",
    "belarus", "беларусь", "белоруссия", "belorussia",
)


def _user_is_readonly(user) -> bool:
    """Bu kullanici SADECE просмотр mu (yazma kapali)?

    Kural (25.12.2026): read-only SADECE AccessLevel adi tam "Medrep" olan
    kullanicilarda, VE country Russia/Belarus DISI ise olur. Baska her access
    level (orn. 'Ввод АС, ...' gibi yazma/yukleme ekranlari olanlar) -> TAM
    yetki, ulkeden bagimsiz.
      - superuser / staff                               -> ASLA read-only.
      - access_level.name == "Medrep" + country _EDIT_COUNTRIES'te -> tam yetki.
      - access_level.name == "Medrep" + country DISI (KZ/UZ/UA...) -> read-only.
      - access_level.name != "Medrep" (herhangi baska level)       -> tam yetki.
    NOT: "Medrep" sabit bir seed AccessLevel'dir (Rank 1; ekranlari HOME,
    PHARMACY, DOCTOR, FAQ — yani sadece goruntuleme, yukleme/giris yok). Diger
    level adlari ekran imzasindan uretilir; onlarin yazma ekrani vardir, bu
    yuzden kisitlanmazlar. Hem me_api UI flag'lerinde hem yazma uclarinda
    kullanilir -> API dogrudan cagrilsa da korunur."""
    if not user or not getattr(user, "is_authenticated", False):
        return True  # guvenli taraf: oturumsuz -> yazamaz
    if getattr(user, "is_superuser", False) or getattr(user, "is_staff", False):
        return False
    level = getattr(user, "access_level", None)
    level_name = (getattr(level, "name", "") or "").strip().lower()
    if level_name != "medrep":
        return False  # Medrep degil (yazma ekranli level) -> tam yetki
    c = (getattr(user, "country", "") or "").strip().lower()
    return c not in _EDIT_COUNTRIES


def _user_country_filter(user):
    """Kullanicinin ulke kisitini TEK yerden coz.

    Donus: (mode, countries)
      mode == "all"    -> ulke kisiti YOK (countries bos). is_staff ya da
                          hicbir kisit tanimli degilse.
      mode == "only"   -> SADECE `countries` icindeki ulkeler gorunur.
                          (coklu 'only', ya da tek alan 'country' dolu.)
      mode == "except" -> `countries` HARIC tum ulkeler gorunur.

    Oncelik: is_staff -> all. Sonra country_mode (only/except) +
    allowed_countries. O da yoksa eski tek alan 'country' (only tek eleman).

    Cagiran taraf mode'a gore qs.filter(country__in=countries) ya da
    qs.exclude(country__in=countries) uygular; "all"'da hic filtre koymaz.
    """
    if not user or not getattr(user, "is_authenticated", False):
        # Guvenli taraf: oturumsuz hicbir ulke gormesin.
        return ("only", [])
    if getattr(user, "is_staff", False) or getattr(user, "is_superuser", False):
        return ("all", [])

    mode = (getattr(user, "country_mode", "") or "none").strip().lower()
    allowed = getattr(user, "allowed_countries", None) or []
    # JSON alani liste degilse (bozuk veri) guvenli sekilde yok say.
    if not isinstance(allowed, (list, tuple)):
        allowed = []
    allowed = [str(c).strip() for c in allowed if str(c).strip()]

    if mode in ("only", "except") and allowed:
        return (mode, allowed)

    # Coklu kisit yok -> eski tek alan 'country'.
    single = (getattr(user, "country", "") or "").strip()
    if single:
        return ("only", [single])

    # Hicbir kisit yok -> tum ulkeler.
    return ("all", [])


def _apply_country_filter(qs, user, field: str = "country"):
    """_user_country_filter sonucunu bir QuerySet'e uygula (ORM).
    field: filtrelenecek ulke kolonu adi (varsayilan 'country')."""
    mode, countries = _user_country_filter(user)
    if mode == "all":
        return qs
    if mode == "except":
        return qs.exclude(**{f"{field}__in": countries})
    # "only"
    return qs.filter(**{f"{field}__in": countries})


def _user_may_see_country(user, country: str) -> bool:
    """Kullanici bu ulkeyi gorebiliyor mu? (upload/rapor icin tek ulke kontrol)
    country bos ise True (ulke secilmemis; cagiran taraf ayrica ele alir)."""
    c = (country or "").strip()
    if not c:
        return True
    mode, countries = _user_country_filter(user)
    if mode == "all":
        return True
    cl = c.lower()
    inset = any(cl == str(x).strip().lower() for x in countries)
    return inset if mode == "only" else (not inset)


def _country_sql_clause(user, column: str = "country"):
    """Kullanici ulke kisitini raw SQL WHERE parcasina cevir.
    Donus: (sql_or_None, params_list). is_staff/kisitsiz -> (None, [])."""
    mode, countries = _user_country_filter(user)
    if mode == "all" or not countries:
        return (None, [])
    ph = ", ".join(["%s"] * len(countries))
    if mode == "except":
        return (f"{column} NOT IN ({ph})", list(countries))
    return (f"{column} IN ({ph})", list(countries))


def _is_row_restricted(user, manager_screen: str) -> bool:
    """Bu kullanici apteka/doktor listesinde satir-kisitina tabi mi?

    Kisit SADECE saf saha temsilcisine (medrep) uygulanir: kendi
    aptekalarini/doktorlarini gorur. Asagidakilerden biri dogruysa kisit
    YOK (hepsini gorur):
      - anonim/oturumsuz degil + superuser -> gorur (zaten tum ekranlar)
      - is_staff (admin/menecer) -> gorur
      - `manager_screen` (PHARM_MGR / DOCTOR_MGR = "... Обзор") ekrani var ->
        menecerdir, hepsini gorur (hesabi is_staff=False olsa bile)

    Boylece ayrim is_staff'a degil ekran yetkisine baglanir; yonetici
    PHARM_MGR/DOCTOR_MGR ekranina sahipse tum satirlari gorur."""
    if not user or not getattr(user, "is_authenticated", False):
        # HasScreen zaten oturumsuzu engeller; guvenli taraf: kisitli say.
        return True
    if getattr(user, "is_superuser", False) or getattr(user, "is_staff", False):
        return False
    try:
        from authorization.permissions import _user_screen_codes
        if manager_screen in _user_screen_codes(user):
            return False
    except Exception:
        # Ekran cozumu patlarsa guvenli taraf: saf medrep gibi kisitla.
        pass
    return True


@api_view(["GET"])
@permission_classes([AllowAny])
def me_api(request):
    """
    Returns the current user's auth state. React calls this on load to decide
    whether to show the app or redirect to login. AllowAny so it can be called
    while logged out (returns authenticated: false instead of 403).
    """
    if request.user and request.user.is_authenticated:
        # React menuyu/route'u filtrelesin diye erisilebilir ekran kodlari.
        # Superuser -> hepsi; access_level olan -> o seviyenin ekranlari;
        # digeri -> bos. (authorization.permissions._user_screen_codes ile
        # ayni kaynak, API korumasiyla tutarli.)
        try:
            from authorization.permissions import _user_screen_codes
            screens = sorted(_user_screen_codes(request.user))
        except Exception:
            screens = []

        # Мед. представитель: SADECE saf saha temsilcisi (medrep) kullanicinin
        # SSO maili solgar_org.employees'teki ACTIVE bir medrep ile eslesirse
        # EMPLOYEE_NAME doner. Frontend bu ismi apteka/doktor sayfasinda
        # otomatik doldurup disable eder. Eslesme yoksa "" (bos ama yine
        # disable).
        #
        # Ayrim is_staff'a DEGIL, ekran yetkisine baglidir (_is_row_restricted
        # ile ayni kaynak). Territoryal menecer gibi is_staff=False olan ama
        # "Аптеки Обзор" (PHARM_MGR) ekrani olan kullanicilar medrep DEGILDIR:
        # onlara ФИО gonderilmez, medrep'i SERBEST secerler (Olga: Нечаева
        # territoryal menecer, kendi FIO'su kilitleniyordu — secebilmeli).
        # Sadece gercek medrep (PHARM_MGR'a gore satir-kisitli) icin doldurulur.
        # Sadece GERCEK medrep icin ФИО doldurulur (frontend Мед.представитель
        # dropdown'ini ona kilitler). Territory manager (ulke ekli varyantlar
        # dahil, orn. territory_manager_kazakhstan) PHARM_MGR "Обзор" ekranina
        # sahip OLMASA bile medrep DEGILDIR: medrep'i serbest secmeli, bu yuzden
        # TM ise medrep_name BOS birakilir (25.12.2026). Ayrim artik yalniz
        # _is_row_restricted'a degil, _tm_is_territory_manager'a da bagli.
        medrep_name = ""
        if _is_row_restricted(request.user, "PHARM_MGR") and not _tm_is_territory_manager(request.user):
            try:
                medrep_name = _medrep_name_from_email(
                    getattr(request.user, "email", "") or ""
                )
            except Exception:
                medrep_name = ""

        # Coklu ulke kisiti bilgisi (frontend ulke dropdown'unu buna gore
        # kilitler/sinirlar). mode: all/only/except; countries: ilgili liste.
        _cmode, _ccountries = _user_country_filter(request.user)

        # Оборудование (ekipman) erisimi: frontend butonu/bolumu bu flag'e gore
        # gosterilir. Iki sart birden:
        #   1) 'Аптек Управление Данными' (PHARMACY) EKRAN yetkisi (ya da superuser)
        #   2) ulke = Russia (KARAR 23.12.2026: ekipman simdilik sadece Rusya;
        #      superuser/staff ulkeden bagimsiz gorur) — _user_can_equipment.
        # Hangi aptek'e islem yapabilecegi ayrica satir-guvenligiyle (medrep->kendi,
        # TM->bolge) yazma uclarinda zorlanir; yazma uclari da _user_can_equipment
        # kontrol eder (API dogrudan cagrilsa da korunur).
        _has_pharmacy_screen = bool(getattr(request.user, "is_superuser", False))
        if not _has_pharmacy_screen:
            try:
                _has_pharmacy_screen = "PHARMACY" in set(screens or [])
            except Exception:
                _has_pharmacy_screen = False
        _can_equipment = _has_pharmacy_screen and _user_can_equipment(request.user)

        # Аптек/Врач sayfalari brand dropdown'unu bununla baslatir (VARSAYILAN,
        # kilit degil — kullanici elle degistirebilir). Sadece bilinen iki domain
        # otomatik secilir; diger domainler + superuser -> "" (serbest, bugunku
        # davranis). NOT: equipment_catalog.brand_from_email KULLANILMAZ, cunku o
        # eslesmeyen her domain'i SOLGAR sayar; burada eslesmezse bos kalmali.
        _email_lc = (getattr(request.user, "email", "") or "").strip().lower()
        if "@naturesbounty" in _email_lc or "naturesbounty." in _email_lc:
            _default_brand = "BOUNTY"
        elif "@solgarvitamin" in _email_lc or "solgarvitamin." in _email_lc:
            _default_brand = "SOLGAR"
        else:
            _default_brand = ""   # diger domain / superuser -> serbest

        # Карточка аптеки'de Регион/Город alanlari bununla acilir/kilitlenir.
        # Olga: staff + territory_manager + (kapsami tanimli) regional_manager bu
        # iki adres alanini duzenleyebilir; medrep ve kapsamsiz diger kullanicilar
        # DUZENLEYEMEZ (frontend input'u disabled tutar). Backend yazma kontrolu
        # (_can_edit_pharmacy_obj) zaten ayni mantikla zorluyor; bu flag SADECE UI
        # icin — kural tek yerde (_tm_scope_regions ile tutarli).
        _cepr = bool(getattr(request.user, "is_superuser", False)
                     or getattr(request.user, "is_staff", False))
        if not _cepr:
            try:
                if _tm_is_territory_manager(request.user):
                    _cepr = True
                else:
                    _rm_scope = _tm_scope_regions(request.user)
                    _cepr = bool(_rm_scope)   # dolu set -> True, bos/None(bos) -> False
            except Exception:
                _cepr = False

        return Response({
            "authenticated": True,
            "username": request.user.username,
            "display_name": request.user.get_full_name() or request.user.username,
            "is_staff": request.user.is_staff,
            "is_superuser": request.user.is_superuser,
            "country": getattr(request.user, "country", "") or "",
            "country_mode": _cmode,              # all / only / except
            "allowed_countries": _ccountries,    # only/except'te ilgili liste
            "medrep_name": medrep_name,
            "screens": screens,
            # Оборудование demo erisimi (True ise frontend ekipman bolumunu gosterir).
            "can_equipment": _can_equipment,
            # Аптек/Врач brand dropdown varsayilani ("SOLGAR"/"BOUNTY"/"" serbest).
            "default_brand": _default_brand,
            # Карточка аптеки Регион/Город alanlari duzenlenebilir mi (UI flag).
            "can_edit_pharmacy_region": _cepr,
            # Yazma yetkisi (UI flag): Rusya/Belarus disi SAF MEDREP -> False
            # (sadece просмотр). Frontend ekle/sil/duzenle/kaydet butonlarini
            # buna gore disable eder. Backend yazma uclari da ayni kurali zorlar
            # (_user_is_readonly) — API dogrudan cagrilsa da korunur. Simdilik
            # apteka ve doktor icin ayni deger; ileride ayrisabilsin diye ayri.
            "can_edit_pharmacy": not _user_is_readonly(request.user),
            "can_edit_doctor": not _user_is_readonly(request.user),
        })
    return Response({"authenticated": False})


# ==================== Chain Report Filter Options API (cascading) ====================

@api_view(["GET"])
@permission_classes([HasScreen("CHAIN_REPORT")])
def chain_report_filter_options_api(request):
    """
    Dropdown data for the Chain Report (Аптечная сеть продаж) filters.

    Mirrors the Java country -> dependent cascade: when a country is chosen,
    the chains / regions / districts lists narrow to that country. Called with
    ?country=... to refresh dependents, or without for the full initial set.

    Query params: country (optional)

    Response: {countries, chains, regions, districts}
    """
    from .services import SalesViewService
    try:
        from .views import COUNTRIES
    except Exception:
        COUNTRIES = []

    country = (request.GET.get("country") or "").strip()
    service = SalesViewService()

    try:
        options = service.filter_options(country=country)
    except Exception:
        options = {}

    return Response({
        "countries": list(COUNTRIES),
        "chains": list(options.get("chains", [])),
        "regions": list(options.get("regions", [])),
        "districts": list(options.get("districts", [])),
    })


# ==================== User Profile API (view + update) ====================

@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def profile_api(request):
    """
    Current user's profile. GET returns the editable + read-only fields;
    POST updates the editable ones (first_name, last_name, email, phone,
    department). Username, user_type and access level are read-only.

    For Azure (SSO) users, edits here only affect the local Django record;
    the frontend shows a note that Azure-managed fields may be overwritten
    on next sign-in.
    """
    user = request.user

    if request.method == "POST":
        data = request.data or {}
        # Only these fields are editable; everything else is ignored.
        for field in ("first_name", "last_name", "email", "phone", "department"):
            if field in data:
                setattr(user, field, (data.get(field) or "").strip())
        try:
            user.save(update_fields=[
                "first_name", "last_name", "email", "phone", "department",
            ])
        except Exception as exc:
            return Response({"error": f"Ошибка сохранения: {exc}"}, status=500)

    access_level = ""
    try:
        if getattr(user, "access_level", None):
            access_level = str(user.access_level)
    except Exception:
        access_level = ""

    return Response({
        "username": user.username,
        "first_name": user.first_name or "",
        "last_name": user.last_name or "",
        "email": user.email or "",
        "phone": getattr(user, "phone", "") or "",
        "department": getattr(user, "department", "") or "",
        "user_type": getattr(user, "user_type", "") or "",
        "is_azure": getattr(user, "user_type", "") == "AZURE",
        "access_level": access_level,
        "is_staff": user.is_staff,
        "display_name": user.get_full_name() or user.username,
    })


# ==================== Employees / Users list API ====================

@api_view(["GET"])
@permission_classes([HasScreen("EMPLOYEES")])
def employees_api(request):
    """
    Staff (User) list for the Сотрудники screen. Paginated + searchable.
    Read-only: shows name, email, phone, department, status, role.

    Query params: search, page
    """
    from django.contrib.auth import get_user_model
    from django.core.paginator import Paginator
    from django.db.models import Q

    User = get_user_model()

    search = (request.GET.get("search") or "").strip()
    try:
        page = int(request.GET.get("page", "1"))
    except (TypeError, ValueError):
        page = 1

    qs = User.objects.all().order_by("username")
    if search:
        qs = qs.filter(
            Q(username__icontains=search)
            | Q(first_name__icontains=search)
            | Q(last_name__icontains=search)
            | Q(email__icontains=search)
            | Q(department__icontains=search)
        )

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(page)

    rows = []
    for u in page_obj.object_list:
        # Status: enabled/disabled + account type
        if not getattr(u, "is_enabled", True):
            status = "disabled"
            status_label = "Отключён"
        elif getattr(u, "user_type", "") == "AZURE":
            status = "azure"
            status_label = "Azure"
        else:
            status = "active"
            status_label = "Активен"

        # Role: access level name, or staff/user
        role = ""
        try:
            if getattr(u, "access_level", None):
                role = str(u.access_level)
        except Exception:
            role = ""
        if not role:
            role = "Администратор" if u.is_staff else "Пользователь"

        rows.append({
            "username": u.username,
            "name": u.get_full_name() or u.username,
            "email": u.email or "",
            "phone": getattr(u, "phone", "") or "",
            "department": getattr(u, "department", "") or "",
            "status": status,
            "status_label": status_label,
            "role": role,
        })

    return Response({
        "rows": rows,
        "total_rows": paginator.count,
        "page": page_obj.number,
        "num_pages": paginator.num_pages,
        "has_prev": page_obj.has_previous(),
        "has_next": page_obj.has_next(),
        "search": search,
    })


# ==================== Country options API (user-scoped) ====================

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def country_options_api(request):
    """
    Country dropdown options from solgar_prm.prm_sales_addresses, scoped to
    the current user:
      - Staff/admin: all active countries, dropdown editable.
      - Regular user with a country set: only that country, dropdown LOCKED.

    Response:
      {
        countries: [str, ...],     # allowed countries for this user
        locked: bool,              # true => user must not change (single country)
        user_country: str,         # the user's own country ("" for admin)
        is_staff: bool,
      }
    """
    from .repositories import _prm_countries

    user = request.user
    is_staff = bool(user.is_staff)
    user_country = (getattr(user, "country", "") or "").strip()

    # Full country list from prm_sales_addresses (DISTINCT country) — ayni
    # kaynak Страна -> Область -> ... kaskadiyla. prm_countries prod'da yok.
    try:
        all_countries = _prm_countries()
    except Exception:
        all_countries = []

    # Kullanici ulke kisitini TEK yerden coz (coklu destekli).
    mode, countries = _user_country_filter(user)

    # Kisitsiz (is_staff ya da hic kisit yok) -> tum ulkeler, kilitsiz.
    if mode == "all":
        return Response({
            "countries": all_countries,
            "locked": False,
            "user_country": user_country,
            "is_staff": is_staff,
        })

    # Territory manager (ulke ekli varyantlar dahil) -> kendi ulkesine KILITLI
    # (25.12.2026). TM kendi ulkesinin tum verisini gorur ama Страна'yi
    # degistiremez; tablo filtresinde ulke sabit kalir. is_staff olan TM zaten
    # yukarida "all" ile cikti; buraya sadece ulke-kisitli gercek TM gelir.
    if _tm_is_territory_manager(user) and user_country:
        return Response({
            "countries": [user_country],
            "locked": True,
            "user_country": user_country,
            "is_staff": is_staff,
        })

    cset = {str(c).strip().lower() for c in countries}
    if mode == "except":
        allowed = [c for c in all_countries if str(c).strip().lower() not in cset]
    else:  # only
        allowed = [c for c in all_countries if str(c).strip().lower() in cset]
        # Liste prm'de bulunamazsa en azindan tanimli ulkeleri goster.
        if not allowed:
            allowed = list(countries)

    # Kilit: SADECE tek bir ulkeye kisitliysa (secim yok) dropdown kilitli;
    # coklu izinde kullanici izinliler arasindan secebilsin diye kilitsiz.
    locked = (mode == "only" and len(allowed) == 1)
    return Response({
        "countries": allowed,
        "locked": locked,
        "user_country": user_country,
        "is_staff": is_staff,
    })


# ==================== Storage options API (distributor, country-scoped) ====================

@api_view(["GET"])
# Not: Bu dropdown (ulke/depo listesi) hem distributor-upload hem sales-obs
# sayfalarindan cagriliyor. Eskiden ONEC_STOCK isteniyordu (yanlis ekran),
# o yetkisi olmayan distributor kullanicilari 403 alip Главная'ya
# yonlendiriliyordu. Hassas rapor verisi degil; country_options_api gibi
# giris yapmis olmak yeterli.
@permission_classes([IsAuthenticated])
def storage_options_api(request):
    """
    Distributor storage (склад) options from solgar_prm.prm_storages,
    filtered by country. If the user is country-restricted (non-staff with a
    country set), the country is forced to the user's own regardless of the
    query param.

    Query params: country (optional; ignored/overridden for restricted users)

    Response: {storages: [str, ...], country: str}
    """
    from django.db import connections

    user = request.user
    requested = (request.GET.get("country") or "").strip()

    # Ulke kisiti (coklu). Tek-ulke kisitliysa o ulkeye ez. Coklu/haric
    # kisitta: secili ulke izinliyse onu kullan; secim yoksa/izinsizse
    # izinli ulkelerin HEPSININ depolari listelenir (WHERE country IN/NOT IN).
    mode, countries = _user_country_filter(user)
    country = requested
    use_restriction = False
    if mode == "only" and len(countries) == 1:
        country = countries[0]
    elif mode in ("only", "except"):
        if requested and _user_may_see_country(user, requested):
            country = requested
        else:
            country = ""           # tek ulke secimi yok -> kisit set'ini kullan
            use_restriction = True

    storages = []
    try:
        with connections["refdb"].cursor() as cur:
            if country:
                cur.execute(
                    "SELECT storage FROM solgar_prm.prm_storages "
                    "WHERE country = %s ORDER BY storage",
                    [country],
                )
            elif use_restriction and countries:
                ph = ", ".join(["%s"] * len(countries))
                op = "NOT IN" if mode == "except" else "IN"
                cur.execute(
                    f"SELECT DISTINCT storage FROM solgar_prm.prm_storages "
                    f"WHERE country {op} ({ph}) ORDER BY storage",
                    list(countries),
                )
            else:
                cur.execute(
                    "SELECT DISTINCT storage FROM solgar_prm.prm_storages "
                    "ORDER BY storage"
                )
            storages = [r[0] for r in cur.fetchall()]
    except Exception:
        storages = []

    return Response({"storages": storages, "country": country})


# ==================== Depo (parametrik parser) upload API ====================
# Yeni parametrik parser (DepoStorageParser + config) tabanli distributor
# upload. Java StorageSalesStockUpload'in Python karsiligi.

# ==================== Depo (parametrik parser) upload API - batch/taslak ====================
# Preview: parse -> DistributorRecord'a batch_id + is_confirmed=False (taslak) yaz.
# Page: batch'ten sayfa sayfa oku (DB pagination). Save: batch'i onayla.

import uuid as _uuid


# NOT: _GridSheet sinifi asagida (pharmacy bolumunde) tek yerde tanimli; 2D
# listeyi openpyxl-benzeri cell(row=, column=) arayuzune sarar. Depo ve
# pharmacy parser'lari ikisi de cell() uzerinden okur. Burada tekrar
# tanimlanmaz (ayni modulde iki ayni isimli sinif cakismasin diye).


def _upload_error_response(logger, exc, user_msg, *, context=""):
    """
    Upload hatasini ISLER: benzersiz hata kodu uret, tam traceback'i o kodla
    log'a yaz, kullaniciya anlasilir mesaj + ayni kodu dondur.

    Boylece kullanici ekranda 'Код ошибки: ERR-XXXXXX' gorur, bunu bize iletir;
    biz log'da o kodu aratarak (tek grep) tam hatayi aninda buluruz.

    logger: logging.Logger. exc: yakalanan exception. user_msg: kullaniciya
    gosterilecek Rusca aciklama (kod otomatik eklenir). context: log'a ek bilgi.
    """
    import uuid as _u
    code = "ERR-" + _u.uuid4().hex[:6].upper()
    # Tam traceback log'a, hata koduyla birlikte (grep icin).
    logger.exception("[%s] %s | %s", code, context, exc)
    return Response(
        {"error": f"{user_msg} Код ошибки: {code}. Сообщите этот код администратору."},
        status=400,
    )


def _open_sheet(excel_file):
    """Yuklenen Excel'i oku (xlsx: openpyxl, xls: xlrd, xlsb: pyxlsb). (sheet, err) doner."""
    import io
    data = excel_file.read()
    # 1) openpyxl (xlsx) — read_only streaming ile 2D grid'e oku (bellek dostu).
    #    data_only=True: formul yerine cache'li deger. read_only=True: workbook'u
    #    bir kerede belfege acmaz, satir satir akitir.
    try:
        import openpyxl
        wb = openpyxl.load_workbook(
            io.BytesIO(data), data_only=True, read_only=True
        )
        ws = wb.active
        grid = [row for row in ws.iter_rows(values_only=True)]
        wb.close()
        return _GridSheet(grid), None
    except Exception:
        pass
    # 2) xlrd (eski xls)
    try:
        import xlrd
        book = xlrd.open_workbook(file_contents=data)
        s = book.sheet_by_index(0)

        class _C:
            def __init__(self, v): self.value = v

        class _W:
            def __init__(self, sh):
                self._s = sh
                self.max_row = sh.nrows
                self.max_column = sh.ncols
            def cell(self, row, column):
                r, c = row - 1, column - 1
                if 0 <= r < self._s.nrows and 0 <= c < self._s.ncols:
                    return _C(self._s.cell_value(r, c))
                return _C(None)

        return _W(s), None
    except Exception:
        pass
    # 3) pyxlsb (xlsb - binary; uzanti .xls olsa da icerik xlsb olabilir)
    try:
        import pyxlsb
        wb = pyxlsb.open_workbook(io.BytesIO(data))
        sheet_name = wb.sheets[0]
        ws = wb.get_sheet(sheet_name)
        # Tum satirlari 2D listeye oku (pyxlsb satir satir iterator)
        grid = []
        for row in ws.rows():
            # row: list[Cell(r,c,v)]; max kolona kadar doldur
            cells = {}
            maxc = 0
            for cell in row:
                cells[cell.c] = cell.v
                if cell.c > maxc:
                    maxc = cell.c
            grid.append([cells.get(i) for i in range(maxc + 1)])

        max_col = max((len(r) for r in grid), default=0)

        class _C:
            def __init__(self, v): self.value = v

        class _WX:
            def __init__(self, g, mc):
                self._g = g
                self.max_row = len(g)
                self.max_column = mc
            def cell(self, row, column):
                r, c = row - 1, column - 1
                if 0 <= r < len(self._g) and 0 <= c < len(self._g[r]):
                    return _C(self._g[r][c])
                return _C(None)

        return _WX(grid, max_col), None
    except Exception as exc:
        return None, f"Excel okunamadi: {exc}"



def _depo_row_to_record(r, batch_id, distributor, country, op_code, begin_date, end_date, user):
    """Parse satirini (dict) DistributorRecord taslagina cevir."""
    from .models import DistributorRecord
    from decimal import Decimal as _Dec

    pt = (r.get("product_type") or "").upper()
    brand = "BOUNTY" if pt == "BN" else ("OS" if pt == "OS" else "SOLGAR")
    return DistributorRecord(
        distributor=distributor,
        operation_type=op_code,
        country=country,
        begin_date=begin_date,
        end_date=end_date,
        product_name=(r.get("product") or "")[:300],
        product_type=(r.get("product_type") or "")[:120],
        brand=brand,
        count=int(r.get("count") or 0),
        amount=_Dec(str(r.get("amount") or "0")),
        city=(r.get("city") or "")[:150],
        client=(r.get("client") or "")[:300],
        legal_address=(r.get("legal_address") or "")[:400],
        actual_address=(r.get("actual_address") or "")[:400],
        inn=(r.get("inn") or "")[:30],
        segment=(r.get("segment") or "")[:120],
        uploaded_by=user,
        batch_id=batch_id,
        is_confirmed=False,
    )


def _record_to_row(rec, idx):
    """DistributorRecord -> onizleme satiri (dict), React icin."""
    return {
        "index": idx,
        "distributor": rec.distributor,
        "type": rec.operation_type,
        "city": rec.city,
        "product": rec.product_name,
        "product_type": rec.product_type,
        "count": rec.count,
        "amount": float(rec.amount or 0),
        "client": rec.client,
        "legal_address": rec.legal_address,
        "actual_address": rec.actual_address,
        "inn": rec.inn,
        "segment": rec.segment,
    }


_DEPO_PAGE_SIZE = 200
#200 de backed kaydet ve yenisini getir


@api_view(["POST"])
@permission_classes([HasScreen("DIST_UPLOAD")])
def depo_upload_preview_api(request):
    """
    Excel'i parse et, satirlari DistributorRecord'a batch_id + is_confirmed=False
    (taslak) olarak yaz. Ozet + ilk sayfa + batch_id + toplam dondur.
    """
    if _user_is_readonly(request.user):  # Rusya/Belarus disi medrep -> read-only
        return Response({"error": "Только просмотр для вашей страны."}, status=403)
    from .depo_upload_service import DepoUploadService
    from .models import DistributorRecord
    from datetime import datetime as _dt

    distributor = (request.POST.get("distributor") or "").strip()
    country = (request.POST.get("country") or "").strip()
    begin_date_str = (request.POST.get("begin_date") or "").strip()
    end_date_str = (request.POST.get("end_date") or "").strip()
    excel_file = request.FILES.get("excel_file")

    # Ulke kisiti (coklu): tek-ulke kisitliysa o ulkeye EZ; coklu/haric
    # kisitliysa secili ulke izin disindaysa yuklemeyi ENGELLE.
    _cmode, _ccountries = _user_country_filter(request.user)
    if _cmode == "only" and len(_ccountries) == 1:
        country = _ccountries[0]
    elif _cmode in ("only", "except"):
        if not _user_may_see_country(request.user, country):
            return Response(
                {"error": "У вас нет доступа к данным по выбранной стране."},
                status=403,
            )

    if not excel_file:
        return Response({"error": "Выберите файл Excel."}, status=400)
    if not distributor or not country:
        return Response({"error": "Заполните дистрибьютора и страну."}, status=400)

    begin_date = end_date = None
    try:
        if begin_date_str:
            begin_date = _dt.strptime(begin_date_str, "%Y-%m-%d").date()
        if end_date_str:
            end_date = _dt.strptime(end_date_str, "%Y-%m-%d").date()
    except ValueError:
        return Response({"error": "Неверный формат даты."}, status=400)

    # Bitis tarihi baslangictan ONCE olamaz (Olga: boyle bozuk kayitlar eski
    # veride vardi, rep_end < rep_begin; yuklemeyi engelle).
    if begin_date and end_date and end_date < begin_date:
        return Response(
            {"error": "Дата окончания не может быть раньше даты начала."},
            status=400)

    # --- Dosya ac + parse + kayit: hepsini try/except'e sar. Hata olursa
    # kullaniciya ANLASILIR Rusca mesaj doner; tam traceback sunucu log'una
    # yazilir (yonetici 'problemleri gorebilsin' istedi). Boylece worker
    # cokup 502 vermek yerine 400 + aciklama doner.
    import logging as _logging
    _log = _logging.getLogger("sales.depo_upload")
    try:
        sheet, err = _open_sheet(excel_file)
        if err:
            return Response({"error": err}, status=400)

        file_name = getattr(excel_file, "name", "") or ""
        service = DepoUploadService()
        result = service.preview(sheet, file_name, distributor, "",
                                 sheet.max_row, sheet.max_column)
        if result.error:
            return Response({"error": result.error}, status=400)
        if not result.rows:
            return Response({"error": "В файле не найдено ни одной строки с данными."}, status=400)

        DistributorRecord.objects.filter(
            uploaded_by=request.user, is_confirmed=False
        ).delete()

        batch_id = _uuid.uuid4().hex
        op_code = "SALE" if (result.stock_sales_type or "").upper().startswith("SAL") else "STOCK"

        # Bellek dostu: 158K ORM nesnesini tek listede tutmak yerine
        # generator ile parca parca bulk_create'e ver.
        objs_gen = (
            _depo_row_to_record(r, batch_id, distributor, country, op_code,
                                begin_date, end_date, request.user)
            for r in result.rows
        )
        DistributorRecord.objects.bulk_create(objs_gen, batch_size=2000)
        total = len(result.rows)
    except MemoryError as exc:
        return _upload_error_response(
            _log, exc,
            "Файл слишком большой для обработки. Разделите его на части "
            "(например, по неделям) и загрузите по очереди.",
            context=f"depo MemoryError dist={distributor} file={getattr(excel_file, 'name', '')}",
        )
    except Exception as exc:
        return _upload_error_response(
            _log, exc,
            "Не удалось обработать файл. Проверьте формат и попробуйте снова.",
            context=f"depo preview dist={distributor} file={getattr(excel_file, 'name', '')}",
        )
    
    first = DistributorRecord.objects.filter(batch_id=batch_id).order_by("id")[:_DEPO_PAGE_SIZE]
    rows = [_record_to_row(rec, i + 1) for i, rec in enumerate(first)]

    return Response({
        "batch_id": batch_id,
        "rows": rows,
        "page": 1,
        "page_size": _DEPO_PAGE_SIZE,
        "total_rows": total,
        "num_pages": (total + _DEPO_PAGE_SIZE - 1) // _DEPO_PAGE_SIZE,
        "type": result.stock_sales_type,
        "summary": {
            "solgar_count": result.total_count_solgar,
            "solgar_amount": round(result.total_amount_solgar, 2),
            "bounty_count": result.total_count_bounty,
            "bounty_amount": round(result.total_amount_bounty, 2),
        },
        "meta": {"distributor": distributor, "country": country,
                 "begin_date": begin_date_str, "end_date": end_date_str},
        "error": "",
    })


@api_view(["GET"])
@permission_classes([HasScreen("DIST_UPLOAD")])
def depo_upload_page_api(request):
    """Bir batch'in belirli sayfasini dondur (DB pagination)."""
    from .models import DistributorRecord

    batch_id = (request.GET.get("batch_id") or "").strip()
    try:
        page = max(1, int(request.GET.get("page", "1")))
    except (TypeError, ValueError):
        page = 1

    if not batch_id:
        return Response({"error": "batch_id gerekli."}, status=400)

    qs = DistributorRecord.objects.filter(
        batch_id=batch_id, is_confirmed=False
    ).order_by("id")
    total = qs.count()
    offset = (page - 1) * _DEPO_PAGE_SIZE
    page_recs = qs[offset:offset + _DEPO_PAGE_SIZE]
    rows = [_record_to_row(rec, offset + i + 1) for i, rec in enumerate(page_recs)]

    return Response({
        "batch_id": batch_id,
        "rows": rows,
        "page": page,
        "page_size": _DEPO_PAGE_SIZE,
        "total_rows": total,
        "num_pages": (total + _DEPO_PAGE_SIZE - 1) // _DEPO_PAGE_SIZE,
        "error": "",
    })


# Distributor upload onayinda yazilacak hedef: solgar_stk.stock_sales_table
# (legacy, 14M satir, refdb). id auto_increment -> atlanir. uploadDate NOW().
_STOCK_INSERT_SQL = (
    "INSERT INTO solgar_stk.stock_sales_table "
    "(status, distributor, optype, city, product, product_type, count, amount, "
    " rep_begin_date, rep_end_date, client, legalAddress, actualAddress, INN, "
    " segment, uploadDate) "
    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"
)
# operation_type (SALE/STOCK) -> legacy optype ('SALE'->'SALES')
_DEPO_OP_TO_LEGACY = {"SALE": "SALES", "STOCK": "STOCK"}
# brand -> legacy product_type kodu (SL/BN/OS)
_DEPO_BRAND_TO_PTYPE = {"SOLGAR": "SL", "BOUNTY": "BN", "OTHER": "OS"}


@api_view(["POST"])
@permission_classes([HasScreen("DIST_UPLOAD")])
def depo_upload_save_api(request):
    """
    Distributor upload ONAY: taslak satirlari (DistributorRecord) okur ve
    solgar_stk.stock_sales_table'a (legacy) yazar. Basarili olunca taslaklari
    siler. Ayni distributor+donem zaten varsa tekrar yukleme ENGELLENIR.
    stock_sales_table'da ID eslesme YOK — duz INSERT.
    """
    if _user_is_readonly(request.user):  # Rusya/Belarus disi medrep -> read-only
        return Response({"error": "Только просмотр для вашей страны."}, status=403)
    from .models import DistributorRecord
    from django.db import connections, transaction as _txn
    import datetime as _d

    data = request.data or {}
    batch_id = (data.get("batch_id") or "").strip()
    if not batch_id:
        return Response({"error": "batch_id gerekli."}, status=400)

    drafts = list(DistributorRecord.objects.filter(
        batch_id=batch_id, is_confirmed=False
    ).order_by("id"))
    if not drafts:
        return Response({"error": "Onaylanacak taslak bulunamadi (suresi dolmus olabilir)."}, status=400)

    distributor = drafts[0].distributor or ""
    op_code = (drafts[0].operation_type or "").upper()
    legacy_op = _DEPO_OP_TO_LEGACY.get(op_code, op_code)
    begins = sorted({d.begin_date for d in drafts if d.begin_date})
    ends = sorted({d.end_date for d in drafts if d.end_date})
    bdate = begins[0] if begins else None
    edate = ends[-1] if ends else None

    # --- re-upload kontrolu: ayni distributor+optype+donem var mi? ---
    try:
        with connections["refdb"].cursor() as cur:
            cur.execute(
                "SELECT 1 FROM solgar_stk.stock_sales_table "
                "WHERE distributor = %s AND optype = %s "
                "  AND rep_begin_date = %s AND rep_end_date = %s LIMIT 1",
                [distributor, legacy_op, str(bdate), str(edate)],
            )
            if cur.fetchone():
                return Response({"error": (
                    f"Загрузка заблокирована: данные по «{distributor}» "
                    f"({legacy_op}) за период {bdate}—{edate} уже есть в базе. "
                    f"Повторная загрузка не допускается."
                )}, status=400)
    except Exception as exc:
        return Response({"error": f"Ошибка проверки дублей: {exc}"}, status=500)

    # --- INSERT tuple'lari ---
    now = _d.datetime.now()

    def _amt(v):
        try:
            from decimal import Decimal as _Dec
            return f"{_Dec(str(v or 0)):.2f}"
        except Exception:
            return "0.00"

    rows = []
    for d in drafts:
        ptype = _DEPO_BRAND_TO_PTYPE.get((d.brand or "").upper(),
                                         (d.product_type or "SL")[:2].upper())
        rows.append((
            "1",                                   # status (NOT NULL, hep '1')
            (d.distributor or "")[:45],            # distributor (NOT NULL)
            legacy_op[:5],                         # optype (NOT NULL)
            (d.city or "")[:100],                  # city (NOT NULL)
            (d.product_name or "")[:255],          # product (NOT NULL)
            ptype,                                 # product_type (NOT NULL)
            int(d.count or 0),                     # count (NOT NULL)
            _amt(d.amount),                        # amount
            str(d.begin_date) if d.begin_date else None,  # rep_begin_date
            str(d.end_date) if d.end_date else None,      # rep_end_date
            (d.client or "")[:255] or None,        # client
            (d.legal_address or "")[:255] or None, # legalAddress
            (d.actual_address or "")[:255] or None,# actualAddress
            (d.inn or "")[:255] or None,           # INN
            (d.segment or "")[:255] or None,       # segment
            now,                                   # uploadDate (NOT NULL, PK)
        ))

    # --- INSERT (refdb transaction, chunk'li) ---
    try:
        with _txn.atomic(using="refdb"):
            with connections["refdb"].cursor() as cur:
                CH = 5000
                for i in range(0, len(rows), CH):
                    cur.executemany(_STOCK_INSERT_SQL, rows[i:i + CH])
    except Exception as exc:
        return Response({"error": f"Ошибка записи в базу: {exc}"}, status=500)

    # Basarili -> KALICI yukleme-gecmisi satiri (distributor).
    _record_upload_history(
        user=request.user, kind="DISTR",
        set_name=distributor, country=(getattr(drafts[0], "country", "") or ""),
        report_dates=[bdate, edate], row_count=len(rows), batch_id=batch_id,
    )

    # Basarili -> taslaklari sil
    DistributorRecord.objects.filter(
        batch_id=batch_id, is_confirmed=False
    ).delete()

    return Response({"created": len(rows), "error": ""})


# ==================== Eczane (parametrik parser) upload API - batch/taslak ====================
# Distributor depo-upload akisinin eczane versiyonu. pharmacy_parser +
# SIMPLE_CONFIGS kullanir, SalesRecord'a batch_id + is_confirmed=False yazar.

import uuid as _ph_uuid
from datetime import datetime as _ph_dt

_PHARM_PAGE_SIZE = 200


def _ph_match_sheet(sheet_name, names):
    """Istenen sheet adini mevcut adlar icinde bul. Once TAM eslesme, sonra
    bosluk-duyarsiz (strip) eslesme dener. Excel sayfa adlarinda bazen bas/son
    boslugu olur (ornek FARMAIMPEKS -> 'Возраст остатков в АО '); frontend
    dropdown'u boslugu kirpip gonderebilir, bu da tam eslesmeyi kacirip yanlis
    (ilk) sayfanin okunmasina yol aciyordu. Eslesme yoksa None."""
    if not sheet_name:
        return None
    if sheet_name in names:
        return sheet_name
    _t = sheet_name.strip()
    for n in names:
        if (n or "").strip() == _t:
            return n
    # Son care: buyuk/kucuk harf duyarsiz (strip + lower). Ayni sayfa adi
    # dosyalar arasi farkli yazilabiliyor (VASHA№1: 'Продажи-Остатки' vs
    # 'продажи-остатки'); tek bir get_stock_sheet eslemesi ikisini de bulsun.
    _tl = _t.lower()
    for n in names:
        if (n or "").strip().lower() == _tl:
            return n
    return None


def _ph_open_sheet(excel_file, sheet_name=None):
    """xlsx (openpyxl) / xls (xlrd) oku. sheet_name verilirse o sayfa, yoksa ilk sayfa.
    (sheet, err) doner."""
    import io
    # Stream'i basa sar: ayni dosya cok-sayfali akista birden cok kez okunur
    # (_ph_sheet_names + her sayfa icin _ph_open_sheet). seek olmadan ikinci
    # read() bos doner.
    try:
        excel_file.seek(0)
    except Exception:
        pass
    data = excel_file.read()
    try:
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True, read_only=True)
        _pick = _ph_match_sheet(sheet_name, wb.sheetnames)
        if _pick is not None:
            ws = wb[_pick]
        else:
            ws = wb.active
        grid = [list(r) for r in ws.iter_rows(values_only=True)]
        wb.close()
        return _GridSheet(grid), None
    except Exception:
        pass
    try:
        import xlrd
        book = xlrd.open_workbook(file_contents=data)
        _pick = _ph_match_sheet(sheet_name, book.sheet_names())
        if _pick is not None:
            s = book.sheet_by_name(_pick)
        else:
            s = book.sheet_by_index(0)
        grid = [[s.cell_value(r, c) for c in range(s.ncols)] for r in range(s.nrows)]
        return _GridSheet(grid), None
    except Exception:
        pass
    # 3) calamine (python-calamine): openpyxl'in acamadigi bozuk-stylesheet'li
    #    xlsx'leri (ornek: AVE STOCK) ve xlsb'leri (ornek: RIGLA STOCK) acar.
    try:
        from python_calamine import CalamineWorkbook
        cwb = CalamineWorkbook.from_filelike(io.BytesIO(data))
        names = cwb.sheet_names
        pick = _ph_match_sheet(sheet_name, names) or names[0]
        grid = cwb.get_sheet_by_name(pick).to_python()
        return _GridSheet(grid), None
    except Exception as exc:
        return None, f"Excel okunamadi: {exc}"


def _ph_sheet_names(excel_file):
    """Yuklenen Excel'deki sayfa (sheet) isimlerini dondurur. (names, err)."""
    import io
    try:
        excel_file.seek(0)
    except Exception:
        pass
    data = excel_file.read()
    try:
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True, read_only=True)
        names = list(wb.sheetnames)
        wb.close()
        return names, None
    except Exception:
        pass
    try:
        import xlrd
        book = xlrd.open_workbook(file_contents=data)
        return list(book.sheet_names()), None
    except Exception:
        pass
    try:
        from python_calamine import CalamineWorkbook
        cwb = CalamineWorkbook.from_filelike(io.BytesIO(data))
        return list(cwb.sheet_names), None
    except Exception as exc:
        return None, f"Excel okunamadi: {exc}"


def _ph_config_for(chain_name, file_name):
    """Zincir adi / dosya adindan SimpleVertical config bul."""
    from .pharmacy_simple_configs import SIMPLE_CONFIGS
    keys = (chain_name or "").upper(), (file_name or "").upper()
    for cfg_key, cfg in SIMPLE_CONFIGS.items():
        if cfg_key in keys[0] or cfg_key in keys[1]:
            return cfg
    return None


@api_view(["POST"])
@permission_classes([HasScreen("SALES_UPLOAD")])
def pharmacy_upload_preview_api(request):
    """
    Eczane Excel onizleme: parse -> SalesRecord'a batch_id + is_confirmed=False.
    multipart: excel_file, chain_name, country, report_date, main_group
    """
    if _user_is_readonly(request.user):  # Rusya/Belarus disi medrep -> read-only
        return Response({"error": "Только просмотр для вашей страны."}, status=403)
    from .pharmacy_parser import PharmacyParser
    from .models import SalesRecord
    from decimal import Decimal as _Dec
    from django.db import transaction as _txn

    chain_name = (request.POST.get("chain_name") or "").strip()
    country = (request.POST.get("country") or "").strip()
    report_date_str = (request.POST.get("report_date") or "").strip()
    main_group = (request.POST.get("main_group") or "").strip()
    sheet_name = (request.POST.get("sheet_name") or "").strip()
    excel_file = request.FILES.get("excel_file")

    # Ulke kisiti (coklu): tek-ulke -> ez; coklu/haric -> secili ulke izin
    # disindaysa engelle.
    _cmode, _ccountries = _user_country_filter(request.user)
    if _cmode == "only" and len(_ccountries) == 1:
        country = _ccountries[0]
    elif _cmode in ("only", "except"):
        if not _user_may_see_country(request.user, country):
            return Response(
                {"error": "У вас нет доступа к данным по выбранной стране."},
                status=403,
            )

    if not excel_file:
        return Response({"error": "Выберите файл Excel."}, status=400)
    if not chain_name or not country or not report_date_str:
        return Response({"error": "Заполните сеть, страну и дату отчёта."}, status=400)

    try:
        report_date = _ph_dt.strptime(report_date_str, "%Y-%m-%d").date()
    except ValueError:
        return Response({"error": "Неверный формат даты."}, status=400)

    file_name = getattr(excel_file, "name", "") or ""

    # STOK modu: dosya adinda '_STOCK' (ya da 'СТОК') geciyorsa stok yuklemesi.
    # Miktar sales_pharmacy.remaining_count/remaining_amount'a yazilir;
    # sales_count/sales_amount = 0 olur (Olga: 'sales_count > 0' kosulu YOK).
    _fn_up = (file_name or "").upper()
    is_stock = ("_STOCK" in _fn_up) or ("STOCK" in _fn_up) or ("СТОК" in _fn_up)

    # Bazi stok dosyalari TEK markaya aittir ve urun adi markayi icermez
    # (ornek: VITA_SAMARA'nin ayri '..._STOCK_SOLGAR' / '..._STOCK_BOUNTY'
    # dosyalari). SADECE dosya adinda acik '_SOLGAR' / '_BOUNTY' son-eki varsa
    # markayi zorla; aksi halde her zamanki gibi urun adindan belirle.
    _file_brand = None
    if "_BOUNTY" in _fn_up:
        _file_brand = "BOUNTY"
    elif "_SOLGAR" in _fn_up:
        _file_brand = "SOLGAR"

    # --- Dosya ac + parse + kayit: hepsini try/except'e sar (depo ile ayni
    # desen). Hata olursa kullaniciya ANLASILIR Rusca mesaj + tip doner;
    # tam traceback sunucu log'una yazilir (yonetici 'problemleri gorebilsin').
    # Boylece worker cokup 502 vermek yerine 400 + aciklama doner.
    import logging as _logging
    _log = _logging.getLogger("sales.pharmacy_upload")
    try:
        # STOK modunda bazi zincirlerin stok verisi SABIT bir sayfadadir
        # (ALOE -> 'остаток', FARMAIMPEKS -> 'Лист2') ve bu ilk sayfa DEGILDIR.
        # Frontend genelde ilk sayfayi (ornek ALOE'de 'закуп') secip gonderir,
        # bu da yanlis sayfadan 0 satir dondururdu. Bu yuzden config bir stok
        # sayfasi tanimliyorsa SABIT sayfayi kullaniriz.
        # ANCAK: kullanici artik 'Лист' dropdown'undan ACIKCA bir sayfa
        # secebiliyor. Kullanici bir sayfa SECTIYSE onun secimi onceliklidir;
        # sabit stok sayfasi (ornek FARMAIMPEKS -> 'Лист2') secimi EZMEZ.
        # Boylece formati degisen / farkli sayfada veri tutan dosyalar
        # (ornek FARMAIMPEKS'in eczane satisi 'Лист1'de) dogru sayfadan okunur.
        # Sabit sayfa yalnizca kullanici hic secim yapmadiginda devreye girer.
        _open_sheet = sheet_name or None
        if is_stock and not sheet_name:
            from .pharmacy_all_configs import get_stock_sheet
            _stock_sheet = get_stock_sheet(chain_name or file_name)
            if _stock_sheet:
                _open_sheet = _stock_sheet

        from .pharmacy_all_configs import parse_chain

        # ÇOK SAYFALI dosyalar: bazi KZ distributor/aptek dosyalari markaya
        # gore AYRI sayfalara bolunmus ('Солгар' + 'Баунти'); ikisinde de veri
        # var ve marka urun adindan belirlenir. Kullanici bir sayfa SECMEDIYSE
        # (ve stok sabit-sayfasi yoksa) TUM sayfalari parse edip birlestiririz;
        # aksi halde (secili ya da tek sayfa) eski davranis. Marka her satirda
        # urun adindan cozuldugu icin birlestirme guvenli.
        parsed = None
        if _open_sheet is None:
            try:
                _all_names, _nerr = _ph_sheet_names(excel_file)
            except Exception:
                _all_names, _nerr = None, "x"
            # Cok-sayfali dosyalarda SADECE marka-bazli bolunmus satis
            # sayfalarini (Солгар + Баунти) birlestirmek isteriz. Bazi
            # distributor dosyalari (ornek FARMADOM) ise ayni satis verisinin
            # YEDEK/HAM kopyasini ikinci bir sayfada tutar ('Продажи (исходн)')
            # ya da satis disi sayfalar icerir (Закупки, Остатки, Приход...).
            # Bunlar birlestirmeye girerse ayni satirlar iki kez sayilir
            # (FARMADOM: Солгар 291 -> 582, Баунти 85 -> 170). Bu yuzden
            # yardimci/yinelenen sayfa adlarini birlestirmeden HARIC tutariz.
            # 'is_stock' modunda stok sayfasi zaten _open_sheet ile tek tek
            # secildigi icin bu dalda degiliz; burasi satis birlestirmesidir.
            _SKIP_SHEET_TOKENS = (
                "исходн",        # ham/orijinal yedek kopya (dubliCate)
                "копия", "copy",  # kopya
                "закуп",          # Закупки (alimlar) - satis degil
                "остат",          # Остатки / Остаток (stok) - satis degil
                "приход", "поставк",  # giris/teslimat - satis degil
                "квартал",        # Продажи_квартал - ceyreklik TOPLAM (aggregate),
                                  #   aylik satisla CAKISIR; birlestirmeye girerse
                                  #   satirlar milyonlarca kez katlanir (GARMONIYA
                                  #   Eylul: Продажи_квартal 12k satir, basligsiz,
                                  #   parser urun KODUNU count sanip milyar uretir).
            )

            def _is_aux_sheet(name: str) -> bool:
                n = (name or "").strip().lower()
                return any(tok in n for tok in _SKIP_SHEET_TOKENS)

            import re as _re_sheet

            def _sheet_base(name: str) -> str:
                # 'Продажи (2)' -> 'продажи'  (sondaki '(N)' / '(исходн)' vs atilir)
                n = (name or "").strip().lower()
                return _re_sheet.sub(r"\s*\(.*?\)\s*$", "", n).strip()

            def _drop_dup_plain(names):
                # Ayni base-isimden HEM duz 'X' HEM parantezli 'X (N)' varsa, duz
                # 'X'i at. GARMONIYA formatinda duz 'Продажи' basliksizdir (parser
                # urun kodunu count sanar), temiz/basligli versiyon ise
                # 'Продажи (2)'dir. Ikisi birlestirince ayni satirlar hem dogru
                # hem bozuk okunup toplanir. Yalniz ikisi de varken birini
                # eledigimiz icin tek-sheet'li dosyalar etkilenmez.
                _bases_with_paren = set()
                for n in names:
                    if "(" in n:
                        _bases_with_paren.add(_sheet_base(n))
                out = []
                for n in names:
                    if "(" not in n and _sheet_base(n) in _bases_with_paren:
                        continue  # duz kopyayi at, parantezli olani tut
                    out.append(n)
                return out

            # _ph_sheet_names basarisiz olursa (_nerr set / _all_names None)
            # iterate etme — aksi halde 'NoneType is not iterable' (ornek: AVE
            # STOCK'un bozuk-stylesheet'li xlsx'inde sheet adlari okunamazsa).
            # Bu durumda multi-sheet birlestirme atlanir, asagidaki klasik
            # tek-sayfa akisi (_ph_open_sheet) calamine fallback'i ile acar.
            _sales_names = []
            if not _nerr and _all_names:
                _sales_names = [n for n in _all_names if not _is_aux_sheet(n)]
                _sales_names = _drop_dup_plain(_sales_names)
            # Filtreden sonra tek sayfa kaldiysa klasik tek-sayfa akisa birak.
            if not _nerr and _sales_names and len(_sales_names) > 1:
                parsed = []
                _any_ok = False
                for _sn in _sales_names:
                    _sh, _serr = _ph_open_sheet(excel_file, _sn)
                    if _serr or _sh is None:
                        continue
                    _p = parse_chain(sheet := _sh, chain_name or file_name,
                                     main_group, _sh.max_row, _sh.max_column,
                                     country, is_stock=is_stock)
                    if _p:
                        parsed.extend(_p)
                        _any_ok = True
                # Hicbir sayfa parse olmazsa (config yok vb.) -> None, asagida hata.
                if not _any_ok:
                    parsed = None
            elif not _nerr and _sales_names and len(_sales_names) == 1:
                # Filtre sonrasi tek satis sayfasi: onu acikca sec ki klasik
                # akis ilk (yanlis) sayfayi degil, dogru satis sayfasini okusun.
                _open_sheet = _sales_names[0]

        # Tek sayfa / secili sayfa / cok-sayfa basarisiz -> klasik tek-sayfa akis.
        if parsed is None:
            sheet, err = _ph_open_sheet(excel_file, _open_sheet)
            if err:
                return Response({"error": err}, status=400)
            parsed = parse_chain(sheet, chain_name or file_name, main_group,
                                 sheet.max_row, sheet.max_column, country,
                                 is_stock=is_stock)
        if parsed is None:
            return Response({"error": f"'{chain_name}' için parse konfigürasyonu bulunamadı."}, status=400)
        if not parsed:
            return Response({"error": "В файле не найдено ни одной строки с данными."}, status=400)

        # Bu zincirin config'inde AYRI bir stok ('Остаток') kolonu tanimli mi?
        # VASHA№1/GUBERNSKY gibi dosyalarda satis ve stok AYNI sayfada, ayri
        # kolonlarda durur (count=satis, remains_count=stok). Boyle dosyalarda
        # stok 0 GERCEK 0'dir; satis miktarina DUSULMEMELIDIR. Yalniz-stok
        # vertical dosyalarinda (MAGNIT/GARMONIYA/FARMACEVT) remains_count bos;
        # miktar COUNT'ta gelir, REMAINING 0'dir -> COUNT'a dusulur. Bu bayrak
        # ikisini ayirir (asagida is_stock toplama mantiginde kullanilir).
        _stock_has_remains_col = False
        if is_stock:
            try:
                from .pharmacy_all_configs import get_config as _get_cfg
                _scfg, _ = _get_cfg(chain_name or file_name, country, is_stock=True)
                _stock_has_remains_col = bool(
                    getattr(_scfg, "remains_count", "") if _scfg is not None else ""
                )
            except Exception:
                _stock_has_remains_col = False

        def _brand(product, manufacturer=""):
            if _file_brand:
                return _file_brand
            # Uretici ('Производитель') varsa marka ONCE ondan belirlenir
            # (STU: urun adi markayi icermiyor; uretici 'Nature's Bounty, Inc' /
            # 'Solgar, Inc'). Diger zincirlerde manufacturer bos -> eski davranis.
            m = (manufacturer or "").upper()
            if m:
                if ("BOUNTY" in m or "БАУНТИ" in m or "НЭЙЧЕС" in m
                        or "NATURE" in m):
                    return "BOUNTY"
                if "SOLGAR" in m or "СОЛГАР" in m:
                    return "SOLGAR"
                # uretici dolu ama taninmadi -> urun adina dus (asagi)
            p = (product or "").upper()
            # Остео Би-Флекс (Osteo Bi-Flex) her zaman Natures Bounty sayilir
            # (Olga). Urun adinda "Солгар" gecmedigi icin eskiden Solgar'a
            # dusuyordu; marka olarak BOUNTY'e aittir.
            # "НБ ..." = Нэйчес Баунти kisaltmasi (ornek EUROPHARMA KZ: urunler
            # "НБ Рыбий жир...", "НБ Альфа-липоевая..." seklinde). Urun ADININ
            # BASINDA "НБ " olmali; ortada gecen harfleri yakalamamak icin
            # startswith kullanilir (Солгар urunleri "Solgar/Солгар" ile baslar,
            # cakisma yok).
            if ("БАУНТИ" in p or "BOUNTY" in p or "НЭЙЧЕС" in p
                    or "ОСТЕО" in p or "OSTEO" in p
                    or p.strip().startswith("НБ ") or p.strip() == "НБ"):
                return "BOUNTY"
            return "SOLGAR"

        def _int(v):
            # ABS (по модулю): miktar (COUNT) ve stok (REMAINING_COUNT) her zaman
            # MUTLAK deger alinir. Olga: kullanicilar raporu olustururken bazen
            # yanlislikla '-' koyuyor; negatif degerler cikarma gibi hesaplanip
            # toplami bozuyordu. Artik negatif de pozitif sayilir. (Yalniz bu
            # upload-preview'de, count+remaining icin; amount _dec ile ayri ve
            # dokunulmuyor.)
            #
            # YUVARLAMA: kesirli miktarlar (ornek FARMLEND stok 'ТМЗ УП': 0.99,
            # 0.6 gibi yarim-paket degerleri) EN YAKIN tam sayiya yuvarlanir
            # (Olga karari: 0.9 -> 1). Eskiden '.'tan bolup tam-sayi kismini
            # aliyordu (truncate: 0.9 -> 0), bu da stok toplamini dusuruyordu.
            # 0.5 tam ortada -> yukari (0.5 -> 1); Python round() banker's
            # rounding yaptigi icin floor(x+0.5) ile acik yukari-yuvarlama.
            import math as _math
            try:
                if not v:
                    return 0
                f = abs(float(str(v).replace(" ", "").replace(",", ".")))
                return int(_math.floor(f + 0.5))
            except (ValueError, TypeError):
                return 0

        def _dec(v):
            try:
                return _Dec(str(v).replace(" ", "").replace(",", ".")) if v else _Dec("0")
            except Exception:
                return _Dec("0")

        batch_id = _ph_uuid.uuid4().hex
        total_solgar_c = total_bounty_c = 0
        objs = []
        for r in parsed:
            brand = _brand(r.get("PRODUCT"), r.get("MANUFACTURER"))
            if is_stock:
                if _stock_has_remains_col:
                    # Config'de AYRI stok kolonu var (VASHA№1/GUBERNSKY): satis ve
                    # stok ayni sayfada. Stok YALNIZCA 'Остаток' (REMAINING_*)
                    # kolonundan alinir; COUNT (satis) HIC kullanilmaz. Stok 0 ise
                    # gercek 0'dir (urun satilmis, kalan stok yok) -> satis
                    # miktarina DUSULMEZ. Eski COUNT-once mantigi bu satirlarda
                    # satisi stok sayip toplami sisiriyordu (VASHA agustos: FM
                    # 11250 vs Excel 11241, +9). Dogru toplam: sadece Остаток.
                    rc = _int(r.get("REMAINING_COUNT"))
                    ra = _dec(r.get("REMAINING_AMOUNT"))
                else:
                    # Yalniz-stok vertical dosyalari (MAGNIT/GARMONIYA/FARMACEVT):
                    # miktar dogrudan COUNT/AMOUNT'ta gelir; ayri stok kolonu yok.
                    # COUNT bossa yine de REMAINING'e dusulur (bazi config'ler
                    # miktari dogrudan REMAINING_*'a koymus olabilir).
                    rc = _int(r.get("COUNT"))
                    ra = _dec(r.get("AMOUNT"))
                    if rc == 0 and _int(r.get("REMAINING_COUNT")):
                        rc = _int(r.get("REMAINING_COUNT"))
                    if ra == 0 and _dec(r.get("REMAINING_AMOUNT")):
                        ra = _dec(r.get("REMAINING_AMOUNT"))
                sale_c = 0
                sale_a = _Dec("0")
                disp_c = rc
            else:
                sale_c = _int(r.get("COUNT"))
                sale_a = _dec(r.get("AMOUNT"))
                rc = _int(r.get("REMAINING_COUNT"))
                ra = _dec(r.get("REMAINING_AMOUNT"))
                disp_c = sale_c
            if brand == "BOUNTY":
                total_bounty_c += disp_c
            else:
                total_solgar_c += disp_c
            objs.append(SalesRecord(
                report_date=report_date, chain_name=chain_name, country=country,
                product_name=(r.get("PRODUCT") or "")[:300], brand=brand,
                pharmacy=(r.get("PHARMACY") or "")[:400], city=(r.get("CITY") or "")[:150],
                count=sale_c, amount=sale_a,
                remaining_count=rc,
                remaining_amount=ra,
                aptekno=(r.get("APTEKNO") or "")[:120],
                salesreader=(r.get("SALESREADER") or "")[:400],
                subgroup=(r.get("SUBGROUP") or "")[:150],
                main_group=(r.get("MAINGROUP") or "")[:150],
                uploaded_by=request.user, batch_id=batch_id, is_confirmed=False,
            ))

        # Eski taslaklari sil + yenilerini yaz. Delete ve insert'i AYRI kisa
        # transaction'larda yapiyoruz: tek buyuk atomic blok (ozellikle ALOE
        # gibi ~18 bin satirlik stok dosyalarinda) delete+insert kilitlerini
        # uzun sure tutup ust uste/yarim kalan isteklerde 'Lock wait timeout'
        # (1205) veriyordu. Once eski taslaklari commit'leyerek sil (kilit
        # hemen birakilir), sonra yeni batch'i yaz.
        with _txn.atomic():
            SalesRecord.objects.filter(
                uploaded_by=request.user, is_confirmed=False
            ).delete()
        with _txn.atomic():
            SalesRecord.objects.bulk_create(objs, batch_size=2000)
    except MemoryError as exc:
        return _upload_error_response(
            _log, exc,
            "Файл слишком большой для обработки. Разделите его на части "
            "и загрузите по очереди.",
            context=f"pharmacy MemoryError chain={chain_name} file={getattr(excel_file, 'name', '')}",
        )
    except Exception as exc:
        return _upload_error_response(
            _log, exc,
            "Не удалось обработать файл. Проверьте формат и попробуйте снова.",
            context=f"pharmacy preview chain={chain_name} file={getattr(excel_file, 'name', '')}",
        )

    total = len(objs)
    first = SalesRecord.objects.filter(batch_id=batch_id).order_by("id")[:_PHARM_PAGE_SIZE]
    rows = [_ph_row(rec, i + 1) for i, rec in enumerate(first)]

    return Response({
        "batch_id": batch_id, "rows": rows, "page": 1, "page_size": _PHARM_PAGE_SIZE,
        "total_rows": total, "num_pages": (total + _PHARM_PAGE_SIZE - 1) // _PHARM_PAGE_SIZE,
        "summary": {"solgar_count": total_solgar_c, "bounty_count": total_bounty_c},
        "meta": {"chain_name": chain_name, "country": country, "report_date": report_date_str},
        "error": "",
    })


def _ph_row(rec, idx):
    # STOK dosyalarinda satis kolonlari (count/amount) kasten 0; miktar
    # remaining_count/remaining_amount'ta tutulur. Onizleme tablosu "Кол-во"
    # kolonunda count'u gosterdigi icin stok dosyasinda her satir 0 goruluyordu
    # (Olga). Bu yuzden gosterim degerini burada normalize ederiz: satis 0 ama
    # stok > 0 ise "Кол-во"/"Сумма"ya stok degerini koyariz. Kaydedilen asil
    # veri (DB) degismiyor; bu yalniz onizleme gosterimi. Ayrica acik
    # display_count/display_amount alanlari da veririz (frontend isterse onlari
    # kullanabilir).
    _sale_c = rec.count or 0
    _sale_a = float(rec.amount or 0)
    _rem_c = rec.remaining_count or 0
    _rem_a = float(rec.remaining_amount or 0)
    _is_stock_row = (_sale_c == 0 and _rem_c)
    disp_c = _rem_c if _is_stock_row else _sale_c
    disp_a = _rem_a if (_sale_a == 0 and _rem_a) else _sale_a
    return {
        "index": idx, "product": rec.product_name, "brand": rec.brand,
        "pharmacy": rec.pharmacy, "aptekno": rec.aptekno, "city": rec.city,
        "count": disp_c, "amount": disp_a,
        "display_count": disp_c, "display_amount": disp_a,
        "sale_count": _sale_c, "sale_amount": _sale_a,
        "subgroup": rec.subgroup, "main_group": rec.main_group,
        "remaining_count": _rem_c, "remaining_amount": _rem_a,
    }


@api_view(["GET"])
@permission_classes([HasScreen("SALES_UPLOAD")])
def pharmacy_upload_page_api(request):
    """Batch'in bir sayfasi (DB pagination)."""
    from .models import SalesRecord
    batch_id = (request.GET.get("batch_id") or "").strip()
    try:
        page = max(1, int(request.GET.get("page", "1")))
    except (TypeError, ValueError):
        page = 1
    if not batch_id:
        return Response({"error": "batch_id gerekli."}, status=400)
    qs = SalesRecord.objects.filter(
        batch_id=batch_id, is_confirmed=False
    ).order_by("id")
    total = qs.count()
    offset = (page - 1) * _PHARM_PAGE_SIZE
    recs = qs[offset:offset + _PHARM_PAGE_SIZE]
    rows = [_ph_row(rec, offset + i + 1) for i, rec in enumerate(recs)]
    return Response({
        "batch_id": batch_id, "rows": rows, "page": page, "page_size": _PHARM_PAGE_SIZE,
        "total_rows": total, "num_pages": (total + _PHARM_PAGE_SIZE - 1) // _PHARM_PAGE_SIZE,
        "error": "",
    })


# Eczane upload onayinda yazilacak hedef: solgar_tst.sales_pharmacy (legacy,
# 45M satir, refdb uzerinden). id/creation_time/modification_time otomatik.
_PHARM_INSERT_SQL = (
    "INSERT INTO solgar_tst.sales_pharmacy "
    "(main_group, sub_group, pharmacy_address, product_Name, pharmacy_no, "
    " sales_count, sales_amount, sales_date, sales_reader, city, "
    " product_type, reader_id, pharm_id, product_id, country, "
    " remaining_count, remaining_amount) "
    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"
)

# brand -> product_type kodu (legacy _BRAND_MAP ile ayni: SL/BN/OS)
_PH_BRAND_TO_PTYPE = {"SOLGAR": "SL", "BOUNTY": "BN", "OTHER": "OS"}


def _ph_norm(s):
    """Eslesme icin normalize: trim, upper, ic bosluklari tek bosluga indir."""
    return " ".join((s or "").strip().upper().split())


def _record_upload_history(user, kind, set_name, country, report_dates,
                           row_count, batch_id=""):
    """KALICI yukleme-gecmisi satiri yazar (UploadHistory). Her BASARILI
    onaydan sonra cagrilir. Onizleme tablolari silinse de gecmis burada kalir
    -> 'Загрузки' paneli tum yuklemeleri gorur.

    kind: 'SALES' | 'STOCK' | 'DISTR'. report_dates: date listesi/kumesi
    (bos olabilir). HATA upload'u BOZMAMALI: audit kaydi best-effort, try/except
    ile sarilir ve sessizce gecer (yukleme zaten basariyla yazildi)."""
    try:
        from .models import UploadHistory
        ds = sorted(d for d in (report_dates or []) if d)
        UploadHistory.objects.create(
            uploaded_by=user if getattr(user, "is_authenticated", False) else None,
            kind=kind,
            set_name=(set_name or "")[:150],
            country=(country or "")[:45],
            report_from=ds[0] if ds else None,
            report_to=ds[-1] if ds else None,
            row_count=row_count or 0,
            batch_id=(batch_id or "")[:40],
        )
    except Exception:
        # Audit asla asil islemi bozmaz.
        pass


@api_view(["POST"])
@permission_classes([HasScreen("SALES_UPLOAD")])
def pharmacy_upload_save_api(request):
    """
    Eczane upload ONAY: taslak satirlari (sales_record) okur, reader_id /
    pharm_id / product_id'yi referans tablolardan cozer ve
    solgar_tst.sales_pharmacy'ye (legacy) yazar. Basarili olunca taslaklari
    siler. sales_record ARTIK kalici veri degil, sadece onizleme tamponu.
    Rusya/Belarus disi medrep -> sadece просмотр (read-only).

    ID eslesme kurallari (Olga/DBA):
      reader_id  = sales_address_group.id  (sales_reader = SALESREADER,
                   main_group esit, processed=1, online tablosunda OLMAYAN)
      pharm_id   = o reader satirinin marketing kolonu (SL->marketing_id,
                   BN->marketing_id_nb), >0 ise; yoksa 0
      product_id = sales_product_group.id  (product_sales_name = PRODUCT,
                   product_type esit); yoksa 0
    Ayni sebeke+tarih zaten varsa tekrar yukleme ENGELLENIR.
    """
    if _user_is_readonly(request.user):  # Rusya/Belarus disi medrep -> read-only
        return Response({"error": "Только просмотр для вашей страны."}, status=403)
    from .models import SalesRecord
    from django.db import connections, transaction as _txn
    import datetime as _d

    data = request.data or {}
    batch_id = (data.get("batch_id") or "").strip()
    if not batch_id:
        return Response({"error": "batch_id gerekli."}, status=400)

    drafts = list(SalesRecord.objects.filter(
        batch_id=batch_id, is_confirmed=False
    ).order_by("id"))
    if not drafts:
        return Response({"error": "Onaylanacak taslak bulunamadi."}, status=400)

    # Bu batch'in sebeke ve tarih(ler)i
    chain_name = drafts[0].chain_name or ""
    report_dates = sorted({d.report_date for d in drafts if d.report_date})
    # Bu batch'in ULKESI. AYNI sebeke adi (ornek 'ASNA') hem Kazakistan hem
    # Rusya'da var; ikisi FARKLI veridir. Re-upload kontrolu ulkeyi de dikkate
    # almazsa KZ ASNA yuklenince RU ASNA bloklaniyordu. INSERT'te country
    # (d.country or 'Russia') yaziliyor; kontrolu de ayni degerle yapariz.
    batch_country = (drafts[0].country or "Russia")[:45]

    # Bu batch STOK mu SATIS mi? Stok taslaklarinda satis (count) 0, miktar
    # remaining_count'ta. En az bir taslakta count>0 varsa satistir; aksi
    # halde (hepsi count=0 ve bir remaining>0) stoktur. Stok ve satis AYRI
    # veridir: ayni sebeke+tarih icin satis yuklenmis olmasi, STOK yuklemesini
    # engellememeli (ve tersi). Bu yuzden re-upload kontrolu bu moda gore
    # sales_count / remaining_count'a bakar.
    _batch_is_stock = (
        not any((d.count or 0) > 0 for d in drafts)
        and any((d.remaining_count or 0) > 0 for d in drafts)
    )

    # Bu batch hangi marka(lar)i iceriyor? Solgar ve Bounty AYRI veridir:
    # ayni sebeke+tarih icin Bounty yuklenmis olmasi Solgar yuklemesini
    # engellememeli (ornek VITA_SAMARA / ASNA: once Bounty, sonra Solgar).
    # Bu yuzden re-upload kontrolu markaya (product_type) gore daraltilir.
    _batch_ptypes = sorted({
        _PH_BRAND_TO_PTYPE.get((d.brand or "").upper(), "SL") for d in drafts
    })

    # --- re-upload kontrolu: ayni sebeke+tarih + ayni TUR (satis/stok)
    # + ayni MARKA sales_pharmacy'de zaten var mi? ---
    try:
        _pt_ph = ",".join(["%s"] * len(_batch_ptypes))
        with connections["refdb"].cursor() as cur:
            for rd in report_dates:
                if _batch_is_stock:
                    # Stok yuklemesi: ayni sebeke+tarih+marka icin STOK
                    # (remaining>0) kaydi var mi? Satis kayitlari (remaining=0)
                    # ve diger markalar bloklamaz.
                    cur.execute(
                        "SELECT 1 FROM solgar_tst.sales_pharmacy "
                        "WHERE main_group = %s AND country = %s "
                        "  AND DATE(sales_date) = %s "
                        f"  AND product_type IN ({_pt_ph}) "
                        "  AND remaining_count > 0 LIMIT 1",
                        [chain_name, batch_country, str(rd), *_batch_ptypes],
                    )
                    _kind = "остатки"
                else:
                    # Satis yuklemesi: ayni sebeke+tarih+marka icin SATIS
                    # (count>0) kaydi var mi? Stok kayitlari ve diger markalar
                    # bloklamaz.
                    cur.execute(
                        "SELECT 1 FROM solgar_tst.sales_pharmacy "
                        "WHERE main_group = %s AND country = %s "
                        "  AND DATE(sales_date) = %s "
                        f"  AND product_type IN ({_pt_ph}) "
                        "  AND sales_count > 0 LIMIT 1",
                        [chain_name, batch_country, str(rd), *_batch_ptypes],
                    )
                    _kind = "продажи"
                if cur.fetchone():
                    return Response({"error": (
                        f"Загрузка заблокирована: данные ({_kind}) по сети "
                        f"«{chain_name}» за {rd} уже есть в базе. "
                        f"Повторная загрузка не допускается."
                    )}, status=400)
    except Exception as exc:
        return Response({"error": f"Ошибка проверки дублей: {exc}"}, status=500)

    # --- lookup dict'leri (2 sorgu, sebeke'ye gore daraltilmis) ---
    # reader/pharm: sales_address_group (processed=1, chain esit, online haric)
    addr_map = {}  # norm(sales_reader) -> (id, marketing_id, marketing_id_nb)
    product_map = {}  # (ptype, norm(product_sales_name)) -> id
    try:
        with connections["refdb"].cursor() as cur:
            cur.execute(
                "SELECT g.id, g.sales_reader, g.marketing_id, g.marketing_id_nb "
                "FROM solgar_tst.sales_address_group g "
                "WHERE g.processed = 1 AND g.main_group = %s "
                "  AND g.id NOT IN (SELECT id FROM solgar_tst.sales_address_group_online)",
                [chain_name],
            )
            for gid, sreader, mid, mid_nb in cur.fetchall():
                k = _ph_norm(sreader)
                if k and k not in addr_map:
                    addr_map[k] = (gid, int(mid or 0), int(mid_nb or 0))

            cur.execute(
                "SELECT id, product_type, product_sales_name "
                "FROM solgar_tst.sales_product_group"
            )
            for pid, ptype, pname in cur.fetchall():
                k = ((ptype or "").strip().upper(), _ph_norm(pname))
                if k[1] and k not in product_map:
                    product_map[k] = pid
    except Exception as exc:
        return Response({"error": f"Ошибка загрузки справочников: {exc}"}, status=500)

    # --- her taslak satiri cozup INSERT tuple'i olustur ---
    def _amt(v):
        try:
            from decimal import Decimal as _Dec
            return f"{_Dec(str(v or 0)):.2f}"
        except Exception:
            return "0.00"

    rows = []
    for d in drafts:
        ptype = _PH_BRAND_TO_PTYPE.get((d.brand or "").upper(), "SL")
        # reader_id + pharm_id
        reader_id = 0
        pharm_id = 0
        ar = addr_map.get(_ph_norm(d.salesreader))
        if ar:
            reader_id = ar[0]
            mk = ar[1] if ptype == "SL" else (ar[2] if ptype == "BN" else ar[1])
            pharm_id = mk if mk and mk > 0 else 0
        # product_id
        product_id = product_map.get((ptype, _ph_norm(d.product_name)), 0)

        sd = d.report_date
        sd_dt = _d.datetime.combine(sd, _d.time.min) if sd else None

        # sub_group: Rusya setlerinde sub_group = main_group = chain_name
        # (ornek SAMSON_PHARMA/SAMSON_PHARMA, RIGLA/RIGLA). KZ setlerinde
        # parser'a main_group parametresi bos geldiginde SUBGROUP bos kalip
        # sub_group NULL oluyordu. Bu yuzden subgroup bossa chain_name'e
        # (main_group ile ayni kaynak) geri duseriz -> sub_group hep dolu.
        _sub_group = (d.subgroup or "").strip() or (d.chain_name or "").strip()
        rows.append((
            (d.chain_name or "")[:100],           # main_group (NOT NULL)
            (_sub_group or "")[:100] or None,      # sub_group
            (d.pharmacy or "")[:255] or None,      # pharmacy_address
            (d.product_name or "")[:255] or None,  # product_Name
            (d.aptekno or "")[:100] or None,       # pharmacy_no
            int(d.count or 0),                     # sales_count
            _amt(d.amount),                        # sales_amount (str)
            sd_dt,                                 # sales_date (NOT NULL, PK)
            (d.salesreader or "")[:255] or None,   # sales_reader
            (d.city or "")[:255] or None,          # city
            ptype,                                 # product_type
            int(reader_id or 0),                   # reader_id (NOT NULL)
            int(pharm_id or 0),                    # pharm_id (NOT NULL)
            int(product_id or 0),                  # product_id (NOT NULL)
            (d.country or "Russia")[:45],          # country
            int(d.remaining_count or 0),           # remaining_count
            _amt(d.remaining_amount),              # remaining_amount (str)
        ))

    # sales_date NOT NULL kontrolu (PK) — bos tarih tum batch'i patlatir
    if any(r[7] is None for r in rows):
        return Response({"error": "Bazı satırlarda rapor tarihi eksik."}, status=400)

    # --- INSERT (refdb transaction, chunk'li executemany) ---
    try:
        with _txn.atomic(using="refdb"):
            with connections["refdb"].cursor() as cur:
                CH = 5000
                for i in range(0, len(rows), CH):
                    cur.executemany(_PHARM_INSERT_SQL, rows[i:i + CH])
    except Exception as exc:
        # Prod'a yazilamadi -> taslaklar DURUR, kullanici tekrar deneyebilir.
        return Response({"error": f"Ошибка записи в базу: {exc}"}, status=500)

    # Basarili -> KALICI yukleme-gecmisi satiri yaz (taslaklar birazdan silinecek,
    # gecmis orada kalmaz; bu audit satiri kalici). Stok mu satis mi -> kind.
    _record_upload_history(
        user=request.user,
        kind=("STOCK" if _batch_is_stock else "SALES"),
        set_name=chain_name, country=batch_country,
        report_dates=report_dates, row_count=len(rows), batch_id=batch_id,
    )

    # Basarili -> taslaklari sil (artik sales_record kalici degil)
    SalesRecord.objects.filter(
        batch_id=batch_id, is_confirmed=False
    ).delete()

    return Response({"created": len(rows), "error": ""})




class _GridCell:
    __slots__ = ("value",)
    def __init__(self, value):
        self.value = value


class _GridSheet:
    """2D listeyi openpyxl-benzeri (cell(row=, column=)) arayuze sarar.
    Tum veri bellekte; cell() erisimi cok hizli (openpyxl cell() degil)."""
    def __init__(self, grid):
        self._g = grid
        self.max_row = len(grid)
        self.max_column = max((len(r) for r in grid), default=0)
    def cell(self, row, column):
        r, c = row - 1, column - 1
        if 0 <= r < len(self._g) and 0 <= c < len(self._g[r]):
            return _GridCell(self._g[r][c])
        return _GridCell(None)

@api_view(["POST"])
@permission_classes([HasScreen("SALES_UPLOAD")])
def pharmacy_sheet_names_api(request):
    """Yuklenen Excel dosyasindaki sayfa (sheet) isimlerini dondurur.
    multipart: excel_file -> {"sheets": [...]}"""
    excel_file = request.FILES.get("excel_file")
    if not excel_file:
        return Response({"error": "Выберите файл Excel."}, status=400)
    names, err = _ph_sheet_names(excel_file)
    if err:
        return Response({"error": err}, status=400)
    return Response({"sheets": names, "error": ""})


#counrty e gore aliyoruz
# Zincir (aptek seti) listesi HEM yukleme (SALES_UPLOAD) HEM raporlama
# (CHAIN_REPORT) sayfasinda kullaniliyor: 'Аптечная сеть' dropdown'u ikisinde
# de bu ucu cagiriyor. Eskiden yalniz SALES_UPLOAD isteniyordu, bu yuzden
# CHAIN_REPORT yetkili (ornek territory_manager) kullanicilar /chain-report
# sayfasini acinca dropdown 403 aliyor, liste bos kaliyordu. Zincir AD listesi
# hassas veri degil; iki ekrandan birine sahip olan gorebilir.
@api_view(["GET"])
@permission_classes([HasAnyScreen("SALES_UPLOAD", "CHAIN_REPORT")])
def pharmacy_chains_api(request):
    from .pharmacy_country_chains import country_chains_for

    country = (request.GET.get("country") or "").strip()
    # Ulke kisiti (coklu): tek-ulke -> ez; coklu/haric -> secili ulke izin
    # disindaysa zincir listesi bos (o ulkeye erisim yok).
    _cmode, _ccountries = _user_country_filter(request.user)
    if _cmode == "only" and len(_ccountries) == 1:
        country = _ccountries[0]
    elif _cmode in ("only", "except"):
        if not _user_may_see_country(request.user, country):
            return Response({"chains": [], "country": country})

    chains = country_chains_for(country)
    return Response({"chains": chains, "country": country})




@api_view(["GET"])
@permission_classes([AllowAny])
def version_api(request):
    """Uygulama versiyonu (git commit hash)."""
    import os
    import subprocess

    version = os.environ.get("APP_VERSION", "").strip()

    if not version:
        try:
            from django.conf import settings
            vpath = os.path.join(settings.BASE_DIR, "version.txt")
            if os.path.exists(vpath):
                with open(vpath, encoding="utf-8") as f:
                    version = f.read().strip()
        except Exception:
            pass

    date = ""
    if not version:
        try:
            version = subprocess.check_output(
                ["git", "rev-parse", "--short", "HEAD"],
                stderr=subprocess.DEVNULL,
            ).decode().strip()
            date = subprocess.check_output(
                ["git", "log", "-1", "--format=%cd", "--date=short"],
                stderr=subprocess.DEVNULL,
            ).decode().strip()
        except Exception:
            version = "dev"

    return Response({"version": version or "dev", "date": date})


# ==================== Doctor CRUD (ekle / guncelle / sil) ====================
# Java DoctorEntryUpdate'in is mantigi. doctor_data tablosuna (managed=False)
# yazar. Listeleme (doctor_api) + filtreler (doctor_filter_options_api) zaten var.

# Formdan gelip modele yazilabilecek alanlar (Java formu <-> model).
_DOCTOR_WRITABLE = [
    "brand", "country", "area", "region", "district", "city",
    "activeness", "medrep", "doctor_date", "doctor_name",
    "unified_specialty", "specialty", "position_regalia", "category",
    "clinic_name", "clinic_name1", "clinic_status", "clinic_address",
    "clinic_count", "key_person", "doctor_tel", "doctor_email", "clinic_tel",
    "full_address", "requested", "building_type", "country_code",
    "administrative_area_name", "sub_administrative_area_name",
    "street", "homenumber", "point_y", "point_x",
]


def _doctor_apply_fields(doc, data):
    """Form verisini Doctor nesnesine uygula (sadece izinli alanlar)."""
    for f in _DOCTOR_WRITABLE:
        if f in data:
            val = data.get(f)
            if f == "clinic_count":
                try:
                    val = int(val) if val not in (None, "") else None
                except (ValueError, TypeError):
                    val = None
            doc.__setattr__(f, val)
    # Adres ayrimi (Olga): clinic_address = МП (медреп) kendi yazdigi adres
    # (serbest, elle), full_address = Yandex geocode sonucu. Ikisi AYRI ve
    # birbirine kopyalanmaz. (Onceki "clinic_address bossa full_address'ten
    # doldur" fallback'i KALDIRILDI; medrep adresi bos birakirsa bos kalir.)


@api_view(["POST"])
@permission_classes([HasScreen("DOCTOR")])
def doctor_create_api(request):
    """Yeni doktor ekle (doctor_data'ya INSERT)."""
    if _user_is_readonly(request.user):  # Rusya/Belarus disi medrep -> read-only
        return Response({"error": "Только просмотр для вашей страны."}, status=403)
    from .models import Doctor
    from django.utils import timezone

    data = request.data or {}
    name = (data.get("doctor_name") or "").strip()
    if not name:
        return Response({"error": "Имя доктора обязательно."}, status=400)

    doc = Doctor(status=1)
    _doctor_apply_fields(doc, data)
    doc.entry_user = _entry_user_name(request.user)
    doc.entry_date = timezone.now()

    try:
        doc.save(using="refdb")
    except Exception as exc:
        return Response({"error": f"Ошибка сохранения: {exc}"}, status=500)

    return Response({"id": doc.id, "error": ""})


@api_view(["POST"])
@permission_classes([HasScreen("DOCTOR")])
def doctor_update_api(request):
    """Mevcut doktoru guncelle (id ile, UPDATE)."""
    if _user_is_readonly(request.user):  # Rusya/Belarus disi medrep -> read-only
        return Response({"error": "Только просмотр для вашей страны."}, status=403)
    from .models import Doctor

    data = request.data or {}
    doc_id = data.get("id")
    if not doc_id:
        return Response({"error": "id gerekli."}, status=400)

    try:
        doc = Doctor.objects.using("refdb").get(id=doc_id)
    except Doctor.DoesNotExist:
        return Response({"error": "Доктор не найден."}, status=404)

    # Degisiklik ozeti icin save ONCESI degerleri yakala.
    _before = _snapshot_fields(doc, _DOCTOR_FIELD_LABELS_RU)
    _doctor_apply_fields(doc, data)
    doc.entry_user = _entry_user_name(request.user)

    try:
        doc.save(using="refdb")
    except Exception as exc:
        return Response({"error": f"Ошибка обновления: {exc}"}, status=500)

    changes = _changed_fields_summary(
        _before, doc, data, _DOCTOR_FIELD_LABELS_RU
    )
    return Response({"id": doc.id, "error": "", "changes": changes})


@api_view(["POST"])
@permission_classes([HasScreen("DOCTOR")])
def doctor_delete_api(request):
    """Doktoru sil. Soft delete (status=0) - guvenli, geri alinabilir."""
    if _user_is_readonly(request.user):  # Rusya/Belarus disi medrep -> read-only
        return Response({"error": "Только просмотр для вашей страны."}, status=403)
    from .models import Doctor

    data = request.data or {}
    doc_id = data.get("id")
    if not doc_id:
        return Response({"error": "id gerekli."}, status=400)

    try:
        doc = Doctor.objects.using("refdb").get(id=doc_id)
    except Doctor.DoesNotExist:
        return Response({"error": "Доктор не найден."}, status=404)

    # Soft delete: status=0 (kalici silme yerine - guvenli)
    doc.status = 0
    try:
        doc.save(using="refdb", update_fields=["status"])
    except Exception as exc:
        return Response({"error": f"Ошибка удаления: {exc}"}, status=500)

    return Response({"deleted": doc_id, "error": ""})


@api_view(["GET"])
@permission_classes([HasScreen("DOCTOR")])
def doctor_detail_api(request):
    """Tek doktorun tum alanlari (duzenleme formu icin). ?id=X"""
    from .models import Doctor

    doc_id = request.GET.get("id")
    if not doc_id:
        return Response({"error": "id gerekli."}, status=400)
    try:
        doc = Doctor.objects.using("refdb").get(id=doc_id)
    except Doctor.DoesNotExist:
        return Response({"error": "Доктор не найден."}, status=404)

    out = {"id": doc.id}
    for f in _DOCTOR_WRITABLE:
        out[f] = getattr(doc, f, "") or ""
    return Response(out)


@api_view(["POST"])
# Geocode ORTAK arac: hem Doktor hem Apteka ekraninda 'Найти адрес' bunu cagirir.
# Onceden HasScreen("DOCTOR") idi -> sadece eczane yetkisi olan medrep (orn. bir
# NB medrep'i, DOCTOR ekrani yok) adres ararken 403 aliyordu. Artik DOCTOR *veya*
# PHARMACY yeten biri cagirabilir.
@permission_classes([HasAnyScreen("DOCTOR", "PHARMACY")])
def doctor_geocode_api(request):
    """
    Adres -> koordinat (point_x/y) + adres bilesenleri.
    DaData (birincil) + Yandex (yedek). Provider + anahtarlar GeocodeSettings'ten
    (admin panel) okunur. "Найти адрес" butonu bunu cagirir.
    """
    import os
    import requests
    from .models import GeocodeSettings

    data = request.data or {}
    address = (data.get("address") or "").strip()
    if not address:
        return Response({"error": "Адрес пустой."}, status=400)
    # Ulke (frontend formdaki Страна). Provider secimi buna gore: Rusya -> mevcut
    # (DaData/Yandex), Ukrayna -> Google, DIGER ulkeler (Kazakistan vb.) -> 2GIS.
    country = (data.get("country") or "").strip()

    cfg = GeocodeSettings.current()
    provider = (cfg.provider if cfg else "dadata").lower()

    out = {
        "point_x": "", "point_y": "", "full_address": "", "street": "",
        "home_number": "", "city": "", "administrative_area_name": "",
        "sub_administrative_area_name": "", "country_code": "",
        "building_type": "", "error": "",
    }

    # Ulke-bazli provider yonlendirmesi (yoneticinin karari):
    #   Rusya                       -> mevcut (DaData/Yandex)
    #   Ukrayna                     -> Google (Yandex/2GIS orayi kapsamiyor;
    #                                  30.12.2026 Yandex'ten Google'a cevrildi)
    #   Diger (Kazakistan + CIS)    -> 2GIS
    # country bos gelirse mevcut global provider kullanilir (geriye donuk uyum).
    # Ilgili anahtar yoksa ilgili _geocode_* hata doner.
    cu = country.lower()
    is_russia = cu in ("russia", "россия", "rusya", "")
    is_ukraine = cu in ("ukraine", "украина", "ukrayna")

    try:
        if country and not is_russia:
            if is_ukraine:
                # Ukrayna -> Google Geocoding (sunucu tarafi, IP-kisitli anahtar).
                out = _geocode_google(address, out)
            else:
                # Kazakistan + diger CIS ulkeleri -> 2GIS.
                out = _geocode_2gis(address, out)
        elif provider == "yandex":
            out = _geocode_yandex(address, out)
        else:
            out = _geocode_dadata(address, out)
    except Exception as exc:
        return Response({**out, "error": f"Ошибка геокодирования: {exc}"}, status=500)

    return Response(out)


def _geocode_dadata(address, out):
    """DaData clean/address - koordinat + ayristrilmis adres."""
    import os
    import requests
    from .models import GeocodeSettings

    cfg = GeocodeSettings.current()
    key = (cfg.dadata_key if cfg else "") or os.environ.get("DADATA_KEY", "")
    secret = (cfg.dadata_secret if cfg else "") or os.environ.get("DADATA_SECRET", "")
    if not key or not secret:
        out["error"] = "DaData ключ не настроен."
        return out

    resp = requests.post(
        "https://cleaner.dadata.ru/api/v1/clean/address",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Token {key}",
            "X-Secret": secret,
        },
        json=[address],
        timeout=10,
    )
    if resp.status_code != 200:
        out["error"] = f"DaData error {resp.status_code}"
        return out

    arr = resp.json()
    if not arr:
        out["error"] = "Адрес не найден."
        return out
    a = arr[0]

    def g(k):
        v = a.get(k)
        return "" if v is None else str(v)

    out["full_address"] = g("result")
    out["building_type"] = g("house_type_full")
    out["country_code"] = g("country_iso_code")
    out["point_y"] = g("geo_lat")
    out["point_x"] = g("geo_lon")

    region = g("region")
    region_type = g("region_type_full")
    if region_type.lower() == "город":
        out["administrative_area_name"] = region
    else:
        out["administrative_area_name"] = (region + " " + region_type).strip()

    city = g("city")
    if not city:
        out["sub_administrative_area_name"] = region
        out["city"] = region
    else:
        out["sub_administrative_area_name"] = city
        out["city"] = city

    street_type = g("street_type_full")
    street = g("street")
    out["street"] = (street_type + " " + street).strip()
    out["home_number"] = g("house")
    return out


def _geocode_yandex(address, out):
    """Yandex Geocoder - yedek."""
    import os
    import requests
    from .models import GeocodeSettings

    cfg = GeocodeSettings.current()
    key = (cfg.yandex_key if cfg else "") or os.environ.get("YANDEX_GEOCODE_KEY", "")
    if not key:
        out["error"] = "Yandex ключ не настроен."
        return out

    resp = requests.get(
        "https://geocode-maps.yandex.ru/1.x/",
        params={"apikey": key, "format": "json", "geocode": address, "lang": "ru_RU"},
        timeout=10,
    )
    if resp.status_code != 200:
        out["error"] = f"Yandex error {resp.status_code}"
        return out

    j = resp.json()
    try:
        members = j["response"]["GeoObjectCollection"]["featureMember"]
        if not members:
            out["error"] = "Адрес не найден."
            return out
        geo = members[0]["GeoObject"]
        pos = geo["Point"]["pos"].split()
        # Yandex: pos = "lon lat" -> point_x=lon, point_y=lat (DaData ile ayni).
        out["point_x"] = pos[0]
        out["point_y"] = pos[1]

        meta = geo.get("metaDataProperty", {}).get("GeocoderMetaData", {})
        out["full_address"] = meta.get("text", "")
        # kind: "house"/"street"/"locality"/... -> bina tipi (DaData house_type gibi)
        out["building_type"] = meta.get("kind", "")

        addr = meta.get("Address", {}) or {}
        out["country_code"] = addr.get("country_code", "") or ""

        # Address.Components: [{kind, name}, ...] — ayristirilmis adres bilesenleri.
        # province iki kez gelebilir (federal okrug + область); SONuncusu asil
        # idari bolge (область), bu yuzden ustune yazilmasina izin veririz.
        comps = addr.get("Components", []) or []
        c = {}
        province_names = []
        for comp in comps:
            kind = (comp.get("kind") or "").lower()
            name = comp.get("name") or ""
            if not kind:
                continue
            if kind == "province":
                province_names.append(name)
            else:
                c[kind] = name

        # Область (administrative): son province (varsa), yoksa ilk.
        if province_names:
            out["administrative_area_name"] = province_names[-1]
        # Подрайон (sub-administrative): rayon/area.
        if c.get("area"):
            out["sub_administrative_area_name"] = c["area"]
        # Шехир.
        if c.get("locality"):
            out["city"] = c["locality"]
            if not out.get("sub_administrative_area_name"):
                out["sub_administrative_area_name"] = c["locality"]
        # Улица.
        if c.get("street"):
            out["street"] = c["street"]
        # Дом.
        if c.get("house"):
            out["home_number"] = c["house"]
    except (KeyError, IndexError):
        out["error"] = "Не удалось разобрать ответ Yandex."
    return out


def _geocode_2gis(address, out):
    """2GIS Geocoder — Rusya DISI ulkeler (Ukrayna haric: Kazakistan, Armenia,
    Azerbaijan, Belarus, Kyrgystan, Tajikistan, Uzbekistan).

    Forward geocode: adres metni -> koordinat + ayristirilmis adres. Cikti ayni
    'out' formatina cevrilir (DaData/Yandex ile birebir ayni anahtarlar), boylece
    frontend tek bir cevap sekli gorur.
    Docs: https://docs.2gis.com/api/search/geocoder/overview
    Endpoint: GET https://catalog.api.2gis.com/3.0/items/geocode
      q=<adres>, key=<anahtar>,
      fields=items.point,items.adm_div,items.address,items.full_name
    Yanit: meta.code==200, result.items[0] -> point{lat,lon}, full_name,
      adm_div[{type: country/region/city/..., name}], address.components.
    """
    import os
    import requests
    from .models import GeocodeSettings

    cfg = GeocodeSettings.current()
    key = (cfg.twogis_key if cfg else "") or os.environ.get("TWOGIS_KEY", "")
    if not key:
        out["error"] = "2GIS ключ не настроен."
        return out

    resp = requests.get(
        "https://catalog.api.2gis.com/3.0/items/geocode",
        params={
            "q": address,
            "fields": "items.point,items.adm_div,items.address,items.full_name",
            "key": key,
        },
        timeout=10,
    )
    if resp.status_code != 200:
        out["error"] = f"2GIS error {resp.status_code}"
        return out

    try:
        j = resp.json()
        meta_code = (j.get("meta") or {}).get("code")
        items = (j.get("result") or {}).get("items") or []
        if meta_code != 200 or not items:
            out["error"] = "Адрес не найден."
            return out
        it = items[0]

        # Koordinat: point{lat,lon}. (DaData/Yandex ile ayni: point_x=lon, _y=lat.)
        pt = it.get("point") or {}
        if pt.get("lon") is not None:
            out["point_x"] = str(pt.get("lon"))
        if pt.get("lat") is not None:
            out["point_y"] = str(pt.get("lat"))

        # Nesne tipi (DaData house_type / Yandex kind benzeri).
        out["building_type"] = it.get("type") or ""

        # adm_div: idari birimler [{type, name}]. type: country/region/city/
        # district/... Область/Город buradan gelir (ozel alan yok).
        _city = ""
        for d in (it.get("adm_div") or []):
            dtype = (d.get("type") or "").lower()
            name = d.get("name") or ""
            if not name:
                continue
            if dtype == "country":
                # country_code yok; ulke adini birakmiyoruz (cascade zaten dolu).
                pass
            elif dtype == "region":
                out["administrative_area_name"] = name
            elif dtype in ("city", "settlement"):
                out["city"] = name
                _city = name
                if not out.get("sub_administrative_area_name"):
                    out["sub_administrative_area_name"] = name
            elif dtype in ("district", "division"):
                out["sub_administrative_area_name"] = name

        # address.components: sokak + bina no (varsa).
        addr = it.get("address") or {}
        comps = addr.get("components") or []
        for c in comps:
            ctype = (c.get("type") or "").lower()
            if ctype == "street_number":
                if c.get("street") and not out.get("street"):
                    out["street"] = c.get("street")
                if c.get("number") and not out.get("home_number"):
                    out["home_number"] = c.get("number")

        # Полный адрес (tam adres):
        #   2GIS 'full_name'i POI/bina ADINI verir ("Астана, Promenade Expo,
        #   жилой комплекс") -> adres degil, kafa karistirir. Dogru tam adres
        #   'address_name' ("проспект Мангилик Ел, 52 блок B1"). Sehir onda yoksa
        #   onune ekleriz: "Астана, проспект Мангилик Ел, 52 блок B1".
        #   address_name yoksa sehir+sokak+no'dan kurariz; o da yoksa son care
        #   full_name. Boylece POI adi yerine gercek adres yazilir.
        _addr_name = (it.get("address_name") or "").strip()
        if _addr_name:
            if _city and not _addr_name.lower().startswith(_city.lower()):
                out["full_address"] = f"{_city}, {_addr_name}"
            else:
                out["full_address"] = _addr_name
        elif out.get("street"):
            _parts = [p for p in (_city, out.get("street"), out.get("home_number")) if p]
            out["full_address"] = ", ".join(_parts)
        else:
            out["full_address"] = it.get("full_name") or ""
    except (KeyError, IndexError, ValueError, TypeError):
        out["error"] = "Не удалось разобрать ответ 2GIS."
    return out


def _geocode_google(address, out):
    """Google Geocoding API — UKRAYNA icin (Yandex/2GIS orayi kapsamiyor).

    Sunucu tarafi cagri; anahtar GeocodeSettings.google_key (ya da env
    GOOGLE_GEOCODE_KEY). Google Cloud'da IP-kisitli oldugundan sadece sunucunun
    NAT cikis IP'sinden (20.91.202.120) calisir; lokalden test edilemez.

    Cikti ayni 'out' formatina cevrilir (DaData/Yandex/2GIS ile birebir ayni
    anahtarlar), boylece frontend tek bir cevap sekli gorur.
    Docs: https://developers.google.com/maps/documentation/geocoding
    Endpoint: GET https://maps.googleapis.com/maps/api/geocode/json
      address=<adres>, key=<anahtar>, language=ru
    Yanit: status=="OK", results[0] -> geometry.location{lat,lng},
      formatted_address, address_components[{long_name, types[]}].
    """
    import os
    import requests
    from .models import GeocodeSettings

    cfg = GeocodeSettings.current()
    key = (cfg.google_key if cfg else "") or os.environ.get("GOOGLE_GEOCODE_KEY", "")
    if not key:
        out["error"] = "Google ключ не настроен."
        return out

    resp = requests.get(
        "https://maps.googleapis.com/maps/api/geocode/json",
        params={"address": address, "key": key, "language": "ru"},
        timeout=10,
    )
    if resp.status_code != 200:
        out["error"] = f"Google error {resp.status_code}"
        return out

    try:
        j = resp.json()
        status = j.get("status")
        results = j.get("results") or []
        if status != "OK" or not results:
            # ZERO_RESULTS, REQUEST_DENIED (IP/anahtar), OVER_QUERY_LIMIT (kota)...
            _msg = j.get("error_message") or status or "Адрес не найден."
            out["error"] = f"Google: {_msg}"
            return out
        r = results[0]

        # Koordinat: geometry.location{lat,lng}. (Diger provider'larla ayni:
        # point_x=lon/lng, point_y=lat.)
        loc = ((r.get("geometry") or {}).get("location") or {})
        if loc.get("lng") is not None:
            out["point_x"] = str(loc.get("lng"))
        if loc.get("lat") is not None:
            out["point_y"] = str(loc.get("lat"))

        # Nesne tipi (ilk type). street_address / premise / route ...
        _types0 = r.get("types") or []
        out["building_type"] = _types0[0] if _types0 else ""

        # address_components: her biri {long_name, short_name, types[]}.
        # Google type -> bizim alan eslesmesi:
        #   country                         -> country_code (short_name = ISO)
        #   administrative_area_level_1     -> administrative_area_name (область)
        #   administrative_area_level_2 /
        #     sublocality / locality        -> sub_administrative_area_name, city
        #   locality                        -> city
        #   route                           -> street
        #   street_number                   -> home_number
        _city = ""
        for comp in (r.get("address_components") or []):
            ctypes = comp.get("types") or []
            long_name = comp.get("long_name") or ""
            short_name = comp.get("short_name") or ""
            if not long_name:
                continue
            if "country" in ctypes:
                out["country_code"] = short_name or long_name
            elif "administrative_area_level_1" in ctypes:
                out["administrative_area_name"] = long_name
            elif "locality" in ctypes:
                out["city"] = long_name
                _city = long_name
                if not out.get("sub_administrative_area_name"):
                    out["sub_administrative_area_name"] = long_name
            elif ("administrative_area_level_2" in ctypes
                  or "sublocality" in ctypes
                  or "sublocality_level_1" in ctypes):
                if not out.get("sub_administrative_area_name"):
                    out["sub_administrative_area_name"] = long_name
            elif "route" in ctypes:
                out["street"] = long_name
            elif "street_number" in ctypes:
                out["home_number"] = long_name

        # locality bulunamadiysa city'yi sub_administrative'den doldur.
        if not out.get("city") and out.get("sub_administrative_area_name"):
            out["city"] = out["sub_administrative_area_name"]

        # Полный адрес: Google formatted_address dogrudan kullanilabilir.
        out["full_address"] = r.get("formatted_address") or ""
        if not out["full_address"] and out.get("street"):
            _parts = [p for p in (_city, out.get("street"), out.get("home_number")) if p]
            out["full_address"] = ", ".join(_parts)
    except (KeyError, IndexError, ValueError, TypeError):
        out["error"] = "Не удалось разобрать ответ Google."
    return out


# PharmacyBase'in yazilabilir alanlari (id haric). pharmacy_detail + bulk_save kullanir.
_PHARMACY_WRITABLE = [
    "country", "area", "region", "city", "city_region", "district", "metro",
    "group_company", "subgroup_company", "pharmacy_no", "pharmacy_address",
    "pharmacy_category", "assortiment", "pharmacy_type", "promo",
    "marketing_staff", "pharmacy_response_person", "pharmacy_tel",
    "pharmacy_email", "pharmacy_activeness", "pharmacy_activation_date",
    "comments", "marketing_staff_no", "pharmacy_number_sale", "found_no",
    "full_address", "requested", "building_type", "country_code",
    "administrative_area_name", "sub_administrative_area_name", "street",
    "homenumber", "point_y", "point_x", "processed", "status", "pharmacy_id",
    "assortiment1", "pharmacy_group", "sku", "cornerNo", "entry_user",
    "pharmacist_name_1", "pharmacy_home_tel", "pharmacist_name_2",
    "pharmacy_work_tel",
]

# Modeldeki IntegerField alanlar — bos string/None -> None, aksi halde int'e cevrilir.
# (PharmacyBase: sku, cornerNo, marketing_staff_no, found_no, processed, status, pharmacy_id)
_PHARMACY_INT_FIELDS = {
    "sku", "cornerNo", "marketing_staff_no", "found_no",
    "processed", "status", "pharmacy_id",
}

# "Карточка обновлена" bildiriminde hangi alanin degistigini Rusca gostermek
# icin alan -> formdaki Rusca basligi eslemesi. Burada OLMAYAN alanlar
# (entry_user, pharmacy_address fallback, koordinatlar vb.) degisiklik
# ozetinde gosterilmez — kullanicinin gercekten elle degistirdigi alanlar
# listelenir.
_PHARMACY_FIELD_LABELS_RU = {
    "country": "Страна", "area": "Область", "region": "Регион",
    "city": "Город", "city_region": "Район города", "district": "Округ",
    "metro": "Метро", "group_company": "Группа компаний",
    "subgroup_company": "Подгруппа", "pharmacy_no": "Номер аптеки",
    "pharmacy_category": "Категория", "assortiment": "Ассортимент",
    "pharmacy_type": "Тип аптеки", "promo": "Промо",
    "marketing_staff": "Мед. представитель",
    "pharmacy_response_person": "ФИО Заведующей",
    "pharmacy_tel": "Телефон аптеки", "pharmacy_email": "Эл. адрес",
    "pharmacy_activeness": "Активность",
    "pharmacy_activation_date": "Дата активации", "comments": "Комментарии",
    "full_address": "Полный адрес", "building_type": "Тип здания",
    "pharmacist_name_1": "Фармацевт 1", "pharmacy_home_tel": "Фармацевт Моб",
    "pharmacist_name_2": "Фармацевт 2", "pharmacy_work_tel": "Фармацевт Раб",
    "sku": "SKU", "cornerNo": "Корнер номер",
}

_DOCTOR_FIELD_LABELS_RU = {
    "brand": "Бренд", "country": "Страна", "area": "Область",
    "region": "Регион", "district": "Округ", "city": "Город",
    "activeness": "Активность", "medrep": "Мед. представитель",
    "doctor_date": "Дата активации", "doctor_name": "ФИО доктора",
    "unified_specialty": "Специальность (общая)", "specialty": "Специальность",
    "position_regalia": "Должность / регалии", "category": "Категория",
    "clinic_name": "Клиника", "clinic_name1": "Клиника (текст)",
    "clinic_status": "Статус клиники", "clinic_count": "Кол-во клиник",
    "key_person": "Ключевое лицо", "doctor_tel": "Телефон",
    "doctor_email": "Эл. адрес", "clinic_tel": "Телефон клиники",
    "full_address": "Полный адрес", "building_type": "Тип здания",
}


def _changed_fields_summary(before: dict, obj, data, labels: dict):
    """Guncelleme sonrasi degisen alanlarin Rusca ozetini uretir.

    Sadece:
      - istekte GONDERILEN (data icinde olan) alanlar — kullanicinin elle
        dokundugu alanlar,
      - ve `labels` eslemesinde olan alanlar (entry_user, koordinat, fallback
        gibi alanlar dista kalir)
    karsilastirilir. before = save oncesi degerler, obj = save sonrasi nesne.

    Donus: [{"field","label","old","new"}, ...] (degismeyenler atlanir).
    """
    out = []
    for f, label in labels.items():
        if f not in data:
            continue
        old_v = before.get(f)
        new_v = getattr(obj, f, None)
        old_s = "" if old_v is None else str(old_v).strip()
        new_s = "" if new_v is None else str(new_v).strip()
        if old_s != new_s:
            out.append({
                "field": f,
                "label": label,
                "old": old_s,
                "new": new_s,
            })
    return out


def _snapshot_fields(obj, labels: dict) -> dict:
    """obj'nin labels'taki alanlarinin save oncesi degerlerini kopyala."""
    return {f: getattr(obj, f, None) for f in labels}


def _pharmacy_model(brand):
    """brand -> PharmacySolgar / PharmacyBounty."""
    from .models import PharmacySolgar, PharmacyBounty
    b = (brand or "SOLGAR").upper()
    return PharmacyBounty if "BOUNTY" in b or b == "BN" else PharmacySolgar


def _pharmacy_apply_fields(obj, data):
    for f in _PHARMACY_WRITABLE:
        if f in data:
            val = data.get(f)
            if f in _PHARMACY_INT_FIELDS:
                try:
                    val = int(val) if val not in (None, "") else None
                except (ValueError, TypeError):
                    val = None
            obj.__setattr__(f, val)
    # Adres ayrimi (Olga): pharmacy_address = МП (медреп) kendi yazdigi adres
    # (serbest, elle), full_address = Yandex geocode sonucu. Ikisi AYRI ve
    # birbirine kopyalanmaz. (Onceki "pharmacy_address bossa full_address'ten
    # doldur" fallback'i KALDIRILDI; medrep adresi bos birakirsa bos kalir.)


def _norm_dup(val) -> str:
    """Mukerrer karsilastirmasi icin normalize: trim + lower + ic bosluk sadelestir."""
    import re
    s = "" if val is None else str(val)
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s


def _pharmacy_duplicate_qs(Model, group_company, street, homenumber,
                           point_x, point_y):
    """STANDARTLASTIRILMIS adrese gore mukerrer aktif eczane kayitlarini dondur.

    Olga'nin kurali (SQL ile verdi):
        b.status = 1
        AND a.group_company = b.group_company
        AND a.street = b.street
        AND a.homenumber = b.homenumber
        AND a.point_y BETWEEN b.point_y - 0.001 AND b.point_y + 0.001
        AND a.point_x BETWEEN b.point_x - 0.001 AND b.point_x + 0.001

    (Olga 'a.main_group' yazdi; eczane tablosunda main_group kolonu yok,
    karsilastirilan iki kayit da ayni eczane tablosundan oldugu icin bunu
    'group_company = group_company' olarak yorumladik.)

    GERCEK VERI NOTU: Yandex ayni sokagi farkli kelime SIRASIYLA dondurebiliyor
    ('улица Рылеевская' vs 'Рылеевская улица'), bu yuzden Olga'nin düz
    'street = street' esitligi gercekte kacirir. Bu yuzden street'i BIREBIR
    degil, NORMALIZE ederek (kelimeleri sirala + 'улица/ул' gibi sokak-tipi
    kelimelerini yok say) karsilastiririz; group + bina no + koordinat(±0.001)
    kosullari aynen korunur. Boylece ayni adresin farkli yazimlari mukerrer
    sayilir.

    Kullanicinin yazdigi serbest 'full_address' metnine DEGIL, geocode'un
    urettigi standart adrese (street, homenumber, koordinat) bakilir. Sokak,
    bina no ya da koordinat eksikse (geocode yapilmamis) anlamli kiyas olmaz
    -> mukerrer kontrolu yapilmaz (None)."""
    import re

    _ST_TOKENS = {
        "ул", "улица", "пр", "пр-т", "проспект", "пер", "переулок",
        "б-р", "бульвар", "ш", "шоссе", "наб", "набережная", "пл",
        "площадь", "проезд", "туп", "тупик", "аллея", "кв-л", "квартал",
        "г", "город", "обл", "область", "р-н", "район", "д", "дом",
    }

    def _norm_street(txt):
        """Sokak adini kelime-sirasindan ve tip-kelimesinden bagimsiz hale
        getir: kucuk harf, nokta/virgul temizle, sokak-tipi kelimelerini at,
        kalan kelimeleri alfabetik sirala. 'улица Рылеевская' ve 'Рылеевская
        улица' ayni stringe iner."""
        t = (str(txt) if txt is not None else "").lower()
        t = t.replace(".", " ").replace(",", " ")
        t = re.sub(r"\s+", " ", t).strip()
        words = sorted(w for w in t.split(" ") if w and w not in _ST_TOKENS)
        return " ".join(words)

    def _norm_house(txt):
        """Bina no'yu yazim farklarindan bagimsiz hale getir.
        '24А строение 1' ve '24Ас1' ayni binadir ama farkli yazilir; Yandex
        kimi kaydi acik ('строение 1'), kimini kisa ('с1') dondurur. Once
        bina-ek kelimelerini TEK harfe indir (строение/стр->с, корпус/корп->к,
        дом->д, владение->вл, литера->лит, помещение->пом), sonra bosluk ve
        noktalama temizle. Boylece '24астроение1' -> '24ас1' = '24ас1'."""
        t = (str(txt) if txt is not None else "").lower()
        t = t.replace(".", " ").replace(",", " ")
        t = re.sub(r"\s+", " ", t).strip()
        # Uzun bina-ek kelimelerini kisa standart harfe indir (kelime sinirinda).
        _repl = [
            (r"\bстроение\b", "с"), (r"\bстр\b", "с"),
            (r"\bкорпус\b", "к"), (r"\bкорп\b", "к"), (r"\bкор\b", "к"),
            (r"\bдом\b", "д"),
            (r"\bвладение\b", "вл"), (r"\bвлад\b", "вл"),
            (r"\bлитера\b", "лит"), (r"\bлит\b", "лит"),
            (r"\bпомещение\b", "пом"), (r"\bпом\b", "пом"),
        ]
        for pat, rep in _repl:
            t = re.sub(pat, rep, t)
        # Tum bosluklari sil: '24 а с 1' -> '24ас1'
        return re.sub(r"\s+", "", t).strip()

    def _f(v):
        try:
            return float(str(v).replace(",", ".").strip())
        except (TypeError, ValueError):
            return None

    st = _norm_street(street)
    hn = _norm_house(homenumber)
    px, py = _f(point_x), _f(point_y)
    # Standart adres bilesenlerinden biri bile yoksa kontrol yapma.
    if not st or not hn or px is None or py is None:
        return None

    tol = 0.001
    # DB tarafinda aday kumeyi SADECE group + koordinat-var ile daralt. street
    # VE homenumber birebir tutmadigi icin (farkli yazimlar) DB'de bunlara gore
    # filtre YAPILMAZ; ikisi de Python'da NORMALIZE edilerek kiyaslanir. Aday
    # kume group_company bazinda kucuk kalir. (25->28.12.2026: eskiden
    # homenumber birebir filtreleniyordu, '24А строение 1' vs '24Ас1' gibi ayni
    # binanin farkli yazimlarini kacirip mukerrer eczane girilmesine izin
    # veriyordu — artik homenumber de normalize karsilastiriliyor.)
    qs = (
        Model.objects.using("refdb")
        .filter(status=1)
        .filter(group_company=group_company)
        .filter(point_y__isnull=False, point_x__isnull=False)
    )

    matches = []
    for row in qs.only(
        "id", "group_company", "subgroup_company", "full_address",
        "pharmacy_no", "street", "homenumber", "point_x", "point_y",
    ):
        if _norm_street(row.street) != st:
            continue
        if _norm_house(row.homenumber) != hn:
            continue
        rx, ry = _f(row.point_x), _f(row.point_y)
        if rx is None or ry is None:
            continue
        if abs(px - rx) <= tol and abs(py - ry) <= tol:
            matches.append(row)
    return matches


@api_view(["POST"])
@permission_classes([HasScreen("PHARMACY")])
def pharmacy_create_api(request):
    """Yeni eczane ekle (brand'e gore tabloya INSERT).

    Mukerrer kontrolu (sadece create) — STANDARTLASTIRILMIS adrese gore:
      Ayni sokak (street) + ayni bina no (homenumber) + koordinatlar 0.001
      derece araliginda ise mevcut bir kayitla mukerrer sayilir. Kullanicinin
      yazdigi serbest 'full_address' metnine DEGIL, geocode'un urettigi
      standart adrese bakilir (Olga: "сравнивать надо стандартизированный
      адрес"). Mukerrer bulunursa varsayilan olarak kaydi engeller ve
      {duplicate: true} doner (frontend "Да/Нет" sorar). Kullanici "Да" derse
      force=true gelir; o zaman номер аптеки (pharmacy_no) zorunludur VE ayni
      adres icin essiz olmalidir (ayni adres + ayni no ikinci kez kaydedilemez).
    """
    # Rusya/Belarus disi medrep -> sadece просмотр (read-only). API dogrudan
    # cagrilsa da korunur. (_user_is_readonly)
    if _user_is_readonly(request.user):
        return Response({"error": "Только просмотр для вашей страны."}, status=403)

    from django.utils import timezone

    data = request.data or {}
    brand = (data.get("brand") or "SOLGAR").strip()
    Model = _pharmacy_model(brand)

    # SATIR-GUVENLIGI: TM yalniz kendi kapsamindaki region'a yeni eczane ekler.
    _cr_err = _can_create_pharmacy_in_region(request.user, data)
    if _cr_err:
        return Response({"error": _cr_err}, status=403)

    force = bool(data.get("force") or data.get("force_save"))
    pharmacy_no = (data.get("pharmacy_no") or "").strip()

    dupes = _pharmacy_duplicate_qs(
        Model,
        data.get("group_company"),
        data.get("street"),
        data.get("homenumber"),
        data.get("point_x"),
        data.get("point_y"),
    )

    if dupes:
        if not force:
            # Henuz onay yok: engelle, frontend Да/Нет sorsun.
            return Response(
                {
                    "duplicate": True,
                    "pharmacy_no_required": True,
                    "message": "аптека с таким адресом уже сохранена в базе",
                    "error": "аптека с таким адресом уже сохранена в базе",
                },
                status=409,
            )
        # Да secildi: номер аптеки zorunlu.
        if not pharmacy_no:
            return Response(
                {
                    "duplicate": True,
                    "pharmacy_no_required": True,
                    "error": "Введите «Номер аптеки» — он обязателен для сохранения дубликата.",
                },
                status=400,
            )
        # Essizlik: ayni adres icin ayni номер zaten varsa engelle.
        no_norm = _norm_dup(pharmacy_no)
        for row in dupes:
            if _norm_dup(row.pharmacy_no) == no_norm:
                return Response(
                    {
                        "duplicate": True,
                        "pharmacy_no_required": True,
                        "error": "Аптека с таким адресом и номером уже существует. Укажите другой номер.",
                    },
                    status=400,
                )

    obj = Model(status=1)
    _pharmacy_apply_fields(obj, data)
    obj.entry_user = _entry_user_name(request.user)
    obj.entry_date = timezone.now()

    try:
        obj.save(using="refdb")
    except Exception as exc:
        return Response({"error": f"Ошибка сохранения: {exc}"}, status=500)

    # pharmacy_id doldur: legacy tabloda her kaydin bir pharmacy_id'si var ve
    # DUZGUN kayitlarda pharmacy_id == id (Кучин'in kayitlari boyle). Ama model
    # default'u 0 oldugu icin, kullanici/form pharmacy_id gondermezse yeni kayit
    # pharmacy_id=0 ile kaliyordu (Нечаева: id=361942 ama pharmacy_id=0).
    # Bu durumda corner/ekipman eslesmesi (_legacy_pharmacy_id ... WHERE id=%s
    # -> pharmacy_id) 0 doner ve "ID calismiyor" gorunur. Cozum: pharmacy_id
    # bos/0 ise yeni atanan PK id ile esitle (pharmacy_id = id). Kullanici
    # acikca bir pharmacy_id girdiyse ona dokunmayiz.
    try:
        if not getattr(obj, "pharmacy_id", 0):
            obj.pharmacy_id = obj.id
            obj.save(using="refdb", update_fields=["pharmacy_id"])
    except Exception:
        # pharmacy_id doldurulamazsa kayit yine de olustu; sessiz gec
        # (eslesme _legacy_pharmacy_id fallback'iyle PK'ya duser).
        pass

    return Response({"id": obj.id, "error": ""})


@api_view(["POST"])
@permission_classes([HasScreen("PHARMACY")])
def pharmacy_update_api(request):
    """Eczaneyi guncelle (brand + id)."""
    if _user_is_readonly(request.user):  # Rusya/Belarus disi medrep -> read-only
        return Response({"error": "Только просмотр для вашей страны."}, status=403)
    data = request.data or {}
    brand = (data.get("brand") or "SOLGAR").strip()
    obj_id = data.get("id")
    if not obj_id:
        return Response({"error": "id gerekli."}, status=400)

    Model = _pharmacy_model(brand)
    try:
        obj = Model.objects.using("refdb").get(id=obj_id)
    except Model.DoesNotExist:
        return Response({"error": "Аптека не найдена."}, status=404)

    # SATIR-GUVENLIGI: kullanici yalniz GORDUGU (kapsamindaki) eczaneyi
    # duzenleyebilir — medrep->kendi, TM->bolge, yonetici->hepsi. Region
    # degistirmede AYRICA yeni region de kapsamda olmali (menecer eczaneyi
    # kapsami disina tasiyip erisilemez yapmasin). _can_edit_pharmacy_obj:
    # hem mevcut eczane hem (region degisiyorsa) hedef region kontrolu.
    _edit_err = _can_edit_pharmacy_obj(request.user, obj, data)
    if _edit_err:
        return Response({"error": _edit_err}, status=403)

    # Degisiklik ozeti icin save ONCESI degerleri yakala.
    _before = _snapshot_fields(obj, _PHARMACY_FIELD_LABELS_RU)
    _pharmacy_apply_fields(obj, data)
    obj.entry_user = _entry_user_name(request.user)
    try:
        obj.save(using="refdb")
    except Exception as exc:
        return Response({"error": f"Ошибка обновления: {exc}"}, status=500)
    changes = _changed_fields_summary(
        _before, obj, data, _PHARMACY_FIELD_LABELS_RU
    )
    return Response({"id": obj.id, "error": "", "changes": changes})


@api_view(["POST"])
@permission_classes([HasScreen("PHARMACY")])
def pharmacy_delete_api(request):
    """Eczaneyi sil (soft delete status=0)."""
    if _user_is_readonly(request.user):  # Rusya/Belarus disi medrep -> read-only
        return Response({"error": "Только просмотр для вашей страны."}, status=403)
    data = request.data or {}
    brand = (data.get("brand") or "SOLGAR").strip()
    obj_id = data.get("id")
    if not obj_id:
        return Response({"error": "id gerekli."}, status=400)

    Model = _pharmacy_model(brand)
    try:
        obj = Model.objects.using("refdb").get(id=obj_id)
    except Model.DoesNotExist:
        return Response({"error": "Аптека не найдена."}, status=404)

    # SATIR-GUVENLIGI: kullanici yalniz kapsamindaki eczaneyi silebilir.
    _del_err = _can_edit_pharmacy_obj(request.user, obj, {})
    if _del_err:
        return Response({"error": _del_err}, status=403)

    obj.status = 0
    try:
        obj.save(using="refdb", update_fields=["status"])
    except Exception as exc:
        return Response({"error": f"Ошибка удаления: {exc}"}, status=500)
    return Response({"deleted": obj_id, "error": ""})


@api_view(["GET"])
@permission_classes([HasScreen("PHARMACY")])
def pharmacy_detail_api(request):
    """Tek eczanenin tum alanlari (duzenleme formu). ?brand=&id="""
    brand = (request.GET.get("brand") or "SOLGAR").strip()
    obj_id = request.GET.get("id")
    if not obj_id:
        return Response({"error": "id gerekli."}, status=400)

    Model = _pharmacy_model(brand)
    try:
        obj = Model.objects.using("refdb").get(id=obj_id)
    except Model.DoesNotExist:
        return Response({"error": "Аптека не найдена."}, status=404)

    out = {"id": obj.id, "brand": brand}
    for f in _PHARMACY_WRITABLE:
        out[f] = getattr(obj, f, "") or ""
    return Response(out)


# ====================================================================
# Pharmacy hardware / corner (оборудование)
# ====================================================================
# Bir aptek'in ekipman (corner) kayitlarini solgar_cor.corner_info'dan okur.
# Eslesme: SOLGAR icin corner_info.solgar_pharm_id = pharmacy_data_solgar.
# pharmacy_id; BOUNTY icin bounty_pharm_id = pharmacy_data_bounty.pharmacy_id.
# (Workbench'te dogrulandi: solgar_pharm_id -> pharmacy_id, PK id degil.)
#
# NOT: corner_info'da promo/podtip ADI yok (sadece boyut + status +
# approve_status + corner_id). Bu yuzden mevcut kayitlar boyut ve status ile
# gosterilir; promo/podtip bos ya da explanation'dan. Yeni EKLEME (promo+podtip
# secip 'Ekle') su an KAYDEDILMIYOR (demo+): status demo uretilir.

# Genel status (0/1) etiketleri
_CORNER_STATUS_LABELS = {0: "Неактивно", 1: "Активно"}
# approve_status (corner_info, 0-5) -> okunur etiket. corner_log logType
# akisina gore: FIRST ENTRY -> onay bekliyor, MANAGER/CHAIN/MAKET APPROVED,
# CORNER INSTALLED. Kesin eslesme legacy'de net degil; sayiyi da koruyoruz.
_APPROVE_STATUS_LABELS = {
    0: "Новый",
    1: "Одобрено (менеджер)",
    2: "Одобрено (сеть)",
    3: "Макет одобрен",
    4: "Установлено",
    5: "Завершено",
}
# Yeni EKLEME akisinda (henuz kaydetme yok) kullanilan demo hardware status.
_HW_STATUS = ["requested", "approved", "installed", "rejected"]
_HW_STATUS_LABELS = {
    "requested": "Запрошено",
    "approved": "Одобрено",
    "installed": "Установлено",
    "rejected": "Отклонено",
}


def _fmt_size(w, l, d):
    """width/length/depth -> 'WxLxD' string. Hepsi bos/0 ise ''."""
    def _n(x):
        try:
            v = int(float(x))
            return v
        except (TypeError, ValueError):
            return 0
    w, l, d = _n(w), _n(l), _n(d)
    if w == 0 and l == 0 and d == 0:
        return ""
    return f"{w}x{l}x{d}"


def _demo_status_for(pharmacy_id, promo, subtype):
    """Yeni EKLEME akisi icin (henuz kaydetme yok) demo status uretir.
    Ayni (aptek, promo, podtip) hep ayni status'u gosterir. Kaydetme eklenince
    bu, corner_info'ya INSERT + geri okuma ile degistirilir.

    NOT: Frontend artik yeni satirlarda status GOSTERMIYOR (kaydetme yok), bu
    yuzden pratikte cagrilmaz. Yine de deterministik: Python hash() surec basina
    degisir, onun yerine md5 kullan (ayni girdi hep ayni cikti)."""
    import hashlib
    key = f"{int(pharmacy_id or 0)}|{(promo or '').strip()}|{(subtype or '').strip()}"
    seed = int(hashlib.md5(key.encode("utf-8")).hexdigest()[:8], 16)
    gen_status = seed % 2                       # 0/1
    hw = _HW_STATUS[seed % len(_HW_STATUS)]
    return {
        "status": gen_status,
        "status_label": _CORNER_STATUS_LABELS.get(gen_status, str(gen_status)),
        "hardware_status": hw,
        "hardware_status_label": _HW_STATUS_LABELS.get(hw, hw),
    }


def _legacy_pharmacy_id(pharmacy_id, brand):
    """Platform PK id -> legacy pharmacy_id (pharmacy_data_*.pharmacy_id).
    Frontend 'id' olarak PK gonderir; corner_info ve yeni tablo legacy ID ister.
    Eslesme yoksa parametreyi dogrudan legacy kabul eder."""
    b = (brand or "SOLGAR").upper()
    is_bounty = ("BOUNTY" in b or b == "BN")
    data_table = "pharmacy_data_bounty" if is_bounty else "pharmacy_data_solgar"
    from django.db import connections
    try:
        with connections["refdb"].cursor() as cur:
            cur.execute(
                f"SELECT pharmacy_id FROM solgar_tst.{data_table} WHERE id = %s LIMIT 1",
                [pharmacy_id],
            )
            r = cur.fetchone()
            if r and r[0]:
                return int(r[0])
    except Exception:
        pass
    try:
        return int(pharmacy_id)
    except (TypeError, ValueError):
        return None


def _user_can_access_pharmacy(user, legacy_pid, brand) -> bool:
    """Bu kullanici bu aptek'e (legacy_pid) Оборудование yazabilir mi?

    SATIR-GUVENLIGI: Оборудование herkese (PHARMACY ekrani olan) acildiginda,
    kullanici yalniz GORDUGU aptek'e islem yapabilmeli. Tabloda uygulanan AYNI
    kurallar burada yazma (ekle/duzenle/sil) icin de zorunlu — UI gizlese bile
    API dogrudan cagrilabilir. Kurallar:
      - is_staff / superuser / PHARM_MGR (menecer) -> hepsi (True).
      - medrep (saf saha) -> yalniz kendi marketing_staff'indaki aptek.
      - territory_manager -> yalniz kendi region kapsamindaki aptek.
      - ulke kisiti (coklu) -> aptek'in country'si kullanicinin izinli
        ulkelerinde olmali.
    Aptek bulunamazsa guvenli taraf: False. Hata olursa guvenli taraf: False.
    """
    if legacy_pid is None:
        return False
    # Yonetici / menecer -> tam erisim (tabloyla ayni: _is_row_restricted False).
    staff = (getattr(user, "is_superuser", False) or getattr(user, "is_staff", False))
    is_tm = _tm_is_territory_manager(user)
    restricted = _is_row_restricted(user, "PHARM_MGR")
    if staff or (not restricted and not is_tm):
        # staff ya da menecer (PHARM_MGR) -> hepsi. (medrep/TM degilse ve
        # kisitli degilse de hepsi: zaten genis yetkili.)
        # NOT: country kisiti staff'a uygulanmaz; menecer icin asagida bakilir.
        if staff:
            return True

    # Aptek satirini oku (marketing_staff / region / country).
    b = (brand or "SOLGAR").upper()
    is_bounty = ("BOUNTY" in b or b == "BN")
    data_table = "pharmacy_data_bounty" if is_bounty else "pharmacy_data_solgar"
    from django.db import connections
    ms = reg = ctry = ""
    try:
        with connections["refdb"].cursor() as cur:
            cur.execute(
                f"SELECT marketing_staff, region, country FROM solgar_tst.{data_table} "
                f"WHERE pharmacy_id = %s AND status = 1 LIMIT 1",
                [legacy_pid],
            )
            r = cur.fetchone()
            if not r:
                return False
            ms = (r[0] or "").strip()
            reg = (r[1] or "").strip()
            ctry = (r[2] or "").strip()
    except Exception:
        return False

    # Ulke kisiti (herkese uygulanir, staff haric -> staff yukarida dondu).
    _cmode, _ccountries = _user_country_filter(user)
    if _cmode == "only" and ctry not in set(_ccountries):
        return False
    if _cmode == "except" and ctry in set(_ccountries):
        return False

    # Territory manager -> aptek region'u kapsamda mi?
    if is_tm:
        scope = _tm_scope_regions(user)   # None=sinirsiz, set=kapsam
        if scope is not None and reg not in scope:
            return False
        return True

    # Saf medrep -> aptek'in marketing_staff'i kullanicinin adiyla eslesmeli.
    if restricted:
        try:
            myname = _medrep_name_from_email(getattr(user, "email", "") or "")
        except Exception:
            myname = ""
        if not myname or ms != myname:
            return False
        return True

    # Buraya kalan: menecer (PHARM_MGR, is_staff=False) -> ulke kisiti gecti,
    # satir kisiti yok -> erisebilir.
    return True


def _can_edit_pharmacy_obj(user, obj, data):
    """Kullanici bu eczane KAYDINI (obj) duzenleyebilir mi? Yetki varsa ""
    (bos) doner; yoksa RUSCA hata metni doner (cagiran 403 ile yanitlar).

    Kurallar (satir-guvenligi, tabloyla ayni):
      - is_staff / superuser / menecer (PHARM_MGR) -> tam yetki.
      - medrep (saf saha) -> yalniz kendi marketing_staff'indaki eczane.
      - territory_manager -> yalniz kendi region kapsamindaki eczane; AYRICA
        region degistiriliyorsa HEDEF region de kapsamda olmali (eczaneyi
        kapsami disina tasiyip erisilemez yapmasin).
      - ulke kisiti (coklu) -> eczane country'si kullanicinin izninde olmali.
    obj zaten yuklenmis (ekstra sorgu yok); 'data' istekteki yeni degerler."""
    staff = (getattr(user, "is_superuser", False) or getattr(user, "is_staff", False))
    if staff:
        return ""

    cur_region = (getattr(obj, "region", "") or "").strip()
    cur_ms = (getattr(obj, "marketing_staff", "") or "").strip()
    cur_country = (getattr(obj, "country", "") or "").strip()

    # Ulke kisiti.
    _cmode, _ccountries = _user_country_filter(user)
    if _cmode == "only" and cur_country not in set(_ccountries):
        return "Нет доступа к аптекам этой страны."
    if _cmode == "except" and cur_country in set(_ccountries):
        return "Нет доступа к аптекам этой страны."

    # Territory manager VEYA kapsami (allowed_regions/districts) TANIMLI
    # regional_manager -> yalniz kendi region kapsamindaki eczane; AYRICA region
    # degistiriliyorsa HEDEF region de kapsamda olmali. (Olga: TM + RM Регион/
    # Город duzenleyebilsin, ama sadece kendi bolgesinde. RM is_tm=False oldugu
    # icin eskiden bu bloga DUSMUYOR, satir kisitsiz menecer gibi sayiliyordu.)
    # Kapsami BOS olan menecer/IT buraya DUSMEZ -> asagida sinirsiz kalir; is_tm
    # olan (kapsami bos olsa bile) eski guvenli davranisla reddedilir.
    _scope = _tm_scope_regions(user)   # None=sinirsiz(staff), set=kapsam
    if _tm_is_territory_manager(user) or (_scope is not None and len(_scope) > 0):
        scope = _scope
        if scope is not None:
            if cur_region not in scope:
                return "Эта аптека вне вашей территории."
            # region degistiriliyorsa hedef de kapsamda olmali
            if "region" in (data or {}):
                new_region = (str(data.get("region")) or "").strip()
                if new_region and new_region not in scope:
                    return "Нельзя перенести аптеку в регион вне вашей территории."
        return ""

    # Saf medrep -> kendi marketing_staff'i.
    if _is_row_restricted(user, "PHARM_MGR"):
        try:
            myname = _medrep_name_from_email(getattr(user, "email", "") or "")
        except Exception:
            myname = ""
        if not myname or cur_ms != myname:
            return "Нет доступа к этой аптеке."
        return ""

    # Menecer (PHARM_MGR, is_staff=False): ulke kisiti gecti, satir kisiti yok.
    return ""


def _can_create_pharmacy_in_region(user, data):
    """Kullanici YENI eczaneyi bu region'da olusturabilir mi? Yetki varsa ""
    doner; yoksa RUSCA hata. TM yalniz kendi kapsamindaki region'a yeni eczane
    ekleyebilir; staff/menecer/medrep icin region kisiti yok (medrep'in yeni
    eczanesi zaten kendi adiyla kaydedilir). Ulke kisiti herkese uygulanir."""
    if getattr(user, "is_superuser", False) or getattr(user, "is_staff", False):
        return ""
    # Ulke kisiti.
    new_country = (str((data or {}).get("country")) or "").strip()
    _cmode, _ccountries = _user_country_filter(user)
    if _cmode == "only" and new_country and new_country not in set(_ccountries):
        return "Нет доступа к аптекам этой страны."
    if _cmode == "except" and new_country in set(_ccountries):
        return "Нет доступа к аптекам этой страны."
    # TM VEYA kapsami TANIMLI RM -> yeni eczane region'u kapsamda olmali.
    # (_can_edit_pharmacy_obj ile ayni mantik: kapsami bos menecer/IT sinirsiz.)
    _scope = _tm_scope_regions(user)
    if _tm_is_territory_manager(user) or (_scope is not None and len(_scope) > 0):
        scope = _scope
        if scope is not None:
            new_region = (str((data or {}).get("region")) or "").strip()
            if new_region and new_region not in scope:
                return "Нельзя создать аптеку в регионе вне вашей территории."
    return ""


def _pharmacy_address_by_legacy(legacy_pid, brand):
    """legacy pharmacy_id -> aptek'in tam adresi (Оборудование tablosunda
    gosterilsin diye). full_address (Yandex geocode) oncelikli; bos ise
    pharmacy_address (medrep elle yazdigi) fallback. Hicbiri yoksa ''."""
    if legacy_pid is None:
        return ""
    b = (brand or "SOLGAR").upper()
    is_bounty = ("BOUNTY" in b or b == "BN")
    data_table = "pharmacy_data_bounty" if is_bounty else "pharmacy_data_solgar"
    from django.db import connections
    try:
        with connections["refdb"].cursor() as cur:
            cur.execute(
                f"SELECT full_address, pharmacy_address FROM solgar_tst.{data_table} "
                f"WHERE pharmacy_id = %s LIMIT 1",
                [legacy_pid],
            )
            r = cur.fetchone()
            if r:
                full = (r[0] or "").strip()
                pharm = (r[1] or "").strip()
                return full or pharm
    except Exception:
        pass
    return ""


def _equip_brand_code(brand_full) -> str:
    """Equipment brand'i (SOLGAR/BOUNTY) -> legacy sinif kodu (SL/BN).
    prm_pos_classification ve image_classification 'SL'/'BN' kullanir."""
    b = (brand_full or "SOLGAR").strip().upper()
    return "BN" if ("BOUNTY" in b or b == "BN") else "SL"


def _equip_brand_from_request(request) -> str:
    """Оборудование akisinda brand (SOLGAR/BOUNTY) belirle.

    ONCELIK: frontend'in gonderdigi brand (аптек kartinin BRAND kolonu — SL/BN
    ya da SOLGAR/BOUNTY, GET query ya da POST). Boylece имидж/промо/подтип APTEGIN
    markasindan gelir (kullanicinin e-postasindan DEGIL): @solgarvitamin.ru bir
    kullanici BN bir aptege islem yaparsa Bounty имидж/промо'su gorur.

    GUVENLIK: brand'e dayali satir yazimi _user_can_access_pharmacy(user,
    legacy_pid, brand) ile korunur — kullanici o brand+аптек'e erisemiyorsa
    islem reddedilir, yani brand degistirerek baskasinin aptegine yazamaz.
    Bu yuzden listeleme ucларинda (meta/subtypes) brand'e guvenmek emniyetli.

    Gecerli brand gelmezse e-posta alan adina duser (eski davranis)."""
    raw = ""
    # brand su kaynaklarin sirasiyla aranir: GET query -> JSON/form body
    # (request.data, DRF) -> POST form. Frontend POST uclarinda brand'i JSON
    # BODY'de gonderir (ornek: promo/clear {id, brand}); bu request.POST'ta
    # DEGIL request.data'dadir. Onceden sadece GET+POST okunuyordu, bu yuzden
    # JSON body'deki brand KACIRILIYOR ve SOLGAR'a dusuluyordu -> BOUNTY aptek
    # Solgar modelinde aranip 'Аптека не найдена' donuyordu (Olga sikayeti).
    try:
        raw = (request.GET.get("brand") or "").strip()
        if not raw:
            try:
                _d = getattr(request, "data", None)
                if isinstance(_d, dict):
                    raw = (_d.get("brand") or "").strip()
            except Exception:
                pass
        if not raw and request.method == "POST":
            raw = (request.POST.get("brand") or "").strip()
    except Exception:
        raw = ""
    u = raw.upper()
    if u in ("SL", "SOLGAR") or "SOLGAR" in u:
        return "SOLGAR"
    if u in ("BN", "BOUNTY", "NB") or "BOUNTY" in u:
        return "BOUNTY"
    from .equipment_catalog import brand_from_email
    return brand_from_email(getattr(request.user, "email", "") or "")


def _norm_match(s) -> str:
    """Eslesme icin normalize: strip + lower + ic bosluklari tek bosluga indir +
    tire etrafindaki bosluklari kaldir. image_classification.descr_image ile
    equipment imidzh adlari arasinda bosluk farklari var; ozellikle tire
    etrafinda ('Омега-комплекс' vs 'Омега- комплекс', 'Эстер-С' vs 'Эстер- С')."""
    import re as _re
    v = _re.sub(r"\s+", " ", (s or "").strip()).lower()
    v = _re.sub(r"\s*-\s*", "-", v)  # tire etrafi bosluk -> bitisik
    return v


def _lookup_equip_id(promo, subtype, size, brand_code):
    """prm_pos_classification.id'yi bul (equip_id). ESLESME ANAHTARI: medrep=подтип.

    NOT (21.12.2026 duzeltme — Olga: 'equip_id null'): Eskiden eslesme
    marketing=promo AND medrep=подтип idi. Ama kaydedilen promo COGUL/BUYUK
    ('СТОЙКИ','КОВРИК','КОРНЕР') gelirken prm_pos_classification.marketing TEKIL
    ('Стойка','Корнер') ya da farkli ('Брендированный коврик') -> normalize
    sonrasi bile eslesmiyor ('стойки' != 'стойка') -> hicbir satir -> equip_id
    NULL. Oysa medrep (подтип, ornek 'Стойка закрытая широкая серая') AYNI marka
    icinde BENZERSIZ ve kaydedilen subtype ile BIREBIR tutuyor (dogrulandi: ayni
    marka icinde tekrarlayan medrep=0). Bu yuzden artik promo/marketing ESLESME
    SARTI DEGIL; подтип (medrep) tek dogru satiri verir. размер (dimensions)
    yalnizca ayni подтип birden cok satirda olursa ayirt etmek icin kullanilir.
    Normalize (TRIM+bosluk+tire+lower) eslesme. Bulunamazsa None (cagiran NULL
    yazar + loglar)."""
    from django.db import connections
    try:
        with connections["refdb"].cursor() as cur:
            cur.execute(
                "SELECT id, marketing, medrep, dimensions "
                "FROM solgar_prm.prm_pos_classification "
                "WHERE UPPER(TRIM(brand)) = %s",
                [brand_code],
            )
            ns, nz = _norm_match(subtype), _norm_match(size)
            # medrep=подтип eslesen satirlar; размер tutan varsa ONCE o (ayni
            # подтип birden cok размер'li olursa dogru olani sec), yoksa ilk подтип.
            cand_sub = None       # sadece подтип eslesti
            cand_sub_dim = None   # подтип + размер eslesti
            for rid, mk, md, dm in cur.fetchall():
                if _norm_match(md) == ns:
                    if cand_sub is None:
                        cand_sub = rid
                    if nz and _norm_match(dm) == nz:
                        cand_sub_dim = rid
                        break
            return cand_sub_dim or cand_sub
    except Exception:
        return None


def _pos_class_norm(s) -> str:
    """POS-class eslesmesi icin normalize: upper + bosluk sadelestir + sondaki
    cogul/tekil sesliyi at. prm_pos_classification.class (ornek 'Стойка') ile
    intern_pharmacy_equipment.promo (ornek 'СТОЙКИ') arasindaki fark SADECE
    buyuk/kucuk harf ve tekil/cogul son harf (Стойка/СТОЙКИ, и vs а). Son
    sesliyi ('а','ы','и','я','о','е') atip upper'lamak ikisini de ayni koke
    indirir: 'СТОЙК'. Digerleri (КОРНЕР, ПЛАКАТ, ...) zaten upper ile birebir;
    onlarda son harf sessiz oldugu icin atilmaz (regex sadece sondaki sesliyi
    siler). Kelimeler cok ayri oldugu icin kok-cakismasi olmaz."""
    import re as _re
    v = _re.sub(r"\s+", " ", (s or "").strip()).upper()
    # tek kelimelik class'larda sondaki sesliyi at (СТОЙКА/СТОЙКИ -> СТОЙК).
    # Birden cok kelimeliler (АНТИКРАЖНЫЕ ВОРОТА) oldugu gibi kalir — zaten upper
    # ile birebir eslesir.
    if " " not in v:
        v = _re.sub(r"[АЫИЯОЕ]$", "", v)
    return v


def _pharmacy_pk_ids_by_pos_class(brand_full, classes):
    """Secilen POS-class'lardan (prm_pos_classification.class, orn ['Стойка',
    'Корнер']) HERHANGI BIRINE sahip ekipmani olan aptekalarin, aktif
    pharmacy_data_* tablosundaki PK id kumesini dondur (OR mantigi).

    Zincir: classes -> intern_pharmacy_equipment.promo (normalize eslesme,
    _pos_class_norm) -> o ekipman kayitlarinin pharmacy_id (legacy) -> secili
    brand'in pharmacy_data_* tablosunda status=1 satirlarin PK id'si
    (pharmacy_id -> id). Sadece YENI platform ekipmani (intern_pharmacy_
    equipment) kapsanir; eski solgar_cor.corner_info class tutmaz, disaridadir.

    Donen: set[int] (bos olabilir -> hicbir eslesen apteka). Cagiran taraf
    bunu service.query(id_in=...) olarak gecer.
    """
    from .models import PharmacyEquipment
    from .repositories import PharmacyRepository

    wanted = {_pos_class_norm(c) for c in (classes or []) if (c or "").strip()}
    if not wanted:
        return set()

    brand_code = _equip_brand_code(brand_full)  # SL / BN
    # Ekipman tablosundaki brand degeri 'SOLGAR'/'BOUNTY' (model default). SL->
    # SOLGAR/OBF, BN->BOUNTY. _equip_brand_code zaten SL/BN veriyor; ekipman
    # brand'ini de ayni mantikla eslestir.
    eq_qs = PharmacyEquipment.objects.all()
    if brand_code == "BN":
        eq_qs = eq_qs.filter(brand__iexact="BOUNTY") | eq_qs.filter(brand__iexact="BN")
    else:
        # SL: SOLGAR / OBF / SL (Bounty olmayan hepsi)
        eq_qs = eq_qs.exclude(brand__iexact="BOUNTY").exclude(brand__iexact="BN")

    # Secilen class'lara (normalize) uyan ekipman kayitlarinin legacy pharmacy_id'si
    legacy_ids = set()
    for pid, promo in eq_qs.values_list("pharmacy_id", "promo"):
        if _pos_class_norm(promo) in wanted:
            if pid:
                legacy_ids.add(pid)
    if not legacy_ids:
        return set()

    # legacy pharmacy_id -> pharmacy_data_* PK id (secili brand, status=1)
    model = PharmacyRepository()._model_for(brand_full)
    pk_ids = set(
        model.objects.filter(status=1, pharmacy_id__in=list(legacy_ids))
        .values_list("id", flat=True)
    )
    return pk_ids


# PROMO sutununda 'UPDATED' etiketi: bir eczaneye YENI platformdan (оборудование
# / PharmacyEquipment) giris yapildiysa, o eczanenin eski PROMO degeri
# (стойка/баннер/...) yerine 'UPDATED' gosterilir ve filtrede ayri bir secenek
# olur. Isaretin kaynagi: o eczane icin EN AZ 1 PharmacyEquipment kaydi olmasi.
PROMO_UPDATED_LABEL = "UPDATED"


def _equipment_legacy_ids(brand_full) -> set:
    """Secili brand'te EN AZ 1 PharmacyEquipment (оборудование) kaydi olan
    eczanelerin legacy pharmacy_id kumesi. PROMO='UPDATED' isareti bununla
    belirlenir. Class filtresi YOK (herhangi bir ekipman yeter).
    Hata olursa bos kume (isaret gosterilmez, satirlar bozulmaz)."""
    from .models import PharmacyEquipment
    try:
        brand_code = _equip_brand_code(brand_full)  # SL / BN
        eq_qs = PharmacyEquipment.objects.all()
        if brand_code == "BN":
            eq_qs = (eq_qs.filter(brand__iexact="BOUNTY")
                     | eq_qs.filter(brand__iexact="BN"))
        else:
            eq_qs = (eq_qs.exclude(brand__iexact="BOUNTY")
                     .exclude(brand__iexact="BN"))
        return {pid for pid in eq_qs.values_list("pharmacy_id", flat=True) if pid}
    except Exception:
        return set()


def _promo_cleared_legacy_ids(brand_full) -> set:
    """Eski promo'su 'Удалить старое промо' ile elle temizlenmis eczanelerin
    legacy pharmacy_id kumesi (secili brand). Bu kumedeki aptek -> tabloda
    PROMO 'UPDATED' gosterilir (ekipman olmasa bile; promo DB'de bos).
    Hata olursa bos kume (isaret gosterilmez, satirlar bozulmaz)."""
    from .models import PharmacyPromoCleared
    try:
        brand_code = _equip_brand_code(brand_full)  # SL / BN
        qs = PharmacyPromoCleared.objects.all()
        if brand_code == "BN":
            qs = (qs.filter(brand__iexact="BOUNTY") | qs.filter(brand__iexact="BN"))
        else:
            qs = (qs.exclude(brand__iexact="BOUNTY").exclude(brand__iexact="BN"))
        return {pid for pid in qs.values_list("pharmacy_id", flat=True) if pid}
    except Exception:
        return set()


def _lookup_image_id(imidzh, brand_code):
    """image_classification.id'yi bul: descr_image=имидж adi, brand=SL/BN.
    Normalize eslesme. imidzh bos ya da bulunamazsa None."""
    if not (imidzh or "").strip():
        return None
    from django.db import connections
    try:
        with connections["refdb"].cursor() as cur:
            cur.execute(
                "SELECT id, descr_image FROM solgar_cor.image_classification "
                "WHERE UPPER(TRIM(brand)) = %s",
                [brand_code],
            )
            ni = _norm_match(imidzh)
            for rid, descr in cur.fetchall():
                if _norm_match(descr) == ni:
                    return rid
            return None
    except Exception:
        return None


def _country_by_legacy(legacy_pid, brand_full):
    """legacy pharmacy_id -> aptek ulkesi (corner_history.country icin)."""
    if legacy_pid is None:
        return ""
    b = (brand_full or "SOLGAR").upper()
    is_bounty = ("BOUNTY" in b or b == "BN")
    data_table = "pharmacy_data_bounty" if is_bounty else "pharmacy_data_solgar"
    from django.db import connections
    try:
        with connections["refdb"].cursor() as cur:
            cur.execute(
                f"SELECT country FROM solgar_tst.{data_table} "
                f"WHERE pharmacy_id = %s LIMIT 1",
                [legacy_pid],
            )
            r = cur.fetchone()
            if r and r[0]:
                return str(r[0]).strip()
    except Exception:
        pass
    return ""


def _write_corner_history(eq, legacy_pid, brand_full, entry_user):
    """Bir ekipman kaydini solgar_cor.corner_history'ye yazar.

    - status=0 (bekliyor; lifecycle gelince ilerleyecek)
    - brand: SL/BN (legacy ile tutarli)
    - pos_id: YENI uretilir (MAX(pos_id)+1) — ekipmanin kalici kimligi; ileride
      ayni ekipmanin перемещение/смена имиджа kayitlari ayni pos_id'yi kullanir.
    - equip_id/image_id: siniflandirma tablolarindan lookup; bulunamazsa NULL+log.
    - approv_status/approv_person: bos (lifecycle yok).

    Hata olursa SESSIZ loglar ve False doner — ekipman kaydi bozulmaz.
    """
    import logging as _logging
    from django.db import connections
    from .equipment_catalog import split_imidzh
    log = _logging.getLogger("sales.corner_history")
    try:
        brand_code = _equip_brand_code(brand_full)
        equip_id = _lookup_equip_id(eq.promo, eq.subtype, eq.size, brand_code)
        country = _country_by_legacy(legacy_pid, brand_full)
        if equip_id is None:
            log.warning(
                "corner_history: equip_id bulunamadi promo=%r podtip=%r razmer=%r brand=%s",
                eq.promo, eq.subtype, eq.size, brand_code)

        # Olga modeli (TEK satir): 1 veya 2 имидж, her biri KENDI sutununda.
        #   1. имидж -> image_id  + out_in   (yerlesim: улица=1 / помещение=2)
        #   2. имидж -> image2_id + out_in2
        # Imidж yoksa image_id=NULL. 2. имидж yoksa image2_id/out_in2=NULL.
        # Yerlesim degerleri PharmacyEquipment.out_in / out_in2'de tutulur
        # (frontend sirayla gonderir, имидж adiyla ayni sira).
        names = split_imidzh(eq.imidzh)
        image_id = _lookup_image_id(names[0], brand_code) if len(names) > 0 else None
        image2_id = _lookup_image_id(names[1], brand_code) if len(names) > 1 else None
        if len(names) > 0 and image_id is None:
            log.warning("corner_history: image_id bulunamadi imidzh=%r brand=%s",
                        names[0], brand_code)
        if len(names) > 1 and image2_id is None:
            log.warning("corner_history: image2_id bulunamadi imidzh=%r brand=%s",
                        names[1], brand_code)
        # Yerlesim: имидж varsa ilgili out_in, yoksa NULL.
        out_in = (eq.out_in or None) if len(names) > 0 else None
        out_in2 = (eq.out_in2 or None) if len(names) > 1 else None

        with connections["refdb"].cursor() as cur:
            # pos_id: ekipmanin kalici kimligi. Ilk установка -> yeni uret.
            cur.execute("SELECT COALESCE(MAX(pos_id), 0) + 1 "
                        "FROM solgar_cor.corner_history")
            pos_id = (cur.fetchone() or [1])[0] or 1
            cur.execute(
                "INSERT INTO solgar_cor.corner_history "
                "(status, country, brand, pos_id, equip_id, "
                " image_id, out_in, image2_id, out_in2, "
                " activation_date, pharm_id, entry_user, approv_status, approv_person) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,NOW(),%s,%s,%s,%s)",
                [0, country[:20], brand_code, pos_id, equip_id,
                 image_id, out_in, image2_id, out_in2,
                 legacy_pid, (entry_user or "")[:255], None, None],
            )
        # refdb autocommit'e guvenme: INSERT'i acikca commit et (aksi halde
        # connection kapaninca geri alinabilir, satir hic yazilmamis gorunur).
        try:
            connections["refdb"].commit()
        except Exception:
            pass
        return True
    except Exception as exc:
        log.warning("corner_history yazilamadi (eq_id=%s): %s", getattr(eq, "id", "?"), exc)
        return False


def _equipment_photo_list(eq):
    """Bir PharmacyEquipment'in fotograf url listesi (SAS link'li)."""
    from sales import blob_storage as _blob
    out = []
    for ph in eq.photos.all():
        url = ""
        try:
            if _blob.blob_configured():
                url = _blob.get_sas_url(ph.blob_name, minutes=120)
        except Exception:
            url = ""
        out.append({"id": ph.id, "url": url, "name": ph.original_name})
    return out


def _fetch_corner_rows(pharmacy_id, brand):
    """Bir aptek'in ekipman kayitlari: eski solgar_cor.corner_info (salt-okunur)
    + platformun kendi PharmacyEquipment tablosu (silinebilir). Birlikte doner.
    Her satirda 'source': 'legacy' (corner_info) ya da 'new' (bizim tablo).
    """
    b = (brand or "SOLGAR").upper()
    is_bounty = ("BOUNTY" in b or b == "BN")
    pharm_col = "bounty_pharm_id" if is_bounty else "solgar_pharm_id"

    legacy_pid = _legacy_pharmacy_id(pharmacy_id, brand)
    if legacy_pid is None:
        return []

    from django.db import connections

    rows = []

    # 1) YENI kayitlar (bizim tablo) — en uste, silinebilir, fotolu.
    from .models import PharmacyEquipment
    brand_key = "BOUNTY" if is_bounty else "SOLGAR"
    for eq in (PharmacyEquipment.objects
               .filter(pharmacy_id=legacy_pid, brand=brand_key)
               .prefetch_related("photos").order_by("-created_at")):
        st = int(eq.status or 0)
        rows.append({
            "id": eq.id,
            "source": "new",            # silinebilir
            "apteka_id": legacy_pid,
            "pharmacy_id": legacy_pid,  # legacy pharmacy_id (tabloda ayri sutun)
            "promo": eq.promo or "",
            "subtype": eq.subtype or "",
            "size": eq.size or "",
            "imidzh": eq.imidzh or "",
            "out_in": eq.out_in or "",      # 1. имидж yerlesimi (улица=1/помещение=2)
            "out_in2": eq.out_in2 or "",    # 2. имидж yerlesimi
            "photos": _equipment_photo_list(eq),
            "status": st,
            "status_label": _CORNER_STATUS_LABELS.get(st, str(st)),
            # yeni kayitta approve_status yok -> bos.
            "hardware_status": "",
            "hardware_status_label": "",
        })

    # 2) ESKI corner_info (salt-okunur).
    sql = (
        f"SELECT id, width, length, depth, status, approve_status, "
        f"explanation, corner_id "
        f"FROM solgar_cor.corner_info "
        f"WHERE {pharm_col} = %s "
        f"ORDER BY id DESC"
    )
    with connections["refdb"].cursor() as cur:
        cur.execute(sql, [legacy_pid])
        for cid, w, l, d, st, appr, expl, corner_id in cur.fetchall():
            try:
                st = int(st or 0)
            except (TypeError, ValueError):
                st = 0
            try:
                appr = int(appr or 0)
            except (TypeError, ValueError):
                appr = 0
            rows.append({
                "id": cid,
                "source": "legacy",     # salt-okunur
                "apteka_id": legacy_pid,
                "pharmacy_id": legacy_pid,  # legacy pharmacy_id (tabloda ayri sutun)
                "promo": "",
                "subtype": (str(expl).strip() if expl else ""),
                "size": _fmt_size(w, l, d),
                "photos": [],
                "status": st,
                "status_label": _CORNER_STATUS_LABELS.get(st, str(st)),
                "hardware_status": str(appr),
                "hardware_status_label": _APPROVE_STATUS_LABELS.get(appr, str(appr)),
            })
    return rows


@api_view(["GET"])
@permission_classes([HasScreen("PHARMACY")])  # Оборудование: PHARMACY ekrani olan herkes (satir-guvenligi yazma uclarinda zorunlu)
def pharmacy_corner_log_api(request):
    """Bir aptek'in promo kayitlari + status'lari. ?brand=&id=[&promo=&subtype=]

    Iki kullanim:
    1) ?brand=&id=  -> aptek'in MEVCUT promo satirlarini dondurur (ilk acilis).
       Donen: {pharmacy_id, rows:[{promo, subtype, status, status_label,
               hardware_status, hardware_status_label}], demo}
    2) ?brand=&id=&promo=X&subtype=Y  -> sadece o promo+podtip kombinasyonunun
       status'unu dondurur ('Ekle' aninda frontend bunu cagirir).
       Donen: {promo, subtype, status, status_label, hardware_status,
               hardware_status_label, demo}
    """
    brand = (request.GET.get("brand") or "SOLGAR").strip()
    obj_id = request.GET.get("id")
    promo = (request.GET.get("promo") or "").strip()
    subtype = (request.GET.get("subtype") or "").strip()
    try:
        # 2) Tek kombinasyon: 'Ekle' aninda status dondur. Bu status HENUZ
        #    demo (kaydetme yok) -> demo:True. YENI kayitta (id yok) da calisir.
        if promo:
            st = _demo_status_for(obj_id or 0, promo, subtype)
            return Response({
                "promo": promo, "subtype": subtype, **st, "demo": True,
            })
        # 1) Ilk acilis. id yoksa (yeni kayit) BOS liste. Varsa corner_info'dan
        #    GERCEK satirlar -> demo:False (okuma gercek; sadece ekleme demo).
        if not obj_id:
            return Response({"pharmacy_id": None, "rows": [], "demo": False})
        rows = _fetch_corner_rows(obj_id, brand)
        # GERCEK (legacy) pharmacy_id — ekipman satiri olmasa bile dolu gelsin.
        # Yonetici her apteka'da ID gormek istiyor; satirlardaki apteka_id
        # bos olabilir (hic ekipman yoksa), bu yuzden ust seviyede de legacy
        # id'yi dondururuz. _legacy_pharmacy_id: platform PK -> pharmacy_id.
        legacy_pid = None
        try:
            legacy_pid = _legacy_pharmacy_id(obj_id, brand)
        except Exception:
            legacy_pid = None
    except Exception as exc:
        import logging as _logging
        return _upload_error_response(
            _logging.getLogger("sales.pharmacy_corner"), exc,
            "Не удалось загрузить данные оборудования.",
            context=f"corner_info id={obj_id} brand={brand}",
        )
    # Ust seviye pharmacy_id artik GERCEK legacy id (eski: platform PK idi).
    # legacy cozulmezse guvenli taraf: platform PK'ya don.
    if legacy_pid is not None:
        resolved_pid = int(legacy_pid)
    else:
        resolved_pid = int(obj_id) if str(obj_id).isdigit() else obj_id
    # Оборудование tablosunda yonetici ID + tam adres gormek istiyor (Olga/Victoria).
    address = ""
    try:
        address = _pharmacy_address_by_legacy(resolved_pid, brand)
    except Exception:
        address = ""

    # 'Удалить старое промо' butonu icin: aptegin ESKI promo'su dolu mu ve zaten
    # temizlenmis mi. Frontend butonu yalniz (old_promo dolu VE temizlenmemis)
    # iken gosterir. Hata olursa buton gizlenir (guvenli taraf).
    old_promo = ""
    promo_cleared = False
    try:
        _pm = _pharmacy_model(brand)
        _row = (_pm.objects.using("refdb")
                .filter(pharmacy_id=resolved_pid, status=1)
                .values_list("promo", flat=True).first())
        old_promo = (_row or "").strip()
    except Exception:
        old_promo = ""
    try:
        from .models import PharmacyPromoCleared
        promo_cleared = PharmacyPromoCleared.objects.filter(
            pharmacy_id=resolved_pid, brand=brand).exists()
    except Exception:
        promo_cleared = False

    return Response({
        "pharmacy_id": resolved_pid,
        "address": address,
        "rows": rows,
        "demo": False,
        # Buton gorunurlugu: eski promo dolu VE henuz temizlenmemis.
        "old_promo": old_promo,
        "promo_cleared": promo_cleared,
        "can_clear_promo": bool(old_promo) and not promo_cleared,
    })


# Bir ekipman kaydina yuklenebilecek MAKSIMUM fotograf sayisi. Hem yeni kayit
# (save) hem guncelleme (update) bu sinira uyar. Frontend de ayni siniri
# uygular ama API dogrudan cagrilabildigi icin server tarafinda zorunludur.
_EQUIP_MAX_PHOTOS = 2


@api_view(["POST"])
@permission_classes([HasScreen("PHARMACY")])  # satir-guvenligi asagida _user_can_access_pharmacy ile
def pharmacy_promo_clear_api(request):
    """'Удалить старое промо' — aptegin ESKI promo'sunu (korner/баннер/...) hem
    tablodan hem DB'den (pharmacy_data_*.promo) SILER (bosaltir), yerine platform
    tarafinda bir 'temizlendi' isareti birakir ki tablo 'UPDATED' gostersin.

    Istek (JSON ya da form): { id, brand }
      id    = aptek PK (frontend gonderir; _legacy_pharmacy_id ile legacy'ye cevrilir)
      brand = aptek markasi (SL/BN ya da SOLGAR/BOUNTY)

    Akis:
      1) brand + legacy_pid coz, satir-guvenligi (_user_can_access_pharmacy).
      2) Aptegin promo'sunu oku; BOS ise 400 (silinecek bir sey yok).
      3) promo'yu bosalt -> save(using='refdb', update_fields=['promo']).
      4) PharmacyPromoCleared kaydet (eski deger + kim/ne zaman; upsert).
    DB'den gercekten siler; UPDATED DB'ye yazilmaz (tablo turetir).
    """
    from .models import PharmacyPromoCleared

    # Ekipman SIMDILIK sadece Rusya (superuser/staff haric) — _user_can_equipment.
    if not _user_can_equipment(request.user):
        return Response({"error": "Оборудование доступно только для России."}, status=403)

    data = request.data or {}
    obj_id = data.get("id")
    if obj_id in (None, ""):
        return Response({"error": "id gerekli."}, status=400)

    brand_key = _equip_brand_from_request(request)   # SOLGAR / BOUNTY
    legacy_pid = _legacy_pharmacy_id(obj_id, brand_key)
    if legacy_pid is None:
        return Response({"error": "Аптека не найдена."}, status=404)

    # Satir-guvenligi: ekipman yazabilen (bu aptege erisebilen) herkes.
    if not _user_can_access_pharmacy(request.user, legacy_pid, brand_key):
        return Response({"error": "Нет доступа к этой аптеке."}, status=403)

    # Aptek satirini bul (status=1), promo'yu oku.
    model = _pharmacy_model(brand_key)
    try:
        obj = (model.objects.using("refdb")
               .filter(pharmacy_id=legacy_pid, status=1).first())
    except Exception as exc:
        return Response({"error": f"Ошибка загрузки аптеки: {exc}"}, status=500)
    if obj is None:
        return Response({"error": "Аптека не найдена."}, status=404)

    old_promo = (getattr(obj, "promo", "") or "").strip()
    if not old_promo:
        return Response({"error": "Старое промо отсутствует."}, status=400)

    # 1) DB'den sil (bosalt).
    try:
        obj.promo = ""
        obj.save(using="refdb", update_fields=["promo"])
    except Exception as exc:
        return Response({"error": f"Не удалось удалить промо: {exc}"}, status=500)

    # 2) 'temizlendi' isareti (platform DB). Ayni aptek icin tekse guncelle
    #    (eski deger ilk silineni korur; tekrar basilirsa zarar vermez).
    user_email = getattr(request.user, "email", "") or ""
    try:
        PharmacyPromoCleared.objects.update_or_create(
            pharmacy_id=legacy_pid,
            brand=brand_key,
            defaults={"old_promo": old_promo[:120], "cleared_by": user_email[:255]},
        )
    except Exception:
        # Isaret yazilamazsa promo yine de silindi; tablo UPDATED gosteremese bile
        # veri butunlugu bozulmaz. Sessizce gec (loglanabilir).
        import logging as _logging
        _logging.getLogger("sales.equipment").warning(
            "promo_clear: isaret yazilamadi pid=%s brand=%s", legacy_pid, brand_key)

    return Response({
        "ok": True,
        "pharmacy_id": legacy_pid,
        "brand": brand_key,
        "old_promo": old_promo,
        "promo": PROMO_UPDATED_LABEL,   # tabloda gosterilecek deger
        "message": "Старое промо удалено.",
    })


@api_view(["POST"])
@permission_classes([HasScreen("PHARMACY")])  # Оборудование: PHARMACY ekrani olan herkes (satir-guvenligi yazma uclarinda zorunlu)
def pharmacy_equipment_save_api(request):
    """
    Yeni ekipman kaydi olustur (multipart). Fotograflar Azure Blob'a yuklenir,
    kayit + foto blob adlari PharmacyEquipment/Photo'ya INSERT edilir.

    multipart alanlar:
      brand, id (platform PK ya da legacy pharmacy_id), promo, subtype, size
      photos (0+ dosya, alan adi 'photos')
    Doner: olusan satir (_fetch_corner_rows formatinda, source='new').
    """
    from .models import PharmacyEquipment, PharmacyEquipmentPhoto
    from sales import blob_storage as _blob
    from .equipment_catalog import (
        promo_requires_imidzh, max_imidzh_for_promo, promo_has_placement,
        split_imidzh, join_imidzh, clean_placement,
    )

    # Ekipman SIMDILIK sadece Rusya (superuser/staff haric) — _user_can_equipment.
    if not _user_can_equipment(request.user):
        return Response({"error": "Оборудование доступно только для России."}, status=403)

    obj_id = request.POST.get("id")
    promo = (request.POST.get("promo") or "").strip()
    subtype = (request.POST.get("subtype") or "").strip()
    size = (request.POST.get("size") or "").strip()
    # Imidж: frontend bir ya da iki ad gonderebilir. Iki yolu da destekle:
    #   - 'imidzh[]' coklu alan (2 имидж icin tercih edilen)
    #   - tek 'imidzh' alani (geriye donuk; '||' icerebilir)
    _imidzh_multi = request.POST.getlist("imidzh[]") or request.POST.getlist("imidzh")
    if len(_imidzh_multi) > 1:
        _imidzh_names = [s.strip() for s in _imidzh_multi if s.strip()]
    else:
        _imidzh_names = split_imidzh((request.POST.get("imidzh") or "").strip())
    imidzh = join_imidzh(_imidzh_names)   # tek alanda '||' ile saklanir
    # Размещение (yerlesim): her имидж icin улица(1)/помещение(2). Frontend
    # 'out_in[]' (имидж sirasiyla) ya da tekil 'out_in'/'out_in2' gonderebilir.
    _plc_multi = request.POST.getlist("out_in[]")
    if _plc_multi:
        _placements = [clean_placement(v) for v in _plc_multi]
    else:
        _placements = [clean_placement(request.POST.get("out_in")),
                       clean_placement(request.POST.get("out_in2"))]
    # имидж sayisina hizala (1. имидж -> _placements[0], 2. -> [1]).
    out_in = _placements[0] if len(_placements) > 0 else None
    out_in2 = _placements[1] if len(_placements) > 1 else None

    if not obj_id:
        return Response({"error": "id gerekli."}, status=400)
    if not (promo or subtype):
        return Response({"error": "Выберите промо и подтип."}, status=400)

    # Brand APTEGIN markasindan gelir: frontend аптек kartinin BRAND kolonunu
    # (SL/BN ya da SOLGAR/BOUNTY) gonderir; _legacy_pharmacy_id ve kayit bu
    # brand'e gore. GUVENLIK: brand degistirmek baskasinin aptegine yazim
    # saglamaz — _user_can_access_pharmacy(user, legacy_pid, brand_key) o brand+
    # аптек icin erisimi dogrular, erisim yoksa islem reddedilir. Gecerli brand
    # gelmezse e-posta alan adina duser.
    brand_key = _equip_brand_from_request(request)

    # Must-have имидж (presence_image=1 promo'lari: Ролл-ап/Лайтбокс/
    # Антикражные ворота/Плакат) icin имидж ZORUNLU. Imidж sayisi siniri
    # promo'ya baglidir: Антикражные ворота 2, digerleri 1 (max_imidzh_for_promo).
    _max_im = max_imidzh_for_promo(promo)
    if _max_im > 0 and not _imidzh_names:
        return Response(
            {"error": "Для этого промо необходимо выбрать имидж."}, status=400)
    if _max_im > 0 and len(_imidzh_names) > _max_im:
        return Response(
            {"error": f"Для этого промо можно выбрать не более {_max_im} имидж(ей)."},
            status=400)
    # must-have olmayan promo'da imidж gonderildiyse yok say (bos birak).
    if _max_im == 0:
        imidzh = ""
    # Размещение SADECE outside_inside=1 olan promo'da anlamli; aksi halde temizle.
    # Ayrica yerlesim ancak ilgili имидж varsa tutulur (имидж yoksa yerlesim de yok).
    if not promo_has_placement(promo):
        out_in = out_in2 = None
    if len(_imidzh_names) < 1:
        out_in = None
    if len(_imidzh_names) < 2:
        out_in2 = None

    # Foto siniri: yeni kayitta en fazla 2 fotograf. Kayit OLUSTURULMADAN once
    # reddet (yoksa ekipman kaydi olusup fotolar atilirdi). Frontend de sinirli
    # ama API dogrudan cagrilabildigi icin server tarafinda zorunlu.
    files = request.FILES.getlist("photos")
    if len(files) > _EQUIP_MAX_PHOTOS:
        return Response(
            {"error": f"Можно загрузить не более {_EQUIP_MAX_PHOTOS} фотографий."},
            status=400)

    legacy_pid = _legacy_pharmacy_id(obj_id, brand_key)
    if legacy_pid is None:
        return Response({"error": "Аптека не найдена."}, status=404)

    # SATIR-GUVENLIGI: kullanici yalniz GORDUGU aptek'e ekipman ekleyebilir
    # (medrep->kendi, TM->bolge, yonetici->hepsi). API dogrudan cagrilsa da.
    if not _user_can_access_pharmacy(request.user, legacy_pid, brand_key):
        return Response({"error": "Нет доступа к этой аптеке."}, status=403)

    try:
        eq = PharmacyEquipment.objects.create(
            pharmacy_id=legacy_pid, brand=brand_key,
            promo=promo, subtype=subtype, size=size, imidzh=imidzh, status=1,
            out_in=(out_in or ""), out_in2=(out_in2 or ""),
            created_by=(getattr(request.user, "email", "") or
                        getattr(request.user, "username", "") or ""),
        )
        # Fotograflar -> Blob (yapilandirilmissa). Yoksa kayit fotosuz olusur.
        # files yukarida okundu + 2 sinir kontrolu yapildi.
        if files and _blob.blob_configured():
            for f in files:
                data = f.read()
                ct = getattr(f, "content_type", "") or "image/jpeg"
                name = getattr(f, "name", "") or ""
                blob_name, _url = _blob.upload_photo(
                    data, name, content_type=ct,
                    prefix=f"equipment/{legacy_pid}",
                )
                PharmacyEquipmentPhoto.objects.create(
                    equipment=eq, blob_name=blob_name, content_type=ct,
                    original_name=name, size=len(data),
                )
    except Exception as exc:
        import logging as _logging
        return _upload_error_response(
            _logging.getLogger("sales.equipment"), exc,
            "Не удалось сохранить оборудование.",
            context=f"equipment save pid={legacy_pid} brand={brand_key}",
        )

    # Ekipman kaydi + fotolar BASARILI -> solgar_cor.corner_history'ye de yaz.
    # (status=0 bekliyor, pos_id kalici kimlik, equip_id/image_id siniflandirma
    # lookup'i). Olga 24.11.2026 refdb (solgar_cor) icin INSERT izni verdi;
    # izin testinde INSERT 16 ms'de calisti (onceki 504 izin eksikligindendi).
    # Yazim BASARISIZ olsa bile ekipman kaydi gecerli kalir (sessiz loglanir),
    # kullaniciya satir yine doner.
    _write_corner_history(
        eq, legacy_pid, brand_key,
        (getattr(request.user, "email", "") or
         getattr(request.user, "username", "") or ""),
    )

    st = int(eq.status or 0)
    row = {
        "id": eq.id, "source": "new", "apteka_id": legacy_pid,
        "pharmacy_id": legacy_pid,  # legacy pharmacy_id (tabloda ayri sutun)
        "promo": eq.promo, "subtype": eq.subtype, "size": eq.size,
        "imidzh": eq.imidzh,
        "out_in": eq.out_in or "", "out_in2": eq.out_in2 or "",
        "photos": _equipment_photo_list(eq),
        "status": st, "status_label": _CORNER_STATUS_LABELS.get(st, str(st)),
        "hardware_status": "", "hardware_status_label": "",
    }
    return Response({"row": row})


@api_view(["POST"])
@permission_classes([HasScreen("PHARMACY")])  # Оборудование: PHARMACY ekrani olan herkes (satir-guvenligi yazma uclarinda zorunlu)
def pharmacy_equipment_delete_api(request):
    """
    Yeni ekipman kaydini sil (SADECE bizim tablo; corner_info salt-okunur).
    JSON ya da form: {equipment_id}. Fotolar Blob'dan da silinir.
    """
    from .models import PharmacyEquipment
    from sales import blob_storage as _blob

    # Ekipman SIMDILIK sadece Rusya (superuser/staff haric) — _user_can_equipment.
    if not _user_can_equipment(request.user):
        return Response({"error": "Оборудование доступно только для России."}, status=403)

    eq_id = request.data.get("equipment_id") if hasattr(request, "data") else None
    eq_id = eq_id or request.POST.get("equipment_id")
    if not eq_id:
        return Response({"error": "equipment_id gerekli."}, status=400)

    try:
        eq = PharmacyEquipment.objects.prefetch_related("photos").get(pk=eq_id)
    except PharmacyEquipment.DoesNotExist:
        return Response({"error": "Запись не найдена."}, status=404)

    # SATIR-GUVENLIGI: kullanici yalniz GORDUGU aptek'in ekipmanini silebilir.
    if not _user_can_access_pharmacy(request.user, getattr(eq, "pharmacy_id", None),
                                     getattr(eq, "brand", "") or ""):
        return Response({"error": "Нет доступа к этой аптеке."}, status=403)

    try:
        # Once Blob'daki fotolari sil (best-effort), sonra DB kaydi.
        if _blob.blob_configured():
            for ph in eq.photos.all():
                _blob.delete_blob(ph.blob_name)
        eq.delete()   # CASCADE -> foto satirlari da gider
    except Exception as exc:
        import logging as _logging
        return _upload_error_response(
            _logging.getLogger("sales.equipment"), exc,
            "Не удалось удалить оборудование.",
            context=f"equipment delete id={eq_id}",
        )
    return Response({"ok": True})


@api_view(["POST"])
@permission_classes([HasScreen("PHARMACY")])  # Оборудование: PHARMACY ekrani olan herkes (satir-guvenligi yazma uclarinda zorunlu)
def pharmacy_equipment_update_api(request):
    """
    Var olan ekipman kaydini DUZENLE (multipart). Kullanici yanlis secimi ya da
    eksik/fazla fotografi tabloda 'Редактировать' ile duzeltir.

    multipart alanlar:
      equipment_id        (zorunlu) - duzenlenecek kaydin PK'si
      promo, subtype, size, imidzh  - yeni degerler (save ile ayni)
      delete_photo_ids    - silinecek foto id'leri (virgulle ayrili ya da coklu alan)
      photos              - EKLENECEK yeni dosyalar (0+)

    Must-have имидж kurali save ile ayni: promo must-have ise имидж zorunlu.
    Fotograf kurali: silme + ekleme sonrasi EN AZ 1 fotograf kalmali (tum
    promo'larda kurulum fotografi zorunlu — frontend'le tutarli).
    Doner: {row} (save ile ayni format).
    """
    from .models import PharmacyEquipment, PharmacyEquipmentPhoto
    from sales import blob_storage as _blob
    from .equipment_catalog import (
        max_imidzh_for_promo, promo_has_placement, split_imidzh, join_imidzh,
        clean_placement,
    )

    # Ekipman SIMDILIK sadece Rusya (superuser/staff haric) — _user_can_equipment.
    if not _user_can_equipment(request.user):
        return Response({"error": "Оборудование доступно только для России."}, status=403)

    eq_id = request.POST.get("equipment_id")
    if not eq_id:
        return Response({"error": "equipment_id gerekli."}, status=400)

    try:
        eq = PharmacyEquipment.objects.prefetch_related("photos").get(pk=eq_id)
    except PharmacyEquipment.DoesNotExist:
        return Response({"error": "Запись не найдена."}, status=404)

    # SATIR-GUVENLIGI: kullanici yalniz GORDUGU aptek'in ekipmanini duzenleyebilir.
    if not _user_can_access_pharmacy(request.user, getattr(eq, "pharmacy_id", None),
                                     getattr(eq, "brand", "") or ""):
        return Response({"error": "Нет доступа к этой аптеке."}, status=403)

    promo = (request.POST.get("promo") or "").strip()
    subtype = (request.POST.get("subtype") or "").strip()
    size = (request.POST.get("size") or "").strip()
    # Imidж: save ile ayni — 'imidzh[]' coklu ya da tek 'imidzh' ('||' icerebilir).
    _imidzh_multi = request.POST.getlist("imidzh[]") or request.POST.getlist("imidzh")
    if len(_imidzh_multi) > 1:
        _imidzh_names = [s.strip() for s in _imidzh_multi if s.strip()]
    else:
        _imidzh_names = split_imidzh((request.POST.get("imidzh") or "").strip())
    imidzh = join_imidzh(_imidzh_names)
    # Размещение (save ile ayni): 'out_in[]' ya da tekil out_in/out_in2.
    _plc_multi = request.POST.getlist("out_in[]")
    if _plc_multi:
        _placements = [clean_placement(v) for v in _plc_multi]
    else:
        _placements = [clean_placement(request.POST.get("out_in")),
                       clean_placement(request.POST.get("out_in2"))]
    out_in = _placements[0] if len(_placements) > 0 else None
    out_in2 = _placements[1] if len(_placements) > 1 else None

    if not (promo or subtype):
        return Response({"error": "Выберите промо и подтип."}, status=400)

    # Must-have имидж + sayi siniri (save ile ayni kural).
    _max_im = max_imidzh_for_promo(promo)
    if _max_im > 0 and not _imidzh_names:
        return Response(
            {"error": "Для этого промо необходимо выбрать имидж."}, status=400)
    if _max_im > 0 and len(_imidzh_names) > _max_im:
        return Response(
            {"error": f"Для этого промо можно выбрать не более {_max_im} имидж(ей)."},
            status=400)
    if _max_im == 0:
        imidzh = ""
    # Размещение temizle (save ile ayni kural).
    if not promo_has_placement(promo):
        out_in = out_in2 = None
    if len(_imidzh_names) < 1:
        out_in = None
    if len(_imidzh_names) < 2:
        out_in2 = None

    # Silinecek foto id'leri: 'delete_photo_ids' coklu alan ya da virgulle.
    _del_raw = request.POST.getlist("delete_photo_ids")
    if not _del_raw:
        _one = request.POST.get("delete_photo_ids")
        _del_raw = _one.split(",") if _one else []
    del_ids = set()
    for x in _del_raw:
        x = str(x).strip()
        if x.isdigit():
            del_ids.add(int(x))

    new_files = request.FILES.getlist("photos")

    # Silme + ekleme SONRASI kac foto kalacak? En az 1, en fazla 2 olmali.
    remaining = [p for p in eq.photos.all() if p.id not in del_ids]
    _final_count = len(remaining) + len(new_files)
    if _final_count < 1:
        return Response(
            {"error": "Необходимо хотя бы одно фото с места установки."},
            status=400)
    # Ust sinir: mevcut (silinmeyen) + yeni eklenen toplami 2'yi gecemez.
    # Ornek: 1 mevcut foto varken 2 yeni eklenmeye calisilirsa 3 olur -> red.
    if _final_count > _EQUIP_MAX_PHOTOS:
        return Response(
            {"error": f"Можно загрузить не более {_EQUIP_MAX_PHOTOS} фотографий."},
            status=400)

    try:
        # 1) Alanlari guncelle.
        eq.promo = promo
        eq.subtype = subtype
        eq.size = size
        eq.imidzh = imidzh
        eq.out_in = (out_in or "")
        eq.out_in2 = (out_in2 or "")
        eq.save(update_fields=["promo", "subtype", "size", "imidzh",
                               "out_in", "out_in2"])

        # 2) Istenen fotolari sil (Blob + DB).
        if del_ids:
            for ph in eq.photos.all():
                if ph.id in del_ids:
                    try:
                        if _blob.blob_configured():
                            _blob.delete_blob(ph.blob_name)
                    except Exception:
                        pass
                    ph.delete()

        # 3) Yeni fotolari ekle (Blob'a yukle).
        if new_files and _blob.blob_configured():
            for f in new_files:
                data = f.read()
                ct = getattr(f, "content_type", "") or "image/jpeg"
                name = getattr(f, "name", "") or ""
                blob_name, _url = _blob.upload_photo(
                    data, name, content_type=ct,
                    prefix=f"equipment/{eq.pharmacy_id}",
                )
                PharmacyEquipmentPhoto.objects.create(
                    equipment=eq, blob_name=blob_name, content_type=ct,
                    original_name=name, size=len(data),
                )
    except Exception as exc:
        import logging as _logging
        return _upload_error_response(
            _logging.getLogger("sales.equipment"), exc,
            "Не удалось обновить оборудование.",
            context=f"equipment update id={eq_id}",
        )

    eq.refresh_from_db()
    st = int(eq.status or 0)
    row = {
        "id": eq.id, "source": "new", "apteka_id": eq.pharmacy_id,
        "pharmacy_id": eq.pharmacy_id,  # legacy pharmacy_id (tabloda ayri sutun)
        "promo": eq.promo, "subtype": eq.subtype, "size": eq.size,
        "imidzh": eq.imidzh,
        "out_in": eq.out_in or "", "out_in2": eq.out_in2 or "",
        "photos": _equipment_photo_list(eq),
        "status": st, "status_label": _CORNER_STATUS_LABELS.get(st, str(st)),
        "hardware_status": "", "hardware_status_label": "",
    }
    return Response({"row": row})


@api_view(["GET"])
@permission_classes([HasScreen("PHARMACY")])  # Оборудование: PHARMACY ekrani olan herkes (satir-guvenligi yazma uclarinda zorunlu)
def pharmacy_equipment_meta_api(request):
    """Оборудование demo metasi — frontend bir cagrida alir:
      - brand: APTEGIN markasi (?brand=SL/BN ya da SOLGAR/BOUNTY; yoksa e-posta)
      - promos: [{name, requires_imidzh}]  (secilebilir promo + must-have bayragi)
      - imidzh: o brand'in POS имидж ADLARI (frontend ad->static gorsel esler)
    Gorsellerin kendisi frontend repo'sunda; backend yalniz ad + must-have bilir.

    Marka APTEGIN BRAND kolonundan gelir (frontend ?brand gonderir): BN aptek ->
    Bounty имидж/промо, SL aptek -> Solgar. Kullanicinin e-postasi BELIRLEYICI
    DEGIL (gecerli brand gelmezse geriye donuk olarak e-postaya duser).
    """
    from .equipment_catalog import (
        EQUIPMENT_PROMOS, promo_requires_imidzh, max_imidzh_for_promo,
        promo_has_placement, pos_images_for_brand,
    )
    brand = _equip_brand_from_request(request)
    # Her promo icin (solgar_cor.presence_image'den canli):
    #   max_imidzh   -> secilebilecek en fazla imidж (max_image_quantity).
    #                   must-have degil -> 0; Антикражные/Плакат/Лайтбокс/
    #                   Хардпостер -> 2; 3Д Банка/Ролл-ап -> 1.
    #   has_placement-> Размещение (улица/помещение) dropdown'u gosterilsin mi
    #                   (outside_inside=1). Frontend her имидж secimi sonrasi
    #                   bu dropdown'u gosterir ve out_in/out_in2 gonderir.
    promos = [
        {
            "name": p,
            "requires_imidzh": promo_requires_imidzh(p),
            "max_imidzh": max_imidzh_for_promo(p),
            "has_placement": promo_has_placement(p),
        }
        for p in EQUIPMENT_PROMOS
    ]
    return Response({
        "brand": brand,
        "promos": promos,
        "imidzh": pos_images_for_brand(brand),
        # Размещение secenekleri (улица=1 / помещение=2). Frontend dropdown.
        "placements": [
            {"value": "1", "label": "Работает на улицу"},
            {"value": "2", "label": "Работает на помещение"},
        ],
    })


@api_view(["GET"])
@permission_classes([HasScreen("PHARMACY")])  # Оборудование: PHARMACY ekrani olan herkes
def pharmacy_equipment_subtypes_api(request):
    """Bir promo'nun ПОДТИП (subtype) + РАЗМЕР (size) listesi, markaya gore.

    Kaynak: solgar_prm.prm_pos_classification (refdb). Kolon eslesmesi (tablo
    adlandirmasi tuhaf):
      marketing  -> promo        (ornek 'Стойка', 'Ролл-ап')
      medrep     -> подтип       (ornek 'Стойка закрытая узкая белая')
      dimensions -> размер       (ornek '210х75х37', 'индивидуальные')
      brand      -> SL / BN

    Marka APTEGIN BRAND kolonundan gelir (frontend ?brand=SL/BN ya da SOLGAR/
    BOUNTY gonderir); gecerli brand gelmezse e-postaya duser.
    Olga: Стойка подтip'leri markaya gore FARKLI (SL 8, BN 3). Frontend подтип'i
    GORSELLE sectirir (ad -> frontend static gorsel), secilince размер otomatik
    dolar ve disable olur. Bu yuzden размер'i kullanici GIRMEZ; buradan gelir.

    Parametre: ?promo=Стойка (zorunlu), ?brand=SL/BN (aptek markasi). Donen:
      {promo, brand, subtypes: [{podtip, razmer}, ...]}
    подтип'e gore A-Z sirali; ayni подтип birden fazla satirda ise ilk размер.
    """
    promo = (request.GET.get("promo") or "").strip()
    if not promo:
        return Response({"error": "promo gerekli."}, status=400)

    brand_full = _equip_brand_from_request(request)
    # prm_pos_classification.brand: 'SL' / 'BN'. Katalog brand'i SOLGAR/BOUNTY.
    brand_code = _equip_brand_code(brand_full)

    sql = (
        "SELECT medrep AS podtip, dimensions AS razmer "
        "FROM solgar_prm.prm_pos_classification "
        "WHERE TRIM(marketing) = %s AND UPPER(TRIM(brand)) = %s "
        "AND medrep IS NOT NULL AND TRIM(medrep) <> '' "
        "ORDER BY medrep"
    )
    from django.db import connections
    rows = []
    try:
        with connections["refdb"].cursor() as cur:
            cur.execute(sql, [promo, brand_code])
            rows = cur.fetchall() or []
    except Exception as exc:
        import logging as _logging
        _logging.getLogger("sales.equipment").warning(
            "equipment_subtypes sorgu hatasi (promo=%s brand=%s): %s",
            promo, brand_code, exc,
        )
        return Response({"error": "Не удалось получить подтипы."}, status=500)

    # Ayni подтип birden fazla gelirse ilkini tut (размер ayni olmali zaten).
    seen = set()
    subtypes = []
    for podtip, razmer in rows:
        p = (str(podtip).strip() if podtip else "")
        if not p or p in seen:
            continue
        seen.add(p)
        subtypes.append({
            "podtip": p,
            "razmer": (str(razmer).strip() if razmer else ""),
        })

    return Response({
        "promo": promo,
        "brand": brand_full,
        "subtypes": subtypes,
    })


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def blob_selftest_api(request):
    """
    Azure Blob baglantisini test et (admin/staff). GET: yapilandirma durumu.
    POST (multipart, 'file'): dosyayi Blob'a yukle, geri oku, dogrula, sil.
    Deploy sonrasi Blob'un gercekten calistigini kontrol etmek icin.
    """
    if not (request.user and request.user.is_staff):
        return Response({"error": "Только для администратора."}, status=403)

    from sales import blob_storage as _blob

    configured = _blob.blob_configured()
    if request.method == "GET":
        return Response({
            "configured": configured,
            "container": _blob._container_name(),
        })

    # POST: gercek yukleme testi
    if not configured:
        return Response({"error": "Blob не настроен (нет connection string)."}, status=400)

    f = request.FILES.get("file")
    if not f:
        return Response({"error": "Файл не выбран (поле 'file')."}, status=400)

    try:
        data = f.read()
        ct = getattr(f, "content_type", "") or "application/octet-stream"
        name, url = _blob.upload_photo(data, getattr(f, "name", ""), content_type=ct)
        # geri oku + dogrula
        back, back_ct = _blob.download_blob(name)
        ok = (back == data)
        sas = _blob.get_sas_url(name, minutes=10)
        # temizle (test dosyasini birakma)
        deleted = _blob.delete_blob(name)
        return Response({
            "ok": ok,
            "blob_name": name,
            "uploaded_bytes": len(data),
            "readback_bytes": len(back),
            "content_type": back_ct,
            "sas_url_sample": sas[:120] + "...",
            "deleted": deleted,
            "message": "Blob yükleme/okuma/silme başarılı." if ok and deleted
                       else "Tamamlandı ama doğrulama kısmen.",
        })
    except Exception as exc:
        import logging as _logging
        return _upload_error_response(
            _logging.getLogger("sales.blob"), exc,
            "Ошибка при проверке Blob.",
            context="blob selftest",
        )


@api_view(["POST"])
@permission_classes([HasScreen("PHARMACY")])
def pharmacy_bulk_save_api(request):
    """
    Toplu eczane kaydetme (СОХРАНИТЬ). React'te ДОБАВИТЬ ile hazirlanan
    gecici satirlari tek seferde kaydeder. brand'e gore Solgar/Bounty tablosu.

    JSON body: {rows: [{brand, ...eczane1}, {brand, ...eczane2}, ...]}
    Yeni (id yok) -> INSERT, id varsa -> UPDATE.
    Rusya/Belarus disi medrep -> sadece просмотр (read-only).
    """
    if _user_is_readonly(request.user):  # Rusya/Belarus disi medrep -> read-only
        return Response({"error": "Только просмотр для вашей страны."}, status=403)
    from django.utils import timezone
    from django.db import transaction

    data = request.data or {}
    rows = data.get("rows") or []
    if not rows:
        return Response({"error": "Нет строк для сохранения."}, status=400)

    entry_user = _entry_user_name(request.user)
    now = timezone.now()

    created, updated = 0, 0
    try:
        with transaction.atomic(using="refdb"):
            for r in rows:
                # Номер аптеки artik zorunlu degil (Olga: "не всегда есть") —
                # номер olmayan satirlari da kaydet.
                brand = (r.get("brand") or "SOLGAR").strip()
                Model = _pharmacy_model(brand)

                rid = r.get("id")
                if rid:
                    try:
                        obj = Model.objects.using("refdb").get(id=rid)
                    except Model.DoesNotExist:
                        continue
                    # SATIR-GUVENLIGI: yalniz kapsamdaki eczane guncellenebilir;
                    # region degisiyorsa hedef de kapsamda olmali.
                    _e = _can_edit_pharmacy_obj(request.user, obj, r)
                    if _e:
                        return Response({"error": _e}, status=403)
                    _pharmacy_apply_fields(obj, r)
                    obj.entry_user = entry_user
                    obj.save(using="refdb")
                    updated += 1
                else:
                    # YENI eczane: TM/medrep yalniz KENDI kapsaminda olusturabilsin
                    # (region hedefi kapsam disindaysa reddet). staff/menecer serbest.
                    _e = _can_create_pharmacy_in_region(request.user, r)
                    if _e:
                        return Response({"error": _e}, status=403)
                    obj = Model(status=1)
                    _pharmacy_apply_fields(obj, r)
                    obj.entry_user = entry_user
                    obj.entry_date = now
                    obj.save(using="refdb")
                    created += 1
    except Exception as exc:
        return Response({"error": f"Ошибка сохранения: {exc}"}, status=500)

    return Response({"created": created, "updated": updated, "error": ""})




@api_view(["POST"])
@permission_classes([HasScreen("DOCTOR")])
def doctor_bulk_save_api(request):
    """
    Toplu doktor kaydetme (СОХРАНИТЬ) - React'te ДОБАВИТЬ ile hazirlanan
    gecici satirlari tek seferde doctor_data'ya yazar.

    JSON body: {rows: [{...doktor1}, {...doktor2}, ...]}
    Yeni kayit (id yok) -> INSERT, id varsa -> UPDATE.
    Rusya/Belarus disi medrep -> sadece просмотр (read-only).
    """
    if _user_is_readonly(request.user):  # Rusya/Belarus disi medrep -> read-only
        return Response({"error": "Только просмотр для вашей страны."}, status=403)
    from .models import Doctor
    from django.utils import timezone
    from django.db import transaction

    data = request.data or {}
    rows = data.get("rows") or []
    if not rows:
        return Response({"error": "Нет строк для сохранения."}, status=400)

    entry_user = _entry_user_name(request.user)
    now = timezone.now()

    created, updated = 0, 0
    try:
        with transaction.atomic(using="refdb"):
            for r in rows:
                name = (r.get("doctor_name") or "").strip()
                if not name:
                    continue

                rid = r.get("id")
                if rid:
                    try:
                        doc = Doctor.objects.using("refdb").get(id=rid)
                    except Doctor.DoesNotExist:
                        continue
                    _doctor_apply_fields(doc, r)
                    doc.entry_user = entry_user
                    doc.save(using="refdb")
                    updated += 1
                else:
                    doc = Doctor(status=1)
                    _doctor_apply_fields(doc, r)
                    doc.entry_user = entry_user
                    doc.entry_date = now
                    doc.save(using="refdb")
                    created += 1
    except Exception as exc:
        return Response({"error": f"Ошибка сохранения: {exc}"}, status=500)

    return Response({"created": created, "updated": updated, "error": ""})    





# ==================== Distributor Report (Storage Stock Observation) ====================
# Java StorageStockObservation + ReportQueries.repStorageStockMonthly'nin
# optimize Python karsiligi. Veri kaynagi: DistributorRecord (depo upload).
# Java 7 report turu istiyor ama DistributorRecord'da region/category/main_group
# yok; mevcut alanlarla 4 anlamli report: DISTRIBUTOR, CITY, ALL_PRODUCTS, BRAND.

# repType -> gruplama alan(lari). operation_type her zaman ilk (STOCK/SALE ayrimi).
_DIST_REPORT_GROUPS = {
    "DISTRIBUTOR_REPORT": ["operation_type", "distributor"],
    "CITY_REPORT": ["operation_type", "city"],
    "ALL_PRODUCTS_REPORT": ["operation_type", "product_name"],
    "BRAND_REPORT": ["operation_type", "brand"],
}

_DIST_REPORT_LABELS = {
    "operation_type": "Тип операции",
    "distributor": "Дистрибьютор",
    "city": "Город",
    "product_name": "Товар",
    "brand": "Бренд",
}

_DIST_REPORT_TYPES = [
    {"value": "BRAND_REPORT", "label": "BRAND_REPORT"},
    {"value": "DISTRIBUTOR_REPORT", "label": "DISTRIBUTOR_REPORT"},
    {"value": "CITY_REPORT", "label": "CITY_REPORT"},
    {"value": "ALL_PRODUCTS_REPORT", "label": "ALL_PRODUCTS_REPORT"},
]


@api_view(["GET"])
@permission_classes([HasScreen("SALES_OBS")])
def distributor_report_api(request):
    """
    Distributor gorumtuleme raporu (Storage Stock Observation).
    run=1 ile DistributorRecord'u filtreleyip gruplar, count+amount toplar.

    Query params:
      run=1, rep_type, operation_type (STOCK/SALE), distributor, city,
      brand (SOLGAR/BOUNTY/OTHER), country, product (product_name),
      begin, end (YYYY-MM-DD)

    Response:
      {options: {rep_types, operations}, report: {columns, rows, total_rows}, error}
    """
    from django.db.models import Sum
    from .models import DistributorRecord

    rep_type = (request.GET.get("rep_type") or "BRAND_REPORT").strip()
    operation_type = (request.GET.get("operation_type") or "").strip().upper()
    distributor = (request.GET.get("distributor") or "").strip()
    city = (request.GET.get("city") or "").strip()
    brand = (request.GET.get("brand") or "").strip()
    country = (request.GET.get("country") or "").strip()
    product = (request.GET.get("product") or "").strip()
    begin = (request.GET.get("begin") or "").strip()
    end = (request.GET.get("end") or "").strip()

    # Kullaniciya gore ulke kisiti (coklu). Tek-ulke kisitliysa secili ulkeyi
    # o ulkeye ez. Coklu/haric kisitta: secili ulke izin disindaysa raporu
    # bos dondur; secili ulke yoksa downstream'e country_in/not_in kisiti
    # uygulanir (asagida _user_country_filter tekrar okunur).
    _cmode, _ccountries = _user_country_filter(request.user)
    if _cmode == "only" and len(_ccountries) == 1:
        country = _ccountries[0]
    elif _cmode in ("only", "except") and country:
        if not _user_may_see_country(request.user, country):
            return Response({
                "options": {"rep_types": _DIST_REPORT_TYPES, "operations": [
                    {"value": "STOCK", "label": "STOCK"},
                    {"value": "SALE", "label": "SALES"},
                ]},
                "report": {"columns": [], "rows": [], "total_rows": 0},
                "error": "У вас нет доступа к данным по выбранной стране.",
            })

    report = None
    error = ""

    if request.GET.get("run"):
        try:
            group = _DIST_REPORT_GROUPS.get(rep_type)
            if not group:
                raise ValueError(f"Bilinmeyen rapor tipi: {rep_type}")

            # Tarih araligi ZORUNLU — legacy stock_sales_table (14M) filtresiz
            # taranmaz. begin+end yoksa bos rapor + bilgi mesaji.
            if not (begin and end):
                return Response({
                    "options": {
                        "rep_types": _DIST_REPORT_TYPES,
                        "operations": [
                            {"value": "STOCK", "label": "STOCK"},
                            {"value": "SALE", "label": "SALES"},
                        ],
                    },
                    "report": {"columns": [], "rows": [], "total_rows": 0},
                    "error": "",
                    "message": "Выберите период (дата с и дата по) для формирования отчёта.",
                })

            # normalize edilmis operation ('STOCK' / 'SALE')
            op = ""
            if operation_type:
                op = "SALE" if operation_type.startswith("SAL") else "STOCK"

            import datetime as _d
            from django.db import connections

            # ---- HAFTALIK pivot: begin'den 7'ser gun, end'e kadar ----
            # Her blok [bstart, bend] (bend dahil). Sutun adi = blogun son gunu
            # (Mon_DD). Son blok kisa olabilir. Resimdeki Java ekranindaki gibi.
            try:
                d_begin = _d.datetime.strptime(begin, "%Y-%m-%d").date()
                d_end = _d.datetime.strptime(end, "%Y-%m-%d").date()
            except ValueError:
                raise ValueError("Неверный формат даты (YYYY-MM-DD).")
            if d_end < d_begin:
                d_begin, d_end = d_end, d_begin

            _MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
            weeks = []  # (label, start_date, end_date_inclusive)
            cur_start = d_begin
            while cur_start <= d_end:
                cur_end = min(cur_start + _d.timedelta(days=6), d_end)
                label = f"{_MON[cur_end.month - 1]}_{cur_end.day:02d}"
                weeks.append((label, cur_start, cur_end))
                cur_start = cur_end + _d.timedelta(days=1)
            n_weeks = len(weeks)

            # grup anahtari -> [count_per_week_list, total]
            combined: dict = {}

            def _add(key, wi, val):
                if key not in combined:
                    combined[key] = [[0] * n_weeks, 0]
                combined[key][0][wi] += int(val or 0)
                combined[key][1] += int(val or 0)

            # ---- yeni platform (DistributorRecord) — haftalara dagit ----
            qs = DistributorRecord.objects.filter(is_confirmed=True)
            if op:
                qs = qs.filter(operation_type=op)
            if distributor:
                qs = qs.filter(distributor=distributor)
            if city:
                qs = qs.filter(city=city)
            if brand:
                qs = qs.filter(brand=brand)
            if country:
                qs = qs.filter(country=country)
            else:
                # Secili ulke yoksa kullanici-bazli coklu ulke kisitini uygula.
                qs = _apply_country_filter(qs, request.user, "country")
            if product:
                qs = qs.filter(product_name=product)
            qs = qs.filter(begin_date__gte=d_begin, begin_date__lte=d_end)

            for rec in qs.values(*group, "begin_date", "count"):
                bd = rec.get("begin_date")
                if not bd:
                    continue
                wi = (bd - d_begin).days // 7
                if wi < 0 or wi >= n_weeks:
                    continue
                key = tuple(rec.get(g, "") or "" for g in group)
                _add(key, wi, rec.get("count") or 0)

            # ---- eski (legacy stock_sales_table) — haftalik CASE pivot ----
            _LEG_COL = {"operation_type": "optype", "distributor": "distributor",
                        "city": "city", "product_name": "product",
                        "brand": "product_type"}
            _b2legacy = {"SOLGAR": "SL", "BOUNTY": "BN", "OTHER": "OS"}
            _legacy2label = {"SL": "SOLGAR", "BN": "BOUNTY", "OS": "OTHER"}
            _op2legacy = {"SALE": "SALES", "STOCK": "STOCK"}

            where = ["rep_begin_date >= %s", "rep_begin_date <= %s"]
            params = [str(d_begin), str(d_end)]
            # Bozuk kayitlari ATLA: eski veride rep_end_date < rep_begin_date
            # olan satirlar var (ornek ГРАНД КАПИТАЛ: begin=01.07, end=30.04).
            # Rapor sadece rep_begin_date'e baktigi icin bunlari yanlis aya
            # koyuyordu (Olga: "странные цифры, загрузки не было"). Boyle
            # tutarsiz satirlari rapora alma.
            where.append("rep_end_date >= rep_begin_date")
            if op:
                where.append("optype = %s")
                params.append(_op2legacy.get(op, op))
            if distributor:
                where.append("distributor = %s")
                params.append(distributor)
            if city:
                where.append("city = %s")
                params.append(city)
            if brand:
                where.append("product_type = %s")
                params.append(_b2legacy.get(brand, brand))
            if product:
                where.append("product = %s")
                params.append(product)
            # country: legacy stock_sales_table'da country kolonu YOK. Ulke
            # filtresi legacy tarafinda distributor adina gore uygulanir.
            # Kazakistan'in distributorleri sabit (Olga): ЭМИТИ, MedServis,
            # Vtime. Yazim legacy'de buyuk harf (MEDSERVIS / VTIME), yeni
            # platformda karisik (MedServis / Vtime) oldugundan eslesme
            # BUYUK/KUCUK HARF DUYARSIZ (UPPER(distributor)) yapilir.
            #   - country == Kazakhistan  -> SADECE bu 3 distributor
            #   - country dolu & != KZ     -> bu 3 KZ distributorunu DISLA
            #     (yoksa Rusya raporunda KZ distributorleri gorunur)
            #   - country bos              -> legacy eskisi gibi tam kalir
            _KZ_DISTRIBUTORS = ["ЭМИТИ", "MEDSERVIS", "VTIME"]
            if country:
                _ph = ", ".join(["%s"] * len(_KZ_DISTRIBUTORS))
                _kz_upper = [d.upper() for d in _KZ_DISTRIBUTORS]
                if country.strip().lower() in ("kazakhistan", "kazakhstan",
                                               "казахстан"):
                    where.append("UPPER(distributor) IN (%s)" % _ph)
                    params.extend(_kz_upper)
                else:
                    where.append("UPPER(distributor) NOT IN (%s)" % _ph)
                    params.extend(_kz_upper)

            group_cols = [_LEG_COL[g] for g in group]
            # Her hafta icin bir SUM(CASE ...) sutunu.
            case_cols = []
            case_params = []
            for (_lbl, ws, we) in weeks:
                case_cols.append(
                    "COALESCE(SUM(CASE WHEN rep_begin_date >= %s "
                    "AND rep_begin_date <= %s THEN count ELSE 0 END),0)"
                )
                case_params.extend([str(ws), str(we)])

            sql = (
                f"SELECT {', '.join(group_cols)}, {', '.join(case_cols)} "
                f"FROM solgar_stk.stock_sales_table WHERE {' AND '.join(where)} "
                f"GROUP BY {', '.join(group_cols)}"
            )
            # SQL metninde SELECT (CASE param'lari) WHERE'den once gelir, bu
            # yuzden case_params WHERE params'tan ONCE baglanir.
            full_params = case_params + params
            with connections["refdb"].cursor() as cur:
                cur.execute(sql, full_params)
                for rec in cur.fetchall():
                    key_vals = list(rec[:len(group_cols)])
                    week_vals = list(rec[len(group_cols):])
                    norm = []
                    for g, v in zip(group, key_vals):
                        v = v or ""
                        if g == "operation_type":
                            v = "SALE" if str(v).startswith("SAL") else v
                        elif g == "brand":
                            v = _legacy2label.get(v, v)
                        norm.append(v)
                    key = tuple(norm)
                    for wi, wv in enumerate(week_vals):
                        _add(key, wi, wv)

            # ---- satirlar: grup kolonlari + hafta sutunlari + TOTAL ----
            week_labels = [w[0] for w in weeks]
            columns = ([_DIST_REPORT_LABELS.get(g, g) for g in group]
                       + week_labels + ["TOTAL"])

            week_totals = [0] * n_weeks
            grand_total = 0
            data_rows = []
            for key in sorted(combined.keys(), key=lambda t: tuple(str(x) for x in t)):
                wk, tot = combined[key]
                row = list(key) + [_json_safe(v) for v in wk] + [_json_safe(tot)]
                data_rows.append(row)
                for i in range(n_weeks):
                    week_totals[i] += wk[i]
                grand_total += tot

            # "Total" satiri en uste
            total_row = (["Total"] + [""] * (len(group) - 1)
                         + [_json_safe(v) for v in week_totals]
                         + [_json_safe(grand_total)])
            rows = [total_row] + data_rows

            report = {"columns": columns, "rows": rows, "total_rows": len(rows)}
        except Exception as exc:
            error = f"Ошибка отчета: {exc}"

    return Response({
        "options": {
            "rep_types": _DIST_REPORT_TYPES,
            "operations": [
                {"value": "STOCK", "label": "STOCK"},
                {"value": "SALE", "label": "SALES"},
            ],
        },
        "report": report,
        "error": error,
    })


# Tarih araligi limiti (Hakan): aptek raporlari max 6 ay, distributör max 3 ay.
def _date_range_error(begin: str, end: str, max_months: int):
    """begin/end (YYYY-MM-DD) arasi max_months ayi asarsa Rusca hata mesaji
    doner, yoksa None. Tam max_months kabul, 1 gun fazlasi ret."""
    import datetime as _dd
    try:
        b = _dd.datetime.strptime(begin, "%Y-%m-%d").date()
        e = _dd.datetime.strptime(end, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None
    if e < b:
        b, e = e, b
    months = (e.year - b.year) * 12 + (e.month - b.month)
    if e.day > b.day:
        months += 1
    if months > max_months:
        return (f"Период не может превышать {max_months} "
                f"{'месяцев' if max_months != 1 else 'месяц'}. "
                f"Выберите диапазон не больше {max_months} мес.")
    return None


# ==================== Chain Sales Report (eczane gorumtuleme - report turleri) ====================
# Java repChainSalesNew'in optimize karsiligi. Veri: SalesRecord (eczane upload).
# Report turleri SalesRecord alanlarina gore (region yok, city var).

# CITY_SALES, SUBGROUP_SALES, MAINGROUP_SALES kaldirildi.
# MEDREP_SALES -> ADDRESS_SALES (ayni salesreader kolonu; adres metni).
# --- Aylik (ay-ay) CHAIN_SALES raporu yardimcisi -------------------------------
# rep_type=CHAIN_SALES icin zincir x ay matrisi uretir:
#   Аптечная сеть | <Ay> кол | <Ay> сумма | ... | Итого кол | Итого сумма
# YALNIZCA legacy sales_pharmacy (sales_date) aya gore gruplanir. Diger
# rep_type'lar bu fonksiyona hic ugramaz — mevcut toplam mantigi degismez.
_MONTH_RU = {
    1: "Янв", 2: "Фев", 3: "Мар", 4: "Апр", 5: "Май", 6: "Июн",
    7: "Июл", 8: "Авг", 9: "Сен", 10: "Окт", 11: "Ноя", 12: "Дек",
}


def _month_span(begin: str, end: str):
    """begin/end 'YYYY-MM-DD' -> sirali [(year, month), ...] listesi."""
    import datetime as _d
    bd = _d.datetime.strptime(begin, "%Y-%m-%d").date()
    ed = _d.datetime.strptime(end, "%Y-%m-%d").date()
    out = []
    y, m = bd.year, bd.month
    while (y < ed.year) or (y == ed.year and m <= ed.month):
        out.append((y, m))
        m += 1
        if m > 12:
            m = 1
            y += 1
    return out


# rep_type -> (sales_pharmacy grup kolonu, satir basligi). Aylik matriste
# satirlar bu alana gore gruplanir; sutunlar ay-ay. CHAIN_SALES disindaki
# tipler de artik ay-ay gosterilir (kullanici istegi).
_CHAIN_MONTHLY_COL = {
    "CHAIN_SALES":   ("main_group",   "Аптечная сеть"),
    "PRODUCT_SALES": ("product_Name", "Товар"),
    "ADDRESS_SALES": ("sales_reader", "Адрес"),
    "BRAND_SALES":   ("product_type", "Бренд"),
}
# BRAND_SALES icin legacy kod (SL/BN/OB) -> okunur etiket.
_CHAIN_MONTHLY_BRAND_LABEL = {"SL": "SOLGAR", "BN": "NATURES BOUNTY", "OB": "OTHER", "OS": "OTHER"}


def _chain_sales_monthly_report(*, rep_type="CHAIN_SALES", brand, country, chain,
                                city, product, medrep, begin, end,
                                stock_sales="SALES", country_in=None):
    """
    Aptek raporu — ay-ay (aylik) matris. {columns, rows, total_rows} dondurur.
    rows: her grup degeri (zincir/urun/adres/brand) bir satir; her ay icin
    [kol, сумма]; sonda Итого. Grup alani rep_type'a gore secilir.

    stock_sales: 'SALES' (varsayilan) satis kolonlarini (sales_count/
    sales_amount) toplar; 'STOCK' stok kolonlarini (remaining_count/
    remaining_amount) toplar ve yalnizca stok>0 satirlari sayar.
    """
    is_stock = (str(stock_sales or "SALES").strip().upper() == "STOCK")
    cnt_col = "remaining_count" if is_stock else "sales_count"
    amt_col = "remaining_amount" if is_stock else "sales_amount"
    group_col, group_title = _CHAIN_MONTHLY_COL.get(
        rep_type, _CHAIN_MONTHLY_COL["CHAIN_SALES"])
    months = _month_span(begin, end)  # [(y, m), ...]
    # grup degeri -> {(y,m): [kol, сумма]}
    data: dict = {}

    def _slot(ch, ym):
        d = data.setdefault(ch or "", {})
        return d.setdefault(ym, [0, 0])

    # NOT: Rapor YALNIZCA legacy sales_pharmacy'den okur. sales_record sadece
    # yukleme onizleme tamponudur (onaylaninca sales_pharmacy'ye yazilir ve
    # taslak silinir); ikisini birden saymak cift sayima yol aciyordu
    # ( or. FARMADOM 282 -> 781). Bu yuzden sales_record kismi kaldirildi.

    # ---- legacy sales_pharmacy verisi, aya gore ----
    from django.db import connections
    import datetime as _d
    _b2legacy = {"SOLGAR": "SL", "BOUNTY": "BN", "OTHER": "OB"}
    where = ["sales_date >= %s", "sales_date < %s"]
    try:
        end_x = (_d.datetime.strptime(end, "%Y-%m-%d") + _d.timedelta(days=1)).strftime("%Y-%m-%d")
    except ValueError:
        end_x = end
    params = [begin, end_x]
    if brand:
        where.append("product_type = %s"); params.append(_b2legacy.get(brand, brand))
    if country:
        where.append("country = %s"); params.append(country)
    elif country_in:
        # Kullanici-bazli COKLU ulke kisiti (orn. Russia+Belarus): tek ulke
        # secilmediyse, kullanicinin izinli ulkeleriyle sinirla. (29.12.2026:
        # coklu-ulke kisitli kullanici 'Все страны' secince baska ulkeleri
        # goruyordu — artik country IN (...) ile kisitlanir.)
        _ph = ", ".join(["%s"] * len(country_in))
        where.append(f"country IN ({_ph})"); params.extend(list(country_in))
    if chain:
        where.append("main_group = %s"); params.append(chain)
    if city:
        where.append("city = %s"); params.append(city)
    if product:
        where.append("product_Name = %s"); params.append(product)
    if medrep:
        where.append("sales_reader = %s"); params.append(medrep)
    if is_stock:
        # STOCK modu: yalnizca stok > 0 satirlar.
        where.append("remaining_count > 0")

    sql = (
        f"SELECT {group_col} AS ch, "
        "YEAR(sales_date) AS y, MONTH(sales_date) AS m, "
        f"COALESCE(SUM({cnt_col}),0) AS c, "
        f"COALESCE(SUM(CAST({amt_col} AS DECIMAL(14,2))),0) AS a "
        f"FROM solgar_tst.sales_pharmacy WHERE {' AND '.join(where)} "
        f"GROUP BY {group_col}, YEAR(sales_date), MONTH(sales_date)"
    )
    _is_brand = (rep_type == "BRAND_SALES")
    try:
        with connections["refdb"].cursor() as cur:
            cur.execute(sql, params)
            for ch, y, m, c, a in cur.fetchall():
                if y is None or m is None:
                    continue
                # BRAND_SALES: legacy kod (SL/BN/OB) -> okunur etiket.
                key = ch
                if _is_brand:
                    key = _CHAIN_MONTHLY_BRAND_LABEL.get(
                        (ch or "").strip().upper(), ch)
                slot = _slot(key, (int(y), int(m)))
                slot[0] += int(c or 0)
                slot[1] += float(a or 0)
    except Exception:
        # legacy kaynak erisilemezse sadece yeni veriyle devam et.
        pass

    # ---- columns ----
    columns = [group_title]
    for (y, m) in months:
        label = f"{_MONTH_RU.get(m, m)} {y}"
        columns.append(f"{label} кол")
        columns.append(f"{label} сумма")
    columns += ["Итого кол", "Итого сумма"]

    # ---- rows (zincir basina, Итого кол'a gore azalan) ----
    rows = []
    for ch in data.keys():
        per = data[ch]
        tot_c = 0
        tot_a = 0.0
        row = [ch]
        for ym in months:
            c, a = per.get(ym, [0, 0])
            row.append(_json_safe(c))
            row.append(_json_safe(a))
            tot_c += c
            tot_a += a
        row.append(_json_safe(tot_c))
        row.append(_json_safe(tot_a))
        rows.append((tot_c, row))
    rows.sort(key=lambda t: t[0], reverse=True)
    rows = [r for _, r in rows]

    return {"columns": columns, "rows": rows, "total_rows": len(rows)}


_CHAIN_REPORT_GROUPS = {
    "CHAIN_SALES": ["chain_name"],
    "PRODUCT_SALES": ["product_name"],
    "ADDRESS_SALES": ["salesreader"],
    "BRAND_SALES": ["brand"],
}

_CHAIN_REPORT_LABELS = {
    "chain_name": "Аптечная сеть",
    "city": "Город",
    "product_name": "Товар",
    "salesreader": "Адрес",
    "brand": "Бренд",
    "subgroup": "Подгруппа",
    "main_group": "Основная группа",
}

_CHAIN_REPORT_TYPES = [
    {"value": "BRAND_SALES", "label": "BRAND_SALES"},
    {"value": "CHAIN_SALES", "label": "CHAIN_SALES"},
    {"value": "PRODUCT_SALES", "label": "PRODUCT_SALES"},
    {"value": "ADDRESS_SALES", "label": "ADDRESS_SALES"},
]


@api_view(["GET"])
@permission_classes([HasScreen("CHAIN_REPORT")])
def chain_sales_report_api(request):
    """
    Eczane (aptechnoy seti) gorumtuleme raporu - report turleri.
    run=1 ile SalesRecord'u filtreleyip gruplar, count+amount toplar.

    Query params:
      run=1, rep_type, brand (SOLGAR/BOUNTY/OTHER), country, chain (chain_name),
      city, product (product_name), medrep (salesreader), begin, end (YYYY-MM-DD)

    Response:
      {options: {rep_types, brands}, report: {columns, rows, total_rows}, error}
    """
    from django.db.models import Sum
    from .models import SalesRecord

    rep_type = (request.GET.get("rep_type") or "BRAND_SALES").strip()
    brand = (request.GET.get("brand") or "").strip()
    country = (request.GET.get("country") or "").strip()
    chain = (request.GET.get("chain") or "").strip()
    city = (request.GET.get("city") or "").strip()
    product = (request.GET.get("product") or "").strip()
    medrep = (request.GET.get("medrep") or "").strip()
    begin = (request.GET.get("begin") or "").strip()
    end = (request.GET.get("end") or "").strip()
    # SALES (default) / STOCK. STOCK secilince rapor stok (remaining) toplar.
    stock_sales = (request.GET.get("stock_sales") or "SALES").strip().upper()
    if stock_sales not in ("SALES", "STOCK"):
        stock_sales = "SALES"

    # Ulke kisiti (kullanici-bazli). 29.12.2026 duzeltmesi: eskiden yalnizca
    # "tek ulke kisiti" (len==1) ya da "kullanici bir ulke secmisse" ele
    # aliniyordu; COKLU ulke kisitli (orn. Russia+Belarus) kullanici 'Все
    # страны' secince HICBIR kisit uygulanmiyor, Kazakistan dahil hepsini
    # goruyordu. Artik:
    #   - tek ulke kisiti    -> country'yi ez.
    #   - kullanici bir ulke sectiyse + izinliyse o ulke; izinsizse -> hata.
    #   - coklu kisit + ulke secilmedi -> _country_in = izinli ulke listesi.
    _country_in = None
    _cmode, _ccountries = _user_country_filter(request.user)
    if _cmode == "only" and len(_ccountries) == 1:
        country = _ccountries[0]
    elif _cmode in ("only", "except"):
        if country:
            if not _user_may_see_country(request.user, country):
                return Response({
                    "options": {"rep_types": _CHAIN_REPORT_TYPES, "brands": [
                        {"value": "SOLGAR", "label": "SOLGAR"},
                        {"value": "BOUNTY", "label": "NATURES BOUNTY"},
                        {"value": "OTHER", "label": "OTHER"},
                    ]},
                    "report": {"columns": [], "rows": [], "total_rows": 0},
                    "error": "У вас нет доступа к данным по выбранной стране.",
                })
        else:
            # Ulke secilmedi: 'only' -> izinli ulkelerle sinirla; 'except' ->
            # haric ulkeleri raporda ele (country_not_in icin ileride; simdilik
            # 'only' coklu durumu ele aliyoruz, en yaygin kullanim bu).
            if _cmode == "only" and _ccountries:
                _country_in = list(_ccountries)

    report = None
    error = ""

    if request.GET.get("run"):
        try:
            group = _CHAIN_REPORT_GROUPS.get(rep_type)
            if not group:
                raise ValueError(f"Bilinmeyen rapor tipi: {rep_type}")

            # TUM rep_type'lar ay-ay (aylik) matris gosterir (kullanici istegi).
            # Grup alani rep_type'a gore secilir (_CHAIN_MONTHLY_COL). Eski
            # duz-toplam blogu artik calismaz (asagisi erisilmez kalir).
            _brands_opt = [
                {"value": "SOLGAR", "label": "SOLGAR"},
                {"value": "BOUNTY", "label": "NATURES BOUNTY"},
                {"value": "OTHER", "label": "OTHER"},
            ]
            _rng_err = _date_range_error(begin, end, 6)
            if _rng_err:
                return Response({
                    "options": {"rep_types": _CHAIN_REPORT_TYPES, "brands": _brands_opt},
                    "report": None, "error": _rng_err,
                })
            if not (begin and end):
                return Response({
                    "options": {"rep_types": _CHAIN_REPORT_TYPES, "brands": _brands_opt},
                    "report": {"columns": [], "rows": [], "total_rows": 0},
                    "error": "",
                    "message": "Выберите период (дата с и дата по) для формирования отчёта.",
                })
            report = _chain_sales_monthly_report(
                rep_type=rep_type,
                brand=brand, country=country, chain=chain, city=city,
                product=product, medrep=medrep, begin=begin, end=end,
                stock_sales=stock_sales, country_in=_country_in,
            )
            return Response({
                "options": {"rep_types": _CHAIN_REPORT_TYPES, "brands": _brands_opt},
                "report": report,
                "error": "",
            })

            # Tarih araligi limiti: aptek raporlari max 6 ay.
            _rng_err = _date_range_error(begin, end, 6)
            if _rng_err:
                return Response({
                    "options": {
                        "rep_types": _CHAIN_REPORT_TYPES,
                        "brands": [
                            {"value": "SOLGAR", "label": "SOLGAR"},
                            {"value": "BOUNTY", "label": "NATURES BOUNTY"},
                            {"value": "OTHER", "label": "OTHER"},
                        ],
                    },
                    "report": None, "error": _rng_err,
                })

            # Tarih araligi ZORUNLU — legacy sales_pharmacy (45M) filtresiz
            # taranmaz. begin+end yoksa bos rapor + bilgi mesaji.
            if not (begin and end):
                report = {"columns": [], "rows": [], "total_rows": 0}
                return Response({
                    "options": {
                        "rep_types": _CHAIN_REPORT_TYPES,
                        "brands": [
                            {"value": "SOLGAR", "label": "SOLGAR"},
                            {"value": "BOUNTY", "label": "NATURES BOUNTY"},
                            {"value": "OTHER", "label": "OTHER"},
                        ],
                    },
                    "report": report,
                    "error": "",
                    "message": "Выберите период (дата с и дата по) для формирования отчёта.",
                })

            # NOT: Rapor YALNIZCA legacy sales_pharmacy'den okur. sales_record
            # sadece yukleme onizleme tamponudur (onaylaninca sales_pharmacy'ye
            # yazilir, taslak silinir); ikisini birden saymak cift sayima yol
            # aciyordu (or. FARMADOM 282 -> 781). sales_record kismi kaldirildi.
            # grup anahtari -> [count, amount] birikimli sozluk
            combined: dict = {}

            # ---- legacy sales_pharmacy verisi ----
            # Her rapor tipinin legacy'deki grup kolonu.
            _LEGACY_GROUP_COL = {
                "CHAIN_SALES": "main_group",
                "PRODUCT_SALES": "product_Name",
                "ADDRESS_SALES": "sales_reader",
                "BRAND_SALES": "product_type",
            }
            legacy_col = _LEGACY_GROUP_COL.get(rep_type)
            if legacy_col:
                from django.db import connections
                import datetime as _d
                # brand: API SOLGAR/BOUNTY -> legacy SL/BN
                _b2legacy = {"SOLGAR": "SL", "BOUNTY": "BN", "OTHER": "OB"}
                _legacy2label = {"SL": "SOLGAR", "BN": "BOUNTY", "OB": "OTHER"}

                where = ["sales_date >= %s", "sales_date < %s"]
                # end'i gun-sonu dahil et (ertesi gun, exclusive)
                try:
                    end_dt = _d.datetime.strptime(end, "%Y-%m-%d") + _d.timedelta(days=1)
                    end_x = end_dt.strftime("%Y-%m-%d")
                except ValueError:
                    end_x = end
                params = [begin, end_x]
                if brand:
                    where.append("product_type = %s")
                    params.append(_b2legacy.get(brand, brand))
                if country:
                    where.append("country = %s")
                    params.append(country)
                else:
                    # Secili ulke yoksa kullanici-bazli coklu ulke kisiti.
                    _csql, _cparams = _country_sql_clause(request.user, "country")
                    if _csql:
                        where.append(_csql)
                        params.extend(_cparams)
                if chain:
                    where.append("main_group = %s")
                    params.append(chain)
                if city:
                    where.append("city = %s")
                    params.append(city)
                if product:
                    where.append("product_Name = %s")
                    params.append(product)
                if medrep:
                    where.append("sales_reader = %s")
                    params.append(medrep)

                sql = (
                    f"SELECT {legacy_col} AS k, "
                    "COALESCE(SUM(sales_count),0), "
                    "COALESCE(SUM(CAST(sales_amount AS DECIMAL(14,2))),0) "
                    f"FROM solgar_tst.sales_pharmacy WHERE {' AND '.join(where)} "
                    f"GROUP BY {legacy_col}"
                )
                with connections["refdb"].cursor() as cur:
                    cur.execute(sql, params)
                    for k, cnt, amt in cur.fetchall():
                        # BRAND_SALES: legacy kodu (SL/BN) -> etiket (SOLGAR/BOUNTY)
                        if rep_type == "BRAND_SALES":
                            k = _legacy2label.get(k, k or "")
                        key = (k or "",)
                        combined.setdefault(key, [0, 0])
                        combined[key][0] += int(cnt or 0)
                        combined[key][1] += amt or 0

            # ---- birlesik sonucu satirlara dok ----
            columns = [_CHAIN_REPORT_LABELS.get(g, g) for g in group] + ["Кол-во", "Сумма"]
            rows = []
            for key in sorted(combined.keys(), key=lambda t: tuple(str(x) for x in t)):
                row = list(key)
                row.append(_json_safe(combined[key][0]))
                row.append(_json_safe(combined[key][1]))
                rows.append(row)

            report = {"columns": columns, "rows": rows, "total_rows": len(rows)}
        except Exception as exc:
            error = f"Ошибка отчета: {exc}"

    return Response({
        "options": {
            "rep_types": _CHAIN_REPORT_TYPES,
            "brands": [
                {"value": "SOLGAR", "label": "SOLGAR"},
                {"value": "BOUNTY", "label": "NATURES BOUNTY"},
                {"value": "OTHER", "label": "OTHER"},
            ],
        },
        "report": report,
        "error": error,
    })


# ==================== Güvenlik Paneli (Security Dashboard) ====================
# Sadece superuser/is_staff erisebilir (IsSuperOrStaff). Verinin kaynagi:
#   - accounts.LoginLog  -> giris / cikis / BASARISIZ giris olaylari
#   - accounts.ActivityLog -> kim neyi degistirdi/sildi/yukledi
# Panel salt-okunur; hicbir sey degistirmez.

@api_view(["GET"])
@permission_classes([IsSuperOrStaff])
def security_dashboard_api(request):
    """Guvenlik paneli verisi.

    Query params (opsiyonel):
      hours   : son kac saatlik pencere (varsayilan 24)
      fail_window_min : ayni IP/kullanici icin "coklu basarisiz deneme"
                        penceresi, dakika (varsayilan 15)
      fail_threshold  : o pencerede kac basarisiz deneme uyari sayilir
                        (varsayilan 5)
      limit   : her listede en fazla kac satir (varsayilan 50)

    Response:
      {
        summary: {failed_24h, logins_24h, suspicious_count, window_hours},
        suspicious: [{key, kind, username, ip, count, last_ts}],
        recent_failed: [{username, ip, user_agent, ts}],
        recent_logins: [{username, ip, user_agent, ts}],
        recent_activity: [{username, action, action_label, screen, path, detail, ip, ts}],
        error: ""
      }
    """
    import datetime as _d
    from collections import defaultdict
    from django.utils import timezone
    from accounts.models import LoginLog, ActivityLog

    def _int(name, default):
        try:
            return int(request.GET.get(name) or default)
        except (TypeError, ValueError):
            return default

    hours = max(1, min(_int("hours", 24), 24 * 30))       # 1 saat .. 30 gun
    fail_window_min = max(1, min(_int("fail_window_min", 15), 24 * 60))
    fail_threshold = max(2, min(_int("fail_threshold", 5), 1000))
    limit = max(1, min(_int("limit", 50), 500))

    now = timezone.now()
    since = now - _d.timedelta(hours=hours)
    fail_since = now - _d.timedelta(minutes=fail_window_min)

    def _uname(log):
        # Basarili girislerde user dolu; basarisizda user bos olabilir ->
        # denenen kullanici adini goster.
        if getattr(log, "user_id", None) and log.user:
            return log.user.get_username()
        return log.username_tried or "—"

    def _ts(dt):
        try:
            return timezone.localtime(dt).strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            return str(dt)

    error = ""
    summary = {
        "failed_24h": 0, "logins_24h": 0,
        "suspicious_count": 0, "window_hours": hours,
    }
    suspicious = []
    recent_failed = []
    recent_logins = []
    recent_activity = []

    try:
        FAILED = LoginLog.EventType.LOGIN_FAILED
        LOGIN = LoginLog.EventType.LOGIN

        # ---- Ozet sayilar ----
        summary["failed_24h"] = LoginLog.objects.filter(
            event_type=FAILED, timestamp__gte=since
        ).count()
        summary["logins_24h"] = LoginLog.objects.filter(
            event_type=LOGIN, timestamp__gte=since
        ).count()

        # ---- Coklu basarisiz deneme (son fail_window_min dakika) ----
        # Hem IP hem denenen kullanici adina gore grupla; esigi asanlar uyari.
        by_ip = defaultdict(lambda: [0, None])        # ip -> [count, last_ts]
        by_user = defaultdict(lambda: [0, None])      # uname -> [count, last_ts]
        fail_qs = LoginLog.objects.filter(
            event_type=FAILED, timestamp__gte=fail_since
        ).order_by("-timestamp")
        for lg in fail_qs.select_related("user")[:5000]:
            ipk = lg.ip_address or "—"
            uk = _uname(lg)
            if by_ip[ipk][1] is None:
                by_ip[ipk][1] = lg.timestamp
            by_ip[ipk][0] += 1
            if by_user[uk][1] is None:
                by_user[uk][1] = lg.timestamp
            by_user[uk][0] += 1

        for ipk, (cnt, last_ts) in by_ip.items():
            if cnt >= fail_threshold and ipk != "—":
                suspicious.append({
                    "key": f"ip:{ipk}", "kind": "ip",
                    "username": "", "ip": ipk,
                    "count": cnt, "last_ts": _ts(last_ts),
                })
        for uk, (cnt, last_ts) in by_user.items():
            if cnt >= fail_threshold and uk != "—":
                suspicious.append({
                    "key": f"user:{uk}", "kind": "user",
                    "username": uk, "ip": "",
                    "count": cnt, "last_ts": _ts(last_ts),
                })
        suspicious.sort(key=lambda r: r["count"], reverse=True)
        summary["suspicious_count"] = len(suspicious)

        # ---- Son basarisiz girisler ----
        for lg in LoginLog.objects.filter(
            event_type=FAILED, timestamp__gte=since
        ).select_related("user").order_by("-timestamp")[:limit]:
            recent_failed.append({
                "username": _uname(lg),
                "ip": lg.ip_address or "—",
                "user_agent": lg.user_agent or "",
                "ts": _ts(lg.timestamp),
            })

        # ---- Son basarili girisler ----
        for lg in LoginLog.objects.filter(
            event_type=LOGIN, timestamp__gte=since
        ).select_related("user").order_by("-timestamp")[:limit]:
            recent_logins.append({
                "username": _uname(lg),
                "ip": lg.ip_address or "—",
                "user_agent": lg.user_agent or "",
                "ts": _ts(lg.timestamp),
            })

        # ---- Son kritik aktiviteler (degistirme / silme) ----
        action_labels = dict(ActivityLog.ACTION_CHOICES)
        for ac in ActivityLog.objects.filter(
            action_type__in=["UPDATE", "DELETE"], timestamp__gte=since
        ).select_related("user").order_by("-timestamp")[:limit]:
            recent_activity.append({
                "username": ac.user.get_username() if ac.user_id else "—",
                "action": ac.action_type,
                "action_label": action_labels.get(ac.action_type, ac.action_type),
                "screen": ac.screen or "",
                "path": ac.path or "",
                "detail": ac.detail or "",
                "ip": ac.ip_address or "—",
                "ts": _ts(ac.timestamp),
            })
    except Exception as exc:
        error = f"Ошибка панели безопасности: {exc}"

    return Response({
        "summary": summary,
        "suspicious": suspicious,
        "recent_failed": recent_failed,
        "recent_logins": recent_logins,
        "recent_activity": recent_activity,
        "error": error,
    })


# ============================================================================
# TERRITORY MANAGER DASHBOARD
# ----------------------------------------------------------------------------
# Sadece access_level.name == "territory_manager" (admin panelde 'territory_
# manager', rank 50) kullanicilar icindir. Alt alta 4 tablo:
#   1) Region · Category · Активность · Кол-во   (bolge kirilimli)
#   2) Медреп · Category · Активность · Кол-во   (medrep kirilimli)
#   3) Активность · Кол-во                        (district geneli toplam)
#   4) Category · Кол-во                          (kategori geneli)
# Kol-vo = ECZANE adedi (satis yok). Kaynak: pharmacy_data_solgar +
# pharmacy_data_bounty (status=1), Django ORM values().annotate(Count).
# Her iki marka (Solgar + Nature's Bounty); brand filtresiyle daraltilabilir.
# Aktivnost'un ucu de gosterilir (Актив / Не Актив / Закрыта).
#
# KAPSAM (scope): kullanicinin allowed_districts + allowed_regions alanlari.
# district'ler solgar_address_group uzerinden region listesine cevrilir, sonra
# eczaneler REGION ile filtrelenir (region kolonu her iki pharmacy tablosunda
# da guvenilir dolu; district kolonu her zaman dolu olmayabilir). Kapsam
# BOS ise (hicbir district/region atanmamis) ve kullanici staff DEGILSE veri
# gosterilmez (guvenlik: kapsamsiz TM her seyi gormesin). is_staff tumunu gorur.
# ============================================================================

def _tm_is_territory_manager(user) -> bool:
    """access_level.name (buyuk/kucuk duyarsiz) territory manager mi?

    'territory_manager' ya da ulke ekli varyantlari ('territory_manager_kazakhstan',
    'territory_manager_russia', ...) hepsi TM sayilir (25.12.2026). Boylece
    ulke-bazli TM rolleri de Аптек/Врач sayfalarinda Мед.представитель ve
    Регион/Город alanlarini serbest secebilir (medrep gibi kilitlenmez)."""
    level = getattr(user, "access_level", None)
    name = (getattr(level, "name", "") or "").strip().lower()
    return name == "territory_manager" or name.startswith("territory_manager_")


def _tm_scope_regions(user):
    """Kullanicinin kapsamindaki REGION listesi (set). allowed_regions dogrudan;
    allowed_districts -> solgar_address_group'tan o district'lerin region'lari.
    Donen deger:
      None  -> kapsam SINIRSIZ (is_staff): tum veriyi gor.
      set() (bos) -> kapsam yok: veri gosterme.
      {..}  -> yalniz bu region'lar.
    """
    from django.db import connections

    if getattr(user, "is_staff", False):
        return None  # sinirsiz

    regions = set()
    for r in (getattr(user, "allowed_regions", None) or []):
        r = (str(r) or "").strip()
        if r:
            regions.add(r)

    districts = [(str(d) or "").strip() for d in (getattr(user, "allowed_districts", None) or [])]
    districts = [d for d in districts if d]
    if districts:
        # district -> region (solgar_address_group). refdb baglantisi.
        placeholders = ",".join(["%s"] * len(districts))
        sql = (
            "SELECT DISTINCT region FROM solgar_tst.solgar_address_group "
            "WHERE district IN (" + placeholders + ") "
            "AND region IS NOT NULL AND region <> ''"
        )
        try:
            with connections["refdb"].cursor() as cur:
                cur.execute(sql, districts)
                for row in cur.fetchall():
                    v = (row[0] or "").strip()
                    if v:
                        regions.add(v)
        except Exception:
            # address_group okunamazsa district'leri yok say; region'lar kalir.
            pass

    return regions


def _tm_pharmacy_querysets(brand=""):
    """Kapsama alinacak pharmacy modellerini dondur (status=1 filtreli qs listesi).
    brand bos -> ikisi; 'SOLGAR'/'BOUNTY' -> yalniz biri. Her eleman
    (brand_label, queryset)."""
    from .models import PharmacySolgar, PharmacyBounty

    b = (brand or "").strip().upper()
    out = []
    if b in ("", "SOLGAR", "SL", "OBF"):
        out.append(("SOLGAR", PharmacySolgar.objects.filter(status=1)))
    if b in ("", "BOUNTY", "NATURES BOUNTY", "NATURE'S BOUNTY", "BN"):
        out.append(("BOUNTY", PharmacyBounty.objects.filter(status=1)))
    if not out:  # taninmayan brand -> ikisi
        out = [
            ("SOLGAR", PharmacySolgar.objects.filter(status=1)),
            ("BOUNTY", PharmacyBounty.objects.filter(status=1)),
        ]
    return out


def _tm_apply_filters(qs, scope_regions, region, medrep, activeness, category, search):
    """Ortak filtreler. scope_regions: None=sinirsiz, set=yalniz bunlar."""
    from django.db.models import Q

    if scope_regions is not None:
        qs = qs.filter(region__in=list(scope_regions))
    if region:
        qs = qs.filter(region=region)
    if medrep:
        qs = qs.filter(marketing_staff=medrep)
    if activeness:
        qs = qs.filter(pharmacy_activeness=activeness)
    if category:
        qs = qs.filter(pharmacy_category=category)
    if search:
        qs = qs.filter(
            Q(region__icontains=search)
            | Q(marketing_staff__icontains=search)
            | Q(pharmacy_activeness__icontains=search)
            | Q(pharmacy_category__icontains=search)
        )
    return qs


def _tm_build_tables(scope_regions, brand, region, medrep, activeness, category, search):
    """4 tabloyu uretir. Her tablo {columns, rows}. Kol-vo = eczane adedi.
    Her iki markanin querysetleri uzerinde ayni gruplama yapilip toplanir
    (ayni (region,cat,act) iki tabloda da varsa adetler toplanir)."""
    from django.db.models import Count

    qsets = _tm_pharmacy_querysets(brand)

    # Ortak filtre uygulanmis querysetler
    filtered = [
        (lbl, _tm_apply_filters(qs, scope_regions, region, medrep,
                                activeness, category, search))
        for lbl, qs in qsets
    ]

    def _blank(v):
        v = (v or "").strip() if isinstance(v, str) else v
        return v or "—"

    # --- Tablo 1: Region · Category · Активность · Кол-во ---
    t1 = {}
    for _lbl, qs in filtered:
        rows = (qs.values("region", "pharmacy_category", "pharmacy_activeness")
                  .annotate(c=Count("id")))
        for r in rows:
            key = (_blank(r["region"]), _blank(r["pharmacy_category"]),
                   _blank(r["pharmacy_activeness"]))
            t1[key] = t1.get(key, 0) + r["c"]
    t1_rows = sorted(([k[0], k[1], k[2], v] for k, v in t1.items()),
                     key=lambda x: (x[0], x[1], x[2]))

    # --- Tablo 2: Медреп · Category · Активность · Кол-во ---
    t2 = {}
    for _lbl, qs in filtered:
        rows = (qs.values("marketing_staff", "pharmacy_category", "pharmacy_activeness")
                  .annotate(c=Count("id")))
        for r in rows:
            key = (_blank(r["marketing_staff"]), _blank(r["pharmacy_category"]),
                   _blank(r["pharmacy_activeness"]))
            t2[key] = t2.get(key, 0) + r["c"]
    t2_rows = sorted(([k[0], k[1], k[2], v] for k, v in t2.items()),
                     key=lambda x: (x[0], x[1], x[2]))

    # --- Tablo 3: Активность · Кол-во (district geneli) ---
    t3 = {}
    for _lbl, qs in filtered:
        rows = qs.values("pharmacy_activeness").annotate(c=Count("id"))
        for r in rows:
            key = _blank(r["pharmacy_activeness"])
            t3[key] = t3.get(key, 0) + r["c"]
    t3_rows = sorted(([k, v] for k, v in t3.items()), key=lambda x: x[0])

    # --- Tablo 4: Category · Кол-во ---
    t4 = {}
    for _lbl, qs in filtered:
        rows = qs.values("pharmacy_category").annotate(c=Count("id"))
        for r in rows:
            key = _blank(r["pharmacy_category"])
            t4[key] = t4.get(key, 0) + r["c"]
    t4_rows = sorted(([k, v] for k, v in t4.items()), key=lambda x: x[0])

    return {
        "by_region": {
            "columns": ["Регион", "Категория", "Активность", "Кол-во"],
            "rows": t1_rows,
        },
        "by_medrep": {
            "columns": ["Медреп", "Категория", "Активность", "Кол-во"],
            "rows": t2_rows,
        },
        "by_activeness": {
            "columns": ["Активность", "Кол-во"],
            "rows": t3_rows,
        },
        "by_category": {
            "columns": ["Категория", "Кол-во"],
            "rows": t4_rows,
        },
    }


def _tm_filter_options(scope_regions, brand):
    """Dashboard filtre dropdownlari: region, medrep, activeness, category.
    Yalniz kapsam icindeki distinct degerler. (brand bos ise ikisinden de.)"""
    qsets = _tm_pharmacy_querysets(brand)
    regions, medreps, acts, cats = set(), set(), set(), set()
    for _lbl, qs in qsets:
        if scope_regions is not None:
            qs = qs.filter(region__in=list(scope_regions))
        for v in qs.exclude(region__isnull=True).exclude(region="").values_list("region", flat=True).distinct():
            if v and v.strip():
                regions.add(v.strip())
        for v in qs.exclude(marketing_staff__isnull=True).exclude(marketing_staff="").values_list("marketing_staff", flat=True).distinct():
            if v and v.strip():
                medreps.add(v.strip())
        for v in qs.exclude(pharmacy_activeness__isnull=True).exclude(pharmacy_activeness="").values_list("pharmacy_activeness", flat=True).distinct():
            if v and v.strip():
                acts.add(v.strip())
        for v in qs.exclude(pharmacy_category__isnull=True).exclude(pharmacy_category="").values_list("pharmacy_category", flat=True).distinct():
            if v and v.strip():
                cats.add(v.strip())
    return {
        "regions": sorted(regions),
        "medreps": sorted(medreps),
        "activenesses": sorted(acts),
        "categories": sorted(cats),
    }


@api_view(["GET"])
@permission_classes([HasScreen("TM_DASHBOARD")])
def territory_manager_dashboard_api(request):
    """Territory manager dashboard: 4 tablo + filtre secenekleri.

    Query params (hepsi opsiyonel):
      brand       '' | SOLGAR | BOUNTY  (bos = ikisi)
      region, medrep, activeness, category   (filtre)
      search      tum tablolarda arama

    Erisim: TM_DASHBOARD ekranina sahip AccessLevel (admin panelde
    territory_manager level'ina atanir) veya superuser. Kapsamsiz
    (district/region atanmamis) kullanici icin bos veri + uyari doner.
    """
    user = request.user

    brand = (request.GET.get("brand") or "").strip()
    region = (request.GET.get("region") or "").strip()
    medrep = (request.GET.get("medrep") or "").strip()
    activeness = (request.GET.get("activeness") or "").strip()
    category = (request.GET.get("category") or "").strip()
    search = (request.GET.get("search") or "").strip()

    scope_regions = _tm_scope_regions(user)

    # Kapsam yok (bos set) ve staff degil -> veri gosterme.
    scope_empty = (scope_regions is not None and len(scope_regions) == 0)
    warning = ""
    if scope_empty:
        warning = ("Для вашей учётной записи не задана территория "
                   "(округа/регионы). Обратитесь к администратору.")
        empty_tables = {
            "by_region": {"columns": ["Регион", "Категория", "Активность", "Кол-во"], "rows": []},
            "by_medrep": {"columns": ["Медреп", "Категория", "Активность", "Кол-во"], "rows": []},
            "by_activeness": {"columns": ["Активность", "Кол-во"], "rows": []},
            "by_category": {"columns": ["Категория", "Кол-во"], "rows": []},
        }
        return Response({
            "tables": empty_tables,
            "options": {"brands": ["SOLGAR", "BOUNTY"], "regions": [], "medreps": [],
                        "activenesses": [], "categories": []},
            "f": {"brand": brand, "region": region, "medrep": medrep,
                  "activeness": activeness, "category": category, "search": search},
            "warning": warning,
            "error": "",
        })

    try:
        tables = _tm_build_tables(scope_regions, brand, region, medrep,
                                  activeness, category, search)
        options = _tm_filter_options(scope_regions, brand)
    except Exception as exc:
        return Response({"error": f"Ошибка дашборда: {exc}"}, status=500)

    options["brands"] = ["SOLGAR", "BOUNTY"]
    return Response({
        "tables": tables,
        "options": options,
        "f": {"brand": brand, "region": region, "medrep": medrep,
              "activeness": activeness, "category": category, "search": search},
        "warning": warning,
        "error": "",
    })


def _tm_export_one(request, table_key, filename):
    """Dashboard API'sini ic cagiriyla calistirip SECILEN tablonun
    columns/rows'unu .xlsx'e cevirir (ekrandaki tabloyla birebir)."""
    http_req = getattr(request, "_request", request)
    try:
        resp = territory_manager_dashboard_api(http_req)
        data = getattr(resp, "data", None) or {}
    except Exception as exc:
        return Response({"error": f"Ошибка выгрузки: {exc}"}, status=500)
    if data.get("error"):
        return Response({"error": data["error"]}, status=getattr(resp, "status_code", 400))
    table = (data.get("tables") or {}).get(table_key) or {}
    return _rows_to_xlsx_response(table.get("columns", []), table.get("rows", []), filename)


@api_view(["GET"])
@permission_classes([HasScreen("TM_DASHBOARD")])
def tm_dashboard_export_region_api(request):
    return _tm_export_one(request, "by_region", "territory_po_regionam")


@api_view(["GET"])
@permission_classes([HasScreen("TM_DASHBOARD")])
def tm_dashboard_export_medrep_api(request):
    return _tm_export_one(request, "by_medrep", "territory_po_medrepam")


@api_view(["GET"])
@permission_classes([HasScreen("TM_DASHBOARD")])
def tm_dashboard_export_activeness_api(request):
    return _tm_export_one(request, "by_activeness", "territory_po_aktivnosti")


@api_view(["GET"])
@permission_classes([HasScreen("TM_DASHBOARD")])
def tm_dashboard_export_category_api(request):
    return _tm_export_one(request, "by_category", "territory_po_kategoriyam")

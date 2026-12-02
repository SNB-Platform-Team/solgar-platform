"""
Оборудование (ekipman) DEMO katalogu — promo must-have kontrolu + POS imidj
listeleri. Hepsi kodda sabit (demo); gorseller FRONTEND repo'sunda static olarak
durur, backend yalniz imidj ADLARINI ve must-have bilgisini bilir.

- EQUIPMENT_PROMOS: secilebilir promo (оборудование) listesi. Brand'e gore ayni
  (Olga: Solgar ve Bounty icin promo listesi ozdes).
- PROMO_REQUIRES_IMIDZH: promo 'must have имидж' mi? (solgar_cor.presence_image
  tablosunun presence_image=1 satirlarinin kodda sabit kopyasi). Olga:
  СТОЙКИ=Стойка, КОВРИК=Брендированный коврик AYNI sey. Eslesme normalize
  (buyuk harf + bosluk sadelestirme) ile yapilir; boylece 'СТОЙКИ'/'Стойка',
  'ПЛАКАТ'/'Плакат' gibi varyasyonlar tutar.
- POS_IMAGES_SL / POS_IMAGES_NB: brand'e gore secilebilecek imidj (POS gorseli)
  ADLARI. Frontend bu adlari gorsele cevirir (ad -> static dosya).
"""

from __future__ import annotations


def _norm(s: str) -> str:
    """Promo adini eslesme icin normalize et: buyuk harf, ic bosluklari tek
    bosluga indir, bas/son bosluk at. 'Брендированный' on eki ve tekil/cogul
    farki icin PROMO_ALIASES kullanilir (asagida)."""
    return " ".join((s or "").strip().upper().split())


# оборудование promo listesi (Solgar = Bounty, ozdes). Dropdown bu sirayla.
EQUIPMENT_PROMOS = [
    "3Д БАНКА",
    "АНТИКРАЖНЫЕ ВОРОТА",
    "КАТАЛОЖНИЦА",
    "КОВРИК",
    "КОРНЕР",
    "ЛАЙТБОКС",
    "ОСВЕЩЕНИЕ ВЫКЛАДКИ",
    "ПЛАКАТ",
    "ПУФИК",
    "РОЛЛ-АП",
    "СТОЙКИ",
    "ХАРДПОСТЕР",
]

# presence_image=1 (имидж ZORUNLU) olan promo'lar — normalize edilmis anahtarla.
# Bu, solgar_cor.presence_image tablosunun KODDAKI YEDEGIDIR. Asil kaynak artik
# DB (bkz. presence_rules); DB okunamazsa bu yedek kullanilir.
# presence_image=1 olanlar: Ролл-ап, Лайтбокс, Антикражные ворота, Плакат,
# Хардпостер, 3Д Банка.
_MUST_HAVE_NORM = {
    _norm("РОЛЛ-АП"),
    _norm("ЛАЙТБОКС"),
    _norm("АНТИКРАЖНЫЕ ВОРОТА"),
    _norm("ПЛАКАТ"),
    _norm("ХАРДПОСТЕР"),
    _norm("3Д БАНКА"),
}

# max_image_quantity yedegi (DB okunamazsa). solgar_cor.presence_image'den:
#   Антикражные ворота=2, Лайтбокс=2, Плакат=2, Хардпостер=2, 3Д Банка=1, Ролл-ап=1.
_MAX_IMIDZH_NORM = {
    _norm("АНТИКРАЖНЫЕ ВОРОТА"): 2,
    _norm("ЛАЙТБОКС"): 2,
    _norm("ПЛАКАТ"): 2,
    _norm("ХАРДПОСТЕР"): 2,
    _norm("3Д БАНКА"): 1,
    _norm("РОЛЛ-АП"): 1,
}

# outside_inside yedegi (DB okunamazsa): Размещение (улица/помещение) dropdown'u
# bu promo'da gosterilsin mi. presence_image'de outside_inside=1 olanlar.
_OUTSIDE_INSIDE_NORM = {
    _norm("АНТИКРАЖНЫЕ ВОРОТА"),
    _norm("ЛАЙТБОКС"),
    _norm("ПЛАКАТ"),
    _norm("ХАРДПОСТЕР"),
    _norm("3Д БАНКА"),
    _norm("РОЛЛ-АП"),
}

# Imidж adlarini tek alanda saklamak icin ayirici. 'ad1 || ad2'.
IMIDZH_SEP = " || "


# --- solgar_cor.presence_image CANLI okuma (asil kaynak) ---------------------
# Olga iki sutun ekledi: max_image_quantity (1 ekipmana en fazla kac имидж) ve
# outside_inside (Размещение dropdown'u gosterilsin mi, 1=evet). Bu kurallar
# artik DB'den okunur; Olga yeni promo ekleyince/degistirirce kod degismez.
# normalize(class) -> {"presence": int, "max": int, "outside": int}.
# DB okunamazsa (baglanti yok vs.) yukaridaki _*_NORM yedekleri kullanilir.
_PRESENCE_CACHE_KEY = "equip_presence_rules_v1"
_PRESENCE_CACHE_TTL = 900  # 15 dk


def _presence_rules_from_db():
    """solgar_cor.presence_image tablosunu normalize(class) -> kurallar dict'ine
    cevir. Hata olursa None (cagiran yedege duser)."""
    try:
        from django.db import connections
        with connections["refdb"].cursor() as cur:
            cur.execute(
                "SELECT class, presence_image, max_image_quantity, outside_inside "
                "FROM solgar_cor.presence_image WHERE status = 1"
            )
            rows = cur.fetchall()
    except Exception:
        return None
    out = {}
    for cls, presence, maxq, outside in rows:
        if not cls:
            continue
        out[_norm(cls)] = {
            "presence": int(presence or 0),
            "max": int(maxq or 0),
            "outside": int(outside or 0),
        }
    return out or None


def presence_rules():
    """presence_image kurallarini (cache'li) dondur. DB basarili -> DB; aksi
    halde kodtaki yedekten tureteni dondurur. Her zaman bir dict doner."""
    try:
        from django.core.cache import cache
        cached = cache.get(_PRESENCE_CACHE_KEY)
        if cached is not None:
            return cached
    except Exception:
        cache = None
    rules = _presence_rules_from_db()
    if rules is None:
        # Yedek: kodtaki _*_NORM kumelerinden tif bir dict uret.
        rules = {}
        for p in EQUIPMENT_PROMOS:
            k = _norm(p)
            rules[k] = {
                "presence": 1 if k in _MUST_HAVE_NORM else 0,
                "max": _MAX_IMIDZH_NORM.get(k, 1 if k in _MUST_HAVE_NORM else 0),
                "outside": 1 if k in _OUTSIDE_INSIDE_NORM else 0,
            }
    try:
        if cache is not None:
            cache.set(_PRESENCE_CACHE_KEY, rules, _PRESENCE_CACHE_TTL)
    except Exception:
        pass
    return rules


def _rule_for(promo: str) -> dict:
    """Bir promo'nun presence kurali. Normalize eslesme; bulunamazsa sifir kural."""
    return presence_rules().get(_norm(promo), {"presence": 0, "max": 0, "outside": 0})


def promo_requires_imidzh(promo: str) -> bool:
    """Bu promo 'must have имидж' mi? (presence_image=1). DB -> yedek."""
    return _rule_for(promo).get("presence", 0) == 1


def max_imidzh_for_promo(promo: str) -> int:
    """Bu promo icin secilebilecek EN FAZLA imidж sayisi (presence_image.
    max_image_quantity). must-have degilse 0. DB -> yedek."""
    r = _rule_for(promo)
    if r.get("presence", 0) != 1:
        return 0
    return int(r.get("max", 0)) or 1   # must-have ama max tanimsizsa en az 1


def promo_has_placement(promo: str) -> bool:
    """Bu promo icin Размещение (улица/помещение) dropdown'u gosterilsin mi
    (presence_image.outside_inside=1). DB -> yedek."""
    return _rule_for(promo).get("outside", 0) == 1


# Размещение (out_in) kodlari: Olga -> улица=1, помещение=2. Tek secim.
PLACEMENT_OUTSIDE = "1"   # работает на улицу
PLACEMENT_INSIDE = "2"    # работает на помещение
_VALID_PLACEMENTS = {PLACEMENT_OUTSIDE, PLACEMENT_INSIDE}


def clean_placement(value) -> str | None:
    """Frontend'den gelen yerlesim degerini dogrula. '1'/'2' -> aynen;
    gecersiz/bos -> None (corner_history'de NULL)."""
    s = str(value or "").strip()
    return s if s in _VALID_PLACEMENTS else None


def split_imidzh(imidzh: str) -> list[str]:
    """Saklanan imidж metnini ('ad1 || ad2') ayri adlara boler. Bos -> [].
    Tek imidж ise tek elemanli liste doner (ayirici yoksa metnin kendisi)."""
    s = (imidzh or "").strip()
    if not s:
        return []
    # '||' hem bosluklu (' || ') hem bosluksuz yazimi tolere et.
    return [p.strip() for p in s.split("||") if p.strip()]


def join_imidzh(names) -> str:
    """Imidж adi listesini tek alanda saklanacak metne birlestir."""
    clean = [str(n).strip() for n in (names or []) if str(n).strip()]
    return IMIDZH_SEP.join(clean)


# POS имидж adlari — SOLGAR (POS_SL). Frontend ad -> static gorsel esler.
POS_IMAGES_SL = [
    "Kангавитес, комплекс мультивитаминов и минералов",
    "Время позаботиться о своей красоте Кожа, ногти, волосы",
    "Глицинат магния",
    "Ежедневный заряд энергии Мультиван",
    "Комплекс коллагена и гиалуроновой кислоты",
    "Нейронутриентс",
    "Нужна энергия как у ребенка Цитрат магния",
    "Омега-комплекс из дикого океанического лосося",
    "Полина Аскери Антиоксидантная формула",
    "Полина Аскери Цитрат магния (порошок)",
    "Полина Аскери Эстер-С плюс витамин С 500 мг",
    "Порошок цитрат магния",
    "Тройная Омега-3 950 мг ЭПК и ДГК",
    "Хотите проверить свои физические способности Тройная Омега-3 950 мг ЭПК и ДГК",
    "Хотите фото без фильтров Кожа, ногти, волосы",
    "Цените золотые моменты Кангавитес, комплекс мультивитаминов и минералов",
    "Эстер-С с витамином С 500 мг",
]

# POS имидж adlari — NATURE'S BOUNTY (POS_NB).
POS_IMAGES_NB = [
    "Oмега-3 из морских водорослей",
    "Ацидофилус Пробиотик",
    "Гидролизованный коллаген с витамином С",
    "Глицинат магния",
    "Кальций Магний Цинк",
    "Коэнзим Q10 100 мг",
    "Мультидэй с экстрактом листьев зеленого чая",
    "Рыбий жир 1000 мг Омега-3",
    "Цитрат магния с витамином В6",
    "Эстер-С 500 мг",
]


def pos_images_for_brand(brand: str) -> list[str]:
    """Brand'e gore POS имидж ad listesi. BOUNTY -> NB, aksi -> SL."""
    b = (brand or "").strip().upper()
    if "BOUNTY" in b or b == "BN" or "NB" == b:
        return list(POS_IMAGES_NB)
    return list(POS_IMAGES_SL)


# E-posta alan adindan brand: @naturesbounty.* -> BOUNTY, aksi -> SOLGAR.
def brand_from_email(email: str) -> str:
    """Kullanicinin e-posta alan adindan brand belirle. Olga: Solgar hesaplari
    ornek@solgarvitamin.ru, Bounty hesaplari ornek@naturesbounty.ru."""
    e = (email or "").strip().lower()
    if "@naturesbounty" in e or "naturesbounty." in e:
        return "BOUNTY"
    return "SOLGAR"

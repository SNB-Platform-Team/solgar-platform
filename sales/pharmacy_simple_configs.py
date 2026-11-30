"""
SimpleVertical eczane config'leri (ExcelUpload.java UkVerticalSimpleParser
cagrilarindan otomatik cikarildi - TAM imza: last_column dahil).
"""
from .pharmacy_parser import PharmacyConfig, Layout


def _sv(company, product, pharmacy, count, amount, pharmacy_no, city,
        rem_count, rem_amount, last_column, pharmacy_prefix="", manufacturer=""):
    return PharmacyConfig(
        company=company, operation="SALES", layout=Layout.VERTICAL,
        product=product, pharmacy=pharmacy, count=count, amount=amount,
        pharmacy_no=pharmacy_no, city=city, remains_count=rem_count,
        remains_amount=rem_amount, last_column=last_column,
        pharmacy_prefix=pharmacy_prefix, manufacturer=manufacturer,
    )


SIMPLE_CONFIGS = {
    "AMAZON": _sv("AMAZON", 'Товар название', 'Аптека', 'Кол-vo товара', 'Сумма', '', '', '', '', 'Сумма'),
    "ATABAY": _sv("ATABAY", 'Номенклатура', 'Магазин', 'Количество', 'Сумма', '', '', '', '', 'Сумма'),
    "GG_APTEKA": _sv("GG_APTEKA", 'Товар название', 'Аптека', 'Кол-vo товара', 'Сумма', '', '', '', '', 'Сумма'),
    "KZ-TSETNAYA": _sv("KZ-TSETNAYA", 'Наименование модификации', 'Склад / аптека', 'Количество', '', '', '', '', '', 'Склад / аптека'),
    "APTEKA_NIZKIKH_TSEN": _sv("APTEKA_NIZKIKH_TSEN", 'Склад', 'Адрес', 'Продажи', '', '', '', 'Остаток на конец', '', 'Адрес'),
    "RAUZA": _sv("RAUZA", 'Товар название', 'Аптека', 'Продажа покупателю', 'Сумма Продажа покупателю', '', '', 'Остатки', 'Сумма Остатки', 'Сумма Продажа покупателю'),
    "APTEKA_SO_SKLADA": _sv("APTEKA_SO_SKLADA", 'Товар', 'Аптека', 'Продажи (шт)', '', '', '', 'Остаток', '', 'Остаток'),
    "ALLIANCE": _sv("ALLIANCE", 'Униф наименование скю', 'Адрес аптеки', 'Расход', 'Продажи Сумма', '', '', 'Остаток', 'Остаток Сумма', 'Остаток Сумма'),
    # DIKKAT: Excel basliklari KIRIL 'кол-во' (в-о). Onceki config LATIN 'кол-vo'
    # (v-o) ariyordu; tam-eslesme oldugu icin count/rem kolonlari HIC bulunamiyor,
    # miktarlar 0 geliyordu (Olga: 'Добрая октябрь — не распознаёт количества').
    # Dogru Kiril 'во' ile duzeltildi.
    "DOBRAYA": _sv("DOBRAYA", 'Название товара', 'Отдел', 'Продажи кол-во', '', '', '', 'Запасы кол-во', '', 'Запасы кол-во'),
    "APTEKARU_RB": _sv("APTEKARU_RB", 'Товар', 'Адрес', 'Продажи', '', '', '', '', '', 'Продажи'),
    "OXYMED": _sv("OXYMED", 'Товар', 'Аптека', 'Кол-во', '', '', '', '', '', 'Кол-во'),
    "TABLETKA": _sv("TABLETKA", 'Наименование', 'Аптека', 'Кол-во', '', '', '', 'Остатки', '', 'Остатки'),
    # STU (Olga 25.11.2026): marka URUN ADINDAN degil 'Производитель' sutunundan
    # belirlenmeli. Mayis 2026'da tek sheet'te (SL) hem Solgar hem Bounty urunu
    # vardi; bir Bounty urunu ("Бездрожжевой пиколинат хрома", uretici=Nature's
    # Bounty) urun adinda 'Bounty' gecmedigi icin yanlislikla Solgar sayiliyordu
    # (Solgar'da 1 fazla / Bounty'de 1 eksik). manufacturer='Производитель' ->
    # upload _brand() uretiye bakip dogru markayi verir.
    "STU": _sv("STU", 'Товар', 'Аптека', 'Кол-во', '', '', '', '', '', 'Кол-во', manufacturer='Производитель'),
    "AZERIMED": _sv("AZERIMED", 'Наименование', 'Адрес', 'Продажи кол-во', '', 'Номер Аптеки', '', '', '', 'Продажи кол-во'),
    "NATALI_PHARM": _sv("NATALI_PHARM", 'Наименование', 'Адрес', 'Количество (в базовых единицах)', '', '', '', '', '', 'Количество (в базовых единицах)'),
    "AKG": _sv("AKG", 'Наименование продукта|Наим.', 'Аптека (адрес)|адрес', 'Количество|ПРОДАЖИ', '', '', '', '', '', 'Количество|ПРОДАЖИ'),
    "FARMAKOPEYKA": _sv("FARMAKOPEYKA", 'Наименование ИРИС', 'Адрес', 'Количество в упак', 'Сумма в СИП', '', 'Город', '', '', 'Сумма в СИП'),
    "FARMATON": _sv("FARMATON", 'Фирма / Товар', '', 'Расход', '', '', '', '', '', 'Расход'),
    "SOSIALNAYA_APTEKA": _sv("SOSIALNAYA_APTEKA", 'продукт рус.', 'адрес в базе', 'Продажи (кол-во)', '', '', 'город', '', '', 'Продажи (кол-во)'),
    "VESTA": _sv("VESTA", 'продукт рус.', 'адрес в базе', 'Продажи (кол-во)', '', '', 'город', '', '', 'Продажи (кол-во)'),
    "VEK_JIVI": _sv("VEK_JIVI", 'Наименование', 'Аптека', 'Продажи кол-во упак.', 'Продажи в Розн с НДС', '', '', '', '', 'Продажи в Розн с НДС'),
    "VEK_FARMA": _sv("VEK_FARMA", 'Товар', 'Аптека', 'Кол-во', 'Сумма закупки с НДС', '', '', '', '', 'Сумма закупки с НДС'),
    "DOBRAYA_APTEKA": _sv("DOBRAYA_APTEKA", 'Товар', 'Фактический адрес', 'Количество продано, уп.', '', '', '', '', '', 'Количество продано, уп.'),
    "TSELITEL": _sv("TSELITEL", 'Название товара', 'Отдел', 'Количество', 'Сумма по закупке с НДС', '', '', '', '', 'Сумма по закупке с НДС'),
    "APTEKA_FORTE": _sv("APTEKA_FORTE", 'Наименование, SKU', 'Наименование и адрес аптечной организации', 'Количество', '', '', '', '', '', 'Количество'),
    "APTEKA_NA_KRASNOM": _sv("APTEKA_NA_KRASNOM", 'Название товара', 'Отдел', 'Кол-во', 'Цена закупки с НДС', '', '', '', '', 'Цена закупки с НДС'),
    "APTEKA313": _sv("APTEKA313", 'Наименование', 'Подразделение', 'Продано', '', '', '', '', '', 'Продано'),
    "VITAMED": _sv("VITAMED", 'Наименование', 'Аптека', 'Кол-во по расходу', '', '', '', '', '', 'Кол-во по расходу'),
    "APTECNYJ_MIR": _sv("APTECNYJ_MIR", 'Product', 'PharmacyAddress', 'Count', 'Amount', '', '', '', '', 'Amount'),
    "VOLGOFARM": _sv("VOLGOFARM", 'Наименование', 'Фактический адрес аптеки', 'Проданные упаковки', '', '', '', '', '', 'Проданные упаковки'),
    "SOSVEZDIE": _sv("SOSVEZDIE", 'Промотовар', 'Аптека(адрес)', 'Кол-во реализовано, уп', '', '', '', '', '', 'Кол-во реализовано, уп'),
    "OAS": _sv("OAS", 'Коммерческое наименование Список', 'Адрес', '', '', '', 'Город', '', '', 'Город'),
    "DEJURNAYA": _sv("DEJURNAYA", 'Название товара', 'Отдел', 'Кол-во', 'Сумма закупки с НДС', '', '', '', '', 'Сумма закупки с НДС'),
    "NIKA": _sv("NIKA", 'Название товара', 'Отдел', 'Продажи', '', '', '', '', '', 'Продажи'),
    "DM": _sv("DM", 'НАИМЕНОВАНИЕ ТОВАРА', 'АПТЕКА', 'ПРОДАЖИ уп.', 'ПРОДАЖИ СУММА ЗЦ руб, с НДС', '', '', '', '', 'ПРОДАЖИ СУММА ЗЦ руб, с НДС'),
    "VITA+": _sv("VITA+", 'Товар', 'Подразделение', 'Количество', 'Сумма пост.(с НДС)', '', '', '', '', 'Сумма пост.(с НДС)'),
    "MONASTIREV": _sv("MONASTIREV", 'Продукт', 'Аптека', 'Продажи', 'Цена ОПТ ср. взвеш.', '', '', 'Остатки на конец периода', '', 'Остатки на конец периода'),
    "VESNA": _sv("VESNA", 'Номенклатура (словарь)', 'Адрес', 'Кол-во', '', '', '', '', '', 'Адрес'),
    "KHABAROVSKAYA_FARMACIA": _sv("KHABAROVSKAYA_FARMACIA", 'Наименование ИРИС', 'Адрес', 'Количество в упак', 'Сумма в ценах закупки от первичных дист с НДС', '', 'Город', '', '', 'Сумма в ценах закупки от первичных дист с НДС'),
    "FARMAKOM": _sv("FARMAKOM", 'Товар', 'Аптека', 'Продажи (шт)', 'Продажи опт (тг)', '', '', '', '', 'Продажи опт (тг)'),
    "TSETNAYA": _sv("TSETNAYA", 'Товар', 'Аптека', 'Количество', '', '', 'Город', '', '', 'Количество'),
    "APTEKA_GROYP": _sv("APTEKA_GROYP", 'Товар', 'Адрес Аптеки', 'Количество реализ., уп', '', '', 'Город', '', '', 'Остаток кол-во'),
    "DOCTOR_VREMYA": _sv("DOCTOR_VREMYA", 'Товар', 'Аптека', 'Январь продажи|Февраль продажи|Март продажи|Апрель продажи|Май продажи|Июнь продажи|Июль продажи|Август продажи|Сентябрь продажи|Октябрь продажи|Ноябрь продажи|Декабрь продажи', '', '', '', '', '', 'Остаток'),
    "INLEK": _sv("INLEK", 'Наименование', 'Аптека', 'К-во', '', '', '', '', '', 'К-во'),
    "PLANET_ZDOROVIA": _sv("PLANET_ZDOROVIA", 'Товар', 'Аптека', 'Январь продажи|Февраль продажи|Март продажи|Апрель продажи|Май продажи|Июнь продажи|Июль продажи|Август продажи|Сентябрь продажи|Октябрь продажи|Ноябрь продажи|Декабрь продажи', '', '', '', '', '', 'Остаток'),
    "MFO": _sv("MFO", 'Номенклатура', 'Адрес грузополучателя', 'Продажи', '', '', 'Город', 'Остаток на конец периода', '', 'Остаток на конец периода'),
    "FARMADOM": _sv("FARMADOM", 'Номенклатура', 'Аптека', 'Продажи количество', '', '', '', '', '', 'Продажи количество'),
    "E-APTEKA": _sv("E-APTEKA", 'Товар', 'Склад', 'Продажи Кол-во', 'Продажи Себестоимость', '', '', '', '', 'Продажи Себестоимость'),
    # RAHMAT (Olga 25.11.2026): zincirde ADRES YOK (dosyada 'Адрес' sutunu yok,
    # sadece Наименование | Общ. Продажа | Остаток). Onceden pharmacy='Адрес' idi;
    # parser o basligi bulamayinca col=0'a (Наименование) dusuyor ve URUN ADINI
    # adres/eczane sanip oraya yaziyordu. pharmacy='' -> eczane alani BOS kalir.
    "RAHMAT": _sv("RAHMAT", 'Наименование', '', 'Общ. Продажа', '', '', '', 'Остаток', '', 'Остаток'),
    "NEVIS": _sv("NEVIS", 'Номенклатура', 'Адрес', 'Количество', '', 'Номер аптеки', '', '', '', 'Количество'),
    "VITA_TOMSK": _sv("VITA_TOMSK", 'Товар/Наименование', 'Склад/Название', 'Продажи по чекам/Кол-во(шт)', '', '', '', 'Остаток на конец периода шт.', '', 'Склад/Название'),
    "APTEKA24": _sv("APTEKA24", 'Название товара', 'Отдел', 'Количество', 'Сумма по закупке с НДС', '', '', '', '', 'Количество'),
    "FARMAGRANT": _sv("FARMAGRANT", 'Товар', 'Аптека', 'Кол-во', '', '', '', '', '', 'Кол-во'),
    "ZDRAV_CITY": _sv("ZDRAV_CITY", 'NAME_ES', 'ADDRESS', 'Кол-во', 'Сумма', 'KOD_CVP', '', '', '', 'Сумма'),
    "STOCK": _sv("STOCK", 'Продукт', 'Адрес', 'Продажи', 'СумПроизв', '', '', '', '', 'СумПроизв'),
    "POLATFARM": _sv("POLATFARM", 'Наименование', 'Аптека', 'Кол-во по расходу', '', '', '', '', '', 'Сумма опт.расход'),
    "ASNA": _sv("ASNA", 'Товар', 'Фактический адрес (тек)', 'Продажи шт', 'Продажи руб с НДС', '', '', '', '', 'Продажи руб с НДС'),
    "EKONOM": _sv("EKONOM", 'Название товара ИнфоАптека', 'Отдел', 'Кол-во', 'Сумма закупки с НДС', '', '', '', '', 'Сумма закупки с НДС'),
    "PURCHASE": _sv("PURCHASE", 'Номенклатура', 'Подразделение компании', 'Количество уп.', '', '', '', '', '', 'Количество уп.'),
    "APTEKA.RU": _sv("APTEKA.RU", 'Товар', 'Филиал', 'Apteka.ru. Продажи, шт.|Продажи, шт.', '', '', 'Филиал', '', '', 'Apteka.ru. Продажи, шт.|Продажи, шт.'),
    "KALINA_PHARMA": _sv("KALINA_PHARMA", 'Название товара', 'Адрес', 'Кол-во', 'Сумма закупки с НДС', 'Отдел', '', '', '', 'Сумма закупки с НДС'),
    "VASHA№1": _sv("VASHA№1", 'Товар СА', 'Узел сети СА', 'Кол-во Пр СА', '', 'Код аналога СА', '', 'Остаток кол-во СА', '', 'Остаток кол-во СА'),
    # FARMAIMPEKS (Eylul 2026 formati): eczane kirilimli dikey liste. Ayni
    # dosyada 2 veri sayfasi olabilir: satis ('Лист1' -> 'Продажи, шт') ve stok
    # ('Возраст остатков в АО' -> 'Остатки, шт'). Kullanici 'Лист' dropdown'undan
    # sayfayi secer. Tek config ikisini de okur: satis sayfasinda 'Остатки, шт'
    # yok (REMAINING=0), stok sayfasinda 'Продажи, шт' yok (COUNT=0). is_stock
    # (dosya adi '_STOCK') miktarin satis mi stok mu sayilacagini belirler.
    # last_column='Формат аптеки': baslik satirinin EN SAGINDAKI kolon (tum config
    # basliklarinin -Наименование/Продажи/СуммаЗак/Город/Остатки- sagINDA). Bununla
    # parser baslik taramasini 1. satirin sonunda durdurur. ZORUNLU: veri satirlarinda
    # 'Формат аптеки' degeri bazen tam olarak 'Аптека' oluyor (orn. Новосибирск Печора);
    # last_column bos birakilinca parser tum satirlari tarar, bu stray 'Аптека' hucrelerini
    # baslik sanip pharmacy kolonunu A(0)'dan H(7)'ye kaydiriyordu -> adresler H sutunundan
    # ('Социалочка'/'Аптека Фармаимпекс') aliniyordu. Victoria: adres A sutunundan alinmali.
    # 'Формат аптеки' en sagda oldugu icin urun/miktar kolonlari tam bulunduktan sonra durur.
    # Eski 'Лист2' sabit-sayfa + ozel farmaimpeks_stock motoru kaldirildi.
    "FARMAIMPEKS": _sv("FARMAIMPEKS", 'Наименование', 'Аптека', 'Продажи, шт', 'СуммаЗак', '', 'Город', 'Остатки, шт', '', 'Формат аптеки'),
    "SHAH": _sv("SHAH", 'Наименование ИРИС', 'Адрес', 'Количество в упак', 'Сумма в ценах закупки от первичных дист с НДС', '', 'Город', '', '', 'Сумма в ценах закупки от первичных дист с НДС'),
    "ZOLOTOE_YABLOKO": _sv("ZOLOTOE_YABLOKO", 'Наименование товара', 'Адрес', 'Продано упаковок', 'Сумма оборота, руб.', '', '', '', '', 'Сумма оборота, руб.'),
    # Dropdown'daki ad RU_ZOLOTOE_YOBLOKO (COUNTRY_CHAINS), parse config ise
    # ZOLOTOE_YABLOKO adiyla kayitliydi -> transliterasyon farki (YOBLOKO/YABLOKO)
    # yuzunden eslesmiyordu. Ayni config'i dropdown adiyla da ekliyoruz.
    "RU_ZOLOTOE_YOBLOKO": _sv("RU_ZOLOTOE_YOBLOKO", 'Товар', '', 'Количество продаж, шт.', 'Выручка с НДС, руб.|Выручка, руб.', '', '', '', '', 'Выручка с НДС, руб.|Выручка, руб.'),    "FARM_HAB": _sv("FARM_HAB", 'Сматченное название', 'Адрес точки', 'Количество в шт.', 'Сумма в руб.', '', '', '', '', 'Сумма в руб.'),
    "AC_SEMEINAYA": _sv("AC_SEMEINAYA", 'Товар', 'Аптека', 'Расход', '', '', '', '', 'КонОст', 'КонОст'),
    "SERDCE_ROSSII": _sv("SERDCE_ROSSII", 'Наименование', 'Аптека', 'Кол-во', '', '', '', '', '', 'Кол-во'),
    "PETERBURGSKIYE": _sv("PETERBURGSKIYE", 'Номенклатура', 'Адрес', 'Продажи количество', 'Продажи стоимость', '', '', 'Остатки количество', 'Остатки стоимость', 'Остатки стоимость'),
    "APTEKI_STOLICI": _sv("APTEKI_STOLICI", 'Наименование', 'Адрес', 'Реализовано, упаковки', '', 'Аптека', '', '', '', 'Реализовано, упаковки'),
    "TVOY_DOCTOR": _sv("TVOY_DOCTOR", 'Номенклатура', 'Аптека', 'Количество', 'Цена закупки', '', '', '', '', 'Цена закупки'),
    "SEMEINAYA_APTEKA": _sv("SEMEINAYA_APTEKA", 'Товар название', 'Аптека.Адрес', 'Розничная продажа', '', 'Аптека', '', '', '', 'Сумма закупки с НДС'),
    "VOENTORG": _sv("VOENTORG", 'Товар', 'Отдел', 'Продажи Кол-во', '', 'Аптека', '', 'Остатки Кол-во', '', 'Отдел'),
    "NAS_NN": _sv("NAS_NN", 'Наименование ИРИС', 'Адрес', 'Признак продажи Аптека.ру', 'Сумма в ценах закупки в аптеки с НДС', '', 'Город', '', '', 'Сумма в ценах закупки в аптеки с НДС'),
    "MEDSI": _sv("MEDSI", 'Наименование товара', 'Подразделение', 'Кол-во упаковок', 'Сумма закупочная', '', '', '', '', 'Сумма закупочная'),
    "OZON": _sv("OZON", 'Товар', 'Регион', 'Value DR', '', '', 'Регион', '', '', 'Value DR'),
    # --- RUSYA kalan simple/vertical zincirleri (gercek dosyalarla test edildi) ---
    "MAGNIT": _sv("MAGNIT", 'Номенклатура', 'Магазин / комиссионер.Адрес склада', 'Количество', 'Продано, руб', '', '', '', '', 'Продано, руб'),
    "MAKSAVIT": _sv("MAKSAVIT", 'Номенклатура', 'Подразделение компании', 'Количество уп.', '', '', '', '', '', 'Количество уп.'),
    "HAMAL": _sv("HAMAL", 'Название товара', 'Аптеки', 'Кол-во товара', 'Сумма закупки с НДС', '', '', '', '', 'Сумма закупки с НДС'),
    # GUBERNSKY_APTEK: SALES ve STOCK farkli dosyalar, AYNI urun/aptek
    # basliklari ama farkli miktar sutunu.
    #   SALES (.xls): baslik satir 3'te, distributor sutunlari + 'Общий итог'
    #     (satis toplami, count).
    #   STOCK (.xlsx): aktif sayfa 'продажи', baslik satir 2'de; stok sutunu
    #     dosyalar arasi FARKLI yazim: Agustos 'Остатки Кол-во', Eylul 'остатки'
    #     (kucuk). rem_count='Остатки Кол-во|остатки' (_hmatch '|' alternatifi +
    #     case-insensitive). is_stock modunda 'Общий итог' bos -> stok rem_count'
    #     tan (остатки) okunur. last_column her iki dosyanin da son sutununu
    #     kapsar ki baslik taramasi dogru yerde dursun.
    # pharmacy basligi SALES'te 'Наименование аптеки' (и), STOCK'ta
    # 'Наименование аптека' (а, typo) -> iki yazimi da yakala, yoksa STOCK'ta
    # pharmacy col0'a (Филиал) duserdi.
    "GUBERNSKY_APTEK": _sv("GUBERNSKY_APTEK", 'Наименование ЛС', 'Наименование аптеки|Наименование аптека', 'Общий итог', '', '', '', 'Остатки Кол-во|остатки', '', 'Общий итог|Остатки Кол-во|остатки'),
    "POLZA.RU": _sv("POLZA.RU", 'Продукт', '', 'Сумма по полю Продано шт.', '', '', '', '', '', 'Сумма по полю Продано шт.'),
    "EDELVES": _sv("EDELVES", 'Наименование', 'Аптека', 'Количество продаж, шт', '', '', '', '', '', 'Количество продаж, шт'),
    # FARMLEND: 'Аптека' kolonu aptek KODU (sayi), eczane ADRESI 'Адрес'
    # kolonunda. ANCAK 'Адрес' SEHIRSIZ (sadece sokak+ev, ornek
    # "Голубятникова ул., 5"); sehir AYRI 'Нас.Пункт' kolonunda (Казань). Tek
    # basina 'Адрес' -> sehirsiz adres -> belirsiz adrese dusuyordu (Olga).
    # Cozum: pharmacy='Адрес' + pharmacy_prefix='Нас.Пункт' -> parser sehri
    # adresin onune ekler ("Казань, Голубятникова ул., 5"). city bosaltildi:
    # sehir artik pharmacy icinde, ayrica city kolonunda tekrar edilmesin.
    #
    # SALES ve STOCK dosyalari AYNI 7-sutun formati; tek fark URUN basligi:
    # satis dosyasi 'Product', stok dosyasi 'DM - NAME'. product='Product|
    # DM - NAME' ile ikisi de yakalanir (_hmatch '|' alternatifini destekler).
    # count='ПРОДАЖИ УП' (satis), rem_count='ТМЗ УП' (stok). STOCK dosyasinda
    # 'ПРОДАЖИ УП' cogu bos, 'ТМЗ УП' dolu -> is_stock modunda upload COUNT=0
    # gorup REMAINING_COUNT'tan (ТМЗ УП) stok okur. last_column='ТМЗ УП' (en
    # SAGDAKI sutun): 'ПРОДАЖИ УП' verilseydi parser baslik taramasini onda
    # durdurur (break_for) ve sagindaki 'ТМЗ УП' kolonunu goremezdi.
    "FARMLEND": _sv("FARMLEND", 'Product|DM - NAME', 'Адрес', 'ПРОДАЖИ УП', '', '', '', 'ТМЗ УП', '', 'ТМЗ УП', pharmacy_prefix='Нас.Пункт'),
    # GARMONIYA: eczane ADRESI 'Адрес' kolonunda (Тюмень, Новгородская, 9Б);
    # 'Аптека' kolonu aptek ADI (Тмн Аптека №24). Diger setlerdeki gibi
    # pharmacy=ADRES olsun; ayri sehir kolonu yok (Адрес sehri de iceriyor),
    # city bos. (Onceden pharmacy='Аптека' + city='Адрес' idi -> adres yanlis
    # 'Город' sutununda goruluyordu.)
    "GARMONIYA_ZDOROVIYA": _sv("GARMONIYA_ZDOROVIYA", 'Продукт', 'Адрес', 'Продажи', 'СумПроизв', '', '', '', '', 'СумПроизв'),
    "PLANET_ZDOROVYIA_SM": _sv("PLANET_ZDOROVYIA_SM", 'Наименование товара', 'Аптека', 'Продажи (кол-во)', 'Продажи (сумма прих)', '', 'Регион', '', '', 'Продажи (сумма прих)'),
    "FARMACEVT_PLYUS": _sv("FARMACEVT_PLYUS", 'Номенклатура', 'Аптека Краткое наименование', 'Продажи упаковки', 'Продажи в ценах поставщика с НДС', '', '', '', '', 'Продажи в ценах поставщика с НДС'),
    "PERVAYA_POMOSH_BARNAUL": _sv("PERVAYA_POMOSH_BARNAUL", 'Наименование', 'аптечный пункт', 'продано', '', '', '', 'Остаток', '', 'аптечный пункт'),
    # PROAPTEKA (Victoria 25.11.2026): eczane olarak 'Адрес АУ' (E sutunu, tam
    # adres) alinmali. ONCEDEN pharmacy='Наименование АУ' (D, eczane ADI) idi ->
    # Аптека sutununa partner eczane ADI, Город sutununa asil adres dusuyordu.
    # Simdi pharmacy='Адрес АУ'; city BOS (adres zaten pharmacy'de, tekrar yok).
    "PROAPTEKA": _sv("PROAPTEKA", 'Наименование товара', 'Адрес АУ', 'Продажи. Кол-во', 'Продажи. Сумма', '', '', '', '', 'Продажи. Сумма'),
    # --- UKRAYNA zincirleri (prm_ukraine_chains; column_map ornek dosyalardan
    #     cikarildi, lokalde parse_chain ile test edilecek). ASTARTA (nested)
    #     ve SIRIUS-95 (horizontal) zaten baska motorlarda tanimli, burada yok.
    "3І": _sv("3І", 'Назва', 'Аптека', 'Реалізація', '', '', '', '', '', 'Реалізація'),
    "ANCOR-FARM": _sv("ANCOR-FARM", 'Номенклатура', '', 'Расход', '', '', '', '', '', 'Расход'),
    "APTEKA_NC": _sv("APTEKA_NC", 'Товар', 'Филиал', 'Количество расход', 'Сумма розн расход', '', '', '', '', 'Сумма розн расход'),
    "DOBROBUT": _sv("DOBROBUT", 'Товар', 'Аптека', 'Кількість', 'Сума зак', '', '', '', '', 'Сума зак'),
    "FARMASTOR": _sv("FARMASTOR", 'Товар', 'Филиал', 'Кол-во продаж', 'Сумма продаж в зак бНДС', '', '', '', '', 'Остаток на конец c НДС'),
    "FOZZI-FARM": _sv("FOZZI-FARM", 'Найменування', 'Аптека', 'Кількість', 'Сума без ПДВ', '', '', '', '', 'Сума з ПДВ'),
    "GAEVSKOGO": _sv("GAEVSKOGO", 'Товар', 'Филиал', 'Количество Расход', 'СуммаЗак Расход', '', '', '', '', 'СуммаЗак Кон Ост'),
    "GAMMA": _sv("GAMMA", 'Номенклатура', 'СкладТТ', 'ПродажиКоличество', 'ПродажиСумма', '', 'Область', '', '', 'organization'),
    "MAGNOLIYA": _sv("MAGNOLIYA", 'Наименование', 'Аптека', 'Расход упак.', 'Сумма расхода (приходн.)', '', 'Город', '', '', 'Аптека дата закрытия'),
    "PODOROZHNIK": _sv("PODOROZHNIK", 'Товар', 'Підрозділ', 'Розх ксть уп', 'Розх сума закуп', '', '', '', '', 'Кінц сума закуп'),
    "ZDOROVA RODYNA": _sv("ZDOROVA RODYNA", 'Товар', 'Филиал', 'Расход-чеки', 'Расход чеки сумма с НДС (зак.)', '', 'Область', '', '', 'Область'),
    "ZDRAVITSA": _sv("ZDRAVITSA", 'Товар', 'Филиал', 'Количество расход', 'Сумма зак расход', '', '', '', '', 'Сумма закупочная с НДС Конечный остаток'),
    # HIPPOKRAT (KZ) formati 09.11.2026'da degisti: duz tablo
    # Аптека | Товар | Приход | Расход | Месяц. Satis = Расход (cikis);
    # Приход (giris/alim) satis degil, dahil edilmez. Stok kolonu yok.
    # (Eskiden NESTED 1C ic-ice formatindaydi; NESTED'den cikarildi.)
    "HIPPOKRAT": _sv("HIPPOKRAT", 'Товар', 'Аптека', 'Расход', '', '', '', '', '', 'Расход'),
}

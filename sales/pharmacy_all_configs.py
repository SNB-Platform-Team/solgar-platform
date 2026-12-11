"""
Tum eczane zinciri config'leri - 5 motor icin.
Java'dan Python'a tasindi. get_config(chain) uygun (config, motor_tipi) doner.
"""
from .pharmacy_parser import (
    GenericConfig, NestedConfig, HorizontalConfig, ExtractRule2, ExtractMode2,
    PharmacyParser, GenericParser, NestedParser, HorizontalParser,
)
from .pharmacy_simple_configs import SIMPLE_CONFIGS

# ---- GENERIC (contains) - 124 SIMPLE_LIKE ----
GENERIC = {}
def _g(name, c):
    GENERIC[name.upper()] = GenericConfig(
        company=name, product=c.get("product",""), pharmacy=c.get("pharmacy",""),
        count=c.get("count",""), amount=c.get("amount",""),
        pharmacy_no=c.get("pharmacyNo",""), city=c.get("city",""),
        rem_count=c.get("remCount",""), rem_amount=c.get("remAmount",""),
        last_column=c.get("lastColumn",""))

_g('AVE', {'product': 'Наименование товара', 'pharmacy': 'Наименование аптеки', 'count': 'Количество уп/Расход', 'amount': 'Сумма закуп без НДС/Расход', 'pharmacyNo': 'Код аптеки', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Сумма закуп без НДС/Расход'})
_g('AVESTOCK', {'product': 'SKU Наименование', 'pharmacy': 'Адрес аптеки', 'count': '', 'amount': '', 'pharmacyNo': 'ID аптеки', 'city': '', 'remCount': 'Количество, уп', 'remAmount': 'Сумма ЗЦ, руб. без НДС', 'subgroup': '', 'lastColumn': 'Сумма ЗЦ, руб. без НДС'})
_g('RADUGAKARISIK', {'product': 'Номенклатура', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Номенклатура'})
_g('URAZMANOV', {'product': 'Наименование', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование'})
_g('A5', {'product': 'Товар', 'pharmacy': 'Аптека', 'count': '', 'amount': 'ПродажиД Кол-во упак с учетом разбивок', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'ПродажиД Кол-во упак с учетом разбивок'})
# RIGLA: eczane ADRESI 'Адрес аптеки' kolonunda (onceki 'Сайт' bu dosya
# formatinda YOK -> pharmacy bos/yanlis kolona dusup 'Аптека' sutununa sayi
# yaziyordu). pharmacyNo 'Код АП' (aptek kodu) ayri kalir.
_g('RIGLA', {'product': 'Наименование', 'pharmacy': 'Адрес аптеки', 'count': 'Продажи, уп', 'amount': 'Продажи, закуп', 'pharmacyNo': 'Код АП', 'city': '', 'remCount': '', 'remAmount': '', 'lastColumn': 'Продажи, закуп'})
_g('RIIGLA', {'product': 'Наименование', 'pharmacy': 'Сайт', 'count': 'Продажи, уп', 'amount': 'Продажи, закуп', 'pharmacyNo': 'Код АП', 'city': '', 'remCount': '', 'remAmount': '', 'lastColumn': 'Продажи, закуп'})
_g('UNIVERSTITETSKIE', {'product': 'Номенклатура', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Номенклатура'})
# NOT: Config adlari eskiden 'ZDOROVIYA' (IYA) yaziliyordu ama Сеть dropdown'u ve
# dosya adlari 'ZDOROVYIA' (YIA — 'й' harfi farkli siralamada). _norm_key ayirici
# siler ama transliterasyon farkini duzeltmez: 'PLANETZDOROVIYA' not in
# 'PLANETZDOROVYIA' -> get_config None donuyordu (Olga: 'кол-во не распознаётся').
# Dropdown degeriyle (YIA) eslesecek sekilde duzeltildi.
# pharmacy='Аптека': dosyada 'Аптека' kolonu aptek ADRESINI tutar
# ('Адыгея, Майкоп, Пролетарская, 211'). Onceden bos oldugu icin adres gelmiyor,
# yalniz Регион (city) doluyordu (Kalinina: 'адреса не встали, только регионы').
_g('PLANETZDOROVYIA', {'product': 'Наименование товара', 'pharmacy': 'Аптека', 'count': 'Продажи (кол-во)', 'amount': 'Продажи (сумма прих)', 'pharmacyNo': '', 'city': 'Регион', 'remCount': 'Остатки (кол-во)', 'remAmount': 'Остатки (сумма прих)', 'subgroup': '', 'lastColumn': 'Остатки (сумма прих)'})
_g('PLANETZDOROVYIASIMPLEVERTICAL', {'product': 'Наименование товара', 'pharmacy': '', 'count': 'Продажи (кол-во)', 'amount': '', 'pharmacyNo': '', 'city': 'Регион', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Продажи (кол-во)'})
_g('PLANETZDOROVYIAPURCHASE', {'product': 'Товар', 'pharmacy': '', 'count': 'Кол-во', 'amount': 'Сумма с НДС', 'pharmacyNo': '', 'city': 'Регион', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Сумма с НДС'})
_g('PLANETZDOROVYIANEW', {'product': 'Наименование товара', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование товара'})
_g('PLANETZDOROVYIAOLD', {'product': 'Продажи (кол-во)', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Продажи (кол-во)'})
_g('EDELVESNEW', {'product': 'Наименование', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование'})
_g('EDELVES', {'product': 'Товар', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Товар'})
_g('FARMLEND', {'product': 'Регионы', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Уфа'})
_g('FIALKA', {'product': 'Названия строк', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Названия строк'})
_g('KAZANSKY_APTEKI_', {'product': 'Препарат', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Препарат'})
_g('MELODIYA_ZDOROVIE_KRASNODAR_', {'product': 'Наименование', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование'})
_g('NEVIS', {'product': 'Аптека, Адрес', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Аптека, Адрес'})
_g('NOVAYAAPTEKAKALININGRAD', {'product': 'Номенклатура', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Номенклатура'})
_g('PHARMAKOR', {'product': 'Группа по наименованию', 'pharmacy': 'Аптека', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Группа по наименованию'})
_g('RADUGA', {'product': 'Торговая точка', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Торговая точка'})
_g('RIFARM', {'product': 'Краткий текст материала', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': ''})
_g('RIFARMNEW', {'product': 'Наименование2', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование2'})
_g('SAKURA', {'product': 'Товар', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Товар'})
_g('SAMSONPHARMA', {'product': 'Узел', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Название товара'})
_g('UNIVERSITESTSKYAPTEKI', {'product': 'Наименование товара', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование товара'})
_g('VITASAMARA', {'product': 'Наименование', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование'})
_g('VITASAMARASTOCK', {'product': 'Наименование', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование'})
_g('VITASAMARANEW', {'product': 'Наименование', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': ''})
_g('VITASAMARAPRODUCTHORIZONTAL', {'product': 'Наименование', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование'})
_g('VITATOMSK', {'product': 'Товар/Наименование', 'pharmacy': 'Склад/Название', 'count': 'Продажи по чекам/Кол-во(шт)', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': ''})
_g('ZDOROVRU', {'product': 'Название', 'pharmacy': 'Склад', 'count': 'Кол-во', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': ''})
_g('MELODIYAZDOROVIYA', {'product': 'Адрес', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Адрес'})
_g('ZHIVIKA', {'product': 'Товар', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Названия строк'})
_g('ZHIVIKASTOCK', {'product': 'Названия строк', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Названия строк'})
_g('MELODIYAZDOROVYNOVOSIBIRSK', {'product': 'Наименование', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование'})
_g('PERVAYAPOMOSHBARNAUL', {'product': 'Наименование', 'pharmacy': 'Аптечный пункт', 'count': 'Количество', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': ''})
_g('PERVAYAPOMOSHBARNAULSTOCK', {'product': 'Продукт', 'pharmacy': 'Аптека', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': 'Остаток', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Остаток'})
_g('DOCTORSTOLETOV', {'product': 'Наименование', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': ''})
_g('MOSAPTEKA', {'product': 'Название товара', 'pharmacy': 'Отделы', 'count': 'Кол-во товара', 'amount': 'Сумма закупки с НДС', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': ''})
_g('PANAZEYA', {'product': 'Наименование', 'pharmacy': '', 'count': 'Расход за период', 'amount': 'Расход за период', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': ''})
_g('PERVAYAAPTEKAARHANGELSK', {'product': 'Подразделение', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Подразделение'})
_g('SOSIALNAYAAPTEKA', {'product': 'продукт рус.', 'pharmacy': 'адрес в базе', 'count': 'продажи уп.', 'amount': '', 'pharmacyNo': '', 'city': 'город', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': ''})
_g('VESTA', {'product': 'продукт рус.', 'pharmacy': 'адрес в базе', 'count': 'продажи уп.', 'amount': '', 'pharmacyNo': '', 'city': 'город', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': ''})
_g('APTEKIKUBANI', {'product': 'Наименование', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование'})
_g('APTEKA245', {'product': 'Препарат', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Препарат'})
_g('APTEKA245STOCK', {'product': 'Товар', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Товар'})
_g('PILULI', {'product': 'Товар', 'pharmacy': 'Склад', 'count': 'Кол-во', 'amount': 'Себестоимость', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Себестоимость'})
_g('OTHERS', {'product': 'Product', 'pharmacy': 'PharmacyAddress', 'count': 'Count', 'amount': 'Amount', 'pharmacyNo': 'AptekaNo', 'city': 'City', 'remCount': '', 'remAmount': '', 'subgroup': 'SubGroup', 'lastColumn': 'City'})

# ===== STOCK vertical config'leri — gercek STOCK dosyalariyla dogrulanmis
# degerlerle DUZELTILDI. remCount/remAmount alanlari stok kolonunu tutar;
# GenericParser bunlari REMAINING_COUNT/REMAINING_AMOUNT'a yazar. is_stock
# secimi get_config'te '<CHAIN>STOCK' key'ini tercih ederek yapilir.
# (Eski AVESTOCK/NEOPHARMSTOCK/APRELSTOCK/ZHIVIKASTOCK/VITASAMARASTOCK
#  satirlari asagida gercek degerlerle guncellendi/duzeltildi.)
_g('ZDOROVRUSTOCK', {'product': 'Наименование товара', 'pharmacy': 'Наименование аптеки', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': 'Кол-во', 'remAmount': 'Сумма (оптовые цены) без НДС', 'subgroup': '', 'lastColumn': 'Адрес аптеки'})
# NEVIS STOK: adres D kolonundan ('Адрес') alinmali. Eskiden pharmacy='Склад.Аптека'
# (C kolonu, aptek ADI) idi; ayrica 'Склад.Аптека' substring olarak col1
# ('Склад.Аптека.Номер аптеки (Невис)') ile de eslesiyordu -> adres yerine aptek
# adi/numarasi baglaniyordu (Olga: 'adres C'den aliniyor, D olmali'). 'Адрес'
# yalniz D'de gectigi icin benzersiz ve dogru kolona baglar. Aptek numarasi ayri
# alanda (pharmacyNo) zaten B kolonundan geliyor.
_g('NEVISSTOCK', {'product': 'Номенклатура', 'pharmacy': 'Адрес', 'count': '', 'amount': '', 'pharmacyNo': 'Склад.Аптека.Номер аптеки', 'city': '', 'remCount': 'Количество Остаток', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Количество Остаток'})
# RIGLA .xlsb; pharmacy='ЦФО', pharmacyNo='Код АП'; basliklarda bastaki bosluk contains ile onemsiz.
_g('RIGLASTOCK', {'product': 'Наименование', 'pharmacy': 'ЦФО', 'count': '', 'amount': '', 'pharmacyNo': 'Код АП', 'city': 'РК', 'remCount': 'Остаток на конец, уп', 'remAmount': 'Остаток на конец, закуп', 'subgroup': '', 'lastColumn': 'Остаток на конец, закуп'})
_g('SHEKSNA', {'product': 'Номенклатура', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Номенклатура'})
_g('KLASSIKA', {'product': 'Номенклатура', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Номенклатура'})
_g('OAS', {'product': 'Коммерческое наименование Список', 'pharmacy': 'Адрес', 'count': 'Адрес', 'amount': '', 'pharmacyNo': '', 'city': 'Город', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Адрес'})
_g('DEJURNAYA', {'product': 'Название товара', 'pharmacy': 'Отдел', 'count': 'Кол-во', 'amount': 'Сумма закупки с НДС', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Сумма закупки с НДС'})
_g('NIKA', {'product': 'Название товара', 'pharmacy': 'Отдел', 'count': 'Продажи', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Продажи'})
_g('AVICENNA', {'product': 'Наименование', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование'})
_g('DIALOG', {'product': 'Название', 'pharmacy': 'Склад', 'count': 'Кол-во прод', 'amount': 'Сумма прод', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Склад'})
_g('LISTIK', {'product': 'Название товара', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Название товара'})
_g('NOVAVITA', {'product': 'Названия строк', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Названия строк'})
_g('EVALAR', {'product': 'Наименование', 'pharmacy': 'Аптека', 'count': 'Кол-во', 'amount': 'Сумма поставки', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': ''})
_g('SHEKSNANEW', {'product': 'Названия строк', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Названия строк'})
_g('FARMAKOPEYKA', {'product': 'Наименование', 'pharmacy': 'Аптека', 'count': 'Продажи', 'amount': 'Сумма в СИП', 'pharmacyNo': '', 'city': 'Продажи', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Сумма в СИП'})
_g('SGA', {'product': 'Наименование ИРИС', 'pharmacy': 'Адрес', 'count': 'Количество в упак', 'amount': 'Сумма в ценах закупки от первичных дист с НДС', 'pharmacyNo': '', 'city': 'Город', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Сумма в ценах закупки от первичных дист с НДС'})
_g('ROSA', {'product': 'Сумма оборота,', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Сумма оборота,'})
_g('ROSANEW', {'product': '№', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': '№'})
_g('UNIFARMA', {'product': 'Товар', 'pharmacy': 'Склад', 'count': 'Количество', 'amount': 'Сумма закуп', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Сумма закуп'})
_g('UNIFARMASTOCK', {'product': 'Товар', 'pharmacy': 'Аптека', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': 'Остаток', 'remAmount': 'Сумма закуп с НДС Конечный остаток', 'subgroup': '', 'lastColumn': 'Сумма закуп с НДС Конечный остаток'})
_g('ZDOROVOE', {'product': 'Наименование', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование'})
_g('KZTSETNAYA', {'product': 'Товар', 'pharmacy': 'Названия строк', 'count': 'Товар', 'amount': '', 'pharmacyNo': '', 'city': 'Город', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Товар'})
_g('KZFARMAKOM', {'product': 'Товар', 'pharmacy': 'Аптека', 'count': 'Продажи (шт', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Продажи (шт'})
_g('NEOPHARM', {'product': 'Номенклатура', 'pharmacy': 'Подразделение', 'count': 'Количество', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Количество'})
_g('NEOPHARMSTOCK', {'product': 'Номенклатура', 'pharmacy': 'Подразделение', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': 'Количество', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Количество'})
_g('SOLNYSHKO', {'product': 'Название товара', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Название товара'})
_g('VEKFARMA', {'product': 'Товар', 'pharmacy': 'Аптека', 'count': 'Кол-во', 'amount': 'Сумма закупки с НДС', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Сумма закупки с НДС'})
_g('VEKJIVI', {'product': 'Наименование', 'pharmacy': 'Аптека', 'count': 'Продажи кол-во упак.', 'amount': 'Продажи в Розн с НДС', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Продажи в Розн с НДС'})
_g('FARMPREPARATI', {'product': 'Тип документа', 'pharmacy': 'Тип документа', 'count': 'Тип документа', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Тип документа'})
_g('APTEKAFORTE', {'product': 'Наименование, SKU', 'pharmacy': 'Наименование и адрес аптечной организации', 'count': 'Количество', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование и адрес аптечной организации'})
_g('TSELITEL', {'product': 'Название товара', 'pharmacy': 'Отдел', 'count': 'Количество', 'amount': 'Сумма по закупке с НДС', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Количество'})
_g('APTEKARSKIJDVOR', {'product': 'Чеки, расх.', 'pharmacy': '', 'count': 'Чеки, расх.', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Чеки, расх.'})
_g('LAKIFARM', {'product': 'Наименование', 'pharmacy': '', 'count': 'Наименование', 'amount': 'Наименование', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование'})
_g('DM', {'product': 'НАИМЕНОВАНИЕ ТОВАРА', 'pharmacy': 'АПТЕКА', 'count': 'ПРОДАЖИ уп.', 'amount': 'ПРОДАЖИ СУММА ЗЦ руб, с НДС', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'ПРОДАЖИ СУММА ЗЦ руб, с НДС'})
_g('VITAPLUS', {'product': 'Товар', 'pharmacy': '', 'count': 'Количество', 'amount': 'Сумма пост.(с НДС)', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Сумма пост.(с НДС)'})
_g('DOBRAYAAPTEKA', {'product': 'Товар', 'pharmacy': 'Фактический адрес', 'count': 'Количество продано, уп.', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Количество продано, уп.'})
_g('APTEKANAKRASNOM', {'product': 'Название товара', 'pharmacy': 'Отдел', 'count': 'Кол-во', 'amount': 'Цена закупки с НДС', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Цена закупки с НДС'})
_g('BELAYAAPTEKA', {'product': 'продано', 'pharmacy': '', 'count': 'продано', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'продано'})
_g('BELAYAAPTEKASTOCK', {'product': 'Конечный остаток', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': 'Конечный остаток', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Конечный остаток'})
_g('APTEKAGORODA', {'product': 'Наименование', 'pharmacy': '', 'count': 'Наименование', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование'})
_g('FARMATON', {'product': 'Фирма / Товар', 'pharmacy': '', 'count': 'Расход', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Расход'})
_g('VITAMED', {'product': 'Наименование', 'pharmacy': 'Аптека', 'count': 'Кол-во по расходу', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Кол-во по расходу'})
_g('APTEKA313', {'product': 'Наименование', 'pharmacy': 'Подразделение', 'count': 'Продано', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Продано'})
_g('APTEKA313', {'product': 'Наименование', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование'})
_g('UKMEDICINEDELAVAS', {'product': 'Название', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Название'})
_g('UKROST', {'product': 'Наименование', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование'})
_g('UKMEDSERVISHORIZONTAL', {'product': 'Место хранения.Владелец', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': ''})
_g('NAS', {'product': 'наименование', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'наименование'})
# GARMONIYA_ZDOROVIYA STOCK: cok-sayfali dosya; stok 'Остатки' sayfasinda
# (aktif sayfa 'Продажи', bu yuzden get_stock_sheet acikca 'Остатки' secer).
# Basliklar (satir 0): Код товара|Наименование товара|Наименование
# подразделения|Количество|...|Адрес аптеки|... Stok adedi 'Количество',
# urun 'Наименование товара', adres 'Адрес аптеки'. Eski config
# 'Товар'/'Аптека'/'Остаток' ariyordu -> bu dosyada yok, stok 0 geliyordu.
# lastColumn='Адрес аптеки': urun+stok solunda, adres en sagdaki gerekli sutun.
_g('GARMONIYAZDOROVIYASTOCK', {'product': 'Наименование товара', 'pharmacy': 'Адрес аптеки', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': 'Количество', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Адрес аптеки'})
# TVOY_DOCTOR STOCK: tek sayfa 'default_1', vertical, 19 sutun. Basliklar
# (satir 0): Концерн|Дата|Формат отчета|Сеть|Бренд_|код ИРИС|Наименование ИРИС|
# Наименование позиции из МП|...|Адрес|Город|Регион|Юр лицо|ИНН|Остаток. Urun
# 'Наименование ИРИС' (col6; 'Наименование позиции' col7 substring cakismasi
# yok cunku 'Наименование ИРИС' onun icinde gecmez), adres 'Адрес', sehir
# 'Город', stok 'Остаток' (son sutun). SALES dosyasi AYRI (.xls, SIMPLE
# TVOY_DOCTOR: Аптека/Номенклатура/Количество). last_column='Остаток'.
_g('TVOYDOCTORSTOCK', {'product': 'Наименование ИРИС', 'pharmacy': 'Адрес', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': 'Город', 'remCount': 'Остаток', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Остаток'})
_g('VALEO', {'product': 'Отдел / Товар', 'pharmacy': '', 'count': 'Отдел / Товар', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Отдел / Товар'})
_g('OVITA', {'product': 'Наименование', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование'})
_g('MONASTRIEV', {'product': 'Продукт', 'pharmacy': 'Аптека', 'count': 'Продажи', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': 'Остатки на конец периода', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Остатки на конец периода'})
_g('MONASTRIEVSIMPLE', {'product': 'Продукт', 'pharmacy': 'Аптека', 'count': 'Продажи', 'amount': 'Цена ОПТ ср. взвеш.', 'pharmacyNo': '', 'city': '', 'remCount': 'Остатки на конец периода', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Остатки на конец периода'})
_g('SOSVEZDIE', {'product': 'Промотовар', 'pharmacy': 'Аптека(адрес)', 'count': 'Кол-во реализовано, уп', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Кол-во реализовано, уп'})
_g('PROAPTEKA', {'product': 'Наименование товара', 'pharmacy': 'Адрес АУ', 'count': 'Продажи. Кол-во', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Продажи. Кол-во'})
_g('ZDOROVIYGOROD', {'product': 'Полное наименование', 'pharmacy': 'Аптека', 'count': 'Продано', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': ''})
_g('APREL', {'product': 'Наименование', 'pharmacy': 'Аптека', 'count': 'Продано', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': ''})
_g('APRELSTOCK', {'product': 'Наименование товара', 'pharmacy': 'Наименование аптеки', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': 'Остаток аптека (кол-во)', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Остаток аптека (кол-во)'})
_g('MAKSAVITSTOCK', {'product': 'Номенклатура', 'pharmacy': 'Подразделение компании', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': 'Количество', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Количество'})
_g('APTECHNJMIR', {'product': 'Product', 'pharmacy': 'PharmacyAddress', 'count': 'Count', 'amount': 'Amount', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Amount'})
_g('VOLGOFARM', {'product': 'Наименование', 'pharmacy': 'Фактический адрес аптеки', 'count': 'Проданные упаковки', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Проданные упаковки'})
_g('FARMACEVTPLYUS', {'product': 'Товар', 'pharmacy': 'Аптека', 'count': 'Продажи упаковки', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Товар'})
# FARMACEVT_PLYUS STOCK: cok-sayfali dosya; stok verisi 'Остатки' sayfasinda
# (get_stock_sheet bu sayfayi secer). Basliklar: Аптека|Филиал|Адрес|
# Наименование товара|Штрих-код|Дата поступления|На складе|Цена с НДС|Серия|
# Годен до. Stok adedi 'На складе' (eski config 'Остаток'/'Цена пост с НДС'
# ariyordu -> bu dosyada yok, stok 0 geliyordu). lastColumn='На складе': urun+
# adres solunda, stok okununca taramayi orada durdurmak guvenli.
_g('FARMACEVTPLYUSSTOCK', {'product': 'Наименование товара', 'pharmacy': 'Адрес', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': 'На складе', 'remAmount': 'Цена с НДС', 'subgroup': '', 'lastColumn': 'На складе'})
# MAGNIT STOCK: cok-sayfali dosya; stok 'Лист1' sayfasinda (ust 4 satir meta/
# bos, baslik satiri 4'te). Agustos dosyasinda ayrica 'Ост Солгар'/'Ост НБ'
# marka-ayrik KOPYA sayfalari var; Лист1 TUM markalari icerir (marka urun
# adindan belirlenir) -> tek sayfa yeterli, cift sayim olmaz. Basliklar:
# Артикул|Номенклатура|Брендовладелец|Конечный остаток|Формат склада|...|
# Склад|Адрес склада. Stok adedi 'Конечный остаток'. get_stock_sheet bu
# chain icin 'Лист1' dondurur (ilk/aktif sayfa zaten Лист1 ama acikca secmek
# marka-kopya sayfalarina kaymayi onler).
_g('MAGNITSTOCK', {'product': 'Номенклатура', 'pharmacy': 'Адрес склада', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': 'Конечный остаток', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Адрес склада'})
_g('BLPLANETZDOROVYIA', {'product': 'Товар', 'pharmacy': 'Аптека', 'count': 'Май продажи', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': 'Остаток', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Остаток'})
_g('BLDOCTORVREMYA', {'product': 'Товар', 'pharmacy': 'Аптека', 'count': 'Май продажи', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': 'Остаток', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Остаток'})
_g('EKONOM', {'product': 'Наименование ИнфоАптека', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование ИнфоАптека'})
_g('KZASNA', {'product': 'Наименование Товара', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование Товара'})
_g('KZSALAMAT', {'product': 'Номенклатура', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Номенклатура'})
_g('AZAVROMED', {'product': 'Sales', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Sales'})
_g('AZBUTA', {'product': 'Name', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Name'})
_g('SKANDINAVIYAHORIZONTALSIMPLE', {'product': 'Наименование', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Наименование'})
_g('AMVITAPARK', {'product': 'Адрес', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Адрес'})
_g('AMGEDEONRIHTER', {'product': 'Аналитика товара', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Аналитика товара'})
_g('KZZERDEVERTICAL', {'product': 'Номенклатура', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Номенклатура'})
_g('KZVITAVERTICAL', {'product': 'Номенклатура, Базовая единица измерения', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Номенклатура, Базовая единица измерения'})
_g('KZSADYKHANVERTICAL', {'product': 'Склад', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Склад'})
_g('KGNEMAN', {'product': 'Товары', 'pharmacy': '', 'count': '', 'amount': '', 'pharmacyNo': '', 'city': '', 'remCount': '', 'remAmount': '', 'subgroup': '', 'lastColumn': 'Товары'})


# ---- NESTED (iç içe) ----
_PH = ["Аптека", "Склад", "фарм"]
_PR = ["Солгар", "СОЛГАР", "Solgar"]
NESTED = {
    "OLFA": NestedConfig("OLFA", product="Номенклатура", last_column="Номенклатура"),
    "MEDSERVIS": NestedConfig("MEDSERVIS", product="Номенклатура", last_column="Номенклатура"),
    "MARKET_UNIVERSAL": NestedConfig("MARKET_UNIVERSAL", product="Номенклатура", last_column="Номенклатура"),
    "ANNUSHKA": NestedConfig("ANNUSHKA", product="Номенклатура", last_column="Номенклатура",
                             pharmacy_markers=["Аптека"], product_markers=[], product_starts_with="("),
    "GORMANALNIH": NestedConfig("GORMANALNIH", product="Номенклатура", last_column="Номенклатура",
                                pharmacy_markers=["Аптека"], product_markers=[], product_starts_with="("),
    "ASTARTA": NestedConfig("ASTARTA", product="Товар", count="Количество расход", amount="Сумма зак расход", last_column="Сумма зак расход"),
    "LEDA": NestedConfig("LEDA", product="Номенклатура", count="Продажа", last_column="Продажа"),
    "FARMSFERA": NestedConfig("FARMSFERA", product="Филиал", count="Количество расход", last_column="Количество расход"),
    "LEKFARM": NestedConfig("LEKFARM", product="Номенклатура", count="Продажа", last_column="Продажа"),
}

# ---- HORIZONTAL (pivot) ----
C1_CONFIGS = {
    "ALFA_PHARM": {"header_marker": "Адрес", "header_row_offset": 1, "min_len": 1,
        "product_markers": [], "aptek_markers": ["А-ф  №","Онлайн"], "mode": "alfa"},
    "GEDEON_RIHTER": {"header_marker": "Аналитика товара", "header_row_offset": 2, "min_len": 8,
        "product_markers": [], "aptek_markers": ["Аптека"], "mode": "gedeon"},
    "EUROPHARMA": {"header_marker": "Номенклатура", "header_row_offset": 1, "min_len": 8,
        "product_markers": ["Солгар","СОЛГАР","Нэйчес","SOLGAR","Solgar","НБ "], "aptek_markers": ["Аптека"],
        "count_offset": 3, "remaining_offset": 4, "mode": "product_header"},
    # ZERDE: 1C ic ice (Подразделение/Номенклатура) — eczane satiri "Аптека №..",
    # altinda urunler girintili. Miktar sutunu +1 (C). NATURES BOUNTY dosyasinda
    # urunler "Натуре Баунти ..." yaziliyor (Rusca); Солгар dosyasi da ayni
    # layout. Bu yuzden product_markers hem Солгар hem Натуре/Баунти/Nature
    # kapsar. (Olga: Zerde по NATURES BOUNTY.)
    "ZERDE": {"header_marker": "Номенклатура", "header_row_offset": 1, "min_len": 1,
        "product_markers": ["Натуре","Баунти","Nature","Солгар","Solgar","СОЛГАР"],
        "aptek_markers": ["Аптека"],
        "count_offset": 1, "mode": "product_records"},
    "VITA": {"header_marker": "Номенклатура, Базовая", "header_row_offset": 1, "min_len": 1,
        "product_markers": ["Nature","Solgar"], "aptek_markers": ["Аптека"],
        "count_offset": 1, "mode": "product_records"},
    "SADYKHAN": {"header_marker": "Склад", "header_row_offset": 1, "min_len": 1,
        "product_markers": ["Nature","Solgar"], "aptek_markers": ["Склад №"],
        "count_offset": 2, "remaining_offset": 3, "mode": "product_header"},
    # HIPPOKRAT eski 1C ic-ice formati DEGISTI (Olga 09.11.2026): artik duz
    # tablo (Аптека | Товар | Приход | Расход | Месяц). Bu yuzden NESTED'den
    # cikarilip SIMPLE_CONFIGS'e tasindi (bkz. pharmacy_simple_configs.py).
    # SIMPLE, get_config'de NESTED'den ONCE denendigi icin yeni config kazanir.
    # APTEKA 25: tek sutunda aptek ('Аптека ') + urun (Солгар/Нэйчес) ic ice; sayac 'Расход, шт.' sutunu
    "APTEKA 25": {"header_marker": "Товар", "header_row_offset": 1, "min_len": 1,
        "product_markers": ["Солгар","СОЛГАР","Нэйчес","Нэйчес Баунти","НЭЙЧЕС"],
        "aptek_markers": ["Аптека "],
        "count_offset": 5, "mode": "product_records"},
    # LEK_OPT_TORG: 'Товар' sutunu (tam esitlik, 'КодТовара' ile karismasin); urun-prefix satiri urunu set eder, digerleri eczane (adres=+1, sayac=+4)
    "LEK_OPT_TORG": {"header_marker": "Товар", "header_exact": True, "header_row_offset": 1,
        "product_markers": ["Нэйчес","Солгар","НЭЙЧЕС","СОЛГАР"],
        "pharmacy_col_offset": 1, "count_offset": 4, "mode": "lek_opt"},
}

MATRIX_CONFIGS = {
    # ALOE (= eski sunucuda EDIFARM adiyla yuklenen ag; PBI/raporda ALOE
    # gorunur). SATIS dosyasi: sheet 'продажи', MATRIS layout — EDIFARM satis
    # formatiyla AYNI (product=col0, aptek basliklari row4, veri row7+,
    # data_start_col=2). ALOE'nun ayri STOCK config'i (STOCK_MATRIX_CONFIGS,
    # sheet 'остаток') zaten vardi ama SATIS config'i yoktu -> ALOE satis
    # dosyasi yuklenemiyordu (Victoria: "не удалось загрузить АС Алоэ").
    # header_marker 'Номенклатура' ile dinamik baslik: aylik dosyalarda baslik
    # satiri kayabilir (STOCK config'iyle ayni gerekce). col son=Итого ve son
    # satir=Итого skip_last ile atlanir.
    "ALOE": {"product_axis": "col", "header_marker": "Номенклатура",
             "skip_last_col": True, "skip_last_row": True, "sheet": "продажи"},
    "SALAMAT": {"product_axis": "col", "product_index": 0, "aptek_index": 0, "data_start_row": 2, "data_start_col": 1},
    "ASNA": {"product_axis": "col", "product_index": 0, "aptek_index": 1, "data_start_row": 2, "data_start_col": 4},
    "IMPLOSIA": {"product_axis": "row", "product_index": 3, "aptek_index": 1, "data_start_row": 4, "data_start_col": 7, "skip_last_col": True},
    # --- RUSYA matrix/pivot zincirleri (gercek dosyalarla test edildi) ---
    "ZDOROVOE": {"product_axis": "col", "product_index": 0, "aptek_index": 0, "data_start_row": 1, "data_start_col": 1},
    "ZHIVIKA": {"product_axis": "col", "product_index": 0, "aptek_index": 6, "data_start_row": 7, "data_start_col": 1},
    "OVITA": {"product_axis": "col", "product_index": 2, "aptek_index": 2, "data_start_row": 3, "data_start_col": 3},
    "VITA_SAMARA": {"product_axis": "col", "product_index": 1, "aptek_index": 1, "data_start_row": 2, "data_start_col": 6},
    # Olga: bu sette satis miktari 0 olan hucreler sayilmamali (sales_count=0 AND
    # remaining_count=0 satirlari). skip_zero -> MatrixParser 0 degerli hucreyi atlar.
    "DOCTOR_STOLETOV": {"product_axis": "col", "product_index": 1, "aptek_index": 4, "data_start_row": 6, "data_start_col": 9, "skip_zero": True},
    "EDIFARM": {"product_axis": "col", "product_index": 0, "aptek_index": 4, "data_start_row": 7, "data_start_col": 2},
    "FIALKA": {"product_axis": "col", "product_index": 0, "aptek_index": 5, "data_start_row": 7, "data_start_col": 1},
    # aptek_index=1 -> eczane adi B sutunundan ("Адрес аптеки", tam adres)
    # alinir. Onceden 0 idi (A sutunu "Филиал/Товар" = kisa ad); Victoria:
    # kisa ad degil adres cekilmeli. A=0, B=1 (0-tabanli).
    "MELODIJA_ZDOROVJA": {"product_axis": "row", "product_index": 6, "aptek_index": 1, "data_start_row": 7, "data_start_col": 2},
    "SKANDINAVIYA": {"product_axis": "col", "product_index": 0, "aptek_index": 0, "data_start_row": 4, "data_start_col": 1},
}

# ---- STOCK matrix/pivot config'leri (is_stock=True iken MATRIX_CONFIGS'ten
#      ONCE denenir). Satis layout'undan FARKLI index'ler olabilir, bu yuzden
#      ayri tutuluyor; gercek STOCK dosyalariyla test edildi (0-based). ----
STOCK_MATRIX_CONFIGS = {
    # ALOE: sheet 'остаток'. col0=Номенклатура (urun asagi), row6=eczane basliklari
    # (col1..598), col599=Итого(SKIP), son satir=Итого(SKIP). Hucre=stok adet.
    # header_marker ile DINAMIK baslik: ALOE'nin aylik dosyalarinda baslik
    # satiri kayabiliyor (08: row6, 09: row7 + 'Кон. ост' alt-basligi). Sabit
    # index yerine 'Номенклатура' hucresi bulunur; veri urun sutunu dolu ilk
    # satirdan baslar. col599=Итого ve son satir=Итого skip_last ile atlanir.
    "ALOE": {"product_axis": "col", "header_marker": "Номенклатура",
             "skip_last_col": True, "skip_last_row": True, "sheet": "остаток"},
    # ZHIVIKA: TRANSPOSED. row3=urun adlari (col2+), col0=eczane adresi,
    # col1=eczane kodu. Veri row5+, col2+. Son satir='Все'(SKIP).
    "ZHIVIKA": {"product_axis": "row", "product_index": 3, "aptek_index": 0,
                "data_start_row": 5, "data_start_col": 2, "skip_last_row": True},
    # VITA_SAMARA: header row1, product=col2, eczane kolonlari col9'dan
    # (col7/8 = Остаток toplamlari, atlanir). Brand DOSYADAN (SOLGAR/BOUNTY).
    "VITA_SAMARA": {"product_axis": "col", "product_index": 2, "aptek_index": 1,
                    "data_start_row": 2, "data_start_col": 9},
    # ЭМИТИ (KZ): PIVOT. col0=urun (asagi), row3=sehir basliklari (col1..6),
    # col7=Итого(satir toplami, SKIP), son satir='Общий итог'(SKIP). Veri row4+,
    # col1+. Hucre=stok adet. Gercek dosyayla test: toplam 8931 (footer haric).
    "ЭМИТИ": {"product_axis": "col", "product_index": 0, "aptek_index": 3,
              "data_start_row": 4, "data_start_col": 1,
              "skip_last_col": True, "skip_last_row": True},
    # ZDOROVOE STOCK: PIVOT, cok-sayfali; stok 'Остатки' sayfasinda. col0=urun
    # (Наименование товара), row0=eczane basliklari (Аптека №01+), row1=ALT-
    # BASLIK sirket adlari (ООО..., VERI DEGIL -> data_start_row=2 ile atlanir),
    # veri row2+. col=son 'Итого'(SKIP), son satir='Итого'(SKIP). SALES
    # (Продажи sayfasi) FARKLI: orada sirket alt-basligi YOK, veri row1'den
    # (ayri MATRIX_CONFIGS['ZDOROVOE'], data_start_row=1). Bu yuzden STOCK icin
    # ayri config: aptek basliklari row0, veri row2.
    "ZDOROVOE": {"product_axis": "col", "product_index": 0, "aptek_index": 0,
                 "data_start_row": 2, "data_start_col": 1,
                 "skip_last_col": True, "skip_last_row": True, "sheet": "Остатки"},
    # EDELVES STOCK: PIVOT (tek sheet 'TDSheet', 446 sutun). col0=Товар (urun
    # asagi), row3=eczane basliklari (col4+), row4=alt-baslik 'Остаток', veri
    # row5+. col445='Итого'(SKIP), son satir(139)='Итого'(SKIP). Hucre=stok
    # adet. header_marker='Товар' ile DINAMIK baslik (ALOE gibi): baslik
    # satiri bulunur, veri urun sutunu DOLU ilk satirdan baslar (bos 'Остаток'
    # alt-baslik satiri otomatik atlanir). Satis dosyasi AYRI (.xls, vertical
    # SIMPLE EDELVES config); bu yalniz STOCK (.xlsx) icindir.
    "EDELVES": {"product_axis": "col", "header_marker": "Товар",
                "skip_last_col": True, "skip_last_row": True},
}

KG_CONFIGS = {
    # NEMAN (KG): tek sheet (солгар / аптеки). A sutununda urun satirlari ve
    # eczane satirlari ic ice. Urun satiri karsisindaki B degeri o urunun
    # TOPLAMI (= altindaki eczanelerin toplami, Olga dogruladi); altindaki
    # 'Неман ...' ve 'АП ...' satirlari eczane, her birinin B degeri o eczane
    # satisi. Eczaneler iki farkli on-ekle geldigi icin aptek_marker yetmez;
    # urunu MARKA adiyla taniyoruz (product_markers) -> СОЛГАР ve NATURE'S
    # BOUNTY sheet'leri ikisi de dogru parse edilir. 07/2026: Solgar=1420,
    # NB=253 (urun satirlari sayilmaz -> cift sayim yok).
    "NEMAN": {"mode": "product_header", "data_start": 2, "count_col": 1, "name_col": 0,
              "product_markers": ["СОЛГАР", "SOLGAR", "NATURE'S BOUNTY", "NATURES BOUNTY", "БАУНТИ", "BOUNTY", "НЭЙЧЕС"]},
    "PHARMAMIR": {"mode": "pharmacy_header", "aptek_marker": "Аптека", "data_start": 2, "count_col": 1, "name_col": 0},
}

AVROMED_CONFIGS = {
    "AVROMED": True,
    "BUTA": True,
}

HORIZONTAL = {
    "SIRIUS95": HorizontalConfig("SIRIUS95", product_keyword="Товар", start_column=7),
    "VITA_SAMARA": HorizontalConfig("VITA_SAMARA", product_keyword="Наименование"),
    "MEDSERVIS_H": HorizontalConfig("MEDSERVIS_H", product_keyword="Место хранения"),
    "SKANDINAVIYA": HorizontalConfig("SKANDINAVIYA", product_keyword="Товар"),
}

# ---- SPECIAL (extract rules) ----
def _ave():
    c = GenericConfig("AVE", product="Наименование товара", pharmacy="Наименование аптеки", count="Количество уп/Расход", amount="Сумма закуп без НДС/Расход", last_column="Сумма закуп без НДС/Расход")
    c.extract_rules = [
        ExtractRule2("PHARMACY","SUBGROUP",ExtractMode2.CONTAINS_FIXED,"36,6",fixed_result="36.6",remove=False),
        ExtractRule2("PHARMACY","SUBGROUP",ExtractMode2.BEFORE_MARKER,",",fallback="$MAINGROUP"),
        ExtractRule2("PHARMACY","APTEKNO",ExtractMode2.AFTER_MARKER,". Аптека",offset=2),
    ]
    return c

def _nevis():
    c = GenericConfig("NEVIS", product="Аптека, Адрес", pharmacy="Аптека, Адрес", last_column="Аптека, Адрес")
    c.extract_rules = [
        ExtractRule2("SALESREADER","APTEKNO",ExtractMode2.BEFORE_MARKER,",",remove=False),
        ExtractRule2("SALESREADER","PHARMACY",ExtractMode2.AFTER_MARKER,",",offset=1,remove=False),
    ]
    return c

SPECIAL = {"AVE": _ave(), "NEVIS": _nevis()}


import re as _re_getcfg

def _norm_key(s):
    """Ayiricilari (_ - boslik . vb.) at, buyuk harfe cevir.

    Latin + KIRIL harfleri + rakam KORUNUR. Onceden sadece [A-Z0-9] tutuluyordu,
    bu yuzden Kiril adli zincirler (ornek 'ЭМИТИ') normalize'da bos string'e
    duser ve hicbir config'e eslesmezdi (yanlislikla dosya adindaki 'STOCK'
    kelimesine eslesirdi). Mevcut config anahtarlarinin tamami Latin oldugundan
    bu degisiklik eski eslesmeleri etkilemez; sadece Kiril adlari calisir yapar.
    'Ё' -> 'Е' normalize edilir."""
    return _re_getcfg.sub(r"[^A-ZА-ЯЁ0-9]", "", (s or "").upper()).replace("Ё", "Е")


def get_config(chain_or_file, country="", is_stock=False):
    """Zincir/dosya adindan (config, motor_tipi) dondur.
    Eslesme ayirici-duyarsiz (NEMAN == KG_NEMAN degil ama VITA_SAMARA == VITASAMARA).
    Her motor icinde EN UZUN anahtar once denenir (VITASAMARA, VITA'dan once).

    is_stock=True ise STOCK'a ozel config'ler ONCELIKLE denenir:
      1) STOCK_MATRIX_CONFIGS (ALOE/ZHIVIKA/VITA_SAMARA pivot stok layout'u)
      2) GENERIC'teki '<CHAIN>_STOCK' / '<CHAIN>STOCK' vertical config'i
      3) FARMAIMPEKS -> ozel 'farmaimpeks_stock' motoru (eczanesiz roll-up)
    Hicbiri yoksa normal (satis) akisina duser."""
    if not chain_or_file:
        return None, None
    nhay = _norm_key(chain_or_file)

    if is_stock:
        # NOT: FARMAIMPEKS eskiden ozel 'farmaimpeks_stock' motoruna (eczanesiz
        # roll-up, sabit 'Лист2' sayfasi) gidiyordu. Eylul 2026 formatinda stok
        # verisi eczane kirilimli 'Возраст остатков в АО' sayfasinda ('Остатки,
        # шт') ve kullanici sayfayi 'Лист' dropdown'undan seciyor. Bu yuzden
        # FARMAIMPEKS artik normal SIMPLE config ile okunur (asagi akis);
        # ozel motor + sabit 'Лист2' dayatmasi kaldirildi.
        # 1) STOCK matrix/pivot
        for _sk in sorted(STOCK_MATRIX_CONFIGS, key=lambda k: len(_norm_key(k)), reverse=True):
            if _norm_key(_sk) in nhay:
                return STOCK_MATRIX_CONFIGS[_sk], "matrix"
        # 2) GENERIC '<CHAIN>STOCK' (ornegin APREL_STOCK -> APRELSTOCK)
        want = nhay + "STOCK"
        for key, cfg in sorted(GENERIC.items(), key=lambda kv: len(_norm_key(kv[0])), reverse=True):
            nk = _norm_key(key)
            if nk.endswith("STOCK") and _norm_key(nk[:-5]) and _norm_key(nk[:-5]) in nhay:
                return cfg, "generic"
        # STOCK'a ozel bir sey bulunamadi -> normal akisa dus (asagisi)
    # --- Ulke-bazli cakisma cozumu ---
    _cu = (country or "").strip().lower()
    _is_ru = _cu in ("russia", "россия", "rusya")
    # Rusya'da bir MATRIX zinciri eslesirse (VITA_SAMARA, OVITA, ZDOROVOE, ...) matrix KAZANIR.
    # Bu, asagidaki VITA->simple override'inin VITA_SAMARA/OVITA'yi yanlislikla kapmasini onler.
    _matrix_hit = None
    if _is_ru:
        for _mk in MATRIX_CONFIGS:
            if _mk == "ASNA":   # ASNA'nin kendi ulke mantigi var (asagida)
                continue
            if _norm_key(_mk) in nhay:
                _matrix_hit = _mk
                break
    # VITA: Kazakistan'da c1 (Номенклатура ic ice), Rusya'da VITA+/VITA_TOMSK simple;
    #       VITA_SAMARA/OVITA ise matrix (yukarida yakalandi, override'a girmez)
    if "VITA" in nhay and _is_ru and _matrix_hit is None:
        # Rusya ise KZ VITA (c1) ile eslesmeyi engelle: SIMPLE VITA key'ini EN UZUN once dene
        for key, cfg in sorted(SIMPLE_CONFIGS.items(),
                               key=lambda kv: len(_norm_key(kv[0])), reverse=True):
            if _norm_key(key) in nhay and "VITA" in _norm_key(key):
                return cfg, "simple"
    if _matrix_hit is not None:
        return MATRIX_CONFIGS[_matrix_hit], "matrix"
    # ASNA: Kazakistan'da matrix, Rusya'da simple
    if "ASNA" in nhay:
        if _cu in ("russia","россия","rusya"):
            for key, cfg in SIMPLE_CONFIGS.items():
                if _norm_key(key) == "ASNA":
                    return cfg, "simple"
        else:
            if "ASNA" in MATRIX_CONFIGS:
                return MATRIX_CONFIGS["ASNA"], "matrix"

    for key in C1_CONFIGS:
        if _norm_key(key) in nhay:
            return C1_CONFIGS[key], "c1"
    for key in MATRIX_CONFIGS:
        if _norm_key(key) in nhay:
            return MATRIX_CONFIGS[key], "matrix"
    for key in KG_CONFIGS:
        if _norm_key(key) in nhay:
            return KG_CONFIGS[key], "kg"
    for key in AVROMED_CONFIGS:
        if _norm_key(key) in nhay:
            return key, "avromed"
    engines = [
        (SIMPLE_CONFIGS, "simple"),
        (SPECIAL, "special"),
        (NESTED, "nested"),
        (HORIZONTAL, "horizontal"),
        (GENERIC, "generic"),
    ]
    for table, kind in engines:
        # En uzun normalize anahtar once (yanlis kisa eslesmeyi onler)
        for key, cfg in sorted(table.items(), key=lambda kv: len(_norm_key(kv[0])), reverse=True):
            nk = _norm_key(key)
            if nk and nk in nhay:
                return cfg, kind
    return None, None


def get_stock_sheet(chain_or_file):
    """STOK modunda okunmasi gereken SABIT sayfa adini dondurur (yoksa None).
    Cok-sayfali dosyalarda (ALOE -> 'остаток', FARMAIMPEKS -> 'Лист2') ilk
    sayfa (ws.active) yanlis olabilir; bu sayfa adi _ph_open_sheet'e verilir."""
    if not chain_or_file:
        return None
    nhay = _norm_key(chain_or_file)
    # NOT: FARMAIMPEKS eskiden sabit 'Лист2' stok sayfasina zorlaniyordu. Eylul
    # 2026 formatinda stok 'Возраст остатков в АО' sayfasinda ve kullanici
    # sayfayi 'Лист' dropdown'undan seciyor; sabit dayatma kaldirildi (ayrica
    # preview artik kullanici bir sayfa sectiyse get_stock_sheet'i ezmiyor).
    # STOCK_MATRIX_CONFIGS icinde 'sheet' tanimli olanlar (ALOE -> остаток)
    for _sk in sorted(STOCK_MATRIX_CONFIGS, key=lambda k: len(_norm_key(k)), reverse=True):
        if _norm_key(_sk) in nhay:
            return STOCK_MATRIX_CONFIGS[_sk].get("sheet")
    # Vertical (SIMPLE/GENERIC) stok dosyalari icin sabit stok sayfasi esleme.
    # Cok-sayfali dosyada ilk sayfa (Закупки...) yanlis; stok ayri sayfada.
    # FARMACEVT_PLYUS: stok 'Остатки' sayfasinda (Закупки/Продажи sayfalari
    # ARASINDA; ilk sayfa Закупки oldugu icin acikca secmek gerekir).
    for _key, _sheet in _VERTICAL_STOCK_SHEETS:
        if _norm_key(_key) in nhay:
            return _sheet
    return None


# Vertical stok dosyalarinda okunacak SABIT sayfa adi (chain-adi -> sayfa).
# Cok-sayfali dosyalarda ilk/aktif sayfa yanlis olabilir; is_stock modunda
# get_stock_sheet bu sayfayi _ph_open_sheet'e verir. En uzun anahtar once.
_VERTICAL_STOCK_SHEETS = [
    ("FARMACEVT_PLYUS", "Остатки"),
    # MAGNIT: stok 'Лист1'de (tum markalar). 'Ост Солгар'/'Ост НБ' kopya
    # sayfalarina kaymamak icin Лист1 acikca secilir.
    ("MAGNIT", "Лист1"),
    # GARMONIYA_ZDOROVIYA: cok-sayfali (Продажи/Остатки/Закуп); stok 'Остатки'.
    # Aktif sayfa 'Продажи' oldugu icin acikca secmek gerekir.
    ("GARMONIYA_ZDOROVIYA", "Остатки"),
    # VASHA№1: cok-sayfali; satis+stok AYNI sayfada ('Продажи-Остатки', stok
    # sutunu 'Остаток кол-во СА'). STOCK dosyasinda ilk sayfa 'Закупки' (alim,
    # yanlis); dogru sayfa acikca secilir. Sayfa adi dosyalar arasi buyuk/
    # kucuk farkli ('Продажи-Остатки' vs 'продажи-остатки') -> _ph_match_sheet
    # case-insensitive bulur. 'Ост Солгар'/'ОСТ НБ' kopya sayfalari da var;
    # Продажи-Остатки tum markalari icerir.
    ("VASHA", "Продажи-Остатки"),
    # GUBERNSKY_APTEK STOCK: cok-sayfali (продажи/закупки); stok verisi
    # 'продажи' sayfasinda (stok sutunu 'Остатки Кол-во'/'остатки'). Ilk sayfa
    # zaten 'продажи' ama acikca secmek garantili (Eylul'de sayfa adi 'продажи '
    # sonda bosluklu -> _ph_match_sheet strip + case-insensitive bulur).
    ("GUBERNSKY_APTEK", "продажи"),
]


def all_chains():
    """Tum zincir adlari (dropdown icin)."""
    s = set()
    s.update(SPECIAL.keys()); s.update(NESTED.keys())
    s.update(HORIZONTAL.keys()); s.update(GENERIC.keys())
    s.update(SIMPLE_CONFIGS.keys())
    return sorted(s)


def parse_chain(sheet, chain_or_file, main_group, v_limit, h_limit, country="", is_stock=False):
    """Zinciri dogru motorla parse et. list[dict] doner (bulunamzsa None).

    is_stock=True: STOCK config'i secilir. Dondurulen kayitlarda miktar yine
    COUNT/AMOUNT alanlarinda gelir; stok->remaining tasimasi CAGIRAN tarafta
    (pharmacy_upload_preview_api) yapilir. 'farmaimpeks_stock' motoru eczanesiz
    urun-bazli roll-up uretir."""
    cfg, typ = get_config(chain_or_file, country, is_stock=is_stock)
    if typ == "farmaimpeks_stock":
        from .pharmacy_parser import FarmaimpeksStockParser
        return FarmaimpeksStockParser().parse(sheet, None, main_group, v_limit, h_limit)
    if cfg is None:
        return None
    if typ == "simple":
        return PharmacyParser().parse(sheet, cfg, main_group, v_limit, h_limit)
    if typ in ("generic", "special"):
        return GenericParser().parse(sheet, cfg, main_group, v_limit, h_limit)
    if typ == "nested":
        return NestedParser().parse(sheet, cfg, main_group, v_limit, h_limit)
    if typ == "horizontal":
        return HorizontalParser().parse(sheet, cfg, main_group, v_limit, h_limit)
    if typ == "avromed":
        from .pharmacy_parser import AvromedParser
        return AvromedParser().parse(sheet, None, main_group, v_limit, h_limit)
    if typ == "kg":
        from .pharmacy_parser import NestedKgParser
        return NestedKgParser().parse(sheet, cfg, main_group, v_limit, h_limit)
    if typ == "matrix":
        from .pharmacy_parser import MatrixParser
        return MatrixParser().parse(sheet, cfg, main_group, v_limit, h_limit)
    if typ == "c1":
        from .pharmacy_parser import Nested1CParser
        return Nested1CParser().parse(sheet, cfg, main_group, v_limit, h_limit)
    return None

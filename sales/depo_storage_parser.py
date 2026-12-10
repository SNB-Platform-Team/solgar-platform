"""
Tum sirket parser'larinin yerine gecen TEK parametrik motor.
Java'daki DepoStorageParser'in Python portu.

Kullanim:
    cfg = load_config(company, operation)   # admin panelden
    rows = DepoStorageParser().parse(sheet, cfg, main_group, v_limit, h_limit)

sheet: satir/kolon okunabilen bir tablo. Burada openpyxl worksheet ya da
2D liste bekleriz; _read() bunu soyutlar. rows: list[dict] (her dict bir satir,
alan -> deger). Java'daki ESIBag yerine list[dict] donuyoruz.
"""
from __future__ import annotations

import math
from typing import Optional

from .depo_parser_config import (
    DepoParserConfig, DepoColumnSpec, DepoCityRule, ParserLayout,
)


class DepoStorageParser:
    """Sirkete ozel HICBIR sey bilmez; tum davranis cfg'den gelir."""

    # ---- hucre okuma (0-indexli col/row) ----
    # sheet iki sekilde gelebilir:
    #   1) 2D liste/tuple (grid[row][col]) — read_only streaming ile okunmus,
    #      buyuk dosyalarda bellek dostu (tercih edilen yol).
    #   2) openpyxl worksheet (sheet.cell(row, col), 1-indexli) — geriye donuk.
    @staticmethod
    def _read(sheet, col: int, row: int) -> str:
        """Guvenli hucre okuma (0-indexli col/row). Bos -> ''."""
        if col < 0 or row < 0:
            return ""
        val = None
        try:
            if hasattr(sheet, "cell"):
                # openpyxl worksheet (1-indexli)
                val = sheet.cell(row=row + 1, column=col + 1).value
            else:
                # 2D liste/tuple: grid[row][col]
                if row < len(sheet):
                    r = sheet[row]
                    if col < len(r):
                        val = r[col]
        except Exception:
            return ""
        if val is None:
            return ""
        if isinstance(val, float) and val.is_integer():
            return str(int(val))
        return str(val)

    @staticmethod
    def _not_empty(s: Optional[str]) -> bool:
        return bool(s) and len(s) > 0

    @staticmethod
    def _strip_separators(count: Optional[str]) -> str:
        """Binlik/ondalik ayraclarini temizler."""
        if count is None:
            return "0"
        if "," in count or "." in count:
            count = count.replace(",", "").replace(".", "")
        return count if len(count) > 0 else "0"

    @staticmethod
    def _parse_int_safe(s: Optional[str]) -> int:
        if not s:
            return 0
        s = s.strip()
        # Muhasebe negatifi: sondaki eksi ('1.000-' = -1).
        neg = s.endswith("-")
        if neg:
            s = s[:-1].strip()
        dot = s.find(".")
        if dot >= 0:
            s = s[:dot]
        comma = s.find(",")
        if comma >= 0:
            s = s[:comma]
        # basta eksi de olabilir (zaten negatif yazilmis).
        if s.startswith("-"):
            neg = True
            s = s[1:]
        if not s:
            return 0
        try:
            v = int(s)
        except ValueError:
            return 0
        return -v if neg else v

    # ==================================================================
    def parse(self, sheet, cfg: DepoParserConfig, main_group: str,
              vertical_limit: int, horizontal_limit: int) -> list[dict]:
        if cfg.layout == ParserLayout.PIVOT:
            return self._parse_pivot(sheet, cfg, main_group, vertical_limit, horizontal_limit)
        if cfg.layout == ParserLayout.SPLIT:
            return self._parse_split(sheet, cfg, main_group, vertical_limit, horizontal_limit)
        return self._parse_vertical(sheet, cfg, main_group, vertical_limit, horizontal_limit)

    # ==================================================================
    # VERTICAL : her alan bir kolon
    # ==================================================================
    def _parse_vertical(self, sheet, cfg, main_group, v_limit, h_limit) -> list[dict]:
        out: list[dict] = []
        col_index: dict[str, int] = {}
        start_row = 0
        found = False

        for row_no in range(v_limit):
            for col_no in range(h_limit):
                cell = self._read(sheet, col_no, row_no)
                if len(cell) == 0:
                    continue
                for spec in cfg.columns:
                    if spec.is_fixed:
                        continue
                    if spec.keyword in cell:
                        col_index[spec.field] = col_no + spec.column_offset
                        if spec.anchor:
                            start_row = row_no + spec.row_offset
                            found = True
            if found:
                break

        table_index = 0
        for i in range(start_row, v_limit):
            if i <= 0:
                continue
            gate_field = "CITY" if "CITY" in col_index else "PRODUCT"
            gate_col = col_index.get(gate_field)
            if gate_col is None:
                continue
            if not self._not_empty(self._read(sheet, gate_col, i)):
                continue

            # Footer/toplam satirini atla. Iki sekilde gelebilir:
            #  1) Urun kolonu bir toplam kelimesi (ЭМИТИ: her sehrin sonundaki
            #     "Общий итог"; MEDSERVIS: "Итого по Solgar ...").
            #  2) Urun kolonu BOS ama gate (Филиал/CITY) kolonunda "ИТОГО"
            #     yaziyor (MEDSERVIS STOCK genel-toplam satiri: col0=ИТОГО,
            #     col1(urun)=bos, Конечный остаток=10632). Bu satir gate dolu
            #     oldugu icin islenir ve genel toplami adede ekler (2x).
            # Her ikisinde de satir urun degildir; sayilirsa marka toplami
            # sisirir. Bu yuzden hem PRODUCT hem gate degerini kontrol ederiz.
            prod_col = col_index.get("PRODUCT")
            if prod_col is not None and self._is_total_row(
                    self._read(sheet, prod_col, i)):
                continue
            if self._is_total_row(self._read(sheet, gate_col, i)):
                continue

            city_raw = (self._read(sheet, col_index["CITY"], i).strip()
                        if "CITY" in col_index else None)
            city = self._apply_mapping(cfg, city_raw)

            count = cfg.default_count
            count_col = col_index.get("COUNT")
            if count_col is not None:
                raw = self._read(sheet, count_col, i)
                count = raw if self._not_empty(raw) else cfg.default_count
                if self._spec_strips(cfg, "COUNT"):
                    count = self._strip_separators(count)

            # COUNT_ADD: ikinci bir sayac kolonu varsa COUNT'a eklenir (ornegin
            # Protek STOCK: 'всего' + 'входящий транзит'). Her ikisi de sayi.
            add_col = col_index.get("COUNT_ADD")
            if add_col is not None:
                add_raw = self._read(sheet, add_col, i)
                if self._not_empty(add_raw):
                    count = str(self._parse_int_safe(count)
                                + self._parse_int_safe(add_raw))

            split = self._matching_split(cfg, city_raw)
            if split is not None:
                self._emit_split_row(out, table_index, cfg, col_index, sheet, i, main_group, split, count)
                table_index += 1
                count = self._split_remainder(count, split)

            self._write_row(out, table_index, cfg, col_index, sheet, i, main_group, city, count)
            table_index += 1

        return out

    # ==================================================================
    # PIVOT : sehirler kolon basliklarinda
    # ==================================================================
    def _parse_pivot(self, sheet, cfg, main_group, v_limit, h_limit) -> list[dict]:
        out: list[dict] = []
        product_column = start_column = start_row = city_row = 0
        found = False

        anchor_row = 0
        for row_no in range(v_limit):
            for col_no in range(h_limit):
                if cfg.pivot_product_keyword and cfg.pivot_product_keyword in self._read(sheet, col_no, row_no):
                    product_column = col_no
                    start_column = col_no + cfg.pivot_first_data_column_offset
                    start_row = row_no + cfg.pivot_first_data_row_offset
                    city_row = row_no + cfg.pivot_city_row_offset
                    anchor_row = row_no
                    found = True
                    break
            if found:
                break
        if not found:
            return out

        # TOLERANS: config'in isaret ettigi city_row (sehir/depo basliklari satiri)
        # BOS ise (o satirdaki veri kolonlarinda gecerli baslik yok), alternatif
        # satirlari dene ve EN COK gecerli baslik iceren satiri sec. Ayni
        # distributorun dosya formati aylar arasinda kayabiliyor (ornek VTIME:
        # bir ay 'Product' ve depolar AYNI satirda, baska ay depolar bir UST
        # satirda). Config degeri zaten doluysa HIC degismez -> diger tum
        # distributorler ve dogru formatli dosyalar etkilenmez (regresyon yok).
        stride_probe = getattr(cfg, "pivot_col_stride", 1) or 1

        def _city_row_fill(cr):
            if cr < 0:
                return 0
            n = 0
            col = start_column
            while col < h_limit:
                h = self._read(sheet, col, cr)
                if self._not_empty(h) and not self._is_total_row(h):
                    n += 1
                col += stride_probe
            return n

        if _city_row_fill(city_row) == 0:
            best_cr, best_n = city_row, 0
            # aday satirlar: urun basligi satiri, bir ustu, bir alti
            for cand in (anchor_row, anchor_row - 1, anchor_row + 1):
                n = _city_row_fill(cand)
                if n > best_n:
                    best_cr, best_n = cand, n
            if best_n > 0:
                city_row = best_cr

        table_index = 0
        stride = getattr(cfg, "pivot_col_stride", 1) or 1
        # NOT: v_limit/h_limit SON satir/kolonu da dahil et (eskiden -1 ile son
        # satir/kolon atlaniyordu -> Пульс'te son urun '1560' kayboluyordu).
        # Bos satir/kolon zaten asagida not_empty ile atlanir, dolu olan eklenir.
        for col in range(start_column, h_limit, stride):
            # Toplam/footer KOLONUNU atla: sehir basligi "Итого"/"Всего"/
            # "Общий итог" ise bu kolon bir satir-toplami kolonudur, gercek
            # sehir degil. Islenirse her urun hem sehirlerde hem toplam
            # kolonunda sayilir ve adet 2'ye katlanir (ЭМИТИ: 8931 -> 17862).
            city_header = self._read(sheet, col, city_row)
            if self._is_total_row(city_header):
                continue
            for i in range(start_row, v_limit):
                city_raw = self._read(sheet, col, city_row)
                if not self._not_empty(city_raw):
                    continue
                city = self._apply_mapping(cfg, city_raw)
                product = self._read(sheet, product_column, i)
                # Footer/toplam satirini atla (ör. Катрен'de son satir "Итого").
                # Aksi halde "Итого" bir urun gibi islenip marka toplamina
                # eklenir ve adet ikiye katlanir (SOLGAR 40042 -> 85584 hatasi).
                if self._is_total_row(product):
                    continue
                count = self._read(sheet, col, i)
                if not self._not_empty(count):
                    count = cfg.default_count
                if self._spec_strips(cfg, "COUNT"):
                    count = self._strip_separators(count)

                split = self._matching_split(cfg, city_raw)
                if split is not None:
                    part = self._split_share(count, split)
                    if part != "0":
                        self._put_row(out, table_index, cfg, main_group, split.split_city, product, part)
                        table_index += 1
                    count = self._split_remainder(count, split)

                self._put_row(out, table_index, cfg, main_group, city, product, count)
                table_index += 1
        return out

    # ==================================================================
    # SPLIT : tek toplam adet, sabit yuzdelerle bolunur
    # ==================================================================
    def _parse_split(self, sheet, cfg, main_group, v_limit, h_limit) -> list[dict]:
        out: list[dict] = []
        product_column = count_column = start_row = 0
        found = False

        for row_no in range(v_limit):
            for col_no in range(h_limit):
                cell = self._read(sheet, col_no, row_no)
                if cfg.split_product_keyword and cfg.split_product_keyword in cell:
                    product_column = col_no
                    start_row = row_no + cfg.split_row_offset
                    if cfg.split_count_keyword is None:
                        count_column = col_no + cfg.split_count_column_offset
                        found = True
                        break
                if cfg.split_count_keyword and cfg.split_count_keyword in cell:
                    count_column = col_no
                    found = True
                    break
            if found:
                break
        if not found:
            return out

        table_index = 0
        for i in range(start_row, v_limit - 1):
            if i <= 0:
                continue
            product = self._read(sheet, product_column, i)
            if not self._not_empty(product):
                continue
            count_str = self._read(sheet, count_column, i)
            if not self._not_empty(count_str):
                continue

            total = self._parse_int_safe(count_str)
            assigned = 0
            for t in range(1, len(cfg.split_targets)):
                tgt = cfg.split_targets[t]
                part = round((total / 100.0) * tgt.percent)
                assigned += part
                self._put_row(out, table_index, cfg, main_group, tgt.city, product, str(part))
                table_index += 1
            if cfg.split_targets:
                main = cfg.split_targets[0]
                self._put_row(out, table_index, cfg, main_group, main.city, product, str(total - assigned))
                table_index += 1
        return out

    # ---------------------------------------------------------------------
    # Yardimcilar
    # ---------------------------------------------------------------------
    def _write_row(self, out, idx, cfg, col_index, sheet, row, main_group, city, count):
        rec = {}
        for spec in cfg.columns:
            if spec.is_fixed:
                value = spec.fixed_value
            elif spec.field == "CITY":
                value = city
            elif spec.field == "COUNT":
                value = count
            else:
                col = col_index.get(spec.field)
                value = "" if col is None else self._read(sheet, col, row)
            rec[spec.field] = value
        self._ensure_common(rec, cfg, main_group)
        out.append(rec)

    def _emit_split_row(self, out, idx, cfg, col_index, sheet, row, main_group, split, count):
        share = self._split_share(count, split)
        self._write_row(out, idx, cfg, col_index, sheet, row, main_group, split.split_city, share)

    def _put_row(self, out, idx, cfg, main_group, city, product, count):
        rec = {"CITY": city, "PRODUCT": product or "", "COUNT": count}
        for spec in cfg.columns:
            if spec.is_fixed and spec.field not in ("CITY", "PRODUCT", "COUNT"):
                rec[spec.field] = spec.fixed_value
        self._ensure_common(rec, cfg, main_group)
        out.append(rec)

    def _ensure_common(self, rec, cfg, main_group):
        rec["AMOUNT"] = cfg.default_amount
        rec["MAINGROUP"] = main_group

    def _apply_mapping(self, cfg, city_raw):
        if city_raw is None:
            return None
        for r in cfg.city_rules:
            if not r.split and r.remap_city is not None and r.matches(city_raw):
                return r.remap_city
        return city_raw

    # Pivot/footer: urun adi bir genel-toplam satirina isaret ediyor mu?
    # Depo pivot dosyalarinin son satiri genelde "Итого"/"Всего"/"Total"dur ve
    # urun degildir; sayilirsa marka toplami sisirir. Tam eslesme (trim+lower)
    # ile atlanir — gercek urun adlarinin icinde bu kelimeler gecse de (nadir)
    # yanlis atlanmamasi icin sadece satirin TAMAMI bu kelimeyse atlanir.
    _TOTAL_ROW_WORDS = {
        "итого", "всего", "total", "итого:", "всего:",
        "общий итог", "общий итог:", "общий", "итог", "итог:",
        "grand total", "общий итого",
    }
    # Ara-toplam PREFIX'leri: "Итого по <grup>" / "Всего по <grup>" gibi
    # satirlar urun DEGIL, bir grup ara-toplamidir (ornek MEDSERVIS STOCK:
    # "Итого по Solgar Эстер-С..."). Sayilirsa gercek urunlerin ~2 kati sisirir.
    # Bu kalip cok spesifik oldugu icin gercek urun adlariyla cakismaz.
    _TOTAL_ROW_PREFIXES = ("итого по", "всего по", "итог по")

    def _is_total_row(self, product) -> bool:
        if product is None:
            return False
        p = str(product).strip().lower().replace("ё", "е")
        p = p.rstrip(".: ").strip()
        if p in {w.rstrip(".: ").strip() for w in self._TOTAL_ROW_WORDS}:
            return True
        # "Итого по ..." / "Всего по ..." ara-toplamlari.
        return any(p.startswith(pre) for pre in self._TOTAL_ROW_PREFIXES)

    def _matching_split(self, cfg, city_raw):
        if city_raw is None:
            return None
        for r in cfg.city_rules:
            if r.split and r.matches(city_raw):
                return r
        return None

    def _split_share(self, count, rule):
        c = self._parse_int_safe(count)
        if c > rule.split_threshold:
            return str(math.ceil((c * rule.split_percent) / 100.0))
        return "0"

    def _split_remainder(self, count, rule):
        c = self._parse_int_safe(count)
        if c > rule.split_threshold:
            share = math.ceil((c * rule.split_percent) / 100.0)
            return str(c - share)
        return count

    def _spec_strips(self, cfg, field_name):
        return any(s.field == field_name and s.strip_separators for s in cfg.columns)

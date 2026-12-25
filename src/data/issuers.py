"""The files of the issuers of Phase 8, M1 (addendum 9, M1, and addendum 10, N1 to N3): how the table of distributions of one fund
is read. No network.

A file may also have prices, returns and dates later than 2025-11-30. So:

- only one table is read, the one with an ex-date, a record date, a payable date and an amount in its headers, wherever it is;
- of it, only the rows of the fund with an ex-date from 2006-01-01 to 2025-11-30. To know that, the fund and the ex-date
  of the other rows are looked at, and nothing else of them. Of the rows before 2006 one fact is kept: that there are some.
  Without it, nobody knows if the table reaches back to the first day (N3);
- a row with an ex-date and an amount is valid without a record or payable date, which stays empty (None);
- a payable or record date later than 2025-11-30 of a payment inside the window is left out (None);
- in a table without a total, a number in a column that is not known refuses the file: it could be part of the amount (N3);
- a problem is told with the number of the row and the kind of cell, never with a value.

The format is recognised by the content: ``.xlsx`` (a ZIP with XML), Excel in XML of 2003, or CSV. If the table is not
recognised, ``structure`` says what the file has: type, number of sheets, and the headers of a closed list of usual words
(``shown``). Everything else, also the name of a sheet, is the fixed text ``(text)`` (N2).
"""

from __future__ import annotations

import csv
import io
import math
import re
import zipfile
from xml.etree import ElementTree

import pandas as pd

from src.fund_audit import END, START, iso, name_matches

ISSUERS = ("SPY", "EFA", "EEM", "IEF")                                  # M1
# The whole name, because "iShares MSCI EAFE Growth ETF" and others have the same words
TITLES = {"EFA": "ishares msci eafe etf", "EEM": "ishares msci emerging markets etf",
          "IEF": "ishares 7 10 year treasury bond etf"}
MAX_BYTES = 300_000_000                                                 # of one part, once open: more is not such a file
HEADERS_SHOWN = 6                                                       # of each sheet, when the table is not recognised

XLSX, XML_2003, CSV = "Excel .xlsx (ZIP with XML)", "Excel in XML of 2003", "text in columns (CSV)"

ROLES = {
    "ex": r"ex ?(dividend|div|distribution)? ?date",
    "record": r"record ?(date)?|date of record",
    "payable": r"(pay|payable|payment|paid|distribution payable|distribution payment) ?(date)?|date paid",
    "total": r"total( cash)?( distributions?| dividends?)?( amount)?( per share)?",
    "amount": r"(cash )?(distributions?|dividends?)( amount)?( per share)?|(cash |payment )?amount( per share)?",
    "identifier": r"cusip|isin|sedol",                                  # their digits are not an amount
    "part": r".*\b(income|short term|long term|capital gains?|return of capital|roc|special|supplemental)\b.*",
    "ticker": r"((fund|etf|trading) )?(ticker|symbol)( symbol)?",
    "name": r"(fund|etf)( name)?|name",
}
# N2: the closed list. A header is shown only if each of its words is here, or if it is one of the whole texts with "fund" or "etf",
# because a word like "fund" is also in the names of companies
USUAL_WORDS = frozenset(
    "amount as beta calendar capital cash close code currency cusip date declaration declared distribution distributions div dividend "
    "dividends effective ex exchange foreign frequency gain gains identifier in inception income isin location long lt market name nav "
    "net notional of on ordinary paid pay payable payment per period price qualified quantity rate reinvest reinvestment record return "
    "roc sector sedol share shares short special st supplemental symbol tax term ticker total type value volume weight year yield".split())
USUAL_TEXTS = frozenset(f"{f}{x}" for f in ("fund", "etf") for x in ("", " name", " ticker", " symbol"))
HIDDEN = "(text)"
MONTHS = {m: n for n, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), start=1)}
FULL_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
               "december", "sept")
EMPTY = {"", "-", "--", "---", "n/a", "na", "\u2013", "\u2014"}


class IssuerError(ValueError):
    """The file cannot be used. Its text has no value of the file. ``structure``: what may be shown of it."""

    def __init__(self, text: str, structure: list[str] | None = None):
        super().__init__(text)
        self.structure = structure or []


# --- cells --------------------------------------------------------------------------------------------

def norm(cell) -> str:
    """Lower case letters and digits, one space between words, without the currency: how headers and names are compared."""
    text = re.sub(r"[^a-z0-9]+", " ", str(cell).lower()).strip()
    return re.sub(r"( (in )?(us|usd))+$", "", text)


def shown(cell) -> str:
    """What may be shown of a cell (N2): its words, if all are in the closed list, without signs or digits; if not, ``(text)``."""
    text = norm(cell)
    usual = text in USUAL_TEXTS or text and len(text.split()) <= 6 and USUAL_WORDS.issuperset(text.split())
    return text if isinstance(cell, str) and usual else HIDDEN


def is_empty(cell) -> bool:
    return cell is None or isinstance(cell, str) and cell.strip().lower() in EMPTY


def _day(year: int, month: int, number: int) -> pd.Timestamp | None:
    year += 0 if year >= 100 else 2000 if year < 70 else 1900
    try:
        return pd.Timestamp(year=year, month=month, day=number, tz="UTC")
    except ValueError:
        return None


def read_date(cell, base: str = "1899-12-30") -> pd.Timestamp | None:
    """00:00 UTC of a date written as text or as a number of Excel (days since ``base``); None if it is not a date.

    With slashes it is month/day/year: both issuers write for the United States."""
    if isinstance(cell, str):
        text = cell.strip()
        if found := re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})(?:[T ]00:00(?::00(?:\.0+)?)?Z?)?", text):
            return _day(*map(int, found.groups()))
        if found := re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4}|\d{2})", text):
            m, d, y = map(int, found.groups())
            return _day(y, m, d)
        month = None
        if found := re.fullmatch(r"([A-Za-z]{3,9})\.? (\d{1,2}),? (\d{4})", text):
            month, d, y = found.groups()
        elif found := re.fullmatch(r"(\d{1,2})[- ]([A-Za-z]{3,9})[- ](\d{4}|\d{2})", text):
            d, month, y = found.groups()
        if month:
            low = month.lower()
            return _day(int(y), MONTHS[low[:3]], int(d)) if low in MONTHS or low in FULL_MONTHS else None
        if not re.fullmatch(r"\d+(\.0+)?", text):
            return None
        cell = float(text)
    if not isinstance(cell, (int, float)) or not math.isfinite(cell) or cell != int(cell):
        return None
    n = int(cell)
    if 19_000_101 <= n <= 20_991_231:                                   # 20080624
        return _day(n // 10_000, n // 100 % 100, n % 100)
    return pd.Timestamp(base, tz="UTC") + pd.Timedelta(days=n) if 20_000 <= n <= 80_000 else None


def read_amount(cell) -> float | None:
    """The number of a cell, with ``$`` and commas of thousands or without them; None if it is not a number."""
    if isinstance(cell, str):
        text = cell.strip().replace("$", "").strip()
        if not re.fullmatch(r"-?(\d{1,3}(,\d{3})+|\d+)?(\.\d+)?([eE]-?\d+)?", text) or not re.search(r"\d", text):
            return None
        cell = float(text.replace(",", ""))
    return float(cell) if isinstance(cell, (int, float)) and math.isfinite(cell) else None


# --- the three formats --------------------------------------------------------------------------------
# A sheet is (name, rows), and a row is (number, {column: cell}). A cell is a text or a number, and an empty one is absent.
# Where the numbers of the rows jump, one empty row is put: an empty row ends a table.

def _local(element) -> str:
    return element.tag.rsplit("}", 1)[-1]


def _attribute(element, name: str) -> str | None:
    return next((v for k, v in element.attrib.items() if k.rsplit("}", 1)[-1] == name), None)


def _parse(text: str | bytes) -> ElementTree.Element:
    """The tree of an XML. One that defines its own entities is refused: a spreadsheet does not need them."""
    if ("<!DOCTYPE" if isinstance(text, str) else b"<!DOCTYPE") in text or len(text) > MAX_BYTES:
        raise IssuerError("its XML is not the one of a spreadsheet")
    try:
        return ElementTree.fromstring(text)
    except ElementTree.ParseError:
        raise IssuerError("its XML is damaged or cut") from None


def _with_gaps(rows) -> list[tuple[int, dict]]:
    out, last = [], 0
    for number, cells in rows:
        if number > last + 1:
            out.append((number - 1, {}))
        out.append((number, {c: v for c, v in cells.items() if not is_empty(v)}))
        last = number
    return out


def _number(text: str):
    try:
        return float(text)
    except ValueError:
        return text


def _xlsx(blob: bytes) -> tuple[list, str]:
    try:
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            sizes = {i.filename: i.file_size for i in z.infolist()}

            def part(name):
                if sizes[name] > MAX_BYTES:
                    raise IssuerError("a part of it is too large")
                return _parse(z.read(name))

            book = part("xl/workbook.xml")
            targets = {_attribute(r, "Id"): _attribute(r, "Target") for r in part("xl/_rels/workbook.xml.rels")}
            shared = []
            if "xl/sharedStrings.xml" in sizes:
                for item in part("xl/sharedStrings.xml"):               # the phonetic guides (rPh) are not part of the text
                    pieces = [t for x in item if _local(x) != "rPh" for t in ([x] if _local(x) == "t" else x) if _local(t) == "t"]
                    shared.append("".join(t.text or "" for t in pieces))
            base = "1904-01-01" if any(_attribute(x, "date1904") in ("1", "true") for x in book if _local(x) == "workbookPr") \
                else "1899-12-30"
            sheets = []
            for sheet in (s for x in book if _local(x) == "sheets" for s in x):
                target = targets[_attribute(sheet, "id")]
                path = target.lstrip("/") if target.startswith("/") else f"xl/{target}"
                if "worksheets" in path:                                # a sheet with only a chart has no cells
                    sheets.append((_attribute(sheet, "name") or "", _with_gaps(_xlsx_rows(part(path), shared))))
            return sheets, base
    except (zipfile.BadZipFile, KeyError, IndexError, EOFError, NotImplementedError, RuntimeError, zipfile.zlib.error):
        raise IssuerError("the ZIP is damaged, cut, or not the one of a spreadsheet") from None


def _xlsx_rows(tree, shared: list):
    last = 0
    for row in (r for x in tree if _local(x) == "sheetData" for r in x):
        last = int(_attribute(row, "r") or last + 1)
        cells, column = {}, -1
        for cell in row:
            letters = re.match(r"[A-Z]+", _attribute(cell, "r") or "")
            column = column + 1 if letters is None else 0
            for letter in letters.group() if letters else "":
                column = 26 * column + ord(letter) - 64
            column -= 1 if letters else 0
            kind = _attribute(cell, "t") or "n"
            if kind == "inlineStr":
                cells[column] = "".join(t.text or "" for t in cell.iter() if _local(t) == "t")
                continue
            value = next((v.text for v in cell if _local(v) == "v"), None)
            if value is not None and kind != "e":
                cells[column] = shared[int(value)] if kind == "s" else _number(value) if kind == "n" else value
        yield last, cells


def _xml_2003(text: str) -> list:
    """iShares may write ``&`` without its escape, which is not valid XML: it is escaped here."""
    text = re.sub(r"&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)", "&amp;", re.sub(r"^\s*<\?xml.*?\?>", "", text, flags=re.S))
    tree = _parse(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text).strip())

    def rows(sheet):
        last = 0
        for row in (r for t in sheet if _local(t) == "Table" for r in t if _local(r) == "Row"):
            last = int(_attribute(row, "Index") or last + 1)
            cells, column = {}, -1
            for cell in (c for c in row if _local(c) == "Cell"):
                column = int(_attribute(cell, "Index") or column + 2) - 1
                data = next((d for d in cell if _local(d) == "Data"), None)
                if data is not None:
                    value = "".join(data.itertext()).strip()
                    cells[column] = _number(value) if _attribute(data, "Type") == "Number" else value
                column += int(_attribute(cell, "MergeAcross") or 0)
            yield last, cells

    return [(_attribute(s, "Name") or "", _with_gaps(rows(s))) for s in tree if _local(s) == "Worksheet"]


def _csv(text: str) -> list:
    best = []
    for delimiter in (",", ";", "\t"):
        try:
            rows = [(n, dict(enumerate(c.strip() for c in r)))
                    for n, r in enumerate(csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True), start=1)]
        except csv.Error:
            continue
        sheets = [("", _with_gaps(rows))]
        if find_tables(sheets):
            return sheets
        best = max(best, sheets, key=lambda s: sum(len(r) for _, rs in s for _, r in rs))
    if not best:
        raise IssuerError("its columns are damaged or cut")
    return best


def read_sheets(blob: bytes) -> tuple[str, list, str]:
    """``(type, sheets, base)``. ``base``: the day 0 of its dates written as numbers."""
    if not blob or len(blob) > MAX_BYTES:
        raise IssuerError("it is empty or too large")
    if blob[:4] == b"PK\x03\x04":
        try:
            return XLSX, *_xlsx(blob)
        except IssuerError as error:
            raise IssuerError(str(error), ["type: ZIP"]) from None
    if blob[:4] == b"\xd0\xcf\x11\xe0":
        raise IssuerError("its format is not one of the three", ["type: old binary Excel (.xls)"])
    try:
        text = blob.decode("utf-16" if blob[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8")
    except UnicodeDecodeError:
        text = blob.decode("cp1252", errors="replace")
    text = re.sub("^(?:\ufeff|\u00ef\u00bb\u00bf|\\s)+", "", text)      # the mark at the start, also if it was written twice
    if re.match(r"(?i)<!doctype html|<html", text) or "\x00" in text or "%PDF" in text[:10]:
        raise IssuerError("its format is not one of the three", ["type: a web page, a PDF or another format"])
    if text.startswith("<"):
        try:
            sheets = _xml_2003(text)
        except IssuerError as error:
            raise IssuerError(str(error), ["type: XML", f"sheets: {len(re.findall(r'<(?:[A-Za-z]+:)?Worksheet[ >]', text))}"]) from None
        if not sheets:
            raise IssuerError("its format is not one of the three", ["type: XML without sheets"])
        return XML_2003, sheets, "1899-12-30"
    return CSV, _csv(text), "1899-12-30"


# --- the table ----------------------------------------------------------------------------------------

def roles(cells: dict) -> dict[str, list[int]]:
    """``{role: [columns]}`` of a row, taken as headers. A header has one role: the first of ``ROLES`` that fits it."""
    out: dict = {}
    for column, cell in cells.items():
        role = next((r for r, pattern in ROLES.items() if isinstance(cell, str) and re.fullmatch(pattern, norm(cell))), None)
        if role:
            out.setdefault(role, []).append(column)
    return out


def find_tables(sheets: list) -> list[tuple[list, int, dict]]:
    """``(rows, position of the headers, roles)`` of each table of distributions."""
    found = []
    for _, rows in sheets:
        for position, (_, cells) in enumerate(rows):
            r = roles(cells)
            if {"ex", "record", "payable"} <= set(r) and ("total" in r or "amount" in r):
                found.append((rows, position, r))
    return found


def structure(kind: str, sheets: list) -> list[str]:
    """The type, the number of sheets and what looks like headers (N2): a row of at least three texts, none a number or a date, with
    one that may be ``shown``, just before a row with a number or a date."""
    out = [f"type: {kind}", f"sheets: {len(sheets)}"]
    valued = lambda c: read_date(c) is not None or read_amount(c) is not None                           # noqa: E731
    for _, rows in sheets:
        out.append(f"sheet: {HIDDEN}")
        full = [cells for _, cells in rows if cells]
        n = 0
        for cells, after in zip(full, full[1:]):
            if len(cells) >= 3 and not any(valued(c) for c in cells.values()) and any(valued(c) for c in after.values()) \
                    and any(shown(c) != HIDDEN for c in cells.values()) and n < HEADERS_SHOWN:
                out.append("  headers: " + " | ".join(shown(c) for _, c in sorted(cells.items())))
                n += 1
    return out


def _is_title(cell, fund: str) -> bool:
    title, text = TITLES.get(fund), norm(cell)
    return title is not None and re.fullmatch(rf"(fund )?(name )?{title}( {fund.lower()})?", text) is not None


def _check_title(sheets: list, fund: str) -> None:
    """The name of the fund is in the file, in a row that is a title (one or two cells), and no other fund of iShares is."""
    titles = [c for _, rows in sheets for _, cells in rows if len(cells) <= 2 for c in cells.values()
              if isinstance(c, str) and re.fullmatch(r"(fund )?(name )?ishares .{1,80} etf( [a-z]{2,5})?", norm(c))]
    if not titles:
        raise IssuerError("the name of the fund is not inside the file")
    if not all(_is_title(t, fund) for t in titles):
        raise IssuerError("it has the name of another fund")


def _clean(cell) -> str:
    return re.sub("[\u00ae\u2122\u2120]", "", str(cell))


def _is_note(cells: dict, fund: str) -> bool:
    """A line of text under the table. The name of the fund alone is not one: it is a row that was cut."""
    if len(cells) != 1:
        return False
    cell = next(iter(cells.values()))
    return isinstance(cell, str) and len(re.findall(r"\b[A-Za-z]{2,}\b", cell)) >= 2 and not _is_title(cell, fund) \
        and not (len(cell) <= 60 and name_matches(fund, _clean(cell)))


def read_payments(blob: bytes, fund: str) -> dict:
    """``{"format", "payments", "rows_before_2006", "rows_of_zero"}`` of the fund.

    ``payments``: ``{"ex_date", "record_date", "payable_date", "amount"}``, by ex-date. A row of 0 says that nothing was paid:
    it is counted and it is not a payment. Anything else that cannot be read refuses the whole file."""
    kind, sheets, base = read_sheets(blob)
    try:
        return {"format": kind} | _payments(sheets, base, fund)
    except IssuerError as error:
        raise IssuerError(str(error), structure(kind, sheets)) from None


def _may_be_an_amount(cell, base: str) -> bool:
    """A cell of a column that is not known: it has a digit, and it is not a 0 nor a date."""
    return re.search(r"\d", str(cell)) is not None and read_amount(cell) != 0 and read_date(cell, base) is None


def _payments(sheets: list, base: str, fund: str) -> dict:
    tables = find_tables(sheets)
    if len(tables) != 1:
        raise IssuerError("no table has an ex-date, a record date, a payable date and an amount in its headers" if not tables
                          else f"{len(tables)} tables look like the one of distributions")
    rows, position, r = tables[0]
    if any(len(r.get(role, [])) > 1 for role in ("ex", "record", "payable", "total", "ticker", "name")) \
            or "total" not in r and len(r["amount"]) > 1:
        raise IssuerError("two columns have the same header")
    ex, record, payable = (r[k][0] for k in ("ex", "record", "payable"))
    amount = r["total" if "total" in r else "amount"][0]
    parts = [] if "total" in r else r.get("part", [])
    known = {c for role, columns in r.items() for c in columns}
    ticker, name = (r.get(k, [None])[0] for k in ("ticker", "name"))
    if ticker is None and (name is None or fund not in TITLES):
        # one table for one fund: iShares. The table of State Street has many funds, so it needs the column of the ticker
        if fund not in TITLES:
            raise IssuerError("the table has no column with the ticker of the fund")
        _check_title(sheets, fund)

    payments, seen, before, zeros, started, ended = [], set(), False, 0, False, False
    for number, cells in rows[position + 1:]:
        date = lambda c: read_date(cells.get(c), base)                  # noqa: E731, B023 (used only in this turn)
        if not cells:
            ended = started
            continue
        if ended:
            if date(ex) is not None and (date(record) or date(payable) or read_amount(cells.get(amount)) is not None):
                raise IssuerError(f"row {number}: the table goes on after an empty row")
            continue
        if _is_note(cells, fund):
            continue
        started = True
        if ticker is not None or name is not None:
            of = cells.get(name if ticker is None else ticker)
            if of is None:
                raise IssuerError(f"row {number}: it does not say its fund")
            if not (_is_title(of, fund) if ticker is None else str(of).strip().upper() == fund):
                continue
        when = date(ex)
        if when is None:
            raise IssuerError(f"row {number}: the ex-date is missing or cannot be read")
        if when > END:
            continue
        if when < START:
            before = True
            continue
        if ticker is not None and name is not None and not name_matches(fund, _clean(cells.get(name))):
            raise IssuerError(f"row {number}: the name is not the one of the fund")
        dates = [date(c) for c in (record, payable)]                    # one that is absent stays empty (N3)
        if any(d is None and c in cells for d, c in zip(dates, (record, payable))):
            raise IssuerError(f"row {number}: the record date or the payable date cannot be read")
        value = read_amount(cells.get(amount))
        if value is None or value < 0:
            raise IssuerError(f"row {number}: the amount is missing or cannot be read")
        if any(read_amount(cells[c]) != 0 for c in parts if c in cells):
            raise IssuerError(f"row {number}: it has parts and the table has no total")
        if "total" not in r and any(_may_be_an_amount(cells[c], base) for c in cells.keys() - known):                      # N3
            raise IssuerError(f"row {number}: the table has no total, and a column that is not known could be part of the amount")
        if (key := (when, *dates, value)) in seen:
            raise IssuerError(f"row {number}: it repeats another row")
        seen.add(key)
        if value == 0:
            zeros += 1
            continue
        kept = [None if d is None or d > END else iso(d) for d in dates]
        payments.append({"ex_date": iso(when), "record_date": kept[0], "payable_date": kept[1], "amount": value})
    if ticker is not None and name is None and not any(
            isinstance(c, str) and len(c) <= 60 and name_matches(fund, _clean(c)) for _, rs in sheets for _, cs in rs for c in cs.values()):
        raise IssuerError("the name of the fund is not inside the file")
    if not payments:
        raise IssuerError(f"it has no payment of {fund} between {iso(START)} and {iso(END)}")
    payments.sort(key=lambda p: (p["ex_date"], p["amount"]))
    if not before and int(payments[0]["ex_date"][:4]) > START.year:
        raise IssuerError(f"the table does not reach back to {START.year}, so it does not count (N1)")
    return {"payments": payments, "rows_before_2006": before, "rows_of_zero": zeros}

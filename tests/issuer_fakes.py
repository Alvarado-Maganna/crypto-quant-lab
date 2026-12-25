"""Invented files of the issuers for the tests of Phase 8 M1 (addendum 9), written by hand in the three formats. The real files were
not seen: the shapes here are guesses. Every price, return and late date in them is a mark that must never come out."""
import io
import zipfile
from datetime import date
from xml.sax.saxutils import escape

PRICE, RETURN, LATE_AMOUNT = 91357.246, 86420.97531, 7.654321            # marks: none may be shown, saved or used
LATE = date(2026, 3, 19)
MARKS = ("91357", "86420", "7.654", "2026-03", "Mar 19", "19-Mar", "03/19", "46100", "Secret")
TITLES = {"EFA": "iShares MSCI EAFE ETF", "EEM": "iShares MSCI Emerging Markets ETF", "IEF": "iShares 7-10 Year Treasury Bond ETF"}
HEADERS = ["Record Date", "Ex-Date", "Payable Date", "Total Distribution", "Income", "ST Cap Gains"]


def serial(d: date) -> int:
    return (d - date(1899, 12, 30)).days


def pay(ex, amount, record=None, payable=None):
    """A row of the table of iShares, in the order of ``HEADERS``."""
    ex = date.fromisoformat(ex) if isinstance(ex, str) else ex
    return [record or ex, ex, payable or ex, amount, amount, "--"]


def quarterly(first=2003, last=2025, amount=0.25):
    return [pay(date(y, m, 20), round(amount + 0.001 * m, 4)) for y in range(last, first - 1, -1) for m in (12, 9, 6, 3)
            if date(y, m, 20) <= date(2025, 11, 30)]


def ishares(fund, payments=None, headers=HEADERS, title=None, notes=True):
    """``[(sheet, rows)]``: holdings, historical prices and performance beside the distributions."""
    title = TITLES[fund] if title is None else title
    payments = quarterly() if payments is None else payments
    late = [pay(LATE, LATE_AMOUNT)]
    return [
        ("Holdings", [[LATE], [title], ["Inception Date", date(2001, 8, 14)], ["Shares Outstanding", PRICE], [],
                      ["Ticker", "Name", "Sector", "Price"], ["AAA", "Secret Holding AT&T", "Banks", PRICE]]),
        ("Historical", [["As Of", "NAV per Share", "Ex-Dividends", "Shares Outstanding"],
                        [LATE, PRICE, LATE_AMOUNT, 1000], [date(2025, 11, 28), PRICE, "--", 1000]]),
        ("Performance", [["Period", "Total Return", "Benchmark"], ["One year", RETURN, RETURN]]),
        ("Distributions", [headers, *late, *payments, *([[], ["Past distributions are not a promise of future ones"]] if notes else [])]),
    ]


def state_street(rows=None, headers=("Fund Name", "Ticker", "CUSIP", "Ex-Date", "Record Date", "Payable Date", "Dividend ($)",
                                      "Short Term Capital Gains", "Long Term Capital Gains")):
    """Many funds in one table, newest first."""
    out = []
    for name, ticker, scale in (("SPDR\u00ae Secret Sector ETF", "XLX", 40000), ("SPDR\u00ae S&P 500\u00ae ETF Trust", "SPY", 1),
                                ("SPDR\u00ae Secret Bond ETF", "XBX", 50000)):
        for r in [pay(LATE, LATE_AMOUNT), *(quarterly(1998) if rows is None or ticker != "SPY" else rows)]:
            out.append([name, ticker, "00000X000", r[1], r[0], r[2], r[3] if r[3] is None else scale * r[3], 0, 0])
    return [("Performance", [["Fund Name", "Ticker", "Total Return"], ["SPDR Secret", "XLX", RETURN]]),
            ("Distributions", [["Historical distributions"], [], list(headers), *out])]


def text_date(d: date) -> str:
    return f"{d:%b} {d.day}, {d.year}"


def as_xlsx(sheets, dates="number") -> bytes:
    """``dates``: "number" (days of Excel) or "text"."""
    strings, parts = [], {}

    def cell(ref, v):
        if isinstance(v, date):
            v = serial(v) if dates == "number" else text_date(v)
        if isinstance(v, str):
            strings.append(v)
            return f'<c r="{ref}" t="s"><v>{len(strings) - 1}</v></c>'
        return f'<c r="{ref}"><v>{v}</v></c>'
    for i, (_, rows) in enumerate(sheets, start=1):
        xml = "".join(f'<row r="{n}">' + "".join(cell(f"{chr(65 + c)}{n}", v) for c, v in enumerate(row) if v is not None) + "</row>"
                      for n, row in enumerate(rows, start=1) if row)
        parts[f"xl/worksheets/sheet{i}.xml"] = f'<worksheet xmlns="urn:m"><sheetData>{xml}</sheetData></worksheet>'
    parts["xl/workbook.xml"] = '<workbook xmlns="urn:m" xmlns:r="urn:r"><sheets>' + "".join(
        f'<sheet name="{escape(n)}" sheetId="{i}" r:id="rId{i}"/>' for i, (n, _) in enumerate(sheets, start=1)) + "</sheets></workbook>"
    parts["xl/_rels/workbook.xml.rels"] = '<Relationships xmlns="urn:p">' + "".join(
        f'<Relationship Id="rId{i}" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1)) + "</Relationships>"
    parts["xl/sharedStrings.xml"] = '<sst xmlns="urn:m">' + "".join(f"<si><t>{escape(s)}</t></si>" for s in strings) + "</sst>"
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in parts.items():
            z.writestr(zipfile.ZipInfo(name), text)                     # a fixed time: the same bytes in every run
    return out.getvalue()


def as_xml(sheets, mark="\ufeff\ufeff", raw_ampersand=True) -> bytes:
    """Excel of 2003, with the two faults that the prompt names: a mark at the start, and ``&`` without its escape."""
    def cell(v):
        if v is None:
            return "<ss:Cell/>"
        if isinstance(v, date):
            v = text_date(v)
        kind = "String" if isinstance(v, str) else "Number"
        text = v.replace("<", "&lt;") if isinstance(v, str) and raw_ampersand else escape(str(v))
        return f'<ss:Cell><ss:Data ss:Type="{kind}">{text}</ss:Data></ss:Cell>'
    body = "".join(f'<ss:Worksheet ss:Name="{escape(n)}"><ss:Table>' + "".join(
        "<ss:Row>" + "".join(cell(v) for v in row) + "</ss:Row>" for row in rows) + "</ss:Table></ss:Worksheet>" for n, rows in sheets)
    return (f'{mark}<?xml version="1.0"?>\n<ss:Workbook xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">{body}'
            "</ss:Workbook>").encode()


def as_csv(sheets) -> bytes:
    """One sheet after another, with an empty line between them."""
    def cell(v):
        v = "" if v is None else text_date(v) if isinstance(v, date) else str(v)
        return '"' + v.replace('"', '""') + '"' if "," in v or '"' in v else v
    return "\n\n".join("\n".join(",".join(map(cell, row)) for row in rows) for _, rows in sheets).encode()


FORMATS = {"xlsx": as_xlsx, "xlsx with dates as text": lambda s: as_xlsx(s, "text"), "xml": as_xml, "csv": as_csv}

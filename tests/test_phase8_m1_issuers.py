"""The files of the issuers of Phase 8 M1 (addendum 9, M1, and addendum 10, N1 to N3) with invented data: how they are read and how they are
received. No test uses the network. No real file was seen when this was written.
"""
import json
import re
from datetime import date

import pytest

import test_phase8_m1_download as td  # noqa: F401  (it adds the folder of the scripts)
from issuer_fakes import (FORMATS, HEADERS, LATE, LATE_AMOUNT, MARKS, PRICE, TITLES, as_csv, as_xlsx, as_xml, ishares, pay, quarterly,
                          serial, state_street)
from src import fund_audit as fa
from src.data import issuers
from test_fund_audit import no_network  # noqa: F401

import import_phase8_m1_issuers as im  # noqa: E402


def clean(text):
    assert not [m for m in MARKS if m in str(text)], "a price, a return or a late date came out"
    return str(text)


def read(sheets, fund="EFA", fmt="xlsx"):
    out = issuers.read_payments(FORMATS[fmt](sheets), fund)
    clean(json.dumps(out))
    return out


def refused(blob, fund="EFA"):
    with pytest.raises(issuers.IssuerError) as error:
        issuers.read_payments(blob, fund)
    clean("\n".join([str(error.value), *error.value.structure]))
    return error.value


def dates_of(out):
    return [p["ex_date"] for p in out["payments"]]


# --- one file -----------------------------------------------------------------------------------------

@pytest.mark.parametrize("fmt", FORMATS)
@pytest.mark.parametrize("fund", issuers.ISSUERS)
def test_the_three_formats_give_only_the_payments_of_the_window(fund, fmt):
    out = read(state_street() if fund == "SPY" else ishares(fund), fund, fmt)
    expected = sorted((r[1].isoformat(), r[3]) for r in quarterly(2006))
    assert [(p["ex_date"], p["amount"]) for p in out["payments"]] == expected
    assert out["rows_before_2006"] is True and out["rows_of_zero"] == 0
    assert all(set(p) == {"ex_date", "record_date", "payable_date", "amount"} for p in out["payments"])


def test_the_edges_of_the_window_and_what_is_after_it_inside_a_row():
    rows = [pay("2025-12-01", LATE_AMOUNT), pay("2025-11-30", 0.3, payable=LATE), pay("2006-01-01", 0.2), pay("2005-12-31", PRICE)]
    out = read(ishares("EFA", rows))
    assert dates_of(out) == ["2006-01-01", "2025-11-30"] and out["rows_before_2006"]
    assert out["payments"][1]["payable_date"] is None and out["payments"][1]["record_date"] == "2025-11-30"


def test_the_table_is_found_by_its_headers_wherever_it_is():
    sheets = ishares("EFA")
    order = [3, 1, 2, 0, 5, 4]
    mixed = [[row[i] for i in order] if len(row) == 6 else row for row in sheets[3][1]]
    assert read([("Any", mixed), *sheets[:3]]) == read(sheets)
    names = ["date of record", "EX DIVIDEND DATE", "Pay Date", "Distribution per Share (USD)", "Income", "More"]
    parts = [[*r[:4], 0, "--"] for r in quarterly()]
    assert read(ishares("EFA", parts, headers=names)) == read(sheets)


@pytest.mark.parametrize("headers", [["Record Date", "Ex-Date", "Payable Date", "Quantity", "x", "y"],
                                     ["Record Date", "When", "Payable Date", "Total Distribution", "x", "y"],
                                     ["Record Date", "Ex-Date", "Payable Date", "Total Distribution", "Total", "y"]])
def test_unknown_or_repeated_headers_are_refused_and_only_the_structure_is_told(headers):
    error = refused(as_xlsx(ishares("EFA", headers=headers)))
    assert error.structure[0].startswith("type: Excel .xlsx") and error.structure[1:3] == ["sheets: 4", "sheet: (text)"]
    assert any("record date" in x and "payable date" in x for x in error.structure)
    assert not re.search(r"\d", "".join(x for x in error.structure[2:]))


def test_n2_the_structure_hides_all_that_is_not_a_usual_header():
    error = refused(as_xml([("Prices 2026-12-20", [["Ex-Date", f"NAV {PRICE}", "Total Return 19-Mar-2026"], [LATE, PRICE, 1]])]))
    assert error.structure[1:] == ["sheets: 1", "sheet: (text)", "  headers: ex date | (text) | (text)"]


@pytest.mark.parametrize("fmt", FORMATS)
def test_n2_returns_as_text_companies_and_months_never_come_out(fmt):
    """The case of M-1: rows of data that look like headers, because their numbers are text."""
    rows = [["Total Return", "-12.35%", "+104.20%"], ["Fund total return", "-12.35%", "+104.20%"], ["Capital One Income Fund", "Dividend", "+1.10%"],
            ["Realty Income", "Price", "(3.4)%"], ["Return in March", "19-Dec-2024 *", "Dec 2024"]]
    error = refused(FORMATS[fmt]([("Returns to 19-Mar", [x for r in rows for x in (r, ["a", "b", 1])])]))
    text = "\n".join(error.structure[1:])
    assert not [x for x in ("12", "35", "%", "-", "+", "One", "one", "Realty", "ec", "arch", "24", "#", "to 19") if x in text.replace("sheets: 1", "")]
    assert "total return | (text) | (text)" in text and "(text) | dividend | (text)" in text and "(text) | price | (text)" in text
    allowed = {"headers:", "(text)", "|", "total", "return", "dividend", "price", "sheet:"}
    assert set(text.replace("sheets: 1", "").split()) <= allowed


@pytest.mark.parametrize("cell, text", [("Ex-Date", "ex date"), ("Dividend ($)", "dividend"), ("Fund Name", "fund name"), ("Fund", "fund"), ("NAV per Share", "nav per share"),
                                        ("Income Fund", "(text)"), ("May", "(text)"), ("Date 2024", "(text)"), ("-3.1%", "(text)"), (3.1, "(text)"), ("", "(text)"),
                                        ("Distribution in Dec", "(text)"), ("Banco Santander", "(text)"), ("Capital One", "(text)")])
def test_n2_the_closed_list(cell, text):
    assert issuers.shown(cell) == text and not issuers.USUAL_WORDS & {*issuers.MONTHS, *issuers.FULL_MONTHS}


@pytest.mark.parametrize("change, why", [
    (lambda r: r[:2], "amount is missing"),                             # the row was cut
    (lambda r: ["Secret", *r[1:]], "record date or the payable date cannot be read"),
    (lambda r: r[:3], "amount is missing"),
    (lambda r: r[:3] + ["--"] + r[4:], "amount is missing"),            # an empty amount
    (lambda r: r[:3] + ["Secret"] + r[4:], "amount is missing"),
    (lambda r: r[:3] + [-0.2] + r[4:], "amount is missing"),
    (lambda r: [r[0], None, *r[2:]], "ex-date is missing"),
    (lambda r: [r[0], "Secret", *r[2:]], "ex-date is missing"),
    (lambda r: [r[0]], "ex-date is missing"),
])
@pytest.mark.parametrize("fmt", ["xlsx", "xml", "csv"])
def test_a_row_that_cannot_be_read_refuses_the_file(fmt, change, why):
    rows = quarterly()
    rows[30] = change(rows[30])
    error = refused(FORMATS[fmt](ishares("EFA", rows)))
    assert why in str(error) and re.match(r"row \d+: ", str(error)) and error.structure


def test_a_bad_row_outside_the_window_is_not_looked_at():
    rows = [pay(LATE, "Secret"), *quarterly(), pay("2002-03-20", None)]
    assert read(ishares("EFA", rows)) == read(ishares("EFA"))


def test_a_cut_file_is_refused():
    for blob, kind in ((as_xlsx(ishares("EFA")), "ZIP"), (as_xml(ishares("EFA")), "XML")):
        assert refused(blob[:len(blob) * 3 // 4]).structure[0] == f"type: {kind}"
    text = as_csv(ishares("EFA", notes=False))
    refused(text[:text.rindex(b"Mar 20") + 5])
    for other in (b"", b"<!DOCTYPE html><html>91357.246</html>", b"\xd0\xcf\x11\xe0" + b"x" * 50, b"%PDF-1.7 91357.246",
                  b"<?xml version='1.0'?><!DOCTYPE a [<!ENTITY b 'c'>]><a/>", b"PK\x03\x04 nothing"):
        refused(other)


def test_rows_after_an_empty_one_are_not_lost_in_silence():
    rows = quarterly()
    error = refused(as_xlsx(ishares("EFA", [*rows[:10], [], *rows[10:]])))
    assert "goes on after an empty row" in str(error)


@pytest.mark.parametrize("cell, expected", [
    (39623, "2008-06-24"), ("39623", "2008-06-24"), (39623.0, "2008-06-24"), (20080624.0, "2008-06-24"), ("Jun 24, 2008", "2008-06-24"),
    ("June 24, 2008", "2008-06-24"), ("24-Jun-2008", "2008-06-24"), ("24-Jun-08", "2008-06-24"), ("06/24/2008", "2008-06-24"),
    ("2008-06-24T00:00:00.000", "2008-06-24"), ("24-Jun-97", "1997-06-24"), ("24/06/2008", None), ("Jux 24, 2008", None),
    ("Feb 30, 2008", None), (39623.5, None), (0.25, None), ("", None), (None, None)])
def test_dates_as_text_and_as_number(cell, expected):
    found = issuers.read_date(cell)
    assert (found and fa.iso(found)) == expected


def test_the_other_calendar_of_excel():
    blob = as_xlsx(ishares("EFA", quarterly(1998)))
    with_1904 = edit_part(blob, "xl/workbook.xml", lambda t: t.replace("<sheets>", '<workbookPr date1904="1"/><sheets>'))
    shifted = issuers.read_payments(with_1904, "EFA")["payments"]
    assert serial(date.fromisoformat(shifted[0]["ex_date"])) - 1462 in {serial(r[1]) for r in quarterly(1998)}


def edit_part(blob, name, edit):
    import io
    import zipfile
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(blob)) as a, zipfile.ZipFile(out, "w") as b:
        for n in a.namelist():
            b.writestr(n, edit(a.read(n).decode()) if n == name else a.read(n))
    return out.getvalue()


@pytest.mark.parametrize("cell, value", [("$1,234.50", 1234.5), (".25", 0.25), ("0.25", 0.25), (0.25, 0.25), ("1,23", None), ("x", None),
                                         ("0.2.5", None), (None, None), (float("nan"), None)])
def test_amounts(cell, value):
    assert issuers.read_amount(cell) == value


@pytest.mark.parametrize("fmt", FORMATS)
def test_n3_a_row_without_record_or_payable_date_is_valid(fmt):
    rows = quarterly()
    rows[30], rows[31], rows[32] = [None, *rows[30][1:]], [*rows[31][:2], "--", *rows[31][3:]], [None, rows[32][1], None, *rows[32][3:]]
    out, whole = read(ishares("EFA", rows), fmt=fmt)["payments"], read(ishares("EFA"), fmt=fmt)["payments"]
    assert [(p["ex_date"], p["amount"]) for p in out] == [(p["ex_date"], p["amount"]) for p in whole]
    empty = {fa.iso(rows[i][1]): [k for k in ("record_date", "payable_date") if p[k] is None] for i in (30, 31, 32)
             for p in out if p["ex_date"] == fa.iso(rows[i][1])}
    assert list(empty.values()) == [["record_date"], ["payable_date"], ["record_date", "payable_date"]]
    assert sum(None in p.values() for p in out) == 3


def test_n3_such_a_row_after_an_empty_one_is_not_lost_in_silence():
    rows = quarterly()
    error = refused(as_xlsx(ishares("EFA", [*rows[:10], [], *([None, r[1], None, *r[3:]] for r in rows[10:])], notes=False)))
    assert "goes on after an empty row" in str(error)


@pytest.mark.parametrize("cell, ok", [(0.05, False), ("$0.05", False), ("0.05*", False), (0, True), ("--", True), (None, True), ("Final", True),
                                      (date(2015, 3, 1), True)])
@pytest.mark.parametrize("header", ["ST Cap Gains", None])
def test_n3_an_unknown_column_that_could_be_part_of_the_amount_refuses_the_file(header, cell, ok):
    """L-8. Only in a table without a total, and only in the rows that are read."""
    headers = ["Record Date", "Ex-Date", "Payable Date", "Distribution", "CUSIP", header]
    rows = [[*r[:4], "46428", None] for r in quarterly()]
    rows[30][5], rows[-1][5] = cell, 0.07                               # the last row is of 2003
    if ok:
        assert len(read(ishares("EFA", rows, headers=headers))["payments"]) == len(quarterly(2006))
    else:
        assert "column that is not known could be part of the amount" in str(refused(as_xlsx(ishares("EFA", rows, headers=headers))))
    assert read(ishares("EFA", rows, headers=[*headers[:3], "Total Distribution", *headers[4:]]))


def test_two_payments_of_the_same_day_are_kept_and_a_repeated_row_is_refused():
    rows = quarterly()
    out = read(ishares("EFA", [pay("2020-12-14", 0.1), pay("2020-12-14", 0.2), *rows]))
    assert [p["amount"] for p in out["payments"] if p["ex_date"] == "2020-12-14"] == [0.1, 0.2]
    assert "repeats" in str(refused(as_xlsx(ishares("EFA", [rows[5], *rows]))))


def test_a_row_of_zero_is_not_a_payment():
    out = read(ishares("EFA", [pay("2020-12-14", 0), *quarterly()]))
    assert "2020-12-14" not in dates_of(out) and out["rows_of_zero"] == 1


@pytest.mark.parametrize("fund, other", [("EFA", "EEM"), ("EEM", "IEF"), ("IEF", "EFA")])
def test_the_file_of_another_fund_is_refused(fund, other):
    assert "another fund" in str(refused(as_xml(ishares(other)), fund))


@pytest.mark.parametrize("title", ["iShares MSCI EAFE Growth ETF", "iShares MSCI EAFE Small-Cap ETF", "iShares Core MSCI EAFE ETF", "Fund"])
def test_a_fund_with_a_similar_name_is_refused(title):
    refused(as_xlsx(ishares("EFA", title=title)))


def test_the_name_inside_a_row_of_holdings_is_not_the_title():
    sheets = ishares("EFA", title="iShares MSCI ACWI ETF")
    sheets[0][1].append(["EFA", TITLES["EFA"], "Funds", PRICE])
    assert "another fund" in str(refused(as_xlsx(sheets)))


def test_a_table_that_starts_late_does_not_count():
    assert "does not reach back to 2006" in str(refused(as_xlsx(ishares("EFA", quarterly(2007)))))
    assert "does not reach back to 2006" in str(refused(as_xlsx(ishares("IEF", quarterly(2007))), "IEF"))                  # N1
    assert "does not reach back to 2006" in str(refused(as_xlsx(state_street(quarterly(2007))), "SPY"))
    assert read(ishares("EFA", quarterly(2006)))["rows_before_2006"] is False


# --- State Street -------------------------------------------------------------------------------------

def test_of_the_file_with_many_funds_only_the_rows_of_spy_are_read():
    sheets = state_street()
    for row in sheets[1][1][3:]:
        if row[1] != "SPY":
            row[3:7] = ["Secret"] * 4                                   # other funds may have anything
    assert read(sheets, "SPY") == read(state_street(), "SPY")


def test_spy_needs_its_ticker_its_name_and_no_other_parts():
    assert "no payment of SPY" in str(refused(as_xlsx([(n, [r for r in rows if "SPY" not in r]) for n, rows in state_street()]), "SPY"))
    renamed = state_street()
    for row in renamed[1][1][3:]:
        row[0] = "SPDR Secret"
    assert "name is not the one" in str(refused(as_xlsx(renamed), "SPY"))
    without = state_street(headers=("Fund Name", "Code", "CUSIP", "Ex-Date", "Record Date", "Payable Date", "Dividend", "x", "y"))
    assert "no column with the ticker" in str(refused(as_xlsx(without), "SPY"))
    gains = state_street()
    next(r for r in gains[1][1] if r[1:2] == ["SPY"] and r[3].year == 2015)[8] = 0.5
    assert "parts" in str(refused(as_xlsx(gains), "SPY"))
    nameless = state_street()
    next(r for r in nameless[1][1] if r[1:2] == ["SPY"])[1] = None
    assert "does not say its fund" in str(refused(as_xlsx(nameless), "SPY"))


# --- the reception ------------------------------------------------------------------------------------

@pytest.fixture
def place(tmp_path, monkeypatch):
    monkeypatch.setattr(im.dl, "code_commit", lambda: "c" * 40)
    (tmp_path / "Downloads").mkdir()
    (tmp_path / "out").mkdir()
    (tmp_path / "Downloads" / "old.csv").write_bytes(b"of the owner")
    return tmp_path


GOOD = {"SPY": as_xlsx(state_street()), "EFA": as_xml(ishares("EFA")), "EEM": as_xml(ishares("EEM")), "IEF": as_csv(ishares("IEF"))}


def receive(place, steps, capsys):
    """Each step is an answer: a text, or ``{file: bytes}`` that appear before Enter. Without more, Ctrl-C."""
    steps = iter(steps)

    def ask(text):
        step = next(steps, KeyboardInterrupt)
        if step is KeyboardInterrupt:
            raise KeyboardInterrupt
        if isinstance(step, dict):
            for name, blob in step.items():
                (place / "Downloads" / name).write_bytes(blob)
            return ""
        return step
    code = im.main(out=place / "out", downloads=place / "Downloads", ask=ask)
    record = place / "out" / "issuer-payments.json"
    text = record.read_text(encoding="utf-8") if record.exists() else None
    clean(text)
    return code, clean(capsys.readouterr().out), text and json.loads(text)


def in_downloads(place):
    return sorted(p.name for p in (place / "Downloads").iterdir())


def test_the_whole_reception(place, capsys):
    code, screen, record = receive(place, [{"a.xlsx": GOOD["SPY"]}, {"fund.XML": GOOD["EFA"]}, {"b.xls": GOOD["EEM"]}, {"c.csv": GOOD["IEF"]}], capsys)
    assert code == 0 and in_downloads(place) == ["old.csv"] and not record["refused"]
    assert list(record["funds"]) == list(issuers.ISSUERS) and record["finished_utc"] and record["window"] == ["2006-01-01", "2025-11-30"]
    for fund, facts in record["funds"].items():
        assert facts["sha256"] == im.sha256(GOOD[fund]) and facts["address"] in screen and facts["received_utc"]
    assert screen.count("2006: 4, 2007: 4") == 4 and "First ex-date: 2006-03-20" in screen
    assert "portfolioId=239623" in screen and "portfolioId=239637" in screen and "portfolioId=239456" in screen
    before = (place / "out" / "issuer-payments.json").read_bytes()
    code, screen, _ = receive(place, [], capsys)
    assert code == 2 and "is not replaced" in screen and (place / "out" / "issuer-payments.json").read_bytes() == before


def test_none_several_unfinished_or_empty_files_ask_again(place, capsys):
    (place / "Downloads" / "x.crdownload").write_bytes(b"1")
    steps = ["", "what", {"a.csv": b"1", "b.csv": b"2"}, KeyboardInterrupt]
    _, screen, record = receive(place, steps, capsys)
    assert "no new file yet" in screen and "2 new files (a.csv, b.csv)" in screen and "not understood" in screen and record is None
    _, screen, record = receive(place, [{"n.crdownload": b"1"}, KeyboardInterrupt], capsys)
    assert "has not finished" in screen and record is None
    _, screen, record = receive(place, [{"e.csv": b""}, KeyboardInterrupt], capsys)
    assert "it is empty" in screen and record is None


def test_n2_a_new_file_of_another_type_is_not_taken_nor_opened(place, capsys):
    steps = [{"letter.pdf": GOOD["SPY"]}, {"photo": b"mine"}, {"a.xlsx": GOOD["SPY"]}, KeyboardInterrupt]
    _, screen, record = receive(place, steps, capsys)
    assert screen.count("its name does not end in .xls, .xlsx, .xml, .csv") == 2 and "letter" not in screen and "photo" not in screen
    assert list(record["funds"]) == ["SPY"] and not record["refused"]
    assert in_downloads(place) == ["letter.pdf", "old.csv", "photo"]    # only the file that was taken goes


def test_a_file_that_is_not_recognised_stays_and_its_values_are_not_shown(place, capsys):
    bad = as_xlsx(ishares("EFA", headers=["a", "b", "c", "d", "e", "f"]))
    code, screen, record = receive(place, [{"bad.xlsx": bad}, {"good.xlsx": GOOD["SPY"]}], capsys)
    assert code == 1 and in_downloads(place) == ["bad.xlsx", "old.csv"] and list(record["funds"]) == ["SPY"]
    assert "NOT SAVED" in screen and "sheets: 4" in screen and "headers: ticker | name | sector | price" in screen
    assert "Holdings" not in screen and "sheet: (text)" in screen
    assert record["refused"][0]["sha256"] == im.sha256(bad) and "structure" not in record["refused"][0]


def test_an_unexpected_error_shows_no_value(place, capsys, monkeypatch):
    def broken(*args):
        raise RuntimeError(f"price {PRICE} of 2026-03-19")
    monkeypatch.setattr(issuers, "read_sheets", broken)
    code, screen, record = receive(place, [{"a.xls": b"x"}], capsys)
    assert code == 1 and "RuntimeError" in screen and "RuntimeError" in record["refused"][0]["why"]


def test_it_can_be_interrupted_and_goes_on(place, capsys):
    code, screen, record = receive(place, [{"a.xlsx": GOOD["SPY"]}, KeyboardInterrupt], capsys)
    assert code == 1 and "Interrupted" in screen and list(record["funds"]) == ["SPY"] and record["finished_utc"] is None
    (place / "Downloads" / "again.xlsx").write_bytes(GOOD["SPY"])            # interrupted before the copy was deleted
    code, screen, record = receive(place, ["skip", {"m.xls": GOOD["EEM"]}, {"i.csv": GOOD["IEF"]}], capsys)
    assert code == 1 and "SPY: already saved" in screen and "Not complete yet: EFA" in screen and in_downloads(place) == ["old.csv"]
    code, _, record = receive(place, [{"f.xls": GOOD["EFA"]}], capsys)
    assert code == 0 and record["finished_utc"] and set(record["funds"]) == set(issuers.ISSUERS)


def test_an_interruption_while_the_copy_is_deleted_loses_nothing(place, capsys, monkeypatch):
    def interrupted(*args):
        raise KeyboardInterrupt
    with monkeypatch.context() as m:
        m.setattr(im, "_retry_if_locked", interrupted)
        code, _, record = receive(place, [{"a.xlsx": GOOD["SPY"]}], capsys)
    assert code == 1 and list(record["funds"]) == ["SPY"] and in_downloads(place) == ["a.xlsx", "old.csv"]
    receive(place, [], capsys)
    assert in_downloads(place) == ["old.csv"]


def test_the_role_of_each_header():
    assert set(issuers.roles(dict(enumerate(HEADERS)))) == {"record", "ex", "payable", "total", "part"}

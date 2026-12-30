"""Phase 9, idea 2-7: audit of its prices with two sources (``experiments/phase-9-2-7-audit-rules.md``).

    .venv\\Scripts\\python.exe -X utf8 scripts/run_phase9_27_audit.py --expected-head <40-character hash>

It needs the yes of the owner. It reads ``data/phase9_27`` and ``data/phase9_rate``, asks for nothing on the network and works out no signal, weight, account or
grade. It writes the report (counts, dates and differences without their sign) in ``experiments/phase-9-2-7-audit`` and, if nothing stops it, the adjusted
prices of each source in ``data/phase9_27_audited``, with their sha256 in ``run.json``.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
for _p in (REPO_ROOT, REPO_ROOT / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pandas as pd  # noqa: E402

import run_power_map as rpm  # noqa: E402
from download_phase9_27 import DATA, read_tables  # noqa: E402
from download_phase9_rate import DATA as RATE, read_rate  # noqa: E402
from run_portfolio_bar import write_strict_json  # noqa: E402
from src import basket, pair_audit as pa, value_signal as vs, weak_signal as ws  # noqa: E402

OUT = REPO_ROOT / "experiments" / "phase-9-2-7-audit"
AUDITED = REPO_ROOT / "data" / "phase9_27_audited"
KINDS = ("closes", "opens", "months")


def work(tables: dict, rate: pd.Series) -> tuple[pa.Report, dict]:
    """``(report, {file: table})``. Without every fund in both sources there is no table."""
    report, parts = pa.Report(), {(name, kind): {} for name in pa.NAMES for kind in KINDS}
    try:
        basket.cash_returns(rate, pa.sessions())                         # D7: only its checks are wanted
    except ValueError as error:
        report.stops.append(str(error))
    for fund in ws.FUNDS:
        events = {when: (float(d), float(s)) for when, d, s in tables[f"yahoo_events_{fund}"].itertuples()}
        for name, found in pa.audit_fund(fund, tables[f"tiingo_{fund}"], tables[f"yahoo_{fund}"], events, report).items():
            for kind, values in zip(KINDS, found):
                parts[name, kind][fund] = values
    if report.stops:
        return report, {}
    return report, {f"{name.lower()}_{kind}.csv": pd.DataFrame(p) for (name, kind), p in parts.items()}


def markdown(report: pa.Report, commit: str) -> str:
    def section(title, lines):
        return [f"## {title}: {len(lines)}", "", *([f"- {x}" for x in lines] or ["None."]), ""]
    columns = list(dict.fromkeys(k for c in report.counts.values() for k in c))
    table = [f"| Fund | {' | '.join(columns)} |", "|---" * (len(columns) + 1) + "|",
             *(f"| {f} | {' | '.join(str(c.get(k, '-')) for k in columns)} |" for f, c in report.counts.items())]
    return "\n".join(["# 2-7: audit of its prices with two sources", "", f"Commit `{commit}`. Rules: `phase-9-2-7-audit-rules.md`. Counts, dates and differences "
                      "between the sources, without their sign. No price, return, rank or market chosen.", "", f"**{'It passes.' if report.passes else 'It does not pass yet.'}**", "",
                      *section("Stops (D2, D3, D7)", report.stops), *section("Gross differences (D4)", report.gross), *section("Big moves in both sources (D5)", report.big_moves),
                      *section("Taken from the other source (D2, D3)", report.filled), *section("Years without a payment in either source (D5)", report.no_payment_years),
                      "## By fund", "", *table, ""])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--expected-head", required=True)
    args = ap.parse_args(argv)
    commit = rpm.check_repo(REPO_ROOT, args.expected_head)
    if OUT.exists() or AUDITED.exists():
        raise rpm.RunRefused("the audit was already done")
    start = rpm.utc_now()
    try:
        (tables, record), (rate, rate_record) = read_tables(DATA), read_rate(RATE)
    except (ws.DataStopped, vs.DataStopped) as error:
        print(f"REFUSED: {error}")
        return 2
    report, results = work(tables, rate)
    files, part = {}, AUDITED.with_name(AUDITED.name + ".partial")
    shutil.rmtree(part, ignore_errors=True)
    if results:
        part.mkdir(parents=True)
        for name, table in results.items():
            raw = table.rename_axis("date").to_csv(lineterminator="\n").encode()
            (part / name).write_bytes(raw)
            files[name] = hashlib.sha256(raw).hexdigest()
        part.rename(AUDITED)
    OUT.mkdir(parents=True)
    (OUT / "report.md").write_bytes(markdown(report, commit).encode())
    write_strict_json(OUT / "run.json", {"idea": "2-7", "commit": commit, "started_utc": start, "finished_utc": rpm.utc_now(), "passes": report.passes,
                                         "stops": len(report.stops), "gross": len(report.gross), "big_moves": len(report.big_moves), "filled": len(report.filled),
                                         "download_files": {k: v["sha256"] for k, v in record["files"].items()}, "rate": rate_record, "audited_files": files,
                                         "versions": rpm.versions()})
    print(f"passes: {report.passes}; stops {len(report.stops)}, gross {len(report.gross)}, big moves {len(report.big_moves)}, filled {len(report.filled)}")
    return 0 if report.passes else 1


if __name__ == "__main__":
    sys.exit(main())

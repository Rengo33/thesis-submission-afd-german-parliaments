"""Read a SpeakGer state file with the known repairs applied. Use this instead of read_csv.

  for ch in read_state("Hessen", usecols=[...]): ...

Two repairs:
  1. Dates. SpeakGer gap-filled missing session dates with "previous session + 7 days", so
     whole terms drift (Niedersachsen 2013-2022 sits 11-15 years early). Rows are re-dated by
     (state, term, session) from spec/session_dates_official.csv, read off the protocols.
  2. Broken sessions. Where data/rebuilt/<state>.csv exists (rebuilt from the official
     protocols by rebuild_protocols.py), its (term, session)s replace SpeakGer's rows, and
     SpeakGer-only artefacts listed in DROP are removed.
Date stays a "YYYY-MM-DD" string, as in SpeakGer.
"""
from __future__ import annotations
from pathlib import Path
from typing import Iterator
import pandas as pd
from config import SPEAKGER, SPEC, PIPELINE

OFFICIAL = SPEC / "session_dates_official.csv"
REBUILT = PIPELINE / "data" / "rebuilt"
# Rheinland-Pfalz 17/0 is not a real sitting: a copy of the 2020/21 protocol dated 2016-03-03.
DROP = {("Rheinland-Pfalz", 17, 0)}
# SpeakGer numbers Bayern terms one higher than the Landtag (its period 19 = official term 18,
# first sitting 2018-11-05). The official date table uses official numbers.
OFFSET = {"Bayern": 1}


def official_dates(path: Path | None = OFFICIAL) -> dict:
    """(state, term, session) -> official date."""
    if not path or not Path(path).exists():
        return {}
    t = pd.read_csv(path)
    t = t[t.date.str.match(r"\d{4}-\d{2}-\d{2}$", na=False)]
    out = {(r.state, int(r.term), int(r.session)): pd.Timestamp(r.date) for r in t.itertuples()}
    # A few protocols 404 although the corpus has the session (e.g. Niedersachsen 17/27).
    # Falling back to SpeakGer's date would be years off, so take the previous session's date.
    # Known limit: off by days at most (sessions are ordered).
    for (st, wp), g in t.groupby(["state", "term"]):
        have = set(g.session)
        for s in range(int(g.session.min()), int(g.session.max()) + 1):
            if s not in have:
                out[(st, int(wp), s)] = out[(st, int(wp), s - 1)]
    return out


def _key(ch: pd.DataFrame):
    return zip(pd.to_numeric(ch.Period, errors="coerce"), pd.to_numeric(ch.Session, errors="coerce"))


def read_state(state: str, usecols: list[str] | None = None, chunksize: int = 200_000,
               dirs: tuple[Path, ...] = (SPEAKGER,), repair: bool = True,
               official: dict | None = None, rebuilt_dir: Path = REBUILT) -> Iterator[pd.DataFrame]:
    """Chunks of <state>.csv; repair=False yields SpeakGer exactly as published."""
    f = next((d / f"{state}.csv" for d in dirs if (d / f"{state}.csv").exists()), None)
    if f is None:
        raise FileNotFoundError(f"{state}.csv not in {[str(d) for d in dirs]}")
    official = (official_dates() if official is None else official) if repair else {}
    over = rebuilt_dir / f"{state}.csv"
    over = pd.read_csv(over, low_memory=False) if repair and over.exists() else None
    replaced = {(state, int(p), int(s)) for p, s in _key(over)} if over is not None else set()
    replaced |= {k for k in DROP if k[0] == state} if repair else set()
    cols = None if usecols is None else sorted(set(usecols) | {"Period", "Session", "Date"})

    for ch in pd.read_csv(f, usecols=cols, chunksize=chunksize, low_memory=False):
        keys = [(state, p, s) for p, s in _key(ch)]
        if replaced:
            ch = ch[[k not in replaced for k in keys]]
            keys = [k for k in keys if k not in replaced]
        if official:
            off = OFFSET.get(state, 0)
            fix = pd.Series([official.get((st, p - off, s)) for st, p, s in keys], index=ch.index,
                            dtype="datetime64[ns]")
            ch = ch.assign(Date=fix.dt.strftime("%Y-%m-%d").fillna(ch.Date))
        yield ch[usecols] if usecols else ch
    if over is not None:
        yield over[usecols] if usecols else over[[c for c in over.columns if c != "Name"]]


if __name__ == "__main__":
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp); (tmp / "rb").mkdir()
        pd.DataFrame({"Period": [1, 1, 1], "Session": [1, 2, 3], "Date": ["2000-01-01"] * 3,
                      "Speech": ["a", "b", "c"]}).to_csv(tmp / "X.csv", index=False)
        pd.DataFrame({"Period": [1], "Session": [3], "Date": ["2001-03-03"], "Speech": ["new"],
                      "Name": ["n"]}).to_csv(tmp / "rb" / "X.csv", index=False)
        out = pd.concat(read_state("X", dirs=(tmp,), official={("X", 1, 2): pd.Timestamp("2001-02-02")},
                                   rebuilt_dir=tmp / "rb"))
        assert out.Speech.tolist() == ["a", "b", "new"], out
        assert out.Date.tolist() == ["2000-01-01", "2001-02-02", "2001-03-03"], out
    print("ok")

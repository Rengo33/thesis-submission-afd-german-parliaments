"""Checks of the Bundestag corpus 2009-2026 (run after build_corpus.py). Writes OUT/checks/CHECKS.txt.

 1 coverage: sittings and speeches per year and source; gaps of more than 60 days without a sitting
 2 sample: main sample by year x party, role, to-record share
 3 CPP-BT role gaps 2020+: speeches without a role by people who hold a government role in the same term
 4 bridge Open Discourse vs CPP-BT, 18th term (both sources): speeches and words per speaker-day
 5 bridge XML vs CPP-BT, sittings 21/50-21/53 (both sources): speeches and words per speaker-day
"""
import sys
import unicodedata
from contextlib import redirect_stdout
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_corpus as B  # noqa: E402
from od_merge import merge  # noqa: E402

OUT = B.OUT / "checks"
key = lambda s: unicodedata.normalize("NFC", s).lower().replace("ß", "ss").split()[-1] if isinstance(s, str) and s.strip() else ""


def per_day(df, last, w):
    x = df.assign(k=df[last].map(key))
    return x.groupby(["date", "k"]).agg(n=(w, "size"), w=(w, "sum"))


def compare(a, b, la, lb):
    j = a.join(b, how="outer", lsuffix="_a", rsuffix="_b").fillna(0)
    both = j[(j.n_a > 0) & (j.n_b > 0)]; r = both.w_a / both.w_b
    print(f"  speaker-days {len(j):,}: same number of speeches {(j.n_a == j.n_b).mean():.3f}; only {la} {(j.n_b == 0).sum():,}, "
          f"only {lb} {(j.n_a == 0).sum():,}")
    print(f"  speeches {la} {int(j.n_a.sum()):,} vs {lb} {int(j.n_b.sum()):,}; words {int(j.w_a.sum()):,} vs {int(j.w_b.sum()):,}")
    print(f"  words {la}/{lb} per speaker-day in both: median {r.median():.3f}, p10 {r.quantile(.1):.3f}, p90 {r.quantile(.9):.3f}")


def main():
    d = pd.read_csv(B.OUT / "speeches.csv.gz", dtype={"redner_id": str}, low_memory=False)
    d["year"] = d.date.str[:4]
    with open(OUT / "CHECKS.txt", "w") as f, redirect_stdout(f):
        print("1 COVERAGE\n", pd.crosstab(d.year, d.source).to_string())
        s = d.drop_duplicates(["source", "wp", "sitting"])
        print("\nsittings per year:\n", s.groupby("year").size().to_string())
        days = pd.to_datetime(pd.Series(sorted(set(d.date))))
        gaps = days.diff().dt.days
        print("\ngaps > 60 days between sittings:", [(str(days[i - 1].date()), str(days[i].date())) for i in gaps[gaps > 60].index])
        print("first / last sitting:", d.date.min(), d.date.max())

        m = d[d.main_sample == 1]
        print("\n2 MAIN SAMPLE (100+ words, MPs and government members of seated groups) by year x party\n",
              pd.crosstab(m.year, m.party, margins=True).to_string())
        print("\nrole x source:\n", pd.crosstab(m.role, m.source).to_string())
        print("\nrole_source of government speeches:", m[m.role == "government"].role_source.value_counts().to_dict())
        print("\nto_record share (speeches given to the record), main sample, by year:\n",
              m.groupby("year").to_record.mean().round(3).to_string())
        print("\nsegment (Open Discourse and XML; interposed = question, short intervention or reply):",
              pd.crosstab(m.source, m.segment).to_dict())
        print("\nscored in v6.10:", int(d.scored_v6_10.sum()), "| scoring input main", int(((d.main_sample == 1) & (d.scored_v6_10 == 0)).sum()),
              "short", int(((d.robust_short_50_99 == 1) & (d.scored_v6_10 == 0)).sum()))
        left = d[(d.word_count >= 100) & (d.speaker_ok == 0)]
        print("\nleft out (100+ words): role", left.role.value_counts().to_dict(), "| party of MPs/government",
              left[left.role.isin(["mp", "government"])].party.value_counts(dropna=False).to_dict())

        c = d[(d.source != "opendiscourse") & (d.date >= "2020-01-01")]
        gov_ids = c[c.role == "government"].groupby(["wp", "redner_id"]).date.agg(["min", "max"])
        x = c[c.role == "mp"].join(gov_ids, on=["wp", "redner_id"], how="inner")
        x = x[(x.date >= x["min"]) & (x.date <= x["max"])]
        print("\n3 CPP-BT/XML 2020+: MP speeches inside the span of the same person's government speeches:", len(x),
              "(100+ words:", int((x.word_count >= 100).sum()), ")")
        print(x.groupby(["redner_vorname", "redner_nachname"]).size().sort_values().tail(15).to_string())

        print("\n4 BRIDGE Open Discourse vs CPP-BT, 18th term, 100+ words, CPP-BT without speeches to the record")
        od = pd.concat([c_[c_.electoralTerm == "18"] for c_ in pd.read_csv(B.OD, chunksize=100_000, dtype=str)])
        od["id"] = od.id.astype(int); od = od.sort_values("id")
        od["txt"] = od.speechContent.fillna("").str.replace(r"\(\{\d+\}\)", " ", regex=True).map(B.ws)
        rows = []
        for _, g in od.groupby("session", sort=False):
            rows += merge([dict(pid=r.politicianId, pres=r.positionShort == "Presidium of Parliament", txt=r.txt,
                                date=r.date, last=r.lastName) for r in g.itertuples()])
        o = pd.DataFrame(rows); o["w"] = o.txt.str.split().str.len()
        cp = d[(d.source == "cppbt") & (d.wp == 18) & (d.to_record == 0) & (d.word_count >= 100)]
        compare(per_day(o[o.w >= 100], "last", "w"), per_day(cp, "redner_nachname", "word_count"), "OD", "CPP")

        print("\n5 BRIDGE XML vs CPP-BT, sittings 21/50 to 21/53, 100+ words, both without speeches to the record")
        save = B.CPP_END; B.CPP_END = "2025-12-01"         # read the XML of the last CPP-BT sittings as well
        xm = B.load_xml(); B.CPP_END = save
        xm = xm[(xm.date <= save) & (xm.to_record == 0)]; xm["w"] = xm.text.str.split().str.len()
        cp = d[(d.source == "cppbt") & (d.date.isin(set(xm.date))) & (d.to_record == 0) & (d.word_count >= 100)]
        print("  sitting days:", sorted(set(xm.date)))
        compare(per_day(xm[xm.w >= 100], "redner_nachname", "w"), per_day(cp, "redner_nachname", "word_count"), "XML", "CPP")


if __name__ == "__main__":
    main()

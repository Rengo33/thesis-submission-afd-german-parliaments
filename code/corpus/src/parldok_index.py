#!/usr/bin/env python3
"""List the plenary protocols of a ParlDok database (Landtag document systems in MV, Thüringen, ...).

ParlDok's web app searches through POST <base>/Fulltext/Search with a JSON filter; tag type 7 is the
document type (id 2 = Plenarprotokoll), type 10 the electoral term. The PDF of a hit is
<base>/dokument/<id>/x.pdf. Writes spec/parldok_<state>.csv (term, number, date, id, url).

  python3 parldok_index.py Mecklenburg-Vorpommern https://www.dokumentation.landtag-mv.de/parldok 5 6 7
  python3 parldok_index.py Hamburg https://www.buergerschaft-hh.de/parldok 19 20 21 22   # run from a German IP
  python3 parldok_index.py --type=3 Thüringen https://parldok.thueringer-landtag.de/ParlDok 4 5 6 7
"""
import json, sys, time, urllib.parse, urllib.request
import pandas as pd
from config import SPEC


def search(base, term, start=0, length=50, doctype="2"):
    q = {"devicekey": "", "max": 5000, "withfilter": False, "sort": 0, "topk": 8, "llm": 0, "newdocsearch": False,
         "limit": {"Start": start, "Length": length},
         "tags": [{"type": 7, "id": doctype, "ored": True, "field": "", "fulltext": "", "label": "Plenarprotokoll"},
                  {"type": 10, "id": str(term), "ored": True, "field": "", "fulltext": "", "label": f"{term}. Wahlperiode"}]}
    req = urllib.request.Request(base + "/Fulltext/Search", data=urllib.parse.urlencode({"data": json.dumps(q)}).encode(),
                                 headers={"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                                          "X-Requested-With": "XMLHttpRequest", "User-Agent": "Mozilla/5.0"})
    for attempt in range(5):                          # Hamburg's server times out and answers 500 at times
        try:
            out = json.loads(urllib.request.urlopen(req, timeout=180).read())
            return json.loads(out["data"])
        except Exception:
            if attempt == 4:
                raise
            time.sleep(20 * (attempt + 1))


def main():
    args = sys.argv[1:]
    doctype = "2"
    if args[0].startswith("--type="):               # the id of "Plenarprotokoll" differs per Landtag
        doctype = args.pop(0).split("=", 1)[1]
    state, base, terms = args[0], args[1].rstrip("/"), [int(t) for t in args[2:]]
    rows = []
    for t in terms:
        start = 0
        while True:
            r = search(base, t, start, doctype=doctype)
            for d in r["docs"]:
                if d.get("kind") == "Plenarprotokoll":
                    rows.append(dict(term=int(d["lp"]), number=str(d["number"]), title=d["title"], date=d["date"],
                                     id=d["id"], url=f"{base}/dokument/{d['id']}/protokoll.pdf"))
            start += len(r["docs"])
            if not r["docs"] or start >= r["count"]:
                break
        print(state, t, sum(1 for x in rows if x["term"] == t), "protocols", flush=True)
    pd.DataFrame(rows).to_csv(SPEC / f"parldok_{state}.csv", index=False)


if __name__ == "__main__":
    main()

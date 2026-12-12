"""Party of government speakers without one: German Wikipedia membership categories of the matched person.
   python3 government_party.py <corpus dir> <out.csv>
Reads government_speakers.csv (speakers with party none and long turns), finds the German Wikipedia article through the
Wikidata id (both candidates for an ambiguous surname), and writes the membership and role categories per speaker."""
import json, re, sys, time, urllib.parse, urllib.request, pandas as pd
def get(url):
    time.sleep(1.2)
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-script/1.0"}), timeout=60))
g = pd.read_csv(sys.argv[1] + "/government_speakers.csv")
x = g[(g.final == "none") & (g.long > 0)].copy()
qids = sorted(set(x.qid.dropna()))
title = {}
for i in range(0, len(qids), 50):
    r = get("https://www.wikidata.org/w/api.php?action=wbgetentities&props=sitelinks&sitefilter=dewiki&format=json&ids=" + "|".join(qids[i:i + 50]))
    for q, e in r["entities"].items():
        t = e.get("sitelinks", {}).get("dewiki", {}).get("title")
        if t: title[q] = t
names = set(title.values())
for p in x[x.status == "ambiguous"].person.dropna():      # both candidates of an ambiguous surname
    names |= {n.strip() for n in p.split(";")}
cats = {}
names = sorted(names)
for i in range(0, len(names), 20):
    url = "https://de.wikipedia.org/w/api.php?action=query&prop=categories&cllimit=max&redirects=1&format=json&titles=" + urllib.parse.quote("|".join(names[i:i + 20]))
    while url:
        r = get(url)
        for pg in r["query"]["pages"].values():
            cats.setdefault(pg["title"], []).extend(c["title"] for c in pg.get("categories", []))
        c = r.get("continue"); url = (url.split("&clcontinue")[0] + "&clcontinue=" + urllib.parse.quote(c["clcontinue"])) if c else None
PAT = re.compile(r"(CDU|CSU|SPD|FDP|AfD|BSW|Bündnis-90/Die-Grünen|Die-Linke|PDS|Freie-Wähler)[\w\-]*-Mitglied|Mitglied der (?:Partei )?([\w /\-]+)|Parteilos")
def party(t):
    c = cats.get(t, [])
    hit = sorted({m.group(0) for k in c for m in [PAT.search(k)] if m})
    yrs = [k.replace("Kategorie:", "") for k in c if re.search(r"Geboren|Staatssekretär|Staatsrat|Minister|Senator", k)]
    return "; ".join(hit) or "-", "; ".join(yrs[:4])
out = []
for _, r in x.sort_values("long", ascending=False).iterrows():
    cand = [title[r.qid]] if r.qid in title else [n.strip() for n in str(r.person).split(";")] if isinstance(r.person, str) else []
    for t in cand or ["(no person)"]:
        p, y = party(t)
        out.append(dict(state=r.state, speaker=r.speaker_name, long=r.long, first=r["first"], last=r["last"], status=r.status, article=t, membership=p, roles=y))
o = pd.DataFrame(out); o.to_csv(sys.argv[2], index=False)
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200); pd.set_option("display.max_colwidth", 70)
print(o.to_string(index=False)); print("long turns without party:", int(x.long.sum()))

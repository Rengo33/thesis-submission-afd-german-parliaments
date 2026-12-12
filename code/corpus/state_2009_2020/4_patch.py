"""Corpus to March 2020, step 4: two corrections applied to the built corpus without a rebuild. Safe to run twice.
  python3 4_patch.py [corpus dir, default ~/thesis-data/corpus_clean_v5_3]

1. Government party for speakers whose name is not in the speaker list of the first build (meta_v5_2.csv.gz):
   - the same person under another spelling (surname matches one known speaker of the state): Lorz, Kunst, Steinbach, Barbaro
   - Berlin state secretaries: party from German Wikipedia, membership category or article intro
     (new_gov_names_lookup.csv). Independent, ambiguous or no party stated: stays none.
2. Bayern, terms 16 and 17 (2009 to 2015): the page headers "Plenarprotokoll 16/11 v. 4.02.2009" and "Bayerischer
   Landtag - 16. Wahlperiode" stand in the text (11,149 and 11,076 lines; the header sits at 62 on the page). They are
   removed from the built text, a word they split is joined again, and word_count, speech_id (hash of the text) and the
   100/300-word flags follow. interjections.csv.gz gets the new ids.
Flags follow apply_cabinet_roster.py; robust_short_50_99 is not redrawn. Then both scoring inputs are written again:
jev_input_full_v5_3.csv.gz (scoring set) and jev_input_new_v5_3.csv.gz (turns not in the first build's scoring set)."""
import hashlib, os, re, sys, numpy as np, pandas as pd
D = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/thesis-data/corpus_clean_v5_3") + "/"
V52 = os.path.expanduser("~/thesis-data/corpus_clean_v5_2_2026-11-20/meta_v5_2.csv.gz")
CAT = {"SPD": "SPD", "CDU": "CDU", "Bündnis-90/Die-Grünen": "GRUENE", "Bündnis-90/Die-Grünen; PDS": "GRUENE", "Die-Linke": "LINKE", "Die-Linke; PDS": "LINKE"}
L = pd.read_csv(D + "new_gov_names_lookup.csv")
M = {(r.state, r.speaker_name): CAT[r.member] for r in L.itertuples() if isinstance(r.member, str) and r.member in CAT}
M.update({("Berlin", "Björn Böhning"): "SPD", ("Berlin", "Barbara Loth"): "SPD", ("Berlin", "Dr. Torsten Wöhlert"): "LINKE", ("Berlin", "Steffen Krach"): "SPD",
          ("Berlin", "Emine Demirbüken-Wegner"): "CDU", ("Berlin", "Almuth Hartwig-Tiedt"): "LINKE",      # party in the article intro only
          ("Hessen", "Prof. Dr. R. Alexander Lorz"): "CDU", ("Brandenburg", "Prof. Dr.-Ing. Dr. Kunst"): "SPD",
          ("Brandenburg", "Prof. Dr.-Ing. Steinbach"): "SPD", ("Rheinland-Pfalz", "Barbaro"): "SPD"})

HEAD = re.compile(r"(?:\s*(?:Plenarprotokoll \d+/\d+ v\. \d{1,2}\.\d{2}\.\d{4}|Bayerischer Landtag [-–] \d+\. ?Wahlperiode))+\s*")
JOIN = re.compile(r"(?<=[a-zäöüß])-\x00(?!(?:und|oder|bis|sowie)\b)(?=[a-zäöüß])")    # as dehyphen() in rebuild_protocols.py


def unhead(t: str) -> str:
    """Remove the Bayern page-header lines; 'Baye- <header> rischen' becomes 'Bayerischen'."""
    return " ".join(JOIN.sub("", HEAD.sub("\x00", t)).replace("\x00", " ").split())


assert unhead("des Baye- Plenarprotokoll 16/22 v. 27.05.2009 Bayerischer Landtag - 16. Wahlperiode rischen Landtags") == "des Bayerischen Landtags"
assert unhead("Ein- Bayerischer Landtag – 17. Wahlperiode und Ausfuhr. Plenarprotokoll 17/9 v. 4.02.2014 Dann") == "Ein- und Ausfuhr. Dann"
assert unhead("im Plenarprotokoll 16/12 steht das") == "im Plenarprotokoll 16/12 steht das"

if __name__ == "__main__":
    n = added = heads = lost = 0; first = True; parts = []; newid = {}
    for d in pd.read_csv(D + "speeches.csv.gz", chunksize=20000, low_memory=False):
        new = pd.Series([M.get(k) for k in zip(d.state, d.speaker_name)], index=d.index)
        hit = (d.role == "government") & d.party.eq("none") & new.notna()
        if hit.any():
            d.loc[hit, "party"] = new[hit]; d.loc[hit, "party_source"] = "manual"
            srp = d.self_reference_party
            d.loc[hit, "self_reference_conflict"] = srp[hit].notna() & (srp[hit] != d.party[hit])
            ok = (d.kind.isin(["speech", "split"]) & ~d.toc.astype(bool) & ~d.merge_flag.astype(bool) & ~d.self_reference_conflict.fillna(False).astype(bool)
                  & ~d.owner_unresolved.fillna(False).astype(bool) & ~d.hand_excluded.fillna(False).astype(bool) & ~d.duplicated("speech_id"))
            d.loc[hit, "analysis_ok_incl_gov"] = (ok & d.word_count.ge(100))[hit]; d.loc[hit, "analysis_ok_incl_gov_300"] = (ok & d.word_count.ge(300))[hit]
            n += int(hit.sum()); added += int(d.loc[hit, "analysis_ok_incl_gov"].sum())
        by = d.state.eq("Bayern") & d.text.str.contains(r"Plenarprotokoll \d+/\d+ v\. |Bayerischer Landtag [-–] \d", na=False)
        if by.any():
            was = d.loc[by, "analysis_ok_incl_gov"].copy()
            d.loc[by, "text"] = d.text[by].map(unhead); d.loc[by, "word_count"] = d.text[by].str.split().str.len()
            ids = ["R" + hashlib.sha256(x.encode()).hexdigest()[:15].upper() for x in d.text[by]]
            newid.update(zip(d.speech_id[by], ids)); d.loc[by, "speech_id"] = ids
            for c, w in (("analysis_ok", 100), ("analysis_ok_incl_gov", 100), ("analysis_ok_300", 300), ("analysis_ok_incl_gov_300", 300)):
                d.loc[by, c] = d.loc[by, c] & d.word_count[by].ge(w)
            heads += int(by.sum()); lost += int((was & ~d.loc[by, "analysis_ok_incl_gov"]).sum())
        d.to_csv(D + "speeches_tmp.csv.gz", mode="w" if first else "a", header=first, index=False, compression="gzip"); first = False
        k = ["speech_id", "text", "party", "state", "date", "event_quarter", "word_count", "role", "window", "analysis_ok", "analysis_ok_incl_gov",
             "analysis_ok_300", "analysis_ok_incl_gov_300", "robust_short_50_99"]
        parts.append(d.loc[d.analysis_ok_incl_gov | d.robust_short_50_99, k])
    os.replace(D + "speeches_tmp.csv.gz", D + "speeches.csv.gz")
    if newid:
        ij = pd.read_csv(D + "interjections.csv.gz", low_memory=False)
        ij["speech_id"] = ij.speech_id.map(lambda s: newid.get(s, s)); ij.to_csv(D + "interjections.csv.gz", index=False)
    m = pd.concat(parts, ignore_index=True); m = m[~m.speech_id.duplicated()]
    m["phase"] = np.where(m.window.eq("benchmark"), "benchmark", np.where(m.event_quarter > 0, "post", "pre"))
    assert m.text.notna().all(); m.to_csv(D + "jev_input_full_v5_3.csv.gz", index=False)
    a = pd.read_csv(V52, low_memory=False)
    fresh = m[~m.speech_id.isin(set(a.speech_id[a.analysis_ok_incl_gov | a.robust_short_50_99]))]
    fresh.to_csv(D + "jev_input_new_v5_3.csv.gz", index=False)
    print("government turns given a party:", n, "| of them added to the scoring set:", added)
    print("Bayern turns with page headers removed:", heads, "| fell under 100 words:", lost)
    print("scoring input v5.3:", len(m), "| new to score:", len(fresh), "| words new:", int(fresh.word_count.sum()))
    print("new by state:", fresh.state.value_counts().to_dict())

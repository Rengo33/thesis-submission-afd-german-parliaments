"""Party for government speakers the cabinet roster left without one, in the corpus from April 2020.
   python3 patch_government.py <corpus dir>
The parties below are checked on German Wikipedia (membership category or article intro; the lookup written by
government_party.py). Speakers Wikipedia calls parteilos or gives no party stay none. Updates speeches.csv.gz and
government_speakers.csv. Flags follow the rule of apply_cabinet_roster.py; robust_short_50_99 is not redrawn."""
import os, sys, pandas as pd
D = sys.argv[1].rstrip("/") + "/"
M = {("Baden-Württemberg", "Florian Hassler"): "GRUENE", ("Schleswig-Holstein", "Dr. Dorit Stenke"): "CDU", ("Thüringen", "Dr. Vogel"): "GRUENE",
     ("Thüringen", "Feierabend"): "LINKE", ("Thüringen", "Krückels"): "LINKE", ("Berlin", "Dr. Lena Kreck"): "LINKE", ("Thüringen", "Müller"): "SPD",
     ("Thüringen", "Dr. Althaus"): "CDU", ("Brandenburg", "Energie Fischer"): "SPD", ("Sachsen-Anhalt", "Dr. Reiner Haseloﬀ"): "CDU",
     ("Bremen", "Dr. Andreas Bogenschulte"): "SPD", ("Bremen", "Dr. Maike Schäfer"): "GRUENE"}
MOELLER_UNTIL = "2024-12-13"      # Thüringen "Möller": Olaf Möller (Grüne) to the change of government, then David Möller (no party)
n = collections = 0; first = True; added = 0; per = {}
for d in pd.read_csv(D + "speeches.csv.gz", chunksize=20000, low_memory=False):
    g = d.government.fillna(False).astype(bool) & d.party.eq("none")
    new = pd.Series([M.get(k) for k in zip(d.state, d.speaker_name)], index=d.index)
    new[(d.state == "Thüringen") & (d.speaker_name == "Möller") & (d.date < MOELLER_UNTIL)] = "GRUENE"
    hit = g & new.notna()
    if hit.any():
        d.loc[hit, "party"] = new[hit]; d.loc[hit, "party_source"] = "manual"
        srp = d.self_reference_party
        d.loc[hit, "self_reference_conflict"] = srp[hit].notna() & (srp[hit] != d.party[hit])
        ok = (d.kind.isin(["speech", "split"]) & ~d.toc.astype(bool) & ~d.merge_flag.astype(bool) & ~d.self_reference_conflict.fillna(False).astype(bool)
              & ~d.owner_unresolved.fillna(False).astype(bool) & ~d.hand_excluded.fillna(False).astype(bool))
        d.loc[hit, "analysis_ok_incl_gov"] = (ok & d.word_count.ge(100))[hit]
        d.loc[hit, "analysis_ok_incl_gov_300"] = (ok & d.word_count.ge(300))[hit]
        n += int(hit.sum()); added += int(d.loc[hit, "analysis_ok_incl_gov"].sum())
        for k, v in d[hit & d.analysis_ok_incl_gov].groupby(["state", "speaker_name", "party"]).size().items(): per[k] = per.get(k, 0) + v
    d.to_csv(D + "speeches_tmp.csv.gz", mode="w" if first else "a", header=first, index=False, compression="gzip"); first = False
os.replace(D + "speeches_tmp.csv.gz", D + "speeches.csv.gz")
gs = pd.read_csv(D + "government_speakers.csv")
for (st, nm), p in M.items():
    k = (gs.state == st) & (gs.speaker_name == nm); gs.loc[k, ["final", "source"]] = [p, "manual"]
gs.to_csv(D + "government_speakers.csv", index=False)
print("turns given a party:", n, "| added to the scoring set:", added); print(per)

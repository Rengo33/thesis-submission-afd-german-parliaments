"""Raw Jev answers -> two compact tables. Reads the raw files line by line, as a full run's file is several GB.

  python3 parse_answers.py <out_prefix> <raw_responses.jsonl> [more raw files]

<out_prefix>_speech.pkl  one row per speech: the nine speech-level answers, top-2 topics, tokens
<out_prefix>_pair.pkl    one row per speech x party named in it: the twelve party-level answers
A last line cut off by a run that is still writing is skipped. Duplicate speech ids keep the first answer."""
import json, sys, pandas as pd
NOUL = ["praise", "evaluation", "policy_criticism", "performance_criticism", "integrity_accusation", "insult", "ridicule",
        "delegitimisation", "personal_abuse"]
def main(prefix, *raws):
    sp, pr, seen, bad = [], [], set(), 0
    for raw in raws:
        with open(raw, encoding="utf-8") as fh:
            for line in fh:
                try:
                    r = json.loads(line); A = r["response"]["answers"]
                except Exception:
                    bad += 1; continue
                sid = r["unit_id"]
                if sid in seen: continue
                seen.add(sid)
                tp = A["topic"]["probabilities"]; top = sorted(tp, key=tp.get, reverse=True)
                lp = A["left_right"]["probabilities"]
                sp.append((sid, r["model_served"], r["questions_hash"], r["response"]["usage"]["input_tokens"], len(r["targets_asked"]),
                           A["policy"]["noul"], A["classifiable"]["noul"], A["left_right"]["score"], lp.get("2", 0.0), A["mixed"]["noul"],
                           A["immigration_classifiable"]["noul"], A["immigration_position"]["score"], A["democratic_camp"]["noul"],
                           A["government_criticism"]["noul"], top[0], top[1], tp[top[0]], tp[top[1]]))
                for p in r["targets_asked"]:
                    g = lambda q: A[f"{p}__{q}"]
                    t, s = g("tone")["probabilities"], g("sharpness")["probabilities"]
                    pr.append((sid, p, *[g(q)["noul"] for q in NOUL], g("tone")["score"], sum(v for k, v in t.items() if int(k) >= 2),
                               t.get("3", 0.0), g("valence")["score"] - 2, g("sharpness")["score"], s.get("2", 0.0), s.get("0", 0.0)))
    S = pd.DataFrame(sp, columns=["speech_id", "model", "qhash", "tok", "n_targets", "policy", "classifiable", "lr", "lr_p2", "mixed", "imm_ok",
                                  "imm", "demcamp", "govcrit", "topic", "topic2", "p1", "p2"])
    P = pd.DataFrame(pr, columns=["speech_id", "target", *NOUL, "tone", "tone2", "tone3", "valence", "sharp", "sharp2", "sharp0"])
    for c in P.columns[2:]: P[c] = P[c].astype("float32")
    S.to_pickle(prefix + "_speech.pkl"); P.to_pickle(prefix + "_pair.pkl")
    print(f"speeches {len(S):,} | pairs {len(P):,} | unreadable lines {bad} | models {S.model.value_counts().to_dict()} | hashes {S.qhash.nunique()}")
if __name__ == "__main__":
    main(sys.argv[1], *sys.argv[2:])

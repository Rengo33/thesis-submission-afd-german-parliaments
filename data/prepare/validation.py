"""The data of the validation (Section 3.4, Appendix on the validation), without speech text and without coders' names.

    THESIS_WORK=~/thesis-data python3 data/prepare/validation.py

Reads the working files in THESIS_WORK/validierung: the codes of the authors and the chat LLMs (Excel workbooks and CSV
files, which also hold the speech texts and the coders' key sentences), the answers of the decision model (JSON lines) and
the speech lists. The four authors get the labels of THESIS_WORK/validierung/coder_labels.csv (name,label), so that no
name appears here. Writes THESIS_DATA/validation/:

    speeches.csv          step, speech_id, state, party, period, words: the speeches of the three steps
    step1_codes.csv       step 1: four authors and ChatGPT, Claude and Gemini on 20 speeches (46 speech-party pairs)
    step2_codes.csv       step 2: ChatGPT and Claude on 400 speeches
    step3_codes.csv       step 3: the four authors on 80 new speeches, 20 each
    jev_answers.csv       Jev's answers (final question version) on the speeches of the three steps
    provider_answers.csv  three decision models (question version v6.9) on 394 speeches of step 2

Every codes and answers file has the columns speech_id, target (the party asked about; empty for a question on the whole
speech), coder, question, value. The questions and their values are described in validation/README.md.
"""
import json
import os
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import DATA, FORMS

WORK = Path(os.environ.get("THESIS_WORK", "~/thesis-data")).expanduser() / "validierung"
OUT = DATA / "validation"

PART_B = ["evaluation", "praise", *FORMS, "delegitimisation", "tone"]
PART_A = ["classifiable", "immigration_classifiable", "topic"]
PART_A_STEP2 = ["classifiable", "left_right", "immigration_classifiable", "immigration_position"]
CHAT_LLMS = {"chatgpt": "ChatGPT", "claude": "Claude", "gemini": "Gemini"}
PROVIDERS = {"jev": "Jev", "gemini": "Google", "subq": "Subquadratic"}

# Step 3 used a German coding sheet; its columns get the names of the questions in steps 1 and 2.
STEP3_A = {"einordbar": "classifiable", "links_rechts": "left_right", "migration": "immigration_classifiable",
           "demokratisches_lager": "democratic_camp"}
STEP3_B = {"bewertung": "evaluation", "sachkritik": "policy_criticism", "leistungskritik": "performance_criticism",
           "integritaet": "integrity_accusation", "beleidigung": "insult", "spott": "ridicule",
           "persoenliche_herabsetzung": "personal_abuse", "ton": "tone", "schaerfe": "sharpness"}


def long(wide, index, questions, coder):
    """Codes in long form; a blank cell (not asked or not applicable) gives no row."""
    out = wide.melt(id_vars=index, value_vars=questions, var_name="question").dropna(subset=["value"])
    if "target" not in out:
        out.insert(1, "target", "")
    out.insert(2, "coder", coder)
    return out[["speech_id", "target", "coder", "question", "value"]]


def step1():
    """Blind codes of the 20 common speeches, on the 46 pairs that every coder was given."""
    folder = WORK / "1_20_reden_team_und_llms" / "originale_blind"
    authors = pd.read_csv(WORK / "coder_labels.csv").set_index("name").label
    sheets = {}
    for path in sorted(folder.glob("team_codes_*.xlsx")):
        name = path.stem.removeprefix("team_codes_")
        sheets[name] = pd.read_excel(path, sheet_name=["Teil_A", "Teil_B", "Reden"])
    for path in sorted(folder.glob("codes_target_*.csv")):   # one author coded in a coding tool that exports CSV files
        name = path.stem.removeprefix("codes_target_")
        sheets[name] = {"Teil_B": pd.read_csv(path), "Teil_A": pd.read_csv(folder / f"codes_speech_{name}.csv")}
    speeches = sheets["chatgpt"]["Reden"].speech_id
    pair_sets = [set(zip(s["Teil_B"].speech_id, s["Teil_B"].target)) for s in sheets.values()]
    pairs = set.intersection(*pair_sets)
    pairs = {p for p in pairs if p[0] in set(speeches)}
    assert len(speeches) == 20 and len(pairs) == 46
    rows = []
    for name, s in sheets.items():
        coder = CHAT_LLMS.get(name) or authors[name]
        a = s["Teil_A"][s["Teil_A"].speech_id.isin(speeches)]
        b = s["Teil_B"][[p in pairs for p in zip(s["Teil_B"].speech_id, s["Teil_B"].target)]]
        assert len(a) == 20 and len(b) == 46, name
        b = b.assign(**{q: pd.to_numeric(b[q]) for q in PART_B})
        rows += [long(b, ["speech_id", "target"], PART_B, coder), long(a, ["speech_id"], PART_A, coder)]
    meta = pd.DataFrame({"step": 1, "speech_id": speeches, "words": sheets["chatgpt"]["Reden"]["Wörter"]})
    return pd.concat(rows), meta


def step2():
    """ChatGPT and Claude on the 400 speeches; each workbook holds all speeches, but only the numbers in its name were coded."""
    folder = WORK / "2_400_reden_llms_gegen_jev"
    speeches = pd.read_excel(folder / "uebersicht_400_reden.xlsx", sheet_name="Reden")
    assert (speeches.status == "codiert").all() and len(speeches) == 400
    rows = []
    for name in ("chatgpt", "claude"):
        a, b = [], []
        for path in sorted((folder / "originale").glob(f"llm_codes_{name}_*.xlsx")):
            low, high = map(int, re.search(r"_(\d+)-(\d+)\.xlsx$", path.name).groups())
            x = pd.read_excel(path, sheet_name=["Reden", "Teil_A", "Teil_B"])
            ids = set(x["Reden"].speech_id[x["Reden"].nr.between(low, high)]) & set(speeches.speech_id)
            a.append(x["Teil_A"][x["Teil_A"].speech_id.isin(ids)])
            b.append(x["Teil_B"][x["Teil_B"].speech_id.isin(ids) & x["Teil_B"].evaluation.notna()])
        a, b = pd.concat(a), pd.concat(b)
        assert len(a) == a.speech_id.nunique() == 400 and not b.duplicated(["speech_id", "target"]).any()
        b[PART_B] = b[PART_B].apply(pd.to_numeric)
        a[PART_A_STEP2] = a[PART_A_STEP2].apply(pd.to_numeric)
        rows += [long(b, ["speech_id", "target"], PART_B, CHAT_LLMS[name]),
                 long(a, ["speech_id"], PART_A_STEP2, CHAT_LLMS[name])]
    meta = pd.DataFrame({"step": 2, "speech_id": speeches.speech_id, "state": speeches.bundesland,
                         "party": speeches.partei_redner, "period": speeches.vor_nach_einzug, "words": speeches.woerter})
    return pd.concat(rows), meta


def step3():
    """The 80 new speeches, 20 per author, coded by hand on the German sheet."""
    authors = pd.read_csv(WORK / "coder_labels.csv").set_index("name").label
    rows = []
    for path in sorted((WORK / "3_80_neue_reden").glob("*/codes_80_*.xlsx")):
        coder = authors[path.parent.name]
        x = pd.read_excel(path, sheet_name=["Teil_A", "Teil_B"])
        a, b = (d.rename(columns=lambda c: c.split("\n")[0]) for d in (x["Teil_A"], x["Teil_B"]))
        a = a.rename(columns=STEP3_A)
        b = b.rename(columns=STEP3_B | {"partei": "target"})
        rows += [long(b, ["speech_id", "target"], list(STEP3_B.values()), coder),
                 long(a, ["speech_id"], list(STEP3_A.values()), coder)]
    meta = pd.read_csv(WORK / "quellen" / "meta_80.csv")
    meta = pd.DataFrame({"step": 3, "speech_id": meta.speech_id, "state": meta.state, "party": meta.party,
                         "period": meta.phase.map({"pre": "before", "post": "after"}), "words": meta.word_count})
    codes = pd.concat(rows)
    assert codes.query("target == ''").speech_id.nunique() == 80
    return codes, meta


def answers(path, ids, coder, questions):
    """Answers of a decision model in long form: probabilities for yes/no questions, scores for scales."""
    rows = []
    for line in open(path, encoding="utf-8"):
        x = json.loads(line)
        if x["unit_id"] not in ids:
            continue
        a = x["response"]["answers"]
        for target in [""] + x["targets_asked"]:
            for question, read in questions(target).items():
                rows.append(dict(speech_id=x["unit_id"], target=target, coder=coder, question=question, value=read(a)))
    return pd.DataFrame(rows)


def p_yes(key):
    return lambda a: a[key]["noul"]


def p_levels(key, levels):
    return lambda a: sum(a[key]["probabilities"].get(level, 0) for level in levels)


def jev_questions(target):
    """Final question version: P(yes) of the six forms, P(tone 2 or 3), P(sharpness 2), and the scales of the speech."""
    if target == "":
        return {"classifiable": p_yes("classifiable"), "immigration_classifiable": p_yes("immigration_classifiable"),
                "democratic_camp": p_yes("democratic_camp"), "left_right": lambda a: a["left_right"]["score"],
                "immigration_position": lambda a: a["immigration_position"]["score"],
                "topic": lambda a: a["topic"]["choice"]}
    return {f: p_yes(f"{target}__{f}") for f in FORMS} | {
        "hostile_tone": p_levels(f"{target}__tone", "23"), "personal_criticism": p_levels(f"{target}__sharpness", "2"),
        "valence": lambda a: a[f"{target}__valence"]["score"]}


def provider_questions(target):
    """Question version v6.9: P(yes) of the six forms and P(tone 2 or 3)."""
    if target == "":
        return {}
    return {f: p_yes(f"{target}__{f}") for f in FORMS} | {"hostile_tone": p_levels(f"{target}__tone", "23")}


def provider_speeches(step2_ids):
    """The speeches of step 2 that the three decision models answered: those coded by the chat LLMs before the comparison."""
    folder = WORK / "quellen" / "provider_comparison"
    key = pd.read_csv(folder / "key.csv")
    coded = set(pd.read_csv(folder / "codes_target_llm500.csv").speech_id)
    return set(key.speech_id[key.control == 0]) & coded & step2_ids


def write(df, name):
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / name, index=False)
    print(f"{name}: {len(df):,} rows, {(OUT / name).stat().st_size / 1e3:.0f} kB")


def main():
    codes1, meta1 = step1()
    codes2, meta2 = step2()
    codes3, meta3 = step3()
    meta = pd.concat([meta1, meta2, meta3])[["step", "speech_id", "state", "party", "period", "words"]]
    assert meta.speech_id.is_unique
    write(meta, "speeches.csv")
    write(codes1, "step1_codes.csv")
    write(codes2, "step2_codes.csv")
    write(codes3, "step3_codes.csv")
    ids = set(meta.speech_id)
    jev = pd.concat([answers(WORK / "quellen" / f, ids, "Jev", jev_questions)
                     for f in ("jev_final_20_510.jsonl", "jev_80.jsonl")])
    write(jev, "jev_answers.csv")
    ids = provider_speeches(set(meta2.speech_id))
    assert len(ids) == 394
    folder = WORK / "quellen" / "provider_comparison"
    write(pd.concat([answers(folder / f"{m}_v6_9.jsonl", ids, label, provider_questions)
                     for m, label in PROVIDERS.items()]), "provider_answers.csv")


if __name__ == "__main__":
    main()

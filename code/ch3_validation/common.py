"""Shared by the validation scripts (Section 3.4 and the appendix on the validation): the data of the three steps,
the yes/no measures read from the codes and from Jev's probabilities, and the agreement scores.

The data are the CSV files of THESIS_DATA/validation (data/prepare/validation.py; columns described in
validation/README.md).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import (CUT_CRITICISM, CUT_DEMOCRATIC_BOUNDARY, CUT_HOSTILE, CUT_IMMIGRATION, CUT_LEFT_RIGHT,  # noqa: E402
                    CUT_PERSONAL, DATA, FORMS, OUT)

FOLDER = DATA / "validation"
TABLES = OUT / "tables"
FIGURES = OUT / "figures"

AUTHORS = ["Author A", "Author B", "Author C", "Author D"]
CHAT_LLMS = ["ChatGPT", "Claude", "Gemini"]
PERSONAL_FORMS = ["integrity_accusation", "insult", "ridicule", "personal_abuse"]
MEASURES = {"criticism": "Criticism", "hostile": "Hostile tone", "personal": "Personal criticism"}
CUT = {"criticism": CUT_CRITICISM, "hostile": CUT_HOSTILE, "personal": CUT_PERSONAL}
SPEECH_CUT = {"classifiable": CUT_LEFT_RIGHT, "immigration_classifiable": CUT_IMMIGRATION,
              "democratic_camp": CUT_DEMOCRATIC_BOUNDARY}
GRID = np.round(np.arange(.3, .96, .05), 2)   # the cutoffs tried in step 2


def read(name):
    """One file of the validation data, one row per coder and speech (target "") or speech-party pair, one column per question."""
    d = pd.read_csv(FOLDER / f"{name}.csv", dtype={"target": str, "value": str}, keep_default_na=False)
    wide = d.pivot(index=["coder", "speech_id", "target"], columns="question", values="value")
    return wide.apply(lambda column: column if column.name == "topic" else pd.to_numeric(column))


def pair_rows(wide):
    return wide[wide.index.get_level_values("target") != ""]


def speech_rows(wide):
    return wide.xs("", level="target")


def speeches(step):
    """The speeches of one step: state, speaker's party, period (before or after the AfD's entry), words."""
    d = pd.read_csv(FOLDER / "speeches.csv")
    return d[d.step == step].set_index("speech_id")


def coded(b):
    """Criticism, hostile tone and personal criticism (1/0) from coders' answers on speech-party pairs.

    A pair without a judgment (evaluation 0) has none of the three. Personal criticism is one of the four personal forms
    in steps 1 and 2; step 3 asked it directly (sharpness 2).
    """
    b = b.fillna(0)
    judged = b.evaluation == 1
    if "sharpness" in b:
        personal = b.sharpness == 2
    else:
        personal = (b[PERSONAL_FORMS] == 1).any(axis=1)
    return pd.DataFrame({"criticism": judged & (b[FORMS] == 1).any(axis=1),
                         "hostile": judged & (b.tone >= 2),
                         "personal": judged & personal}).astype(float)


def jev_pairs():
    """Jev's probabilities per speech-party pair: criticism is the highest of the six forms."""
    p = pair_rows(read("jev_answers")).loc["Jev"]
    return pd.DataFrame({"criticism": p[FORMS].max(axis=1), "hostile": p.hostile_tone, "personal": p.personal_criticism,
                         **{f: p[f] for f in FORMS}})


def jev_speeches():
    """Jev's answers per speech: probabilities of a position, scores of the scales, main topic."""
    return speech_rows(read("jev_answers")).loc["Jev"]


def yes(p, cut):
    """Jev's yes (1) or no (0) at a cutoff; the tolerance keeps sums of rounded level probabilities at the cutoff."""
    return (p >= cut - 1e-9).astype(float).where(p.notna())


def kappa(a, b):
    """Cohen's kappa of two sets of answers on the same cases (0 is chance agreement); cases missing in either are left out."""
    a, b = np.asarray(a, dtype=object), np.asarray(b, dtype=object)
    keep = pd.notna(a) & pd.notna(b)
    a, b = a[keep], b[keep]
    chance = sum((a == v).mean() * (b == v).mean() for v in set(a) | set(b))
    return ((a == b).mean() - chance) / (1 - chance) if chance < 1 else np.nan


def f1(model, reference):
    total = model.sum() + reference.sum()
    return 2 * ((model == 1) & (reference == 1)).sum() / total if total else np.nan


def scores(model, reference):
    """Agreement of yes/no answers (1/0) with a reference: counts, precision, recall, F1, accuracy and kappa."""
    model, reference = np.asarray(model, float), np.asarray(reference, float)
    hits = ((model == 1) & (reference == 1)).sum()
    return dict(n=len(reference), yes_reference=int(reference.sum()), yes_model=int(model.sum()),
                precision=hits / model.sum() if model.sum() else np.nan,
                recall=hits / reference.sum() if reference.sum() else np.nan,
                f1=f1(model, reference), accuracy=(model == reference).mean(), kappa=kappa(model, reference))


def bootstrap(speech_ids, statistic, draws=2000):
    """95 percent interval of statistic(rows) over bootstrap samples of speeches (all pairs of a drawn speech go together)."""
    speech_ids = np.asarray(speech_ids)
    groups = [np.flatnonzero(speech_ids == s) for s in np.unique(speech_ids)]
    rng = np.random.default_rng(1)
    values = []
    for _ in range(draws):
        rows = np.concatenate([groups[k] for k in rng.integers(0, len(groups), len(groups))])
        values.append(statistic(rows))
    return np.nanpercentile(values, [2.5, 97.5])


def step2(measure):
    """Step 2, one row per case answered by Jev and both chat LLMs: Jev's probability p, the codes of ChatGPT and Claude.

    Pair measures leave out the speaker's own party, as the analysis does; speech measures are the positions.
    """
    codes = read("step2_codes")
    meta = speeches(2)
    if measure in MEASURES:
        llm = coded(pair_rows(codes))[measure].unstack("coder")
        p = jev_pairs()[measure]
    else:
        llm = speech_rows(codes)[measure].unstack("coder")
        p = jev_speeches()[measure]
    d = pd.DataFrame({"p": p, "chatgpt": llm.ChatGPT, "claude": llm.Claude}).dropna()
    speech = d.index.get_level_values("speech_id")
    keep = speech.isin(meta.index)
    if measure in MEASURES:
        keep &= d.index.get_level_values("target") != meta.party.reindex(speech).values
    d = d[keep]
    speech = d.index.get_level_values("speech_id")
    return d.assign(speech=speech, after=(meta.period.reindex(speech) == "after").values)


def by_cutoff(d, cutoffs=GRID):
    """Jev against the cases on which ChatGPT and Claude agree, at each cutoff; also against each chat LLM on all cases."""
    agreed = d[d.chatgpt == d.claude]
    rows = []
    for cut in cutoffs:
        rows.append(dict(cutoff=cut, cases=len(d), share_llms=agreed.chatgpt.mean(), share_jev=yes(agreed.p, cut).mean())
                    | scores(yes(agreed.p, cut), agreed.chatgpt)
                    | dict(kappa_chatgpt=kappa(yes(d.p, cut), d.chatgpt), kappa_claude=kappa(yes(d.p, cut), d.claude),
                           kappa_chatgpt_claude=kappa(d.chatgpt, d.claude)))
    return pd.DataFrame(rows)


def step3():
    """Step 3, one row per speech-party pair (each coded by one author): the author's codes, Jev's probabilities, own
    party, period and length."""
    codes = pair_rows(read("step3_codes")).droplevel("coder")
    meta = speeches(3)
    author = coded(codes)
    author = author.join((codes[FORMS].fillna(0) == 1).astype(float))
    jev = jev_pairs().reindex(author.index)
    speech = author.index.get_level_values("speech_id")
    target = author.index.get_level_values("target")
    d = pd.concat({"author": author, "p": jev}, axis=1)
    d["speech"] = speech
    d["own"] = (meta.party.reindex(speech).values == target)
    d["after"] = (meta.period.reindex(speech) == "after").values
    d["words"] = meta.words.reindex(speech).values
    return d


def step3_speeches():
    """Step 3, one row per speech: the author's answers and Jev's on the speech questions."""
    author = speech_rows(read("step3_codes")).droplevel("coder")
    jev = jev_speeches().reindex(author.index)
    meta = speeches(3)
    d = pd.concat({"author": author, "jev": jev}, axis=1)
    d["after"] = (meta.period.reindex(author.index) == "after").values
    return d


def step3_results():
    """Jev against the authors in step 3, at the cutoffs of config.py: scores with 95 percent bootstrap intervals of kappa
    and F1. Pair measures without the speaker's own party (145 pairs), speech measures on the 80 speeches."""
    pairs = step3()
    pairs = pairs[~pairs.own]
    speech = step3_speeches()
    cases = {m: (yes(pairs.p[m], CUT[m]), pairs.author[m], pairs.speech) for m in MEASURES}
    cases |= {q: (yes(speech.jev[q], cut), speech.author[q], speech.index) for q, cut in SPEECH_CUT.items()}
    rows = {}
    for m, (model, reference, ids) in cases.items():
        model, reference = model.to_numpy(float), reference.to_numpy(float)
        k = bootstrap(ids, lambda i: kappa(model[i], reference[i]))
        f = bootstrap(ids, lambda i: f1(model[i], reference[i]))
        rows[m] = scores(model, reference) | dict(kappa_low=k[0], kappa_high=k[1], f1_low=f[0], f1_high=f[1])
    return pd.DataFrame(rows).T


def save(text, name):
    TABLES.mkdir(parents=True, exist_ok=True)
    (TABLES / name).write_text(text + "\n")
    print(text)

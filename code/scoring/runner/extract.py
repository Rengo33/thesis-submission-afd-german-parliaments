"""
Scores speeches with a decision model (Jev by default) on a question file of spec/.

  export TYPESAFE_API_KEY=...
  python extract.py --spec <questions.json> --speeches <input.csv.gz> --out <run prefix> --workers 12
  python extract.py --spec ... --speeches ... --out ... --dry-run      # no key, answers of the right shape

With the question files of the thesis (they list a pattern for every party), each speech is one request, "all_blind":
the speech text is the only input, and the questions on a party are asked only for the parties the speech names (see
config.py). Requests run in a thread pool under a rate limit (1,200 per minute by default). Every answer is one JSONL row that carries the
request name and a hash of the questions, so an interrupted run resumes where it stopped; parse_answers.py turns the
JSONL files into tables.

Only pandas beyond the standard library.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

from config import SPEC, FINAL, REQUESTS, GROUPS, STATE_PROFILES

# Same /v1/systemone request format on both providers (docs.subq.ai/endpoints/decisions-api).
PROVIDERS = {
    "jev": {"url": "https://api.typesafe.ai/v1/systemone", "key_env": "TYPESAFE_API_KEY", "price": 0.042},
    "subq": {"url": "https://api.subq.ai/v1/systemone", "key_env": "SUBQ_API_KEY", "price": None,
             "model": "subq-snap-1.1"},
    # Gemini Decisions API: same question types, but the text goes in
    # `input`, the key in x-goog-api-key, and usage is total_input_tokens.
    "gemini": {"url": "https://generativelanguage.googleapis.com/v1beta/decisions", "key_env": "GEMINI_API_KEY",
               "price": 0.10, "model": "gemini-decision-1", "google": True},
}
API = PROVIDERS["jev"]["url"]
GOOGLE = False
PRICE_PER_M_INPUT = 0.042  # USD per million input tokens; output tokens are not charged
RATE_PER_MIN = 1200        # documented Jev ceiling
CHUNK = 2000               # tasks submitted at a time (bounds memory, see main)


# --------------------------------------------------------------------------- compile spec
def build_questions(spec: dict) -> dict:
    """Compile the question templates of a question file into API questions."""
    if "questions" in spec:
        q = dict(spec["questions"])
        targets = spec["targets"]
        for party, name in targets["parties"].items():
            for label, template in targets["questions"].items():
                key = f"{party}__{label}"
                if key in q:
                    raise ValueError(f"duplicate question: {key}")
                q[key] = _fill_party(template, name)
        return q

    q: dict[str, dict] = {}

    for key, t in spec["topics"].items():
        q[f"topic__{key}__addressed"] = {"type": "noul", "instructions": t["addressed"]}
        g = spec["gate"]
        q[f"topic__{key}__gate"] = {
            "type": "choice",
            "instructions": g["instructions"].replace("{label}", t["label"]),
            "criteria": _gate_criteria(t.get("gate_criteria", g["default_criteria"])),
        }
        q[f"topic__{key}__salience"] = {
            "type": "score",
            "instructions": f"How much of this speech is about {t['label']}?",
            "criteria": spec["salience_criteria"],
        }
        q[f"topic__{key}__position"] = {
            "type": "score",
            "instructions": t["position"],
            "criteria": t["criteria"],
        }

    tg = spec["targets"]
    for party in tg["parties"]:
        name = party.replace("_", "/")
        q[f"target__{party}__named"] = {
            "type": "noul",
            "instructions": tg["named"].replace("{party}", name),
        }
        q[f"target__{party}__hostility"] = {
            "type": "score",
            "instructions": tg["hostility"].replace("{party}", name),
            "criteria": [c.replace("{party}", name) for c in tg["hostility_criteria"]],
        }
        q[f"target__{party}__kind"] = {
            "type": "choice",
            "instructions": tg["kind"].replace("{party}", name),
            "criteria": {k: v.replace("{party}", name) for k, v in tg["kind_options"].items()},
        }

    # Optional: one score question on the hostility of a single interjection (not in the question files of the thesis).
    ij = spec.get("interjection")
    if ij:
        q["interjection__hostility"] = {
            "type": "score",
            "instructions": ij["instructions"],
            "criteria": ij["criteria"],
        }

    return q


def _fill_party(x, name: str):
    """Replace {party} in every string of a question template: the instructions and the criteria (valence and
    sharpness name the party in their levels)."""
    if isinstance(x, str):
        return x.replace("{party}", name)
    if isinstance(x, list):
        return [_fill_party(v, name) for v in x]
    if isinstance(x, dict):
        return {k: _fill_party(v, name) for k, v in x.items()}
    return x


def _gate_criteria(gc: dict) -> dict:
    """Gate criteria for a choice: {key: text}. An option given as {what, not_for, examples} is flattened into one
    instruction string; an option given as a string is passed through."""
    out = {}
    for k, v in gc.items():
        if isinstance(v, str):
            out[k] = v
            continue
        parts = [v.get("what", "")]
        if v.get("not_for"):
            parts.append(f"Not: {v['not_for']}")
        if v.get("examples"):
            parts.append("E.g. " + " ".join(v["examples"]))
        out[k] = " ".join(p for p in parts if p)
    return out


def select(questions: dict, groups: list[str]) -> dict:
    """The subset of the compiled questions whose key starts with any prefix in these groups."""
    prefixes = tuple(p for g in groups for p in GROUPS[g])
    return {k: v for k, v in questions.items() if k.startswith(prefixes)}


# --------------------------------------------------------------------------- API call
def ask_jev(state: dict, questions: dict, model: str, key: str) -> dict:
    """One request, retried up to six times on rate limits, server errors and connection failures (a dropped
    connection is to be expected over hundreds of thousands of requests). A key or credit error stops the run."""
    # strip: a key exported with a trailing newline makes an invalid header value, which
    # urllib raises as an opaque ValueError deep in http.client rather than a clean 401.
    if GOOGLE:
        text = state["speech"] if list(state) == ["speech"] else json.dumps(state, ensure_ascii=False)
        body = json.dumps({"model": model, "input": text, "questions": questions}).encode()
        headers = {"x-goog-api-key": key.strip(), "content-type": "application/json"}
    else:
        body = json.dumps({"model": model, "state": state, "questions": questions}).encode()
        headers = {"Authorization": f"Bearer {key.strip()}", "content-type": "application/json"}
    req = urllib.request.Request(API, data=body, headers=headers)
    last = ""
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                out = json.loads(r.read())
                if GOOGLE:  # same usage key as Jev/SubQ downstream
                    out.setdefault("usage", {})["input_tokens"] = out["usage"].get("total_input_tokens", 0)
                    out.setdefault("model", model)
                return out
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 529) and attempt < 5:
                last = f"HTTP {e.code}"
                time.sleep(2 ** attempt * 3)
                continue
            body_txt = e.read()[:300]
            if e.code in (401, 402, 403):
                # Key or credit problem (e.g. credit used up): stop the whole run with one line instead of
                # a traceback per worker, so the cause is not lost.
                raise SystemExit(
                    f"\nABORT: HTTP {e.code} - {body_txt.decode('utf-8', 'replace')}\n"
                    f"Nothing is lost: raw_responses.jsonl is written, a restart resumes there.\n")
            raise RuntimeError(f"API error {e.code}: {body_txt!r}")
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            if attempt < 5:
                last = type(e).__name__
                time.sleep(2 ** attempt * 3)
                continue
            raise RuntimeError(f"connection failed after 6 attempts: {e}")
    raise RuntimeError(f"too many failed attempts (last: {last})")


def fake_answer(questions: dict) -> dict:
    """Shape-accurate fake so the whole pipeline can be exercised without a key or a cent."""
    out = {}
    for name, q in questions.items():
        if q["type"] == "noul":
            out[name] = {"type": "noul", "noul": round(random.random(), 2)}
        elif q["type"] == "score":
            n = len(q["criteria"])
            w = [random.random() for _ in range(n)]
            s = sum(w)
            probs = {str(i): round(v / s, 3) for i, v in enumerate(w)}
            out[name] = {"type": "score",
                         "score": round(sum(i * v / s for i, v in enumerate(w)), 2),
                         "confidence": round(random.uniform(0.4, 0.95), 2),
                         "probabilities": probs,
                         "legend": {str(i): c for i, c in enumerate(q["criteria"])}}
        else:
            opts = list(q["criteria"])
            w = [random.random() for _ in opts]
            s = sum(w)
            probs = {o: round(v / s, 3) for o, v in zip(opts, w)}
            out[name] = {"type": "choice", "choice": max(probs, key=probs.get),
                         "confidence": round(random.uniform(0.4, 0.95), 2),
                         "probabilities": probs}
    return {"model": "jev-dry-run", "answers": out,
            "usage": {"input_tokens": len(json.dumps(questions)) // 4, "output_tokens": 0}}


# --------------------------------------------------------------------------- rate limiter
class RateLimiter:
    """Evenly spaces acquisitions at `per_min`/minute across all threads of one process. Blocks in acquire()."""

    def __init__(self, per_min: int):
        self.interval = 60.0 / per_min
        self.lock = threading.Lock()
        self.next = time.monotonic()

    def acquire(self) -> None:
        with self.lock:
            now = time.monotonic()
            self.next = max(now, self.next) + self.interval
            wait = self.next - now
        if wait > 0:
            time.sleep(wait)


# --------------------------------------------------------------------------- the run
def plan_tasks(speeches: pd.DataFrame, interjections: pd.DataFrame | None) -> list[dict]:
    """One task per (unit row, request). A task is the smallest resumable thing: one API call."""
    tasks = []
    for req in REQUESTS:
        if req["unit"] == "speech":
            rows = speeches
        elif interjections is not None:
            rows = interjections
        else:
            print(f"  skip request {req['name']}: no --interjections file given")
            continue
        if req["sample"] and len(rows) > req["sample"]:
            rows = rows.sample(req["sample"], random_state=20260927)
        for r in rows.itertuples():
            tasks.append({"request": req, "unit_id": getattr(r, "speech_id", None)
                          or getattr(r, "interjection_id", None), "row": r})
    return tasks


def assemble_state(req: dict, row, roster: dict, context: dict) -> dict:
    """Only the fields the request's state profile allows. Blinded positions never see a
    party-bearing field; that guarantee lives here, not in a prompt."""
    allowed = STATE_PROFILES[req["state"]]
    full = {}
    if req["unit"] == "speech":
        full["speech"] = str(row.text)
        sid = row.speech_id
        full["speakers_present"] = roster.get(sid, [])
        ctx = context.get(sid, {})
        full["previous_speaker_party"] = ctx.get("previous_speaker_party")
        full["governing_parties"] = ctx.get("governing_parties")
    else:  # interjection
        full["passage"] = str(getattr(row, "passage", ""))
        full["remark"] = str(getattr(row, "remark", ""))
    return {k: full[k] for k in allowed if full.get(k) not in (None, [], "")}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--speeches", required=True)
    ap.add_argument("--out", default=str(FINAL))
    ap.add_argument("--model")
    ap.add_argument("--roster", help="CSV speech_id,name,party - the sitting roster (roster state only).")
    ap.add_argument("--context", help="CSV speech_id,previous_speaker_party,governing_parties.")
    ap.add_argument("--interjections", help="CSV interjection_id,passage,remark, for the optional "
                                            "interjection question.")
    ap.add_argument("--spec", required=True, help="question file, e.g. spec/questions_v6_10_state.json")
    ap.add_argument("--requests", help="comma-separated request names to run (default: all in "
                                       "config.REQUESTS). E.g. --requests positions_blind for a "
                                       "cheap positions-only test.")
    ap.add_argument("--workers", type=int, default=16, help="concurrent in-flight requests")
    ap.add_argument("--provider", choices=list(PROVIDERS), default="jev",
                    help="jev (TYPESAFE_API_KEY), subq (SUBQ_API_KEY, subq-snap-1.1) or gemini "
                         "(GEMINI_API_KEY, gemini-decision-1)")
    ap.add_argument("--rate", type=int, help="requests per minute (default 1200); Gemini free tier "
                                             "allows 50k tokens/min, about 8 speeches/min")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    global API, PRICE_PER_M_INPUT, GOOGLE
    prov = PROVIDERS[a.provider]
    API, PRICE_PER_M_INPUT, GOOGLE = prov["url"], prov["price"], prov.get("google", False)
    # Question files with named_patterns (all files of the thesis): one request with every question, the questions on a
    # party only for the parties the speech names (regex in the file).
    named = {p: re.compile(r) for p, r in spec.get("targets", {}).get("named_patterns", {}).items()}
    if named:
        GROUPS["v6_all"] = ("",)  # every compiled question; targets are trimmed per speech in work()
        REQUESTS[:] = [{"name": "all_blind", "unit": "speech", "state": "blinded", "groups": ["v6_all"], "sample": None}]
    elif "questions" in spec:
        # Question files without named_patterns: separate requests for positions, targets and topic; speech text only.
        GROUPS["v6_positions"] = tuple(
            k for k in spec["questions"] if k != "topic" and not k.startswith("topic_any__")
        )
        GROUPS["v6_targets"] = tuple(f"{p}__" for p in spec["targets"]["parties"])
        GROUPS["v6_topic"] = ("topic",)  # Main topic and all topic_any__ flags.
        REQUESTS[:] = [
            {"name": "positions_blind", "unit": "speech", "state": "blinded", "groups": ["v6_positions"], "sample": None},
            {"name": "targets_blind", "unit": "speech", "state": "blinded", "groups": ["v6_targets"], "sample": None},
            {"name": "topic_blind", "unit": "speech", "state": "blinded", "groups": ["v6_topic"], "sample": None},
        ]

    if a.requests:
        keep = {s.strip() for s in a.requests.split(",")}
        known = [r["name"] for r in REQUESTS]
        REQUESTS[:] = [r for r in REQUESTS if r["name"] in keep]   # plan_tasks reads this global
        if not REQUESTS:
            raise SystemExit(f"--requests matched nothing; known: {known}")

    model = a.model or prov.get("model") or spec.get("model", "jev-latest")
    key = os.environ.get(prov["key_env"], "")
    if not a.dry_run and not key:
        raise SystemExit(f"Set {prov['key_env']}, or pass --dry-run.")

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    questions = build_questions(spec)
    for request in REQUESTS:
        if not select(questions, request["groups"]):
            raise SystemExit(f"request {request['name']} selects no questions")
    # A questions_hash PER request subset: resume must not serve a positions answer for a
    # targets request, and a reworded rubric must invalidate only its own cache.
    # Patterns are in the hash too: a changed gate changes which questions a speech gets.
    qhash = {req["name"]: hashlib.md5(json.dumps(
        [select(questions, req["groups"]), spec.get("targets", {}).get("named_patterns")],
        sort_keys=True).encode()).hexdigest()[:12]
        for req in REQUESTS}
    target_prefixes = {p: f"{p}__" for p in spec.get("targets", {}).get("parties", {})}

    def trim_targets(qs: dict, text: str) -> tuple[dict, list]:
        """Drop target questions for parties the text does not name. No-op without named_patterns."""
        if not named:
            return qs, list(target_prefixes)
        asked = [p for p, rx in named.items() if rx.search(text)]
        drop = tuple(target_prefixes[p] for p in target_prefixes if p not in asked)
        return {k: v for k, v in qs.items() if not (drop and k.startswith(drop))}, asked

    speeches = pd.read_csv(a.speeches)
    speeches.drop(columns=["text"], errors="ignore").to_csv(out / "speeches.csv", index=False)
    interjections = pd.read_csv(a.interjections) if a.interjections else None

    roster: dict = {}
    if a.roster:
        rd = pd.read_csv(a.roster)
        roster = {sid: g[["name", "party"]].to_dict("records") for sid, g in rd.groupby("speech_id")}
    context: dict = {}
    if a.context:
        cd = pd.read_csv(a.context).set_index("speech_id")
        context = cd.to_dict("index")

    tasks = plan_tasks(speeches, interjections)

    raw = out / "raw_responses.jsonl"
    done = set()
    if raw.exists():
        with raw.open(encoding="utf-8") as fh:   # line by line: the full run's file is several GB
            for line in fh:
                if not line.strip():
                    continue
                r = json.loads(line)
                if r.get("questions_hash") == qhash.get(r.get("request")):
                    done.add((r["unit_id"], r["request"]))
    tasks = [t for t in tasks if (t["unit_id"], t["request"]["name"]) not in done]

    total = len(tasks)
    print(f"{len(questions)} questions compiled · {len(REQUESTS)} requests/unit · "
          f"{total} calls to make, {len(done)} already done · {a.workers} workers")
    if not total:
        print("nothing to do")
        return

    write_lock = threading.Lock()
    limiter = RateLimiter(a.rate or RATE_PER_MIN)
    stats = {"done": 0, "fail": 0, "in_tok": 0, "t0": time.monotonic(), "last": 0.0}

    def work(task: dict) -> dict:
        req = task["request"]
        qs = select(questions, req["groups"])
        st = assemble_state(req, task["row"], roster, context)
        qs, asked = trim_targets(qs, str(getattr(task["row"], "text", "")))
        limiter.acquire()
        resp = fake_answer(qs) if a.dry_run else ask_jev(st, qs, model, key)
        return {"unit_id": task["unit_id"], "request": req["name"], "state_profile": req["state"],
                "questions_hash": qhash[req["name"]], "provider": a.provider, "model_requested": model,
                "model_served": resp.get("model"), "accessed": time.strftime("%Y-%m-%d"),
                "targets_asked": asked, "response": resp}

    with raw.open("a", encoding="utf-8") as f, ThreadPoolExecutor(max_workers=a.workers) as ex:
        # In chunks: a future keeps its result, and a response is about 40 KB in memory, so submitting
        # 280,000 tasks at once would hold some 11 GB by the end of the run.
        for i in range(0, total, CHUNK):
            futs = [ex.submit(work, t) for t in tasks[i:i + CHUNK]]
            for fut in as_completed(futs):
                try:
                    rec = fut.result()
                except SystemExit:
                    raise
                except Exception as e:  # one bad unit must not sink the run; it stays un-done and resumes
                    stats["fail"] += 1
                    print(f"  FAIL: {e}")
                    continue
                with write_lock:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    f.flush()
                    stats["done"] += 1
                    stats["in_tok"] += (rec["response"].get("usage") or {}).get("input_tokens", 0)
                    _readout(stats, total)

    print(f"\nDone. {stats['done']}/{total} ok, {stats['fail']} failed. "
          f"{stats['in_tok']:,} input tokens, ~${stats['in_tok'] / 1e6 * (PRICE_PER_M_INPUT or 0):.2f} (0 = price unknown). Next: parse_answers.py")


def _readout(stats: dict, total: int) -> None:
    """A terminal status line roughly once a second: done, rate, fails, cost, ETA."""
    now = time.monotonic()
    if now - stats["last"] < 1.0 and stats["done"] < total:
        return
    stats["last"] = now
    elapsed = now - stats["t0"]
    rate = stats["done"] / elapsed * 60 if elapsed else 0
    left = total - stats["done"]
    eta = left / (rate / 60) if rate else 0
    cost = stats["in_tok"] / 1e6 * (PRICE_PER_M_INPUT or 0)
    print(f"\r  {stats['done']}/{total} · {rate:4.0f} req/min · {stats['fail']} fail · "
          f"${cost:5.2f} · ETA {eta/3600:4.1f}h", end="", flush=True)


if __name__ == "__main__":
    main()

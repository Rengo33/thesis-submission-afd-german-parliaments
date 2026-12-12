"""Trailing chair text and interposed questions in CPP-BT speeches.

CPP-BT's rede_text is one flat string without speaker markers. When the presiding officer speaks after a speech (closing
the debate, votes, results, roll-call lists, calling the next speaker), that text is appended to the speech. chair_cut()
finds where it starts; everything from there to the end is cut.

Rule
  P  procedural chair formulas, valid anywhere after word 30 (speakers do not use them about their own speech);
  F  formulas giving the floor, valid only in the last 60 words (a speaker can quote them mid-speech);
  F2 further calls of the next or last speaker, added to F with the same tail rule;
  the earliest valid match is the cut; it moves back to the start of its sentence if that is at most 8 words back
  ("Dann hat jetzt der Kollege ..."), then to the end of the speaker's last closing formula ("Vielen Dank.", "Danke
  schön.", ...) if that ends at most 100 words before the cut (chair preambles such as "Bevor wir ..." come before
  the first formula). Known loss: a sentence or two a speaker adds after the last thanks.
Interposed questions cannot be split off (no speaker markers); two flags instead:
  zq_request  the interjection column (rede_kommentare) records a request for an interposed question or remark;
  zq_opens    the first 40 words read like an interposed question or remark (the entry is the questioner's).
"""
import re
TITLE = (r"(?:Kollege|Kollegin|Abgeordnete[rn]?|Bundesminister(?:in)?|Bundeskanzlerin|Parlamentarische[rn]? Staatssekretär(?:in)?"
         r"|Staatsminister(?:in)?|Staatssekretär(?:in)?|Minister(?:in)?)")
# P: procedural chair formulas. They do not occur in a speaker's own text, so the cut is at the first one (after word 30).
P = [r"\b(?:Damit |Hiermit )?schließe ich die Aussprache\b", r"\bIch schließe die Aussprache\b",
     r"\bWeitere Wortmeldungen liegen (?:mir )?nicht vor\b",
     r"\bWir kommen (?:jetzt |nun |damit |zunächst |als Erstes )*zur? (?:Abstimmung|namentlichen Abstimmung|Abstimmungen)\b",
     r"\bBevor wir (?:jetzt |nun )?zu(?:r| den) Abstimmung(?:en)? kommen\b",
     r"\bWer stimmt (?:für|dafür|dagegen|gegen|diese[mnr]?)\b", r"\bWer enthält sich\b",
     r"\bInterfraktionell wird (?:vorgeschlagen|Überweisung)\b",
     r"\bIch rufe (?:jetzt |nun )?(?:den |die )?(?:Tagesordnungspunkt|Zusatzpunkt|Tagesordnungspunkte)\b",
     r"\bIch gebe (?:Ihnen )?das von (?:den|der) Schriftführer", r"\bAbgegebene Stimmen\b", r"\bEndgültiges Ergebnis\b",
     r"\bWir beginnen mit (?:der|einer) Frage\b", r"\bIch unterbreche die Sitzung\b", r"\bDie Sitzung ist (?:geschlossen|unterbrochen)\b"]
# F: floor-giving formulas. A speaker can quote them ("… hat der Kollege Herzog das Wort"), so they count only near the end.
F = [r"\bDas Wort hat (?:jetzt |nun |als nächste[rs]? |zunächst )?(?:der|die|das)\b",
     r"\b(?:hat|erhält) (?:jetzt |nun |als nächste[rs]? Redner(?:in)? |zunächst )*(?:der|die) " + TITLE + r"\b[^.!?]{0,120}?\bdas Wort\b",
     r"\b(?:Jetzt|Nun|Als Nächste[rs]?|Zunächst|Als letzte[rs]? Redner(?:in)?(?: in dieser Debatte)?) hat (?:jetzt |nun )?das Wort\b",
     r"\bIch erteile (?:jetzt |nun |zunächst |als nächste[rs]? Redner(?:in)? )?(?:das Wort|dem Kollegen|der Kollegin|dem Abgeordneten|der Abgeordneten|de[mr] Bundesminister|der Bundeskanzlerin|de[mr] (?:Parlamentarischen )?Staatssekretär|de[mr] Staatsminister)",
     r"\bNächste[rs]? Redner(?:in)? (?:ist|in (?:der|dieser) Debatte)",
     r"\bFür (?:die|den) [^.!?]{2,60} (?:hat|spricht) (?:jetzt |nun )?(?:der|die) " + TITLE + r"\b[^.!?]{0,80}?(?:das Wort)?[.!]"]
# F2: further calls of the next or last speaker ("Nächster Redner: X für die Linke.", "Das Wort hat Dr. X", "Als nächste
# Rednerin spricht die Kollegin X"). Same tail rule as F (last 60 words) and the same move back to the sentence start and
# the last closer.
NAME = r"(?:(?:Dr\.|Prof\.|Frau|Herr|Kollege|Kollegin)\s+)*[A-ZÄÖÜ][\w\-]+"
F += [r"\b[Nn]ächste[rnms]? Redner(?:in)?\b", r"\b[Nn]ächste Wortmeldung\b",
      r"\b[Ll]etzte[rnms]? Redner(?:in)? (?:in (?:der|dieser) (?:Debatte|Aussprache)|zu diesem|ist|spricht|hat|:)",
      r"\bist (?:der|die) Nächste\b",
      r"\b[Dd]as Wort hat (?:jetzt |nun |nunmehr )?" + NAME,
      r"\bhat (?:jetzt |nun |nunmehr )?das Wort (?:der|die) " + TITLE,
      r"\bspricht (?:jetzt |nun |nunmehr )?(?:der|die) " + TITLE,
      r"\b(?:Für|für) die [^.!?]{0,40}?(?:Fraktion|CDU/CSU|SPD|Linke|Grünen|FDP|AfD)[^.!?]{0,10}? (?:hat|spricht) [^.!?]{0,60}?(?:das Wort|Kollegin|Kollege|" + NAME + r")",
      r"\b[Dd]ann erteile ich\b",
      r"\berteile ich (?:jetzt |nun )?(?:als nächste[mrs]? Redner(?:in)? )?(?:das Wort|dem Kollegen|der Kollegin)"]
P_RE = re.compile("|".join(f"(?:{p})" for p in P)); F_RE = re.compile("|".join(f"(?:{p})" for p in F))
CLOSER = re.compile(r"(?:(?:Vielen|Herzlichen|Besten|Recht herzlichen) Dank(?: für Ihre Aufmerksamkeit)?|Danke(?: schön| sehr)?|Herzliches Dankeschön|Ich danke Ihnen(?: für Ihre Aufmerksamkeit)?)[.!]")
MIN_START, F_TAIL, BACK = 30, 60, 100     # words: no cut in the first 30; F only in the last 60; closer up to 100 words back

def wpos(t, i):
    return len(t[:i].split())

def chair_cut(t):
    """Return (index where the trailing chair text starts, rule) or (None, None)."""
    n = len(t.split()); cands = []
    for m in P_RE.finditer(t):
        if wpos(t, m.start()) >= MIN_START: cands.append((m.start(), "P")); break
    for m in F_RE.finditer(t):
        k = wpos(t, m.start())
        if k >= MIN_START and n - k <= F_TAIL: cands.append((m.start(), "F")); break
    if not cands: return None, None
    c, rule = min(cands)
    # start of the sentence that holds the formula ("Dann hat jetzt der Kollege …"), if at most 8 words back
    b = max(t.rfind(". ", 0, c), t.rfind("! ", 0, c), t.rfind("? ", 0, c))
    if b >= 0 and wpos(t, c) - wpos(t, b + 2) <= 8: c = b + 2
    # move back to the end of the speaker's last closing formula, if it is at most BACK words before the cut
    best = None
    for m in CLOSER.finditer(t, 0, c):
        if wpos(t, c) - wpos(t, m.end()) <= BACK: best = m.end()
    if best is not None and wpos(t, best) >= MIN_START and best < c: return best, rule + "+closer"
    return c, rule

ZQ_KOMMENTAR = re.compile(r"Zwischenfrage|Zwischenbemerkung")
ZQ_OPENS = re.compile(r"Zwischenfrage|Zwischenbemerkung|(?:Frage|Fragen) (?:zulassen|zugelassen|gestatten|gestattet|erlauben|erlaubt)"
                      r"|dass Sie (?:die|meine|eine|mir eine) (?:Zwischen)?[Ff]rage")


def zq_request(kommentare):
    return isinstance(kommentare, str) and bool(ZQ_KOMMENTAR.search(kommentare))


def zq_opens(text):
    return bool(ZQ_OPENS.search(" ".join(text.split()[:40])))

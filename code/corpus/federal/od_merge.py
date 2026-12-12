"""Turn Open Discourse speaker segments into speeches (one per speaker turn, as CPP-BT and the Landtag corpus).

OD splits a sitting at every change of speaker, the presiding officer included. A speech here is the main speaker's text
from the moment the chair gives the floor until the chair gives it to someone else. Interposed questions and remarks
(Zwischenfragen) become their own rows (segment = 'interposed') and the speaker's answer is added back to the speech,
as in the Landtag corpus. The chair's own text is never part of a speech.
"""
import re

FLOOR = re.compile(r"Kurzintervention|Erwiderung|[Dd]as Wort (?:hat|erhält|erteile|zu)|[Nn]ächste[rn]? Redne|[Ll]etzte[rn]? Redne"
                   r"|erteile ich .{0,80}?das Wort|hat .{0,80}?das Wort|erhält .{0,80}?das Wort|Ich rufe|[Zz]ur Beantwortung"
                   r"|[Zz]usatzfrage|[Nn]ächste Frage|Frage \d|[Ww]ortmeldung|spricht (?:jetzt |nun )?(?:der|die) ")
QUESTION = re.compile(r"Zwischenfrage|Zwischenbemerkung")      # "Zu einer Zwischenfrage hat X das Wort" keeps the speech open


def merge(segs):
    """segs: list of dicts with pid, pres (bool), txt, plus metadata; in sitting order. Returns list of speeches."""
    out, main, gap = [], None, []
    for s in segs:
        if s["pres"]:
            gap.append(s["txt"]); continue
        g = " ".join(gap)
        floor = bool(FLOOR.search(g)) and not QUESTION.search(g)
        if main is not None and s["pid"] == main["pid"] and not floor:
            main["txt"] += " " + s["txt"]; main["n_seg"] += 1
        elif main is not None and not floor:
            out.append(dict(s, segment="interposed", n_seg=1))
            continue                                   # gap keeps running: the answer goes back to main
        else:
            main = dict(s, segment="main", n_seg=1); out.append(main)
        gap = []
    return out


if __name__ == "__main__":
    P = lambda t: dict(pid=None, pres=True, txt=t)
    S = lambda pid, t: dict(pid=pid, pres=False, txt=t)
    o = merge([P("Das Wort hat der Kollege A."), S("a", "Rede eins."), P("Gestatten Sie eine Zwischenfrage des Kollegen B?"),
               S("a", "Ja."), S("b", "Frage?"), S("a", "Antwort."), P("Nächster Redner ist C."), S("c", "Rede zwei."),
               P("Zu einer Kurzintervention erhält D das Wort."), S("d", "Kurz."), S("c", "Erwiderung.")])
    assert [(x["pid"], x["segment"], x["txt"]) for x in o] == [
        ("a", "main", "Rede eins. Ja. Antwort."), ("b", "interposed", "Frage?"), ("c", "main", "Rede zwei."),
        ("d", "main", "Kurz."), ("c", "interposed", "Erwiderung.")], o
    print("ok")

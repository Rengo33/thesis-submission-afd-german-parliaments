#!/usr/bin/env python3
"""Audit and rebuild validation speech turns from traceable base corpus records.

Keeps all rows, including chairs, unknown speakers and interjections, until turns
have been reconstructed. The cache is local to this audit, never a model input.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import hashlib
import re
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

from config import SPEAKGER, PIPELINE
from speakger import DROP, OFFSET, official_dates
from build_validation_sample import analysis_states, quarter_index
from fix_speaker_labels import party_of, self_id

CALL = re.compile(r"\b(?:erteile|erhält|gebe|hat|haben|bekommt)\b.{0,180}?\b[Ww]ort\b|"
    r"\b[Ww]ort\s+(?:hat|erteile|erhält|bekommt)|(?:nächste[rn]?|[Nn]ächste[rn]?)\s+(?:Redner|Rednerin)|"
    r"\b[Ww]ort\b.{0,140}\b(?:erteile|erhält|gebe|bekommt|hat)\b|"
    r"(?:[Ff]ür die|[Ff]ür den)\s+.{0,70}?(?:spricht|nimmt.{0,20}Wort)|"
    r"(?:[Aa]ls [Nn]ächste[rn]?|[Jj]etzt|[Nn]un)\s+spricht|[Ii]ch bitte.{0,90}(?:Rednerpult|ans Pult)|"
    r"[Ss]chlusswort erhält|[Ss]chlusswort hat|hat sich.{0,80}zu Wort gemeldet|"
    r"[Ee]s folgt (?:jetzt|nun)|[Dd]er Abgeordnete.{0,100}setzt.{0,80}fort|"
    r"[Ff]ür die.{0,70}Fraktion jetzt|[Dd]as Wort geht|[Ff]rau Abgeordnete.{0,50}spricht|"
    r"\b(?:eingebracht|begründet|beantwortet|verlesen)\s+(?:vom|von)\b|"
    r"\brufe\b.{0,160}(?:Abgeordnet|Herrn|Frau|Kolleg).{0,100}\bauf\b")
QUESTION = re.compile(r"Zwischenfrage|Zwischenbemerkung|Kurzintervention|kurze? (?:Frage|Intervention)",re.I)
RESUME = re.compile(r"(?:fahren|setzen).{0,25}(?:fort|Rede)|(?:beantwort|antworten)|[Ss]ie (?:haben|behalten) (?:weiter|noch).*Wort")
THANK = re.compile(r"(?:Vielen|Herzlichen|Schönen|Besten)?\s*[Dd]ank(?:e|en)?(?:\s+schön)?.{0,20}(?:Herr|Frau|dem\s+(?:Herrn|Kollegen)|der\s+(?:Frau|Kollegin))")
PROC = re.compile(r"^(?:[–—\-]\s*)?(?:(?:[Vv]ielen|[Hh]erzlichen|[Ss]chönen|[Bb]esten)\s+)?"
    r"[Dd]anke?(?:\s+schön)?[,.! ]*(?:Herr|Frau|dem|der)|"
    r"^(?:[–—\-]\s*)?(?:Bitte\.?|Danke\.?|Ja\.?|Nein\.?)$|"
    r"\b(?:[Ii]ch|[Ww]ir) (?:rufe|rufen|komme|kommen|schliesse|schließen|eröffne|eröffnen).{0,80}"
    r"(?:Tagesordnung|Abstimmung|Sitzung|Aussprache|Beratung)|"
    r"(?:Redezeit|zur Geschäftsordnung|Beschlussfähigkeit|Wortmeldungen zum Bericht|Lassen Sie.{0,35}zu\?)")
SALUTATION = re.compile(r"^(?:[–—\-]\s*)?(?:(?:[Vv]ielen|[Hh]erzlichen|[Bb]esten)\s+Dank[^!?.]{0,30}[.!?]\s*[–—\-]?\s*|[Dd]anke\s+schön[,.! ]*[–—\-]?\s*)?(?:(?:[Ss]ehr geehrte|[Vv]erehrte)\s+)?(?:Herr|Frau)\s+(?:Präsident|Vizepräsident)")
PARTIES = {"CDU":r"\bCDU(?:[ -]?[Ff]raktion)?\b|\bCSU\b|Unionsfraktion", "SPD":r"\bSPD(?:[ -]?[Ff]raktion)?\b|[Ss]ozialdemokrat",
    "GRUENE":r"GRÜNE[N]?\b|Grünen\b|BÜNDNIS\s*90|Bündnis\s*90|Grünenfraktion",
    "LINKE":r"\bLINKE[N]?\b|\b(?:Die|die|der|den) Linke[n]?\b|Linksfraktion|\bPDS\b",
    "FDP":r"\bFDP(?:[ -]?[Ff]raktion)?\b|\bF\.D\.P\.|Freien? Demokrat", "AfD":r"\bAfD(?:[ -]?[Ff]raktion)?\b|Alternative für Deutschland",
    "PIRATEN":r"\bPIRATEN\b|Piratenfraktion", "SSW":r"\bSSW\b", "NPD":r"\bNPD\b",
    "FW":r"FREIEN? WÄHLER|Freien? Wähler|\bBVB\b"}


def norm(text):
    return " ".join(str(text).split())


def person_matches(text, roster):
    hits=[]
    for entry in roster:
        mp,name,last=entry[:3]
        sex=entry[3] if len(entry)>3 else ''
        full=re.search(r"(?<!\w)"+re.escape(name)+r"(?!\w)",text,re.I) if name else None
        match=full or (re.search(r"(?<!\w)"+re.escape(last)+r"(?!\w)",text,re.I) if last else None)
        if match:
            address=text[max(0,match.start()-35):match.start()]
            if re.search(r'\bFrau\b',address) and sex=='männlich':
                continue
            if re.search(r'\bHerrn?\b',address) and sex=='weiblich':
                continue
            hits.append((match.start(),bool(full),mp,name,match.end()))
    if not hits:
        return None
    # "Frey" inside "Reusch-Frey" must not outrank the longer surname.
    hits=[h for h in hits if not any(o[0]<=h[0] and o[4]>=h[4] and
           (o[4]-o[0])>(h[4]-h[0]) for o in hits)]
    latest=max(h[0] for h in hits)
    at=[h for h in hits if h[0]==latest]
    full=[h for h in at if h[1]]
    at=full or at
    return (at[0][2],at[0][3]) if len({h[2] for h in at})==1 else None


def call_details(text, roster):
    calls=list(CALL.finditer(text))
    if not calls:
        return None
    # Ignore outgoing-speaker thanks before the last incoming-speaker call.
    call=calls[-1]
    cut=max(text.rfind(' – ',0,call.start()), text.rfind('. ',0,call.start()))
    stop=re.search(r'(?<!Dr)(?<!Prof)(?<!Abg)\.\s',text[call.end():])
    end=call.end()+stop.start() if stop else len(text)
    clause=text[cut+3 if cut>=0 else 0:end]
    party_clause=clause
    preceding=text[cut+3 if cut>=0 else 0:call.start()]
    if re.search(r'Antrag|Antrages|Antrags|Anfrage|Drucksache|Gesetzentwurf',preceding):
        party_clause=text[call.start():end]
    person=person_matches(clause,roster)
    title=r"(?:Herrn?|Frau|Kolleg(?:e|en|in)|Abg\.|Abgeordnet(?:e|er|en)|\w*[Mm]inister(?:präsident)?(?:in)?|Senator(?:in)?|Fraktionsvorsitzende[mrn]?)"
    proper=r"[A-ZÄÖÜ][\wÄÖÜäöüßéèáÉÅåØø\-]+"
    hints=list(re.finditer(rf"(?:{title}\s+)+(?:(?:Dr|Prof)\.\s*)?({proper}(?:\s+(?:(?:von|van|der|de|zur|zu)\s+)*{proper}){{0,3}})(?!\w)",clause))
    hint=hints[-1].group(1) if hints else ''
    hint=re.split(r'\s+(?:von|aus|für)\s+(?:der|die|den)\s+',hint,maxsplit=1)[0]
    stops={'Bitte','Wort','Fraktion','Das','Die','Der','Für','Als','Jetzt','Herr','Frau','Kollege','Kollegin','Abg','Dr','Vielen','Danke','Ja','Nein','Meine','Sehr','Sie','Ich'}
    tokens=hint.split()
    for i,t in enumerate(tokens):
        if t in ('CDU','SPD','AfD','FDP','GRÜNE','GRÜNEN','LINKE','SSW','Fraktion','Bitte') or re.search(r'[Ff]raktion',t):
            tokens=tokens[:i];break
    while tokens and tokens[-1] in ('von','der','de','zur','zu','van'):
        tokens.pop()
    tokens=[t for t in tokens if t not in stops]
    hint=' '.join(tokens)
    if re.fullmatch(r'(?:\w*[Mm]inister(?:präsident)?(?:in)?|Senator(?:in)?|Präsident(?:in)?|Fraktionsvorsitzende[mrn]?)',hint):
        hint=''
    if person and hint:
        hint_last=hint.split()[-1].casefold().replace('-','')
        known_last=person[1].split()[-1].casefold().replace('-','')
        incompatible_full=(len(hint.split())>=2 and hint.casefold() not in person[1].casefold()
                           and person[1].casefold() not in hint.casefold())
        government_surname=(re.search(r'[Mm]inister|Senator',clause) is not None
                            and person[1].casefold() not in clause.casefold())
        if incompatible_full or government_surname or hint_last!=known_last:
            person=None
    parties=[p for p,pat in PARTIES.items() if re.search(pat,party_clause)]
    inline_header=bool(re.search(r'Abg\.[^:]{0,100}\([A-ZÄÖÜa-zäöüß /]{2,35}\)\s*(?:\*\))?\s*:',text))
    return {"text":text,"mp":None if person is None else person[0],
            "name":hint if person is None else person[1],
            "party":parties[0] if len(parties)==1 else "", "clause":clause,
            "inline_speech_header":inline_header}


def rebuild_state(state, cache, names):
    d=pd.read_pickle(Path(cache)/(state+'.pkl'))
    rows=[]; ledger=[]
    n_turn=0
    for (pe,se),g in d.groupby(['Period','Session'],sort=False):
        present=set(g.MPID)
        roster=[(mp,*values) for mp,values in names.items() if mp in present]
        chair_ids={int(r.MPID) for r in g.itertuples() if r.Chair==True and
                   CALL.search(norm(r.Speech))}
        raw_party={int(mp):Counter(party_of(p) for p in q.Party).most_common(1)[0][0]
                   for mp,q in g[(g.MPID>0)&(g.Interjection!=True)].groupby('MPID')}
        active=None; question=None; pending=None; question_pending=False; question_call=None; last_chair=''
        session_turns=[]

        def new_turn(r, call, kind='speech'):
            nonlocal n_turn
            n_turn+=1
            raw_mp=int(r.MPID)
            owner=call.get('mp') if call else None
            owner=raw_mp if owner is None else owner
            name=call.get('name','') if call else ''
            name=name or names.get(owner,('',''))[0]
            party=(call or {}).get('party','') or raw_party.get(owner,party_of(r.Party))
            header_name=norm(getattr(r,'Name','')) if pd.notna(getattr(r,'Name',None)) else ''
            primary_header=bool(header_name) and r.source_kind=='rebuilt_protocol'
            if primary_header:
                name=header_name
                party=party_of(r.Party)
            # Rebuilt protocols mark government members speaking in that role (minister, senator).
            government=bool(getattr(r,'Gov',False)==True) if r.source_kind=='rebuilt_protocol' else False
            t=dict(state=state,Period=int(pe),Session=int(se),date=str(r.Date),
                   turn_no=n_turn,speaker_mpid=owner,speaker_name=name,party=party,
                   party_basis='official_protocol_header' if primary_header else
                       'chair_call' if (call or {}).get('party') else 'corpus_speaker_mapping',
                   identity_basis='official_protocol_header' if primary_header else
                       'chair_named_call' if (call or {}).get('name') else 'first_raw_row',
                   start_call=(call or {}).get('text',''),start_clause=(call or {}).get('clause',(call or {}).get('text','')),end_call='',kind=kind,
                   parts=[],indices=[],raw_mps=[],raw_parties=[],issues=[],
                   date_basis=str(r.date_basis),date_source_url=str(r.date_source_url),government=government)
            if not call and not primary_header:
                t['issues'].append('no_explicit_start_call')
            if call and call.get('mp') is not None and call['mp']!=raw_mp:
                t['issues'].append('first_row_mpid_overridden_by_chair')
            if call and call.get('inline_speech_header'):
                t['issues'].append('unrecovered_inline_speech_start')
            if call and call.get('unrecovered_chair_content'):
                t['issues'].append('unrecovered_chair_content')
            session_turns.append(t)
            return t

        for r in g.itertuples():
            tx=norm(r.Speech) if pd.notna(r.Speech) else ''
            key=dict(state=state,Period=int(pe),Session=int(se),row_in_session=int(r.row_in_session),
                     source_file=r.source_file,source_row=int(r.source_row),source_kind=r.source_kind,
                     original_mpid=int(r.MPID),original_party=party_of(r.Party),
                     original_chair=bool(r.Chair),original_interjection=bool(r.Interjection),
                     word_count=len(tx.split()),row_sha256=hashlib.sha256(tx.encode()).hexdigest())
            if not tx:
                ledger.append(dict(key,role='empty',turn_no=0));continue
            if r.Interjection==True:
                ledger.append(dict(key,role='interjection',turn_no=0));continue
            call=call_details(tx,roster) if (r.Chair==True or len(tx.split())<160) else None
            is_proc=bool(PROC.search(tx))
            # A false Chair flag can persist through an entire minister's speech.
            # Preserve its content under an explicitly announced floor owner.
            pending_political=(pending is not None and int(r.MPID)!=pending.get('chair_mpid',-1))
            active_political=(active is not None and (int(r.MPID)==active['speaker_mpid']
                              or int(r.MPID) not in chair_ids))
            false_chair=(r.source_kind!='rebuilt_protocol' and r.Chair==True and not is_proc and not call
                         and (pending_political or active_political))
            chair=(r.Chair==True and not false_chair) or (call is not None and (is_proc or int(r.MPID) in chair_ids))
            if chair:
                last_chair=tx
                ledger.append(dict(key,role='chair',turn_no=0))
                if pending is not None and not call and not is_proc and len(tx.split())>=80:
                    pending['unrecovered_chair_content']=True
                if active is not None and QUESTION.search(tx) and not re.search(r'keine? Zwischenfrage|keine? Kurzintervention',tx,re.I):
                    question_pending=True
                    question_call=call
                    if active:
                        active['issues'].append('intervening_question')
                    continue
                if pending is not None and re.search(r'Entschuldigung|für das Protokoll|Korrektur',tx,re.I):
                    corrected=[p for p,pat in PARTIES.items() if re.search(pat,tx)]
                    if len(corrected)==1:
                        pending['party']=corrected[0]
                        pending['text']+=' [Chair correction:] '+tx
                    continue
                if RESUME.search(tx) and active:
                    question=None;question_pending=False
                    continue
                if THANK.search(tx) and active:
                    outgoing_turn=question if question is not None else active
                    thanks_text=tx[THANK.search(tx).start():]
                    thanks_text=re.split(r'(?<!Dr)(?<!Prof)\.\s|\s[–—]\s',thanks_text,maxsplit=1)[0]
                    outgoing=person_matches(thanks_text,roster)
                    outgoing_turn['end_call']=tx
                    if outgoing:
                        outgoing_turn['closing_mpid']=outgoing[0]
                        outgoing_turn['closing_name']=outgoing[1]
                    if outgoing and outgoing[0]!=outgoing_turn['speaker_mpid']:
                        if outgoing_turn['identity_basis']=='first_raw_row':
                            outgoing_turn['speaker_mpid']=outgoing[0]
                            outgoing_turn['speaker_name']=outgoing[1]
                            outgoing_turn['party']=raw_party.get(outgoing[0],'none')
                            outgoing_turn['identity_basis']='chair_named_closing'
                            outgoing_turn['issues'].append('identity_recovered_from_closing')
                        else:
                            outgoing_turn['issues'].append('closing_name_disagrees')
                if call:
                    call['chair_mpid']=int(r.MPID)
                    if question is not None and active is not None and call.get('mp')==active['speaker_mpid']:
                        question=None;question_pending=False;question_call=None
                        continue
                    if active and not active['end_call']:
                        active['end_call']=tx
                    pending=call;active=None;question=None;question_pending=False
                elif THANK.search(tx):
                    if question is not None:
                        question=None;question_pending=False;question_call=None
                    else:
                        active=None;question=None;question_pending=False
                continue
            # Some chambers announce turns without saying "das Wort" (e.g.
            # "Der Abgeordnete Beyer setzt für die FDP-Fraktion fort"). Require
            # agreement between the chair's named person and the next base row.
            if pending is None and last_chair and not question_pending:
                named=person_matches(last_chair,roster)
                if named and named[0]==int(r.MPID) and (active is None or named[0]!=active['speaker_mpid']):
                    part=[p for p,pat in PARTIES.items() if re.search(pat,last_chair)]
                    pending=dict(text=last_chair,mp=named[0],name=named[1],
                                 party=part[0] if len(part)==1 else '')
                    active=None
            last_chair=''
            header_name=norm(getattr(r,'Name','')) if pd.notna(getattr(r,'Name',None)) else ''
            if r.source_kind=='rebuilt_protocol' and header_name:
                # Rebuilt sittings name the speaker of every row in the protocol header and have
                # no MPIDs (all 0), so the MPID tests below cannot see a speaker change.
                if pending is not None or active is None:
                    active=new_turn(r,pending);pending=None;question=None;question_pending=False
                elif header_name==active['speaker_name']:
                    question=None;question_pending=False          # main speaker (again)
                elif question is not None and header_name==question['speaker_name']:
                    pass                                           # the intervention continues
                elif question_pending:
                    question=new_turn(r,question_call,'question')  # intervention inside a speech
                else:
                    active=new_turn(r,None);question=None          # next speaker, call not captured
            elif pending is not None or active is None:
                active=new_turn(r,pending);pending=None;question=None
            elif question_pending and int(r.MPID)!=active['speaker_mpid']:
                if question is None:
                    question=new_turn(r,question_call,'question')
                elif int(r.MPID)==active['speaker_mpid']:
                    question=None;question_pending=False
            elif question is not None and int(r.MPID)==active['speaker_mpid']:
                question=None;question_pending=False
            elif int(r.MPID)!=active['speaker_mpid'] and SALUTATION.search(tx):
                # A new formal address without a captured chair transfer is a boundary
                # uncertainty, never an automatic merge across two actual speakers.
                active['issues'].append('uncalled_speaker_change')
                active=new_turn(r,None);active['issues'].append('uncalled_speaker_change')
                question=None;question_pending=False
            target=question if question is not None else active
            target['parts'].append(tx);target['indices'].append(int(r.row_in_session))
            target['raw_mps'].append(int(r.MPID));target['raw_parties'].append(party_of(r.Party))
            if false_chair:
                target['issues'].append('recovered_false_chair_row')
            ledger.append(dict(key,role=target['kind'],turn_no=target['turn_no']))
        for t in session_turns:
            if not t['parts']:
                continue
            t['text']=norm(' '.join(t.pop('parts')))
            t['word_count']=len(t['text'].split())
            t['text_sha256']=hashlib.sha256(t['text'].encode()).hexdigest()
            t['speech_id']='R'+t['text_sha256'][:15].upper()
            t['source_row_count']=len(t['indices'])
            t['raw_mpid_count']=len(set(t['raw_mps']))
            t['raw_party_count']=len(set(t['raw_parties']))
            t['self_reference_party']=self_id(t['text'])
            t['issues']='|'.join(sorted(set(t['issues'])))
            t['source_rows']=json.dumps(t.pop('indices'))
            t['original_mpids']=json.dumps(sorted(set(t.pop('raw_mps'))))
            t['original_parties']=json.dumps(sorted(set(t.pop('raw_parties'))))
            rows.append(t)
    out=pd.DataFrame(rows)
    # Interventions are capped at a few minutes by the rules of procedure. A long "question" turn in
    # a rebuilt sitting is a full speech whose chair call mentioned a past intervention
    # ("Das war die Kurzintervention ... Herr Abg. Lippold, Sie haben das Wort").
    long_q=(out.kind=='question') & out.word_count.ge(400) & out.identity_basis.eq('official_protocol_header')
    out.loc[long_q,'kind']='speech'
    out.loc[long_q,'issues']=out.loc[long_q,'issues'].map(lambda x: '|'.join(filter(None,[x,'long_question_as_speech'])))
    # A term-wide consensus is only applied when explicit calls agree; conflicting
    # anchors are retained as unresolved, allowing real party changes to be audited.
    anchored=out[out.party_basis=='chair_call']
    votes=anchored.groupby(['Period','speaker_mpid']).party.agg(list).to_dict()
    for i,r in out.iterrows():
        vs=votes.get((r.Period,r.speaker_mpid),[])
        if r.party_basis not in ('chair_call','official_protocol_header') and len(vs)>=2 and len(set(vs))==1:
            out.at[i,'party']=vs[0];out.at[i,'party_basis']='consistent_chair_calls'
    out['party']=out.party.replace({'CSU':'CDU'})
    out['speaker_verified_in_call']=out.apply(lambda r:bool(r.speaker_name) and bool(r.start_clause)
        and (r.speaker_name.casefold() in r.start_clause.casefold() or
             bool(names.get(r.speaker_mpid,('',''))[1]) and
             names.get(r.speaker_mpid,('',''))[1].casefold() in r.start_clause.casefold()),axis=1)
    out['speaker_verified_in_closing']=out.apply(lambda r:pd.notna(r.get('closing_mpid'))
        and r.get('closing_mpid')==r.speaker_mpid,axis=1)
    out['self_reference_conflict']=out.self_reference_party.notna() & (out.self_reference_party!=out.party)
    out.to_pickle(Path(cache)/(state+'_turns.pkl'))
    pd.DataFrame(ledger).to_pickle(Path(cache)/(state+'_ledger.pkl'))
    stats=dict(state=state,turns=len(out),long_turns=int(out.word_count.ge(300).sum()),
               parties_long=out[out.word_count.ge(300)].party.value_counts().to_dict(),
               named_start_share=float(out[out.word_count.ge(300)].speaker_verified_in_call.mean()),
               long_self_conflicts=int(out[out.word_count.ge(300)].self_reference_conflict.sum()))
    return stats


# Known SpeakGer speaker-ID errors: (state, SpeakGer period, wrong MPID) -> (right MPID, Party).
# Bayern: Helga Schmitt-Bussinger (SPD, MPID 2095) carries Ulrich Singer's MPID 2305 (AfD, elected
# 2018) in period 18, likely a name match on "-Bussinger". Chair calls name her; 7 rows.
MPID_FIX = {("Bayern", 18, 2305): (2095, "['spd']")}


def cache_state(args):
    state, entry, cache, lo, hi = args
    cache = Path(cache)
    path = cache / (state + ".pkl")
    if path.exists():
        return state, "cached"
    off = pd.read_csv(PIPELINE / "spec/session_dates_official.csv")
    exact = {(r.state, int(r.term), int(r.session)): str(r.date) for r in off.itertuples()}
    urls = {(r.state, int(r.term), int(r.session)): str(r.url) for r in off.itertuples()}
    repaired = {k: str(v.date()) for k,v in official_dates().items()}
    rebuilt = PIPELINE / "data/rebuilt" / (state + ".csv")
    over = pd.read_csv(rebuilt, low_memory=False) if rebuilt.exists() else None
    replaced = {(int(p), int(s)) for p,s in zip(over.Period, over.Session)} if over is not None else set()
    replaced |= {(p,s) for st,p,s in DROP if st == state}
    frames = []
    for kind, source, chunks in [
        ("speakger", SPEAKGER / (state + ".csv"),
         pd.read_csv(SPEAKGER / (state + ".csv"), chunksize=100000, low_memory=False)),
        ("rebuilt_protocol", rebuilt, [] if over is None else [over])
    ]:
        for ch in chunks:
            ch = ch.copy()
            ch["source_row"] = ch.index
            if kind == "speakger":
                ch = ch[[(int(p),int(s)) not in replaced for p,s in zip(ch.Period,ch.Session)]]
                for (st, pe, wrong), (right, party) in MPID_FIX.items():
                    if st == state:
                        hit = (ch.Period == pe) & (pd.to_numeric(ch.MPID, errors="coerce") == wrong)
                        ch.loc[hit, ["MPID", "Party"]] = [right, party]
            if ch.empty:
                continue
            keys = [(state, int(p)-OFFSET.get(state,0), int(s)) for p,s in zip(ch.Period,ch.Session)]
            ch["date_original"] = ch.Date.astype(str)
            ch["Date"] = [repaired.get(k, str(dt)) for k,dt in zip(keys,ch.Date)]
            ch["date_basis"] = ["official_exact" if k in exact else "official_previous_session"
                if k in repaired else "rebuilt_protocol" if kind == "rebuilt_protocol" else "corpus"
                for k in keys]
            ch["date_source_url"] = [urls.get(k, "") for k in keys]
            dates = pd.to_datetime(ch.Date, errors="coerce")
            eq = dates.dt.year * 4 + (dates.dt.month - 1)//3 - quarter_index(entry)
            # Full corpus: a fixed date range; validation audit: event quarters -4..4.
            keep = dates.between(pd.Timestamp(lo), pd.Timestamp(hi)) if lo else eq.between(-4,4)
            ch = ch[keep].copy()
            if ch.empty:
                continue
            ch["event_quarter"] = eq.loc[ch.index].astype(int)
            ch["source_kind"] = kind
            ch["source_file"] = str(source)
            ch["state"] = state
            frames.append(ch)
    d = pd.concat(frames, ignore_index=True)
    d["row_in_session"] = d.groupby(["Period","Session"],sort=False).cumcount()
    d["MPID"] = pd.to_numeric(d.MPID,errors="coerce").fillna(0).astype(int)
    d.to_pickle(path)
    stats = {"state":state,"rows":len(d),"sessions":len(d[["Period","Session"]].drop_duplicates()),
             "date_basis_rows":d.date_basis.value_counts().to_dict(),
             "source_rows":d.source_kind.value_counts().to_dict()}
    (cache / (state + "_cache.json")).write_text(json.dumps(stats,ensure_ascii=False,indent=2)+"\n")
    return state, stats


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cache",type=Path,required=True)
    ap.add_argument("--states",nargs="*")
    ap.add_argument("--workers",type=int,default=2)
    ap.add_argument("--rebuild",action='store_true')
    ap.add_argument("--from",dest="lo",help="keep all rows from this date (YYYY-MM-DD) instead of event quarters -4..4")
    ap.add_argument("--to",dest="hi",help="last date kept with --from")
    a=ap.parse_args()
    entries={r["state"]:r["first_sitting"] for r in json.loads(
        (PIPELINE / "spec/afd_first_entry_register.json").read_text())["states"]}
    a.cache.mkdir(parents=True,exist_ok=True)
    states=a.states or analysis_states(entries)
    if a.rebuild:
        m=pd.read_csv(SPEAKGER/'all_mps_meta.csv',sep=';').fillna('')
        names={int(r.MPID):(str(r.Name),str(r.LastName) or str(r.Name).split()[-1],str(r.SexOrGender)) for r in m.itertuples()}
        with ProcessPoolExecutor(max_workers=a.workers) as pool:
            for stats in pool.map(rebuild_state,states,[a.cache]*len(states),[names]*len(states)):
                print(json.dumps(stats,ensure_ascii=False),flush=True)
        return
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for result in pool.map(cache_state,[(s,entries[s],str(a.cache),a.lo,a.hi) for s in states]):
            print(json.dumps(result,ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()

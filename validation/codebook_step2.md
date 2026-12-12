# Codierbogen: Validierung der Jev-Antworten (Fragenkatalog v6.7)

Die Fragen sind die des Jev-Fragenkatalogs v6.7, ins Deutsche übertragen. Feldnamen in code entsprechen den
Jev-Schlüsseln.

## Grundregeln

- Du siehst nur den Redetext. Nichts nachschlagen, auch nicht, wer spricht.
- Codiert wird, was die sprechende Person selbst vertritt. Zitate, die sie nicht übernimmt, zählen nicht.
- Richtung nie aus der (vermuteten) Partei ableiten, nur aus dem Inhalt.
- Antworten: 1 = ja, 0 = nein. Bei Unsicherheit trotzdem entscheiden und Sicherheit = 1 setzen.
- Zu einer 1 kann ein Schlüsselsatz wörtlich aus dem Text notiert werden. Er ist optional
  und empfohlen bei Ton ≥ 2 und bei Fallen.
- Jev-Antworten erst ansehen, wenn alle 160 Reden fertig sind.


## Teil A: Fragen zur ganzen Rede

A1 policy Konkrete Politik. Unterstützt oder lehnt die Person eine konkrete politische Maßnahme ab,
auch nur kurz?
Nicht: Sachberichte, Verfahren, Zeremoniell, Kompetenzangriffe ohne eigene Position.

A2 classifiable Links-rechts einordbar. Vertritt die Person eine Position, die sich mit dem Raster unten
einordnen lässt, auch nur kurz? Ein ausdrücklicher Mittelweg oder ausgewogene linke und rechte Positionen
zählen auch.
Für sich genommen weder links noch rechts: Geld und Personal, Effizienz, regionale Interessen, Umweltschutz,
Demokratie, Kritik an einer Partei. Es zählt die Politik, nicht die Partei oder das Thema.

| | Links | Rechts |

| Wirtschaft | Umverteilung, öffentliches Eigentum oder öffentliche Versorgung, Arbeitnehmerschutz | Markt, Privatisierung, weniger Umverteilung oder Steuern zugunsten privater Unternehmen |
| Gesellschaft | Gleichberechtigung und Inklusion, offenere Migrations- und Asylregeln oder mehr Rechte für Migranten, Bürgerrechte vor staatlichem Zwang | Ausgrenzung, traditionelle Hierarchie, restriktivere Migrations- und Asylregeln oder weniger Rechte für Migranten, Ordnung und Zwang vor Bürgerrechten |

A3 left_right Stufe 0–4. Nur wenn A2 = 1, sonst leer lassen. Anders als Jev nimmst du die Mitte nicht
als Platzhalter. Gewichte die eigenen Positionen über alle Themen nach ihrem inhaltlichen Gewicht und
gleiche gegenläufige Richtungen aus.

| Stufe | Beschreibung |

| 0 | Stark links: transformativer wirtschaftlicher Egalitarismus oder Gemeineigentum, oder eindeutig weitreichende Inklusion bzw. Bürgerrechte; klar über moderate Reform hinaus |
| 1 | Moderat links: schrittweise Umverteilung, öffentliche Versorgung für alle, Arbeitnehmerschutz, Gleichberechtigung/Inklusion, offenere Migrations- und Asylregeln, mehr Bürgerrechte |
| 2 | Mitte: ausdrücklicher Kompromiss, oder linke und rechte Positionen halten sich ungefähr die Waage |
| 3 | Moderat rechts: schrittweise Marktlösungen oder Privatisierung, weniger Umverteilung zugunsten von Unternehmen, restriktivere Migrations- und Asylregeln, Traditionalismus oder mehr Ordnung |
| 4 | Stark rechts: weitreichender Marktvorrang oder Rückbau der Umverteilung, oder eindeutig ausgrenzende, traditionell-hierarchische bzw. autoritäre Politik; über moderate Reform hinaus |

A4 mixed Gemischt. Vertritt die Person inhaltliche Positionen auf beiden Seiten des Rasters, auch wenn
eine Seite überwiegt? Zitate und vage Kompromissformeln zählen nicht.

A5 immigration_classifiable Migrationsposition. Vertritt die Person eine Richtung in der Migrations-,
Asyl-, Integrations- oder Einbürgerungspolitik: offener/mehr Rechte, restriktiver/weniger Rechte, oder
ausdrücklich beides?
Nicht: Sachberichte, Statistiken, Verwaltungs- oder Finanzierungsfragen, Migration nur erwähnt.

A6 immigration_position Stufe 0–4. Nur wenn A5 = 1, sonst leer lassen. Nur die Migrationspolitik zählt.

| Stufe | Beschreibung |

| 0 | Stark offen: Zuwanderung oder Asyl wesentlich öffnen, breite Bleiberechtsregelung, große Ausweitung der Rechte von Migranten |
| 1 | Moderat offen: leichterer Zugang oder Aufenthalt, schnellere Integration oder Einbürgerung, weniger oder ausgesetzte Abschiebungen, mehr Rechte im bestehenden System |
| 2 | Ausdrückliche Kombination: z. B. humanitärer Schutz und schnellere Abschiebung |
| 3 | Moderat restriktiv: strengere Asylverfahren, mehr oder schnellere Abschiebungen, stärkere Grenzkontrollen, strengere Integrations- oder Einbürgerungsbedingungen, weniger Leistungen für Migranten |
| 4 | Stark restriktiv: drastische Kürzung von Zuwanderung oder Asyl, Massenabschiebung, Abschaffung des Asylrechts, breiter Ausschluss von Migranten |

A7 democratic_camp Demokratisches Lager. Zieht die Person eine Grenze zwischen den demokratischen Parteien
und extremistischen bzw. antidemokratischen Kräften? Das gilt für Appelle an „alle Demokraten“ oder „die
demokratischen Parteien bzw. Fraktionen“, zusammenzustehen, für gemeinsame Positionen oder Anträge, die
ausdrücklich als demokratische Fraktionen vorgelegt werden, für Aufrufe, die Demokratie gegen ihre Feinde zu
verteidigen, und für die Weigerung, mit der AfD, der NPD oder anderen Kräften zusammenzuarbeiten oder sich auf sie
einzulassen, die die Person extremistisch oder antidemokratisch nennt.
Nicht: gewöhnliche Einladungen zur Zusammenarbeit in einer Sachfrage, parteiübergreifender Dank oder Lob,
Einigkeit in einer einzelnen Sachfrage, solange sie nicht gegen Extremisten gerichtet ist.

A8 government_criticism Regierungskritik. Kritisiert die Person die Landesregierung (bzw. den Senat),
einzelne Minister:innen/Senator:innen oder die Regierungskoalition, ob mit Parteinamen oder ohne?
Nicht: nur Bundesregierung, EU oder Kommunen.

A9 topic Hauptthema. Welches Thema nimmt den meisten Raum ein? Eine Auswahl:

budget_finance Haushalt, Steuern, Schulden, Kommunalfinanzen · economy_labour Wirtschaft, Arbeit, Löhne,
Tourismus, Handel · social_health Sozialleistungen, Armut, Rente, Pflege, Gesundheit, Behinderung ·
family_youth Familie, Kinder, Jugend, Kita, Gleichstellung · schools Schule, Lehrkräfte, Berufsschule ·
universities_science Hochschule, Forschung · immigration Migration, Asyl, Abschiebung, Integration,
Einbürgerung · police_justice Polizei, Kriminalität, Justiz, Strafvollzug, Verfassungsschutz, Extremismus ·
environment_energy Klima, Energie, Natur, Wasser, Abfall · transport_infrastructure Straße, Schiene,
ÖPNV, Breitband, Bauprojekte · agriculture_rural Landwirtschaft, Forst, Fischerei, Ernährung, ländlicher
Raum, Tierschutz · housing_urban Wohnen, Mieten, Stadtentwicklung · culture_media_religion Kultur, Medien,
Sport, Kirchen, Erinnerungskultur · institutions_administration Parlament, Ausschüsse, Petitionen, Wahlrecht,
Verfassung, Verwaltung, öffentlicher Dienst, Kommunen, Datenschutz, Transparenz · federal_eu Bund, andere
Länder, EU, Ost-West, Internationales · procedural_other inhaltliches Verfahren, Zeremonie, Abschied,
persönliche Erklärung, oder ein Thema außerhalb der Liste

A10 topic_any__ Weitere Themen. Alle Themen derselben Liste ankreuzen, die inhaltlich besprochen
werden, auch wenn ein anderes Thema dominiert. Das Hauptthema aus A9 gehört auch dazu. Bloße Erwähnungen zählen
nicht.
Sonderfälle: institutions_administration braucht eine echte Debatte über Institutionen. Einen Ausschuss zu
nennen oder einen Antrag zu erwähnen reicht nicht. procedural_other braucht ein ausgeführtes
Verfahrensargument, Grüße und Dank reichen nicht.

A11 confidence_1_3 Sicherheit Teil A. 1 = unsicher · 2 = eher sicher · 3 = sicher

Schlüsselsätze (optional): key_sentence_position für A2–A4, key_sentence_other für A1 und A5–A8.


## Teil B: Fragen je Partei

Nur für die Parteien in targets. Das sind die Parteien, deren Name, Kürzel oder Koalitionsbezeichnung
(„Rot-Grün“, „Jamaika-Koalition“ usw.) im Text vorkommt. Der Name im Text genügt aber noch nicht: Die Aussage
muss sich auch erkennbar auf diese Partei beziehen. Ein Personenname oder ein „Sie“ allein reicht nur, wenn der
Text die Partei eindeutig macht. Nicht raten.

Die Labels können sich überschneiden. Sie bilden keine Stufenleiter. Ob ein Vorwurf stimmt, spielt keine Rolle.

| Feld | Frage | Zählt nicht |

| B1 praise Lob | Lobt die Person die Partei, ihre Politiker oder ihre Politik, oder stimmt ihr zu? Gilt auch, wenn sie sie an anderer Stelle kritisiert. | Höflichkeiten, Dank an die Vorrednerin |
| B2 evaluation Bewertung | Äußert sie ein eigenes positives oder negatives Urteil über die Partei, ihre Politiker oder ihre Politik? | rein sachliche oder prozedurale Erwähnung |
| B3 policy_criticism Sachkritik | Lehnt sie eine bestimmte Politik, einen Vorschlag oder eine Entscheidung der Partei mit inhaltlichen Gründen ab, auch höflich? | bloße Gegenüberstellung von Prioritäten ohne Ablehnung |
| B4 performance_criticism Leistungskritik | Schreibt sie der Partei oder ihren Politikern Versagen, schlechte Leistung oder Inkompetenz zu? | |
| B5 integrity_accusation Integritätsvorwurf | Wirft sie Lüge, Täuschung, Heuchelei, Korruption oder bewusste Unredlichkeit vor? | Streit über Fakten, ein unbeabsichtigter Fehler |
| B6 insult Beleidigung | Richtet sie herabsetzende Bezeichnungen oder Beschimpfungen an die Partei oder ihre Politiker? | Sachkritik, Versagensvorwurf |
| B7 ridicule Spott | Verspottet oder verächtlicht sie die Partei oder ihre Politiker? | neutraler Witz, bloßer Widerspruch |
| B8 delegitimisation Delegitimierung | Spricht sie der Partei ausdrücklich die demokratische Legitimität oder das Recht auf Mitwirkung ab? | Kritik an verfassungswidriger Politik oder undemokratischem Verhalten; Weigerung zur Zusammenarbeit |
| B9 personal_abuse Persönliche Herabsetzung | Beschimpft sie Politiker der Partei oder gibt sie sie verächtlich der Lächerlichkeit preis? Entscheidend ist die Wortwahl. | Politikstreit, Leistungskritik, Täuschungsvorwurf ohne herabsetzende Wortwahl |
| B10 tone Ton 0–3 | Wie behandelt die Person die Partei? Gewertet wird die stärkste Äußerung, nicht der Durchschnitt. | |

Ton-Stufen

| Stufe | Beschreibung |

| 0 | Keine Kritik: keine oder neutrale Erwähnung, Lob, bloße Gegenüberstellung, Abstimmungs- oder Kooperationsankündigung |
| 1 | Kritik ohne Verachtung: an Politik, Vorschlägen, Entscheidungen, Leistung oder Bilanz; auch scharfe Versagenskritik und Rücktrittsforderungen wegen Leistung, solange die Wortwahl nicht herabsetzend ist |
| 2 | Verachtung oder Integritätsvorwurf: herabsetzender Spott, verächtlicher Sarkasmus, Vorwurf von Lüge, Täuschung, Heuchelei, Korruption oder Unredlichkeit |
| 3 | Beschimpfung: direkte Beleidigungen, herabsetzende Bezeichnungen, persönliche Herabsetzung. Rücktrittsforderung, Kompetenzkritik, Absage an Zusammenarbeit oder Delegitimierung reichen allein nicht |

Logik: Ist B2 = 0, sind B3–B9 = 0 und der Ton ist 0. Lob setzt eine Bewertung voraus: Ist B1 = 1, ist auch
B2 = 1. Für jede Partei gibt es eine Sicherheit (1–3). Ein Schlüsselsatz ist optional, empfohlen bei Ton ≥ 2 und
bei Fallen.

Typische Fallen, als trap_tags vermerken: zitiert (Beleidigung zitiert, um sie zu verurteilen) ·
verneinung („Ich will Sie nicht Lügner nennen, aber …“) · ironie · vertauscht (wer wirft wem was vor?) ·
adressat_unklar


## Ausgabe

Die Ausgabe sind zwei CSV-Dateien mit den Spalten der Vorlagen. Werte sind 1/0, Stufen als Zahl, leer
bedeutet „nicht zutreffend“. Mehrere trap_tags werden mit | getrennt. Bei Nachcodierungen ist
retest = 1, sonst 0.

- codes_speech_template.csv: eine Zeile pro Rede, Teil A
- codes_target_template.csv: eine Zeile pro Rede × Partei aus targets, Teil B

## Ankerbeispiele für den Ton (B10)

Diese Beispiele aus echten Reden legen die Grenze zwischen Stufe 1 und 2 fest.

Stufe 2: Verachtung oder Integritätsvorwurf. Auch Sarkasmus und Heuchelei-Vorwürfe gehören hierher, wenn sie nicht ausdrücklich „Lüge“ sagen:
- „Herzlichen Glückwunsch – Sie sind seit Jahrzehnten in Verantwortung –, dass Sie da endlich loslegen!“ (verächtlicher Sarkasmus)
- „Könnte das nicht nur daran liegen, dass Sie eine Werbeagentur aus Düsseldorf beschäftigen?“ (verächtlicher Sarkasmus)
- „Den Schaufensterantrag der AfD-Fraktion lehnen wir ab.“ (unterstellt Showpolitik statt ernster Absicht)
- „Dieser Vorstoß ist eiskalt berechnet … Fischen Sie nicht mit Ressentiments!“ (bewusste Unredlichkeit)
- „Wenn die Grünen eine solche Bilanz vorweisen können, können sie anfangen, uns zu belehren.“ (Heuchelei-Vorwurf)

Stufe 1: Kritik ohne Verachtung. Auch sehr harte Leistungs- und Versagenskritik bleibt Stufe 1, solange sie keine Unredlichkeit unterstellt und nicht herabsetzt:
- „Die Unfähigkeit, einen neuen Eröffnungstermin zu benennen, ist ein Offenbarungseid von Rot-Rot.“
- „Ihr eilig zusammengeschusterter, handwerklich unglaublich schlechter Zusatzantrag.“
- „Mit Ihrem Entschließungsantrag machen Sie deutlich, dass Sie Ihrem Modell selbst misstrauen.“

Faustregel: Geht es um Können (Versagen, Fehler, schlechte Arbeit), ist es Stufe 1. Geht es um Wollen oder Charakter (Täuschung, Show, Heuchelei, Berechnung) oder um Verachtung (Sarkasmus, Spott), ist es Stufe 2.

Teil B, Bezug auf die Partei (Erinnerung): Kritik an einer Koalition gilt für jede ihrer Parteien (Rot-Rot = SPD und Linke, Schwarz-Gelb = CDU und FDP, Rot-Grün = SPD und Grüne …). Kritik an „Sie“ zählt, wenn klar ist, welche Fraktion angesprochen ist. Eine Partei, die nur erwähnt wird (als Antragstellerin, als Vergleich, als eigene Koalitionspartnerin), wird nicht bewertet.

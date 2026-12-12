"""Table 30 (Appendix H.2) and the topic numbers of Section 4.3.3: change in left-right position by topic, established
parties, 2009-2013 to 2023-2026.

Speeches of the five established parties with a clear left-right position, by main topic. State parliaments: change of
the mean position per parliament and party (at least 10 such speeches in each period), averaged over the parties of a
parliament, then over parliaments with a t interval (none with fewer than three parliaments). Federal parliament: change
per party (at least 30 speeches in each period), averaged over the parties, normal interval from the speech-level
variances. Also the party detail behind the text: environment and energy in the state parliaments, internal security in
the federal parliament.
"""
import numpy as np
import pandas as pd
from scipy import stats

from common import FIVE, connect, write_table

TOPICS = {
    "immigration": "Immigration", "economy_labour": "Economy and labour", "environment_energy": "Environment and energy",
    "police_justice": "Internal security and justice", "housing_urban": "Housing and urban development",
    "institutions_administration": "Institutions and administration", "universities_science": "Universities and science",
    "federal_eu": "Federal and European affairs", "agriculture_rural": "Agriculture and rural areas", "budget_finance": "Budget and finance",
    "transport_infrastructure": "Transport and infrastructure", "social_health": "Social policy and health",
    "culture_media_religion": "Culture, media and religion", "schools": "Schools", "family_youth": "Family and youth",
}
MIN_STATE, MIN_FEDERAL = 10, 30

con = connect()
parties = ", ".join(f"'{p}'" for p in FIVE)
speeches = pd.read_sql(f"SELECT chamber, state, party, year, topic, lr FROM speech WHERE lr_ok = 1 AND party IN ({parties})", con)
speeches = speeches[(speeches.year <= 2013) | (speeches.year >= 2023)].assign(late=lambda d: d.year >= 2023)
state = speeches[speeches.chamber == "landtag"]
federal = speeches[speeches.chamber == "bundestag"]


def state_changes(subset, by):
    """Change per parliament and party for cells with MIN_STATE speeches in both periods."""
    cells = subset.groupby(by + ["state", "party", "late"]).lr.agg(["mean", "size"])
    means = cells[cells["size"] >= MIN_STATE]["mean"].unstack().dropna()
    return means[True] - means[False]


def federal_changes(subset, by):
    """Change per party and its variance for cells with MIN_FEDERAL speeches in both periods."""
    cells = subset.groupby(by + ["party", "late"]).lr.agg(["mean", "var", "size"])
    cells = cells[cells["size"] >= MIN_FEDERAL].unstack().dropna()
    change = cells["mean"][True] - cells["mean"][False]
    variance = cells["var"][True] / cells["size"][True] + cells["var"][False] / cells["size"][False]
    return pd.DataFrame({"change": change, "variance": variance})


rows = []
per_parliament = state_changes(state, ["topic"]).groupby(["topic", "state"]).mean()
per_party = federal_changes(federal, ["topic"])
for topic, name in TOPICS.items():
    values = per_parliament.loc[topic] if topic in per_parliament.index.get_level_values(0) else pd.Series(dtype=float)
    n = len(values)
    row = {"Topic": name, "State change": values.mean(), "State low": np.nan, "State high": np.nan, "Parliaments": n}
    if n >= 3:
        half = stats.t.ppf(0.975, n - 1) * values.std() / n ** 0.5
        row.update({"State low": values.mean() - half, "State high": values.mean() + half})
    else:
        row["State change"] = np.nan                      # "--": fewer than three parliaments
    federal_topic = per_party.loc[topic]
    half = 1.96 * federal_topic.variance.sum() ** 0.5 / len(federal_topic)
    row.update({"Federal change": federal_topic.change.mean(), "Federal low": federal_topic.change.mean() - half,
                "Federal high": federal_topic.change.mean() + half, "Parties": len(federal_topic)})
    rows.append(row)
table = pd.DataFrame(rows).round(2).to_string(index=False)

detail = []
environment = state_changes(state[state.topic == "environment_energy"], []).groupby("party").agg(["mean", "size"]).round(2)
detail.append(f"State parliaments, environment and energy, change by party (mean over parliaments):\n{environment.to_string()}")
security = federal_changes(federal[federal.topic == "police_justice"], []).round(2)
detail.append(f"Federal parliament, internal security and justice, change by party:\n{security.to_string()}")
write_table("tab29_topic_shift", table + "\n\n" + "\n\n".join(detail))

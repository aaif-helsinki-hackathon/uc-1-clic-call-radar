"""Checks for the parts of calls.py that decide what the app shows.

    uv run python test_calls.py
"""

import json
from datetime import date

from calls import _budget, _keep, _plain, _updates, normalise

TODAY = date(2026, 12, 3)

# Budget: only the topic's own rows count, not a sibling whose id starts the same.
table = json.dumps({"budgetTopicActionMap": {"1": [
    {"action": "X-01 - IA", "expectedGrants": 2, "minContribution": 4, "maxContribution": 5,
     "budgetYearMap": {"2027": "9"}},
    {"action": "X-011 - IA", "expectedGrants": 7, "budgetYearMap": {"2027": "100"}},
]}})
assert _budget(table, "X-01") == {
    "total": 9.0, "expected_grants": 2, "min_per_project": 4, "max_per_project": 5,
}
assert _budget("", "X-01") is None
assert _budget(table, "X-99") is None


def call(status, deadlines, text="x" * 300):
    return {"status": status, "deadlines": deadlines, "text": text}


# Filtering: stale "open" records and stubs go, recent closed calls stay.
assert _keep(call("open", ["2027-03-01"]), TODAY)
assert _keep(call("forthcoming", []), TODAY)
assert not _keep(call("open", ["2023-03-01"]), TODAY)
assert not _keep(call("open", ["2027-03-01"], text="stub"), TODAY)
assert _keep(call("closed", ["2026-09-01"]), TODAY)
assert not _keep(call("closed", ["2024-09-01"]), TODAY)
assert _keep(call("open", ["2026-01-01", "2027-01-01"]), TODAY)  # later cut-off still ahead

assert _plain("<p>Scope:</p><ul><li>a &amp; b</li></ul>") == "Scope:\na & b"

# Updates: newest first, at most three, empty and broken input tolerated.
notices = json.dumps([{"lastChangeDate": f"2026-0{m}-01T10:00:00", "content": f"<p>note {m}</p>"} for m in (1, 3, 2, 4)]
                     + [{"lastChangeDate": "2026-09-01", "content": "<p> </p>"}])
assert [n["date"] for n in _updates(notices)] == ["2026-04-01", "2026-03-01", "2026-02-01"]
assert _updates(notices)[0]["text"] == "note 4"
assert _updates("[]") == [] and _updates("") == [] and _updates("not json") == []

record = {
    "reference": "1TOPICSen",
    "url": "https://ec.europa.eu/info/funding-tenders/opportunities/data/topicDetails/X-01.json",
    "metadata": {
        "identifier": ["X-01"], "title": ["A topic"], "type": ["1"], "status": ["31094502"],
        "deadlineDate": ["2027-03-31T00:00:00.000+0000"], "descriptionByte": ["<p>Text</p>"],
        "budgetOverview": [table], "typesOfAction": ["IA", "IA"],
        "esDA_FirstIngestDate": ["2026-11-26T10:00:00.000+0100"], "deadlineModel": ["two-stage"],
    },
}
got = normalise(record)
assert got["id"] == "X-01" and got["status"] == "open" and got["programme"] == "X"
assert got["url"].endswith("/topic-details/X-01")  # the raw JSON link is replaced
assert got["deadlines"] == ["2027-03-31"] and got["action_type"] == "IA"
assert got["budget"]["total"] == 9.0
assert got["first_seen"] == "2026-11-26" and got["deadline_model"] == "two-stage" and got["updates"] == []

print("ok")

"""Fetch grant calls from the EU Funding & Tenders search API and normalise them.

    uv run python calls.py        # writes data/calls.json
"""

import html
import json
import re
from datetime import date, timedelta
from pathlib import Path

import requests

API = "https://api.tech.ec.europa.eu/search-api/prod/rest/search"
PORTAL = "https://ec.europa.eu/info/funding-tenders/opportunities/portal/screen/opportunities/topic-details/"
STATUS = {"31094501": "forthcoming", "31094502": "open", "31094503": "closed"}
GRANT_TYPES = ["1", "2", "8"]  # topics, prospects, cascade funding (0 = tenders, left out)
PAST_DAYS = 365
MIN_TEXT = 200  # shorter than this is an index stub with nothing to judge
CALLS_FILE = Path(__file__).parent / "data" / "calls.json"


def _search(statuses, page, sort=None):
    query = {"bool": {"must": [{"terms": {"type": GRANT_TYPES}}, {"terms": {"status": statuses}}]}}
    parts = {
        "query": (None, json.dumps(query), "application/json"),
        "languages": (None, '["en"]', "application/json"),
    }
    if sort:
        parts["sort"] = (None, json.dumps(sort), "application/json")
    params = {"apiKey": "SEDIA", "text": "***", "pageSize": 100, "pageNumber": page}
    response = requests.post(API, params=params, files=parts, timeout=120)
    response.raise_for_status()
    return response.json()["results"]


def _plain(markup):
    text = re.sub(r"<(br|/p|/li|/h\d|/div)[^>]*>", "\n", markup or "", flags=re.IGNORECASE)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = re.sub(r"[ \t\xa0]+", " ", text)
    return re.sub(r"\s*\n\s*", "\n", text).strip()


def _budget(raw, identifier):
    """The rows of the call-wide budget table that belong to this topic."""
    try:
        table = json.loads(raw)["budgetTopicActionMap"]
    except (ValueError, KeyError, TypeError):
        return None
    rows = [
        row
        for group in table.values()
        for row in group
        if row.get("action", "").split(" - ")[0].strip() == identifier
    ]
    if not rows:
        return None
    total = sum(float(v) for row in rows for v in (row.get("budgetYearMap") or {}).values() if v)
    return {
        "total": total or None,
        "expected_grants": sum(row.get("expectedGrants") or 0 for row in rows) or None,
        "min_per_project": min(row.get("minContribution") or 0 for row in rows) or None,
        "max_per_project": max(row.get("maxContribution") or 0 for row in rows) or None,
    }


def _updates(raw):
    """The portal's dated notices for a topic, newest first."""
    try:
        notices = json.loads(raw)
    except (ValueError, TypeError):
        return []
    found = [
        {"date": (n.get("lastChangeDate") or n.get("approvalDate") or "")[:10], "text": _plain(n.get("content"))[:700]}
        for n in notices
        if isinstance(n, dict) and _plain(n.get("content"))
    ]
    return sorted(found, key=lambda n: n["date"], reverse=True)[:3]


def normalise(record):
    meta = record["metadata"]

    def first(key):
        return (meta.get(key) or [""])[0]

    identifier = first("identifier")
    url = record["url"]
    if "topicDetails" in url and identifier:  # raw JSON link in the index, not a page
        url = PORTAL + identifier
    kinds = meta.get("typesOfAction") or []
    return {
        "id": identifier or record["reference"],
        "title": first("title") or record.get("summary", ""),
        "call_title": first("callTitle"),
        "programme": identifier.split("-")[0] if first("type") == "1" else "Cascade funding",
        "action_type": ", ".join(dict.fromkeys(kinds)),
        "status": STATUS.get(first("status"), "unknown"),
        "opens": first("startDate")[:10],
        "first_seen": first("esDA_FirstIngestDate")[:10],  # when the portal first listed it
        "deadline_model": first("deadlineModel"),  # single-stage, two-stage, multiple cut-off
        "updates": _updates(first("latestInfos")),
        "deadlines": sorted(d[:10] for d in meta.get("deadlineDate") or []),
        "url": url,
        "text": _plain(first("descriptionByte") or first("description")),
        "budget": _budget(first("budgetOverview"), identifier),
    }


def _keep(call, today):
    if len(call["text"]) < MIN_TEXT:
        return False
    last = call["deadlines"][-1] if call["deadlines"] else ""
    if call["status"] == "closed":
        return bool(last) and last >= str(today - timedelta(days=PAST_DAYS))
    # The index keeps years-old records marked open or forthcoming: drop them.
    return not last or last >= str(today)


def fetch_calls(today=None):
    today = today or date.today()
    cutoff = str(today - timedelta(days=PAST_DAYS))
    records = []
    for page in range(1, 100):
        batch = _search(["31094501", "31094502"], page)
        records += batch
        if len(batch) < 100:
            break
    # Closed calls run to 18,000: walk newest deadline first and stop past the cutoff.
    for page in range(1, 100):
        batch = _search(["31094503"], page, {"field": "deadlineDate", "order": "DESC"})
        records += batch
        newest = max((max(r["metadata"].get("deadlineDate") or [""])[:10] for r in batch), default="")
        if len(batch) < 100 or newest < cutoff:
            break
    calls = {}
    for call in map(normalise, records):
        if _keep(call, today) and len(call["text"]) > len(calls.get(call["id"], {}).get("text", "")):
            calls[call["id"]] = call
    return list(calls.values())


def load_calls():
    return json.loads(CALLS_FILE.read_text()) if CALLS_FILE.exists() else []


def refresh_calls():
    calls = fetch_calls()
    CALLS_FILE.parent.mkdir(exist_ok=True)
    CALLS_FILE.write_text(json.dumps(calls, ensure_ascii=False, indent=1))
    return calls


if __name__ == "__main__":
    from collections import Counter

    calls = refresh_calls()
    print(len(calls), "calls ->", CALLS_FILE)
    print(Counter(c["status"] for c in calls))
    print(Counter(c["programme"] for c in calls).most_common(12))
    print("with budget:", sum(bool(c["budget"]) for c in calls))

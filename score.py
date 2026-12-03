"""LLM judge: score each call 0-100 per theme with GAIK, with a reason and a source quote.

    uv run python score.py            # score calls not yet in data/scores.json
    uv run python score.py --limit 5  # only the first 5 of those
    uv run python score.py --all      # rescore everything (after editing themes.py)
"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from dotenv import load_dotenv
from gaik.operations import FieldDefinition, extract_fields

from calls import load_calls
from themes import CLIC_CONTEXT, THEMES

load_dotenv(Path(__file__).parent / ".env")
SCORES_FILE = Path(__file__).parent / "data" / "scores.json"
MAX_CHARS = 60_000  # longest call text is about 28,000; GAIK's own limit is 100,000
WORKERS = 8

INSTRUCTIONS = f"""You screen EU funding calls for CLIC Innovation.

{CLIC_CONTEXT}

Judge how relevant the funding call below is to each theme, on its content, not on keywords:
a call can be relevant without naming the theme, and can name a theme in passing without
being relevant.

Themes:
{chr(10).join(f"- {t['label']}: {t['definition']}" for t in THEMES.values())}

Score each theme from 0 to 100:
- 0: no connection.
- 1-25: the theme appears only in passing, or as a generic cross-cutting phrase.
- 26-50: the theme is a secondary aspect, or the call is open-topic and a project in the theme could fit.
- 51-75: the theme is a main subject of the call.
- 76-100: the theme is the main subject and the call matches the core topics listed for it.
A call whose subject belongs to a theme only in the broad sense, or falls under its "Not core"
list (for example device R&D for one generation technology with no system-integration
angle), scores at most 50 for that theme.
Score the themes independently; a call can score high on more than one.

For each reason, write one sentence that names what in the call makes it relevant, or says
plainly that nothing does. The quote for a score or reason is the passage of the call that
best supports it. The summary is two sentences on what the call funds."""

FIELDS = [
    f
    for key, theme in THEMES.items()
    for f in (
        FieldDefinition(name=f"{key}_score", type="int", required=True,
                        description=f"Relevance to {theme['label']}, 0 to 100."),
        FieldDefinition(name=f"{key}_reason", required=True,
                        description=f"One sentence: why the call is or is not relevant to {theme['label']}."),
    )
] + [FieldDefinition(name="summary", required=True, description="Two sentences on what the call funds.")]


def judge(call):
    text = f"{call['title']}\n{call['call_title']}\n{call['action_type']}\n\n{call['text']}"[:MAX_CHARS]
    values = {v.name: v for v in extract_fields(text, FIELDS, instructions=INSTRUCTIONS)}
    result = {"summary": values["summary"].value or "", "themes": {}}
    for key in THEMES:
        score, reason = values[f"{key}_score"], values[f"{key}_reason"]
        result["themes"][key] = {
            "score": max(0, min(100, int(score.value or 0))),
            "reason": reason.value or "",
            # GAIK only returns a quote that stands in the text word for word.
            "quote": reason.evidence or score.evidence,
        }
    return result


def load_scores():
    return json.loads(SCORES_FILE.read_text()) if SCORES_FILE.exists() else {}


def score_calls(calls, rescore=False, on_progress=None):
    """Judge the calls that have no score yet. Returns all scores, saved as it goes."""
    scores = {} if rescore else load_scores()
    todo = [c for c in calls if c["id"] not in scores]
    failed = 0
    with ThreadPoolExecutor(WORKERS) as pool:
        futures = {pool.submit(judge, call): call for call in todo}
        for done, future in enumerate(as_completed(futures), 1):
            call = futures[future]
            try:
                scores[call["id"]] = future.result()
            except Exception as error:  # one bad call must not lose the batch
                failed += 1
                print(f"failed {call['id']}: {error}", file=sys.stderr)
            if done % 20 == 0 or done == len(todo):
                SCORES_FILE.write_text(json.dumps(scores, ensure_ascii=False, indent=1))
            if on_progress:
                on_progress(done, len(todo))
    return scores, failed


if __name__ == "__main__":
    calls = load_calls()
    if "--limit" in sys.argv:
        done = load_scores()
        calls = [c for c in calls if c["id"] not in done][: int(sys.argv[sys.argv.index("--limit") + 1])]
    scores, failed = score_calls(
        calls,
        rescore="--all" in sys.argv,
        on_progress=lambda done, total: print(f"\r{done}/{total}", end="", flush=True),
    )
    print(f"\n{len(scores)} scored, {failed} failed -> {SCORES_FILE}")

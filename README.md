# EU call screener for CLIC Innovation

Finds open, upcoming and recently closed EU funding calls and ranks them by relevance to
CLIC Innovation's three themes: energy systems, circular economy and bioeconomy.
Built with the [GAIK toolkit](https://github.com/GAIK-project/gaik-toolkit).

## Run it

You need [uv](https://docs.astral.sh/uv/getting-started/installation/); it installs the
right Python version and the dependencies for you.

```bash
git clone https://github.com/aaif-helsinki-hackathon/uc-1-clic-call-radar.git
cd uc-1-clic-call-radar
uv sync
uv run python app.py
```

Then open <http://localhost:8765>. To use another port: `uv run python app.py 9000`.

**No key is needed to try it.** The repository includes the fetched calls and their
judgements (`data/`, 1,405 calls, fetched 3 December 2026), so ranking, filtering and the
dashboard work straight away.

A key is only needed for **Refresh from the EU portal**, which fetches the current calls
and judges the new ones with a language model:

```bash
cp .env.example .env        # then put an OpenAI API key in it
```

## How it works

1. **Fetch** (`calls.py`). Grant calls come from the public search API of the EU Funding &
   Tenders Portal: everything open or forthcoming, plus calls closed in the last 12 months.
   Stale index entries (marked open with a deadline years ago) and entries without a
   description are dropped. Each call keeps its title, deadlines, deadline model, link, text, the
   budget rows of its own topic, the date the portal first listed it and its latest updates.
2. **Judge** (`score.py`). Each call is read once by a language model through GAIK's
   `extract_fields`. For every theme it returns a score from 0 to 100, a one-sentence reason
   and a quote from the call text; GAIK only returns a quote that stands in the text word
   for word. The theme descriptions the judge works from are in `themes.py`, condensed from
   CLIC's own theme pages and research agendas (`research/clic-reference.md`).
3. **Rank** (`app.py`, `web/index.html`). A small local server hands the calls and saved
   scores to one web page, which ranks them in the browser, so moving a slider calls no
   model. The sliders set how much each selected theme counts and always add up to 100%.
   Each theme score is scaled by its weight relative to the heaviest theme, and the themes
   are then combined so that one strong match is enough and several lift the call further:
   `match = 1 - product(1 - weight/top weight x theme score/100)`. A call is shown when its
   match reaches the minimum set in the sidebar (40 by default).

## What the page offers

- **Calls**: the ranked list, with filters by type of action and "new in 30 days", and
  sorting by match, deadline, date first listed or budget. Each call opens in a side panel
  with its summary, budget, per-theme reasons and quotes, and the portal's latest updates.
- **Dashboard**: totals over the calls that pass the current criteria: funding on offer,
  expected grants, typical grant, deadlines per month, funding by theme, programme and
  type of action, and how the minimum match cuts the full set.

## Commands

```bash
uv run python calls.py           # fetch calls into data/calls.json
uv run python score.py           # judge calls that have no score yet
uv run python score.py --all     # judge everything again, after editing themes.py
uv run python test_calls.py      # checks for fetching and filtering
```

## Limits

- Scores are a model's judgement, not a calibrated measure; the reason and quote are there
  so an expert can check each one quickly.
- Budget and funding per project are shown where the portal provides them.
- Tenders are left out; only grants and cascade funding are fetched.

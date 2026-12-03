# EU call screener for CLIC Innovation

Finds open, upcoming and recently closed EU funding calls and ranks them by relevance to
CLIC Innovation's three themes: energy systems, circular economy and bioeconomy.
Built with the [GAIK toolkit](https://github.com/GAIK-project/gaik-toolkit).

## Run it

```bash
cp .env.example .env        # add an OpenAI key; only needed to judge new calls
uv sync
uv run python app.py     # then open http://localhost:8765
```

The repository ships with fetched calls and their judgements in `data/`, so the app works
straight away. **Refresh from the EU portal** in the sidebar fetches the current calls and
judges the ones that are new.

## Run it with Docker

Every merge to `main` publishes an image to GitHub's container registry.

```bash
docker run -d --name clic-call-radar --restart unless-stopped \
  -p 8765:8765 -v clic-radar-data:/app/data \
  ghcr.io/aaif-helsinki-hackathon/clic-call-radar:latest
```

- The volume keeps refreshed calls and scores when the container is replaced. Leave it
  out to always start from the data shipped in the image.
- To enable **Refresh from the EU portal**, add `-e LLM_PROVIDER=openai -e OPENAI_API_KEY=...`.
- The app has no login. Anyone who can reach the port can read it and, if a key is set,
  start a refresh that spends model calls. Put it behind a private network or a proxy
  with authentication.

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

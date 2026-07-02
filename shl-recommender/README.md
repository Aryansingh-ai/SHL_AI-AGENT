# SHL Conversational Assessment Recommender

Stateless FastAPI service for helping hiring managers choose SHL individual test solutions.

## Setup

```bash
pip install -r requirements.txt
```

## Run

```bash
uvicorn main:app --reload
```

## Endpoints

- `GET /health`
- `POST /chat`

## Scrape catalog

```bash
python scraper.py
```

The scraper writes `data/catalog.json`, which is the only source of truth for recommendations.

## Evaluation

```bash
python eval/run_traces.py
python eval/groundedness_check.py
python eval/behavior_probes.py
```

## Deployment

Build the Docker image and deploy it to a free-tier container host such as Render.

Cold-start latency should be reported after deployment; allow up to 2 minutes for `/health` after a cold start.

## Approach notes

Fill in the approach document with:

- retrieval design and why it was chosen
- prompt strategy
- evaluation results
- probe outcomes
- limitations and failure cases
- tools used in development

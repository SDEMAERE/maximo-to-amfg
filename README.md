# maximo-to-amfg

Python microservice that polls **Maximo** for work orders and pushes them to **AMFG**.

## Workflow

| Phase | `ENVIRONMENT` | `DRY_RUN` | Effect |
|-------|--------------|-----------|--------|
| Validate | `qa` | `true` | Pull from Maximo QA, parse & log — nothing sent to AMFG |
| Go-live | `prod` | `false` | Pull from Maximo Prod, push to AMFG |

## Structure

```
maximo-to-amfg/
├── src/
│   ├── config.py          # Settings loaded from environment / .env
│   ├── main.py            # Entry point — polling loop
│   ├── maximo/
│   │   └── client.py      # Maximo REST API client
│   ├── amfg/
│   │   └── client.py      # AMFG API client
│   └── sync/
│       └── handler.py     # Transform + sync logic
├── tests/
├── .env.example
├── requirements.txt
└── Dockerfile
```

## Getting started

```bash
cp .env.example .env
# fill in MAXIMO_QA_* credentials, leave ENVIRONMENT=qa and DRY_RUN=true

pip install -r requirements.txt
python -m src.main
```

## Docker

```bash
docker build -t maximo-to-amfg .
# QA dry-run
docker run --env-file .env maximo-to-amfg
# Production
docker run -e ENVIRONMENT=prod -e DRY_RUN=false --env-file .env maximo-to-amfg
```

## Configuration

| Variable | Description | Default |
|---|---|---|
| `ENVIRONMENT` | Active environment: `qa` or `prod` | `qa` |
| `MAXIMO_QA_BASE_URL` | Maximo QA base URL | — |
| `MAXIMO_QA_API_KEY` | Maximo QA API key | — |
| `MAXIMO_PROD_BASE_URL` | Maximo Prod base URL | — |
| `MAXIMO_PROD_API_KEY` | Maximo Prod API key | — |
| `AMFG_BASE_URL` | AMFG instance base URL | — |
| `AMFG_API_KEY` | AMFG API key | — |
| `DRY_RUN` | Parse only, skip AMFG push | `true` |
| `POLL_INTERVAL_SECONDS` | Seconds between sync runs | `60` |
| `LOG_LEVEL` | Logging level | `INFO` |


```
maximo-to-amfg/
├── src/
│   ├── config.py          # Settings loaded from environment / .env
│   ├── main.py            # Entry point — polling loop
│   ├── maximo/
│   │   └── client.py      # Maximo REST API client
│   ├── amfg/
│   │   └── client.py      # AMFG API client
│   └── sync/
│       └── handler.py     # Transform + sync logic
├── tests/
├── .env.example
├── requirements.txt
└── Dockerfile
```

## Getting started

```bash
cp .env.example .env
# fill in MAXIMO_* and AMFG_* values

pip install -r requirements.txt
python -m src.main
```

## Docker

```bash
docker build -t maximo-to-amfg .
docker run --env-file .env maximo-to-amfg
```

## Configuration

| Variable | Description | Default |
|---|---|---|
| `MAXIMO_BASE_URL` | Maximo instance base URL | — |
| `MAXIMO_API_KEY` | Maximo API key | — |
| `AMFG_BASE_URL` | AMFG instance base URL | — |
| `AMFG_API_KEY` | AMFG API key | — |
| `POLL_INTERVAL_SECONDS` | Seconds between sync runs | `60` |
| `LOG_LEVEL` | Logging level | `INFO` |

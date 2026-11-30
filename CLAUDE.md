# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

A small technical assessment: collect weather data from the OpenWeather API, store it in one PostgreSQL table, and expose it through a read-only REST API. Python 3.13, Django 5.2 LTS, DRF, drf-spectacular, pytest-django.

Code comments and user-facing strings are in Portuguese (`LANGUAGE_CODE = "pt-br"`).

## Working agreement

- The author writes the model, the OpenWeather client, the collection command, the serializers, the views, the routes and the tests. Review and explain these; do not write them unless asked.
- Claude may set up the project structure, Django configuration, Docker files and agent definitions.
- Commit, push or create the GitHub repository only when asked.
- Never open, print or commit `.env`, which holds the API key. `.env.example` is the versioned template.

## Deliverables

A GitHub repository with the source code, a Docker environment containing the API and the database, API documentation (Swagger), and a `README.md` in Portuguese covering setup, execution and remote access to the data. Evaluation covers code clarity, Git organization, documentation, table design and a reproducible Docker setup.

## Commands

```bash
uv venv --python 3.13 && source .venv/bin/activate
uv pip install -r requirements-dev.txt

python manage.py check
python manage.py makemigrations weather
python manage.py migrate
python manage.py collect_weather   # needs a real API key
python manage.py runserver 8001    # 8000 is taken by the Compose API

pytest
pytest path/to/test_file.py::test_name
```

`pytest.ini` sets `DJANGO_SETTINGS_MODULE` and collects tests from `tests/`.

Lint and format with Ruff (configured in `ruff.toml`):

```bash
ruff check .
ruff format            # apply
ruff format --check .  # verify only
```

PostgreSQL must be running for migrations and database tests. The defaults are `localhost:5433` (not 5432) with database, user and password all `weather`. `docker compose up -d --wait db` starts only the database; `docker compose up --build` starts the database and the API (which runs `migrate` and then gunicorn). The image holds a copy of the code, so rebuild after any change, including edits to `cities.json`.

## Configuration

`config/settings.py` loads `.env` through python-dotenv; variables already set in the environment take priority. It reads `DJANGO_SECRET_KEY`, `DJANGO_DEBUG` (only `"1"` enables it; off by default), `DJANGO_ALLOWED_HOSTS` (comma-separated), `OPENWEATHER_API_KEY` and `POSTGRES_{DB,USER,PASSWORD,HOST,PORT}`.

## Architecture

Everything lives in the single `weather` app. Data is collected by a command and the API only reads the database; no request calls OpenWeather. Keep these responsibilities separate, without repository or factory layers the scope does not justify.

1. **Collection** (`management/commands/collect_weather.py`): takes no arguments. It fails early without an API key, then reads the cities through `services/cities.py` from `data/cities.json` (only `name` and `country` are used; `state` is informational). For each city, `services/openweather.py` fetches (`fetch_weather`) and converts (`parse_weather`) the response, and the command stores it with `get_or_create` on (`city_id`, `measured_at`). `OpenWeatherError`, `IntegrityError` and `DataError` count as a failure of that city only; other database errors abort. Any failure ends in a non-zero exit code.
2. **Model** (`models.py`): one `WeatherReading` table. Temperature, humidity and pressure are `DecimalField`s with two places, rounded half up in `parse_weather`. A unique constraint and range check constraints protect the data. The table keeps history, ordered by `city_id`, newest first.
3. **API** (`views.py`, `serializers.py`, `urls.py`): a read-only ViewSet at `/api/weather-readings/`. The list accepts `city` (case-insensitive, accent-sensitive), `start_date` and `end_date` (inclusive local days), validated by `WeatherReadingFilterSerializer`; the detail ignores them. The OpenAPI schema is at `/api/schema/` and Swagger UI at `/api/docs/`.

Global DRF settings apply JSON-only rendering (no browsable API), page-number pagination (20 per page, so querysets need a stable ordering), no authentication and decimals rendered as numbers. `TEMPLATES` exists only for the Swagger page. There is no admin, and no session or auth middleware.

## Requirements for new code

- Repeating a collection must not duplicate records; enforce this with database constraints.
- Datetimes are timezone-aware (`USE_TZ`, `America/Sao_Paulo`).
- API filters validate their input.
- HTTP calls set a timeout, check the response status, and handle unexpected response shapes.
- The OpenWeather API key travels in the URL, and `requests` exception messages (including the one from `raise_for_status`) can contain that URL. Catch them in the client and raise a domain error without the URL, using `from None`; never log the original exception. Retries or `urllib3` DEBUG logging would also expose it. Parse errors carry no URL and keep their cause.
- Tests run against PostgreSQL, make no real network calls and need no API key: an autouse fixture in `tests/conftest.py` sets a fake key and blocks `requests`. Tests for key leaks must check the formatted traceback, not only the message. Keep coverage of client success, 401, 404, timeout and incomplete response; repeated collection; and API list, detail, filters, invalid parameters, pagination and 404.

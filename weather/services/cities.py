import json
from pathlib import Path

CITIES_FILE = Path(__file__).parent.parent / "data" / "cities.json"


class CitiesFileError(Exception):
    """Erro ao ler o arquivo de cidades."""


def load_cities(path: Path) -> list[str]:
    try:
        content = path.read_text(encoding="utf-8")
        cities = [
            f"{city['name']},{city['country']}"
            for city in json.loads(content)["cities"]
        ]
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise CitiesFileError(
            f"Erro ao ler o arquivo de cidades {path}: {error!r}"
        ) from error

    if not cities:
        raise CitiesFileError(f"Nenhuma cidade no arquivo: {path}")

    return cities

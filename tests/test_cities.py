import pytest

from weather.services.cities import CitiesFileError, load_cities


def test_load_cities_returns_queries(tmp_path):
    path = tmp_path / "cities.json"
    path.write_text(
        '{"cities": [{"name": "São Paulo", "state": "SP", "country": "BR"}]}',
        encoding="utf-8",
    )

    assert load_cities(path) == ["São Paulo,BR"]


@pytest.mark.parametrize(
    "content",
    [
        "{",  # JSON incompleto
        "[]",  # raiz com tipo errado
        "{}",  # sem a chave "cities"
        '{"cities": null}',
        '{"cities": [{"name": "Curitiba"}]}',  # sem "country"
        '{"cities": ["Curitiba"]}',  # item com tipo errado
    ],
)
def test_load_cities_rejects_malformed_file(tmp_path, content):
    path = tmp_path / "cities.json"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(CitiesFileError, match="Erro ao ler"):
        load_cities(path)


def test_load_cities_rejects_empty_list(tmp_path):
    path = tmp_path / "cities.json"
    path.write_text('{"cities": []}', encoding="utf-8")

    with pytest.raises(CitiesFileError, match="Nenhuma cidade"):
        load_cities(path)


def test_load_cities_rejects_missing_file(tmp_path):
    with pytest.raises(CitiesFileError, match="FileNotFoundError"):
        load_cities(tmp_path / "inexistente.json")

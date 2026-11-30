# API de dados climáticos

Coleta o clima das 27 capitais brasileiras na [OpenWeather](https://openweathermap.org/current),
armazena as medições em PostgreSQL e as disponibiliza em uma API REST somente leitura,
documentada com Swagger.

```
collect_weather ──GET──▶ OpenWeather
       │
       ▼
   PostgreSQL ◀── API REST ◀── cliente
```

A coleta é feita por um comando. A API consulta apenas o banco e não chama a
OpenWeather a cada requisição.

**Tecnologias:** Python 3.13, Django 5.2 LTS, Django REST Framework, drf-spectacular,
PostgreSQL 16, Docker Compose, pytest e Ruff.

## Pré-requisitos

- Docker com o plugin Docker Compose.
- Uma chave da API da OpenWeather (o plano gratuito é suficiente).
- Python 3.13, apenas para executar fora do Docker ou rodar os testes.

### Como obter a chave

1. Crie uma conta em <https://home.openweathermap.org/users/sign_up> e confirme o e-mail.
2. Copie a chave em <https://home.openweathermap.org/api_keys>.

Uma chave recém-criada pode levar algum tempo para ser ativada. Até lá, a OpenWeather
responde com status `401`.

## Execução com Docker

**1. Crie o arquivo de configuração** e preencha `OPENWEATHER_API_KEY`:

```bash
cp .env.example .env
```

O `.env` contém a chave e não é versionado.

**2. Suba o banco e a API.** As migrações são aplicadas automaticamente:

```bash
docker compose up -d --build
```

**3. Colete os dados.** O banco começa vazio:

```bash
docker compose exec api python manage.py collect_weather
```

**4. Consulte:**

| Recurso | Endereço |
|---|---|
| Swagger | <http://localhost:8000/api/docs/> |
| Leituras | <http://localhost:8000/api/weather-readings/> |
| Schema OpenAPI | <http://localhost:8000/api/schema/> |

A página do Swagger carrega seus arquivos de uma CDN, portanto precisa de acesso à internet.

Para encerrar, use `docker compose down`. Os dados permanecem no volume do PostgreSQL;
`docker compose down -v` também os apaga.

## Configuração

Variáveis lidas do `.env`:

| Variável | Descrição | Padrão |
|---|---|---|
| `OPENWEATHER_API_KEY` | chave da OpenWeather (obrigatória na coleta) | vazio |
| `DJANGO_SECRET_KEY` | chave secreta do Django | valor apenas para desenvolvimento |
| `DJANGO_DEBUG` | `1` ativa o modo de depuração | `0` |
| `DJANGO_ALLOWED_HOSTS` | endereços aceitos, separados por vírgula | `localhost,127.0.0.1` |
| `POSTGRES_DB` | nome do banco | `weather` |
| `POSTGRES_USER` | usuário do banco | `weather` |
| `POSTGRES_PASSWORD` | senha do banco | `weather` |
| `POSTGRES_HOST` | servidor do banco, fora do Docker | `localhost` |
| `POSTGRES_PORT` | porta do banco, fora do Docker | `5433` |

O banco do Docker é publicado na porta **5433** do computador para não conflitar com um
PostgreSQL já instalado. Dentro do Compose, a API usa `db:5432`.

## Coleta de dados

```bash
docker compose exec api python manage.py collect_weather
```

Saída:

```
criada: Cuiabá em 30/11/2026 15:00
já existia: Teresina em 30/11/2026 15:02
```

- Cada execução faz uma requisição por cidade.
- Uma medição já armazenada não é gravada de novo.
- A falha em uma cidade não interrompe as demais. Ao final, o comando termina com
  código diferente de zero e informa a quantidade de falhas.
- A coleta é manual. Para formar um histórico, o comando pode ser agendado (com `cron`,
  por exemplo).

### Lista de cidades

As cidades ficam em [`weather/data/cities.json`](weather/data/cities.json):

```json
{
    "cities": [
        { "name": "Cuiabá", "state": "MT", "country": "BR" }
    ]
}
```

A busca usa `name` e `country`. O campo `state` é apenas informativo: ao incluir uma
cidade com nome repetido no Brasil, confira se a leitura retornada é a esperada.
Depois de editar o arquivo, reconstrua a imagem com `docker compose up -d --build`.

## API

| Método e rota | Descrição |
|---|---|
| `GET /api/weather-readings/` | lista as leituras, com filtros e paginação |
| `GET /api/weather-readings/{id}/` | detalha uma leitura |

A API é pública e somente leitura: outros métodos retornam `405`.

### Filtros e paginação

Todos os parâmetros são opcionais e podem ser combinados.

| Parâmetro | Descrição |
|---|---|
| `city` | nome da cidade. Ignora maiúsculas, mas **considera acentos** |
| `start_date` | data inicial, no formato `AAAA-MM-DD` (inclusive) |
| `end_date` | data final, no formato `AAAA-MM-DD` (inclusive) |
| `page` | número da página, com 20 leituras por página |

As datas se referem ao momento da medição no horário de Brasília
(`America/Sao_Paulo`), inclusive para cidades de outros fusos.

As leituras são agrupadas por cidade (ordem do `city_id`), da mais recente para a mais
antiga. A mesma cidade aparece várias vezes, pois a API retorna o histórico.

### Exemplos

```bash
# Todas as leituras
curl "http://localhost:8000/api/weather-readings/"

# Cidade com espaço ou acento
curl --get "http://localhost:8000/api/weather-readings/" \
  --data-urlencode "city=São Paulo"

# Cidade e período
curl --get "http://localhost:8000/api/weather-readings/" \
  --data-urlencode "city=Cuiabá" \
  --data-urlencode "start_date=2026-11-30" \
  --data-urlencode "end_date=2026-11-30"

# Uma leitura
curl "http://localhost:8000/api/weather-readings/1/"
```

Resposta da listagem:

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 34,
      "city_id": 3465038,
      "city_name": "Cuiabá",
      "country": "BR",
      "temperature": 33.96,
      "humidity": 59.0,
      "pressure": 1011.0,
      "measured_at": "2026-11-30T15:00:01-03:00",
      "collected_at": "2026-11-30T15:02:23.846618-03:00"
    }
  ]
}
```

Temperatura em °C, umidade em % e pressão em hPa.

| Status | Quando |
|---|---|
| `200` | consulta válida, mesmo sem resultados |
| `400` | data em formato inválido ou `start_date` depois de `end_date` |
| `404` | leitura ou página inexistente |

## Acesso remoto

A API é publicada na porta `8000` em todas as interfaces do servidor. Para acessá-la
de outro computador:

1. Inclua o IP ou o domínio do servidor no `.env`:

   ```
   DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,192.168.0.10
   ```

2. Aplique a configuração:

   ```bash
   docker compose up -d
   ```

3. Libere a porta `8000` no firewall, se necessário.

4. Acesse `http://192.168.0.10:8000/api/docs/`, trocando o IP pelo do servidor.

O banco aceita conexões apenas do próprio servidor (`127.0.0.1:5433`). Como a API não
tem autenticação nem HTTPS, essa configuração é adequada a uma rede de confiança. Para
exposição na internet, seriam necessários HTTPS, autenticação, limite de requisições e
uma `DJANGO_SECRET_KEY` própria.

## Desenvolvimento local e testes

Com o `.env` criado, execute o banco no Docker e o Django no computador:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

docker compose up -d --wait db
python manage.py migrate
python manage.py collect_weather
python manage.py runserver 8001
```

A porta `8001` evita conflito com a API do Docker. O Swagger fica em
<http://localhost:8001/api/docs/>.

Testes e verificações:

```bash
pytest
ruff check .
ruff format --check .
```

Os testes usam um banco PostgreSQL próprio, portanto o serviço `db` precisa estar em
execução. Eles não fazem chamadas à OpenWeather nem precisam de uma chave real.

## Modelo de dados

Os dados ficam na tabela `weather_weatherreading` (as demais são auxiliares do Django):

| Coluna | Tipo | Descrição |
|---|---|---|
| `id` | `bigint` | chave primária |
| `city_id` | `integer` | identificador da cidade na OpenWeather |
| `city_name` | `varchar(100)` | nome da cidade |
| `country` | `varchar(2)` | código do país |
| `temperature` | `numeric(5,2)` | temperatura em °C |
| `humidity` | `numeric(5,2)` | umidade relativa em % |
| `pressure` | `numeric(6,2)` | pressão atmosférica em hPa |
| `measured_at` | `timestamptz` | momento da medição |
| `collected_at` | `timestamptz` | momento da gravação |

Restrições: unicidade de (`city_id`, `measured_at`), umidade entre 0 e 100, e
`city_id` e pressão não negativos.

## Decisões técnicas

- **Coleta separada da API:** a consulta não depende da disponibilidade nem do limite de
  requisições da OpenWeather.
- **Coleta idempotente:** `get_or_create` evita regravar uma medição, e a restrição de
  unicidade garante a regra no banco.
- **Duas casas decimais:** as medidas usam `Decimal`, com arredondamento da metade para
  cima.
- **Proteção da chave:** a chave vai na URL da requisição. Por isso o erro original do
  `requests` é suprimido (`from None`), e um teste verifica o traceback. Ativar o log
  `DEBUG` do `urllib3` exporia a URL.
- **Resiliência:** requisições têm tempo limite de 10 segundos, e um dado inválido afeta
  somente a cidade correspondente.
- **Datas:** armazenadas com fuso (UTC no banco) e exibidas no horário de Brasília.

## Melhorias futuras

Sugestões ainda **não implementadas**. Sei como implementá-las em Rails; a coluna
"No Django" indica o caminho equivalente neste projeto.

| Melhoria | Benefício | No Django | Em Rails |
|---|---|---|---|
| **Cache** | menos consultas repetidas ao banco | framework de cache com Redis na listagem, com expiração curta ou limpeza após a coleta | `Rails.cache` |
| **Limite de requisições** (*rate limit*) | protege a API contra uso excessivo | *throttling* do DRF, com o Redis compartilhado entre os processos | `rate_limit` ou `rack-attack` |
| **Coleta assíncrona** | cidades coletadas em paralelo, com novas tentativas em caso de falha | Celery com Redis, uma tarefa por cidade | Active Job com Sidekiq ou Solid Queue |
| **Coleta recorrente** | histórico atualizado sem execução manual | Celery Beat em um serviço do Compose | tarefas agendadas (`sidekiq-cron` ou Solid Queue) |

Na coleta assíncrona, será preciso respeitar o limite de requisições da OpenWeather e
garantir que os registros das novas tentativas não exponham a URL com a chave. A coleta
já é idempotente, então repetir uma tarefa não duplica medições.

## Estrutura

```
config/                  configurações e rotas do projeto
weather/
├── data/cities.json     cidades coletadas
├── management/commands/ comando collect_weather
├── migrations/          migrações do banco
├── services/            cliente da OpenWeather e leitura das cidades
├── models.py            modelo WeatherReading
├── serializers.py       saída da API e validação dos filtros
├── views.py             API somente leitura
└── urls.py              rotas da API
tests/                   testes automatizados
```

## Uso de IA

O projeto foi desenvolvido com o apoio do [Claude Code](https://claude.com/claude-code),
da Anthropic. Os commits registram a coautoria.

| Parte | Autoria |
|---|---|
| Estrutura inicial, configuração do Django, Docker e agentes de revisão | geradas pela IA |
| Modelo, cliente da OpenWeather, coleta, serializers, views, rotas e filtros | escritos por mim, com exemplos e revisões da IA |
| Correções e ajustes nesse código (entrada e saída da coleta, tratamento de erros, campos decimais e segunda migração) | aplicados pela IA a meu pedido |
| Testes | maior parte escrita pela IA a meu pedido |
| Lista de capitais e este README | gerados pela IA |

Os agentes usados nas revisões estão em [`.claude/agents`](.claude/agents).

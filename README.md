# Poetry Rhyme API — задачи 6.1.3 и 6.3.1

## Что это
Две user story из блока «Рифмы»:
- **6.1.3** — все рифмы к слову с контекстами использования
- **6.3.1** — агрегированная оценка всех рифм в стихотворении

## Структура
```
app/                # FastAPI-приложение
tests/              # pytest + seed
docker-compose.test.yml
Dockerfile
pytest.ini
```

## Быстрый старт
```bash
docker compose -f docker-compose.test.yml run --rm --build tests
```

Ожидаемо: `13 passed`.

## Локальный запуск API (для ручной проверки)
```bash
docker compose -f docker-compose.test.yml up -d postgres
DATABASE_URL=postgresql://postgres:postgres@localhost:5433/poetry_test \
  uvicorn app.main:app --reload
```
Swagger: http://localhost:8000/docs

## API

### `GET /api/v1/rhymes`
Параметры: `word_id` (UUID) **или** `word` (строка, регистронезависимо),
`limit` (1..500, default 50), `offset` (default 0).

Пример:
```bash
curl "http://localhost:8000/api/v1/rhymes?word=морозы"
```

### `GET /api/v1/poems/{poem_id}/rhyme-score`
Ответ:
```json
{
  "poem_id": "...",
  "total_rhyme_occurrences": 2,
  "unique_rhyme_matches": 2,
  "avg_accuracy": 0.725,
  "avg_type_weight_norm": 0.65,
  "avg_usage_frequency": 7.5,
  "same_lemma_ratio": 0.5,
  "aggregate_score": 62.75,
  "formula_version": "v1"
}
```

## Формула оценки (`v1`)
Для каждой рифмы в стихе:
- `acc = clamp(accuracy_score, 0, 1)`
- `weight_norm = weight / max(weight)` по `rhyme_match_types`
- `freshness = 1 / (1 + ln(1 + usage_frequency))`
- `score_i = 100 · (0.50·acc + 0.30·weight_norm + 0.20·freshness)`

`aggregate_score = avg(score_i)`, `same_lemma_ratio` — доля пар
с общей `lemma_id`.

## Что не входит в скоуп
- Запись рифм и контекстов (только чтение)
- Поиск «свежих» рифм (это 6.1.2 — отдельная задача)
- Оценка по автору (6.3.2)


from uuid import UUID
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, Query
from pydantic import BaseModel
from psycopg.rows import dict_row

from .db import db_conn

app = FastAPI(title="Poetry Rhyme API")


# ---------- Pydantic models ----------

class RhymeContext(BaseModel):
    poem_id: Optional[UUID] = None
    poem_title: Optional[str] = None
    author_name: Optional[str] = None
    line_1_num: Optional[int] = None
    line_2_num: Optional[int] = None


class RhymeItem(BaseModel):
    rhyme_match_id: UUID
    rhyme_word_id: UUID
    rhyme_word_text: str
    stress_index: Optional[int] = None
    phonetic: Optional[str] = None
    match_type_id: int
    match_type_name: str
    match_type_weight: Optional[float] = None
    accuracy_score: Optional[float] = None
    usage_frequency: int
    contexts: list[RhymeContext]


class RhymeListResponse(BaseModel):
    items: list[RhymeItem]
    total: int
    limit: int
    offset: int


class PoemRhymeScoreResponse(BaseModel):
    poem_id: UUID
    total_rhyme_occurrences: int
    unique_rhyme_matches: int
    avg_accuracy: Optional[float] = None
    avg_type_weight_norm: Optional[float] = None
    avg_usage_frequency: Optional[float] = None
    same_lemma_ratio: Optional[float] = None
    aggregate_score: Optional[float] = None
    formula_version: str = "v1"


# ---------- SQL ----------

RHYMES_SQL = """
WITH target AS (
    SELECT id
    FROM dictionary_words
    WHERE id = %s
)
SELECT
    rm.id AS rhyme_match_id,
    CASE
        WHEN rm.word_form_1_id = t.id THEN rm.word_form_2_id
        ELSE rm.word_form_1_id
    END AS rhyme_word_id,
    CASE
        WHEN rm.word_form_1_id = t.id THEN dw2.text
        ELSE dw1.text
    END AS rhyme_word_text,
    CASE
        WHEN rm.word_form_1_id = t.id THEN dw2.stress_index
        ELSE dw1.stress_index
    END AS stress_index,
    CASE
        WHEN rm.word_form_1_id = t.id THEN dw2.phonetic
        ELSE dw1.phonetic
    END AS phonetic,
    rm.match_type_id,
    rmt.name AS match_type_name,
    rmt.weight AS match_type_weight,
    rm.accuracy_score,
    rm.usage_frequency,
    COALESCE(
        jsonb_agg(
            jsonb_build_object(
                'poem_id', p.id,
                'poem_title', p.title,
                'author_name', a.name,
                'line_1_num', rc.line_1_num,
                'line_2_num', rc.line_2_num
            )
        ) FILTER (WHERE rc.id IS NOT NULL),
        '[]'::jsonb
    ) AS contexts
FROM target t
JOIN rhyme_matches rm
  ON rm.word_form_1_id = t.id OR rm.word_form_2_id = t.id
JOIN dictionary_words dw1 ON dw1.id = rm.word_form_1_id
JOIN dictionary_words dw2 ON dw2.id = rm.word_form_2_id
JOIN rhyme_match_types rmt ON rmt.id = rm.match_type_id
LEFT JOIN rhyme_contexts rc ON rc.rhyme_match_id = rm.id
LEFT JOIN poems p ON p.id = rc.poem_id
LEFT JOIN authors a ON a.id = p.author_id
GROUP BY rm.id, t.id, dw1.id, dw2.id, rmt.id
ORDER BY rm.usage_frequency DESC NULLS LAST,
         rm.accuracy_score DESC NULLS LAST,
         rhyme_word_text
LIMIT %s OFFSET %s
"""

POEM_SCORE_SQL = """
WITH max_weight AS (
    SELECT COALESCE(NULLIF(MAX(weight), 0), 1.0) AS mw
    FROM rhyme_match_types
),
occurrences AS (
    SELECT
        rm.id AS rhyme_match_id,
        LEAST(GREATEST(COALESCE(rm.accuracy_score, 0), 0), 1) AS acc,
        COALESCE(rmt.weight, 0) / mw.mw AS weight_norm,
        1.0 / (1.0 + ln(1.0 + GREATEST(COALESCE(rm.usage_frequency, 0), 0))) AS freshness,
        COALESCE(rm.usage_frequency, 0) AS usage_frequency,
        CASE
            WHEN dw1.lemma_id = dw2.lemma_id THEN 1.0
            ELSE 0.0
        END AS same_lemma
    FROM rhyme_contexts rc
    JOIN rhyme_matches rm ON rm.id = rc.rhyme_match_id
    JOIN rhyme_match_types rmt ON rmt.id = rm.match_type_id
    JOIN dictionary_words dw1 ON dw1.id = rm.word_form_1_id
    JOIN dictionary_words dw2 ON dw2.id = rm.word_form_2_id
    CROSS JOIN max_weight mw
    WHERE rc.poem_id = %s
)
SELECT
    COUNT(*)::int AS total_rhyme_occurrences,
    COUNT(DISTINCT rhyme_match_id)::int AS unique_rhyme_matches,
    AVG(acc) AS avg_accuracy,
    AVG(weight_norm) AS avg_type_weight_norm,
    AVG(usage_frequency) AS avg_usage_frequency,
    AVG(same_lemma) AS same_lemma_ratio,
    AVG(100.0 * (0.50 * acc + 0.30 * weight_norm + 0.20 * freshness)) AS aggregate_score
FROM occurrences
"""


def _resolve_word_id(conn, word_id: Optional[UUID], word: Optional[str]) -> UUID:
    if word_id is None and not word:
        raise HTTPException(status_code=400, detail="word_id or word is required")

    with conn.cursor(row_factory=dict_row) as cur:
        if word_id is not None:
            cur.execute(
                "SELECT id FROM dictionary_words WHERE id = %s",
                (word_id,),
            )
        else:
            cur.execute(
                """
                SELECT id
                FROM dictionary_words
                WHERE lower(text) = lower(%s)
                ORDER BY id
                LIMIT 1
                """,
                (word,),
            )
        row = cur.fetchone()

    if row is None:
        raise HTTPException(status_code=404, detail="Word not found")
    return row["id"]


@app.get("/api/v1/rhymes", response_model=RhymeListResponse)
def get_rhymes(
    word_id: Optional[UUID] = None,
    word: Optional[str] = None,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    conn=Depends(db_conn),
):
    target_id = _resolve_word_id(conn, word_id, word)

    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            """
            SELECT COUNT(*)::int AS total
            FROM rhyme_matches
            WHERE word_form_1_id = %s OR word_form_2_id = %s
            """,
            (target_id, target_id),
        )
        total = cur.fetchone()["total"]

        cur.execute(RHYMES_SQL, (target_id, limit, offset))
        rows = cur.fetchall()

    return RhymeListResponse(
        items=[RhymeItem(**row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@app.get(
    "/api/v1/poems/{poem_id}/rhyme-score",
    response_model=PoemRhymeScoreResponse,
)
def get_poem_rhyme_score(poem_id: UUID, conn=Depends(db_conn)):
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SELECT id FROM poems WHERE id = %s", (poem_id,))
        if cur.fetchone() is None:
            raise HTTPException(status_code=404, detail="Poem not found")

        cur.execute(POEM_SCORE_SQL, (poem_id,))
        row = cur.fetchone()

    def _float_or_none(value):
        return None if value is None else float(value)

    aggregate = row["aggregate_score"]

    return PoemRhymeScoreResponse(
        poem_id=poem_id,
        total_rhyme_occurrences=row["total_rhyme_occurrences"] or 0,
        unique_rhyme_matches=row["unique_rhyme_matches"] or 0,
        avg_accuracy=_float_or_none(row["avg_accuracy"]),
        avg_type_weight_norm=_float_or_none(row["avg_type_weight_norm"]),
        avg_usage_frequency=_float_or_none(row["avg_usage_frequency"]),
        same_lemma_ratio=_float_or_none(row["same_lemma_ratio"]),
        aggregate_score=None if aggregate is None else round(float(aggregate), 2),
        formula_version="v1",
    )
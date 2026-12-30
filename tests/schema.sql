CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE lemmas (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    root VARCHAR NOT NULL,
    base_text VARCHAR NOT NULL
);

CREATE TABLE dictionary_words (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lemma_id UUID NOT NULL REFERENCES lemmas(id),
    text VARCHAR NOT NULL,
    stress_index INT,
    phonetic VARCHAR
);

CREATE TABLE authors (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR NOT NULL,
    birth_year INT,
    death_year INT,
    wiki_link VARCHAR
);

CREATE TABLE poems (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    author_id UUID REFERENCES authors(id),
    title VARCHAR,
    year INT,
    translator_id UUID,
    status SMALLINT
);

CREATE TABLE rhyme_match_types (
    id SMALLINT PRIMARY KEY,
    name VARCHAR NOT NULL,
    description TEXT,
    weight FLOAT
);

CREATE TABLE rhyme_matches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    word_form_1_id UUID NOT NULL REFERENCES dictionary_words(id),
    word_form_2_id UUID NOT NULL REFERENCES dictionary_words(id),
    match_type_id SMALLINT NOT NULL REFERENCES rhyme_match_types(id),
    accuracy_score FLOAT,
    usage_frequency INT NOT NULL DEFAULT 0
);

CREATE TABLE rhyme_contexts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rhyme_match_id UUID NOT NULL REFERENCES rhyme_matches(id),
    poem_id UUID NOT NULL REFERENCES poems(id),
    line_1_num INT,
    line_2_num INT
);
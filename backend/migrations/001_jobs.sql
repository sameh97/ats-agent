CREATE TABLE jobs (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    ats_provider  TEXT NOT NULL CHECK (ats_provider IN ('greenhouse', 'lever', 'ashby')),
    company_slug  TEXT NOT NULL,
    external_id   TEXT NOT NULL,

    title         TEXT NOT NULL,
    description   TEXT NOT NULL DEFAULT '',
    url           TEXT NOT NULL,
    apply_url     TEXT NOT NULL,
    location      TEXT,
    company_name  TEXT,
    published_at  TIMESTAMPTZ,
    raw_payload   JSONB NOT NULL,

    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    fit_score     SMALLINT CHECK (fit_score BETWEEN 0 AND 100),
    status        TEXT NOT NULL DEFAULT 'new'
                  CHECK (status IN ('new', 'filtered_out', 'drafted',
                                    'awaiting_approval', 'closed')),

    UNIQUE (ats_provider, company_slug, external_id)
);

CREATE INDEX jobs_status_idx ON jobs (status);
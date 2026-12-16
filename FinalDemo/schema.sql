CREATE TABLE IF NOT EXISTS assessments (
    id TEXT PRIMARY KEY NOT NULL,
    business TEXT NOT NULL,
    assessed_on TEXT NOT NULL,
    assessor TEXT NOT NULL,
    scope TEXT NOT NULL,
    previous_id TEXT REFERENCES assessments(id),
    model TEXT NOT NULL DEFAULT 'SME-v1.0'
);

CREATE TABLE IF NOT EXISTS findings (
    assessment_id TEXT NOT NULL REFERENCES assessments(id),
    scenario TEXT NOT NULL,
    asset TEXT NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    evidence TEXT NOT NULL,
    evidence_type TEXT NOT NULL CHECK(evidence_type IN ('simulated','verified','self-reported')),
    rationale TEXT NOT NULL,
    owner TEXT NOT NULL,
    action TEXT NOT NULL,
    review_on TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('rated','pending','excluded')),
    likelihood INTEGER CHECK(likelihood BETWEEN 1 AND 5),
    impact INTEGER CHECK(impact BETWEEN 1 AND 5),
    control TEXT CHECK(control IN ('absent','partial','documented','mature')),
    raw_score INTEGER GENERATED ALWAYS AS (likelihood * impact) STORED,
    -- Integer tenths preserve exact tier comparisons.
    residual_tenths INTEGER GENERATED ALWAYS AS (
        raw_score * CASE control WHEN 'absent' THEN 10 WHEN 'partial' THEN 7
                                 WHEN 'documented' THEN 4 WHEN 'mature' THEN 2 END
    ) STORED,
    tier TEXT GENERATED ALWAYS AS (
        CASE WHEN residual_tenths >= 200 THEN 'Critical'
             WHEN residual_tenths >= 120 THEN 'High'
             WHEN residual_tenths >= 60 THEN 'Medium'
             WHEN residual_tenths IS NOT NULL THEN 'Low' END
    ) STORED,
    PRIMARY KEY (assessment_id, scenario, asset),
    CHECK ((status='rated' AND likelihood IS NOT NULL AND impact IS NOT NULL AND control IS NOT NULL)
        OR (status!='rated' AND likelihood IS NULL AND impact IS NULL AND control IS NULL))
);

CREATE VIEW IF NOT EXISTS risk_register AS
SELECT *, residual_tenths / 10.0 AS residual,
       CASE WHEN status='rated' THEN ROW_NUMBER() OVER (
           PARTITION BY assessment_id, status ORDER BY residual_tenths DESC, impact DESC, scenario, asset
       ) END AS priority,
       CASE WHEN impact=5 THEN 1 ELSE 0 END AS owner_review
FROM findings;

-- New versions keep the original finding and prior actions intact.
CREATE TABLE IF NOT EXISTS treatments (
    assessment_id TEXT NOT NULL,
    scenario TEXT NOT NULL,
    asset TEXT NOT NULL,
    revision INTEGER NOT NULL CHECK(revision > 0),
    state TEXT NOT NULL CHECK(state IN ('Open','In progress','Implemented','Verified')),
    action TEXT NOT NULL,
    owner TEXT NOT NULL,
    due TEXT NOT NULL,
    proof TEXT NOT NULL,
    changed TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(assessment_id,scenario,asset,revision),
    FOREIGN KEY(assessment_id,scenario,asset)
        REFERENCES findings(assessment_id,scenario,asset),
    CHECK(state != 'Verified' OR length(trim(proof)) > 0)
);

CREATE TABLE IF NOT EXISTS priority_reviews (
    review_id INTEGER PRIMARY KEY,
    assessment_id TEXT NOT NULL REFERENCES assessments(id),
    source TEXT NOT NULL CHECK(source IN ('Independent interview','After seeing results','Simulation')),
    role TEXT NOT NULL,
    reviewed_on TEXT NOT NULL,
    choices TEXT NOT NULL,
    notes TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS reviews_by_case ON priority_reviews(assessment_id,review_id);

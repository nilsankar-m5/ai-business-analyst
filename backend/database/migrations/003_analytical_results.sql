CREATE UNIQUE INDEX dataset_project_identity ON datasets(project_id, id);
CREATE UNIQUE INDEX version_integrity_identity ON dataset_versions(dataset_id, id, sha256);

CREATE TABLE analytical_results (
    id TEXT PRIMARY KEY,
    evidence_id TEXT NOT NULL UNIQUE,
    project_id TEXT NOT NULL,
    dataset_id TEXT NOT NULL,
    version_id TEXT NOT NULL,
    version_sha256 TEXT NOT NULL,
    operation TEXT NOT NULL,
    formula_id TEXT NOT NULL,
    method_revision TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('ok', 'partial', 'unavailable')),
    created_at TEXT NOT NULL,
    request_json TEXT NOT NULL CHECK (json_valid(request_json)),
    result_json TEXT NOT NULL CHECK (json_valid(result_json)),
    FOREIGN KEY (project_id, dataset_id) REFERENCES datasets(project_id, id) ON DELETE RESTRICT,
    FOREIGN KEY (dataset_id, version_id, version_sha256) REFERENCES dataset_versions(dataset_id, id, sha256)
        ON DELETE RESTRICT
);

CREATE INDEX analytical_results_by_project ON analytical_results(project_id, created_at DESC, id DESC);
CREATE INDEX analytical_results_by_dataset ON analytical_results(dataset_id, created_at DESC, id DESC);
CREATE INDEX analytical_results_by_version ON analytical_results(version_id, created_at DESC, id DESC);
CREATE INDEX analytical_results_by_operation ON analytical_results(project_id, operation, created_at DESC, id DESC);

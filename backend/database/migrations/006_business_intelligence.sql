CREATE TABLE business_intelligence_results (
    id TEXT PRIMARY KEY NOT NULL,
    project_id TEXT NOT NULL,
    dataset_id TEXT NOT NULL,
    version_id TEXT NOT NULL,
    version_sha256 TEXT NOT NULL,
    module TEXT NOT NULL CHECK (module IN ('insights', 'root_cause', 'risk_assessment', 'opportunity_discovery')),
    created_at TEXT NOT NULL,
    result_json TEXT NOT NULL CHECK (json_valid(result_json)),
    FOREIGN KEY (project_id, dataset_id) REFERENCES datasets(project_id, id) ON DELETE RESTRICT,
    FOREIGN KEY (dataset_id, version_id, version_sha256)
        REFERENCES dataset_versions(dataset_id, id, sha256) ON DELETE RESTRICT
);

CREATE INDEX business_intelligence_by_version
    ON business_intelligence_results(project_id, dataset_id, version_id, created_at DESC, id);

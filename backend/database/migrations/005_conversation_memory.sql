CREATE TABLE conversations (
    id TEXT PRIMARY KEY NOT NULL,
    project_id TEXT NOT NULL,
    dataset_id TEXT NOT NULL,
    title TEXT NOT NULL CHECK (length(trim(title)) BETWEEN 1 AND 200),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (id, project_id, dataset_id),
    FOREIGN KEY (project_id, dataset_id) REFERENCES datasets(project_id, id)
);

CREATE TABLE agent_executions (
    id TEXT PRIMARY KEY NOT NULL,
    conversation_id TEXT NOT NULL,
    project_id TEXT NOT NULL,
    dataset_id TEXT NOT NULL,
    version_id TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('running','completed','failed','limit_reached','cancelled')),
    outcome TEXT CHECK (outcome IS NULL OR json_valid(outcome)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (conversation_id, id, version_id),
    FOREIGN KEY (conversation_id, project_id, dataset_id) REFERENCES conversations(id, project_id, dataset_id) ON DELETE CASCADE,
    FOREIGN KEY (dataset_id, version_id) REFERENCES dataset_versions(dataset_id, id)
);

CREATE TABLE conversation_messages (
    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT NOT NULL UNIQUE,
    conversation_id TEXT NOT NULL,
    version_id TEXT NOT NULL,
    execution_id TEXT,
    role TEXT NOT NULL CHECK (role IN ('user','assistant')),
    status TEXT NOT NULL CHECK ((role = 'user' AND status = 'submitted') OR
        (role = 'assistant' AND status IN ('candidate','incomplete','validated'))),
    content TEXT NOT NULL CHECK (length(trim(content)) BETWEEN 1 AND 64000),
    evidence TEXT NOT NULL CHECK (json_valid(evidence)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
    FOREIGN KEY (conversation_id, execution_id, version_id) REFERENCES agent_executions(conversation_id, id, version_id) ON DELETE CASCADE,
    FOREIGN KEY (version_id) REFERENCES dataset_versions(id)
);

CREATE TRIGGER conversation_message_version_scope BEFORE INSERT ON conversation_messages
WHEN NOT EXISTS (
    SELECT 1 FROM conversations c JOIN dataset_versions v ON v.dataset_id = c.dataset_id
    WHERE c.id = NEW.conversation_id AND v.id = NEW.version_id
)
BEGIN
    SELECT RAISE(ABORT, 'Conversation message version mismatch');
END;

CREATE TABLE conversation_summaries (
    conversation_id TEXT PRIMARY KEY REFERENCES conversations(id) ON DELETE CASCADE,
    first_sequence INTEGER NOT NULL,
    last_sequence INTEGER NOT NULL CHECK (last_sequence >= first_sequence),
    content TEXT NOT NULL CHECK (json_valid(content)),
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE continuation_checkpoints (
    execution_id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL,
    version_id TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('pending','deferred','completed','claimed')),
    revision INTEGER NOT NULL DEFAULT 1 CHECK (revision > 0),
    payload TEXT NOT NULL CHECK (json_valid(payload)),
    resumed_execution_id TEXT UNIQUE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversation_id, execution_id, version_id) REFERENCES agent_executions(conversation_id, id, version_id) ON DELETE CASCADE,
    FOREIGN KEY (conversation_id, resumed_execution_id, version_id) REFERENCES agent_executions(conversation_id, id, version_id)
);

CREATE INDEX conversations_by_project ON conversations(project_id, updated_at DESC, id DESC);
CREATE INDEX conversation_messages_by_sequence ON conversation_messages(conversation_id, sequence DESC);
CREATE INDEX agent_executions_by_conversation ON agent_executions(conversation_id, id);

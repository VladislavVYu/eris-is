CREATE TABLE departments (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE employees (
    id SERIAL PRIMARY KEY,
    department_id INTEGER REFERENCES departments(id) ON DELETE SET NULL,
    full_name VARCHAR(200) NOT NULL,
    position VARCHAR(150),
    grade VARCHAR(20) CHECK (grade IN ('junior', 'middle', 'senior')),
    hire_date DATE,
    is_active BOOLEAN DEFAULT TRUE
);

CREATE TABLE decision_types (
    id SERIAL PRIMARY KEY,
    name VARCHAR(150) NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE decisions (
    id SERIAL PRIMARY KEY,
    decision_type_id INTEGER REFERENCES decision_types(id) ON DELETE SET NULL,
    department_id INTEGER REFERENCES departments(id) ON DELETE SET NULL,
    title VARCHAR(300) NOT NULL,
    description TEXT,
    decision_date DATE NOT NULL DEFAULT CURRENT_DATE,
    planned_effect TEXT,
    status VARCHAR(30) DEFAULT 'draft'
        CHECK (status IN ('draft', 'approved', 'rejected', 'implemented'))
);

CREATE TABLE risk_types (
    id SERIAL PRIMARY KEY,
    code VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    description TEXT
);

CREATE TABLE risk_factors (
    id SERIAL PRIMARY KEY,
    risk_type_id INTEGER REFERENCES risk_types(id) ON DELETE CASCADE,
    code VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    weight NUMERIC(5,3) NOT NULL CHECK (weight >= 0 AND weight <= 1),
    scale_min NUMERIC(5,2) DEFAULT 0,
    scale_max NUMERIC(5,2) DEFAULT 10
);

CREATE TABLE metric_values (
    id SERIAL PRIMARY KEY,
    employee_id INTEGER REFERENCES employees(id) ON DELETE SET NULL,
    department_id INTEGER REFERENCES departments(id) ON DELETE SET NULL,
    metric_code VARCHAR(100) NOT NULL,
    metric_date DATE NOT NULL,
    value NUMERIC(12,3) NOT NULL,
    unit VARCHAR(30),
    source_type VARCHAR(50)
);

CREATE TABLE mentions (
    id SERIAL PRIMARY KEY,
    source_type VARCHAR(50) NOT NULL,
    source_name VARCHAR(200),
    url TEXT,
    published_at TIMESTAMPTZ,
    text_content JSONB NOT NULL DEFAULT '{}'::jsonb,
    sentiment_score NUMERIC(5,3)
        CHECK (sentiment_score IS NULL OR (sentiment_score >= -1 AND sentiment_score <= 1)),
    risk_type_id INTEGER REFERENCES risk_types(id) ON DELETE SET NULL
);

CREATE TABLE risk_assessments (
    id SERIAL PRIMARY KEY,
    decision_id INTEGER NOT NULL REFERENCES decisions(id) ON DELETE CASCADE,
    risk_type_id INTEGER NOT NULL REFERENCES risk_types(id),
    scenario_params JSONB NOT NULL DEFAULT '{}'::jsonb,
    factor_scores JSONB NOT NULL DEFAULT '{}'::jsonb,
    synergy_coeff NUMERIC(6,3) DEFAULT 1.0 CHECK (synergy_coeff >= 1),
    risk_score NUMERIC(6,3) NOT NULL,
    risk_level VARCHAR(20) NOT NULL
        CHECK (risk_level IN ('green', 'yellow', 'red')),
    recommendation TEXT,
    assessed_at TIMESTAMPTZ DEFAULT now(),
    assessor_id INTEGER REFERENCES employees(id) ON DELETE SET NULL
);

CREATE INDEX idx_metric_values_code_date ON metric_values(metric_code, metric_date);
CREATE INDEX idx_mentions_published_at ON mentions(published_at);
CREATE INDEX idx_risk_assessments_decision ON risk_assessments(decision_id);
CREATE INDEX idx_risk_assessments_level ON risk_assessments(risk_level);

INSERT INTO risk_types (code, name) VALUES
('opportunism', 'Оппортунистическое поведение сотрудников'),
('labor_reputation', 'Репутационный риск на рынке труда'),
('social_license', 'Потеря социальной лицензии на деятельность'),
('human_capital', 'Деградация человеческого капитала');

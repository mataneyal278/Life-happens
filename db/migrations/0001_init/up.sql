BEGIN;

CREATE TABLE IF NOT EXISTS users (
  id UUID PRIMARY KEY,
  email TEXT NOT NULL UNIQUE,
  locale TEXT NOT NULL DEFAULT 'en-US',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS profiles (
  user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  age SMALLINT NOT NULL CHECK (age >= 18 AND age <= 99),
  city TEXT NOT NULL,
  country TEXT NOT NULL,
  family_status TEXT,
  children_count SMALLINT NOT NULL DEFAULT 0 CHECK (children_count >= 0),
  commute TEXT,
  preferences_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS trip_requests (
  id UUID PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  raw_text TEXT NOT NULL,
  structured_params_json JSONB NOT NULL,
  request_date_start DATE,
  request_date_end DATE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS attractions (
  id UUID PRIMARY KEY,
  name TEXT NOT NULL,
  geo_lat DOUBLE PRECISION NOT NULL,
  geo_lng DOUBLE PRECISION NOT NULL,
  categories JSONB NOT NULL DEFAULT '[]'::jsonb,
  audience_tags JSONB NOT NULL DEFAULT '[]'::jsonb,
  hours_json JSONB NOT NULL DEFAULT '{}'::jsonb,
  link TEXT,
  rating NUMERIC(3,2),
  source_provider TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS feedback (
  id UUID PRIMARY KEY,
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  attraction_id UUID NOT NULL REFERENCES attractions(id) ON DELETE CASCADE,
  went_bool BOOLEAN,
  rating SMALLINT CHECK (rating >= 1 AND rating <= 5),
  would_again_bool BOOLEAN,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ranking_logs (
  id UUID PRIMARY KEY,
  request_id UUID NOT NULL REFERENCES trip_requests(id) ON DELETE CASCADE,
  top3_json JSONB NOT NULL,
  scoring_json JSONB NOT NULL,
  model_version TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_profiles_city_country ON profiles (country, city);
CREATE INDEX IF NOT EXISTS idx_trip_requests_user_created_at ON trip_requests (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_attractions_source_provider ON attractions (source_provider);
CREATE INDEX IF NOT EXISTS idx_attractions_geo ON attractions (geo_lat, geo_lng);
CREATE INDEX IF NOT EXISTS idx_feedback_user_created_at ON feedback (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_ranking_logs_request_created_at ON ranking_logs (request_id, created_at DESC);

COMMIT;

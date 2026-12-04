-- Runs once, when the cluster is created. The service manager creates the product
-- databases from template1, so they all get these extensions.
\c template1
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

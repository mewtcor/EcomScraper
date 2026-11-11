-- Minimal schema required by the existing dispatcher and merge.sql.
CREATE SCHEMA IF NOT EXISTS scraper;
SET search_path TO scraper;
CREATE TABLE IF NOT EXISTS t_supplier (
 supplier_id bigserial PRIMARY KEY, name text NOT NULL
);
CREATE TABLE IF NOT EXISTS t_website (
 website_id bigserial PRIMARY KEY, name text NOT NULL,
 supplier_id bigint REFERENCES t_supplier, next_scrape timestamptz,
 scrape_interval integer NOT NULL DEFAULT 0, failure text
);
CREATE TABLE IF NOT EXISTS t_config (
 website_id bigint PRIMARY KEY REFERENCES t_website,
 initial_url text NOT NULL, config_links jsonb NOT NULL, config_products jsonb NOT NULL,
 custom_categories text, custom_products text, dynamic_content boolean DEFAULT false,
 selenium_driver text, max_broken_errors integer DEFAULT 3,
 max_get_url_attempts integer DEFAULT 3, dynamic_params jsonb DEFAULT '{}',
 cooldown interval DEFAULT '1 second'
);
CREATE TABLE IF NOT EXISTS t_scrape_run (
 run_id bigserial PRIMARY KEY, website_id bigint NOT NULL REFERENCES t_website,
 started timestamptz DEFAULT now(), finished timestamptz, robots text, cookies jsonb
);
CREATE UNIQUE INDEX IF NOT EXISTS one_active_run ON t_scrape_run(website_id) WHERE finished IS NULL;
-- Run lifecycle: running -> failed (still open) -> finished/failed/canceled (closed, finished set).
-- Runs closed before this column existed cannot be told apart, so they are backfilled as finished.
ALTER TABLE t_scrape_run ADD COLUMN IF NOT EXISTS status text NOT NULL DEFAULT 'running'
 CHECK (status IN ('running', 'failed', 'finished', 'canceled'));
UPDATE t_scrape_run SET status='finished' WHERE finished IS NOT NULL AND status='running';
CREATE TABLE IF NOT EXISTS t_links_work (
 record_id bigserial PRIMARY KEY, url text NOT NULL, url_type_id integer NOT NULL,
 run_id bigint NOT NULL REFERENCES t_scrape_run, retrieved timestamptz,
 failures integer NOT NULL DEFAULT 0, last_error text, UNIQUE(run_id, url)
);
CREATE TABLE IF NOT EXISTS t_products (
 product_id bigserial PRIMARY KEY, name text NOT NULL, description text,
 category1 text, category2 text, category3 text, supplier_name text, url text NOT NULL,
 website_id bigint NOT NULL REFERENCES t_website, UNIQUE(website_id, url, name)
);
CREATE TABLE IF NOT EXISTS t_products_work (
 product_work_id bigserial PRIMARY KEY, name text NOT NULL, description text,
 category1 text, category2 text, category3 text, supplier_name text, url text NOT NULL,
 run_id bigint NOT NULL REFERENCES t_scrape_run, permanent_product_id bigint,
 UNIQUE(run_id, url, name)
);
ALTER TABLE t_products ADD COLUMN IF NOT EXISTS category3 text;
ALTER TABLE t_products_work ADD COLUMN IF NOT EXISTS category3 text;
ALTER TABLE t_products ADD COLUMN IF NOT EXISTS images jsonb NOT NULL DEFAULT '[]'::jsonb;
ALTER TABLE t_products_work ADD COLUMN IF NOT EXISTS images jsonb NOT NULL DEFAULT '[]'::jsonb;
ALTER TABLE t_products ADD COLUMN IF NOT EXISTS additional jsonb NOT NULL DEFAULT '{}'::jsonb;
ALTER TABLE t_products_work ADD COLUMN IF NOT EXISTS additional jsonb NOT NULL DEFAULT '{}'::jsonb;
CREATE TABLE IF NOT EXISTS t_product_variants (
 variant_id bigserial PRIMARY KEY, website_id bigint NOT NULL REFERENCES t_website,
 product_id bigint NOT NULL REFERENCES t_products, product_code text NOT NULL,
 additional jsonb, variant_name text, price numeric, UNIQUE(product_id, product_code)
);
CREATE TABLE IF NOT EXISTS t_product_variants_work (
 product_variant_work_id bigserial PRIMARY KEY,
 product_work_id bigint NOT NULL REFERENCES t_products_work,
 run_id bigint NOT NULL REFERENCES t_scrape_run, option_type text,
 product_code text NOT NULL, additional jsonb, variant_name text, price numeric,
 permanent_product_id bigint, permanent_variant_id bigint,
 UNIQUE(run_id, product_code)
);
CREATE TABLE IF NOT EXISTS t_variant_images (
 image_id bigserial PRIMARY KEY, variant_id bigint NOT NULL REFERENCES t_product_variants,
 filename text NOT NULL, UNIQUE(variant_id, filename)
);
CREATE TABLE IF NOT EXISTS t_variant_images_work (
 image_work_id bigserial PRIMARY KEY,
 product_variant_work_id bigint NOT NULL REFERENCES t_product_variants_work,
 filename text NOT NULL, run_id bigint NOT NULL REFERENCES t_scrape_run,
 permanent_variant_id bigint, UNIQUE(product_variant_work_id, filename)
);
UPDATE t_products p SET images = collected.images
FROM (
 SELECT product_id, jsonb_agg(filename ORDER BY image_id) AS images
 FROM (
  SELECT DISTINCT ON (v.product_id, i.filename) v.product_id, i.filename, i.image_id
  FROM t_product_variants v JOIN t_variant_images i ON i.variant_id = v.variant_id
  ORDER BY v.product_id, i.filename, i.image_id
 ) existing_images GROUP BY product_id
) collected
WHERE p.product_id = collected.product_id AND p.images = '[]'::jsonb;
UPDATE t_products_work p SET images = collected.images
FROM (
 SELECT product_work_id, jsonb_agg(filename ORDER BY image_work_id) AS images
 FROM (
  SELECT DISTINCT ON (v.product_work_id, i.filename) v.product_work_id, i.filename, i.image_work_id
  FROM t_product_variants_work v JOIN t_variant_images_work i
   ON i.product_variant_work_id = v.product_variant_work_id
  ORDER BY v.product_work_id, i.filename, i.image_work_id
 ) existing_images GROUP BY product_work_id
) collected
WHERE p.product_work_id = collected.product_work_id AND p.images = '[]'::jsonb;
CREATE TABLE IF NOT EXISTS t_run_log (
 log_id bigserial PRIMARY KEY, run_id bigint REFERENCES t_scrape_run,
 created timestamptz DEFAULT now(), url text, server_answer text, answer_code integer, result text
);

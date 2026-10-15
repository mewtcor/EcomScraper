SET search_path TO scraper;
ALTER TABLE t_website ADD COLUMN IF NOT EXISTS url text;
ALTER TABLE t_links_work ADD COLUMN IF NOT EXISTS last_update timestamp NOT NULL DEFAULT localtimestamp;
ALTER TABLE t_run_log ADD COLUMN IF NOT EXISTS record_id bigint GENERATED ALWAYS AS (log_id) STORED;
ALTER TABLE t_run_log ADD COLUMN IF NOT EXISTS datetime timestamp GENERATED ALWAYS AS (created AT TIME ZONE 'Pacific/Auckland') STORED;
CREATE TABLE IF NOT EXISTS t_url_type (url_type_id integer PRIMARY KEY, name text NOT NULL);
INSERT INTO t_url_type VALUES (-1,'Invalid'), (0,'Catalogue'), (1,'Product') ON CONFLICT DO NOTHING;
CREATE OR REPLACE FUNCTION touch_link_update() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN NEW.last_update=localtimestamp; RETURN NEW; END $$;
CREATE OR REPLACE TRIGGER link_update BEFORE UPDATE ON t_links_work FOR EACH ROW EXECUTE FUNCTION touch_link_update();
UPDATE t_website w SET url=c.initial_url FROM t_config c WHERE c.website_id=w.website_id AND w.url IS NULL;
INSERT INTO t_supplier(name) SELECT 'Books to Scrape' WHERE NOT EXISTS (SELECT 1 FROM t_supplier WHERE name='Books to Scrape');
UPDATE t_website SET supplier_id=(SELECT min(supplier_id) FROM t_supplier WHERE name='Books to Scrape')
WHERE name='Books to Scrape demo' AND supplier_id IS NULL;

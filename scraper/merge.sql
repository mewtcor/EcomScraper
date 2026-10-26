DO $$
 DECLARE _website_id int8;
 DECLARE _run_id int8;
BEGIN

 _run_id=%s;
 SELECT website_id INTO _website_id FROM t_scrape_run WHERE run_id=_run_id;

 --Clear "not work" tables
 DELETE FROM scraper.t_variant_images WHERE variant_id IN (select variant_id FROM scraper.t_product_variants WHERE website_id=_website_id);
 DELETE FROM scraper.t_product_variants WHERE website_id=_website_id;
 DELETE FROM scraper.t_products WHERE website_id=_website_id;

 --set permanent id for already existing products. Matching by url and name
--  UPDATE t_products_work
--  SET    permanent_product_id = t_products.product_id
--  FROM   t_products
--  WHERE  t_products_work.url = t_products.url
--  AND    t_products_work."name" = t_products."name"
--  AND    t_products.website_id = _website_id
--  AND    t_products_work.run_id = _run_id;

/*  --mark changed products
 UPDATE t_products tp
 SET    is_changed = True
 FROM   t_products_work tpw
 WHERE  tpw.url = tp.url
 AND    tp."name" = tpw."name"
 AND    tp.website_id = _website_id
 AND    (tp.description<>tpw.description or tp.category1<>tpw.category1 or tp.category2<>tpw.category2 or tp.category3<>tpw.category3 or tp.supplier_name<>tpw.supplier_name)
 AND    tpw.run_id = _run_id;

 --mark deleted products
 UPDATE t_products tp
 SET    is_deleted = TRUE
 WHERE (url,"name") NOT IN (SELECT url,"name" FROM t_products_work WHERE run_id = _run_id)
 AND website_id = _website_id;
*/
 --add new products
 WITH cte AS (
     INSERT INTO t_products ("name", description, category1, category2, category3, supplier_name, website_id, url, images, additional)
     SELECT      "name", description, category1, category2, category3, supplier_name, _website_id, url, images, additional
     FROM        t_products_work
     WHERE       run_id = _run_id
     AND         permanent_product_id IS null
     RETURNING   name, url, product_id)
 UPDATE t_products_work
 SET    permanent_product_id = cte.product_id
 FROM   cte
 WHERE  t_products_work.url = cte.url
 AND    t_products_work.name = cte.name
 AND    t_products_work.run_id = _run_id;

 --set permanent_product_id according to t_products_work data
 UPDATE t_product_variants_work
 SET    permanent_product_id=t_products_work.permanent_product_id
 FROM   t_products_work
 WHERE  t_product_variants_work.product_work_id=t_products_work.product_work_id
 AND    t_product_variants_work.run_id = _run_id;

 --set permanent_variant_id for already existing variants
 UPDATE t_product_variants_work
 SET    permanent_variant_id = t_product_variants.variant_id
 FROM   t_product_variants
 WHERE  t_product_variants.product_id = t_product_variants_work.permanent_product_id
 AND    t_product_variants.product_code = t_product_variants_work.product_code
 AND    t_product_variants_work.run_id = _run_id;

 --add new variants
 WITH cte AS (
     INSERT INTO t_product_variants (website_id, product_code, additional, variant_name, price, product_id)
     SELECT      _website_id, product_code, additional, variant_name, price, permanent_product_id
     FROM        t_product_variants_work
     WHERE       run_id = _run_id
     AND         permanent_variant_id IS null
     RETURNING   product_code, product_id, variant_id)
 UPDATE t_product_variants_work
 SET    permanent_variant_id = cte.variant_id
 FROM   cte
 WHERE  t_product_variants_work.product_code = cte.product_code
 AND    t_product_variants_work.permanent_product_id = cte.product_id
 AND    t_product_variants_work.run_id = _run_id;

 --set permanent_variant_id for already existing images
 UPDATE t_variant_images_work
 SET    permanent_variant_id = t_product_variants_work.permanent_variant_id
 FROM   t_product_variants_work
 WHERE  t_product_variants_work.product_variant_work_id = t_variant_images_work.product_variant_work_id
 AND    t_product_variants_work.run_id = _run_id;

 INSERT INTO t_variant_images (variant_id, filename)
 SELECT      permanent_variant_id, filename
 FROM        t_variant_images_work
 WHERE       run_id = _run_id
 ON CONFLICT DO NOTHING;

END $$;

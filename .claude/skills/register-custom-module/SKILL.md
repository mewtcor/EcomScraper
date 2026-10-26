---
name: register-custom-module
description: Register a new supplier custom module in start_extract so the scraper can run it. Use after writing a module in scraper/custom_modules/ that a website config names in "custom_module".
---

# Register a custom module

`scraper/products_extractor.py` (`start_extract`) is core code and is the only place module names are mapped to classes. Adding a branch there is purely additive (nothing else changes), but it is still a core edit: **ask the owner and wait for a yes before touching it** (AGENTS.md). If they decline, give them the snippet to add themselves.

## Steps
1. Confirm the module exists in `scraper/custom_modules/<name>_product.py` and its class subclasses `ProductsExtractor`.
2. Confirm the config's `products.custom_module` value equals the class name exactly.
3. After approval, add this branch after the last existing one, before `return product_extrcator.run(...)`:

```python
    if custom_module == '<ClassName>':
        from scraper.custom_modules.<module_file> import <ClassName>
        product_extrcator = <ClassName>()
```
   Pass `http_tools` to the constructor only if the module makes its own requests (see `WhitelineModProductExtractor(http_tools)`).
4. Verify: `.\env\Scripts\python.exe -c "from scraper.products_extractor import start_extract"` then `.\env\Scripts\python.exe -m unittest tests.test_<name>_product`.
5. Tell the user to **restart the UI server** (`.\start-server.ps1`); a running server keeps the old code.

Other websites are unaffected: a branch only runs when its exact name is in that site's config. Generic sites leave `custom_module` out.

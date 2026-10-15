export function readWorkspace(key, fallback) {
  try {
    const value = localStorage.getItem('ecomscraper.' + key);
    return value === null ? fallback : JSON.parse(value);
  } catch (error) { return fallback; }
}

export function saveWorkspace(key, value) {
  try { localStorage.setItem('ecomscraper.' + key, JSON.stringify(value)); }
  catch (error) { /* The UI still works when browser storage is unavailable. */ }
}

export function restoreSelection(key, suppliers, supplierCombo, siteCombo) {
  const saved = readWorkspace(key, {}) || {};
  const supplier = suppliers.find(item => String(item.id) === String(saved.supplier));
  if (supplier) {
    supplierCombo.set(supplier.id);
    const site = supplier.sites.find(item => String(item.website_id) === String(saved.site));
    if (site) siteCombo.set(site.website_id);
  }
  window.dispatchEvent(new Event('scraper-workspace-ready'));
}

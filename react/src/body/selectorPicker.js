export const PICKER_FIELDS = [
  ['name', 'Product name'], ['category1', 'Category 1'], ['category2', 'Category 2'],
  ['category3', 'Category 3'], ['description', 'Description'], ['product_code', 'Product code'],
  ['price', 'Price'], ['availability', 'Availability'], ['product_link', 'Product link']
];

export function pickerDocument(pageHtml, url) {
  const document = new DOMParser().parseFromString(pageHtml, 'text/html');
  document.querySelectorAll('script, iframe, object, embed, form, meta[http-equiv="refresh"], base').forEach(node => node.remove());
  document.querySelectorAll('*').forEach(node => {
    for (const attribute of [...node.attributes]) {
      if (/^on/i.test(attribute.name) || /^(javascript|data):/i.test(attribute.value.trim())) {
        node.removeAttribute(attribute.name);
      }
    }
  });
  const policy = document.createElement('meta');
  policy.httpEquiv = 'Content-Security-Policy';
  policy.content = "default-src 'none'; img-src http: https: data:; style-src 'unsafe-inline' http: https:; font-src http: https: data:";
  document.head.prepend(policy);
  const base = document.createElement('base');
  base.href = url;
  document.head.prepend(base);
  return '<!doctype html>' + document.documentElement.outerHTML;
}

export function xpathForElement(element, field) {
  // shortcut: Candidates are checked on one snapshot, add cross-page checks if layouts vary.
  if (field === 'product_link') element = element.closest('a[href]');
  if (!element) return '';
  const doc = element.ownerDocument;
  if (field === 'product_link') {
    const segments = [];
    for (let node = element; node; node = node.parentElement) {
      segments.unshift(node.localName);
      for (const className of node.classList) {
        if (!/^[\w-]+$/.test(className)) continue;
        const peers = [...doc.getElementsByClassName(className)].filter(item => item.localName === node.localName);
        if (peers.length > 1) {
          return `//${node.localName}[contains(concat(' ', normalize-space(@class), ' '), ' ${className} ')]` +
            segments.slice(1).map(name => '/' + name).join('') + '/@href';
        }
      }
    }
  }
  let path = '';
  if (element.id && /^[\w-]+$/.test(element.id) && doc.querySelectorAll('#' + CSS.escape(element.id)).length === 1) {
    path = `//${element.localName}[@id='${element.id}']`;
  }
  if (!path) {
    const classes = [...element.classList].filter(name => /^[\w-]+$/.test(name));
    for (const className of classes) {
      const matches = [...doc.getElementsByClassName(className)].filter(node => node.localName === element.localName);
      if (matches.length === 1 || (field === 'product_link' && matches.length > 1)) {
        path = `//${element.localName}[contains(concat(' ', normalize-space(@class), ' '), ' ${className} ')]`;
        break;
      }
    }
  }
  if (!path) {
    const segments = [];
    for (let node = element; node && node.nodeType === 1; node = node.parentElement) {
      const siblings = node.parentElement ? [...node.parentElement.children].filter(item => item.localName === node.localName) : [node];
      segments.unshift(node.localName + (siblings.length > 1 ? `[${siblings.indexOf(node) + 1}]` : ''));
      if (node.id && /^[\w-]+$/.test(node.id)) {
        segments[0] = `${node.localName}[@id='${node.id}']`;
        break;
      }
    }
    path = '//' + segments.join('/');
  }
  if (field === 'product_link') return path + '/@href';
  if (field === 'description') return path;
  return path + '/descendant-or-self::text()[normalize-space()][1]';
}

export function insertPickerXpath(raw, field, xpath) {
  const config = JSON.parse(raw);
  if (field === 'product_link') {
    if (!Array.isArray(config.products.xpaths)) throw new Error('Products link XPath list is missing');
    config.products.xpaths[0] = xpath;
  } else if (field === 'product_code') {
    config.variant_settings.product_code = xpath;
  } else if (field === 'price' || field === 'availability') {
    config.additional_selectors[field].xpath = xpath;
  } else {
    config.product_selectors[field].xpath = xpath;
  }
  return JSON.stringify(config, null, 2);
}

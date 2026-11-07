/** Element contracts, not a DOM renderer or browser. Inputs come from shipped HTML. */
export function documentFromHtml(html) {
  const decode = value => value.replaceAll('&quot;', '"').replaceAll('&#x27;', "'").replaceAll('&lt;', '<').replaceAll('&gt;', '>').replaceAll('&amp;', '&');
  const camel = value => value.replace(/-([a-z])/g, (_, letter) => letter.toUpperCase());
  class Element extends EventTarget {
    constructor(attributes) {
      super(); this.attributes = attributes; this.dataset = {};
      for (const [key, value] of Object.entries(attributes)) if (key.startsWith('data-')) this.dataset[camel(key.slice(5))] = value;
      this.value = attributes.value ?? ''; this.id = attributes.id ?? ''; this.name = attributes.name ?? '';
      this.textContent = ''; this.childElementCount = 0;
    }
    setAttribute(key, value) { this.attributes[key] = value; }
    removeAttribute(key) { delete this.attributes[key]; if (key.startsWith('data-')) delete this.dataset[camel(key.slice(5))]; }
  }
  const elements = [];
  for (const tag of html.matchAll(/<([a-z][a-z0-9-]*)\b([^>]*)>/gi)) {
    const attributes = {};
    for (const pair of tag[2].matchAll(/([a-z][a-z0-9-]*)(?:="([^"]*)")?/gi)) attributes[pair[1]] = decode(pair[2] ?? '');
    elements.push(new Element(attributes));
  }
  const match = (element, selector) => {
    const parts = selector.match(/^\[([^=\]]+)(?:="([^"]*)")?\]$/);
    return parts && Object.hasOwn(element.attributes, parts[1]) && (parts[2] === undefined || element.attributes[parts[1]] === parts[2]);
  };
  return {documentElement: {lang: 'en'}, elements,
    querySelectorAll: selector => elements.filter(element => match(element, selector)),
    querySelector: selector => elements.find(element => match(element, selector)) ?? null,
    set innerHTML(value) { throw new Error('Rebuilding controls is forbidden.'); },
  };
}

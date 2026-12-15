/** A tiny element tree for screen-module tests: createElement/append/textContent/attributes only.
 * It is not a browser or HTML parser; innerHTML is absent, so a screen cannot turn data into markup. */
class Node extends EventTarget {
  constructor(document, tagName, attributes = {}) {
    super();
    this.ownerDocument = document; this.tagName = tagName.toUpperCase(); this.attributes = {...attributes};
    this.children = []; this.parentNode = null; this.ownText = '';
  }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  getAttribute(name) { return Object.hasOwn(this.attributes, name) ? this.attributes[name] : null; }
  hasAttribute(name) { return Object.hasOwn(this.attributes, name); }
  removeAttribute(name) { delete this.attributes[name]; }
  get dataset() {
    const node = this;
    const attribute = key => 'data-' + key.replace(/[A-Z]/g, letter => '-' + letter.toLowerCase());
    return new Proxy({}, {
      get: (_, key) => node.getAttribute(attribute(String(key))) ?? undefined,
      set: (_, key, value) => { node.setAttribute(attribute(String(key)), value); return true; },
    });
  }
  append(...nodes) {
    for (const node of nodes) {
      if (typeof node === 'string') { this.ownText += node; continue; }
      node.parentNode = this; this.children.push(node);
    }
  }
  replaceChildren(...nodes) { this.children = []; this.ownText = ''; this.append(...nodes); }
  get textContent() { return this.ownText + this.children.map(child => child.textContent).join(''); }
  set textContent(value) { this.children = []; this.ownText = String(value); }
  get innerHTML() { throw new Error('innerHTML is not available'); }
  set innerHTML(value) { throw new Error('innerHTML is not available'); }
  *descendants() { for (const child of this.children) { yield child; yield* child.descendants(); } }
  matches(selector) {
    const attribute = selector.match(/^\[([^=\]]+)(?:="([^"]*)")?\]$/);
    if (attribute) return this.hasAttribute(attribute[1]) && (attribute[2] === undefined || this.attributes[attribute[1]] === attribute[2]);
    return this.tagName === selector.toUpperCase();
  }
  querySelectorAll(selector) { return [...this.descendants()].filter(node => node.matches(selector)); }
  querySelector(selector) { return this.querySelectorAll(selector)[0] ?? null; }
}

export function createDocument(mounts = ['data-workspace-index', 'data-workspace-detail', 'data-evidence-inspector', 'data-inspector-empty']) {
  const document = {documentElement: {lang: 'en'}};
  document.createElement = tag => new Node(document, tag);
  document.body = new Node(document, 'body');
  for (const mount of mounts) document.body.append(new Node(document, 'section', {[mount]: ''}));
  document.querySelectorAll = selector => document.body.querySelectorAll(selector);
  document.querySelector = selector => document.body.querySelector(selector);
  document.elements = () => [...document.body.descendants()];
  // Added for the S15 leave-saves: document events (`visibilitychange`) and a settable `visibilityState`. Form values (`value`,
  // `checked`, `selectionStart`, `selectionEnd`, `scrollTop`) are plain properties of a node; a test sets them and dispatches the event.
  const events = new EventTarget();
  document.visibilityState = 'visible';
  document.addEventListener = (...values) => events.addEventListener(...values);
  document.removeEventListener = (...values) => events.removeEventListener(...values);
  document.dispatchEvent = event => events.dispatchEvent(event);
  return document;
}

/** Every attribute name and tag used anywhere in the tree, to prove that no data became markup. */
export function inventory(document) {
  const nodes = document.elements();
  return {tags: new Set(nodes.map(node => node.tagName)), attributes: new Set(nodes.flatMap(node => Object.keys(node.attributes)))};
}

export function location(href) {
  const state = {url: new URL(href)};
  return {
    get href() { return state.url.href; }, get search() { return state.url.search; }, get pathname() { return state.url.pathname; },
    history: {
      entries: [state.url.href], state: null,
      pushState(_, __, path) { state.url = new URL(path, state.url); this.entries.push(state.url.href); },
      replaceState(_, __, path) { state.url = new URL(path, state.url); this.entries[this.entries.length - 1] = state.url.href; },
      back(events) { this.entries.pop(); state.url = new URL(this.entries.at(-1)); events?.dispatchEvent(new Event('popstate')); },
    },
  };
}

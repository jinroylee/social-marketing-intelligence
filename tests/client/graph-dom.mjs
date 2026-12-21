/** An element tree for the graph screen tests (S18): createElement, createElementNS, attributes, text, focus, bubbling events and
 * the shared workspace mounts. It is not a browser: no layout, no CSS, no markup parser (`innerHTML` throws), so a test proves the
 * element contract and the event flow only. `dom.mjs` stays the helper of the other screens. */
class Node {
  constructor(document, tagName, namespace = null) {
    this.ownerDocument = document; this.tagName = tagName.toUpperCase(); this.namespaceURI = namespace;
    this.attributes = {}; this.children = []; this.parentNode = null; this.ownText = ''; this.listeners = new Map();
    this.value = ''; this.checked = false; this.disabled = false; this.clientWidth = 0; this.clientHeight = 0;
  }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  getAttribute(name) { return Object.hasOwn(this.attributes, name) ? this.attributes[name] : null; }
  hasAttribute(name) { return Object.hasOwn(this.attributes, name); }
  removeAttribute(name) { delete this.attributes[name]; }
  append(...nodes) {
    for (const node of nodes) {
      if (typeof node === 'string') { this.ownText += node; continue; }
      if (node.parentNode) node.parentNode.children = node.parentNode.children.filter(child => child !== node);
      node.parentNode = this; this.children.push(node);
    }
  }
  replaceChildren(...nodes) { for (const child of this.children) child.parentNode = null; this.children = []; this.ownText = ''; this.append(...nodes); }
  get textContent() { return this.ownText + this.children.map(child => child.textContent).join(''); }
  set textContent(value) { for (const child of this.children) child.parentNode = null; this.children = []; this.ownText = String(value); }
  get innerHTML() { throw new Error('innerHTML is not available'); }
  set innerHTML(value) { throw new Error('innerHTML is not available'); }
  get isConnected() { let node = this; while (node.parentNode) node = node.parentNode; return node === this.ownerDocument.body; }
  *descendants() { for (const child of this.children) { yield child; yield* child.descendants(); } }
  matches(selector) {
    const attribute = selector.match(/^\[([^=\]]+)(?:="([^"]*)")?\]$/);
    if (attribute) return this.hasAttribute(attribute[1]) && (attribute[2] === undefined || this.attributes[attribute[1]] === attribute[2]);
    return this.tagName === selector.toUpperCase();
  }
  querySelectorAll(selector) { return [...this.descendants()].filter(node => node.matches(selector)); }
  querySelector(selector) { return this.querySelectorAll(selector)[0] ?? null; }
  addEventListener(type, listener) { if (!this.listeners.has(type)) this.listeners.set(type, new Set()); this.listeners.get(type).add(listener); }
  removeEventListener(type, listener) { this.listeners.get(type)?.delete(listener); }
  /** Dispatch `event` here and bubble it to each ancestor; `event.target` is this node. */
  dispatchEvent(event) {
    Object.defineProperty(event, 'target', {value: this, configurable: true});
    for (let node = this; node; node = node.parentNode) for (const listener of [...(node.listeners.get(event.type) ?? [])]) listener(event);
    return true;
  }
  focus() { this.ownerDocument.activeElement = this; this.dispatchEvent(new Event('focusin')); }
  getBoundingClientRect() { return {left: 0, top: 0, width: this.clientWidth, height: this.clientHeight}; }
  setPointerCapture() {}
}

/** A document with the graph mount and the shared inspector mounts of the shell. */
export function createGraphDocument(mounts = ['data-graph-screen', 'data-evidence-inspector', 'data-inspector-empty']) {
  const document = {documentElement: {lang: 'en'}, activeElement: null};
  document.createElement = tag => new Node(document, tag);
  document.createElementNS = (namespace, tag) => new Node(document, tag, namespace);
  document.body = new Node(document, 'body');
  for (const mount of mounts) { const node = new Node(document, 'section'); node.setAttribute(mount, ''); document.body.append(node); }
  document.querySelectorAll = selector => document.body.querySelectorAll(selector);
  document.querySelector = selector => document.body.querySelector(selector);
  document.elements = () => [...document.body.descendants()];
  return document;
}

/** A keyboard, pointer or wheel event with the given fields. */
export function event(type, fields = {}) {
  const value = new Event(type, {cancelable: true});
  for (const [name, field] of Object.entries(fields)) Object.defineProperty(value, name, {value: field});
  return value;
}

/** A wall and monotonic clock with timers for `createFreshness`; `tick(ms)` runs the due timers in order. */
export function clockAt(start) {
  let wall = start, mono = 0, sequence = 0;
  const queue = new Map();
  const flush = async () => { for (let i = 0; i < 20; i++) await Promise.resolve(); };
  return {
    wall: () => wall, mono: () => mono, flush,
    set: (callback, ms) => { const id = ++sequence; queue.set(id, {callback, at: mono + ms}); return id; },
    clear: id => queue.delete(id),
    async tick(ms) {
      const end = mono + ms;
      while (true) {
        const next = [...queue].filter(([, entry]) => entry.at <= end).sort((a, b) => a[1].at - b[1].at)[0];
        if (!next) break;
        wall += next[1].at - mono; mono = next[1].at; queue.delete(next[0]); next[1].callback(); await flush();
      }
      wall += end - mono; mono = end; await flush();
    },
  };
}

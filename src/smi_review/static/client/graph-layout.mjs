/** Pure layouts and camera arithmetic of the graph screen (S18 AC9, AC10). No DOM, timer or network object.
 *
 * Coordinates are graph units. A camera `{x, y, scale}` maps a graph point g to the screen point `g × scale + (x, y)`, so the graph
 * point under a screen point p is `(p − (x, y)) / scale`. Every function returns new frozen values and gives the same result for the
 * same inputs: a layout depends only on the ID sets and the pins, never on the order in which pages arrived or branches opened.
 */

export const MIN_SCALE = 0.1;
export const MAX_SCALE = 4;
export const FIT_MARGIN = 24;
export const PAN_STEP = 40;
export const ZOOM_IN = 1.25;
export const ZOOM_OUT = 0.8;
export const LINE_PIXELS = 16;
export const LAYER_GAP = 220;
export const ROW_GAP = 90;
export const CELL_GAP = 140;
export const DEFAULT_CAMERA = Object.freeze({x: 0, y: 0, scale: 1});

const byId = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
const clamp = (value, low, high) => Math.min(high, Math.max(low, value));
const point = (x, y) => Object.freeze({x, y});

/** `relationship` layout: the layer of an entity is its least breadth-first distance over the visible relationships (both directions)
 * from the sources (the seed entities and the open branch roots); an entity that no source reaches is in one final layer. Inside a
 * layer the entities are in entity ID order. Returns a frozen map `{id: {x, y}}` for every entity of `entities`. */
export function relationshipLayout({entities, relationships, sources}) {
  const visible = new Set(entities);
  const neighbours = new Map([...visible].map(id => [id, []]));
  for (const {source, target} of relationships) {
    if (visible.has(source) && visible.has(target)) { neighbours.get(source).push(target); neighbours.get(target).push(source); }
  }
  const layer = new Map();
  let frontier = [...new Set(sources)].filter(id => visible.has(id)).sort(byId);
  for (const id of frontier) layer.set(id, 0);
  for (let depth = 1; frontier.length; depth++) {
    const next = [];
    for (const id of frontier) for (const other of neighbours.get(id)) if (!layer.has(other)) { layer.set(other, depth); next.push(other); }
    frontier = next;
  }
  const last = Math.max(-1, ...layer.values()) + 1;
  const layers = new Map();
  for (const id of [...visible].sort(byId)) {
    const index = layer.has(id) ? layer.get(id) : last;
    if (!layers.has(index)) layers.set(index, []);
    layers.get(index).push(id);
  }
  const result = {};
  for (const [index, ids] of layers) ids.forEach((id, row) => { result[id] = point(index * LAYER_GAP, (row - (ids.length - 1) / 2) * ROW_GAP); });
  return Object.freeze(result);
}

/** `compact` layout: a square grid in entity ID order. */
export function compactLayout({entities}) {
  const ids = [...new Set(entities)].sort(byId);
  const side = Math.max(1, Math.ceil(Math.sqrt(ids.length)));
  const result = {};
  ids.forEach((id, index) => { result[id] = point((index % side) * CELL_GAP, Math.floor(index / side) * ROW_GAP); });
  return Object.freeze(result);
}

export const LAYOUTS = Object.freeze({relationship: relationshipLayout, compact: compactLayout});

/** The layout positions of `mode` with each pinned entity at its pin. `pins` maps an entity ID to `{x, y}`. */
export function layout(mode, input, pins = {}) {
  const computed = LAYOUTS[mode](input);
  const result = {};
  for (const id of Object.keys(computed)) result[id] = Object.hasOwn(pins, id) ? point(pins[id].x, pins[id].y) : computed[id];
  return Object.freeze(result);
}

const finite = camera => Number.isFinite(camera.x) && Number.isFinite(camera.y) && Number.isFinite(camera.scale);

/** Zoom by `factor` anchored at the screen point (px, py). A factor of 0 or a factor that is not finite changes nothing. The scale
 * stays in 0.1–4, so `f' = clamp(scale × factor, 0.1, 4) / scale`, and a zoom never moves opposite to the factor direction. The graph
 * point under the anchor stays under it. */
export function zoomCamera(camera, factor, px, py) {
  if (!Number.isFinite(factor) || factor <= 0 || !Number.isFinite(px) || !Number.isFinite(py)) return camera;
  const scale = clamp(camera.scale * factor, MIN_SCALE, MAX_SCALE);
  if ((factor > 1 && scale < camera.scale) || (factor < 1 && scale > camera.scale) || scale === camera.scale) return camera;
  const ratio = scale / camera.scale;
  const next = {x: px - (px - camera.x) * ratio, y: py - (py - camera.y) * ratio, scale};
  return finite(next) ? Object.freeze(next) : camera;
}

/** Move the camera by (dx, dy) screen pixels; a value that is not finite changes nothing. */
export function panCamera(camera, dx, dy) {
  const next = {x: camera.x + dx, y: camera.y + dy, scale: camera.scale};
  return finite(next) ? Object.freeze(next) : camera;
}

/** The wheel factor `1.1^(−deltaY/100)`; `deltaY` is in pixels (mode 0), lines × 16 (mode 1) or pages × `pageHeight` (mode 2). A
 * factor that is 0 or not finite gives null (the wheel event is ignored). */
export function wheelFactor(deltaY, deltaMode, pageHeight) {
  const pixels = deltaMode === 1 ? deltaY * LINE_PIXELS : deltaMode === 2 ? deltaY * pageHeight : deltaY;
  const factor = 1.1 ** (-pixels / 100);
  return Number.isFinite(factor) && factor > 0 ? factor : null;
}

/** The pinch factor: the ratio of the two pointer distances; a start distance of 0 gives null. */
export function pinchFactor(startDistance, distance) {
  if (!(startDistance > 0) || !Number.isFinite(distance) || !(distance > 0)) return null;
  const factor = distance / startDistance;
  return Number.isFinite(factor) && factor > 0 ? factor : null;
}

/** The camera that shows every point of `points` (`{id: {x, y}}`) in a viewport of `width` × `height` with a 24 px margin. No point
 * gives the default camera; one point is centred at scale 1. */
export function fitCamera(points, width, height) {
  const values = Object.values(points);
  if (!values.length || !(width > 0) || !(height > 0)) return DEFAULT_CAMERA;
  const xs = values.map(p => p.x), ys = values.map(p => p.y);
  const left = Math.min(...xs), right = Math.max(...xs), top = Math.min(...ys), bottom = Math.max(...ys);
  const spanX = right - left, spanY = bottom - top;
  let scale = 1;
  if (spanX > 0 || spanY > 0) {
    const fits = [spanX > 0 ? (width - 2 * FIT_MARGIN) / spanX : Infinity, spanY > 0 ? (height - 2 * FIT_MARGIN) / spanY : Infinity];
    scale = clamp(Math.min(...fits), MIN_SCALE, MAX_SCALE);
  }
  const camera = {x: width / 2 - ((left + right) / 2) * scale, y: height / 2 - ((top + bottom) / 2) * scale, scale};
  return finite(camera) ? Object.freeze(camera) : DEFAULT_CAMERA;
}

/** The keyboard order of `positions` (`{id: {x, y}}`): by y, then x, then entity ID. */
export function keyboardOrder(positions) {
  return Object.freeze(Object.keys(positions).sort((a, b) => positions[a].y - positions[b].y || positions[a].x - positions[b].x || byId(a, b)));
}

export const DIRECTIONS = Object.freeze({ArrowRight: [1, 0], ArrowLeft: [-1, 0], ArrowDown: [0, 1], ArrowUp: [0, -1]});

/** The entity that an arrow key moves the focus to: the nearest entity whose direction from `from` is within 45 degrees of the arrow,
 * ties by the lower entity ID; null when no entity qualifies. */
export function arrowTarget(positions, from, key) {
  const direction = DIRECTIONS[key], start = positions[from];
  if (!direction || !start) return null;
  let best = null, bestDistance = Infinity;
  for (const id of Object.keys(positions).sort(byId)) {
    if (id === from) continue;
    const dx = positions[id].x - start.x, dy = positions[id].y - start.y, distance = Math.hypot(dx, dy);
    if (!(distance > 0)) continue;
    const along = (dx * direction[0] + dy * direction[1]) / distance;
    if (along < Math.SQRT1_2 - 1e-12) continue;
    if (distance < bestDistance) { best = id; bestDistance = distance; }
  }
  return best;
}

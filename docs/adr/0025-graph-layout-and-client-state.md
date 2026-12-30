# Graph layout, camera and client state in repository modules

Status: accepted for the local pilot.

## Decision

Decision: the graph screen uses a hand-built SVG layout and camera in repository modules. Each node is one DOM element with one accessible name. `graph-layout.mjs` holds the pure layouts and the camera arithmetic, `graph-state.mjs` holds the pure state model and `offers`, `graph-display.mjs` holds the display schema, and `graph.mjs` holds the DOM and the events.

No third-party layout code is in the repository. The screen fetches no library and loads nothing from the network.

The page loads the four modules through `entry.mjs` as same-origin ES modules from `/static/client/`. `BUNDLED_ASSETS` in `src/smi_review/http.py` lists each module. The Content-Security-Policy header does not change.

## Spike

Spike input: fixture pages of the graph reads: one seed page (the accounts A1 and A2) and two branches (A1 with the contents C1 and C2, A2 with the content C3) that share one entity (the brand B, mentioned by C1 and C3).

Spike result: the relationship layout of the repository module gave byte-identical coordinates when the entity order, the relationship order and the order of the sources were reversed. It placed 6 entities in 4.4 ms and 2,000 entities in a chain (both layouts) in 9.8 ms on the development computer with Node. Fit gave a finite camera inside the scale range 0.1–4. The spike showed no need for a force-directed library: the decisions of the screen (layers from the seed and the open roots, pins, Fit, keyboard order) need a deterministic layout, which a force-directed simulation does not give.

Time used: 0.5 working days.

Library: none. Version: the repository commit. Licence: the repository licence. Third-party SHA-256: none.

## Client state

Camera, coordinates and pins, the selected ID, branch membership and request generations are separate states of one reducer (`reduce(state, event) → {state, effects}`). Each read target (the seed and each branch key) has its own generation, so a late page of a superseded read never merges. A superseded page read is not aborted: it finishes, and its answer applies only removals. Header, command and replay reads, and the reads of a search that ends, are aborted. Geometry records hold only `{id, x, y, pinned}`, live only in screen memory and never make an item visible. The layout places only new items; existing unpinned positions stay until `relayout`, and after `relayout` the same visible set has the same coordinates in each order of expansion. A policy response removes the listed IDs at once. Each removed ID gets a barrier with the request counter at the removal, so a page whose read was sent before the removal never adds it back, also for another target or for replay pages that wait for their commit; only a read sent after the removal can show it again. The value of each open branch root also lives only in screen memory: a withhold hides it and does not clear it, a replay with no failed page shows it again, and a policy removal of the root ID removes it. A PR page never holds the root as an item, so this is the one way to show the root of a branch after its ancestor branch collapsed and the lease came back. A second PR read for the root (more reads than the replay), the root as a PR item (other PR results) and the end of the branch (the user loses it) were rejected. `tests/client/graph-state-check.mjs` explores every order of the events of a model with a seed and two branches that share one entity, and checks each rule of the state model.

## Alternatives

- A force-directed library (for example a D3 force layout): rejected. It adds third-party code and a supply-chain check, and its positions depend on the arrival order and on random seeds, so pins and the keyboard order would move.
- A canvas renderer: rejected. A canvas has no DOM element for each node, so each node would need a second accessible structure.
- Saved geometry (browser storage or server rows): rejected. Geometry is screen memory only; a page load starts a new layout.

## Consequences

The layouts are simple (layers or a grid) and do not avoid every edge crossing. Large graphs stay readable through the client bounds (24 open branches, 8 pages, 2,000 entity IDs and 2,000 relationship IDs), Fit, the list view and the filters. The [human checklist](../client-review-checklist.md) checks the browser look, the pointer feel and the accessibility.

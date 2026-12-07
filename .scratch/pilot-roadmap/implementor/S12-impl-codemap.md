# S12 implementation code map (installed code at e0b6ded)

Read-only map for the S12 design: 17 `/api/v1` routes (8 commands, 9 reads), client screens, retirement of legacy HTML campaign forms. Each claim has `path:line`. "!!" marks a trap or a gap that the design must handle.

---

## 1. API layer `src/smi_review/api/`

### 1.1 Modules and public names

| Module | Public names |
| --- | --- |
| `api/__init__.py:3-6` | `ApiFault`, `ApiRead`, `PresentationSettings`, `RequestContext`, `ApiRouter`, `Route`, `is_api_target` |
| `api/codes.py:7-39` | error codes, retry kinds, next actions, `ERROR_CODE_ORDER`, `RETRY_KIND_ORDER`, `ERROR_CODES`, `RETRY_KINDS`, `NEXT_ACTION`, `NEXT_ACTIONS` |
| `api/contracts.py` | `MAX_BYTES=1_048_576` (:15), `MAX_DEPTH=32` (:16), `MAX_DISPLAY_AGE_SECONDS=300` (:17), `ApiFault` (:21), `PresentationSettings` (:32), `RequestContext` (:45), `ApiRead` (:54), `owner_metadata_valid` (:75), `compose_governed` (:99), `utc` (:117), `unique_object` (:124), `parse_json` (:133), `request_identity` (:161), `envelope` (:174), `error_envelope` (:206), `json_response` (:215) |
| `api/router.py` | `is_api_target` (:20), `Route` (:27), `ApiRouter` (:46) |
| `api/AGENTS.md:3-17` | rules: "Keep other production command routes unavailable until their owning screen lands" (:9); locale is "the only S10 command" (:13); update `docs/local-review.md` and architecture with interface changes (:9) |

### 1.2 `codes.py`

| Constant | Value | Line |
| --- | --- | --- |
| `INVALID_REQUEST` | `invalid_request` | :7 |
| `NOT_FOUND` | `not_found` | :8 |
| `CSRF_REQUIRED` | `csrf_required` | :9 |
| `UNAVAILABLE` | `unavailable` | :10 |
| `CONFLICT` | `conflict` | :11 |
| `CONFIGURATION_REQUIRED` | `configuration_required` | :12 |
| `RESPONSE_TOO_LARGE` | `response_too_large` | :13 |
| `RETRY_SAME_READ` → `NEXT_RETRY_READ` | `same-read` → `retry-read` | :15, :22 |
| `RETRY_EXACT_LOCAL_RESUME` → `NEXT_RESUME_LOCAL` | `exact-local-resume` → `resume-local` | :16, :23 |
| `RETRY_NEW_HUMAN_REQUEST` → `NEXT_NEW_REQUEST` | `new-human-request` → `new-request` | :17, :24 |
| `RETRY_OPERATOR_RECONCILIATION` → `NEXT_RECONCILE` | `operator-reconciliation` → `reconcile` | :18, :25 |
| `RETRY_CONFIGURATION_REQUIRED` → `NEXT_CONFIGURE` | `configuration-required` → `configure` | :19, :26 |
| `RETRY_UNKNOWN_EXTERNAL_RESPONSE` → `NEXT_INSPECT` | `unknown-external-response` → `inspect` | :20, :27 |

The mapping is `NEXT_ACTION` (:36-38). After a change to codes, regenerate `static/client/registry.mjs` with `tools/generate_client_registry.py` (`api/AGENTS.md:11`).

### 1.3 `Route` (`router.py:26-43`)

```python
@dataclass(frozen=True)
class Route:
    method: str                                   # 'GET' | 'POST' only (:41)
    pattern: str                                  # regex, must start with '/', full-match against the path after '/api/v1' (:41-43, :114)
    parse: Callable[[dict, dict], Any]            # (document, captures) -> command
    execute: Callable[[RequestContext, Any], ApiRead]
    no_query: bool = False                        # any '?' in target -> invalid_request, also an empty '?' (:116-117)
```
- The docstring says "The locale preference is the only production command route" (:31). Update it for S12.

### 1.4 `ApiRouter` (`router.py:46-134`)

- `__init__(*, actor, csrf, capabilities=frozenset(), presentation=None, routes=(), clock=..., preferences=None)` (:49-57). Prepends `Route('GET','/bootstrap',...)` (:54). Duplicate `(method, pattern)` → `ValueError` (:55-57).
- `_bootstrap` returns `{locale, locale_preference, locales, csrf_token, workspace_id, actor_id, capabilities, navigation, presentation}` (:80-84).
- `reject(status, code=INVALID_REQUEST)` (:86-89): used by the HTTP handler for Host/Origin/length/content-type rejections (`server.py:57-60`).
- `handle(method, target, *, body=b'', csrf_tokens=())` (:91-134):
  - target with scheme/netloc/fragment or >8192 bytes → `invalid_request` (:97-98); not `/api/v1` → 404 `not_found` (:99-100); path = target minus `/api/v1` (:101).
  - **POST** (:102-108): exactly one `X-CSRF-Token`, ASCII, `hmac.compare_digest` with `self.csrf` → else 403 `csrf_required` (:103-104). Any query → `invalid_request` (:105-106). `document = parse_json(body)` (:107). `identity = request_identity(document)` (:108).
  - **GET** (:109-110): `document = parse_qs(query, keep_blank_values=True, max_num_fields=100, errors='strict')`, so each value is a list.
  - other method → `ApiFault(NOT_FOUND, 405)` (:111-112).
  - Dispatch: the first route with an equal method and `re.fullmatch(pattern, path)` (:113-115). Then `no_query` check (:116), `route.parse(document, matched.groupdict())` (:118), `route.execute(context, command)` (:120). `now = result.request_time or self.clock()` (:122). Returns `json_response(envelope(..., request_id=identity))` (:123). A path that matches but has the wrong method falls through to 404 (:124).
  - Errors: an `ApiFault` raised **after execute** on POST (the `projecting` phase) is replaced by 503 `unavailable`/`unknown-external-response` (:126). `ValueError`/`UnicodeError` → 503 after dispatch (POST: unknown-external-response, GET: same-read), else 400 (:128-131). Any other `Exception` (including an uncaught `EvidenceError`) → 503 (:132-134).
- !! `RequestContext(self.actor, self.capabilities)` (:93): the actor is always the one server human (`app.py:112`). An automation producer must come from trusted composition (`ReviewApp.worker`, `app.py:114`), not from the context.

### 1.5 Transport checks (outside the router)

| Check | Where |
| --- | --- |
| Host must be exactly one of `127.0.0.1:PORT`, `localhost:PORT` → 403 | `server.py:65-69` |
| POST: `Origin` must be exactly `http://<host>`; `Sec-Fetch-Site: cross-site` → 403 | `server.py:70-73` |
| POST: exactly one `Content-Length`, no `Transfer-Encoding`, 0 < length ≤ 1 MiB → else 413/400 | `server.py:84-90` |
| POST content type: `application/json` for API, `application/x-www-form-urlencoded` for HTML → else 415 | `server.py:91-96` |
| 10-second socket timeout | `server.py:97` |
| API POST → `app.api.handle('POST', path, body=payload, csrf_tokens=headers.get_all('X-CSRF-Token'))` | `server.py:101-104` |
| GET (API and HTML) → `app.handle('GET', path)` → `self.api.handle(method, target)` for API targets | `server.py:76-78`, `app.py:231-232` |
| Response headers: `no-store`, CSP, `nosniff`, `Referrer-Policy: same-origin` | `server.py:42-55` |

!! `app.handle` forwards API requests with **no body and no CSRF** (`app.py:232`). `app.handle('POST','/api/v1/...')` always returns 403. API POST tests must go through loopback HTTP or call `app.api.handle(...)` directly (the pattern in `tests/test_workspace_inspector.py:29-31`).

### 1.6 Command body parsing

```python
def parse_json(raw: bytes) -> dict:          # contracts.py:133
    # 0 < len <= 1 MiB else ApiFault(status=413); duplicate keys -> ApiFault (unique_object :124);
    # NaN/Infinity -> invalid; top level must be an object; depth > 32 -> invalid;
    # ANY object at ANY depth with a key in {'actor','actor_id','workspace','workspace_id',
    #   'capabilities','correlation_id'} -> invalid (:149-150)
def request_identity(document: dict) -> str:  # contracts.py:161
    # keys must be a subset of {'request_id','target','expected_head','payload'} (:163)
    # request_id must be a canonical lowercase UUID string (str(uuid.UUID(v)) == v) (:167)
```
- The router validates only `request_id` and the top-level key set. `target`, `expected_head` and `payload` are validated by each route parser.
- The only installed parser is `locale` (`workspace.py:270-277`): it requires `set(document) == {'request_id','expected_head','payload'}` (so **`target` must be absent**). `expected_head` is `None` or `int >= 1` (the `type(head) is int` check rejects `bool`). `payload == {'locale': 'en'|'ko'}`.
- The test command parser (`tests/test_client_foundation.py:46-51`) requires all four keys, `expected_head` int `== 0`, `target` str 1..100, `payload.scope_id == target`.
- !! Brief payloads must not contain the forbidden key names at any depth (`contracts.py:149`). Current brief keys do not collide (see §4.2).

### 1.7 `ApiFault`, `ApiRead`, `envelope`, `error_envelope`, `json_response`

- `ApiFault(code=INVALID_REQUEST, status=400, retry_kind=RETRY_NEW_HUMAN_REQUEST)`. An unknown code → `unavailable`, an unknown retry kind → `unknown-external-response` (`contracts.py:21-28`).
- `ApiRead` fields (`contracts.py:54-72`): `data: dict`, `allowed_actions: tuple=()`, `content_state='source_free'`, `checked_at`, `frontier`, `display_valid_until`, `dependency_expiries=()`, `metadata={}`, `receipt: dict|None=None`, `request_time: datetime|None`.
- `envelope(result, context, *, now, settings, request_id=None)` (`contracts.py:174-203`). Keys: `api_version`(1), `kind` (`'command'` if request_id else `'read'`), `correlation_id`, `data`, `allowed_actions`, `checked_at`, `frontier`, `display_valid_until`, `content_state`. Plus `request_id` for commands, and `receipt` **only** when `request_id` is set, `result.receipt is not None` and state ≠ `withheld` (:199-202). For a governed read, invalid metadata becomes `withheld` with `data = result.metadata` (:179-190). An unknown state → `ApiFault(UNAVAILABLE, 500, CONFIGURATION_REQUIRED)` (:193-194).
- `error_envelope(fault, context, now, *, request_id=None)` (`contracts.py:206-212`): the envelope of an empty source-free read with `kind='error'` and `error = {code, phase ('command' if request_id else 'request'), retry_kind, next_action}`. **Exactly these 4 keys.** !! The client parser also accepts `record_id`, `expected_head`, `current_head` and phases `read`/`configuration` (`api.mjs:41-46`), but the server never emits them. Conflict details for S12 need a server addition.
- `json_response(body, status=200)`: compact JSON, `ensure_ascii=False`. A body > 1 MiB → `ApiFault(RESPONSE_TOO_LARGE, 500, CONFIGURATION_REQUIRED)` (`contracts.py:215-220`). Because this runs after execute, a POST becomes 503 unknown-external-response (`router.py:126`).
- `compose_governed(data, owners, *, metadata, request_time=None)` (`contracts.py:99-114`): all owners valid → `governed`, checked time = earliest owner time, frontier keyed by owner, deadline = minimum expiry; else `withheld` with `metadata`.

### 1.8 Receipt use for commands

- Only `ReviewWorkspace.save_locale` sets it: `ApiRead({'locale','version'}, receipt=receipt, request_time=checked_at)`. The receipt is `{status: 'saved'|'duplicate', locale, version}` after `checked_at` is popped (`workspace.py:238-245`; owner `preferences/__init__.py:43-60`).
- The client reads `result.receipt?.version` to advance the head (`shell.mjs:43-44`).

### 1.9 Excerpt, cursor and limit helpers (all in `workspace.py`, not in `api/`)

| Name | Line | Behaviour |
| --- | --- | --- |
| `INDEX_EXCERPT = 500` | :27 | index read |
| `DETAIL_EXCERPT = 2_000` | :28 | detail and inspector |
| `_LIMIT = re.compile(r'[1-9][0-9]{0,2}')` | :29 | plus `int(limit) > 100` → invalid (:253); default 25 (:255) |
| `_ROUTE_ID = [a-z0-9-]{1,64}` | :30 | source-capability IDs |
| `_EXEMPT` keys | :32-35 | `id, kind, state, status, origin, availability, operator, unknown_handling, review_status, field, method, provider, unreadable, body_state, exclusion, source_mode, actor_kind, method_version, platform, namespace, predicate, importance, basis, recorded_by, prepared_by, next_cursor, truncated_fields` |
| `_CODE_LISTS` | :37 | `unknowns, truncated_fields, product_ids, known_accounts` (+ any `*_ids`) |
| `_JUDGMENT_LISTS` | :39 | `judgments, conflicts`: `reason` is human text only inside these lists |
| `_text_key(key, context)` | :42-45 | `reason` → cut only in a judgment list; else cut unless the key is exempt, `*_id` or `*_at` |
| `excerpt(value, limit)` | :48-96 | iterative walk. A string under a text key is cut to `limit` code points. Each object that had a cut gets `truncated_fields` = sorted cut keys. A string list entry is cut when the list's key is not a code list. The mark goes on the object that holds the list (:87-91) |
| `source_link(reference)` | :99-111 | http/https only, a host is required, no userinfo, else `None` |
| `encode_cursor((datetime, str))` | :114-116 | base64url without padding of `[iso_utc, uuid]` |
| `decode_cursor(cursor)` | :119-132 | alphabet `[A-Za-z0-9_-]{1,1024}`, a 2-string list, aware time, canonical UUID; any failure → `ApiFault()` 400 |
| `_one(document, key)` | :135-141 | a query key at most once; else `ApiFault()` |
| `_uuid(value)` | :144-150 | canonical UUID or `ApiFault()` 400 |

!! `excerpt` is applied to S10 reads only (`workspace.py:209,219,232`). New S12 reads must call it themselves. Add new code/enum keys to `_EXEMPT` where they must not be cut.

---

## 2. `src/smi_review/workspace.py` — `ReviewWorkspace`

- Constructor (:169-174): `ReviewWorkspace(campaigns: CampaignStore, evidence: EvidenceSetReader, knowledge: KnowledgeStore, preferences: LocalePreferences)`. Attributes `campaign_store`, `evidence_sets`, `knowledge`, `preferences`. Mutable `source_capabilities=None`, `configuration_digest=None` are set by composition.
- `_owner_fault(error)` (:153-158): `code.endswith('not_found')` → 404 `not_found`/same-read; `PREFERENCE_CONFLICT` (`'locale_preference_conflict'`, `preferences/__init__.py:13`) → 409 `conflict`/new-human-request; **everything else → 503 `unavailable`/same-read**. !! For S12, `brief_version_conflict`, `shortlist_version_conflict`, `*_request_conflict`, `invalid_brief.*`, `human_action_required` and similar codes would all become 503. A command fault map is needed (the precedent is `graph_routes.py:29,88-94`: REQUEST_CODES → 400, `*_not_found` → 404, else 503).

| Method | Line | Owner call | Result |
| --- | --- | --- | --- |
| `_capabilities()` | :176 | — | `CONFIGURATION_REQUIRED` 503 if not composed |
| `source_routes(ctx, _query)` | :181 | `SourceCapabilities.read_all` | `{registry_version, configuration_digest, routes}` |
| `source_route(ctx, route_id)` | :190 | `.read(route_id)`; `UNKNOWN_SOURCE_ROUTE` → 404 | the entry |
| `campaigns(ctx, cursor, limit)` | :199 | `campaign_store.campaign_page(actor, after, limit)` + `evidence_sets.list_sets` + `knowledge.list_catalogs` | `excerpt({campaigns, next_cursor, inputs:{dataset_count, catalog_count}}, 500)`, actions `('create_campaign',)`, `request_time=page['checked_at']` |
| `campaign(ctx, campaign_id)` | :211 | `read_campaign_overview` | `excerpt(overview, 2000)`; actions `revise_brief` (human only), `open_planning`, `inspect_comparison` (if any candidates) (:217-218) |
| `evidence(ctx, selection_id, include_synthetic=False)` | :221 | `read_candidate_evidence` | `withheld` / `empty` / `compose_governed(...)` with metadata `{selection, reason:'unavailable'}` |
| `save_locale(ctx, command)` | :238 | `preferences.save(actor, request_id, expected_head, locale)` | receipt (§1.8) |
| `routes()` | :247-295 | — | the tuple below |

Registered routes (`workspace.py:289-295`):

| Method | Pattern (after `/api/v1`) | Parser | no_query |
| --- | --- | --- | --- |
| GET | `/campaigns` | `index` (:249): keys ⊆ {cursor, limit} | no |
| GET | `/source-capabilities` | `sources` (:279): empty | yes |
| GET | `/source-capabilities/(?P<route_id>.+)` | `source` (:284) | yes |
| GET | `/campaigns/(?P<campaign_id>[^/]+)` | `detail` (:257): no query, `_uuid` | no |
| GET | `/evidence/candidates/(?P<candidate_id>[^/]+)` | `inspector` (:262): keys ⊆ {synthetic}, `true`/`false` | no |
| POST | `/preferences/locale` | `locale` (:270) | — |

- Router wiring: `ApiRouter(actor=self.actor, csrf=self.csrf, routes=(*self.workspace.routes(), *graph_page_routes(self.graph)), preferences=..., capabilities=..., presentation=PresentationSettings(display_max_age_seconds, revalidation_interval_seconds))` (`app.py:143-148`).
- Composition: `ReviewApp(...)` is built in `configuration/composition.py:133`. It then sets `app.workspace.source_capabilities` and `configuration_digest` (`composition.py:155-156`).
- `request_time` / `checked_at` flow: the owner runs `SELECT now()` in its transaction (`reads.py:118,149`; `preferences/__init__.py:51`) → `ApiRead(request_time=...)` → the router uses it as `now` (`router.py:122`) → `envelope` uses `checked=utc(now)` for source-free reads (`contracts.py:177,197`). For governed reads `checked_at` is the earliest owner checked time (`contracts.py:110`), and it must not be after `now` (`contracts.py:182`).
- !! Owner write methods (`start`, `revise_brief`, `recommend`, ...) return no `checked_at`. A command `ApiRead` without `request_time` uses the process clock (`router.py:122`).

---

## 3. `src/smi_review/app.py`

### 3.1 `ReviewApp.__init__` composition (`app.py:104-148`)

| Attribute | Line | Value |
| --- | --- | --- |
| `actor` | :112 | `ActorContext(workspace_id, actor_id, "human")` (default `local-marketer`) |
| `worker` | :114 | `ActorContext(workspace_id, "local-rule-preparation", "automation")` |
| `campaigns` | :115 | `CampaignStore(db, workspace_id, model_route, model_transport, model_credential)` |
| `knowledge` | :116 | `KnowledgeStore` |
| `evidence` | :121 | `EvidenceSetReader` |
| `planning` | :131 | `CampaignPlanning` |
| `tasks` | :132-133 | `AcquisitionTasks(..., authority=TaskAuthority(campaign_humans={actor_id}, campaign_automations={worker.actor_id}, proposal_approvers={actor_id}, schedule_operators=...))` |
| `recommendations` | :137 | `CampaignRecommendations(self.campaigns, self.tasks)` |
| `inbox` | :138 | `CompletionInbox(db, workspace_id)` |
| `csrf` | :141 | `secrets.token_urlsafe(32)`. A new token on each construction, so a restart invalidates old tokens |
| `preferences` | :142 | `LocalePreferences` |
| `workspace` | :143 | `ReviewWorkspace(self.campaigns, self.evidence, self.knowledge, self.preferences)` |
| `api` | :144-148 | `ApiRouter` (§2) |

Other helpers: `page()` :150; `_campaign()` :153 (`read_campaign` + last brief); `_campaign_page` :157; `_regeneration_page` :163; `_brief_page` :167; `_comparison_page` :179; `_planning_page` :205; `_task_page` :217. Form parsers: `brief_from_form` :47-77 (constructs `Brief(...)` directly, **not** through `Brief.from_document`); `selections_from_form` :80-98.

### 3.2 Dispatch

- `handle(method, target, form)` (:229): API → `self.api.handle(method, target)` (:231-232). Else GET → `_get` (:336), POST with form → `_post` (:503). Else 405.
- `_post` CSRF: `secrets.compare_digest(one(form,'csrf'), self.csrf)` else `invalid_form` (:504-505).
- Error projection (:241-334): psycopg → 503 `database_unavailable`; `*not_found` → 404; code containing `conflict` → 409; else 422 (:242-243). Recoverable re-render branches for campaign routes: `/inbox/{id}/regenerate` (:246-249), `/campaigns` (:304-305), `/campaigns/{id}/(interpretations|current-comparisons|recommendations|ranked-recommendations)` (:306-308), `/campaigns/{id}/briefs` (:309-311), `/comparisons/{id}/shortlists` (:312-314). Fallback is the generic error page (:333). !! `POST /campaigns/{id}/comparisons` (frozen dataset) has **no** re-render branch.

### 3.3 Legacy campaign routes

| Method + path | Matcher | Owner calls | Renders / redirect |
| --- | --- | --- | --- |
| GET `/` | :478-481 | `campaigns.campaign_page(actor, limit=1)` (503 probe) | `views.workspace_index()` `views.py:134` |
| GET `/campaigns/new` | :482-483 | `_brief_page(None, query)` :167 → `knowledge.list_catalogs`, `knowledge.catalog(id).document` | `views.brief_form` `views.py:156`, or `views.empty_inputs` `views.py:127` |
| POST `/campaigns` | :679-681 | `campaigns.start(brief_from_form(form), actor, request_id=)` | 303 `/campaigns/{campaign_id}` |
| GET `/campaigns/{id}` | :484-489 | `_campaign_page` :157 → `read_campaign`, `interpretation_capability`, `evidence.list_sets` | `views.campaign_page` `views.py:224` |
| GET `/campaigns/{id}/edit` | :484-488 | `_brief_page(campaign_id, query)` | `views.brief_form` |
| POST `/campaigns/{id}/briefs` | :682-687 | `revise_brief(id, brief_from_form(form), actor, expected_version=int, request_id=)` | 303 `/campaigns/{id}` |
| POST `/campaigns/{id}/interpretations` | :688-695 | fields ⊆ {csrf, request_id, brief_id, expected_version}; `interpret_criteria(id, brief_id, actor, expected_version, request_id)` | 303 `/campaigns/{id}` |
| POST `/campaigns/{id}/current-comparisons` | :706-713 | fields ⊆ {csrf, request_id, brief_id, interpretation_id}; `prepare_current_comparison(id, brief_id, self.worker, request_id=, interpretation_id=)` | 303 `/comparisons/{comparison_id}` |
| POST `/campaigns/{id}/recommendations` and `/ranked-recommendations` | :696-705 | fields ⊆ {csrf, request_id, brief_id, interpretation_id, expected_brief_version, expected_shortlist_version}; `recommendations.recommend(id, brief_id, self.worker, ranked=..., expected_brief_version, expected_shortlist_version, request_id, interpretation_id)` | 303 `/shortlists/{id}`, else `/campaigns/{id}` |
| POST `/campaigns/{id}/comparisons` (frozen dataset, **keep**) | :714-728 | fields ⊆ {csrf, request_id, brief_id, dataset_id, interpretation_id}; `knowledge.prepare(dataset_id, catalog_id, worker, request_id=f"review:{rid}")` + `campaigns.prepare_comparison(id, brief_id, run_id, worker, request_id, interpretation_id)` | 303 `/comparisons/{id}` |
| GET `/comparisons/{id}` | :490-492 | `_comparison_page` :179 → `read_comparison`, `_campaign`, `knowledge_query` or `evidence.read(dataset_id)`; optional `?shortlist_id=` → `read_shortlist` (must have the same comparison, else `selection_not_in_comparison`) | `views.comparison_page` `views.py:359` |
| POST `/comparisons/{id}/shortlists` | :729-740 | `action` ∈ {draft, confirm}; confirm needs `reviewed=yes`; `save_shortlist(id, selections_from_form(form), actor, confirmed, expected_version, request_id, source_shortlist_id)` | 303 `/shortlists/{id}` |
| GET `/shortlists/{id}` | :493-500 | `read_shortlist`, `_campaign`, `read_comparison`, source, `tasks.read_campaign_discovery(shortlist_id)` | `views.shortlist_page` `views.py:429` |
| GET `/inbox/{id}/regenerate` | :393-395 | `_regeneration_page` :163 → `recommendations.regeneration_offer(event_id, actor)` | `inbox_views.regeneration` `inbox_views.py:47` |
| POST `/inbox/{id}/regenerate` | :561-571 | fields ⊆ {csrf, request_id, brief_id, interpretation_id, expected_brief_version, expected_shortlist_version}; `recommendations.regenerate(event_id, actor, producer=self.worker, brief_id, request_id, expected_brief_version, expected_shortlist_version, interpretation_id)` | 303 `/shortlists/{id}`, else back |
| Related (not in scope): GET `/campaigns/{id}/planning` :473; GET `/campaigns/{id}/tasks/new` :415; POST `/campaigns/{id}/tasks` :594; POST `/campaigns/{id}/(plans|notes)` :661; GET `/inbox` :396; GET `/inbox/{id}` :398 | | | |

Order trap: `/campaigns/new` (:482) must stay before `/campaigns/([^/]+)(/edit)?` (:484). `/campaigns/{id}/planning` (:473) is matched before them.

### 3.4 Links and forms that target legacy routes

| File:line | Target | Text |
| --- | --- | --- |
| `views.py:112` | `{local_url}/campaigns/new` | "Create a brief" (request_error page) |
| `views.py:138` | `/campaigns/new` | "Create a brief" (`data-i18n="campaigns.create"`, home) |
| `views.py:167` | GET form `/campaigns/new` | catalog switch |
| `views.py:170-171` | POST `/campaigns/{id}/briefs` or `/campaigns` | brief form `#brief-form` |
| `views.py:225` | `/campaigns/{id}/edit` | "Revise brief" |
| `views.py:226` | `/campaigns/{id}/planning` | "Measurement plans and decision notes →" |
| `views.py:236` | POST `/campaigns/{id}/interpretations` | interpretation form |
| `views.py:261` | POST `/campaigns/{id}/recommendations` | deterministic recommend form |
| `views.py:263` | POST `/campaigns/{id}/ranked-recommendations` | ranked form |
| `views.py:269` | `/shortlists/{id}` | "Saved ranked outcome" |
| `views.py:275` | POST `/campaigns/{id}/current-comparisons` | current-KB comparison form |
| `views.py:278` | POST `/campaigns/{id}/comparisons` | frozen dataset form (keep) |
| `views.py:283` | `/comparisons/{id}` | "Review comparison · {prepared_at}" |
| `views.py:286` | `/shortlists/{id}` | "Revision {version} · {status}" |
| `views.py:290` | `/campaigns/{id}/tasks/new` | "Submit offline acquisition" |
| `views.py:360` | `/campaigns/{id}` | "← Campaign and revision history" (comparison page) |
| `views.py:376` | POST `/comparisons/{id}/shortlists` | `#shortlist-form` (buttons draft/confirm :426) |
| `views.py:379` | `/shortlists/{id}` | "revision {version}" |
| `views.py:430` | `/campaigns/{id}` | "← Campaign and revision history" (shortlist page) |
| `views.py:430` | `/comparisons/{id}?shortlist_id={id}` | create successor revision |
| `views.py:443` | `/shortlists/{source_shortlist_id}` | "original revision" |
| `inbox_views.py:39` | `/campaigns/{id}`, `/shortlists/{id}` | "Campaign", "Original saved shortlist" |
| `inbox_views.py:41` | `discovery["regeneration_href"]` | "Offer to regenerate" |
| `inbox_views.py:51,83,89` | POST `/inbox/{id}/regenerate` (`#new-request`) | regenerate form, "Reload current context" link :83; exact-reopen forms :76-79 |
| `inbox_views.py:72` | `/shortlists/{id}` | "Saved successor" |
| `planning_views.py:18` | `/campaigns/{id}` | "← Campaign and shortlist history" |
| `planning_views.py:39,42` | `/shortlists/{id}` | "Pinned shortlist" |
| `task_views.py:21` | `/campaigns/{id}` | campaign id |
| `task_views.py:25` | `/campaigns/{id}/tasks/new` | "Review the current brief before s…" |
| `workspace.mjs:202` | `/campaigns/{id}` | `LABEL.openPage` (`campaigns.openPage`) |
| `workspace.mjs:203` | `/campaigns/{id}/edit` | `LABEL.revise` (if `revise_brief`) |
| `workspace.mjs:204` | `/campaigns/{id}/planning` | `LABEL.planning` (if `open_planning`) |
| `navigation.json:27-29` | prefixes `/campaigns`, `/comparisons`, `/shortlists` | `campaigns` destination, href `/` |
| `smi_tasks/notifications/store.py:90` | `regeneration_href = f"/inbox/{event_id}/regenerate"` | built by the **task owner** |

!! `regeneration_href` is a hard-coded HTML route in a domain owner. It also acts as the admission gate in `CampaignRecommendations.regenerate` (`smi_tasks/campaigns/__init__.py:107`). It is asserted literally in `tests/test_campaign_regeneration.py:54`.
!! `static/review.js:3-30` drives `#brief-form` (brand → product filter, add criterion). It must be retired with the brief form or kept.

---

## 4. Owners

### 4.1 `smi_campaigns.store.CampaignStore` (`store.py:41`)

`require(cond, code)` raises `EvidenceError(code)` (`contracts.py:18-20`). `_request(rid)`: non-blank, ≤ 200 chars, else `invalid_campaign_request_id` (`store.py:37-38`). `_human` → `human_action_required` (:57-59).

| Method | Line | Signature | Returns |
| --- | --- | --- | --- |
| `start` | :76 | `(brief: Brief, actor, *, request_id)` human | `{status:'created'|'duplicate', campaign_id, brief_id, brief_version:1}` |
| `revise_brief` | :99 | `(campaign_id, brief, actor, *, expected_version:int>=1, request_id)` human | `{status:'revised'|'duplicate', brief_id, brief_version}` |
| `read_campaign` | :121 | `(campaign_id, actor)` | `{campaign_id, owner_id, created_at, brief_version, shortlist_version, briefs[{id,version,document,executable_profile,recorded_by,recorded_at}], ranking_assessments[read_ranking_assessment], interpretations[read_interpretation], comparisons[{id,brief_id,prepared_at,prepared_by}], shortlists[{id,comparison_id,brief_id,version,status,recorded_by,actor_kind,method_version,ordering,selection_summary,source_shortlist_id,recorded_at}]}` |
| `interpretation_capability` | :145 | `(actor)` | `{status:'configured'|'unavailable', execution_mode, reason}` |
| `read_interpretation` | :160 | `(interpretation_id, actor)` | `{interpretation_id, campaign_id, brief_id, brief_version, status, reason, request_id, requested_by, generated_by{actor_id:'campaign-criteria-model',kind}, original_input, configuration, operation_id, usage, executable_profile, recorded_at, finished_at}` |
| `interpret_criteria` | :179 | `(campaign_id, brief_id, actor, *, expected_version, request_id)` human; claim commit → model I/O → outcome | `read_interpretation(...)` (status ∈ schema enum; failures are **returned**, not raised) |
| `require_current_brief` | :238 | `(campaign_id, brief_id, actor, *, expected_version, connection)` | `{brief_id, version, document}`, `FOR SHARE` |
| `list_campaigns` | :255 | `(actor, *, after=None, limit=None)` | list of heads |
| `campaign_page` | :274 | `(actor, *, after=None, limit=25)` → `reads.campaign_page` | `{campaigns, checked_at, next_after}` |
| `read_campaign_overview` | :278 | → `reads.read_campaign_overview` | see §4.3 |
| `read_candidate_evidence` | :282 | `(candidate_id, actor, *, include_synthetic=False, connection=None)` | `{outcome, checked_at, data, owners?}` |
| `prepare_comparison` | :287 | `(campaign_id, brief_id, knowledge_run_id, actor, *, request_id, include_synthetic=False, interpretation_id=None)` | `{status:'prepared'|'duplicate', comparison_id, method:'rule_based', coverage}` (:347, :320) |
| `prepare_current_comparison` | :349 | `(campaign_id, brief_id, actor, *, request_id, include_synthetic=False, interpretation_id=None, max_age_seconds=None, connection=None)` | `{status:'prepared'|'duplicate', comparison_id, method, coverage}` (:418, :372) |
| `recommend` | :420 | `(campaign_id, brief_id, actor, *, expected_brief_version, expected_shortlist_version, request_id, include_synthetic=False, interpretation_id=None, max_age_seconds=None)` automation | `{status:'generated'|'duplicate', shortlist_id, version}` (:480, :448) |
| `read_ranking_assessment` | :482 | `(assessment_id, actor, *, include_synthetic=False, connection=None)` | `{assessment_id, campaign_id, brief_id, comparison_id, shortlist_id, status, reason, configuration, operation_id, usage, producer, review_required, recorded_at, finished_at, candidates[{candidate_id, account_key, support_state, input, judgment}]}` (:494-501) |
| `recommend_ranked` | :504 | same parameters as `recommend`, automation | `read_ranking_assessment(...)` (status `succeeded|blocked|...|stale|in_progress`) (:558, :622) |
| `read_comparison` | :666 | `(comparison_id, actor, *, purpose='display', include_synthetic=False, connection=None)` | `{comparison_id, campaign_id, brief_id, source_mode, knowledge_query, knowledge_run_id, dataset_id, digest, method, method_version, coverage, executable_profile, execution_profile, criteria_interpretation_id, prepared_by, actor_kind, prepared_at, candidates[{candidate_id, account_key, account_id, origin, support_state, body, ranking_input, ranking_judgment, evidence}]}` (:695-712) |
| `save_shortlist` | :713 | `(comparison_id, selections: tuple[Selection,...], actor, *, confirmed: bool, expected_version: int>=0, request_id, include_synthetic=False, source_shortlist_id=None)` human | `{status:'confirmed'|'draft'|'duplicate', shortlist_id, version}` (:794, :743) |
| `read_shortlist_context` | :796 | `(shortlist_id, actor)` | `{shortlist_id, brief_id, version, method_version, ranked, campaign{campaign_id, shortlist_version, briefs[current only], interpretations}}` (:816-822) |
| `read_shortlist` | :824 | `(shortlist_id, actor, *, include_synthetic=False, purpose='display', connection=None)` | `{shortlist_id, campaign_id, brief_id, comparison_id, version, status, source_shortlist_id, recorded_by, actor_kind, recorded_at, method_version, ordering, selection_summary, executable_profile, execution_profile, ranking_assessment, coverage, coverage_assessment, current_shortlist_version, selected[{candidate_id, account_key, account_id, reason, reason_basis, reason_state, position, gaps, support_manifest, rationale, support_ids, acknowledged_unknowns, evidence, review_required}], exploratory:True, review_required}` (:843-879) |
| `shortlist_support` | :881 | `(shortlist_id, actor, *, connection=None)` | `{campaign_id, brief_id, dataset_id, statuses, dependencies}` |

!! `read_campaign` (the legacy page) contains `interpretations` and `ranking_assessments`. `read_campaign_overview` (the API) contains neither (`reads.py:167-179`). The S12 detail needs another read or a widened overview.
!! No owner read returns `checked_at` except `reads.*` (`campaign_page`, `read_campaign_overview`, `read_candidate_evidence`).

`EvidenceError` codes raised by `store.py` (code: lines): `automation_action_required` 433,519 · `brief_brand_not_found` 64 · `brief_product_scope_invalid` 66 · `brief_version_conflict` 112,252,321,375,751 · `campaign_brief_not_found` 301,374 · `campaign_not_found` 73 · `campaign_request_conflict` 87,110 · `comparison_catalog_mismatch` 311 · `comparison_not_found` 650 · `comparison_request_conflict` 318,370 · `comparison_support_changed` 326,329,397 · `criteria_interpretation_not_executable` 305,380 · `criteria_interpretation_not_found` 168 · `criteria_interpretation_request_conflict` 195 · `duplicate_selected_account` 727 · `human_action_required` 59 · `invalid_campaign_request_id` 38 · `invalid_evidence_purpose` 669 · `invalid_expected_brief_version` 103,246,435,521 · `invalid_selection` 722,724 · `invalid_selection_support` 766 · `invalid_selection_unknowns` 767 · `invalid_shortlist_version` 436,522,721 · `model_credential_unavailable` 150,206 · `model_live_disabled` 155,211 · `model_original_input_missing` 212 · `model_route_unavailable` 149,205 · `model_transport_classification_mismatch` 152,208 · `ranking_assessment_not_found` 491 · `ranking_in_progress_or_uncertain` 538 · `ranking_request_conflict` 531 · `selection_not_in_comparison` 748,757 · `selection_reason_or_support_unavailable` 761,769 · `selection_requirement_not_met` 773 · `selection_requires_relevance_support` 771 · `selection_support_not_permitted` 776 · `selection_unknowns_not_acknowledged` 772 · `shortlist_not_found` 811,833,888 · `shortlist_request_conflict` 446,742 · `shortlist_version_conflict` 450,535,744,749. The model codes at 149-212 inside `interpret_criteria` are caught and stored as the outcome (:223-225). They raise only in `interpretation_capability`, where they are also caught (:157-158). Codes from called owners (`KnowledgeStore.catalog`, knowledge queries, ingestion) can also propagate, e.g. from `_brief_document` (:63).

### 4.2 `Brief` / `Criterion` / `Selection` (`smi_campaigns/contracts.py`)

- `Criterion(id, label, kind, value=None, required=True, operator='include', unknown_handling='acknowledge')` (:38-55). `kind` ∈ `SUPPORTED_KINDS` (:13-14). `operator` ∈ {include, exclude}. `unknown_handling` ∈ {acknowledge, defer}.
- `Brief(catalog_id, brand_id, product_ids, objective, target_market, platforms, criteria, known_accounts=(), context={}, publication_from=None, publication_to=None, original_input=None)` (:58-73). `context` keys ⊆ `CONTEXT_FIELDS = {campaign_dates, budget, currency, audience_detail}` (:15). `known_accounts` are `ExternalKey(platform, namespace, kind='account', native_id)` (`smi_ingestion/contracts.py:22-26`).
- `Brief.from_document(document)` (:112-131): required keys `{catalog_id, brand_id, product_ids, objective, target_market, platforms, criteria}`, each missing → `invalid_brief.<key>`. `product_ids`/`platforms`/`criteria` must be lists. `known_accounts` is an optional list. Allowed extras: `known_accounts, context, publication_from, publication_to, original_input`, else `unknown_brief_field`. A `TypeError`/`ValueError` in construction (e.g. an unknown criterion key) → `invalid_brief`. Then `validate()`.
- `Brief.validate()` (:75-96) codes: `invalid_brief.{catalog_id|brand_id|objective|target_market}`, `invalid_brief.product_ids`, `invalid_brief.platforms` (non-empty), `invalid_brief.criteria` (non-empty), `invalid_brief.criterion`, `invalid_brief.criterion_kind`, `invalid_brief.criterion_value`, `invalid_brief.criterion_policy`, `duplicate_brief_criterion`, `invalid_brief.known_accounts`, `invalid_brief.known_account`, `duplicate_known_account`, `invalid_brief.context`, `invalid_brief.original_input`, `invalid_brief_window` / `brief_window_requires_timezone` (`window_time` :27-35), `invalid_brief.window_order`.
- `Brief.document()` (:98-110) is the JSON-shaped dict. It drops `original_input` when `None` to keep legacy digests.
- `Selection(candidate_id, reason=None, support_ids=(), acknowledged_unknowns=())`. `Selection.from_document` allows keys ⊆ {candidate_id, reason, support_ids, acknowledged_unknowns}, else `invalid_selection` (:134-150). The form parser builds `Selection` directly (`app.py:96-98`). Order = `position_*` when `source_shortlist_id` is given (`app.py:91-95`).
- The example brief file is `examples/campaigns/hero-cushion-brief.json` (`tests/test_campaigns.py:24-25`).

### 4.3 `smi_campaigns/reads.py`

- Constants: `PAGE_LIMIT=100` :26, `MEMBER_LIMIT=100` :27, `JUDGMENT_STATES` :28, `STORED_DEPTH=32` :30, codes `source_policy_denied` :34, `superseded_review_required` :35, `source_policy_unreadable` :36, `synthetic_evidence_excluded` :37, `campaign_brief_unreadable` :38, `candidate_body_unreadable` :39, `candidate_identity_unreadable` :40.
- `_decode(raw)` (:54-62): JSON text → value; a loader error or depth > 32 → `_UNREADABLE` sentinel. Queries select `document::text` so that tampered JSON cannot raise (:113, :154).
- `_readable_brief` (:69-73): string `objective, brand_id, target_market, catalog_id`; criteria list with string `id, label, kind, operator, unknown_handling`, bool `required`, value str|None. `_readable_body` (:76-82): `judgments` list (fields `criterion_id, label, unknown_handling, review_status, state ∈ JUDGMENT_STATES`, bool `required`, `support_ids` list[str], optional str `reason`) and `unknowns` list[str]. `_readable_account` (:85-86): exactly 4 string keys.
- Public: `campaign_page(store, actor, *, after, limit)` :96 (`invalid_campaign_page` :107,110; an unreadable item is `{campaign_id, unreadable}`); `read_campaign_overview(store, campaign_id, actor)` :134 (non-UUID → `campaign_not_found` :143). It returns `{campaign_id, owner_id, created_at, brief_version, shortlist_version, briefs[{id,version,document,executable_profile,recorded_by,recorded_at} | {id,version,unreadable}], comparisons[{id,brief_id,prepared_at,prepared_by,source_mode,candidates[{candidate_id,position}]}], shortlists[{id,comparison_id,brief_id,version,status,recorded_by,actor_kind,method_version,source_shortlist_id,recorded_at}], checked_at}` (:167-179). Also `campaign_validity(connection, candidate_id)` :182 → `{checked_at, frontier: sha256, expiries: []}`; `read_candidate_evidence(...)` :240 (codes `invalid_synthetic_visibility` :259, `comparison_candidate_not_found` :261,270), data keys :356-361; `_values` :367.
- Excerpt rules live in `workspace.excerpt` (§1.9), not in `reads.py`. `reads.py` only bounds members (100) and marks `truncated` (:281, :336).

### 4.4 `comparison.py` / `coverage.py`

- `build_comparison(brief, source, knowledge, *, current_knowledge=False) -> (candidates, coverage)` (`comparison.py:36-132`). Each output item is `{account_key, account_id, origin, body, dependencies}` (:112-114). `body = {judgments[{criterion_id, label, state, required, unknown_handling, reason, support_ids, review_status}], unknowns, coverage:'selected_caption_observations', observations, exploratory:True}` (:91-95, :113). For current-KB it adds `support_manifest`, `source_dates[{observation_id, captured_at, source_as_of, ingested_at}]`, `coverage='bounded_current_knowledge'`, and `assessment ∈ {excluded_on_required_evidence, deferred_unknown_requirements, eligible_with_explicit_gaps}` (:115-123).
- Coverage keys: `{requested, actual_observation_ids, candidate_count, requested_publication_from, requested_publication_to, scope}` (:124-126). For current-KB it also has `scope='bounded_current_knowledge', candidate_limit=100, candidate_limit_reached, retrieval, unknowns, discovery_seeds, ordering='pinned_query_account_support_order', ranking='unranked'` (:127-131).
- !! There is **no `CANDIDATE_LIMIT` constant**. `candidate_limit=100` is a literal at `comparison.py:128`. Method versions are `METHOD_VERSION='campaign-caption-comparison-v1'` :12 and `CURRENT_METHOD_VERSION` :11. `structured_profile(document, brief_id, version)` :18-28. `RECOMMENDATION_METHOD_VERSION` is in `store.py:34`.
- `coverage.assess(candidates, comparison_id, assessed_at)` (`coverage.py:19-48`) stores `{profile: PROFILE(:6-16), assessed_at, clock_basis:'server_utc', inputs{comparison_id, candidate_ids}, result{sufficient, reasons[insufficient_quantity|insufficient_relevance|insufficient_freshness], eligible_candidates, relevant_candidates, fresh_candidates, stale_candidates, unknown_capture_candidates}}` in `shortlist_revisions.coverage_assessment`. `read_shortlist` gates `inputs`/`result` by support and adds `support_state` (`store.py:868-870`).
- Ranking: table `campaign_ranking_assessments` (§4.6). Read by `read_ranking_assessment` (`store.py:482`). Included in `read_campaign` (:137) and `read_shortlist.ranking_assessment` (:876).

### 4.5 `smi_tasks`

- `CampaignRecommendations(campaigns, tasks)` (`smi_tasks/campaigns/__init__.py:17-21`):
  - `recommend(campaign_id, brief_id, actor, *, ranked=False, **options)` (:23-33). Calls `recommend_ranked` or `recommend` with `options` (`expected_brief_version`, `expected_shortlist_version`, `request_id`, `include_synthetic`, `interpretation_id`, `max_age_seconds`). Then, if `shortlist_id` is set, it calls `tasks.submit_campaign_discovery(shortlist_id, actor, include_synthetic=...)`; the **producer** is the admitting actor. It returns the owner result unchanged (no discovery disposition).
  - `read(shortlist_id, actor, *, include_synthetic=False)` (:35-38) → `{shortlist, enrichment}`.
  - `regeneration_offer(event_id, actor)` (:40-53) → `{event (CompletionInbox.read), campaign (read_shortlist_context.campaign), source_shortlist_id, ranked, actions[read_regeneration]}`. `campaign_discovery_completion_not_found` (:45).
  - `read_regeneration(request_id, actor)` (:55-67) → `{request_id, event_id, source_shortlist_id, body, initiator, producer, ranked, outcome, recorded_at}`. `campaign_regeneration_not_found` (:62).
  - `regenerate(event_id, actor, *, producer, brief_id, expected_brief_version, expected_shortlist_version, request_id, interpretation_id=None, include_synthetic=False)` (:69-128). Human actor and automation producer (:80-83). `request_id` ≤ 200 (:84-85). !! `str(uuid.UUID(event_id))` raises **`ValueError`** on a bad UUID (:86). Advisory lock, digest conflict → `campaign_regeneration_request_conflict` (:99). Completed → stored outcome (:100-101). New: `authority.require_campaign(producer)` (:104), the `regeneration_href` gate → `campaign_regeneration_unavailable` (:107-108), nested `'regeneration:'+uuid4` (:112). It returns `outcome = {status, shortlist_id?, version?, assessment_id?, reason?, operation_id?}` (:120). `in_progress` is not recorded (:123-128).
- `AcquisitionTasks.submit_campaign_discovery(shortlist_id, actor, *, include_synthetic=False) -> dict|None` (`smi_tasks/store.py:95`). Requires `authority.require_campaign(actor)` (→ `campaign_task_authority_required`, `contracts.py:151-155`). Statuses `refused|not_needed|submitted` (:116-176). Returns `read_campaign_discovery(...)` (:181).
- `read_campaign_discovery(shortlist_id, actor)` (`store.py:183-195`) → `None` or `{shortlist_id, status, reason, task_id, task (AcquisitionTasks.read), initiator{actor_id, kind}, recorded_at}`.
- `CompletionInbox` (`smi_tasks/notifications/store.py:13`): `list(actor)` :36 (newest 100), `read(event_id, actor)` :48 (`completion_event_not_found`), `read_task` :60. `_view` (:69-99) → `{event_id, task_id, task_href:'/tasks/{id}', created_at, outcome, message, coverage, failure, publications[{publication_id, href ('/knowledge/publications/{id}?include_synthetic=yes' or None), available_members, unavailable_members}], campaign_discovery: None | {campaign_id, shortlist_id, regeneration_href, reason}, current_coverage{available_members, unavailable_members}}`.

### 4.6 Tables

| Table | File:line | Columns |
| --- | --- | --- |
| `campaigns` | `smi_campaigns/schema.sql:1` | id uuid PK, workspace_id, owner_id, request_id, request_digest, brief_version int=1, shortlist_version int=0, created_at; UNIQUE(workspace_id, request_id) |
| `campaign_briefs` | :13 (+ :27) | id, campaign_id→campaigns, version, document jsonb, request_id, request_digest, recorded_by, recorded_at, executable_profile jsonb (nullable); UNIQUE(campaign_id, version), (campaign_id, request_id) |
| `comparison_drafts` | :29 (+ :112-130) | id, campaign_id, brief_id, knowledge_run_id (nullable since :116), dataset_id (null), dataset_digest (null), method_version, request_id, request_digest, coverage jsonb, prepared_by, actor_kind, prepared_at, criteria_interpretation_id, knowledge_query_result_id; CHECK `comparison_source_mode` (:124); UNIQUE(campaign_id, request_id) |
| `comparison_candidates` | :46 (+ :143-144) | id, comparison_id, position, account_key jsonb, account_id, origin ∈ {marketer_known, retrieved, both}, body jsonb, ranking_input, ranking_judgment |
| `comparison_support` | :58 | id identity, candidate_id, observation_id, source_assertion_id (null since :120), interpretation_id |
| `shortlist_revisions` | :66 (+ :132-140, :170) | id, campaign_id, brief_id, comparison_id, version, status ∈ {draft, confirmed, generated}, request_id, request_digest, recorded_by, recorded_at, actor_kind='human', method_version, ordering, selection_summary jsonb, source_shortlist_id, coverage_assessment jsonb |
| `shortlist_selections` | :81 (+ :138) | id, revision_id, candidate_id, reason, reason_basis='human_supplied', support_ids uuid[], acknowledged_unknowns jsonb, reason_withdrawn bool, position int |
| `campaign_criteria_interpretations` | :94 | id, campaign_id, brief_id, request_id, request_digest, requested_by, status ∈ {in_progress, succeeded, blocked, invalid, refused, incomplete, meter_failure, transport_uncertain, stale}, reason, configuration, operation_id, usage, executable_profile, recorded_at, finished_at; UNIQUE(campaign_id, request_id) |
| `campaign_ranking_assessments` | :146 | id, campaign_id, brief_id, comparison_id UNIQUE, shortlist_id UNIQUE, request_id, request_digest, producer_id, candidate_ids uuid[], expected_brief_version, expected_shortlist_version, include_synthetic, status (same enum), reason, configuration, operation_id, usage, recorded_at, finished_at; UNIQUE(campaign_id, request_id) |
| `campaign_discovery_requests` | `smi_tasks/schema.sql:120` | shortlist_id PK→shortlist_revisions, workspace_id, initiator_id, initiator_kind ∈ {human, automation}, status ∈ {not_needed, refused, submitted}, reason, task_id UNIQUE, recorded_at; CHECK submitted⇔task_id |
| `campaign_regeneration_requests` | `smi_tasks/schema.sql:133` | workspace_id, request_id, event_id→task_completion_events, source_shortlist_id, request_digest, body jsonb, initiator_id, producer_id, ranked, recommendation_request_id UNIQUE, outcome jsonb, recorded_at; PK(workspace_id, request_id) |
| `review_locale_preferences` | `smi_review/preferences/schema.sql` | (append-only; see `preferences/__init__.py`) |

`tools/check_docs.py:27-35`: every `CREATE TABLE` must appear as an entity in `docs/data-model.md`. A new table needs an ERD entry.

---

## 5. Client `src/smi_review/static/client/`

| Module | Lines | Role |
| --- | --- | --- |
| `api.mjs` | 170 | transport, envelope validation |
| `catalogs.mjs` | 240 | `catalogs = {en (:2-120), ko (:121-239)}` frozen flat key maps |
| `entry.mjs` | 15 | page entry: `startShell(document, {initialLocale})` then `mountWorkspace(...)` (:5-11) |
| `freshness.mjs` | 153 | governed lease controller |
| `i18n.mjs` | 72 | `ERROR_KEYS` :5, `RETRY_KEYS` :10, `validateCatalogs` :17, `createI18n` :32, `applyLocale` :57, `errorText` :67, `retryText` :70 |
| `navigation.json` | 154 | `{groups, destinations[{id, href, label_key, fallback, group, prefixes}]}` |
| `registry.mjs` | 9 | generated: `ERROR`, `RETRY`, `NEXT`, `ERROR_CODES`, `RETRY_KINDS`, `NEXT_ACTION`, `NEXT_ACTIONS` |
| `shell.mjs` | 75 | `startShell` |
| `workspace.mjs` | 361 | index, detail and inspector screen |

!! Served modules are the fixed list in `http.py:17-21` (`BUNDLED_ASSETS`). A new module must be added there, and also to the download list in `tests/client/workspace-http.mjs:15`. `entry.mjs` has **no screen router**: it always mounts `workspace` (:7).

### 5.1 `api.mjs`

- `createApi({origin, fetch, csrf: () => token, uuid, timeoutMs=10_000})` (:112) → frozen `{command, request, read}` (:169).
- `command(path, {target, expectedHead, payload})` (:123-133): any other key → throw. Query in the path → throw. It creates `{request_id: uuid(), target, expected_head, payload}`. !! `JSON.stringify` drops `target: undefined`, so the locale command sends no `target`. It returns a frozen handle `{kind:'command', path, body, serialized}` that is registered in a WeakSet (only exact handles can be sent; an exact retry = re-send the same handle).
- `request(operation, {signal})` (:134-168): GET/POST same-origin, `redirect:'error'`, `cache:'no-store'`, `X-CSRF-Token` only for commands (:146-149). `parseEnvelope(..., {requestId})` (:154). Any failure → frozen synthetic error `{kind:'error', content_state:'source_free', error{code:'unavailable', phase:'command'|'read', retry_kind: unknown-external-response | same-read, next_action: inspect | retry-read}}` (:157-163). There is no automatic retry.
- `read(path, options)` = `request({kind:'read', path})`.
- `parseEnvelope(value, {requestId})` (:17-49): allowed top keys (:5-6) `api_version, kind, correlation_id, request_id, data, receipt, allowed_actions, checked_at, frontier, display_valid_until, content_state, error`. `data` must be a plain object. `allowed_actions` must match `/^[a-z][a-z0-9_-]{0,79}$/`. For a command the `request_id` must equal the sent one; a `read` envelope for a command → fail; an error for a command needs `phase:'request'` when there is no request_id (:23-28). Error keys ⊆ `code, record_id, phase, retry_kind, expected_head, current_head, next_action` (:41-46). `boundedJson` rejects duplicate keys and depth > 32 (:55-87).

### 5.2 `freshness.mjs`

- `UNAVAILABLE='unavailable'` (:4). `createFreshness({clock, timers, maxAgeMs=30_000, intervalMs=15_000, events})` (:9). It listens to `focus`, `smi:navigation`, `pageshow` (:19-21).
- `open({key, read, show, withhold})` (:23) → view `{refresh(reason), invalidate(), setKey(key), close(), state}` (:113-136). `read({key, signal})` returns an envelope. `show(data)` runs only while the lease is valid. `withhold({key, reason, ...})` clears it. Returns `{open, suspend(), close()}` (:143-152).

### 5.3 `shell.mjs`

- `startShell(root, {api, initialLocale, pathname, events, location, history})` (:6). It reads `/bootstrap[?locale=]` (:10). It sets the CSRF token from `data.csrf_token` (:22) and creates freshness from `presentation` (:23-24). Locale buttons `[data-locale]` → `translator.set` + `history.replaceState` only if `?locale=` is present (:50-62) + `save()` command `'/preferences/locale'` with `expectedHead: head` (:36-48). Navigation `[data-destination]` gets `aria-current`; `campaigns` is active on `/` or a prefix (:63-71). Returns `{available, api, locale, freshness, saving, close}` (:73-74).
- Query keys `campaign`/`candidate` are **not** handled by the shell. They are in `workspace.mjs`: `readSelection(search)` (:75-79) → canonical UUID | `'invalid'` | null. `go(changes)` uses `history.pushState` + `route()` (:129-136). `popstate` → `route()` (:345-353).

### 5.4 `workspace.mjs` structure

- Exported finite maps: `VIEW_STATE_TEXT` :15, `BODY_TEXT` :24, `REASON_TEXT` :31, `CODE_TEXT` :36, `AVAILABILITY_TEXT` :42; private `LABEL` :47, `DATE_TEXT` :60; `codeText` :72; `withheldState` :82; `governedState` :91.
- `region(document, mount, translator)` (:98-114) → `{mount, make, text(tag, fn, attrs), value(tag, value, attrs), clear, add, relabel}`: text-node only, relabels on locale change.
- `mountWorkspace({document, api, translator, freshness, location, history, events})` (:116). Mounts `[data-workspace-index]`, `[data-workspace-detail]`, `[data-evidence-inspector]`, `[data-inspector-empty]` (:117-120). `loadIndex(cursor)` :147, `loadDetail(id)` :183, `openInspector(candidate)` :328 (freshness key `candidate:<id>`), `route()` :345. Returns `{route, view, close}` (:356-360).

### 5.5 Catalogs, `navigation.json`, registry

- Key namespaces (EN = KO): `campaigns.*`, `error.*`, `inspector.*`, `locale.*`, `nav.*`, `retry.*`, `shell.*`, `status.*`, `task.interpretation.*` (`catalogs.mjs`). Placeholders `{name}`.
- `navigation.json` destinations (id → href → prefixes): campaigns `/` [`/campaigns`, `/comparisons`, `/shortlists`]; assistant; monitoring; graph; pipeline `/tasks`; discovery `/schedules`; spending `/costs`; inbox `/inbox` [`/inbox`]; learning `/` []; investigations; search; publications; proposals. Python reads the same file (`navigation.py:7-12`).
- `registry.mjs` is generated by `tools/generate_client_registry.py` from `api/codes.py` (header :1-2).

### 5.6 `tools/check_client.mjs` and the Node stage

- `checkClient(root)` (:38-54): loads `navigation.json`. `used` = all `ERROR_KEYS` + `RETRY_KEYS` values (imports from `i18n.mjs`, :6, :41) + every navigation `label_key`/`help_key`. It requires `catalogs.en[label_key] === destination.fallback` (:45). It scans **every** `.mjs/.js/.py` under `src/smi_review` except `catalogs.mjs` with `referencedKeys` (:47-51). Then `validateCatalogs(catalogs, used)` (:52).
- `referencedKeys` (:8-28): collects `data-i18n[-label|-title|-placeholder]="literal"`, literal `.dataset.i18n* = '...'`, and literal `t('...')`/`.t('...')`. It throws on non-literal markers/assignments, or on any dynamic `.t(` outside `i18n.mjs` ("Declare dynamic translations in the actual finite message map").
- `validateCatalogs` (`i18n.mjs:17-30`): exactly `en`, `ko`; identical key sets; each value is a non-blank string without `<`/`>`; equal placeholder sets per key; every used key exists. **It does not import a reason map**. The finite maps in `workspace.mjs` reach the check only through literal `t('…')` calls in the source scan.
- `tools/check.py`: lint (:182) → types/imports/docs (:186-188) → Node ≥ 22 (:193-202) → `tests = sorted((root/'tests/client').glob('*.test.mjs'))` (:203, **non-recursive, `*.test.mjs` only**) → `client_catalog: node tools/check_client.mjs` (:208) → `node: node --test *tests` (:209) → with `--static` stop (:214) → pytest (:225) → diff coverage (:228).

---

## 6. Test infrastructure

### 6.1 Fixtures and servers

| Name | Location | Notes |
| --- | --- | --- |
| `stack` | `tests/conftest.py:58-72` | new schema `test_<hex>`, `Database(DSN, schema).migrate()`, `EvidenceStore(db, tmp_path/'evidence')`, runner, registry. Yields `(db, evidence, runner, registry)`. Drops the schema |
| `verification_clock` (autouse) | `conftest.py:29-55` | binds `Clock` into listed modules incl. `smi_campaigns.store`, `smi_review.views`; opt out with `@pytest.mark.unbound_clock` |
| `campaigns` | `tests/test_campaigns.py:29-42` | imports snapshot, registers `examples/catalogs/beauty-v1.json`, prepares the knowledge run, migrates `CampaignStore` + `AcquisitionTasks`. Returns `(store, evidence, run_id)` |
| `comparison(campaigns, brief=BRIEF)` | `test_campaigns.py:45-50` | `start(..., HUMAN, request_id='campaign-start')` + `prepare_comparison(..., AUTOMATION, 'comparison-1')` → `(created, read_comparison view)` |
| `running(app)` | `tests/test_review.py:111-120` | `make_server(app, 0)`, thread, yields `server.url` |
| `request(url, method, path, fields, headers)` | `test_review.py:99-108` | form POST with default `Origin: url`, urlencoded |
| `exchange(url, method, path, document, *, raw, headers)` | `tests/test_client_foundation.py:29-38` | JSON POST with default `Origin: url`, `Content-Type: application/json`; returns `(status, headers, bytes)` |
| `served` | `tests/test_workspace_http.py:25-32` | `LocalePreferences.migrate()`, `comparison`, `ReviewApp(store.db)`, `running`. Yields `(app, url, store, created, view)` |
| `save(app, url, locale, expected_head, ...)` | `test_workspace_http.py:35-38` | sends `X-CSRF-Token: app.csrf` |
| `workspace` | `tests/test_workspace_inspector.py:40-45` | `(ReviewApp(store.db), store, created, view)`; calls are in process via `get(app, path)` = `app.api.handle('GET','/api/v1'+path)` (:29-31) |
| `candidate_with_support`, `set_policy`, `db_now`, `big_candidate`, `start_campaign` | `test_workspace_inspector.py:48,58,62,66,115` | policy tampering with SQL |
| Restart | `test_workspace_http.py:178-188` | a second `ReviewApp(store.db)` + `running`; compares `data` (CSRF changes) |
| Host/Origin | `test_workspace_http.py:92-117` | `Host: evil.test`, `Origin: https://evil.test` / `null`, wrong CSRF → 403 |
| Real Node | `test_workspace_http.py:191-208` | `node tests/client/workspace-http.mjs url campaign_id candidate_id observation`; stdin `REVOKED`; expects the exact stdout line |
| Legacy routes | `test_workspace_http.py:167-175` | asserts `/campaigns/{id}`, `/comparisons/{id}`, `/campaigns/new` are 200 and the home has `href="/campaigns/new"`. Retirement must change this test |

Actors: `HUMAN = ActorContext("local","test-marketer","human")` `tests/test_evidence_sets.py:24` (used by test_campaigns :19); `HUMAN = ActorContext('local','operator','human')`, `WORKER = (...'offline-publication-worker','automation')` `tests/test_publications.py:13-14`; `AUTOMATION = ActorContext("local","comparison-worker","automation")` `tests/test_campaigns.py:26`; `HUMAN/WORKER` `tests/test_tasks.py:12-13` (`offline-task-worker`). `ReviewApp` defaults: `local-marketer` / `local-rule-preparation` (`app.py:112-114`).

Legacy-route references in tests (`git grep -c`): `test_review.py` 40, `test_criteria_interpretation.py` 11, `test_campaign_regeneration.py` 10, `test_shortlist_curation.py` 8, `test_workspace_inspector.py` 7, `test_campaign_coverage.py` 7, `test_pilot_configuration.py` 4, `test_current_comparisons.py` 4, `test_workspace_http.py` 3, `test_ranked_recommendations.py` 3, others ≤ 2.

### 6.2 Real-producer helpers

| Helper | Location | Signature / result |
| --- | --- | --- |
| `BRIEF` | `tests/test_campaigns.py:25` | `Brief.from_document(json(examples/campaigns/hero-cushion-brief.json))` |
| `current_campaign(stack, **changes)` | `tests/test_current_comparisons.py:16-28` | registers catalog, `replace(BRIEF, platforms=('test',), known_accounts=(seed-only,), **changes)`. Returns `(store, start_result)` |
| `prepare(store, campaign, request_id='current', **options)` | `test_current_comparisons.py:31-34` | `prepare_current_comparison` + `read_comparison` |
| `publish_account(stack, request_id, **kwargs)` | `tests/test_knowledge_queries.py:8` | `ingest_account` + publish → `(publication, observation)` |
| `ingest_account(stack, *, native_id='account-1', policy=None, synthetic=False, captured_at=2026-10-01)` | `tests/test_publications.py:17-32` | → `(run_id, observation)` |
| `publish_captions(app, stack, tmp_path, *, count=3, captured='2026-10-05T00:00:00+00:00', relevant=True)` | `tests/test_campaign_coverage.py:87` | `app` = `CampaignRecommendations`; snapshot import + publish. Returns `imported` |
| `journey(stack, tmp_path)` | `test_campaign_coverage.py:9-18` | `discovery_setup` (`test_keyword_discovery.py:20`). Returns `(CampaignRecommendations, {campaign_id, brief_id}, evidence)` with `campaign_automations={AUTOMATION}` |
| `recommend(app, campaign, **options)` | `test_campaign_coverage.py:21-23` | `expected_brief_version=1, expected_shortlist_version=0, request_id='recommend'` |
| `freeze_clock(monkeypatch, instant='2026-10-21T00:00:00+00:00')` | `test_campaign_coverage.py:77` | |
| `configured(campaigns, *, ceiling='10000', **changes)` | `tests/test_criteria_interpretation.py:55-73` | cost scope + ceiling, `SimulatedResponses`, `ResponsesRoute(...)`. Returns `(CampaignStore with model, costs, transport)` |
| `interpret(store, created, *, request_id='interpret-1')` | `test_criteria_interpretation.py:76` | |
| `RankingTransport` | `tests/test_ranked_recommendations.py:29-51` | `.calls`, `.on_call`, `.change`; reverses candidate order; fixed usage |
| `configured_current(stack, **changes)` | `test_ranked_recommendations.py:54-59` | → `(store, campaign, costs, transport)` |
| `rank(store, campaign, request_id='rank', **options)` | `test_ranked_recommendations.py:62-64` | |
| `recommend(store, campaign, request_id='recommend', **options)` | `tests/test_recommendations.py:14` | deterministic |
| `completed_discovery(stack, tmp_path, monkeypatch, *, mode='usable', ranked=False, initial_support=False, display_denied=False)` | `tests/test_campaign_regeneration.py:12-44` | rewrites the offline manifest, runs `OfflineTaskWorker.run_one`. Returns `(app, campaign, original_shortlist, completed_task)` |

### 6.3 `tests/client/`

- `AGENTS.md:1-5`: node:test + built-ins only; no browser, DOM renderer or npm. Pure tests end in `.test.mjs`; HTTP scripts are launched by Python tests.
- `dom.mjs`: a tiny element tree (no `innerHTML`, :1-2). `createDocument(mounts=[workspace mounts])` :42, `inventory(document)` :54, `location(href)` with `history.pushState/replaceState/back(events)` :59-70.
- `fixtures.mjs`: `BASE`, `flush`, `deferred`, `clock()` (wall/mono/timers), `envelope(changes)`, `governed(...)` (:1-29). `elements.mjs:2` `documentFromHtml(html)`.
- `workspace.test.mjs`: `setup({search, responses, locale})` (:39-54) with a stub `api.read` from a path → queue map, real `createFreshness` with the fake clock, `mountWorkspace(...)`.
- HTTP scripts: `workspace-http.mjs` (fetches 7 bundled modules :15-19, real shell + workspace, launched at `test_workspace_http.py:194`); `http-integration.mjs` (`test_client_foundation.py:77`); `task-coverage.mjs` (`test_automated_interpretation.py:524`).
- Pure tests: `api.test.mjs`, `freshness.test.mjs`, `h3-registry.test.mjs`, `i18n.test.mjs`, `workspace.test.mjs`.

### 6.4 `tests/edge_cases/`

- `AGENTS.md`: shared Hypothesis strategies for catalog classes C1 (text), C2 (composition), C3 (hostile); tests only. Interface: `CATALOG_ROWS`, `NotApplicable` (`__init__.py:22`), `run_property(strategy, check, implementation)` (`__init__.py:43`), modules `text`, `composition`, `hostile`, `metamorphic`. Rules: `expected` comes from an independent rule; add rows to `CATALOG_ROWS` literally; each strategy has a product test and a near-miss control; no per-test settings; no xfail for defects.
- `text.py`: `cjk_attached_latin` :31, `embedded_latin_term` :37, `composed_decomposed` :43, `width_forms` :50, `casefold_specials` :56, `single_cjk_and_particle` :63, `empty_like_text` :68, `negated_term` :77.
- `composition.py`: `explicit_text` :19, `explicit_with_derivable` :24, `capped_filtered_terms` :29, `added_exclusion` :36, `literal_extension` :55, `around_bound` :64, `partial_sections` :69, `seed_controls` :75, `cap_overflow` :81.
- `hostile.py`: `nested(depth)` :40, `deep_json` :48, `abbreviations` :54, `huge_integers` :68, `hostile_paths` :77, `malformed_documents` :92, `oversized_input` :102, `stored_json_tamper` :108, `near_miss_paths` :118.
- `metamorphic.py`: `assert_never_adds` :7, `assert_cap_after_filter` :20.

---

## 7. Docs anchors

| Document | Headings (line) |
| --- | --- |
| `docs/campaigns.md` (485) | Implemented briefs and actors 16 · Comparison preparation 70 · Reading comparison states 72 · Current-KB comparison 135 · Automatic deterministic shortlist persistence 176 · Bounded supported LLM ranking 202 · Human shortlist persistence 257 · Source-policy overlays and cleanup 302 · Local operator workflow 310 · Accepted future recommendation extensions 332 · Bounded natural-language interpretation 340 · Automatic coverage and discovery 397 · Explicit regeneration after discovery 449 |
| `docs/local-review.md` (690) | Bounded model ranking 37 · Automatic deterministic recommendations 52 · Current-KB campaign comparisons 66 · Marketer workflow 91 · Optional shortlist curation 120 · Save, failure and support behavior 136 · **Implemented routes and ownership 152** (table 154-202: API rows 164-170, legacy campaign rows 171-180, inbox regenerate 159) · Accepted future application surfaces 203 · Bounded campaign criteria 261 · Explicit discovery regeneration 276 · Campaign workspace and evidence inspector 521 (Index and detail reads 527, Inspector read 534, Source capability reads 557, Locale preference 573) · Shared client foundation 587 (D1 593, D2 601, D3 645, **D4 659**; consumer table 673-681, **S12 row 675**; consumer rule 683) · Literal scope adoption 686 |
| `docs/user-guide.md` (1513) | 8. Create and revise a campaign brief 426 (`/campaigns/new` 428, `/campaigns/CAMPAIGN_ID` 440) · 9. Compare frozen or current knowledge 448 (`/comparisons/COMPARISON_ID` 455) · 10. Save recommendations 479 (10.1 481, 10.2 506, `/shortlists/SHORTLIST_ID` 508) · 11. Coverage-triggered discovery and explicit regeneration 525 (Execute and regenerate 572, **`regeneration_offer`/`regenerate` 576**) · 12. Proposals… 580 |
| `docs/architecture.md` (219) | Runtime and deployment 7 (**ReviewWorkspace paragraph 57**) · Module ownership 61 · Task authority 130 · Campaigns, answers and human decisions 156 · Application, exploration and quality 203 |
| `docs/client-review-checklist.md` (28) | Human client review checklist 1 · S10 campaign workspace and inspector 18 (cases 1-5) · consumer rule 28 (names S12) |

`tools/check_docs.py` (+ `tools/docs_freshness.py`):
1. `check_docs` (:12-43): local Markdown links in `docs/**`, `README.md`, `GLOSSARY.md`, `AGENTS.md` must exist (`:N` suffix stripped).
2. Every `CREATE TABLE IF NOT EXISTS` in `src/**/schema.sql` must appear as `table {` in `docs/data-model.md` (:27-35).
3. Every `AGENTS.md` under root/src/tools/docs/tests needs a sibling `CLAUDE.md` symlink → `AGENTS.md` (:36-42).
4. `docs_freshness.run` resolves code spans in checked docs (docs/, README, GLOSSARY, any AGENTS.md; not `.scratch/`) of kinds `path, command, option, module, symbol, parameter, name, table` against tracked files and the AST corpus (`docs_freshness.py:32,178-188`). Exceptions go in `tools/docs_freshness_allowlist.toml`.
5. !! Spans that start with `/` or `GET `/`POST `/… are **skipped** (`docs_freshness.py:1402-1403`), so route tables are not verified. Symbols like `ReviewWorkspace.campaign_comparisons` or `--options` **are** verified.

from __future__ import annotations

import copy
import json
import os
import select
import subprocess
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from html.parser import HTMLParser
from http.client import HTTPConnection
from threading import Thread
from urllib.parse import parse_qs, urlencode, urlsplit

import pytest
from psycopg.types.json import Jsonb

from smi_campaigns import Selection
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_knowledge import KnowledgeStore
from smi_campaigns import CampaignStore
from smi_review import ReviewApp, make_server
from smi_review.views import marked_caption, source_link
from test_campaigns import campaigns as campaigns_fixture
from test_evidence_sets import DATASET, HUMAN


campaigns = campaigns_fixture


class Forms(HTMLParser):
    """Collect browser-successful default controls for real HTTP workflow tests."""

    def __init__(self, html):
        super().__init__()
        self.forms = []
        self.current = None
        self.select = None
        self.option = None
        self.textarea = None
        self.template_depth = 0
        self.feed(html)

    def add(self, name, value):
        self.current[1].setdefault(name, []).append(value)

    def handle_starttag(self, tag, attrs):
        if tag == "template":
            self.template_depth += 1
        if self.template_depth:
            return
        attrs = dict(attrs)
        if tag == "form":
            self.current = (attrs.get("action", ""), {})
            self.forms.append(self.current)
        if self.current is None:
            return
        if tag == "input" and "name" in attrs and "disabled" not in attrs:
            if attrs.get("type") != "checkbox" or "checked" in attrs:
                self.add(attrs["name"], attrs.get("value", ""))
        elif tag == "select":
            self.select = (attrs["name"], [])
        elif tag == "option" and self.select:
            self.option = [attrs.get("value", ""), "selected" in attrs]
        elif tag == "textarea":
            self.textarea = [attrs["name"], ""]

    def handle_data(self, data):
        if not self.template_depth and self.textarea is not None:
            self.textarea[1] += data

    def handle_endtag(self, tag):
        if tag == "template":
            self.template_depth -= 1
            return
        if self.template_depth:
            return
        if tag == "form":
            self.current = None
        elif tag == "option" and self.select and self.option:
            self.select[1].append(self.option)
            self.option = None
        elif tag == "select" and self.select:
            choices = self.select[1]
            if choices:
                self.add(self.select[0], next((o[0] for o in choices if o[1]), choices[0][0]))
            self.select = None
        elif tag == "textarea" and self.textarea:
            self.add(*self.textarea)
            self.textarea = None


def form(html, action):
    return next(fields for target, fields in Forms(html).forms if target == action)


def request(url, method="GET", path="/", fields=None, headers=None):
    parsed = urlsplit(url)
    connection = HTTPConnection(parsed.hostname, parsed.port, timeout=15)
    body = urlencode(fields, doseq=True).encode() if fields is not None else None
    defaults = {"Origin": url, "Content-Type": "application/x-www-form-urlencoded"} if method == "POST" else {}
    connection.request(method, path, body, {**defaults, **(headers or {})})
    response = connection.getresponse()
    result = response.status, dict(response.getheaders()), response.read().decode()
    connection.close()
    return result


@contextmanager
def running(app):
    with make_server(app, 0) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server.url
        finally:
            server.shutdown()
            thread.join(timeout=5)


@pytest.fixture
def review(campaigns):
    app = ReviewApp(campaigns[0].db, "named-reviewer")
    with running(app) as url:
        yield app, url


def api(url, path, document=None, headers=None):
    """One ``/api/v1`` exchange over loopback HTTP: a GET, or a JSON command POST when ``document`` is given."""
    parsed = urlsplit(url)
    connection = HTTPConnection(parsed.hostname, parsed.port, timeout=15)
    body = json.dumps(document).encode() if document is not None else None
    defaults = {"Origin": url, "Content-Type": "application/json"} if document is not None else {}
    connection.request("GET" if document is None else "POST", "/api/v1" + path, body, {**defaults, **(headers or {})})
    response = connection.getresponse()
    result = response.status, dict(response.getheaders()), json.loads(response.read())
    connection.close()
    return result


def command(review, path, payload, *, target=None, expected_head=None, request_id=None, headers=None):
    """One S12 command with the four envelope keys and the in-process CSRF token."""
    app, url = review
    document = {"request_id": request_id or str(uuid.uuid4()), "target": target, "expected_head": expected_head, "payload": payload}
    return api(url, path, document, {"X-CSRF-Token": app.csrf, **(headers or {})})


def brief(**changes):
    """The default document of the retired brief form: the catalog's first brand and product, one required relevance criterion."""
    return {"catalog_id": "beauty-caption-lexicon-v1", "brand_id": "aprilskin", "product_ids": ["aprilskin-hero-cushion"],
            "objective": "", "target_market": "", "platforms": ["tiktok"],
            "criteria": [{"id": "relevance", "label": "Relevant product mention", "kind": "product_mention", "value": "aprilskin-hero-cushion",
                          "required": True, "operator": "include", "unknown_handling": "acknowledge"}],
            "known_accounts": [], **changes}


def start(review, objective="Investigate product content for this campaign"):
    _, url = review
    assert request(url, path="/?view=new-brief")[0] == 200
    status, _, options = api(url, "/brief-options")
    assert status == 200 and options["data"]["default_catalog_id"] == brief()["catalog_id"]
    known = {"platform": "tiktok", "namespace": "web:public", "kind": "account", "native_id": "6819904612390634498"}
    status, _, result = command(review, "/campaigns", {"brief": brief(objective=objective, target_market="JP", known_accounts=[known])})
    assert status == 200, result
    return "/campaigns/" + result["receipt"]["campaign_id"]


def prepare(review):
    campaign_path = start(review)
    _, url = review
    _, _, html = request(url, path=campaign_path + "/dataset-comparison")
    action = campaign_path + "/comparisons"
    fields = form(html, action)
    status, headers, html = request(url, "POST", action, fields)
    assert status == 303, html
    return campaign_path, parse_qs(urlsplit(headers["Location"]).query)["comparison"][0]


def chosen_form(review, comparison_id):
    """Return one R6 selection document and its ``Selection`` for a satisfied candidate of the comparison."""
    app, _ = review
    view = app.campaigns.read_comparison(comparison_id, app.actor)
    candidate = next(c for c in view["candidates"] if c["body"] and c["body"]["judgments"][0]["state"] == "satisfied")
    chosen = Selection(candidate["candidate_id"], "CITED_HUMAN_REASON",
                       tuple(candidate["body"]["judgments"][0]["support_ids"]), tuple(candidate["body"]["unknowns"]))
    selection = {"candidate_id": chosen.candidate_id, "reason": chosen.reason, "support_ids": list(chosen.support_ids),
                 "acknowledged_unknowns": list(chosen.acknowledged_unknowns)}
    return selection, chosen


def test_browser_forms_create_prepare_save_confirm_and_reopen_after_process_restart(review):
    app, url = review
    status, headers, html = request(url)
    assert status == 200 and "Create a brief" in html
    assert headers["Cache-Control"] == "no-store"
    campaign_path, comparison_id = prepare(review)
    status, _, page = api(url, f"/comparisons/{comparison_id}")
    comparison, candidates = page["data"], page["data"]["candidates"]
    assert status == 200 and comparison["source_mode"] == "frozen_dataset" and comparison["actor_kind"] == "automation"
    assert comparison["method_version"] == "campaign-caption-comparison-v1"
    assert any(j["review_status"] == "provisional" for c in candidates for j in c["judgments"] or ())
    assert all(c["observation_ids"] for c in candidates if c["support_state"] == "available")
    assert any(c["account_key"]["native_id"] == "6819904612390634498" for c in candidates)
    assert any(c["origin"] == "both" for c in candidates)
    # The comparison screen opens each candidate in the inspector: every caption has its validated original source link.
    available = next(c for c in candidates if c["support_state"] == "available")
    status, _, evidence = api(url, f"/evidence/candidates/{available['candidate_id']}")
    captions = [item for item in evidence["data"]["observed"] if item["field"] == "caption"]
    assert status == 200 and captions and all("Open original source" in source_link(item["source_reference"]) for item in captions)
    selection, chosen = chosen_form(review, comparison_id)
    draft_id = app.campaigns.save_shortlist(comparison_id, (chosen,), app.actor, confirmed=False, expected_version=0,
                                            request_id=str(uuid.uuid4()))["shortlist_id"]
    _, _, draft = api(url, f"/shortlists/{draft_id}")
    assert draft["data"]["selected"][0]["reason"] == "CITED_HUMAN_REASON" and draft["data"]["producer"]["actor_id"] == "named-reviewer"
    assert [item["candidate_id"] for item in draft["data"]["selected"]] == [chosen.candidate_id]
    status, _, result = command(review, f"/shortlists/{draft_id}/curations", {"selections": [selection], "confirmed": True},
                                expected_head=1)
    assert status == 200, result
    confirmed_id = result["receipt"]["shortlist_id"]
    expected = app.campaigns.read_shortlist(confirmed_id, app.actor)
    assert expected["status"] == "confirmed" and expected["version"] == 2
    campaign = app.campaigns.read_campaign(campaign_path.rsplit("/", 1)[1], app.actor)
    assert len(campaign["comparisons"]) == 1 and len(campaign["shortlists"]) == 2
    assert app.campaigns.read_comparison(comparison_id, app.actor)["actor_kind"] == "automation"

    env = {**os.environ, "SMI_DATABASE_URL": app.campaigns.db.dsn, "SMI_DATABASE_SCHEMA": app.campaigns.db.schema}
    process = subprocess.Popen([sys.executable, "-m", "smi_review", "--port", "0", "--actor", "named-reviewer"],
                               env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        assert select.select([process.stdout], [], [], 15)[0], "review server did not start"
        address = process.stdout.readline().split(" · ", 1)[0].split(": ", 1)[1].strip()
        status, _, reopened = api(address, f"/shortlists/{confirmed_id}")
        shortlist = reopened["data"]
        assert status == 200 and shortlist["selected"][0]["reason"] == "CITED_HUMAN_REASON" and shortlist["status"] == "confirmed"
        assert shortlist["recorded_at"] == expected["recorded_at"] and shortlist["recorded_by"] == expected["recorded_by"]
        assert shortlist["version"] == 2
        assert app.campaigns.read_shortlist(confirmed_id, app.actor) == expected
    finally:
        process.terminate()
        process.communicate(timeout=10)


@pytest.mark.parametrize("hostname", ["127.0.0.1", "localhost"])
def test_campaign_form_policy_preserves_origin_and_creation(review, hostname):
    app, address = review
    url = address.replace("127.0.0.1", hostname)
    status, headers, _ = request(url)
    assert status == 200
    created = brief(objective="Create a campaign from the browser form", target_market="JP")
    # Fetch serializes a non-CORS form POST's Origin as null under no-referrer.
    origin = "null" if headers["Referrer-Policy"] == "no-referrer" else url
    status, saved_headers, result = command((app, url), "/campaigns", {"brief": created},
                                            headers={"Origin": origin, "Sec-Fetch-Site": "same-origin"})
    assert status == 200, result
    assert headers["Referrer-Policy"] == "same-origin"
    assert saved_headers["Referrer-Policy"] == "same-origin"
    status, _, saved = api(url, f"/briefs/{result['receipt']['brief_id']}")
    assert status == 200 and saved["data"]["document"]["objective"] == "Create a campaign from the browser form"
    assert len(app.campaigns.list_campaigns(app.actor)) == 1


@pytest.mark.parametrize(("headers", "status"), [
    ({"Host": "foreign.example"}, 403),
    ({"Origin": "null"}, 403),
    ({"Content-Type": "application/json"}, 415),
    ({"Content-Length": "invalid"}, 400),
    ({"Content-Length": "0"}, 413),
])
def test_http_rejections_offer_trusted_recovery_navigation(review, headers, status):
    app, url = review
    _, _, html = request(url, path="/knowledge/questions")
    fields = form(html, "/knowledge/questions")
    fields.update(question=["UNSAVED_REJECTED_INPUT"])
    actual, _, html = request(url, "POST", "/knowledge/questions", fields, headers)
    assert actual == status
    assert "This request was not saved" in html
    assert f'href="{url}/">Open campaign workspace</a>' in html
    assert f'href="{url}/?view=new-brief">Create a brief</a>' in html
    assert "foreign.example" not in html and "UNSAVED_REJECTED_INPUT" not in html
    assert request(url, path="/knowledge/questions")[0] == 200
    # The same rejection on R1, the route of the retired brief form: nothing is saved and the new brief screen still opens.
    api_headers = {"Content-Type": "application/x-www-form-urlencoded"} if headers.get("Content-Type") else headers
    actual, _, result = command(review, "/campaigns", {"brief": brief(objective="UNSAVED_REJECTED_INPUT", target_market="JP")},
                                headers=api_headers)
    assert actual == status, result
    assert "foreign.example" not in json.dumps(result) and "UNSAVED_REJECTED_INPUT" not in json.dumps(result)
    assert not app.campaigns.list_campaigns(app.actor)
    assert request(url, path="/?view=new-brief")[0] == 200


@pytest.mark.parametrize("missing", ["objective", "target_market", "platforms", "criterion_0_label"])
def test_invalid_brief_is_visible_and_preserves_human_inputs(review, missing):
    app, url = review
    document = brief(objective="KEEP_THIS_EDIT", target_market="JP")
    if missing == "criterion_0_label":
        document["criteria"][0]["label"] = ""
    else:
        document[missing] = [] if missing == "platforms" else ""
    status, _, result = command(review, "/campaigns", {"brief": document})
    assert status == 400 and result["error"]["code"] == "invalid_request"
    assert result["error"]["reason"].startswith("invalid_brief")
    assert not app.campaigns.list_campaigns(app.actor)


@pytest.mark.parametrize("attack", ["host", "origin", "null_origin", "cross_site", "csrf", "actor", "json"])
def test_http_boundary_rejects_foreign_or_forged_decision_writes(review, attack):
    app, url = review
    document = {"request_id": str(uuid.uuid4()), "target": None, "expected_head": None,
                "payload": {"brief": brief(objective="Human question", target_market="JP")}}
    headers = {"X-CSRF-Token": app.csrf}
    if attack == "host":
        headers["Host"] = "foreign.example"
    elif attack == "origin":
        headers["Origin"] = "https://foreign.example"
    elif attack == "null_origin":
        headers["Origin"] = "null"
    elif attack == "cross_site":
        headers["Sec-Fetch-Site"] = "cross-site"
    elif attack == "csrf":
        headers["X-CSRF-Token"] = "無効なトークン".encode()
    elif attack == "actor":
        document["actor"] = "forged-human"
    else:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    status, _, _ = api(url, "/campaigns", document, headers)
    assert status in {400, 403, 415}
    assert not app.campaigns.list_campaigns(app.actor)


def test_http_retry_and_stale_save_preserve_edits_without_overwriting(review):
    app, url = review
    _, comparison_id = prepare(review)
    selection, chosen = chosen_form(review, comparison_id)
    # Setup: R6 curates a saved revision, so the source revision is saved through the owner (no route saves a draft, AC15).
    source = app.campaigns.save_shortlist(comparison_id, (chosen,), app.actor, confirmed=False, expected_version=0,
                                          request_id=str(uuid.uuid4()))["shortlist_id"]
    path, request_id = f"/shortlists/{source}/curations", str(uuid.uuid4())
    with ThreadPoolExecutor(max_workers=2) as pool:
        replies = list(pool.map(lambda _: command(review, path, {"selections": [selection], "confirmed": True}, expected_head=1,
                                                  request_id=request_id), range(2)))
    assert all(status == 200 for status, _, _ in replies), replies
    assert sorted(result["receipt"]["status"] for _, _, result in replies) == ["confirmed", "duplicate"]
    assert len({result["receipt"]["shortlist_id"] for _, _, result in replies}) == 1
    saved = replies[0][2]["receipt"]["shortlist_id"]
    status, _, successor = api(url, f"/shortlists/{saved}")
    assert status == 200 and successor["data"]["source_shortlist_id"] == source and successor["data"]["status"] == "confirmed"
    stale = copy.deepcopy(selection)
    stale["reason"] = "PRESERVE_CONFLICT_EDIT"
    status, _, result = command(review, path, {"selections": [stale], "confirmed": True}, expected_head=1)
    assert status == 409 and result["error"]["reason"] == "shortlist_version_conflict"
    assert result["error"]["expected_head"] == 1 and result["error"]["current_head"] == 2
    unchanged = app.campaigns.read_shortlist(saved, app.actor)
    assert unchanged["selected"][0]["reason"] == "CITED_HUMAN_REASON"


def test_confirmation_requires_reviewer_acknowledgement_and_current_brief(review):
    app, url = review
    campaign_path, comparison_id = prepare(review)
    selection, chosen = chosen_form(review, comparison_id)
    # Setup: the saved revision that R6 confirms (no route saves a draft, AC15).
    source = app.campaigns.save_shortlist(comparison_id, (chosen,), app.actor, confirmed=False, expected_version=0,
                                          request_id=str(uuid.uuid4()))["shortlist_id"]
    path = f"/shortlists/{source}/curations"
    status, _, result = command(review, path, {"selections": [selection]}, expected_head=1)
    assert status == 400 and result["error"]["reason"] == "human_review_acknowledgement_required"
    _, _, history = api(url, campaign_path + "/briefs")
    _, _, current = api(url, f"/briefs/{history['data']['briefs'][0]['brief_id']}")
    revision = {**current["data"]["document"], "objective": "Successor question"}
    assert command(review, campaign_path + "/briefs", {"brief": revision}, expected_head=1)[0] == 200
    status, _, result = command(review, path, {"selections": [selection], "confirmed": True}, expected_head=1)
    assert status == 409 and result["error"]["reason"] == "brief_version_conflict"
    assert app.campaigns.read_campaign(campaign_path.rsplit("/", 1)[1], app.actor)["shortlist_version"] == 1


def test_withdrawal_hides_captions_and_saved_or_submitted_reasons(review):
    app, url = review
    _, comparison_id = prepare(review)
    selection, chosen = chosen_form(review, comparison_id)
    saved = app.campaigns.save_shortlist(comparison_id, (chosen,), app.actor, confirmed=True, expected_version=0,
                                         request_id=str(uuid.uuid4()))
    assert saved["status"] == "confirmed"
    view = app.campaigns.read_comparison(comparison_id, app.actor)
    candidate = next(c for c in view["candidates"] if c["candidate_id"] == chosen.candidate_id)
    source = app.evidence.read(DATASET, app.actor)
    member = next(m for m in source["members"] if m["observation_id"] == candidate["body"]["observations"][0])
    caption = next(a["value"] for a in member["assertions"] if a["field"] == "caption")
    with app.campaigns.db.connect() as connection:
        connection.execute("UPDATE source_observations SET policy=%s WHERE id=%s",
                           (Jsonb({**member["policy"], "revoked": True}), member["observation_id"]))
    _, _, reopened = api(url, f"/shortlists/{saved['shortlist_id']}")
    item, text = reopened["data"]["selected"][0], json.dumps(reopened, ensure_ascii=False)
    assert "CITED_HUMAN_REASON" not in text and item["reason"] is None and item["review_required"] is True
    assert caption not in text
    assert reopened["data"]["producer"]["actor_id"] == "named-reviewer" and item["account_key"] == candidate["account_key"]
    selection["reason"] = "CITED_HUMAN_REASON " + caption
    status, _, result = command(review, f"/shortlists/{saved['shortlist_id']}/curations",
                                {"selections": [selection], "confirmed": True}, expected_head=1)
    text = json.dumps(result, ensure_ascii=False)
    assert status == 400 and "CITED_HUMAN_REASON" not in text and caption not in text
    with app.campaigns.db.connect() as connection:
        row = connection.execute("SELECT reason,reason_withdrawn FROM shortlist_selections").fetchone()
    assert row == {"reason": None, "reason_withdrawn": True}


def test_escaped_data_and_fixed_asset_routes(review):
    _, url = review
    campaign_path = start(review, '<img src=x onerror="alert(1)">')
    _, headers, history = api(url, campaign_path + "/briefs")
    assert headers["Content-Type"].startswith("application/json") and headers["X-Content-Type-Options"] == "nosniff"
    assert history["data"]["briefs"][0]["objective"] == '<img src=x onerror="alert(1)">'
    assert '<script>' not in marked_caption('<script>alert(1)</script>', [])
    assert 'href=' not in source_link('javascript:alert(1)')
    status, headers, _ = request(url, path="/static/review.css")
    assert status == 200 and headers["Content-Type"].startswith("text/css")
    assert request(url, path="/static/../app.py")[0] == 404


def test_listing_interfaces_are_workspace_scoped_and_content_free(review):
    app, _ = review
    assert app.evidence.list_sets(app.actor)[0]["posts"] == 19
    assert "captions" not in json.dumps(app.evidence.list_sets(app.actor))
    assert app.knowledge.list_catalogs(app.actor)[0]["catalog_id"] == "beauty-caption-lexicon-v1"
    foreign = ActorContext("foreign", HUMAN.actor_id, "human")
    for call in (app.evidence.list_sets, app.knowledge.list_catalogs, app.campaigns.list_campaigns):
        with pytest.raises(EvidenceError, match="workspace_access_denied"):
            call(foreign)


def test_missing_setup_is_sanitized_and_empty_workspace_guides_loading(stack):
    db = stack[0]
    app = ReviewApp(db)
    with running(app) as url:
        status, _, html = request(url)
        assert status == 503 and "database_unavailable" in html
        assert db.dsn not in html and db.schema not in html
        KnowledgeStore(db).migrate()
        CampaignStore(db).migrate()
        status, _, html = request(url)
        assert status == 200 and "data-workspace-index" in html and "Create a brief" in html
        status, _, index = api(url, "/campaigns")
        assert status == 200 and index["data"]["inputs"]["catalog_count"] == 0
        from test_decisions_parity import screen  # local: test_decisions_parity imports this module through its fixtures
        status, _, options = api(url, "/brief-options")
        assert status == 200 and options["data"]["catalogs"] == [] and options["data"]["default_catalog_id"] is None
        setup = screen(url, "?view=new-brief")
        assert setup.one("data-setup") and not setup.having("data-brief-form")
        assert any("Offline sample setup" in node["own"] or "uv run smi-ingest register-catalog" in node["own"] for node in setup.elements)


def test_structured_profile_http_create_revise_conflict_and_restart(review):
    from test_decisions_parity import screen  # local: test_decisions_parity imports this module through its fixtures
    app, url = review
    assert screen(url, "?view=new-brief").one("data-input", "original_input")
    original = 'Seek <Japan> partners; audience and fees remain unverified.'
    status, _, result = command(review, "/campaigns",
                                {"brief": brief(objective="Structured campaign", target_market="JP", original_input=original)})
    assert status == 200, result
    path = "/campaigns/" + result["receipt"]["campaign_id"]
    _, _, read = api(url, f"/briefs/{result['receipt']['brief_id']}")
    saved, profile = read["data"]["document"], read["data"]["executable_profile"]
    assert saved["original_input"] == original
    assert profile["criteria_profile_version"] == "structured-caption-criteria-v1"
    assert profile["ranking_profile"]["version"] == "unranked-caption-comparison-v1" and profile["coverage_profile"]["status"] == "descriptive_only"
    assert [c["id"] for c in profile["criteria"]] == ["relevance"]
    first = app.campaigns.read_campaign(path.rsplit("/", 1)[1], app.actor)["briefs"][0]
    assert first["executable_profile"]["brief_id"] == profile["brief_id"]
    revision = copy.deepcopy(saved)
    assert revision["original_input"] == original
    revision["original_input"] = "Prioritize product relevance; check audience later."
    revision["criteria"][0].update(label="Preferred product relevance", required=False)
    status, _, result = command(review, path + "/briefs", {"brief": revision}, expected_head=1)
    assert status == 200, result
    stale = {**copy.deepcopy(revision), "original_input": "Unsaved <revised> needs"}
    stale_request = str(uuid.uuid4())
    status, _, result = command(review, path + "/briefs", {"brief": stale}, expected_head=1, request_id=stale_request)
    assert status == 409 and result["error"]["reason"] == "brief_version_conflict"
    assert result["request_id"] == stale_request
    assert result["error"]["expected_head"] == 1 and result["error"]["current_head"] == 2
    restarted = ReviewApp(app.campaigns.db, "named-reviewer")
    with running(restarted) as reopened_url:
        status, _, history = api(reopened_url, path + "/briefs")
        assert status == 200
        briefs = {item["version"]: api(reopened_url, f"/briefs/{item['brief_id']}")[2]["data"] for item in history["data"]["briefs"]}
        assert briefs[2]["document"]["original_input"] == "Prioritize product relevance; check audience later."
        assert briefs[1]["document"]["original_input"] == original
        criterion = briefs[2]["executable_profile"]["criteria"][0]
        assert criterion["label"] == "Preferred product relevance" and criterion["importance"] == "preference"
        history = restarted.campaigns.read_campaign(path.rsplit("/", 1)[1], restarted.actor)["briefs"]
        assert len(history) == 2 and history[0] == first
        assert history[1]["executable_profile"]["brief_version"] == 2
        assert history[1]["recorded_by"] == "named-reviewer"

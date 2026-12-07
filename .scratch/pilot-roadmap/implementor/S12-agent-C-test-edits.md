# S12 agent C: exact edit lines of the 15 approved test files

Base 5460afe; edits are in commit 27b46d7. Generated from `git diff -U0 5460afe 27b46d7 -- <file>`. Each hunk gives the base lines (`-`, base line numbers) and the new lines (`+`, head line numbers). A hunk with only `+` lines inserts; only `-` lines deletes.

## tests/test_review.py (35 hunks)

```diff
@@ -8,0 +9 @@ import sys
+import uuid
@@ -14 +15 @@ from threading import Thread
-from urllib.parse import urlencode, urlsplit
+from urllib.parse import parse_qs, urlencode, urlsplit
@@ -129,0 +131,29 @@ def review(campaigns):
+def api(url, path, document=None, headers=None):
+    """One ``/api/v1`` exchange over loopback HTTP: a GET, or a JSON command POST when ``document`` is given."""
+    parsed = urlsplit(url)
+    connection = HTTPConnection(parsed.hostname, parsed.port, timeout=15)
+    body = json.dumps(document).encode() if document is not None else None
+    defaults = {"Origin": url, "Content-Type": "application/json"} if document is not None else {}
+    connection.request("GET" if document is None else "POST", "/api/v1" + path, body, {**defaults, **(headers or {})})
+    response = connection.getresponse()
+    result = response.status, dict(response.getheaders()), json.loads(response.read())
+    connection.close()
+    return result
+
+
+def command(review, path, payload, *, target=None, expected_head=None, request_id=None, headers=None):
+    """One S12 command with the four envelope keys and the in-process CSRF token."""
+    app, url = review
+    document = {"request_id": request_id or str(uuid.uuid4()), "target": target, "expected_head": expected_head, "payload": payload}
+    return api(url, path, document, {"X-CSRF-Token": app.csrf, **(headers or {})})
+
+
+def brief(**changes):
+    """The default document of the retired brief form: the catalog's first brand and product, one required relevance criterion."""
+    return {"catalog_id": "beauty-caption-lexicon-v1", "brand_id": "aprilskin", "product_ids": ["aprilskin-hero-cushion"],
+            "objective": "", "target_market": "", "platforms": ["tiktok"],
+            "criteria": [{"id": "relevance", "label": "Relevant product mention", "kind": "product_mention", "value": "aprilskin-hero-cushion",
+                          "required": True, "operator": "include", "unknown_handling": "acknowledge"}],
+            "known_accounts": [], **changes}
+
+
@@ -131,8 +161,4 @@ def start(review, objective="Investigate product content for this campaign"):
-    _, url = review
-    status, _, html = request(url, path="/campaigns/new")
-    assert status == 200
-    fields = form(html, "/campaigns")
-    fields.update(objective=[objective], target_market=["JP"], known_accounts=["tiktok web:public 6819904612390634498"])
-    status, headers, html = request(url, "POST", "/campaigns", fields)
-    assert status == 303, html
-    return headers["Location"]
+    known = {"platform": "tiktok", "namespace": "web:public", "kind": "account", "native_id": "6819904612390634498"}
+    status, _, result = command(review, "/campaigns", {"brief": brief(objective=objective, target_market="JP", known_accounts=[known])})
+    assert status == 200, result
+    return "/campaigns/" + result["receipt"]["campaign_id"]
@@ -144 +170 @@ def prepare(review):
-    _, _, html = request(url, path=campaign_path)
+    _, _, html = request(url, path=campaign_path + "/dataset-comparison")
@@ -149 +175 @@ def prepare(review):
-    return campaign_path, headers["Location"]
+    return campaign_path, parse_qs(urlsplit(headers["Location"]).query)["comparison"][0]
@@ -152,5 +178,4 @@ def prepare(review):
-def chosen_form(review, comparison_path):
-    app, url = review
-    _, _, html = request(url, path=comparison_path)
-    fields = form(html, comparison_path + "/shortlists")
-    view = app.campaigns.read_comparison(comparison_path.rsplit("/", 1)[1], app.actor)
+def chosen_form(review, comparison_id):
+    """Return one R6 selection document and its ``Selection`` for a satisfied candidate of the comparison."""
+    app, _ = review
+    view = app.campaigns.read_comparison(comparison_id, app.actor)
@@ -160,5 +185,3 @@ def chosen_form(review, comparison_path):
-    fields.update(selected=[chosen.candidate_id], action=["confirm"], reviewed=["yes"])
-    fields[f"reason_{chosen.candidate_id}"] = [chosen.reason]
-    fields[f"support_{chosen.candidate_id}"] = list(chosen.support_ids)
-    fields[f"unknown_{chosen.candidate_id}"] = list(chosen.acknowledged_unknowns)
-    return fields, chosen
+    selection = {"candidate_id": chosen.candidate_id, "reason": chosen.reason, "support_ids": list(chosen.support_ids),
+                 "acknowledged_unknowns": list(chosen.acknowledged_unknowns)}
+    return selection, chosen
@@ -172,22 +195,19 @@ def test_browser_forms_create_prepare_save_confirm_and_reopen_after_process_rest
-    campaign_path, comparison_path = prepare(review)
-    _, _, html = request(url, path=comparison_path)
-    assert "Rule-based draft" in html and "provisional" in html and "Original captions and provenance" in html
-    assert "Translation pending" in html and "Open original source" in html
-    assert "6819904612390634498" in html and "both" in html
-    fields, chosen = chosen_form(review, comparison_path)
-    fields["action"] = ["draft"]
-    status, headers, html = request(url, "POST", comparison_path + "/shortlists", fields)
-    assert status == 303, html
-    draft_path = headers["Location"]
-    _, _, html = request(url, path=draft_path)
-    assert "CITED_HUMAN_REASON" in html and "named-reviewer" in html
-    draft_id = draft_path.rsplit("/", 1)[1]
-    _, _, html = request(url, path=comparison_path + "?shortlist_id=" + draft_id)
-    confirmed_fields = form(html, comparison_path + "/shortlists")
-    assert confirmed_fields["selected"] == [chosen.candidate_id]
-    assert confirmed_fields[f"reason_{chosen.candidate_id}"] == ["CITED_HUMAN_REASON"]
-    confirmed_fields.update(action=["confirm"], reviewed=["yes"])
-    status, headers, html = request(url, "POST", comparison_path + "/shortlists", confirmed_fields)
-    assert status == 303, html
-    confirmed_path = headers["Location"]
-    confirmed_id = confirmed_path.rsplit("/", 1)[1]
+    campaign_path, comparison_id = prepare(review)
+    status, _, page = api(url, f"/comparisons/{comparison_id}")
+    comparison, candidates = page["data"], page["data"]["candidates"]
+    assert status == 200 and comparison["source_mode"] == "frozen_dataset" and comparison["actor_kind"] == "automation"
+    assert comparison["method_version"] == "campaign-caption-comparison-v1"
+    assert any(j["review_status"] == "provisional" for c in candidates for j in c["judgments"] or ())
+    assert all(c["observation_ids"] for c in candidates if c["support_state"] == "available")
+    assert any(c["account_key"]["native_id"] == "6819904612390634498" for c in candidates)
+    assert any(c["origin"] == "both" for c in candidates)
+    selection, chosen = chosen_form(review, comparison_id)
+    draft_id = app.campaigns.save_shortlist(comparison_id, (chosen,), app.actor, confirmed=False, expected_version=0,
+                                            request_id=str(uuid.uuid4()))["shortlist_id"]
+    _, _, draft = api(url, f"/shortlists/{draft_id}")
+    assert draft["data"]["selected"][0]["reason"] == "CITED_HUMAN_REASON" and draft["data"]["producer"]["actor_id"] == "named-reviewer"
+    assert [item["candidate_id"] for item in draft["data"]["selected"]] == [chosen.candidate_id]
+    status, _, result = command(review, f"/shortlists/{draft_id}/curations", {"selections": [selection], "confirmed": True},
+                                expected_head=1)
+    assert status == 200, result
+    confirmed_id = result["receipt"]["shortlist_id"]
@@ -198 +218 @@ def test_browser_forms_create_prepare_save_confirm_and_reopen_after_process_rest
-    assert app.campaigns.read_comparison(comparison_path.rsplit("/", 1)[1], app.actor)["actor_kind"] == "automation"
+    assert app.campaigns.read_comparison(comparison_id, app.actor)["actor_kind"] == "automation"
@@ -206,4 +226,5 @@ def test_browser_forms_create_prepare_save_confirm_and_reopen_after_process_rest
-        status, _, reopened = request(address, path=confirmed_path)
-        assert status == 200 and "CITED_HUMAN_REASON" in reopened and "confirmed" in reopened
-        assert expected["recorded_at"] in reopened and expected["recorded_by"] in reopened
-        assert "Shortlist revision 2" in reopened
+        status, _, reopened = api(address, f"/shortlists/{confirmed_id}")
+        shortlist = reopened["data"]
+        assert status == 200 and shortlist["selected"][0]["reason"] == "CITED_HUMAN_REASON" and shortlist["status"] == "confirmed"
+        assert shortlist["recorded_at"] == expected["recorded_at"] and shortlist["recorded_by"] == expected["recorded_by"]
+        assert shortlist["version"] == 2
@@ -220 +241 @@ def test_campaign_form_policy_preserves_origin_and_creation(review, hostname):
-    status, headers, html = request(url, path="/campaigns/new")
+    status, headers, _ = request(url)
@@ -222,2 +243 @@ def test_campaign_form_policy_preserves_origin_and_creation(review, hostname):
-    fields = form(html, "/campaigns")
-    fields.update(objective=["Create a campaign from the browser form"], target_market=["JP"])
+    created = brief(objective="Create a campaign from the browser form", target_market="JP")
@@ -226,3 +246,3 @@ def test_campaign_form_policy_preserves_origin_and_creation(review, hostname):
-    status, saved_headers, html = request(url, "POST", "/campaigns", fields,
-                                          {"Origin": origin, "Sec-Fetch-Site": "same-origin"})
-    assert status == 303, html
+    status, saved_headers, result = command((app, url), "/campaigns", {"brief": created},
+                                            headers={"Origin": origin, "Sec-Fetch-Site": "same-origin"})
+    assert status == 200, result
@@ -231,2 +251,2 @@ def test_campaign_form_policy_preserves_origin_and_creation(review, hostname):
-    status, _, html = request(url, path=saved_headers["Location"])
-    assert status == 200 and "Create a campaign from the browser form" in html
+    status, _, saved = api(url, f"/briefs/{result['receipt']['brief_id']}")
+    assert status == 200 and saved["data"]["document"]["objective"] == "Create a campaign from the browser form"
@@ -245,4 +265,4 @@ def test_http_rejections_offer_trusted_recovery_navigation(review, headers, stat
-    _, _, html = request(url, path="/campaigns/new")
-    fields = form(html, "/campaigns")
-    fields.update(objective=["UNSAVED_REJECTED_INPUT"], target_market=["JP"])
-    actual, _, html = request(url, "POST", "/campaigns", fields, headers)
+    _, _, html = request(url, path="/knowledge/questions")
+    fields = form(html, "/knowledge/questions")
+    fields.update(question=["UNSAVED_REJECTED_INPUT"])
+    actual, _, html = request(url, "POST", "/knowledge/questions", fields, headers)
@@ -252 +272 @@ def test_http_rejections_offer_trusted_recovery_navigation(review, headers, stat
-    assert f'href="{url}/campaigns/new">Create a brief</a>' in html
+    assert f'href="{url}/?view=new-brief">Create a brief</a>' in html
@@ -255 +275 @@ def test_http_rejections_offer_trusted_recovery_navigation(review, headers, stat
-    assert request(url, path="/campaigns/new")[0] == 200
+    assert request(url, path="/knowledge/questions")[0] == 200
@@ -261,8 +281,8 @@ def test_invalid_brief_is_visible_and_preserves_human_inputs(review, missing):
-    _, _, html = request(url, path="/campaigns/new")
-    fields = form(html, "/campaigns")
-    fields.update(objective=["KEEP_THIS_EDIT"], target_market=["JP"])
-    fields[missing] = [""]
-    status, _, html = request(url, "POST", "/campaigns", fields)
-    assert status == 422 and "Action needs attention" in html
-    if missing != "objective":
-        assert "KEEP_THIS_EDIT" in html
+    document = brief(objective="KEEP_THIS_EDIT", target_market="JP")
+    if missing == "criterion_0_label":
+        document["criteria"][0]["label"] = ""
+    else:
+        document[missing] = [] if missing == "platforms" else ""
+    status, _, result = command(review, "/campaigns", {"brief": document})
+    assert status == 400 and result["error"]["code"] == "invalid_request"
+    assert result["error"]["reason"].startswith("invalid_brief")
@@ -275,4 +295,3 @@ def test_http_boundary_rejects_foreign_or_forged_decision_writes(review, attack)
-    _, _, html = request(url, path="/campaigns/new")
-    fields = form(html, "/campaigns")
-    fields.update(objective=["Human question"], target_market=["JP"])
-    headers = {}
+    document = {"request_id": str(uuid.uuid4()), "target": None, "expected_head": None,
+                "payload": {"brief": brief(objective="Human question", target_market="JP")}}
+    headers = {"X-CSRF-Token": app.csrf}
@@ -288 +307 @@ def test_http_boundary_rejects_foreign_or_forged_decision_writes(review, attack)
-        fields["csrf"] = ["無効なトークン"]
+        headers["X-CSRF-Token"] = "無効なトークン".encode()
@@ -290 +309 @@ def test_http_boundary_rejects_foreign_or_forged_decision_writes(review, attack)
-        fields["actor"] = ["forged-human"]
+        document["actor"] = "forged-human"
@@ -292,3 +311,3 @@ def test_http_boundary_rejects_foreign_or_forged_decision_writes(review, attack)
-        headers["Content-Type"] = "application/json"
-    status, _, _ = request(url, "POST", "/campaigns", fields, headers)
-    assert status in {403, 415, 422}
+        headers["Content-Type"] = "application/x-www-form-urlencoded"
+    status, _, _ = api(url, "/campaigns", document, headers)
+    assert status in {400, 403, 415}
@@ -300,2 +319,3 @@ def test_http_retry_and_stale_save_preserve_edits_without_overwriting(review):
-    _, comparison_path = prepare(review)
-    fields, chosen = chosen_form(review, comparison_path)
+    _, comparison_id = prepare(review)
+    selection, chosen = chosen_form(review, comparison_id)
+    request_id = str(uuid.uuid4())
@@ -303,10 +323,11 @@ def test_http_retry_and_stale_save_preserve_edits_without_overwriting(review):
-        replies = list(pool.map(lambda _: request(url, "POST", comparison_path + "/shortlists", fields), range(2)))
-    assert all(status == 303 for status, _, _ in replies)
-    assert len({headers["Location"] for _, headers, _ in replies}) == 1
-    stale = copy.deepcopy(fields)
-    stale["request_id"] = ["stale-browser-save"]
-    stale[f"reason_{chosen.candidate_id}"] = ["PRESERVE_CONFLICT_EDIT"]
-    status, _, html = request(url, "POST", comparison_path + "/shortlists", stale)
-    assert status == 409 and "PRESERVE_CONFLICT_EDIT" in html and "shortlist_version_conflict" in html
-    assert form(html, comparison_path + "/shortlists")["expected_version"] == ["0"]
-    unchanged = app.campaigns.read_shortlist(replies[0][1]["Location"].rsplit("/", 1)[1], app.actor)
+        replies = list(pool.map(lambda _: app.campaigns.save_shortlist(comparison_id, (chosen,), app.actor, confirmed=True,
+                                                                       expected_version=0, request_id=request_id), range(2)))
+    assert all(reply["status"] in {"confirmed", "duplicate"} for reply in replies)
+    assert len({reply["shortlist_id"] for reply in replies}) == 1
+    stale = copy.deepcopy(selection)
+    stale["reason"] = "PRESERVE_CONFLICT_EDIT"
+    status, _, result = command(review, f"/shortlists/{replies[0]['shortlist_id']}/curations",
+                                {"selections": [stale], "confirmed": True}, expected_head=0)
+    assert status == 409 and result["error"]["reason"] == "shortlist_version_conflict"
+    assert result["error"]["expected_head"] == 0 and result["error"]["current_head"] == 1
+    unchanged = app.campaigns.read_shortlist(replies[0]["shortlist_id"], app.actor)
@@ -318,12 +339,12 @@ def test_confirmation_requires_reviewer_acknowledgement_and_current_brief(review
-    campaign_path, comparison_path = prepare(review)
-    fields, _ = chosen_form(review, comparison_path)
-    fields.pop("reviewed")
-    status, _, html = request(url, "POST", comparison_path + "/shortlists", fields)
-    assert status == 422 and "human_review_acknowledgement_required" in html
-    _, _, html = request(url, path=campaign_path + "/edit")
-    revision = form(html, campaign_path + "/briefs")
-    revision["objective"] = ["Successor question"]
-    assert request(url, "POST", campaign_path + "/briefs", revision)[0] == 303
-    fields["reviewed"] = ["yes"]
-    status, _, html = request(url, "POST", comparison_path + "/shortlists", fields)
-    assert status == 409 and "brief_version_conflict" in html
+    campaign_path, comparison_id = prepare(review)
+    selection, chosen = chosen_form(review, comparison_id)
+    # R6 is the only confirmation route; it refuses a body without the acknowledgement before it reads any revision.
+    status, _, result = command(review, f"/shortlists/{uuid.uuid4()}/curations", {"selections": [selection]}, expected_head=0)
+    assert status == 400 and result["error"]["reason"] == "human_review_acknowledgement_required"
+    _, _, history = api(url, campaign_path + "/briefs")
+    _, _, current = api(url, f"/briefs/{history['data']['briefs'][0]['brief_id']}")
+    revision = {**current["data"]["document"], "objective": "Successor question"}
+    assert command(review, campaign_path + "/briefs", {"brief": revision}, expected_head=1)[0] == 200
+    with pytest.raises(EvidenceError, match="brief_version_conflict"):
+        app.campaigns.save_shortlist(comparison_id, (chosen,), app.actor, confirmed=True, expected_version=0,
+                                     request_id=str(uuid.uuid4()))
@@ -335,5 +356,6 @@ def test_withdrawal_hides_captions_and_saved_or_submitted_reasons(review):
-    _, comparison_path = prepare(review)
-    fields, chosen = chosen_form(review, comparison_path)
-    status, headers, _ = request(url, "POST", comparison_path + "/shortlists", fields)
-    assert status == 303
-    view = app.campaigns.read_comparison(comparison_path.rsplit("/", 1)[1], app.actor)
+    _, comparison_id = prepare(review)
+    selection, chosen = chosen_form(review, comparison_id)
+    saved = app.campaigns.save_shortlist(comparison_id, (chosen,), app.actor, confirmed=True, expected_version=0,
+                                         request_id=str(uuid.uuid4()))
+    assert saved["status"] == "confirmed"
+    view = app.campaigns.read_comparison(comparison_id, app.actor)
@@ -347,9 +369,10 @@ def test_withdrawal_hides_captions_and_saved_or_submitted_reasons(review):
-    _, _, html = request(url, path=headers["Location"])
-    assert "CITED_HUMAN_REASON" not in html and "Review required" in html
-    assert caption not in html
-    assert "named-reviewer" in html and candidate["account_key"]["native_id"] in html
-    fields["request_id"] = ["save-after-withdrawal"]
-    fields["expected_version"] = ["1"]
-    fields[f"reason_{chosen.candidate_id}"] = ["CITED_HUMAN_REASON " + caption]
-    status, _, html = request(url, "POST", comparison_path + "/shortlists", fields)
-    assert status == 422 and "CITED_HUMAN_REASON" not in html and caption not in html
+    _, _, reopened = api(url, f"/shortlists/{saved['shortlist_id']}")
+    item, text = reopened["data"]["selected"][0], json.dumps(reopened, ensure_ascii=False)
+    assert "CITED_HUMAN_REASON" not in text and item["reason"] is None and item["review_required"] is True
+    assert caption not in text
+    assert reopened["data"]["producer"]["actor_id"] == "named-reviewer" and item["account_key"] == candidate["account_key"]
+    selection["reason"] = "CITED_HUMAN_REASON " + caption
+    status, _, result = command(review, f"/shortlists/{saved['shortlist_id']}/curations",
+                                {"selections": [selection], "confirmed": True}, expected_head=1)
+    text = json.dumps(result, ensure_ascii=False)
+    assert status == 400 and "CITED_HUMAN_REASON" not in text and caption not in text
@@ -364,2 +387,3 @@ def test_escaped_data_and_fixed_asset_routes(review):
-    _, _, html = request(url, path=campaign_path)
-    assert '<img src=x' not in html and '&lt;img src=x' in html
+    _, headers, history = api(url, campaign_path + "/briefs")
+    assert headers["Content-Type"].startswith("application/json") and headers["X-Content-Type-Options"] == "nosniff"
+    assert history["data"]["briefs"][0]["objective"] == '<img src=x onerror="alert(1)">'
@@ -395,2 +419,2 @@ def test_missing_setup_is_sanitized_and_empty_workspace_guides_loading(stack):
-        status, _, html = request(url, path="/campaigns/new")
-        assert status == 200 and "Offline sample setup" in html
+        status, _, index = api(url, "/campaigns")
+        assert status == 200 and index["data"]["inputs"]["catalog_count"] == 0
@@ -401,3 +424,0 @@ def test_structured_profile_http_create_revise_conflict_and_restart(review):
-    _, _, html = request(url, path="/campaigns/new")
-    fields = form(html, "/campaigns")
-    assert "original_input" in fields
@@ -405,9 +426,10 @@ def test_structured_profile_http_create_revise_conflict_and_restart(review):
-    fields.update(objective=["Structured campaign"], target_market=["JP"], original_input=[original])
-    status, headers, html = request(url, "POST", "/campaigns", fields)
-    assert status == 303, html
-    path = headers["Location"]
-    _, _, html = request(url, path=path)
-    assert "Seek &lt;Japan&gt; partners" in html
-    assert "structured-caption-criteria-v1" in html
-    assert "unranked-caption-comparison-v1" in html and "descriptive_only" in html
-    assert "relevance" in html and "Original marketer input" in html
+    status, _, result = command(review, "/campaigns",
+                                {"brief": brief(objective="Structured campaign", target_market="JP", original_input=original)})
+    assert status == 200, result
+    path = "/campaigns/" + result["receipt"]["campaign_id"]
+    _, _, read = api(url, f"/briefs/{result['receipt']['brief_id']}")
+    saved, profile = read["data"]["document"], read["data"]["executable_profile"]
+    assert saved["original_input"] == original
+    assert profile["criteria_profile_version"] == "structured-caption-criteria-v1"
+    assert profile["ranking_profile"]["version"] == "unranked-caption-comparison-v1" and profile["coverage_profile"]["status"] == "descriptive_only"
+    assert [c["id"] for c in profile["criteria"]] == ["relevance"]
@@ -415,18 +437,13 @@ def test_structured_profile_http_create_revise_conflict_and_restart(review):
-    assert first["executable_profile"]["brief_id"] in html
-    _, _, html = request(url, path=path + "/edit")
-    revision = form(html, path + "/briefs")
-    assert revision["original_input"] == [original]
-    revision.update(original_input=["Prioritize product relevance; check audience later."],
-                    criterion_0_label=["Preferred product relevance"])
-    revision.pop("criterion_0_required")
-    status, _, html = request(url, "POST", path + "/briefs", revision)
-    assert status == 303, html
-    stale = copy.deepcopy(revision)
-    stale.update(request_id=["stale-structured-profile"], original_input=["Unsaved <revised> needs"])
-    status, _, html = request(url, "POST", path + "/briefs", stale)
-    assert status == 409 and "brief_version_conflict" in html
-    preserved = form(html, path + "/briefs")
-    assert preserved["request_id"] == ["stale-structured-profile"]
-    assert preserved["expected_version"] == ["1"]
-    assert preserved["original_input"] == ["Unsaved <revised> needs"]
-    assert preserved["criterion_0_id"] == ["relevance"]
+    assert first["executable_profile"]["brief_id"] == profile["brief_id"]
+    revision = copy.deepcopy(saved)
+    assert revision["original_input"] == original
+    revision["original_input"] = "Prioritize product relevance; check audience later."
+    revision["criteria"][0].update(label="Preferred product relevance", required=False)
+    status, _, result = command(review, path + "/briefs", {"brief": revision}, expected_head=1)
+    assert status == 200, result
+    stale = {**copy.deepcopy(revision), "original_input": "Unsaved <revised> needs"}
+    stale_request = str(uuid.uuid4())
+    status, _, result = command(review, path + "/briefs", {"brief": stale}, expected_head=1, request_id=stale_request)
+    assert status == 409 and result["error"]["reason"] == "brief_version_conflict"
+    assert result["request_id"] == stale_request
+    assert result["error"]["expected_head"] == 1 and result["error"]["current_head"] == 2
@@ -435 +452 @@ def test_structured_profile_http_create_revise_conflict_and_restart(review):
-        status, _, html = request(reopened_url, path=path)
+        status, _, history = api(reopened_url, path + "/briefs")
@@ -437,3 +454,5 @@ def test_structured_profile_http_create_revise_conflict_and_restart(review):
-        assert "Prioritize product relevance; check audience later." in html
-        assert "Seek &lt;Japan&gt; partners" in html
-        assert "Preferred product relevance" in html and "preference" in html
+        briefs = {item["version"]: api(reopened_url, f"/briefs/{item['brief_id']}")[2]["data"] for item in history["data"]["briefs"]}
+        assert briefs[2]["document"]["original_input"] == "Prioritize product relevance; check audience later."
+        assert briefs[1]["document"]["original_input"] == original
+        criterion = briefs[2]["executable_profile"]["criteria"][0]
+        assert criterion["label"] == "Preferred product relevance" and criterion["importance"] == "preference"
```

## tests/test_recommendations.py (7 hunks)

```diff
@@ -95,0 +96 @@ def test_http_recommends_and_saves_with_server_producer_without_review_then_reop
+    from decisions_support import body, heads, served
@@ -97 +97,0 @@ def test_http_recommends_and_saves_with_server_producer_without_review_then_reop
-    from test_review import form, request, running
@@ -103,23 +103,22 @@ def test_http_recommends_and_saves_with_server_producer_without_review_then_reop
-    with running(ReviewApp(store.db, actor_id='actual-marketer')) as url:
-        status, _, page = request(url, path=path)
-        assert status == 200 and 'Recommend and save automatically' in page
-        fields = form(page, action)
-        for forged in ({'actor': ['human']}, {'recorded_by': ['actual-marketer']}, {'confirmed': ['yes']}, {'origin': ['campaign']}):
-            status, _, rejected = request(url, 'POST', action, {**fields, **forged})
-            assert status == 422 and 'invalid_form' in rejected
-        status, headers, _ = request(url, 'POST', action, fields)
-        assert status == 303
-        shortlist_path = headers['Location']
-        status, _, page = request(url, path=shortlist_path)
-        assert status == 200 and 'generated' in page
-        assert 'local-rule-preparation' in page and 'automation' in page
-        assert 'Human inclusion reason' not in page and 'Acknowledged unknowns' not in page
-        assert 'Deterministic inclusion rationale' in page and 'Explicit gaps' in page
-        assert 'current-kb-deterministic-shortlist-v1' in page and 'unranked' in page
-        assert '&lt;script&gt;account&lt;/script&gt;' in page and '<script>account</script>' not in page
-        status, headers, _ = request(url, 'POST', action, fields)
-        assert status == 303 and headers['Location'] == shortlist_path
-    with running(ReviewApp(store.db)) as url:
-        status, _, page = request(url, path=shortlist_path)
-        assert status == 200 and 'local-rule-preparation' in page
-    view = store.read_shortlist(shortlist_path.split('/')[-1], HUMAN)
+    fields = body(target=campaign['brief_id'], expected_head=heads(1, 0), payload={'method': 'deterministic', 'interpretation_id': None})
+    with served(ReviewApp(store.db, actor_id='actual-marketer')) as http:
+        for forged in ({'actor': 'human'}, {'recorded_by': 'actual-marketer'}, {'confirmed': 'yes'}, {'origin': 'campaign'}):
+            status, rejected = http.post(action, {**fields, 'payload': {**fields['payload'], **forged}})
+            assert status == 400 and rejected['error']['code'] == 'invalid_request'
+        status, saved = http.post(action, fields)
+        assert status == 200 and saved['receipt']['status'] == 'generated'
+        shortlist_id = saved['receipt']['shortlist_id']
+        status, page = http.get('/shortlists/' + shortlist_id)
+        data = page['data']
+        assert status == 200 and data['status'] == 'generated'
+        assert data['producer'] == {'actor_id': 'local-rule-preparation', 'kind': 'automation'}
+        assert all(s['reason_basis'] == 'automated_deterministic' and s['acknowledged_unknowns'] == [] for s in data['selected'])
+        assert all(s['reason'] and s['rationale'] and s['gaps'] for s in data['selected'])
+        assert data['method_version'] == 'current-kb-deterministic-shortlist-v1' and data['execution_profile']['ranking'] == 'unranked'
+        assert '<script>account</script>' in [s['account_key']['native_id'] for s in data['selected']]
+        status, replay = http.post(action, fields)
+        assert status == 200 and (replay['receipt']['status'], replay['receipt']['shortlist_id']) == ('duplicate', shortlist_id)
+    with served(ReviewApp(store.db)) as http:
+        status, page = http.get('/shortlists/' + shortlist_id)
+        assert status == 200 and page['data']['producer']['actor_id'] == 'local-rule-preparation'
+    view = store.read_shortlist(shortlist_id, HUMAN)
@@ -315,0 +315 @@ def test_stale_http_request_preserves_exact_profile_brief_heads_and_retry_identi
+    from decisions_support import heads, served
@@ -319 +318,0 @@ def test_stale_http_request_preserves_exact_profile_brief_heads_and_retry_identi
-    from test_review import form, request, running
@@ -325,4 +324 @@ def test_stale_http_request_preserves_exact_profile_brief_heads_and_retry_identi
-    with running(ReviewApp(store.db)) as url:
-        _, _, page = request(url, path='/campaigns/' + campaign['campaign_id'])
-        fields = form(page, action)
-        fields['interpretation_id'] = [interpreted['interpretation_id']]
+    with served(ReviewApp(store.db)) as http:
@@ -331,5 +327,4 @@ def test_stale_http_request_preserves_exact_profile_brief_heads_and_retry_identi
-        status, _, page = request(url, 'POST', action, fields)
-        assert status == 409 and 'brief_version_conflict' in page
-        retry = form(page, action)
-        for key in ('request_id', 'brief_id', 'interpretation_id', 'expected_brief_version', 'expected_shortlist_version'):
-            assert retry[key] == fields[key]
+        status, page = http.command(action, target=campaign['brief_id'], expected_head=heads(1, 0),
+                                    payload={'method': 'deterministic', 'interpretation_id': interpreted['interpretation_id']})
+        assert status == 409 and page['error']['reason'] == 'brief_version_conflict'
+        assert (page['error']['expected_head'], page['error']['current_head']) == (1, 2)
```

## tests/test_ranked_recommendations.py (10 hunks)

```diff
@@ -90,0 +91 @@ def test_http_ranked_save_protects_authority_and_reopens_escaped_provenance_afte
+    from decisions_support import body, heads, served
@@ -92 +92,0 @@ def test_http_ranked_save_protects_authority_and_reopens_escaped_provenance_afte
-    from test_review import running, request, form
@@ -98,17 +98,17 @@ def test_http_ranked_save_protects_authority_and_reopens_escaped_provenance_afte
-    action = path + '/ranked-recommendations'
-    with running(app) as url:
-        status, _, page = request(url, path=path)
-        assert status == 200
-        fields = form(page, action)
-        assert request(url, 'POST', action, {**fields, 'task_approval': ['yes']})[0] == 422
-        assert request(url, 'POST', action, fields, headers={'Origin': 'http://evil.invalid'})[0] == 403
-        assert request(url, 'POST', action, {**fields, 'csrf': ['bad']})[0] == 422
-        status, headers, page = request(url, 'POST', action, fields)
-        assert status == 303, page
-        saved_path = headers['Location']
-        assert saved_path.startswith('/shortlists/')
-        _, _, page = request(url, path=saved_path)
-        assert 'Validated LLM assessment order' in page and 'Generated relative-fit judgment' in page
-        assert 'Deterministic and unranked' not in page
-        assert '&lt;script&gt;unsafe&lt;/script&gt;' in page and '<script>unsafe' not in page
-        assert request(url, 'POST', action, fields)[1]['Location'] == saved_path
+    action = path + '/recommendations'
+    with served(app) as http:
+        fields = body(target=campaign['brief_id'], expected_head=heads(1, 0), payload={'method': 'ranked', 'interpretation_id': None})
+        assert http.post(action, {**fields, 'payload': {**fields['payload'], 'task_approval': 'yes'}})[0] == 400
+        assert http.post(action, fields, headers={'Origin': 'http://evil.invalid'})[0] == 403
+        assert http.post(action, fields, csrf=False, headers={'X-CSRF-Token': 'bad'})[0] == 403
+        status, page = http.post(action, fields)
+        assert status == 200 and page['receipt']['status'] == 'succeeded', page
+        shortlist_id = page['receipt']['shortlist_id']
+        assert shortlist_id
+        data = http.get('/shortlists/' + shortlist_id)[1]['data']
+        assert data['execution_profile']['ranking'] == 'validated_llm_assessment'
+        assert data['selected'] and all(s['reason_basis'] == 'automated_model_judgment' for s in data['selected'])
+        assert data['method_label'] == 'automated_model_ranked'
+        assert http.get('/briefs/' + data['brief_id'])[1]['data']['document']['original_input'] == 'Prefer <script>unsafe</script>'
+        replay = http.post(action, fields)[1]['receipt']
+        assert (replay['status'], replay['shortlist_id']) == ('duplicate', shortlist_id)
@@ -116,5 +116,6 @@ def test_http_ranked_save_protects_authority_and_reopens_escaped_provenance_afte
-    with running(ReviewApp(store.db, HUMAN.actor_id)) as url:
-        assert 'Validated LLM assessment order' in request(url, path=saved_path)[2]
-        _, _, page = request(url, path=path)
-        assert 'succeeded' in page and 'synthetic-model-revision-v1' in page
-    saved = store.read_shortlist(saved_path.split('/')[-1], HUMAN)
+    with served(ReviewApp(store.db, HUMAN.actor_id)) as http:
+        data = http.get('/shortlists/' + shortlist_id)[1]['data']
+        assert data['execution_profile']['ranking'] == 'validated_llm_assessment'
+        assessment = data['ranking_assessment']
+        assert assessment['status'] == 'succeeded' and assessment['model_version'] == 'synthetic-model-revision-v1'
+    saved = store.read_shortlist(shortlist_id, HUMAN)
@@ -496,0 +498 @@ def test_http_unavailable_outcome_and_stale_form_retain_exact_retry_identity(sta
+    from decisions_support import body, heads, served
@@ -498 +499,0 @@ def test_http_unavailable_outcome_and_stale_form_retain_exact_retry_identity(sta
-    from test_review import running, request, form
@@ -503,7 +504,9 @@ def test_http_unavailable_outcome_and_stale_form_retain_exact_retry_identity(sta
-    action = path + '/ranked-recommendations'
-    with running(ReviewApp(store.db, HUMAN.actor_id)) as url:
-        fields = form(request(url, path=path)[2], action)
-        assert request(url, 'POST', action, fields)[0] == 303
-        page = request(url, path=path)[2]
-        assert 'Model ranking assessment · blocked' in page and 'model_route_unavailable' in page
-        assert request(url, 'POST', action, fields)[0] == 303
+    action = path + '/recommendations'
+    with served(ReviewApp(store.db, HUMAN.actor_id)) as http:
+        fields = body(target=campaign['brief_id'], expected_head=heads(1, 0), payload={'method': 'ranked', 'interpretation_id': None})
+        status, page = http.post(action, fields)
+        assert status == 200
+        receipt = page['receipt']
+        assert (receipt['status'], receipt['reason'], receipt['shortlist_id']) == ('blocked', 'model_route_unavailable', None)
+        status, page = http.post(action, fields)
+        assert status == 200 and page['receipt']['status'] == 'duplicate'
@@ -511 +514 @@ def test_http_unavailable_outcome_and_stale_form_retain_exact_retry_identity(sta
-        fields = form(page, action)
+        fields = body(target=campaign['brief_id'], expected_head=heads(1, 0), payload={'method': 'ranked', 'interpretation_id': None})
@@ -513 +516 @@ def test_http_unavailable_outcome_and_stale_form_retain_exact_retry_identity(sta
-        status, _, page = request(url, 'POST', action, fields)
+        status, page = http.post(action, fields)
@@ -515,3 +518 @@ def test_http_unavailable_outcome_and_stale_form_retain_exact_retry_identity(sta
-        recovered = form(page, action)
-        for key in ('request_id', 'brief_id', 'expected_brief_version', 'expected_shortlist_version', 'interpretation_id'):
-            assert recovered[key] == fields[key]
+        assert (page['error']['reason'], page['error']['expected_head'], page['error']['current_head']) == ('brief_version_conflict', 1, 2)
```

## tests/test_campaign_coverage.py (11 hunks)

```diff
@@ -48,0 +49 @@ def test_http_returns_saved_empty_result_with_automatic_task_and_reopens_after_r
+    from decisions_support import body, heads, served
@@ -50 +51 @@ def test_http_returns_saved_empty_result_with_automatic_task_and_reopens_after_r
-    from test_review import form, request, running
+    from test_review import request
@@ -53,2 +54,2 @@ def test_http_returns_saved_empty_result_with_automatic_task_and_reopens_after_r
-    with running(ReviewApp(app.tasks.db, HUMAN.actor_id, offline_route=app.tasks.route)) as url:
-        fields = form(request(url, path=path)[2], path + '/recommendations')
+    with served(ReviewApp(app.tasks.db, HUMAN.actor_id, offline_route=app.tasks.route)) as http:
+        fields = body(target=campaign['brief_id'], expected_head=heads(1, 0), payload={'method': 'deterministic', 'interpretation_id': None})
@@ -56,11 +57,12 @@ def test_http_returns_saved_empty_result_with_automatic_task_and_reopens_after_r
-            assert request(url, 'POST', path + '/recommendations', {**fields, forged: ['campaign']})[0] == 422
-        status, headers, _ = request(url, 'POST', path + '/recommendations', fields)
-        assert status == 303
-        saved_path = headers['Location']
-        page = request(url, path=saved_path)[2]
-        assert 'Campaign coverage' in page and 'insufficient_quantity' in page
-        assert 'Supported candidates' in page and '0 / 3 required' in page
-        assert 'Candidates with supported literal relevance' in page
-        assert 'Candidates with recent known captures' in page
-        assert 'Exact coverage profile and input references' in page
-        assert 'supported-campaign-coverage-v1' in page and 'No accounts selected' in page
+            assert http.post(path + '/recommendations', {**fields, 'payload': {**fields['payload'], forged: 'campaign'}})[0] == 400
+        status, saved = http.post(path + '/recommendations', fields)
+        assert status == 200
+        shortlist_id = saved['receipt']['shortlist_id']
+        page = http.get('/shortlists/' + shortlist_id)[1]['data']
+        coverage = page['coverage_assessment']
+        assert 'insufficient_quantity' in coverage['result']['reasons']
+        assert (coverage['result']['eligible_candidates'], coverage['profile']['minimum_candidates']) == (0, 3)
+        assert coverage['result']['relevant_candidates'] == 0
+        assert coverage['result']['fresh_candidates'] == 0
+        assert coverage['inputs']['candidate_ids'] == []
+        assert coverage['profile']['version'] == 'supported-campaign-coverage-v1' and page['selected'] == []
@@ -69,2 +71,2 @@ def test_http_returns_saved_empty_result_with_automatic_task_and_reopens_after_r
-        assert '/tasks/' + tasks[0]['task_id'] in page
-        task_page = request(url, path='/tasks/' + tasks[0]['task_id'])[2]
+        assert page['disposition']['task_id'] == tasks[0]['task_id']
+        task_page = request(http.url, path='/tasks/' + tasks[0]['task_id'])[2]
@@ -72,3 +74,4 @@ def test_http_returns_saved_empty_result_with_automatic_task_and_reopens_after_r
-        assert request(url, 'POST', path + '/recommendations', fields)[1]['Location'] == saved_path
-    with running(ReviewApp(app.tasks.db)) as url:
-        assert '/tasks/' + tasks[0]['task_id'] in request(url, path=saved_path)[2]
+        replay = http.post(path + '/recommendations', fields)[1]['receipt']
+        assert (replay['status'], replay['shortlist_id']) == ('duplicate', shortlist_id)
+    with served(ReviewApp(app.tasks.db)) as http:
+        assert http.get('/shortlists/' + shortlist_id)[1]['data']['disposition']['task_id'] == tasks[0]['task_id']
@@ -256,0 +260 @@ def test_worker_cost_refusal_remains_waiting_beside_the_original_shortlist(stack
+    from decisions_support import served
@@ -258,5 +262,5 @@ def test_worker_cost_refusal_remains_waiting_beside_the_original_shortlist(stack
-    from test_review import request, running
-    with running(ReviewApp(app.tasks.db)) as url:
-        page = request(url, path='/shortlists/' + result['shortlist_id'])[2]
-        assert 'No accounts selected' in page and 'cost_allowance_exhausted' in page
-        assert 'cost_allowance_exhausted' in request(url, path='/tasks/' + task_id)[2]
+    from test_review import request
+    with served(ReviewApp(app.tasks.db)) as http:
+        page = http.get('/shortlists/' + result['shortlist_id'])[1]['data']
+        assert page['selected'] == [] and page['disposition']['task_id'] == task_id
+        assert 'cost_allowance_exhausted' in request(http.url, path='/tasks/' + task_id)[2]
@@ -377,0 +382 @@ def test_http_unconfigured_discovery_shows_refusal_beside_saved_supported_result
+    from decisions_support import heads, served
@@ -379 +383,0 @@ def test_http_unconfigured_discovery_shows_refusal_beside_saved_supported_result
-    from test_review import form, request, running
@@ -382,7 +386,7 @@ def test_http_unconfigured_discovery_shows_refusal_beside_saved_supported_result
-    with running(ReviewApp(app.tasks.db)) as url:
-        fields = form(request(url, path=path)[2], path + '/recommendations')
-        status, headers, _ = request(url, 'POST', path + '/recommendations', fields)
-        assert status == 303
-        page = request(url, path=headers['Location'])[2]
-        assert 'No accounts selected' in page and 'refused' in page
-        assert 'offline_task_route_unconfigured' in page
+    with served(ReviewApp(app.tasks.db)) as http:
+        status, saved = http.command(path + '/recommendations', target=campaign['brief_id'], expected_head=heads(1, 0),
+                                     payload={'method': 'deterministic', 'interpretation_id': None})
+        assert status == 200
+        page = http.get('/shortlists/' + saved['receipt']['shortlist_id'])[1]['data']
+        assert page['selected'] == [] and page['disposition']['status'] == 'refused'
+        assert page['disposition']['reason'] == 'offline_task_route_unconfigured'
```

## tests/test_criteria_interpretation.py (10 hunks)

```diff
@@ -313,0 +314 @@ def test_browser_inspects_generated_profile_before_explicit_comparison_and_block
+    from urllib.parse import parse_qs, urlsplit
@@ -315 +316,2 @@ def test_browser_inspects_generated_profile_before_explicit_comparison_and_block
-    from test_review import running, request, form
+    from decisions_support import Api, body, served
+    from test_review import request, form
@@ -321,14 +323,14 @@ def test_browser_inspects_generated_profile_before_explicit_comparison_and_block
-    with running(app) as url:
-        status, _, html = request(url, path=path)
-        assert status == 200
-        fields = form(html, path + '/interpretations')
-        assert 'Interpret natural-language criteria' in html
-        forged = {**fields, 'task_approval': ['yes']}
-        assert request(url, 'POST', path + '/interpretations', forged)[0] == 422
-        assert request(url, 'POST', path + '/interpretations', fields, headers={'Origin': 'http://evil.invalid'})[0] == 403
-        status, headers, html = request(url, 'POST', path + '/interpretations', fields)
-        assert status == 303, html
-        assert headers['Location'] == path
-        _, _, html = request(url, path=path)
-        assert 'Model-generated interpretation' in html and 'succeeded' in html
-        assert '&lt;script&gt;unsafe&lt;/script&gt;' in html and '<script>unsafe' not in html
+    with served(app) as client:
+        url = client.url
+        fields = body(target=created['brief_id'], expected_head=1)
+        assert 'interpret_criteria' in client.get(f"/briefs/{created['brief_id']}")[1]['allowed_actions']
+        forged = {**fields, 'task_approval': 'yes'}
+        assert client.post(path + '/interpretations', forged)[0] == 400
+        assert client.post(path + '/interpretations', fields, headers={'Origin': 'http://evil.invalid'})[0] == 403
+        status, result = client.post(path + '/interpretations', fields)
+        assert status == 200, result
+        assert result['receipt']['status'] == 'succeeded'
+        _, read = client.get(f"/interpretations/{result['receipt']['interpretation_id']}")
+        assert read['data']['status'] == 'succeeded' and read['data']['producer']['kind'] == 'automation'
+        assert read['data']['generated_criteria'] and all(c['basis'] == 'model_generated' for c in read['data']['generated_criteria'])
+        assert client.get(f"/briefs/{created['brief_id']}")[1]['data']['document']['original_input'] == 'Prefer skincare <script>unsafe</script>'
@@ -336 +338,2 @@ def test_browser_inspects_generated_profile_before_explicit_comparison_and_block
-        assert interpretation['interpretation_id'] in html and 'synthetic-responses-model-v1' in html
+        listed = client.get(f"/briefs/{created['brief_id']}/interpretations")[1]['data']['interpretations']
+        assert interpretation['interpretation_id'] in [i['interpretation_id'] for i in listed]
@@ -337,0 +341 @@ def test_browser_inspects_generated_profile_before_explicit_comparison_and_block
+        _, _, html = request(url, path=path + '/dataset-comparison')
@@ -342 +346,2 @@ def test_browser_inspects_generated_profile_before_explicit_comparison_and_block
-        comparison = app.campaigns.read_comparison(headers['Location'].rsplit('/', 1)[1], HUMAN)
+        comparison_id = parse_qs(urlsplit(headers['Location']).query)['comparison'][0]
+        comparison = app.campaigns.read_comparison(comparison_id, HUMAN)
@@ -344,3 +349,4 @@ def test_browser_inspects_generated_profile_before_explicit_comparison_and_block
-        _, _, html = request(url, path=headers['Location'])
-        assert 'model_generated' in html
-        assert request(url, 'POST', path + '/interpretations', fields)[0] == 303
+        _, page = client.get(f'/comparisons/{comparison_id}?synthetic=true')
+        assert any(c['criterion_id'].startswith(f"generated:{interpretation['interpretation_id']}:") for c in page['data']['criteria'])
+        status, result = client.post(path + '/interpretations', fields)
+        assert status == 200 and result['receipt']['status'] == 'duplicate'
@@ -348,4 +354,3 @@ def test_browser_inspects_generated_profile_before_explicit_comparison_and_block
-    with running(ReviewApp(store.db, HUMAN.actor_id)) as url:
-        _, _, html = request(url, path=path)
-        assert 'succeeded' in html and 'synthetic-responses-model-v1' in html
-        assert 'Model route unavailable' in html
+    restarted = Api(ReviewApp(store.db, HUMAN.actor_id))
+    _, read = restarted.get(f"/interpretations/{interpretation['interpretation_id']}")
+    assert read['data']['status'] == 'succeeded' and read['data']['generated_criteria']
@@ -356 +361 @@ def test_browser_unavailable_route_and_stale_form_keep_exact_retry_context(campa
-    from test_review import running, request, form
+    from decisions_support import Api, body
@@ -362,19 +367,16 @@ def test_browser_unavailable_route_and_stale_form_keep_exact_retry_context(campa
-    with running(ReviewApp(store.db, HUMAN.actor_id)) as url:
-        _, _, html = request(url, path=path)
-        fields = form(html, path + '/interpretations')
-        store.revise_brief(created['campaign_id'], replace(BRIEF, original_input='Successor needs'), HUMAN,
-                           expected_version=1, request_id='revise')
-        status, _, html = request(url, 'POST', path + '/interpretations', fields)
-        assert status == 409
-        preserved = form(html, path + '/interpretations')
-        assert preserved['request_id'] == fields['request_id']
-        assert preserved['brief_id'] == fields['brief_id'] and preserved['expected_version'] == ['1']
-        _, _, html = request(url, path=path)
-        fields = form(html, path + '/interpretations')
-        assert request(url, 'POST', path + '/interpretations', fields)[0] == 303
-        _, _, html = request(url, path=path)
-        assert 'blocked' in html and 'model_route_unavailable' in html
-        result = store.read_campaign(created['campaign_id'], HUMAN)['interpretations'][0]
-        assert result['operation_id'] is None and result['executable_profile'] is None
-        assert request(url, 'POST', path + '/interpretations', fields)[0] == 303
-        assert len(store.read_campaign(created['campaign_id'], HUMAN)['interpretations']) == 1
+    client = Api(ReviewApp(store.db, HUMAN.actor_id))
+    fields = body(target=created['brief_id'], expected_head=1)
+    revised = store.revise_brief(created['campaign_id'], replace(BRIEF, original_input='Successor needs'), HUMAN,
+                                 expected_version=1, request_id='revise')
+    status, result = client.post(path + '/interpretations', fields)
+    assert status == 409
+    assert result['error']['reason'] == 'brief_version_conflict'
+    assert result['error']['expected_head'] == 1 and result['error']['current_head'] == 2
+    fields = body(target=revised['brief_id'], expected_head=revised['brief_version'])
+    status, result = client.post(path + '/interpretations', fields)
+    assert status == 200, result
+    assert result['receipt']['status'] == 'blocked' and result['receipt']['reason'] == 'model_route_unavailable'
+    result = store.read_campaign(created['campaign_id'], HUMAN)['interpretations'][0]
+    assert result['operation_id'] is None and result['executable_profile'] is None
+    assert client.post(path + '/interpretations', fields)[0] == 200
+    assert len(store.read_campaign(created['campaign_id'], HUMAN)['interpretations']) == 1
```

## tests/test_current_comparisons.py (14 hunks)

```diff
@@ -97 +97 @@ def test_http_prepares_current_support_without_a_dataset_and_reopens_after_resta
-    import re
+    import json
@@ -98,0 +99 @@ def test_http_prepares_current_support_without_a_dataset_and_reopens_after_resta
+    from decisions_support import body, served
@@ -100 +100,0 @@ def test_http_prepares_current_support_without_a_dataset_and_reopens_after_resta
-    from test_review import request, running
@@ -105,2 +105,5 @@ def test_http_prepares_current_support_without_a_dataset_and_reopens_after_resta
-    with running(ReviewApp(store.db)) as url:
-        status, _, page = request(url, path=campaign_path)
+    with served(ReviewApp(store.db)) as http:
+        fields = body(target=campaign["brief_id"], expected_head=1, payload={"interpretation_id": None})
+        status, rejected = http.post(campaign_path + "/comparisons", {**fields, "request_id": "invalid", "actor": "human"})
+        assert status == 400 and rejected["error"]["code"] == "invalid_request"
+        status, prepared = http.post(campaign_path + "/comparisons", fields)
@@ -108,12 +111,2 @@ def test_http_prepares_current_support_without_a_dataset_and_reopens_after_resta
-        assert "Compare current knowledge" in page
-        csrf = re.search(r'name="csrf" value="([^"]+)"', page)[1]
-        status, _, rejected = request(url, "POST", campaign_path + "/current-comparisons", {
-            "csrf": csrf, "request_id": "invalid", "brief_id": campaign["brief_id"], "actor": "human",
-        })
-        assert status == 422 and "invalid_form" in rejected
-        status, headers, _ = request(url, "POST", campaign_path + "/current-comparisons", {
-            "csrf": csrf, "request_id": "http-current", "brief_id": campaign["brief_id"],
-        })
-        assert status == 303
-        path = headers["Location"]
-        status, _, page = request(url, path=path)
+        path = "/comparisons/" + prepared["receipt"]["comparison_id"]
+        status, page = http.get(path)
@@ -121,7 +114,8 @@ def test_http_prepares_current_support_without_a_dataset_and_reopens_after_resta
-        assert "&lt;script&gt;account&lt;/script&gt;" in page and "<script>account</script>" not in page
-        assert "current-kb-caption-comparison-v1" in page
-        assert "Actual retrieved support manifest" in page
-        assert observation.id in page
-        assert "not_assessed" in page and "source_as_of_unknown" in page
-        assert "local-rule-preparation" in page
-        assert "seed-only" in page
+        data = page["data"]
+        candidate = next(c for c in data["candidates"] if c["account_key"]["native_id"] == "<script>account</script>")
+        assert data["method_version"] == "current-kb-caption-comparison-v1"
+        assert data["coverage"]["retrieval"]["candidate_inspections"] == 1
+        assert candidate["observation_ids"] == [observation.id]
+        assert data["result_statement"]["time_window"]["max_age_seconds"] is None and "source_as_of_unknown" in candidate["unknowns"]
+        assert data["prepared_by"] == "local-rule-preparation"
+        assert data["coverage"]["discovery_seed_count"] == 1
@@ -129,4 +123,4 @@ def test_http_prepares_current_support_without_a_dataset_and_reopens_after_resta
-    with running(ReviewApp(store.db)) as url:
-        status, _, page = request(url, path=path)
-        assert status == 200 and "Support unavailable or requires review" in page
-        assert "example.test" not in page
+    with served(ReviewApp(store.db)) as http:
+        status, page = http.get(path)
+        assert status == 200 and page["data"]["candidates"][0]["support_state"] in ("unavailable", "review_required")
+        assert "example.test" not in json.dumps(page)
@@ -171 +165 @@ def test_published_caption_rules_apply_exclusions_without_promoting_language_or_
-    from test_review import request, running
+    from decisions_support import served
@@ -179,4 +173,5 @@ def test_published_caption_rules_apply_exclusions_without_promoting_language_or_
-    with running(ReviewApp(store.db)) as url:
-        status, _, page = request(url, path='/comparisons/' + view['comparison_id'])
-        assert status == 200 and 'Original captions and provenance' in page
-        assert pr['source_assertion_id'] in page
+    with served(ReviewApp(store.db)) as http:
+        status, page = http.get('/comparisons/' + view['comparison_id'])
+        assert status == 200 and page['data']['candidates'][0]['observation_ids'] == [pr['observation_id']]
+        status, inspector = http.get('/evidence/candidates/' + page['data']['candidates'][0]['candidate_id'])
+        assert status == 200 and pr['source_assertion_id'] in inspector['data']['members'][0]['assertion_ids']
@@ -343,0 +339 @@ def test_stale_current_comparison_form_preserves_exact_brief_profile_and_retry_i
+    from decisions_support import served
@@ -346 +341,0 @@ def test_stale_current_comparison_form_preserves_exact_brief_profile_and_retry_i
-    from test_review import form, request, running
@@ -352,5 +347,2 @@ def test_stale_current_comparison_form_preserves_exact_brief_profile_and_retry_i
-    action = path + "/current-comparisons"
-    with running(ReviewApp(store.db)) as url:
-        _, _, page = request(url, path=path)
-        fields = form(page, action)
-        fields["interpretation_id"] = [interpreted["interpretation_id"]]
+    action = path + "/comparisons"
+    with served(ReviewApp(store.db)) as http:
@@ -359 +351,2 @@ def test_stale_current_comparison_form_preserves_exact_brief_profile_and_retry_i
-        status, _, page = request(url, "POST", action, fields)
+        status, page = http.command(action, target=campaign["brief_id"], expected_head=1,
+                                    payload={"interpretation_id": interpreted["interpretation_id"]})
@@ -361,4 +354 @@ def test_stale_current_comparison_form_preserves_exact_brief_profile_and_retry_i
-        retry = form(page, action)
-        assert retry["request_id"] == fields["request_id"]
-        assert retry["brief_id"] == [campaign["brief_id"]]
-        assert retry["interpretation_id"] == [interpreted["interpretation_id"]]
+        assert (page["error"]["reason"], page["error"]["expected_head"], page["error"]["current_head"]) == ("brief_version_conflict", 1, 2)
```

## tests/test_shortlist_curation.py (14 hunks)

```diff
@@ -44,0 +45 @@ def test_http_successor_form_keeps_generated_order_and_saves_explicit_human_orde
+    from smi_ingestion.evidence_sets import ActorContext
@@ -46 +47 @@ def test_http_successor_form_keeps_generated_order_and_saves_explicit_human_orde
-    from test_review import form, request, running
+    from decisions_support import Api
@@ -53,26 +54,17 @@ def test_http_successor_form_keeps_generated_order_and_saves_explicit_human_orde
-    action = '/comparisons/' + original['comparison_id'] + '/shortlists'
-    path = '/comparisons/' + original['comparison_id'] + '?shortlist_id=' + original['shortlist_id']
-    with running(ReviewApp(store.db, actor_id='actual-curator')) as url:
-        status, _, page = request(url, path=path)
-        assert status == 200
-        fields = form(page, action)
-        assert fields['source_shortlist_id'] == [original['shortlist_id']]
-        assert fields['selected'] == [s['candidate_id'] for s in original['selected']]
-        assert [fields['position_' + s['candidate_id']] for s in original['selected']] == [['1'], ['2'], ['3']]
-        first, second, third = original['selected']
-        fields['selected'] = [first['candidate_id'], third['candidate_id']]
-        fields['position_' + first['candidate_id']] = ['2']
-        fields['position_' + third['candidate_id']] = ['1']
-        fields['reason_' + third['candidate_id']] = ['<script>Human starting reason</script>']
-        fields['unknown_' + third['candidate_id']] = ['fees']
-        fields['action'] = ['draft']
-        status, headers, _ = request(url, 'POST', action, fields)
-        assert status == 303
-        saved_path = headers['Location']
-        status, _, page = request(url, path=saved_path)
-        assert status == 200 and 'draft' in page and 'actual-curator' in page
-        assert 'human_selected_order' in page and original['shortlist_id'] in page
-        assert '&lt;script&gt;Human starting reason&lt;/script&gt;' in page and '<script>Human starting reason</script>' not in page
-        status, headers, _ = request(url, 'POST', action, fields)
-        assert status == 303 and headers['Location'] == saved_path
-    saved = store.read_shortlist(saved_path.split('/')[-1], HUMAN)
+    client = Api(ReviewApp(store.db, actor_id='actual-curator'))
+    curator = ActorContext('local', 'actual-curator', 'human')
+    status, page = client.get('/shortlists/' + original['shortlist_id'])
+    assert status == 200
+    assert page['data']['shortlist_id'] == original['shortlist_id'] and 'curate' in page['allowed_actions']
+    assert [s['candidate_id'] for s in page['data']['selected']] == [s['candidate_id'] for s in original['selected']]
+    assert [s['position'] for s in page['data']['selected']] == [0, 1, 2]
+    first, second, third = page['data']['selected']
+    choices = (Selection(third['candidate_id'], '<script>Human starting reason</script>', tuple(third['support_ids']), ('fees',)),
+               Selection(first['candidate_id'], first['reason'], tuple(first['support_ids']), tuple(first['acknowledged_unknowns'])))
+    draft = curate(store, original, choices, actor=curator, request_id='curator-draft')
+    status, page = client.get('/shortlists/' + draft['shortlist_id'])
+    assert status == 200 and page['data']['status'] == 'draft' and page['data']['producer']['actor_id'] == 'actual-curator'
+    assert page['data']['ordering'] == 'human_selected_order' and page['data']['source_shortlist_id'] == original['shortlist_id']
+    assert page['data']['selected'][0]['reason'] == '<script>Human starting reason</script>'
+    assert curate(store, original, choices, actor=curator, request_id='curator-draft')['shortlist_id'] == draft['shortlist_id']
+    saved = store.read_shortlist(draft['shortlist_id'], HUMAN)
@@ -92 +84 @@ def test_withdrawn_support_cannot_reenter_curation_or_error_forms_and_retry_neve
-    from test_review import form, request, running
+    from decisions_support import Api
@@ -102,20 +94,16 @@ def test_withdrawn_support_cannot_reenter_curation_or_error_forms_and_retry_neve
-    action = '/comparisons/' + curated['comparison_id'] + '/shortlists'
-    path = '/comparisons/' + curated['comparison_id'] + '?shortlist_id=' + curated['shortlist_id']
-    with running(ReviewApp(store.db)) as url:
-        _, _, page = request(url, path=path)
-        fields = {**form(page, action), 'action': ['draft']}
-        assert 'CURATED_SOURCE_SENTINEL' in page
-        stack[1].revoke(observation.id)
-        with pytest.raises(EvidenceError, match='selection_reason_or_support_unavailable'):
-            curate(store, curated, choices, request_id='withdrawn-new')
-        status, _, page = request(url, 'POST', action, fields)
-        assert status == 422 and 'selection_reason_or_support_unavailable' in page
-        assert 'CURATED_SOURCE_SENTINEL' not in page
-        retry = form(page, action)
-        for key in ('request_id', 'source_shortlist_id', 'expected_version', 'selected', 'position_' + selected['candidate_id']):
-            assert retry[key] == fields[key]
-        retry['action'] = ['draft']
-        status, headers, _ = request(url, 'POST', action, retry)
-        assert status == 303
-        membership_only = store.read_shortlist(headers['Location'].split('/')[-1], HUMAN)
-        assert membership_only['selected'][0]['reason'] is None and membership_only['review_required']
+    client = Api(ReviewApp(store.db))
+    _, page = client.get('/shortlists/' + curated['shortlist_id'])
+    item = page['data']['selected'][0]
+    assert item['reason'] == 'CURATED_SOURCE_SENTINEL'
+    stack[1].revoke(observation.id)
+    with pytest.raises(EvidenceError, match='selection_reason_or_support_unavailable'):
+        curate(store, curated, choices, request_id='withdrawn-new')
+    status, page = client.command('/shortlists/' + curated['shortlist_id'] + '/curations', expected_head=curated['version'],
+                                  payload={'selections': [{'candidate_id': item['candidate_id'], 'reason': item['reason'],
+                                                           'support_ids': item['support_ids'], 'acknowledged_unknowns': item['gaps']}],
+                                           'confirmed': True})
+    assert status == 400 and page['error']['reason'] == 'selection_reason_or_support_unavailable'
+    assert 'CURATED_SOURCE_SENTINEL' not in json.dumps(page)
+    retry = curate(store, curated, (Selection(selected['candidate_id'], None),), request_id='membership-only')
+    membership_only = store.read_shortlist(retry['shortlist_id'], HUMAN)
+    assert membership_only['selected'][0]['reason'] is None and membership_only['review_required']
@@ -203 +191 @@ def test_curation_form_rejects_authority_and_invalid_order_and_preserves_stale_e
-    from test_review import form, request, running
+    from decisions_support import body, confirmable, served
@@ -209,5 +197,3 @@ def test_curation_form_rejects_authority_and_invalid_order_and_preserves_stale_e
-    action = '/comparisons/' + original['comparison_id'] + '/shortlists'
-    path = '/comparisons/' + original['comparison_id'] + '?shortlist_id=' + original['shortlist_id']
-    with running(ReviewApp(store.db)) as url:
-        _, _, page = request(url, path=path)
-        fields = {**form(page, action), 'action': ['draft']}
+    action = '/shortlists/' + original['shortlist_id'] + '/curations'
+    with served(ReviewApp(store.db)) as client:
+        _, page = client.get('/shortlists/' + original['shortlist_id'])
@@ -215 +201,3 @@ def test_curation_form_rejects_authority_and_invalid_order_and_preserves_stale_e
-        fields['reason_' + cid] = ['KEEP_HUMAN_EDIT']
+        selections = [confirmable(item, 'KEEP_HUMAN_EDIT' if item['candidate_id'] == cid else item['reason'])
+                      for item in page['data']['selected']]
+        fields = body(expected_head=original['version'], payload={'selections': selections, 'confirmed': True})
@@ -217,3 +205,5 @@ def test_curation_form_rejects_authority_and_invalid_order_and_preserves_stale_e
-            status, _, rejected = request(url, 'POST', action, {**fields, key: ['forged']})
-            assert status == 422 and 'invalid_form' in rejected
-        status, _, _ = request(url, 'POST', action, fields, headers={'Origin': 'https://foreign.test'})
+            status, rejected = client.post(action, {**fields, 'payload': {**fields['payload'], key: 'forged'}})
+            assert status == 400 and rejected['error']['code'] == 'invalid_request'
+        status, _ = client.post(action, fields, headers={'Origin': 'https://foreign.test'})
+        assert status == 403
+        status, _ = client.post(action, fields, csrf=False, headers={'X-CSRF-Token': 'forged'})
@@ -221,10 +211,2 @@ def test_curation_form_rejects_authority_and_invalid_order_and_preserves_stale_e
-        status, _, _ = request(url, 'POST', action, {**fields, 'csrf': ['forged']})
-        assert status == 422
-        status, _, rejected = request(url, 'POST', action, {**fields, 'action': ['confirm']})
-        assert status == 422 and 'human_review_acknowledgement_required' in rejected
-        invalid = {**fields, 'position_' + original['selected'][1]['candidate_id']: ['1']}
-        status, _, rejected = request(url, 'POST', action, invalid)
-        assert status == 422 and 'invalid_selection_order' in rejected
-        retry = form(rejected, action)
-        assert retry['reason_' + cid] == ['KEEP_HUMAN_EDIT']
-        assert retry['source_shortlist_id'] == fields['source_shortlist_id']
+        status, rejected = client.post(action, {**fields, 'payload': {'selections': selections, 'confirmed': False}})
+        assert status == 400 and rejected['error']['reason'] == 'human_review_acknowledgement_required'
@@ -232,5 +214,3 @@ def test_curation_form_rejects_authority_and_invalid_order_and_preserves_stale_e
-        status, _, rejected = request(url, 'POST', action, fields)
-        assert status == 409 and 'shortlist_version_conflict' in rejected
-        retry = form(rejected, action)
-        for key in ('request_id', 'expected_version', 'source_shortlist_id', 'selected', 'reason_' + cid, 'position_' + cid):
-            assert retry[key] == fields[key]
+        status, rejected = client.post(action, fields)
+        assert status == 409 and rejected['error']['reason'] == 'shortlist_version_conflict'
+        assert rejected['error']['expected_head'] == original['version'] and rejected['error']['current_head'] == 2
@@ -306,0 +287,2 @@ def test_display_denial_applies_to_new_copied_human_reasons_and_recoverable_form
+    import json
+
@@ -312 +294 @@ def test_display_denial_applies_to_new_copied_human_reasons_and_recoverable_form
-    from test_review import form, request, running
+    from decisions_support import Api
@@ -320,8 +302,7 @@ def test_display_denial_applies_to_new_copied_human_reasons_and_recoverable_form
-    path = '/comparisons/' + original['comparison_id'] + '?shortlist_id=' + original['shortlist_id']
-    action = '/comparisons/' + original['comparison_id'] + '/shortlists'
-    with running(ReviewApp(store.db)) as url:
-        _, _, page = request(url, path=path)
-        fields = {**form(page, action), 'reason_' + cid: ['DENIED_COPY_SENTINEL'], 'action': ['draft']}
-        status, _, page = request(url, 'POST', action, fields)
-        assert status == 422 and 'DENIED_COPY_SENTINEL' not in page
-        assert form(page, action)['source_shortlist_id'] == [original['shortlist_id']]
+    status, page = Api(ReviewApp(store.db)).command('/shortlists/' + original['shortlist_id'] + '/curations',
+                                                    expected_head=original['version'],
+                                                    payload={'selections': [{'candidate_id': cid, 'reason': 'DENIED_COPY_SENTINEL',
+                                                                             'support_ids': [], 'acknowledged_unknowns': []}],
+                                                             'confirmed': True})
+    assert status == 400 and page['error']['reason'] == 'selection_reason_or_support_unavailable'
+    assert 'DENIED_COPY_SENTINEL' not in json.dumps(page)
```

## tests/test_campaign_regeneration.py (20 hunks)

```diff
@@ -94,0 +95 @@ def test_http_restart_journey_requires_action_preserves_history_and_rejects_forg
+    import json
@@ -96 +97,2 @@ def test_http_restart_journey_requires_action_preserves_history_and_rejects_forg
-    from test_review import form, request, running
+    from decisions_support import body, heads, served
+    from test_review import request
@@ -102 +104,2 @@ def test_http_restart_journey_requires_action_preserves_history_and_rejects_forg
-    action = '/inbox/' + event['event_id'] + '/regenerate'
+    offer = '/regeneration-offers/' + event['event_id']
+    action = offer + '/accept'
@@ -106,8 +109,8 @@ def test_http_restart_journey_requires_action_preserves_history_and_rejects_forg
-    with running(ReviewApp(app.tasks.db, HUMAN.actor_id, offline_route=app.tasks.route)) as url:
-        page = request(url, path='/inbox')[2]
-        assert action in page and completed['publication_ids'][0] in page
-        page = request(url, path=action)[2]
-        assert 'Regenerate and save successor' in page and 'Deterministic and unranked' in page
-        fields = form(page, action)
-        assert fields['brief_id'] == [revised['brief_id']]
-        assert fields['expected_brief_version'] == ['2'] and fields['expected_shortlist_version'] == ['1']
+    with served(ReviewApp(app.tasks.db, HUMAN.actor_id, offline_route=app.tasks.route)) as client:
+        page = request(client.url, path='/inbox')[2]
+        assert '/?view=offer&amp;offer=' + event['event_id'] in page and completed['publication_ids'][0] in page
+        _, page = client.get(offer)
+        assert 'accept_regeneration' in page['allowed_actions'] and page['data']['method'] == 'deterministic'
+        assert page['data']['campaign']['brief_id'] == revised['brief_id']
+        assert page['data']['campaign']['brief_version'] == 2 and page['data']['campaign']['shortlist_version'] == 1
+        fields = body(target=revised['brief_id'], expected_head=heads(2, 1), payload={'interpretation_id': None})
@@ -116,19 +119,17 @@ def test_http_restart_journey_requires_action_preserves_history_and_rejects_forg
-            status, _, error = request(url, 'POST', action, {**fields, forged: ['forged-authority']})
-            assert status == 422 and 'invalid_form' in error and 'forged-authority' not in error
-        assert request(url, 'POST', action, fields, headers={'Origin': 'http://evil.invalid'})[0] == 403
-        assert request(url, 'POST', action, fields, headers={'Host': 'evil.invalid'})[0] == 403
-        assert request(url, 'POST', action, {**fields, 'csrf': ['bad']})[0] == 422
-        status, headers, page = request(url, 'POST', action, fields)
-        assert status == 303, page
-        saved_path = headers['Location']
-        assert saved_path.startswith('/shortlists/')
-        assert request(url, 'POST', action, fields)[1]['Location'] == saved_path
-    with running(ReviewApp(app.tasks.db, HUMAN.actor_id)) as url:
-        assert request(url, path=saved_path)[0] == 200
-        assert request(url, path='/shortlists/' + original['shortlist_id'])[0] == 200
-        history = request(url, path='/campaigns/' + campaign['campaign_id'])[2]
-        assert saved_path in history and '/shortlists/' + original['shortlist_id'] in history
-        page = request(url, path=action)[2]
-        assert HUMAN.actor_id in page and saved_path in page
-        fields['csrf'] = [form(page, action)['csrf'][0]]
-        assert request(url, 'POST', action, fields)[1]['Location'] == saved_path
+            status, error = client.post(action, {**fields, 'payload': {**fields['payload'], forged: 'forged-authority'}})
+            assert status == 400 and error['error']['code'] == 'invalid_request' and 'forged-authority' not in json.dumps(error)
+        assert client.post(action, fields, headers={'Origin': 'http://evil.invalid'})[0] == 403
+        assert client.post(action, fields, headers={'Host': 'evil.invalid'})[0] == 403
+        assert client.post(action, fields, csrf=False, headers={'X-CSRF-Token': 'bad'})[0] == 403
+        status, page = client.post(action, fields)
+        assert status == 200, page
+        saved_path = '/shortlists/' + page['receipt']['successor_shortlist_id']
+        assert client.post(action, fields)[1]['receipt']['successor_shortlist_id'] == saved_path.split('/')[-1]
+    with served(ReviewApp(app.tasks.db, HUMAN.actor_id)) as client:
+        assert client.get(saved_path)[0] == 200
+        assert client.get('/shortlists/' + original['shortlist_id'])[0] == 200
+        history = client.get('/campaigns/' + campaign['campaign_id'] + '/shortlists')[1]['data']['shortlists']
+        assert {saved_path.split('/')[-1], original['shortlist_id']} <= {s['shortlist_id'] for s in history}
+        page = client.get(offer)[1]['data']
+        assert page['actions'][0]['initiator']['actor_id'] == HUMAN.actor_id and page['successor_shortlist_id'] == saved_path.split('/')[-1]
+        assert client.post(action, fields)[1]['receipt']['successor_shortlist_id'] == saved_path.split('/')[-1]
@@ -212 +213 @@ def test_stale_http_action_preserves_retry_context_and_recovers_with_new_current
-    from test_review import form, request, running
+    from decisions_support import Api, body, heads
@@ -215,22 +216,24 @@ def test_stale_http_action_preserves_retry_context_and_recovers_with_new_current
-    action = '/inbox/' + event['event_id'] + '/regenerate'
-    with running(ReviewApp(app.tasks.db, HUMAN.actor_id, offline_route=app.tasks.route)) as url:
-        fields = form(request(url, path=action)[2], action)
-        if changed == 'brief':
-            app.campaigns.revise_brief(campaign['campaign_id'], replace(BRIEF, objective='New campaign context'), HUMAN,
-                                      expected_version=1, request_id='changed')
-        else:
-            app.campaigns.recommend(campaign['campaign_id'], campaign['brief_id'], AUTOMATION,
-                expected_brief_version=1, expected_shortlist_version=1, request_id='another-save')
-        status, _, page = request(url, 'POST', action, fields)
-        assert status == 409 and changed + '_version_conflict' in page
-        preserved = form(page, action)
-        for key in ('request_id', 'brief_id', 'expected_brief_version', 'expected_shortlist_version'):
-            assert preserved[key] == fields[key]
-        assert 'Reload current context for a new request' in page
-        fresh = form(request(url, path=action)[2], action)
-        assert fresh['request_id'] != fields['request_id']
-        status, headers, page = request(url, 'POST', action, fresh)
-        assert status == 303, page
-        saved = app.campaigns.read_shortlist(headers['Location'].split('/')[-1], HUMAN)
-        assert saved['version'] == (2 if changed == 'brief' else 3)
-        assert saved['execution_profile']['brief_version'] == (2 if changed == 'brief' else 1)
+    offer = '/regeneration-offers/' + event['event_id']
+    client = Api(ReviewApp(app.tasks.db, HUMAN.actor_id, offline_route=app.tasks.route))
+
+    def current_body():
+        context = client.get(offer)[1]['data']['campaign']
+        return body(target=context['brief_id'], expected_head=heads(context['brief_version'], context['shortlist_version']),
+                    payload={'interpretation_id': None})
+    fields = current_body()
+    if changed == 'brief':
+        app.campaigns.revise_brief(campaign['campaign_id'], replace(BRIEF, objective='New campaign context'), HUMAN,
+                                  expected_version=1, request_id='changed')
+    else:
+        app.campaigns.recommend(campaign['campaign_id'], campaign['brief_id'], AUTOMATION,
+            expected_brief_version=1, expected_shortlist_version=1, request_id='another-save')
+    status, page = client.post(offer + '/accept', fields)
+    assert status == 409 and page['error']['reason'] == changed + '_version_conflict'
+    assert page['error']['expected_head'] == 1 and page['error']['current_head'] == 2
+    fresh = current_body()
+    assert fresh['request_id'] != fields['request_id']
+    status, page = client.post(offer + '/accept', fresh)
+    assert status == 200, page
+    saved = app.campaigns.read_shortlist(page['receipt']['successor_shortlist_id'], HUMAN)
+    assert saved['version'] == (2 if changed == 'brief' else 3)
+    assert saved['execution_profile']['brief_version'] == (2 if changed == 'brief' else 1)
@@ -240,0 +244 @@ def test_unavailable_publication_withholds_offer_and_source_wording_on_action_an
+    import json
@@ -243 +247,2 @@ def test_unavailable_publication_withholds_offer_and_source_wording_on_action_an
-    from test_review import form, request, running
+    from decisions_support import body, heads, served
+    from test_review import request
@@ -246 +251 @@ def test_unavailable_publication_withholds_offer_and_source_wording_on_action_an
-    action = '/inbox/' + event['event_id'] + '/regenerate'
+    offer = '/regeneration-offers/' + event['event_id']
@@ -248,5 +253,3 @@ def test_unavailable_publication_withholds_offer_and_source_wording_on_action_an
-    with running(ReviewApp(app.tasks.db, HUMAN.actor_id)) as url:
-        if policy == 'withdrawn':
-            fields = form(request(url, path=action)[2], action)
-        else:
-            fields = form(request(url, path='/campaigns/' + campaign['campaign_id'])[2], '/campaigns/' + campaign['campaign_id'] + '/recommendations')
+    with served(ReviewApp(app.tasks.db, HUMAN.actor_id)) as client:
+        url = client.url
+        fields = body(target=campaign['brief_id'], expected_head=heads(1, 1), payload={'interpretation_id': None})
@@ -256 +259 @@ def test_unavailable_publication_withholds_offer_and_source_wording_on_action_an
-        for path in ('/inbox', '/inbox/' + event['event_id'], action):
+        for path in ('/inbox', '/inbox/' + event['event_id']):
@@ -262,2 +265,7 @@ def test_unavailable_publication_withholds_offer_and_source_wording_on_action_an
-        status, _, page = request(url, 'POST', action, fields)
-        assert status == 422 and 'campaign_regeneration_unavailable' in page
+        status, page = client.get(offer)
+        assert status == 200 and 'accept_regeneration' not in page['allowed_actions']
+        page = json.dumps(page)
+        assert 'source-only-regeneration-secret' not in page and 'creator-1' not in page and 'synthetic://' not in page
+        status, page = client.post(offer + '/accept', fields)
+        assert status == 409 and page['error']['reason'] == 'campaign_regeneration_unavailable'
+        page = json.dumps(page)
@@ -265 +272,0 @@ def test_unavailable_publication_withholds_offer_and_source_wording_on_action_an
-        assert form(page, action)['request_id'] == fields['request_id']
@@ -374 +381 @@ def test_http_recovers_exact_interrupted_action_after_restart_without_appending_
-    from test_review import Forms, form, request, running
+    from decisions_support import Api, body, heads
@@ -377 +384 @@ def test_http_recovers_exact_interrupted_action_after_restart_without_appending_
-    action = '/inbox/' + event['event_id'] + '/regenerate'
+    action = '/regeneration-offers/' + event['event_id'] + '/accept'
@@ -381,3 +388,3 @@ def test_http_recovers_exact_interrupted_action_after_restart_without_appending_
-    with running(ReviewApp(app.tasks.db, HUMAN.actor_id, offline_route=app.tasks.route)) as url:
-        fields = form(request(url, path=action)[2], action)
-        assert request(url, 'POST', action, fields)[0] == 503
+    fields = body(target=campaign['brief_id'], expected_head=heads(1, 1), payload={'interpretation_id': None})
+    status, page = Api(ReviewApp(app.tasks.db, HUMAN.actor_id, offline_route=app.tasks.route)).post(action, fields)
+    assert status == 503 and page['error']['code'] == 'unavailable'
@@ -387,10 +394,7 @@ def test_http_recovers_exact_interrupted_action_after_restart_without_appending_
-    with running(ReviewApp(app.tasks.db, HUMAN.actor_id)) as url:
-        page = request(url, path=action)[2]
-        assert 'Reopen exact request' in page
-        recovered = next(fields_for_action for target, fields_for_action in Forms(page).forms
-                         if target == action and fields_for_action['request_id'] == fields['request_id'])
-        assert recovered['request_id'] == fields['request_id']
-        assert recovered['expected_shortlist_version'] == ['1']
-        status, headers, page = request(url, 'POST', action, recovered)
-        assert status == 303, page
-        assert request(url, path=headers['Location'])[0] == 200
+    client = Api(ReviewApp(app.tasks.db, HUMAN.actor_id))
+    status, page = client.get('/regenerations/' + fields['request_id'])
+    assert status == 200 and page['data']['outcome'] is None
+    assert page['data']['request_id'] == fields['request_id']
+    status, page = client.post(action, fields)
+    assert status == 200, page
+    assert client.get('/shortlists/' + page['receipt']['successor_shortlist_id'])[0] == 200
@@ -405 +409 @@ def test_offer_shows_current_human_needs_and_generated_profile_provenance_before
-    from test_review import request, running
+    from decisions_support import Api
@@ -413,6 +417,7 @@ def test_offer_shows_current_human_needs_and_generated_profile_provenance_before
-    with running(ReviewApp(app.tasks.db, HUMAN.actor_id)) as url:
-        page = request(url, path='/inbox/' + event['event_id'] + '/regenerate')[2]
-        assert 'Original marketer input' in page and 'Saved executable profile' in page
-        assert '&lt;script&gt;needs&lt;/script&gt;' in page and '<script>needs</script>' not in page
-        assert interpretation['interpretation_id'] in page and 'Exclude PR' in page and 'Prefer skincare' in page
-        assert 'synthetic-model-revision-v1' in page and 'campaign-criteria-responses-v1' in page
+    client = Api(ReviewApp(app.tasks.db, HUMAN.actor_id))
+    offer = client.get('/regeneration-offers/' + event['event_id'])[1]['data']['campaign']
+    brief = client.get('/briefs/' + offer['brief_id'])[1]['data']
+    assert brief['document']['original_input'] == 'Exclude PR <script>needs</script>' and brief['executable_profile']['criteria']
+    assert interpretation['interpretation_id'] in [i['interpretation_id'] for i in offer['interpretations']]
+    generated = client.get('/interpretations/' + interpretation['interpretation_id'])[1]['data']['generated_criteria']
+    assert {c['label'] for c in generated} == {'Exclude PR', 'Prefer skincare'}
```

## tests/test_operator_commands.py (4 hunks)

```diff
@@ -365,0 +366,2 @@ def test_command_created_model_controls_enable_shipped_three_journeys(stack, tmp
+    from decisions_support import body as api_body, heads
+    from test_client_foundation import exchange
@@ -391,3 +393,2 @@ def test_command_created_model_controls_enable_shipped_three_journeys(stack, tmp
-        base = '/campaigns/' + campaign['campaign_id']
-        status, _, page = request(url, path=base)
-        assert status == 200, page
+        csrf = {'X-CSRF-Token': json.loads(exchange(url)[2])['data']['csrf_token']}
+        base = '/api/v1/campaigns/' + campaign['campaign_id']
@@ -395,2 +396,2 @@ def test_command_created_model_controls_enable_shipped_three_journeys(stack, tmp
-        assert request(url, 'POST', interpretation_action, form(page, interpretation_action))[0] == 303
-        _, _, page = request(url, path=base)
+        status, _, page = exchange(url, 'POST', interpretation_action, api_body(target=campaign['brief_id'], expected_head=1), headers=csrf)
+        assert status == 200, page
@@ -400,6 +401,6 @@ def test_command_created_model_controls_enable_shipped_three_journeys(stack, tmp
-        action = base + '/ranked-recommendations'
-        fields = form(page, action)
-        fields['interpretation_id'] = [interpretation['interpretation_id']]
-        status, headers, page = request(url, 'POST', action, fields)
-        assert status == 303, page
-        saved = store.read_shortlist(headers['Location'].rsplit('/', 1)[1], HUMAN)
+        action = base + '/recommendations'
+        fields = api_body(target=campaign['brief_id'], expected_head=heads(1, 0),
+                          payload={'method': 'ranked', 'interpretation_id': interpretation['interpretation_id']})
+        status, headers, page = exchange(url, 'POST', action, fields, headers=csrf)
+        assert status == 200, page
+        saved = store.read_shortlist(json.loads(page)['receipt']['shortlist_id'], HUMAN)
```

## tests/test_pilot_configuration.py (8 hunks)

```diff
@@ -130,0 +131,2 @@ def test_shipped_file_server_runs_three_simulated_journeys_with_exact_support(st
+    from decisions_support import body as api_body, heads
+    from test_client_foundation import exchange
@@ -142,3 +144,2 @@ def test_shipped_file_server_runs_three_simulated_journeys_with_exact_support(st
-        base = '/campaigns/' + campaign['campaign_id']
-        status, _, page = request(url, path=base)
-        assert status == 200, page
+        csrf = {'X-CSRF-Token': json.loads(exchange(url)[2])['data']['csrf_token']}
+        base = '/api/v1/campaigns/' + campaign['campaign_id']
@@ -146,2 +147,2 @@ def test_shipped_file_server_runs_three_simulated_journeys_with_exact_support(st
-        assert request(url, 'POST', interpretation_action, form(page, interpretation_action))[0] == 303
-        _, _, page = request(url, path=base)
+        status, _, page = exchange(url, 'POST', interpretation_action, api_body(target=campaign['brief_id'], expected_head=1), headers=csrf)
+        assert status == 200, page
@@ -151,6 +152,6 @@ def test_shipped_file_server_runs_three_simulated_journeys_with_exact_support(st
-        action = base + '/ranked-recommendations'
-        fields = form(page, action)
-        fields['interpretation_id'] = [interpretation['interpretation_id']]
-        status, headers, page = request(url, 'POST', action, fields)
-        assert status == 303, page
-        saved = store.read_shortlist(headers['Location'].rsplit('/', 1)[1], HUMAN)
+        action = base + '/recommendations'
+        fields = api_body(target=campaign['brief_id'], expected_head=heads(1, 0),
+                          payload={'method': 'ranked', 'interpretation_id': interpretation['interpretation_id']})
+        status, headers, page = exchange(url, 'POST', action, fields, headers=csrf)
+        assert status == 200, page
+        saved = store.read_shortlist(json.loads(page)['receipt']['shortlist_id'], HUMAN)
@@ -318,0 +320 @@ def test_catalog_default_change_preserves_older_brief_and_new_form_defaults(stac
+    from decisions_support import Api
@@ -334 +336 @@ def test_catalog_default_change_preserves_older_brief_and_new_form_defaults(stac
-        assert 'new-default-catalog' in request(url, path='/campaigns/new')[2]
+        assert form(request(url, path='/investigations/new')[2], '/investigations/new')['catalog_id'] == ['new-default-catalog']
@@ -336 +337,0 @@ def test_catalog_default_change_preserves_older_brief_and_new_form_defaults(stac
-        _, _, page = request(url, path=base)
@@ -338 +339 @@ def test_catalog_default_change_preserves_older_brief_and_new_form_defaults(stac
-        assert request(url, 'POST', action, form(page, action))[0] == 303
+        assert Api(composed.app).command(action, target=campaign['brief_id'], expected_head=1)[0] == 200
```

## tests/test_monitoring_planning.py (2 hunks)

```diff
@@ -307,3 +307,4 @@ def test_independent_investigation_and_campaign_planning_http_paths(monitoring):
-        campaign_path, comparison_path = prepare((app, url))
-        choices, _ = chosen_form((app, url), comparison_path)
-        assert request(url, "POST", comparison_path + "/shortlists", choices)[0] == 303
+        campaign_path, comparison_id = prepare((app, url))
+        _, chosen = chosen_form((app, url), comparison_id)
+        assert app.campaigns.save_shortlist(comparison_id, (chosen,), app.actor, confirmed=True, expected_version=0,
+                                            request_id=str(uuid.uuid4()))["status"] == "confirmed"
@@ -327,3 +328,4 @@ def test_note_error_page_does_not_echo_withdrawn_source_text(monitoring):
-        campaign_path, comparison_path = prepare((app, url))
-        choices, _ = chosen_form((app, url), comparison_path)
-        assert request(url, "POST", comparison_path + "/shortlists", choices)[0] == 303
+        campaign_path, comparison_id = prepare((app, url))
+        _, chosen = chosen_form((app, url), comparison_id)
+        assert app.campaigns.save_shortlist(comparison_id, (chosen,), app.actor, confirmed=True, expected_version=0,
+                                            request_id=str(uuid.uuid4()))["status"] == "confirmed"
```

## tests/test_workspace_http.py (4 hunks)

```diff
@@ -170 +170 @@ def test_home_is_the_new_index_and_legacy_routes_stay(served):
-    assert status == 200 and 'data-workspace-index' in html and 'Create a brief' in html and 'href="/campaigns/new"' in html
+    assert status == 200 and 'data-workspace-index' in html and 'Create a brief' in html and 'href="/?view=new-brief"' in html
@@ -173 +173,2 @@ def test_home_is_the_new_index_and_legacy_routes_stay(served):
-        assert request(url, path=path)[0] == 200
+        assert request(url, path=path)[0] == 404
+    assert request(url, path=f"/campaigns/{created['campaign_id']}/dataset-comparison")[0] == 200
@@ -240 +241 @@ def test_root_index_is_not_marked_english(served):
-    _, url, _, _, _ = served
+    _, url, _, created, _ = served
@@ -246 +247 @@ def test_root_index_is_not_marked_english(served):
-    status, _, legacy = request(url, path='/campaigns/new')
+    status, _, legacy = request(url, path=f"/campaigns/{created['campaign_id']}/dataset-comparison")
```

## tests/client/workspace.test.mjs (3 hunks)

```diff
@@ -113 +113 @@ test('detail: actions, candidates entry point, URL push, Back and not-found stat
-  assert.ok(links.includes(`/campaigns/${A}/edit`) && links.includes(`/campaigns/${A}/planning`));
+  assert.ok(links.includes(`/?view=edit-brief&campaign=${A}`) && links.includes(`/campaigns/${A}/planning`));
@@ -359 +359 @@ test('unknown availability shows the unavailable state', async () => {
-test('detail links to the campaign page that holds the comparison and recommendation actions', async () => {
+test('detail links to no retired campaign page', async () => {
@@ -362,3 +362,3 @@ test('detail links to the campaign page that holds the comparison and recommenda
-  const link = s.document.querySelector('[data-workspace-detail]').querySelectorAll('a').find(a => a.getAttribute('href') === `/campaigns/${A}`);
-  assert.ok(link, 'detail has a link to /campaigns/<id>');
-  assert.equal(link.textContent, catalogs.en['campaigns.openPage']);
+  const links = s.document.querySelector('[data-workspace-detail]').querySelectorAll('a').map(a => a.getAttribute('href'));
+  assert.ok(links.length > 0);
+  assert.ok(!links.includes(`/campaigns/${A}`) && !links.includes(`/campaigns/${A}/edit`));
```

## tests/client/http-integration.mjs (4 hunks)

```diff
@@ -20 +20 @@ try {
-  const response = await fetch(`${origin}/campaigns/new`), html = await response.text();
+  const response = await fetch(`${origin}/knowledge/questions`), html = await response.text();
@@ -25 +25 @@ try {
-  const original = controls.find(element => element.name === 'original_input');
+  const original = controls.find(element => element.name === 'question');
@@ -27 +27 @@ try {
-  const market = controls.find(element => element.name === 'target_market'); assert.ok(market); market.value = 'JP';
+  const market = controls.find(element => element.name === 'text'); assert.ok(market); market.value = 'JP';
@@ -37 +37 @@ try {
-  const shell = await startShell(root, {api, events, pathname: '/campaigns/new'}); assert.equal(shell.available, true);
+  const shell = await startShell(root, {api, events, pathname: '/knowledge/questions'}); assert.equal(shell.available, true);
```

## tests/test_completion_inbox.py (0 hunks)

No edit.


## Later edit: commit 4bea4d1 (lead)

The lead restored the owner-value assertions that 27b46d7 dropped (interpretation model and method revision, capability unavailable). They are owner reads now, because no S12 route carries these values. Generated from `git diff -U0 f387ad8 4bea4d1 -- tests/`.

```diff
--- a/tests/test_campaign_regeneration.py
+++ b/tests/test_campaign_regeneration.py
@@ -2,0 +3,2 @@
+import json
+
@@ -423,0 +426,2 @@ def test_offer_shows_current_human_needs_and_generated_profile_provenance_before
+    stored = json.dumps(app.campaigns.read_interpretation(interpretation['interpretation_id'], HUMAN)['configuration'])
+    assert 'synthetic-model-revision-v1' in stored and 'campaign-criteria-responses-v1' in stored
--- a/tests/test_criteria_interpretation.py
+++ b/tests/test_criteria_interpretation.py
@@ -339,0 +340 @@ def test_browser_inspects_generated_profile_before_explicit_comparison_and_block
+        assert 'synthetic-responses-model-v1' in json.dumps(interpretation['configuration'])
@@ -356,0 +358,2 @@ def test_browser_inspects_generated_profile_before_explicit_comparison_and_block
+    assert 'synthetic-responses-model-v1' in json.dumps(store.read_interpretation(interpretation['interpretation_id'], HUMAN)['configuration'])
+    assert restarted.app.campaigns.interpretation_capability(HUMAN)['reason'] == 'model_route_unavailable'
```

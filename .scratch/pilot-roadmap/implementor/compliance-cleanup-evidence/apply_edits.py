"""Apply owner decisions C1-C14 (2026-12-02) to implementation-roadmap/source/plan_source.json.

Run from the repository root on the unedited source. Each replacement must match
exactly once, so a second run or a drifted source fails before it writes.
"""

import json
from pathlib import Path

PATH = Path("implementation-roadmap/source/plan_source.json")
SOURCE = json.loads(PATH.read_text())
SPECS = SOURCE["specs"]


def rep(slug, field, old, new):
    value = SPECS[slug][field]
    assert value.count(old) == 1, (slug, field, old)
    SPECS[slug][field] = value.replace(old, new)


def rep_rationale(slug, dependency, old, new):
    value = SPECS[slug]["rationale"][dependency]
    assert value.count(old) == 1, (slug, dependency, old)
    SPECS[slug]["rationale"][dependency] = value.replace(old, new)


def rep_check(slug, number, old, new):
    value = SPECS[slug]["checks"][number - 1]
    assert value.count(old) == 1, (slug, number, old)
    SPECS[slug]["checks"][number - 1] = value.replace(old, new)


def add_check(slug, expected_number, text):
    assert len(SPECS[slug]["checks"]) + 1 == expected_number, (slug, len(SPECS[slug]["checks"]))
    SPECS[slug]["checks"].append(text)


def add_dependency(slug, dependency, reason):
    assert dependency not in SPECS[slug]["dependencies"], (slug, dependency)
    SPECS[slug]["dependencies"].append(dependency)
    SPECS[slug]["rationale"][dependency] = reason


def add_evidence(slug, path):
    assert path not in SPECS[slug]["evidence"], (slug, path)
    SPECS[slug]["evidence"].append(path)


RESULT_RULE = ("Each consequential result of this spec states the ten items of the result rule in "
               "[the shared contract](../architecture-target.md#shared-contract) (POPOSAL.md:89-99).")
SPEND_RULE = " Every chargeable call (model, embedding or source) uses the shared monetary admission (FR.md:51, POPOSAL.md:166)."
KEYWORD_BOUND = ("The installed live keyword route returns at most one post for each task "
                 "(docs/source-integrations.md).")

# C1. S14 agent tools.
rep("exact-approval-tools", "outcome", "Agents can inspect and propose through the same contracts.",
    "Agents can inspect through the same contracts. An agent can propose only a scope that the human requester supplies.")
rep("exact-approval-tools", "interface",
    "call public owners with server-issued context. ",
    "call public owners with server-issued context. enrichment.propose accepts only a scope that the original human "
    "requester supplies (exact query, subjects and publication window, ADR 0018). An agent cannot draft an executable "
    "scope. This rule stays until the owner answers W01. ")
rep("exact-approval-tools", "interface",
    "campaign.recommend wraps the installed CampaignStore.recommend/CampaignRecommendations.regenerate operations, so this spec does not wait for the C1 UI.",
    "campaign.recommend wraps only the installed CampaignStore.recommend operation, so this spec does not wait for the C1 UI. "
    "campaign.recommend does not call CampaignRecommendations.regenerate. Only a human action regenerates a shortlist (FR.md:14).")
add_check("exact-approval-tools", 5,
    "Call each tool directly through the tool adapter (FR.md:49, POPOSAL.md:57): enrichment.submit with an unapproved or "
    "changed-digest proposal, a proposal.approve call, enrichment.propose with an agent-drafted scope, a campaign.recommend "
    "request to regenerate, and payloads with actor, origin or role fields. The server refuses each one, and no approval, "
    "task or successor shortlist is created.")

# C2. Regeneration offer.
rep("campaign-decisions", "interface",
    "Return saved shortlist before task-owned discovery disposition, preserving an interrupted admission link.",
    "Return saved shortlist before task-owned discovery disposition, preserving an interrupted admission link. This spec owns "
    "the regeneration offer: the completion event of a coverage discovery task, the offer to the user and the route that "
    "regenerates after the user accepts the offer. The offer never changes the saved shortlist (FR.md:14, POPOSAL.md:49).")
rep("campaign-decisions", "integration",
    "Tools may request a recommendation under configured automation authority; they cannot confirm human review.",
    "Tools may request a recommendation under configured automation authority; they cannot confirm human review. "
    "{{task-events-lineage}} and {{inbox-email}} only show the regeneration offer. " + RESULT_RULE)
add_check("campaign-decisions", 7,
    "Complete a coverage discovery task. Observe one completion event and one regeneration offer, and an unchanged saved "
    "shortlist. Accept the offer through its route and observe one successor; a repeated accept reopens the same successor.")
rep("task-events-lineage", "integration",
    "Cross-links go to governed evidence, cost operations and completion.",
    "Cross-links go to governed evidence, cost operations and completion. T1 only shows the {{campaign-decisions}} "
    "regeneration offer; {{campaign-decisions}} owns the offer and its route.")
rep("inbox-email", "integration",
    "Inbox shows historical outcome, current publication availability, attention and channel status separately.",
    "Inbox shows historical outcome, current publication availability, attention and channel status separately. The inbox "
    "only shows the {{campaign-decisions}} regeneration offer of a completion; {{campaign-decisions}} owns the offer and the "
    "route that regenerates.")

# C3. W02 enablement.
rep("monitoring-workspace", "scope",
    "Investigation and promotion are {{alert-investigation-promotion}}.",
    "Investigation and promotion are {{alert-investigation-promotion}}. This spec owns the product change that selects the "
    "live-page method versions in the review application and the local runtime when the owner accepts W02. Until then, "
    "the default stays version 1.")
add_check("monitoring-workspace", 4,
    "Without a recorded W02 acceptance, every product composition builds method version 1. With a recorded acceptance, "
    "the enablement change selects the live-page versions, and existing assessments keep their pinned version.")

# C4. U1 stays not granted.
rep("live-feasibility-probes", "scope",
    "the bounded discovery corpus for {{early-marketer-checkpoint}}: up to 10 keywords and a few hundred posts",
    "the bounded discovery corpus for {{early-marketer-checkpoint}}: up to 10 keywords. " + KEYWORD_BOUND +
    " The probe records the count of posts that the verified route returns")
rep("live-feasibility-probes", "config",
    "If not granted, the build continues on fixtures and premise-dependent specs stay provisional.",
    "If not granted, the build continues on fixtures and premise-dependent specs stay provisional. U1 is not granted, so this spec stays queued.")
rep("early-marketer-checkpoint", "scope",
    "the operator runs the bounded live keyword-discovery corpus through the installed live task path with automated interpretation.",
    "the operator runs the bounded live keyword-discovery corpus through the installed live task path with automated interpretation. "
    + KEYWORD_BOUND + " The corpus size is the count that the {{live-feasibility-probes}} keyword row records.")
rep("early-marketer-checkpoint", "config", "the bounded discovery corpus authorized under U1.",
    "the bounded discovery corpus authorized under U1. U1 is not granted, so this spec stays queued.")
rep("provider-readiness", "scope", "No prices or readiness are inferred from test fixtures.",
    "No prices or readiness are inferred from test fixtures. " + KEYWORD_BOUND +
    " The row records the count of posts that the verified route returns.")
SOURCE["user_decisions"][0]["decision"] = SOURCE["user_decisions"][0]["decision"].replace(
    "(up to 10 keywords, a few hundred posts)",
    "(up to 10 keywords; the installed live keyword route returns at most one post for each task, so the probe records the count that the verified route returns)")
assert "few hundred" not in json.dumps(SOURCE)

# C5. Shared inspector selection kinds.
INSPECTOR = "S10 built the shared inspector for campaign candidates only. This spec adds and owns the {kind} selection kind{s}."
rep("task-events-lineage", "scope", "No operational action on GET and no global atomic pipeline claim.",
    "No operational action on GET and no global atomic pipeline claim. " + INSPECTOR.format(kind="task-lineage", s=""))
rep("exact-approval-tools", "scope", "No general autonomous acquisition agent.",
    "No general autonomous acquisition agent. " + INSPECTOR.format(kind="scope-review", s=""))
rep("conversations", "scope", "Fluent synthesis and inferred executable scope await later specs.",
    "Fluent synthesis and inferred executable scope await later specs. " + INSPECTOR.format(kind="conversation-turn", s=""))
rep("interactive-graph", "scope", "Simplified r2 mockup is not the production acceptance bar.",
    "Simplified r2 mockup is not the production acceptance bar. " + INSPECTOR.format(kind="graph entity and graph edge", s="s"))
rep("monitoring-workspace", "scope", "Start with installed volume and provisional controversy;",
    INSPECTOR.format(kind="monitoring window and alert", s="s") + " Start with installed volume and provisional controversy;")
rep("alert-investigation-promotion", "scope", "Rich contextual prose stays later work.",
    "Rich contextual prose stays later work. This spec uses the {{monitoring-workspace}} monitoring window and alert "
    "selection kinds of the shared inspector and owns each change to them that investigation and promotion need.")
rep("inbox-email", "scope", "Email is required for the first pilot.",
    "Email is required for the first pilot. " + INSPECTOR.format(kind="task and alert link", s=""))

# C6. S26 forms select only file-defined scopes.
rep_rationale("spending-operations", "operator-commands", "Forms reuse the operator command layer for scope, route and ceiling instead of a second path.",
    "Forms reuse the operator command layer to select a scope that the trusted file defines, instead of a second path.")
rep("spending-operations", "outcome",
    "can reconcile or recover an exact operation without reissuing acquisition.",
    "selects a scope that the trusted file defines. S1 shows the reconciliation and meter recovery that trusted operations record, without reissuing acquisition.")
rep("spending-operations", "scope",
    "Add protected operator forms for scope/route/ceiling configuration, pause, final reconciliation and meter health recovery.",
    "Add protected operator forms that only choose among scopes that the trusted configuration file defines. Rates, usage "
    "records, final reconciliation and meter recovery stay trusted Python operations (docs/costs.md). No browser form "
    "configures a rate, asserts a measurement or grants spending authority. S1 shows reconciliation and recovery state and "
    "names the trusted operation.")
rep("spending-operations", "interface",
    "Use UsageAccounting.configure_scope/configure_route/configure_ceiling/allowance/list/read/reconcile_usage/recover_meter through an explicit configured human operator context. Commands require immutable scope identity, exact currency/period, expected configuration version where mutable, request ID, targeted portions and attributable evidence. Add public revision guards/receipts where current trusted Python operations lack adapter-safe retry semantics.",
    "Reads use UsageAccounting.allowance/list/read. The scope form selects one named definition of the trusted file through "
    "an explicit configured human operator context and a request ID. It sends no rate, amount or measurement. "
    "UsageAccounting.reconcile_usage and recover_meter stay trusted Python operations; S1 reads their receipts and "
    "failure and liability evidence.")
rep("spending-operations", "interface",
    "The configure forms call the {{operator-commands}} command layer; reconciliation and meter recovery stay here, with the receipts this spec already owns.",
    "The scope form calls the {{operator-commands}} configure-cost-scope path. " + RESULT_RULE)
rep_check("spending-operations", 2, "reconcile exact final portions and observe health still blocked",
    "reconcile exact final portions through the trusted operation and observe in S1 that health stays blocked")
rep_check("spending-operations", 3, "Repeat/conflict final evidence through HTTP; observe once-only settlement and no task/source reissue.",
    "Repeat and conflict final evidence through the trusted reconciliation operation; observe once-only settlement in S1 and "
    "no task or source reissue. No HTTP route sets a rate, records usage, reconciles or recovers a meter.")
rep_check("spending-operations", 4, "Reject wrong operator, foreign scope and forged measurement provenance.",
    "Reject wrong operator, foreign scope, a scope that the trusted file does not define and forged measurement provenance.")

# C7. Task-built knowledge runs.
rep("progressive-acquisition", "scope", "A new supplementary route is {{supplementary-detail-route}}.",
    "A new supplementary route is {{supplementary-detail-route}}. This spec also owns the reconciliation of task-built "
    "knowledge runs (dataset_id NULL) after a source is withdrawn or expires (POPOSAL.md:164). The installed reconcile-knowledge "
    "operation and the {{local-runtime}} maintenance component do not reach these runs (docs/tasks.md).")
add_check("progressive-acquisition", 5,
    "Withdraw and expire the source of a task-built knowledge run (dataset_id NULL), run reconciliation and observe that its "
    "dependent copies are reconciled within the bound and that no withdrawn value is served.")
add_dependency("projection-governance", "progressive-acquisition",
    "Builds on the reconciliation of task-built knowledge runs (dataset_id NULL) that this earlier spec owns.")
rep("projection-governance", "scope", "Choose CDC/specialized governance tools only for demonstrated need.",
    "Choose CDC/specialized governance tools only for demonstrated need. This spec depends on the {{progressive-acquisition}} "
    "reconciliation of task-built knowledge runs (dataset_id NULL).")

# C8. Trend signals.
TREND = "Trend is deferred beyond the pilot. Decision S11-Q2 stands: trend stays unknown."
rep("discovery-operations-screen", "scope", "Retire the legacy /schedules form after parity.",
    "Retire the legacy /schedules form after parity. " + TREND + " The screen shows trend as unknown and never names trend as a priority input.")
rep("progressive-acquisition", "authority", "Value score is an estimate, not source truth or a guaranteed ROI.",
    "Value score is an estimate, not source truth or a guaranteed ROI. " + TREND + " No step selects by trend.")

# C9. S23 and S24 runtime and configuration.
SIGNOFF = ("This spec owns the extension of the {{local-runtime}} component list and of the {{pilot-configuration}} "
           "monitoring section that it needs. These extensions change protected files, so this spec needs owner sign-off at its close.")
add_dependency("engagement-anomalies", "local-runtime",
    "The runtime can run the engagement assessment; this spec extends the closed component list that S09 built.")
add_dependency("engagement-anomalies", "pilot-configuration",
    "Metric, age-tolerance and method thresholds extend the monitoring configuration section that S02 built.")
rep("engagement-anomalies", "integration", "Register idempotent runtime assessment after a complete supported window.",
    "The runtime can run the idempotent engagement assessment after a complete supported window. " + SIGNOFF)
add_dependency("semantic-shift", "local-runtime",
    "This spec owns each change to the closed runtime component list that S09 built; in the pilot the runtime starts no semantic assessment.")
add_dependency("semantic-shift", "pilot-configuration",
    "Semantic method settings extend the monitoring configuration section that S02 built.")
rep("semantic-shift", "integration", "Runtime registers exact-window/method assessment.",
    "Only a human operator starts a semantic (model) assessment in the pilot. The cost actor is that human operator "
    "(docs/monitoring.md). The pilot has no recurring automatic model spend. " + SIGNOFF)

# C10. Result rule and spending invariant.
for slug in ("objective-portfolios", "graph-reads", "interactive-graph", "progressive-acquisition",
             "supplementary-detail-route", "inbox-email"):
    SPECS[slug]["integration"] += " " + RESULT_RULE
for slug in ("evaluated-retrieval", "objective-portfolios", "outcomes-attribution", "causal-measurement"):
    SPECS[slug]["authority"] += SPEND_RULE
for slug in ("campaign-decisions", "graph-reads", "interactive-graph", "progressive-acquisition",
             "supplementary-detail-route", "inbox-email", "objective-portfolios"):
    assert slug not in SOURCE["assignments"]["PROP-15"], slug
    SOURCE["assignments"]["PROP-15"].append(slug)

# C11. S16 and S09.
rep("local-runtime", "integration",
    "health() exposes last tick, per-component health, next due and actual activation for {{discovery-operations-screen}}.",
    "health() exposes last tick, per-component health and next due for {{discovery-operations-screen}}.")
rep_rationale("discovery-operations-screen", "source-capabilities", "Route capability, readiness and selection basis come from the registry.",
    "Route capability, readiness, the activation facet and selection basis come from the registry read.")
rep("discovery-operations-screen", "scope",
    "plus runtime health (last tick, per-component health, next due, actual activation).",
    "plus runtime health (last tick, per-component health, next due). Actual activation comes from the "
    "{{source-capabilities}} activation facet and the runtime components[].enabled. The schedule screen shows the "
    "default of 50 unique eligible new posts for each day across the scheduled keywords (FR.md:45).")
add_check("discovery-operations-screen", 5,
    "An unconfigured workspace shows a daily allowance of 50 unique eligible new posts across the scheduled keywords as the "
    "initial configurable default, and activation reads match the activation facet and components[].enabled.")

# C13. Built specs: status line names where the built truth is.
def built(*records):
    return ("built. This file is the plan that the build started from. The build does not update it. "
            "Where the built behavior is different, these records are correct: " + ", ".join(records) + ".")

GATE = "[the {0} plan-gate decisions](../../.scratch/pilot-roadmap/answers/{0}-plan-gate.md)"
CONTRACT = "[the {0} owner contract](../../.scratch/pilot-roadmap/contracts/{0}-contract.md) and the ADRs that it cites"
def doc(name):
    return f"[docs/{name}](../../docs/{name})"

STATUS = {
    "stable-verification-clock": built(GATE.format("S01"), doc("development.md")),
    "pilot-configuration": built(GATE.format("S02"), doc("development.md")),
    "operator-commands": built(GATE.format("S03"), doc("user-guide.md"), doc("costs.md")),
    "client-foundation": built(GATE.format("S04"), doc("local-review.md"), doc("client-review-checklist.md")),
    "automated-interpretation": built(GATE.format("S06"), "[the S06 clarification](../../.scratch/pilot-roadmap/answers/S06-r1-clarification.md)",
                                      doc("knowledge.md"), doc("tasks.md")),
    "pilot-scale-retrieval": built(GATE.format("S07"), "[the S07 clarification](../../.scratch/pilot-roadmap/answers/S07-r2-clarification.md)",
                                   "[ADR 0024](../../docs/adr/0024-governed-literal-retrieval.md)", doc("knowledge.md")),
    "local-runtime": built(CONTRACT.format("S09"), doc("tasks.md"), doc("architecture.md"), doc("user-guide.md")),
    "workspace-and-evidence": built(CONTRACT.format("S10"), doc("local-review.md")) +
        " S10 built the shared inspector for campaign candidates only (decision S10-Q1).",
    "source-capabilities": built(CONTRACT.format("S11"), doc("tasks.md"), doc("source-integrations.md")),
    "monitoring-depth-and-timing": built(CONTRACT.format("S19"), doc("monitoring.md"),
        "[the W02 draft](../decisions/002-x-metric-measurement-time.md)") + " The live-page method versions are not enabled while W02 is open.",
}
for slug, text in STATUS.items():
    assert "status" not in SPECS[slug]
    SPECS[slug]["status"] = text

# C13. Trace rows of built tickets: the built installed foundation.
RUNTIME = "The optional smi-runtime run process (S09) "
SOURCE["built_foundations"] = {
    "FR-B08": "Installed bounded submission and explicit worker. " + RUNTIME + "executes admitted tasks continuously under one configured automation.",
    "FR-C01": "Partial target. Gated official polling software installed. " + RUNTIME + "polls activated topics continuously. S19 adds saturation and receipt-time projections. Live use stays unverified.",
    "FR-C02": "Partial target. Configured comparable-window sampled volume installed. S19 adds a live-page volume method version that is not enabled while W02 is open. Engagement method future.",
    "FR-C03": "Partial target. Provisional sample product-quality positions installed, with no baseline/change claim. S19 adds a live-page controversy method version that is not enabled while W02 is open. Sentiment/semantic shift future.",
    "FR-L01": "Installed bounded read-only one-task lineage, not a full orchestration console. S09 adds a source-free runtime health read (per-component state, last attempt, last success and next due).",
    "FR-P01": "Installed bounded schedule registrations/authority. " + RUNTIME + "advances due schedule ticks.",
    "FR-P03": "Installed bounded (S11): an optional operator selection policy orders the candidates of one pinned sample by recency bucket and engagement. Without the policy, source response order. The live route requests one record. Trend is deferred beyond the pilot. Decision S11-Q2 stands: trend stays unknown.",
    "FR-P04": "Partial target. Bounded discovery and one exact nickname supplementation. The S11 registry describes each installed route and its field capability. General planner future.",
    "FR-P09": "Installed bounded official-X transport; live use unverified. S19 adds saturation and receipt-time projections.",
    "OFR-C01": "Installed bounded configurations. " + RUNTIME + "polls continuously in the local pilot. Broader metrics future.",
    "OFR-P01": "Installed bounded task/session/worker/inbox and the optional local runtime (S09).",
    "OFR-E02": "Installed verification contracts. S01 restored a time-stable full-suite baseline.",
    "UD-01": "Accepted design direction. S04 installed the client shell, and S10 the campaign workspace and evidence inspector.",
    "UD-02": "Accepted implementation sequence. The local application is bounded. Work runs through explicit operations or the optional local runtime (S09).",
    "UD-03": "Accepted target. S04 installed the EN/KO client foundation, and S10 the campaign workspace in it. The other screens stay legacy forms until their UI specs replace them.",
    "PROP-23": "Partial target; modular installed adapters with live prerequisites. The S11 registry describes each installed route. Broader routes future.",
}
for key in SOURCE["built_foundations"]:
    assert key in SOURCE["assignments"], key

# C14. Other text fixes.
rep("supplementary-detail-route", "scope", "oEmbed is limited to identity and title.",
    "oEmbed stays reference-only: it supplies availability and no retained facts (docs/source-integrations.md).")
READINESS_VERIFY = "Verify supplementary metric capture-age support, broad/detail route field semantics and recurring activation in their real account context."
READINESS_EMAIL = "Validate email to an explicitly authorized recipient and actual local-link access. Activate a keyword/topic only with exact recorded authority after its prerequisites pass."
ROW_VERIFY = {
    "provider-readiness": "Verify recurring keyword activation in its real account context.",
    "monitoring-readiness": "Verify metric capture-age support and recurring topic activation in their real account context.",
    "detail-route-readiness": "Verify detail route field semantics in their real account context.",
    "email-readiness": "",
}
ROW_INTEGRATION = {
    "provider-readiness": "Activate a keyword schedule only with exact recorded authority after its prerequisites pass.",
    "monitoring-readiness": "Activate a topic only with exact recorded authority after its prerequisites pass.",
    "detail-route-readiness": "",
    "email-readiness": "Validate email to an explicitly authorized recipient and actual local-link access.",
}
for slug in ROW_VERIFY:
    rep(slug, "interface", " " + READINESS_VERIFY, (" " + ROW_VERIFY[slug]) if ROW_VERIFY[slug] else "")
    rep(slug, "integration", " " + READINESS_EMAIL, (" " + ROW_INTEGRATION[slug]) if ROW_INTEGRATION[slug] else "")
for slug in ("provider-readiness", "detail-route-readiness", "email-readiness"):
    rep(slug, "recovery", " Failed metric readiness blocks that live method, not the already built code or unrelated capabilities.", "")
rep("provider-readiness", "config", "provider/model and recipient/sender configuration", "provider/model configuration")
rep("hosted-actors-tenancy", "migration", "Audit all existing 85 physical tables plus later additions",
    "Audit all 90 physical tables (the count in docs/data-model.md and the schema files on 2026-12-02) plus later additions")
add_evidence("human-pilot-acceptance", "docs/client-review-checklist.md")
rep_check("human-pilot-acceptance", 1, "Record actual browser runs for r2 review scenarios not already passed",
    "Record actual browser runs for r2 review scenarios and docs/client-review-checklist.md cases not already passed")
add_check("human-pilot-acceptance", 5,
    "The marketer review follows docs/evaluation.md (same-corpus two-task procedure): the record holds prior exposure, task "
    "order, the manual answer before assistance, task times and inspected-post counts.")
add_evidence("interaction-checkpoint", "docs/client-review-checklist.md")
rep("interaction-checkpoint", "scope", "Also execute the {{campaign-decisions}} and {{conversations}} browser checklists in EN and KO;",
    "Also execute the shared cases and the S10 cases of docs/client-review-checklist.md, and the {{campaign-decisions}} and "
    "{{conversations}} browser checklists in EN and KO;")
rep("causal-measurement", "interface", "Experiment activation outside the internal system needs separate authorization.",
    "The product never activates an experiment. The marketer or the data owner runs any design outside the product (POPOSAL.md:7).")
rep_check("evaluated-retrieval", 4,
    "Demonstrate measurable user relevance need before adding a specialized store.",
    "Add a specialized Korean/Japanese search, vector or graph store only when a relevance, recall or traversal benchmark "
    "fails (POPOSAL.md:179) or a measurable user relevance need is shown.")
rep("objective-portfolios", "scope",
    "Add factor evidence contracts for audience, collaboration, performance, cost, availability and authenticity risk only when data exists.",
    "Add factor evidence contracts for brand and product fit, content, audience relevance, collaboration history, "
    "performance, cost, availability and authenticity risk (POPOSAL.md:70-79) only when data exists. Brand and product fit "
    "and content use the provisional caption criteria of {{campaign-decisions}} until a factor contract replaces them.")

PATH.write_text(json.dumps(SOURCE, indent=2, ensure_ascii=False) + "\n")
print("applied C1-C11, C13, C14 to", PATH)

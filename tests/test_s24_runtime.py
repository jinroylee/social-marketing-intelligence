"""S24 AC2 (E57): a runtime tick of the installed components makes no model call and no shift row (real PostgreSQL).

The windows come from `RecentPolling.run_due` through the runtime with a simulated X reply (the `Live`
builder of the S23 runtime tests). A configured shift owner with a ready counted `Model` exists beside
the runtime; the runtime has no shift owner, so nothing calls it.
"""

from runtime_support import RUNTIME, Harness, settings
from s24_support import TABLES, shift
from smi_runtime import codes as runtime_codes
from test_s23_engagement_runtime import Live, collect_two
from test_recent_monitoring import no_external_io as recent_no_external_io

no_external_io = recent_no_external_io


def test_e57_a_tick_of_the_installed_components_makes_no_model_call_and_no_shift_row(stack, tmp_path, monkeypatch):
    assert runtime_codes.COMPONENTS == ('schedule', 'tasks', 'polling', 'volume', 'engagement', 'notifications', 'maintenance')
    h = Harness(stack, tmp_path)
    live = Live(stack, tmp_path, monkeypatch)
    owner, costs, model = shift(live.recent)
    model.output = lambda posts: {'judgments': []}
    assert owner.model_ready is True and owner.definition is not None
    operations = len(live.rows('cost_operations'))
    with h.runtime(settings(components=('tasks', 'polling', 'volume', 'engagement'), max_polls=1), clock=live.clock, **live.owners()) as rt:
        result = collect_two(live, rt)
        live.clock.advance(60)
        third = rt.tick(RUNTIME)
    assert list(result['components']) == ['tasks', 'polling', 'volume', 'engagement'] and list(third['components']) == list(result['components'])
    assert len(live.windows()) == 2
    assert not any(type(value).__name__ == 'SemanticShift' for value in vars(rt).values())
    assert model.calls == []
    assert [len(live.rows(table)) for table in TABLES] == [0, 0, 0]
    # The ticks spend only on X recent search; no operation of the model scope starts.
    assert [row for row in live.rows('cost_operations')[operations:] if row['scope_id'] == 'shift-model'] == []

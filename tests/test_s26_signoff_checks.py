"""S26 sign-off: facts of the retired cost pages that an edited older test no longer checks on the screen.

The edited tests (S26-Q5) read the S1 bodies. Each test here renders real S1 bodies of a real ledger with the real client
module and compares the visible text: the label, its value and the fixed sentences. The expected texts are literals.
"""

from __future__ import annotations

import pytest

from s26_ledger import MEASURED, build
from s26_support import S1, render
from test_tasks import HUMAN, WORKER

BILLING_LAG = 'Billing lag bound: Unknown. Unresolved charges have no automatic expiry.'
OVERSHOOT = 'No zero-overshoot guarantee for delayed or unbounded charges.'
SYNTHETIC = 'No commercial charge. Measured units and rates are synthetic development inputs.'
PROVIDER = 'Provider-reported usage valued at explicit configured rates. Final commercial charge is not established by this report.'
NO_CEILING = 'No enforced monetary ceiling.'
CEILING = 'Enforced synthetic monetary ceiling.'


@pytest.fixture
def ledger(stack, tmp_path):
    return build(stack, tmp_path)


def shows(page: dict, *parts: str) -> bool:
    """True when the texts ``parts`` follow each other on the page, for example a label, its separator and its value."""
    text = page['text']
    return any(tuple(text[start:start + len(parts)]) == parts for start in range(len(text)))


def screen(ledger, view: str, identifier: str) -> dict:
    path = f'/spending/{"operations" if view == "operation" else "tasks"}/{identifier}'
    status, body = S1(ledger.costs.db).get(path)
    assert status == 200
    return render(view, identifier, {path: body})


def plain(ledger, request_id: str) -> str:
    """An operation of the synthetic scope that has no ceiling."""
    return ledger.costs.begin_operation('plain-usd', WORKER, request_id=request_id, method='fixture-read-v1')['operation_id']


def test_a_measured_operation_shows_its_amounts_with_labels_currency_and_the_fixed_sentences(ledger):
    page = screen(ledger, 'operation', ledger.operations['settled'])
    for sentence in (SYNTHETIC, CEILING, BILLING_LAG, OVERSHOOT):
        assert page['text'].count(sentence) == 1, sentence
    assert NO_CEILING not in page['text'] and PROVIDER not in page['text']
    assert shows(page, 'Synthetic measured amount', ': ', '0.125 USD')
    assert shows(page, 'Known charge bound', ': ', '0.125 USD')
    assert shows(page, 'Billing state', ': ', 'Final measurement recorded')
    assert shows(page, 'Commitments', 'Amount', ': ', 'Unknown value')


def test_a_forecast_and_a_meter_failure_show_an_unknown_amount_and_no_control(ledger):
    failed = plain(ledger, 'failed')
    ledger.costs.record_uncertainty(failed, WORKER, measurement_id='meter-1', state='meter_failure', measured_at=MEASURED,
                                    provenance='simulated-counter-v1', reason='meter_offline')
    for operation, status in ((ledger.operations['forecast'], 'Forecast only'), (failed, 'Meter failure')):
        page = screen(ledger, 'operation', operation)
        assert shows(page, 'Synthetic measured amount', ': ', 'Unknown value'), status
        assert shows(page, 'Coverage', 'Status', ': ', status, 'Unknown cost', ': ', 'Yes'), status
        assert NO_CEILING in page['text'] and CEILING not in page['text'], status
    assert shows(screen(ledger, 'operation', ledger.operations['forecast']), 'Forecasts', 'Amount', ': ', '12000 KRW')


def test_a_measured_zero_is_shown_as_zero_and_not_as_unknown(ledger):
    zero = plain(ledger, 'zero')
    ledger.costs.record_usage(zero, WORKER, measurement_id='zero-1', units='0', rate_version='synthetic-v1', measured_at=MEASURED,
                              provenance='simulated-counter-v1')
    assert shows(screen(ledger, 'operation', zero), 'Synthetic measured amount', ': ', '0 USD')


def test_a_provider_operation_shows_no_synthetic_sentence_or_label(ledger):
    page = screen(ledger, 'operation', ledger.operations['provider'])
    assert PROVIDER in page['text'] and shows(page, 'Configured-rate provider-reported amount', ': ', '0.002 USD')
    assert not any('Synthetic measured amount' in line or 'No commercial charge' in line for line in page['text'])


def test_a_reconciliation_shows_its_evidence(ledger):
    page = screen(ledger, 'operation', ledger.operations['violated'])
    assert shows(page, 'Evidence', ': ', 'simulated-final-report-1') and shows(page, 'Evidence', ': ', 'simulated-health-report-1')


def test_the_task_view_shows_the_control_of_each_operation_and_the_fixed_sentences(ledger):
    page = screen(ledger, 'task', ledger.task_id)
    assert any(line.startswith('Newest 100 exact task operations. ') for line in page['text'])
    assert [page['text'].count(sentence) for sentence in (BILLING_LAG, OVERSHOOT)] == [1, 1]
    # The scope of the refused operation has no ceiling.
    for bound, billing, basis in (('Bound declared', 'No final report recorded', 'No enforced monetary ceiling'),
                                  ('Within the bound', 'Final measurement recorded', 'Bounded synthetic service contract only')):
        assert shows(page, 'Bound status', ': ', bound, 'Billing state', ': ', billing, 'Meter health', ': ', 'No failure recorded',
                     'Known charge bound', ': ', '0.125 USD', 'Enforcement basis', ': ', basis), bound
    assert sum(key == 'known_charge_bound' for key, _ in page['rows']) == 2


def test_a_task_without_an_operation_shows_no_control_value(ledger):
    scope = ledger.tasks.read(ledger.task_id, HUMAN)['scope']
    task_id = ledger.tasks.submit_campaign(scope['campaign_id'], HUMAN, request_id='signoff-empty', brief_id=scope['brief_id'],
                                           purpose='Fill campaign account coverage')['task_id']
    page = screen(ledger, 'task', task_id)
    assert 'No recorded attributable operation. Cost is unknown.' in page['text']
    keys = {key for key, _ in page['rows']}
    assert keys.isdisjoint({'known_charge_bound', 'billing_state', 'bound_status', 'enforcement_basis', 'ceiling_amount'})
    assert not any('USD' in line or 'KRW' in line for line in page['text'])

"""Copy test_b3 with a row-count parameter and a timer on each SQL statement of the accept command."""
import pathlib, sys
root = pathlib.Path(sys.argv[1])
src = (root / 'tests/test_decisions_regeneration.py').read_text()
start = src.index('def test_b3_r15_lists'); body = src[start:]
end = body.index('    # 24 SQL copies of the one action')
body = body[:end].replace('def test_b3_r15_lists_the_20_newest_interpretations_and_actions_with_counts(stack, tmp_path):',
    "@pytest.mark.parametrize('rows', [250, 500, 1000])\ndef test_scale(stack, tmp_path, rows):")
assert body.count("'generate_series(1,10000) g WHERE id=%s'") == 1
body = body.replace("'generate_series(1,10000) g WHERE id=%s'", "f'generate_series(1,{rows}) g WHERE id=%s'")
call = "    status, accepted = accept("
assert body.count(call) == 1
body = body.replace(call, """    import time, psycopg, collections
    seen, real = collections.defaultdict(lambda: [0, 0.0]), psycopg.Connection.execute
    def timed(self, query, *a, **k):
        t = time.perf_counter()
        try:
            return real(self, query, *a, **k)
        finally:
            e = seen[' '.join(str(query).split())[:230]]; e[0] += 1; e[1] += time.perf_counter() - t
    psycopg.Connection.execute = timed
    t0 = time.perf_counter()
""" + call)
body += """    total = time.perf_counter() - t0
    psycopg.Connection.execute = real
    print(f'SCALE rows={rows} accept={total:.2f}s statements={sum(v[0] for v in seen.values())}')
    for q, (n, s) in sorted(seen.items(), key=lambda x: -x[1][1])[:3]:
        print(f'  {s:.2f}s n={n} {q}')
"""
(root / 'tests/test_zz_scale.py').write_text(src[:start] + "import pytest\n" + body)

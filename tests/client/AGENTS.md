# Client technical verification

Own Node module/state tests, injected clocks/timers and element-contract fixtures for the bundled client. Use node:test and Node built-ins only. No browser automation, DOM renderer, npm/build dependency, network asset service or provider call. Pure tests end in `.test.mjs`; the HTTP integration script is launched by the PostgreSQL-backed Python test, not as a disconnected mock test.

HTTP proof downloads actual bundled modules and obtains real bootstrap/command responses from a loopback server. Element stubs establish state/DOM-contract behavior only, never rendered layout, real browser security, focus, CJK or language quality. Keep the successful command handler test-composed and absent from production. Verify clearing displayed values, preserving original human inputs/IDs, old-response fencing, elapsed/backward clocks and finite disposal. Do not weaken an assertion or skip missing prerequisites.

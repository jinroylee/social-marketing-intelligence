# Save recommendations before admitting coverage discovery

Campaign recommendations commit their actual supported shortlist and their immutable coverage decision before the admission of automatic discovery that a task owns. (A campaign is a time-limited marketing promotion of a brand or product. In this system, a campaign is an internal planning record. A shortlist is the saved, ordered list of creator accounts that the system recommends for it. See [the glossary](../../GLOSSARY.md).) This decision accepts a recoverable gap between the commits. Thus, a failure of source, configuration or admission cannot discard a useful recommendation or an explicitly empty recommendation. The decision also keeps the dependency direction from tasks toward campaigns. It does not create a cycle from campaigns to tasks.

For each shortlist, one disposition that the task owner owns commits atomically with one of these results:

- A new nested task that the server creates.
- A sanitized refusal.

Exact retries open that disposition again. An interrupted admission uses the pinned assessment again and checks its current human brief again. (The human brief is the campaign brief, that is, the input record that the marketer writes to start campaign planning.) Source permissions gate historical explanations. Worker cost controls govern execution. Newly published knowledge never replaces the saved result unless a separate explicit recommendation occurs.

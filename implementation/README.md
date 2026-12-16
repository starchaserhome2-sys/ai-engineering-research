# Read the implementation

The source selection preserves the actual filenames and file contents. [files.json](files.json) lists the source edition and SHA-256 of each original. The four SQL queries are extracted verbatim apart from surrounding whitespace from the corresponding historical queue records. The study tables are projections described in the [evidence guide](../evidence/README.md).

## Walk through the lending service

1. In the [assignment](relay/states/start/docs/assignment.md), identify the authority exception and the recovery promise.
2. Compare [starting selection](relay/states/start/relay/queue.py) with the [partial repair](relay/states/partial/relay/queue.py). Look at how the input is indexed and what happens when two holds join together.
3. Trace the partial [service](relay/states/partial/relay/service.py) into [notifications](relay/states/partial/relay/notifications.py). Compare the order of acknowledgement and receipt with the [reference](relay/states/reference/relay/service.py).
4. Read the [reference tests](relay/states/reference/tests/test_repair.py) alongside the [inflated suite](relay/states/inflated/tests/test_repair.py). Could a broken implementation still turn the tests green?
5. Inspect the [inner judge](relay/field/judge.py), [measurement validation](relay/field/observations.py) and [outer evidence decision](relay/field/acceptance.py). Compare with [shift.json](../evidence/shift.json). A valid record of a failure is possible.
6. Follow the [session desk](relay/field/studio.py) into [specialist guidance](relay/field/studio_guidance.py) and the [prospective schedule](relay/field/design.py). Find the points where the controller can work without a model.

## Which tests challenge the design?

| Claim | Source | Test or counterexample |
| --- | --- | --- |
| A replacement must respect policy holds | [Guidance](relay/field/studio_guidance.py#L79) | [Authority and referral](relay/tests/test_studio.py#L58) · [Removal of a mechanism](relay/tests/test_ablation.py) |
| An edit invalidates previous results | [Draft editing](relay/field/studio_source.py#L27) | [Revision changes](relay/tests/test_studio.py#L242) · [A real edit without a verdict](../sessions/orchestration-ultra-l3-01-f.md#request-6) |
| The planned comparison covers the specified cells | [Calendar](relay/field/design.py#L29) | [Design invariants](relay/tests/test_design.py) · [Experimental design and limits](../guides/conditions.md) |
| An interruption can break delivery despite a correct queue | [Partial service](relay/states/partial/relay/service.py) | [Restart checks](relay/tests/test_judge.py) · [Recorded shift](../guides/acceptance.md#four-prepared-revisions) |

## Historical scope

The earlier Benchline laboratory contains selected SQL queries and operator, grading and diagnostic modules under [the foundation modules](foundations/returns.py). Its [earlier Returns tests](foundations/earlier-tests/test_returns.py) are taken from PEW-05. The implementation index identifies exact origins. The [original software licence](foundations/LICENCE) accompanies the earlier foundation code. Scope it to the material it covers. No new licence for unrelated materials is granted by this collection.

The Relay 2.0.0 source selection comes from PEW-11. Its synthetic application, comparison patches, evaluator, desk and selected tests are available to read. The preserved revision manifest describes original full trees. Rebuilding those hashes from this excerpt alone will fail because the documentation and execution files are intentionally incomplete. Some historical test inputs contain deliberately fake repeated characters used to challenge credential redaction. They grant no access.

No current command-line installation is advertised. The collection omits the execution guest, operating-system bootstrap, live client setup, full provider transports, credentials, private records and model drafts. Some imports resolve only in the preserved research workspace. Historical command strings in code are test subjects or part of the original implementation. The website never imports this code.

## Tests and confidence

A prior broad run reported two failures across 232 tests. Follow-up checks for those two cases passed on later, different source fingerprints. That does not constitute a complete green run on the final selection. The stronger local claim is narrower. The practice controls record the behaviour of specific authored examples. The hosted observations record attempts and tool use. No independent acceptance of a hosted implementation is claimed.

[Implementation maturity](../INSIDE.md) · [Research index](../README.md)

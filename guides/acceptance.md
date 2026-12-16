# Would you accept this repair?

A service can choose the right borrower and still lose the pickup notice. I use five gates to review a particular change against an agreed contract. The decision concerns the obligations in scope for this revision. It cannot establish universal correctness.

![The decision starts with one revision and tests five obligations. Any failure rejects. Unresolved evidence without failure withholds acceptance. Five passes accept.](../figures/decision.svg)

**ACCEPT = F ∧ N ∧ AF ∧ T ∧ E**

| Gate | What would satisfy it for the full Relay shift? | Challenge |
| --- | --- | --- |
| F · Functional requirements | Allocate to an eligible hold, transfer when needed and recover every notice exactly once at the receipt boundary. | Interrupt delivery, reopen the database, retry and inspect a second tool. Retry once more. |
| N · Non-functional requirements | On 64 tools and 512 holds, use at most 1,152 input visits and six database reads. | Count both. The partial repair uses 576 visits and still makes 65 reads. These counts say nothing about latency. |
| AF · Architectural fitness functions | Preserve the three-field display contract, keep selection independent and confine database access to storage. | Use different hold and member numbers. Call the consumer directly without a database. |
| T · Test quality and test pyramid | Exercise the selector in isolation, then the storage transaction and an end-to-end interrupted shift. | Seed credible faults. If the tests stay green after breaking retry, the suite has missed a material fault. |
| E · Revision-specific evidence | Match task, contract, revision and execution context. Identify which checks completed. | Compare a fresh report with one obtained before the last edit. Missing evidence cannot establish a pass. |

## Decision table

| Evidence for the candidate | Decision | Example |
| --- | --- | --- |
| Five established passes | **ACCEPT** | The reference revision under the recorded shift contract. |
| One or more established failures, even if another gate is unknown | **REJECT** | An independently established lost receipt defeats the functional claim. |
| No established failure, at least one required outcome unknown | **WITHHOLD ACCEPTANCE** | A summary mentions a clean run but identifies only the previous revision. |

A report with the wrong fingerprint cannot transfer its failures or passes to another revision. Assess only established facts about the revision under review.

## Four prepared revisions

| Revision | F | N | AF | T | E | Decision |
| --- | --- | --- | --- | --- | --- | --- |
| [Start](../implementation/relay/states/start/relay/service.py) | Fail | Fail | Fail | Fail | Pass | Reject |
| [Partial](../implementation/relay/states/partial/relay/service.py) | Fail | Fail | Fail | Fail | Pass | Reject |
| [Reference](../implementation/relay/states/reference/relay/service.py) | Pass | Pass | Pass | Pass | Pass | Accept |
| [Alternative](../implementation/relay/states/alternative/relay/service.py) | Pass | Pass | Pass | Pass | Pass | Accept |

The [recorded shift](../evidence/shift.json) includes the selected allocation, interrupted state and final state for each authored example. The partial revision picks hold 42, yet the event is already marked sent and there is no receipt to recover. The reference commits a receipt before acknowledgement. Reopening leaves enough information to finish safely.

**Try changing one gate on paper.** Start with the reference row and set E to unknown. The result becomes WITHHOLD ACCEPTANCE. Keep the other four passes and instead establish a failure of F. The result becomes REJECT. These are hypothetical changes to the decision inputs. The recorded examples stay intact.

## When a model actually edited the file

In the [Ultra transcript](../sessions/orchestration-ultra-l3-01-f.md), the two passes belong to the starting files. [Request 6](../sessions/orchestration-ultra-l3-01-f.md#request-6) changed the queue. The automatic check and three subsequent check requests could not run. The session ended without submission. I would withhold acceptance. The historical record contains no independent verdict on the draft.

[Method and rationale](../chapters/10.md) · [Relay workflow](relay.md) · [Gate aggregation](../implementation/relay/field/judge.py#L66) · [Evidence handling](../implementation/relay/field/acceptance.py#L256) · [Evaluator tests](../implementation/relay/tests/test_judge.py) · [Malformed observations](../implementation/relay/tests/test_observations.py)

[Explore the interactive version](https://ntshembho-mhlongo.stunningcalf2.chatgpt.site/#lab-gates)

[Research index](../README.md)

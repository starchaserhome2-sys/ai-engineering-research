# Agentic software development lifecycle

My method begins with a human decision about what matters and ends with evidence about what reached the user. The worked example below is an authored engineering exercise. The underlying [Relay application](relay.md) and its tests are available for inspection.

![A missing notice leads to a requirement, design, bounded delegation, change, verification, integration and release inspection. A conflict reopens the requirement, a failed check returns to development and a revised build needs fresh verification.](../figures/sdlc.svg)

## The handoff I would accept

| Step | Responsible party | Work product and reason to pause |
| --- | --- | --- |
| 1 · Outcome | Owner | Define delivery as one durable receipt per allocation. Confirm whether an actual message belongs in scope. |
| 2 · Requirements | Analyst and owner | Agree on the required state before interruption, after reconnect and after retry. Resolve conflicts before coding. |
| 3 · Architecture | Architect | Preserve the existing display and separate stored acknowledgement from the event. Return any identity change to the owner. |
| 4 · Delegation | Lead | Reserve a single writer. Give quality assurance the untouched fixture, existing contract and independent expected outcome. |
| 5 · Change | Developer with AI assistance | Submit a narrow diff, regression test, revision and unresolved checks. Keep the failure case. |
| 6 · Verification | Quality assurance and reviewer | Reproduce the loss, challenge the repair against the [five gates](acceptance.md), and return any defect with the exact revision. |
| 7 · Integration | Integrator | Assemble the reviewed change with its callers. A different revision requires new evidence on the combined behaviour. |
| 8 · Release and learning | Release reviewer and owner | Inspect the delivered files, identify residual risk and let the owner decide. Retain the interruption case for the next change. |

## When the loop restarts

Suppose quality assurance checks the candidate and an integration change then alters the selector. The earlier receipt test still describes useful history. The integrated revision now needs new evidence. If a deadline arrives first, the team can state exactly which obligations remain open.

The independent reviewer must challenge the expected result as well as the code. Two agents copying the same mistaken expectation can produce agreement and still miss a defect. In the [delegation exercise](hermes-omas.md), quality assurance returns a failed retry to development while a stale report goes back for verification.

[Detailed method](../chapters/09.md) · [Structured assignment](prompt.md) · [Reference repair tests](../implementation/relay/states/reference/tests/test_repair.py) · [Why I inspect the delivered archive](../chapters/15.md)

[Research index](../README.md)

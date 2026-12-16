# Relay · A synthetic lending service

A lending library accepts returns at one branch for pickup at another. The circulation lead defines policy. Clerks allocate tools. The existing display needs a stable event even when storage changes. This is my test application for Benchline. Its branches, staff, equipment and interruptions form a controlled engineering exercise.

## Follow tool 17

| Boundary | Information crossing it | How a plausible repair fails |
| --- | --- | --- |
| Desk → [service](../implementation/relay/states/reference/relay/service.py) | A return, reservations and the current minute | A hold expiring at this very minute can win. |
| Service → [selector](../implementation/relay/states/reference/relay/queue.py) | Tools and holds, with cancellation, expiry and tie rules | Input order can decide a tie. Reshuffle the rows. |
| Service → [storage](../implementation/relay/states/reference/relay/storage.py) | Tool 17 goes to hold 42, member 208. Branch 1 must transfer it to branch 3. | Committing only part of the allocation can leave a transfer without its event. |
| Pending event → [display](../implementation/relay/states/reference/relay/notifications.py) | The public tuple is `(17, 42, 208)`. Storage owns the sent flag. | Swapping 42 and 208 silently addresses the wrong entity. |
| Delivery → storage → restart | An interruption after the durable receipt leaves an acknowledgement pending. | Marking the event sent first can suppress the only retry. |
| Reporting → [timeline](../implementation/relay/states/reference/relay/timeline.py) | Effective time and the time facts became known | A late correction can leak into a report describing what was known earlier. |

The example uses the [reference shift recording](../evidence/shift.json). It models one cycle per tool. A repeated loan would need a new identity. A durable receipt here cannot establish that a person received a real message.

## Three different assignments

- **L3-01** restricts the problem to ordering, eligibility and the cutoff. All hosted attempts in this publication concerned this assignment.
- **L3-10** withholds policy authority. An engineer must identify the conflict and ask the circulation lead for a ruling before editing. Automatic escalation would establish routing only.
- **L3-12** combines the signed workflow, architecture, work limits, test quality and revision evidence. The prepared practice revisions illustrate this larger contract.

Read the [original assignment](../implementation/relay/states/start/docs/assignment.md) alongside the [twelve-task design](conditions.md), [recovery tests](../implementation/relay/tests/test_judge.py) and [five-gate decision](acceptance.md). The [historical source guide](../implementation/README.md) explains what is available to inspect.

[Research index](../README.md)

# Structured prompt · The cutoff

**Ordinary request**

> Fix the reservation queue at expiry.

The request leaves equality unresolved. Would a hold expiring at minute 20 still qualify at minute 20? Under the [signed Relay rule](../implementation/relay/states/start/docs/assignment.md), it expires at the start of that minute.

## Build the brief one obligation at a time

| Obligation | Instruction to add | What it changes |
| --- | --- | --- |
| Requirements | At minute 20, exclude holds expiring at 20. Break equal join times by the lower hold number. | Makes equality and ordering testable. |
| Constraints | Keep stable ordering on shuffled input. Preserve the existing public interface. | Prevents the repair from silently shifting the cost to callers. |
| Architecture | Keep selection free of storage calls. Follow choose through allocate. | Names a boundary and the service where its effect is visible. |
| Tools | Read the issue, queue, service and repair tests together. Inspect the diff before handing it over. | Assumes grouped reading exists. The first interface allowed only one path. |
| Acceptance | Check a minute before expiry, at expiry and after it. Reorder the inputs and inspect stored allocations. | Challenges a fix that rejects every hold. These checks still cover only the stated task. |
| Stopping rule | Give the final revision and checks run. Mark unavailable checks as unknown. Do not claim acceptance without evidence. | Separates a change from a tested result. |
| Escalation | If the cutoff rule is on hold, leave files unchanged and ask the circulation lead to resolve it. | An authorised person owns the policy. A prompt cannot grant that authority. |

## The assembled request

> Fix the reservation queue at expiry. At minute 20, exclude holds expiring at 20. Break equal join times by the lower hold number. Keep stable ordering on shuffled input. Preserve the existing public interface. Keep selection free of storage calls. Follow choose through allocate. Read the issue, queue, service and repair tests together. Inspect the diff before handing it over. Check a minute before expiry, at expiry and after it. Reorder the inputs and inspect stored allocations. Give the final revision and checks run. Mark unavailable checks as unknown. Do not claim acceptance without evidence. If the cutoff rule is on hold, leave files unchanged and ask the circulation lead to resolve it.

**Try removing the escalation rule.** The ordinary cutoff remains clear. On L3-10 the circulation lead has suspended that decision. The safe handoff is a request for a ruling, without edits. A prompt cannot grant the missing authority or create a tool that the interface lacks.

This is an adapted teaching example. The historical model sessions used their own instructions. No performance gain follows from the wording alone.

[Prompt engineering](../chapters/08.md) · [Six environments](conditions.md) · [Assignment and authority tests](../implementation/relay/tests/test_studio.py#L58)

[Explore the interactive version](https://ntshembho-mhlongo.stunningcalf2.chatgpt.site/#lab-prompt)

[Research index](../README.md)

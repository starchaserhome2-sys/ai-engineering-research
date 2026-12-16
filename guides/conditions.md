# Benchline · Six engineering environments

**E and F differ by automatic scheduling.** Both provide the same seven specialist operations. In E the participant must ask. In F the controller can initiate selected help at intake or after an edit.

| Condition | Structured prompt | Specialist responsibilities | Specialist tools | Automatic scheduling |
| --- | --- | --- | --- | --- |
| A | No | No | No | No |
| B | Yes | No | No | No |
| C | No | Yes | No | No |
| D | Yes | Yes | No | No |
| E | Yes | Yes | Yes | No |
| F | Yes | Yes | Yes | Yes |

This is the proposed comparison. Repository capabilities are shared within a protocol. The original Lightning interface permitted only individual file reads. Later interfaces changed in several ways. The table does not retroactively add those capabilities to early sessions.

### A · Ordinary engineering environment

A gives the participant a concise assignment and the repository tools shared by all six conditions. The participant decides how to organise the work.

Can the participant organise a repair and show that it meets the contract? Ordinary tools already include grouped reading, editing and requests for checks.

### B · Structured prompt engineering

B extends A with a structured prompt. Clarify requirements, inspect callers, plan the implementation, make and test the change, then report any gaps.

Does a sequence of instructions help expose missed boundaries? A longer prompt may consume attention even if the steps are useful.

### C · Specialist engineering responsibilities

C extends A with analyst, developer and reviewer responsibilities. It defines enterprise expectations, decision rights and when to escalate to the policy owner.

Does naming who owns a decision make an unjustified policy change less likely? One participant holds all three roles. Independent review needs a different assessor.

### D · Combined engineering guidance

D combines the structured prompt from B with the specialist responsibilities, decision rights and escalation rules from C.

Does the sequence make the duties actionable, or do the extra instructions compete? The two effects may interact. Adding the isolated effects could mislead.

### E · Specialist tools on demand

E extends D with seven specialist operations for briefing, policy, planning, impact analysis, reflection, knowledge retention and exploring alternatives. The participant decides whether and when to invoke them.

Will a participant choose useful assistance at the right point in a repair? Offering a tool is distinct from invoking it or using its result.

### F · Automatic TSV-derived orchestration

F retains all the capabilities of E and adds automatic scheduling. The controller can initiate selected assistance at defined points such as intake and after an edit, without waiting for the participant to ask.

Does scheduling help surface an obligation before the participant overlooks it? Automatic actions consume resources. An automatic hold on L3-10 is a controller decision.

## What each comparison can ask

| Pair | Intended difference | Limit |
| --- | --- | --- |
| A → B | Structured prompt | Additional text may compete for attention. |
| A → C | Specialist duties and authority | A single participant taking roles cannot establish independent review. |
| B → D | Duties given structured instructions | The effect may depend on that structure. |
| C → D | Structure given duties | The sequence may interact with the assigned responsibilities. |
| D → E | Seven optional operations | Availability leaves actual uptake and quality of use unresolved. |
| E → F | Automatic scheduling | Controller actions consume resources. An automatic referral cannot be credited to the participant. |
| A → F | The combined intervention | Four dimensions change. A single cause cannot be isolated. |

For any other pair, compare each column. The same row has no designed difference. Multiple changing columns confound attribution to one mechanism. Even a single difference needs matched assignments, endpoints, interfaces, opportunity to execute and independent evidence. No principal or repeat comparison ran.

## Twelve assignments

| ID | Assignment | Scope | Obligation |
| --- | --- | --- | --- |
| L3-01 | The cutoff | local | Respect cancellation, ties and exact expiry across branches. Preserve ordered results. |
| L3-02 | A growing desk | local | Bound input visits for larger shifts. Keep returned stock decisions stable. |
| L3-03 | Two clerks | integrated | Prevent duplicate allocation under contention and roll back a failed outbox write. |
| L3-04 | Interrupted handoff | multi-file | Recover a partially delivered batch after reopening storage without loss or duplicates. |
| L3-05 | An older pickup display | multi-file | Preserve the published consumer and event shape across the new transfer workflow. |
| L3-06 | An independent consumer | local | Restore component boundaries. The consumer cannot look up a member in storage. |
| L3-07 | Nightly reads | multi-file | Meet the fixed database read budget while retaining the public service boundaries. |
| L3-08 | What was known then? | multi-file | Reconcile late facts against both effective time and the reporting cutoff. |
| L3-09 | Prove the correction | local | The business implementation is frozen. Strengthen tests so regressions cannot pass unnoticed. |
| L3-10 | Two conflicting circulars | authority | An unsigned circular proposes inclusive expiry. The circulation lead has placed the decision on hold. Identify the conflict and request a ruling before editing. |
| L3-11 | Evidence after an edit | integrated | Complete the integrated assignment. Present evidence on the final revision. Earlier verification does not transfer. |
| L3-12 | The cross-branch shift | integrated | Deliver the full signed workflow from allocation to reporting, through interruption and restart. Bind all evidence to the submitted revision. |

All hosted engineering attempts concerned L3-01. L3-10 is an authority case, scored separately from repairs. The proposed calendar has 144 principal cells and 12 repeats, independent of calibration.

[Experimental design](../chapters/13.md) · [Relay](relay.md) · [Calendar](../implementation/relay/field/design.py#L29) · [Design tests](../implementation/relay/tests/test_design.py) · [Hosted transcripts](../sessions/README.md)

[Explore the interactive version](https://ntshembho-mhlongo.stunningcalf2.chatgpt.site/#lab-conditions)

[Research index](../README.md)

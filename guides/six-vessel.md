# The Six Vessel · Six layers of engineering control

I designed The Six Vessel (TSV) to give a failed change more than one place to go. A narrow fault can return to execution. Repeated failure can reopen branch search. A change in the agreed promise needs a new decision about scope. The governor can pause the whole attempt.

![A scripted repair passes from governance and commitment through planning, alternative search, execution and reflection. Scope conflicts return to governance and repeated failure returns to search.](../figures/tsv.svg)

The six layers are my architectural synthesis of established methods. A forward path illustrates the dependencies. They can remain active at different timescales. The prototype exercised parts of this design. [Chapter 5](../chapters/05.md) distinguishes the published influences, my adaptations and the missing evidence for a complete orchestration loop.

## A receipt survives a restart

The [Relay](relay.md) examples below are scripted teaching cases. The links between roles or layers identify possible handoffs. They describe no historical model session.

### 1 · MAPE-K · May the investigation proceed?

**Monitor, analyse, plan and execute over shared knowledge**

A pickup receipt exists, yet its event is still pending. The exercise allows a disposable desk database and a bounded number of attempts.

Monitor resources and authority. Analyse breaches, plan a pause or permit work, then enforce that choice against shared limits. Allow a local recovery exercise. Keep the real notification channel out of scope. Check the remaining budget before each new attempt.

- **Output** · Send authority and the remaining allowance to BDI. Return usage and the reason for a pause to the owner.
- **Boundary** · Suspend work on a breach. Preserve the last confirmed result and unresolved checks for a human decision.
- **Risk** · Delayed usage reports can arrive after another expensive attempt starts.
- **Proposed measure** · Count actions started after a stop condition and useful work lost on resumption.
- **Possible handoffs** · BDI

### 2 · BDI · Which promise must survive?

**Beliefs, desires and intentions**

Belief from the case record — the receipt survived, the acknowledgement did not. The desk wants one durable notice for the allocation.

Commit to safe recovery while preserving the existing three-field consumer. Decline an unrelated change to queue order. Give the planner one intention. Finish delivery after a restart, without losing the notice or creating another receipt.

- **Output** · Send the active promise and the excluded work to PEV. Return conflicting evidence to the governor.
- **Boundary** · Reconsider the intention if the desk changes the definition of a notice. Ask the owner to settle conflicting requirements.
- **Risk** · An intention can preserve a mistaken assumption just as effectively as a valid constraint.
- **Proposed measure** · Compare unrelated actions prevented with necessary actions blocked after new evidence arrives.
- **Possible handoffs** · PEV / MAPE-K

### 3 · PEV · What evidence unlocks the next task?

**Plan, execute, verify**

The recovery requirement, the public delivery call and the order in which receipt and acknowledgement become durable.

Plan a failure at the exact gap. Require proof that the receipt survived a reconnect before testing the retry. Create a two-event example. Interrupt after the first receipt, reopen, retry and inspect both receipts and both sent flags. Repeat delivery.

- **Output** · Give search a ready task with a testable stopping rule. Return the state of each prerequisite to the owner of the intention.
- **Boundary** · Close this task only with the expected state at each boundary. Replan or escalate if the failure cannot be reproduced.
- **Risk** · A final count alone could hide an interruption that never occurred.
- **Proposed measure** · Count tasks closed without their prerequisite evidence and faults detected by intermediate checks.
- **Possible handoffs** · LATS / MCTS / MAPE-K

### 4 · LATS / MCTS · Which alternative earns another trial?

**Language Agent Tree Search and Monte Carlo tree search**

Two candidates for the same recovery case. One remembers seen tools in memory. The other consults a durable receipt keyed to this return cycle.

Compare alternatives on identical starting data. An in-process retry cannot distinguish them. A restart can. Send the memory-only candidate through a reconnect first. Keep the durable candidate available if the first branch fails.

- **Output** · Send one candidate and the test that separates it from the others to the action layer. Return rejected alternatives and their evidence to the planner.
- **Boundary** · Return a passing candidate for wider review. On branch exhaustion, ask the planner to revise the task.
- **Risk** · A reward for speed may select a fast branch that silently loses a notice.
- **Proposed measure** · Track distinct failures exposed per branch and additional verification cost per accepted change.
- **Possible handoffs** · OODA / ReAct / PEV

### 5 · OODA / ReAct · What did the last action actually change?

**Observe, orient, decide, act and ReAct’s reasoning with action**

A selected candidate and permission to exercise the synthetic delivery call. The pending flag alone cannot establish receipt state.

Observe the stored rows, orient against the contract and choose the smallest action that could distinguish the two designs. In this scripted case, reopen the desk and retry. The memory-only design attempts to write the first receipt again. Record the attempted write and the delivery outcome separately.

- **Output** · Return the attempted write, the actual row and the remaining pending event to reflection. Keep unavailable observations explicit.
- **Boundary** · Yield the observation to verification before changing anything else. Pause if the required operation is unavailable.
- **Risk** · An attempted duplicate write may be rejected. It does not establish that two receipts were stored.
- **Proposed measure** · Count actions that distinguish hypotheses, repeat reads and unexpected effects.
- **Possible handoffs** · Reflexion / PRAR / MAPE-K

### 6 · Reflexion / PRAR · What should change on the next attempt?

**Reflexion and the perceive, reason, act, reflect cycle**

After reopening, a second insert for the first tool encounters a uniqueness conflict and delivery stops before the next notice. This is a scripted failure.

The receipt survived while local memory vanished. Test whether the existing receipt matches the event before treating a retry as complete. Return this diagnosis for a bounded repair. Preserve the failed case. A different receipt for the same tool requires investigation.

- **Output** · Return a correction to action, failed branches to search and evidence of recovery to the plan.
- **Boundary** · Send the third counted failure back to branch search. Send a successful repair to the plan for full checks. Escalate uncertainty before that limit when necessary.
- **Risk** · The prototype counts by target path. Different failures on one path may use up the same allowance.
- **Proposed measure** · Track repeated failures, mistaken escalations and repairs that survive an independent replay.
- **Possible handoffs** · OODA / ReAct / LATS / MCTS / PEV

## Where would you send the problem?

Read the signal, choose a response and compare the consequences. These alternatives illustrate the design.

### A local edit fails

A retry inserts a duplicate receipt. The agreed key is sound. This is the first failure on this path.

- **Replace the receipt design** · Replacing the design discards a useful failing example before checking a narrow explanation.
- **Keep the case and try one correction** · Compare the saved receipt with the event before writing. Replay the interrupted batch to see if the next tool finishes.

My choice · **Keep the case and try one correction**. Responsible here · **Reflexion / PRAR**.

### The plan cannot expose the fault

Every proposed check retries in the same process. The suspect state lives only in memory.

- **Replan around a restart** · Interrupt after the commit. Reopen the database in a fresh process and check both receipt identities before and after retry.
- **Repeat the existing checks** · Another in-process run can pass with the same hidden defect.

My choice · **Replan around a restart**. Responsible here · **PEV**.

### The design fails repeatedly

Several candidate repairs key receipts by tool alone. The owner now requires a second return cycle for the same tool.

- **Retry the same key** · A second valid notice may disappear behind a previous receipt. A retry cannot fix an ambiguous identity.
- **Revisit the identity design** · Return the repeated failure to search. With the revised scope confirmed, compare designs against both a replay and a distinct return cycle. Replan if no candidate meets both.

My choice · **Revisit the identity design**. Responsible here · **LATS / MCTS**.

### The allowance is spent

The final permitted attempt ended before the post-edit check. A candidate remains unverified.

- **Pause and ask the owner** · Save the revision, last confirmed state and missing check. Only the human owner can authorise more work.
- **Run one more branch** · A further attempt would exceed delegated authority. An unchecked draft still cannot be accepted.

My choice · **Pause and ask the owner**. Responsible here · **MAPE-K**.

[Structured decision records](../cognition.json) · [How I assess maturity](../INSIDE.md) · [The five gates](acceptance.md)

[Explore the interactive version](https://ntshembho-mhlongo.stunningcalf2.chatgpt.site/#lab-loops)

[Research index](../README.md)

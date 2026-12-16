# Hermes–OMAS · Seven responsibilities and their limits

Who can change the meaning of delivery? In this simulated team, the owner decides. The sprint lead can commission an independent check while the architect protects the interface. A reviewer can send back stale evidence. Only the owner can authorise release.

![Work moves from the owner through the lead, architect, developer, quality assurance, review and release. A failed retry returns to the developer. A stale report goes back to quality assurance.](../figures/team.svg)

I investigated the Organizational Multi-Agent System (OMAS) using the existing Hermes Agent runtime. This diagram traces a selected handoff. Design and test preparation can overlap. [Chapter 6](../chapters/06.md) separates historical configuration and workflow repairs from my proposed coordination protocol.

## A receipt survives a restart

The [Relay](relay.md) examples below are scripted teaching cases. The links between roles or layers identify possible handoffs. They describe no historical model session.

### 1 · Owner · Define the promise to the desk

**Business policy and release authority**

A librarian sees a saved pickup notice and a pending event after an interruption. The team needs a precise meaning of delivery.

The human owner accepts one durable receipt per allocation within the simulated desk. A real message reaching a reader is outside this exercise. Give the sprint lead a recovery requirement and retain the decision on scope and release.

- **Output** · The lead receives a signed recovery rule, a deadline and the limits of the exercise.
- **Boundary** · Resolve any request to change the public consumer or claim delivery to a real device.
- **Risk** · Two teams could use the word “sent” for different outcomes.
- **Proposed measure** · Ask each specialist which observable fact would satisfy the promise.
- **Possible handoffs** · Sprint lead

### 2 · Sprint lead · Assign work without losing accountability

**Scope and coordination**

The owner’s decision, the current revision and the list of available specialists.

Assign interface analysis and failure-case design independently. Reserve one writer for delivery code. Give the architect the consumer contract and quality assurance the interruption case. Require both to identify the same revision.

- **Output** · The architect and quality specialist receive the same revision, separate tasks and a named recipient for their findings.
- **Boundary** · Hold implementation if the two contracts conflict. Return a change of business meaning to the owner.
- **Risk** · Sending a message does not show that a worker accepted responsibility.
- **Proposed measure** · Check for unclaimed tasks, overlapping write access and missing returns.
- **Possible handoffs** · Architect / Quality / Owner

### 3 · Architect · Keep delivery state out of the display

**Dependency boundaries and contracts**

The existing display takes three integers. The database also needs a sent flag. Only one return cycle per tool is modelled.

Specify the boundary between the storage record and the public event. Recommend using durable identity to recognise a retry. Give development an example with tool 8, hold 21 and member 5. The display receives those three values. Storage owns the acknowledgement.

- **Output** · Development receives the public tuple and the rule for identifying a retry. The lead receives any unresolved contract change.
- **Boundary** · Send a proposal for multiple return cycles back to the lead. It changes the identity rule.
- **Risk** · A key that works for one cycle can suppress the next legitimate notice.
- **Proposed measure** · Check that the unchanged consumer accepts the public event and never receives storage metadata.
- **Possible handoffs** · Developer / Sprint lead

### 4 · Developer · Provide a reviewable recovery change

**Implementation and regression tests**

The interface decision, the interruption example and the permitted delivery module.

Choose a narrow implementation. Recognise an existing matching receipt and preserve the next pending tool. Return the candidate revision and a regression case to quality assurance. Describe exactly what happens between the receipt and the sent flag.

- **Output** · Quality receives the candidate identifier, exact edits and the failing example. Architecture receives any conflict in the receipt identity.
- **Boundary** · Escalate a conflicting receipt. Do not silently overwrite it or broaden the consumer contract.
- **Risk** · Ignoring every duplicate-key error can hide a different member’s receipt.
- **Proposed measure** · Inspect the candidate diff and the before-and-after state for two pending events.
- **Possible handoffs** · Quality / Architect

### 5 · Quality · Reproduce the interruption independently

**Independent reproduction**

The agreed rule and an untouched starting fixture. Before a candidate exists, prepare the expected states. Once it arrives, check that revision.

Compare delivery without interruption against delivery after reopening. Inspect the intermediate state as well as the final result. In this example the first receipt survives, but the retry aborts and the second tool is missing. Return the case to development with the failing revision.

- **Output** · Return a failed replay with the exact stored rows to development, or send a revision-matched result to review.
- **Boundary** · Withhold a pass until both events finish exactly once at the receipt boundary and another call changes nothing.
- **Risk** · A mock that survives a restart may conceal the loss of process memory.
- **Proposed measure** · Record distinct receipt identities, pending events and the unchanged consumer output.
- **Possible handoffs** · Developer / Reviewer

### 6 · Reviewer · Challenge the evidence on the actual change

**Evidence and integration review**

A revised candidate, the original defect, the quality report and the contributor’s change list.

Check whether the report covers the revised candidate and whether the test detects the original defect. The attached report still refers to the previous revision. Request a fresh check. Forward only a revision-matched recommendation to release.

- **Output** · Request a fresh run from quality. Send verified evidence to release, or an unresolved scope question to the lead.
- **Boundary** · Return stale evidence to quality assurance. Send a change in the promise back through the lead.
- **Risk** · Two agents may agree because both copied the same mistaken expected result.
- **Proposed measure** · Track defects independently reproduced and claims supported only by earlier revisions.
- **Possible handoffs** · Quality / Release / Sprint lead

### 7 · Release · State what the team can defend

**Release recommendation**

The review recommendation, release criteria, unresolved evidence and the exact candidate proposed for delivery.

Prepare a hold when verification is missing. The human owner retains the decision to release. Return the missing check and its owner to the sprint lead. When evidence is complete, send the scoped recommendation to the owner.

- **Output** · Send the recommendation and any remaining uncertainty to the owner. Give the lead an accountable person for each missing check.
- **Boundary** · End the exercise with a recommendation. No deployment, publication or notification occurs.
- **Risk** · A locally correct retry says nothing about an external messaging service.
- **Proposed measure** · Check whether a new reviewer can identify the decision, residual risk and evidence for this revision.
- **Possible handoffs** · Owner / Sprint lead

## Where would you send the problem?

Read the signal, choose a response and compare the consequences. These alternatives illustrate the design.

### Ambiguous responsibility

Development and quality each expect the other to design the interruption test.

- **Name a test owner** · Quality accepts the independent replay. Development returns a smaller regression test with the patch.
- **Assume both will cover it** · The delivery code can arrive with no test of the crash boundary.

My choice · **Name a test owner**. Responsible here · **Sprint lead**.

### Missing authority

A developer wants a real message to count as delivery. The exercise covers a stored receipt only.

- **Let the developer redefine delivery** · Changing the definition silently would move acceptance beyond the approved boundary.
- **Ask the policy owner** · The owner settles the meaning of delivery before the lead assigns any new work.

My choice · **Ask the policy owner**. Responsible here · **Owner**.

### Unnecessary delegation

A worker has the contract and a reproducible failing case. Another coordinator offers to relay the patch request.

- **Create a relay task** · Another handoff adds a queue and another copy of context without supplying a missing capability.
- **Keep the assigned writer** · One writer returns the narrow patch and test to quality. Independent review still follows.

My choice · **Keep the assigned writer**. Responsible here · **Developer**.

### Repeated work

Two workers both claim the delivery module. Each is preparing a different fix.

- **Reserve one writer** · The lead gives one worker the file and the other a read-only challenge case. Both identify the same candidate.
- **Let both write to the same file** · Overlapping writes can silently replace a repair and invalidate the first test report.

My choice · **Reserve one writer**. Responsible here · **Sprint lead**.

### Inconsistent context

The latest caller promises tool, hold, member. The handover still says tool, member, hold.

- **Trust the handover** · Both interpretations use three integers. The wrong one may reach a different borrower without an exception.
- **Reconcile the contract** · The architect anchors the handover to the caller revision and supplies three distinct values to expose a swap.

My choice · **Reconcile the contract**. Responsible here · **Architect**.

### Missing verification

The only passing report was produced before the latest edit.

- **Request a fresh replay** · Quality checks the exact candidate or reports the check as unavailable. Release remains on hold.
- **Carry the old result forward** · The new revision could break recovery even if the previous run passed.

My choice · **Request a fresh replay**. Responsible here · **Quality**.

### Conflicting decisions

Development calls a duplicate insert harmless. Quality reports that it prevents the next notice.

- **Compare the stored rows** · The reviewer checks the pending flag and both receipt identities against the agreed rule. An unresolved policy conflict goes back to the lead.
- **Accept the majority view** · A vote cannot tell whether the second notice was written.

My choice · **Compare the stored rows**. Responsible here · **Reviewer**.

### Inappropriate escalation

A missing fixture blocks one test. The scope and budget remain clear. Someone proposes changing the business rule.

- **Escalate for a policy exception** · Changing policy to excuse a fixture defect risks weakening the contract and delaying a routine repair.
- **Repair the fixture first** · Quality restores the approved fixture, reruns the case and reports any remaining blocker. A change in delivery policy still belongs to the owner.

My choice · **Repair the fixture first**. Responsible here · **Quality**.

[Structured decision records](../cognition.json) · [How I assess maturity](../INSIDE.md) · [The five gates](acceptance.md)

[Explore the interactive version](https://ntshembho-mhlongo.stunningcalf2.chatgpt.site/#lab-team)

[Research index](../README.md)

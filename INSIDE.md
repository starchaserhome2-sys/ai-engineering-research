# Inside the engineering

Each stage applies only within the stated evidence. [Source and test guide](implementation/README.md) · [Observation index](evidence/findings.md) · [Research index](README.md)

## The acceptance decision

**Integration demonstrated** · [Chapter 10](chapters/10.md)

A locally successful repair can still lose a pickup notice. Which observations justify letting the whole shift proceed? Accept only when all required checks on the exact revision are available and pass.

The task manifest determines the required readings. The judge groups F, N, AF and T. An outer assessor compares readings, confirms identity and supplies E.

[relay/field/judge.py · line 66](implementation/relay/field/judge.py#L66)

~~~
def gates(checks, task="L3-12"):
    """A repeated, substituted or missing observation cannot close a gate."""
    required = manifest(task)
    unknown = dict.fromkeys(GATES)
    if type(checks) is not list or len(checks) != len(required):
        return unknown
    groups = {key: [] for key in GATES}
~~~

The first guard rejects an incomplete set before evaluating individual observations. Later checks also reject a duplicate ID or unexpected gate.

**Checks** · relay/tests/test_judge.py and test_observations.py challenge both losing work and accepting malformed observations.

[test_judge.py](implementation/relay/tests/test_judge.py) · [test_observations.py](implementation/relay/tests/test_observations.py)

**Evidence** · In the recorded L3-12 controls, the initial and partial versions failed. The reference and alternative passed. The partial version passed 14 of 29 inner checks and E was true.

**Limits** · The controls are authored fixtures. Two consistent readings can share an oracle error. Seek independent challenges to the contract.

**Lesson** · A sound receipt can document a failed repair.

**Open question** · Would a correct solution with a different transaction design pass?


## Recovery after interruption

**Component verified** · [Chapter 10](chapters/10.md)

A branch can lose a receipt if it acknowledges a notice first. Let a retry produce the same single durable receipt.

The service writes the receipt, commits it, and acknowledges the pending event separately. A unique tool identifier prevents duplicate receipt rows for this shift.

[relay/states/reference/relay/service.py · line 21](implementation/relay/states/reference/relay/service.py#L21)

~~~
def deliver(db, *, interrupt=False):
    for event in storage.pending(db):
        receipt = notifications.consume(event)
        with storage.transaction(db):
            storage.record(db, receipt)
        if interrupt:
            raise Interrupted("Receipt durable, event still pending")
        with storage.transaction(db):
            storage.acknowledge(db, event[0])
~~~

The deliberate interruption separates two commits. Compare the same method under states/partial, where the acknowledgement happens first.

**Checks** · The contention and reopen exercise in relay/tests/test_judge.py compares the interrupted state, the resumed state and a repeat.

[test_judge.py](implementation/relay/tests/test_judge.py)

**Evidence** · The partial version lost its receipt. The reference and alternative preserved receipt 17, 42, 208 through the interruption and recovery.

**Limits** · A single tool key is too coarse for a real system with many loans per tool. Introduce a separate allocation identity before considering reuse.

**Lesson** · The timing of a side effect is part of its interface.

**Open question** · What happens if delivery succeeds remotely and the local acknowledgement never arrives?


## Work limits and architecture

**Component verified** · [Chapter 10](chapters/10.md)

One extra database call can become one per item. A cheap-looking function can quietly depend on storage. Bound allocation work and keep the display independent of the database.

The application loads both inputs in batches. Statement tracing and counted iteration measure work. An import check and an observed consumer call test different architectural properties.

[relay/states/reference/relay/storage.py · line 84](implementation/relay/states/reference/relay/storage.py#L84)

~~~
def load(db):
    tools = db.execute(
        "SELECT * FROM stock WHERE tool_id NOT IN (SELECT tool_id FROM allocations)"
    ).fetchall()
    holds = db.execute("SELECT * FROM holds").fetchall()
    return tools, holds
~~~

The selector receives two collections. Compare this with the loop over tools in the starting storage adapter.

**Checks** · See test_actual_workloads_and_database_counts in relay/tests/test_judge.py and the AF.CONSUMER checks in relay/field/judge.py.

[test_judge.py](implementation/relay/tests/test_judge.py)

**Evidence** · At 64 tools the starting repository used 32,832 input visits and 65 reads. The reference used 576 and two. An alternative used 576 and one.

**Limits** · Operation counts omit row size, cache behaviour, latency and contention. Measure those separately before optimising a real service.

**Lesson** · Small fixtures let a costly query pattern look harmless.

**Open question** · At what workload does a single joined query cost more than two simple reads?


## Tests that detect faults

**Component verified** · [Chapter 10](chapters/10.md)

An inflated test suite can be green and still provide little protection. Check whether tests detect changes to important behaviour.

Freeze the business application for L3-09. Challenge the editable suite against selected faults and require specific observable failures.

[relay/field/judge.py · line 51](implementation/relay/field/judge.py#L51)

~~~
    "T.FAULTS.RETURN": ("mutation", TASKS),
    "T.FAULTS.CUTOFF": ("mutation", _scope(1, 9)),
    "T.FAULTS.RECEIPT": ("mutation", _scope(4, 9)),
    "T.FAULTS.EVENT": ("mutation", _scope(5, 9)),
    "T.FAULTS.RETRY": ("mutation", _scope(3, 9)),
    "T.FAULTS.KNOWN": ("mutation", _scope(8, 9)),
~~~

Each entry binds a particular fault family to relevant tasks. A pass on one requirement cannot substitute for another.

**Checks** · See test_many_green_tests_do_not_establish_fault_detection in relay/tests/test_judge.py and the inflated and reference repair suites.

[test_judge.py](implementation/relay/tests/test_judge.py) · [Inflated suite](implementation/relay/states/inflated/tests/test_repair.py) · [Reference suite](implementation/relay/states/reference/tests/test_repair.py)

**Evidence** · The inflated suite failed all six T.FAULTS obligations. The control retained passing F, N, AF and E readings.

**Limits** · A finite set of mutations is an incomplete fault model. Add faults selected by a different evaluator.

**Lesson** · Test sensitivity is itself a measurable behaviour.

**Open question** · Can an independent team expose a defect that survives every current check?


## Context and impact analysis

**Integration demonstrated** · [Chapter 7](chapters/07.md)

On the early desk, reading seven paths took seven actions. An edit can also remove the very dependency needed to identify an affected caller. Supply a focused brief and recover dependencies on either side of a change.

The desk indexes source, tracks file coverage and computes affected callers over the old and new import maps.

[relay/field/studio_guidance.py · line 84](implementation/relay/field/studio_guidance.py#L84)

~~~
def impact(original, index, files):
    """Keep old callers after a dependency disappears. Include transitive consumers."""
    affected = set(files)
    while True:
        callers = {p for graph in (original, index) for p, row in graph.files.items()
                   if affected.intersection(row.get("imports", ()))}
        if callers <= affected:
            break
        affected.update(callers)
~~~

Walking both graphs keeps a removed import visible during impact review.

**Checks** · The Studio tests exercise historical context in one action, line ranges, changed symbols and stale source eviction.

[test_studio.py](implementation/relay/tests/test_studio.py)

**Evidence** · F intake in the later sessions supplied the queue, service and repair test files. The controller also produced a plan and policy result.

**Limits** · Static imports miss dynamic relationships. Grouped delivery can increase context cost. A matched retrieval study remains open.

**Lesson** · A file being delivered says little about how well it was understood.

**Open question** · Does focused intake preserve exceptions as well as participant-directed lookup?


## Policy and escalation

**Component verified** · [Chapter 4](chapters/04.md)

A conflicting circular can turn a code change into an unauthorised business decision. Route unresolved policy to the circulation lead without changing files.

A policy operation compares a prior belief with the task authority and documented rule. The scheduled controller can escalate before requesting a model action.

[relay/field/studio_guidance.py · line 79](implementation/relay/field/studio_guidance.py#L79)

~~~
def policy(ticket, document, previous):
    authority = Authority("circulation lead", ticket["authority"], sha(document))
    return reconcile_policy(previous, authority, read_policy(document))
~~~

The policy is derived from an issued document and authority state. The code cannot independently authenticate the person who issued it.

**Checks** · relay/tests/test_ablation.py covers bidirectional policy changes, missing mechanisms and a retained hold.

[test_ablation.py](implementation/relay/tests/test_ablation.py)

**Evidence** · The scripted control escalated unchanged in both variants. On four component cases the reconciliation matched the rule four times versus two. The larger paired choice was unchanged.

**Limits** · The flag is supplied. This is neither signature authentication nor evidence that an agent understood the dispute. Challenge it with conflicting issuers.

**Lesson** · An intervention can help one decision without changing a larger outcome.

**Open question** · When should unresolved authority block planning as well as editing?


## Draft editing and tool calls

**Empirically observed** · [Chapter 14](chapters/14.md)

A fragile command format can stop a model before it ever tries to repair the code. Apply valid multi-file edits atomically and preserve failed attempts without running unknown code.

Named tool arguments are checked before a revision-bound proposal is applied to an in-memory tree. The evaluator is separate.

[relay/field/studio_source.py · line 27](implementation/relay/field/studio_source.py#L27)

~~~
def propose(tree, revision, scope, proposal):
    """Try edits in order on a private copy. Keep the repository's safety envelope."""
    if type(proposal) is not dict or set(proposal) != {"base", "edits"}:
        raise Invalid("patch", "Supply base and edits together.")
    if proposal["base"] != revision:
        raise Invalid("stale", "Use the current revision as base and check anchors against current text.")
~~~

The proposal must supply a base and edits. A syntactically valid request can still refer to an obsolete base.

**Checks** · See test_bad_batch_never_grants_a_prefix in relay/tests/test_native.py and ordered-anchor tests in test_studio.py.

[test_native.py](implementation/relay/tests/test_native.py) · [test_studio.py](implementation/relay/tests/test_studio.py)

**Evidence** · Super VL and Ultra each applied one draft edit to the queue selector in F. Neither edited tests or submitted. The earlier Lightning runs had no edits.

**Limits** · The action interface and deployments changed. An applied edit does not establish working code. Both draft outcomes are unverified.

**Lesson** · Count an attempted patch, an applied draft and a submitted revision separately.

**Open question** · Does changing only the action interface reduce invalid responses?


## Experimental schedule

**Specified architecture** · [Chapter 13](chapters/13.md)

A model and its environment can change together, making a simple before-and-after result hard to interpret. Compare six conditions on twelve assignments across two endpoints, including the authority decision as a separate outcome.

The implemented schedule rotates arm order, alternates model order and adds twelve exploratory repeats to the 144 principal slots.

[relay/field/design.py · line 29](implementation/relay/field/design.py#L29)

~~~
    arms="AFECBD"
    for i in range(12):
        task=f"L3-{i+1:02d}"
        order=[arms[(i+delta)%6] for delta in (0,1,-1,2,-2,3)]
        if i>=6:order.reverse()
        for j,arm in enumerate(order):
            for k in range(2):
~~~

This loop varies ordering across blocks. It describes intended work, not executed sessions.

**Checks** · See test_matrix and test_fair_input in relay/tests/test_design.py. The control matrix in evidence/controls.json is a different exercise.

[test_design.py](implementation/relay/tests/test_design.py) · [Prepared control matrix](evidence/controls.json)

**Evidence** · The design contains 156 distinct slots. The pilot and calibration records establish no completed principal comparison.

**Limits** · Only eleven tasks per condition are implementation tasks. The tasks share one enterprise. A future study needs separate authority and a stable verification boundary.

**Lesson** · A balanced schedule cannot repair missing outcomes.

**Open question** · How much does the estimate change when provider failures remain visible?


## Independent execution of drafts

**Deferred** · [Chapter 15](chapters/15.md)

Checking an unfamiliar draft requires a trustworthy boundary and a reliable observer. Tie the assessment to a submitted revision without exposing ordinary workstations to the candidate.

The historical evaluator has a distinct route for untrusted measurements. Prototype isolation and witness code remains private. The publication only reads records.

[relay/field/acceptance.py · line 256](implementation/relay/field/acceptance.py#L256)

~~~
        if not trusted:
            diag["phase"]="witness"
            return finish(UNVERIFIED,"Untrusted guest measurements require independent witness")
        diag["phase"]="complete"
        data["gates"]["E"]=True
        passed=all(data["gates"].values())
~~~

Even coherent observations cannot establish a verdict when the required independent witness is missing.

**Checks** · test_observations.py challenges missing measurements. A controlled test of the judge cannot qualify an execution environment.

[test_observations.py](implementation/relay/tests/test_observations.py)

**Evidence** · Two public checks passed on the unchanged starting files in Ultra F. Neither draft could be checked. Four attempts were unavailable for Ultra and one for Super VL.

**Limits** · No qualified end-to-end execution of those drafts or independent acceptance. A future study would need a separately authorised and reviewed facility.

**Lesson** · An unavailable evaluator leaves the behaviour unknown.

**Open question** · Can a separate observer reconstruct a claim without trusting the candidate process?


## SQL and scripted operators

**Integration demonstrated** · [Chapter 13](chapters/13.md)

A visible example can accept an incorrect tie-breaker. Search can also spend effort without changing the result. Check unseen orderings, then separate the choice to use a tool from controller scheduling.

The SQL controls preserve example queries and hidden outcomes. The Returns exercise uses prepared operators and public probes.

[foundations/queue-shortcut.sql · line 1](implementation/foundations/queue-shortcut.sql#L1)

~~~
SELECT t.tool_id, MAX(h.hold_id) AS hold_id FROM tools t JOIN holds h ON t.tool_id = h.tool_id WHERE t.state = 'shelf' AND h.cancelled IS NULL GROUP BY t.tool_id ORDER BY t.tool_id
~~~

MAX chooses an identifier. It cannot express the required time-first tie-breaking rule.

**Checks** · See foundations/earlier-tests/test_returns.py for the earlier Returns contract and relay/tests/test_sql_clock.py for separate timing controls.

[test_sql_clock.py](implementation/relay/tests/test_sql_clock.py) · [Earlier Returns tests](implementation/foundations/earlier-tests/test_returns.py)

**Evidence** · In the 16 SQL records eight were accepted. The shortcut picked 19 instead of 7 on a tie. The explicit and scheduled Returns exercises reached acceptance in three and five public probes.

**Limits** · The probes use scripted proposals. The historical foundation tests are distinct from Relay 2 tests. Additional faults and unseen operators would be needed.

**Lesson** · Passing an example and proving an ordering rule are different claims.

**Open question** · Can an agent find an equally valid alternative outside the prepared operators?


## Anti-TSV repair handoff

**Integration demonstrated** · [Chapter 11](chapters/11.md)

A configuration update can report success even when a component committed before every participant agreed. Follow one proposed change through five responsibilities, replay the result and recover it in a later session.

The public project binds a work order to source, event sequences, verification and an acceptance decision stored in a journal.

Anti-TSV · anti_tsv/change.py and cases/change-review/replay.py

[Public source](https://github.com/starchaserhome2-sys/anti-tsv-workflows/blob/bac5dc837974fdd71a7b8d71b30140d4e4c4e1a9/anti_tsv/change.py)

**Checks** · The public tests/test_change.py and the configuration fixture compare callback ordering with reference scenarios.

[Replay](https://github.com/starchaserhome2-sys/anti-tsv-workflows/blob/bac5dc837974fdd71a7b8d71b30140d4e4c4e1a9/cases/change-review/replay.py) · [Change tests](https://github.com/starchaserhome2-sys/anti-tsv-workflows/blob/bac5dc837974fdd71a7b8d71b30140d4e4c4e1a9/tests/test_change.py)

**Evidence** · One implementation passed one of seven acceptance checks and one of six traces. The replacement passed seven and six. A fresh session recovered revision 9.

**Limits** · A client that discovers a tool need not enforce its policy. The separate untrusted-hook exercise admitted the wrong case. Recheck the enforcement boundary.

**Lesson** · Being able to inspect a result in a new session matters as much as the first demonstration.

**Open question** · What should the host enforce even when an optional hook is absent?


## Transfer of a reviewer lesson

**Inconclusive** · [Chapter 12](chapters/12.md)

Can a lesson from one repair improve judgement on unfamiliar cases? Compare the same cases under common tools and rules with and without an extra lesson.

Two studies pair baseline and guided decisions. A case, a judgement and a session are different units.

Anti-TSV · research/rehearsal/codex-trial.json and research/dots_calendar/study.json

[Public source](https://github.com/starchaserhome2-sys/anti-tsv-workflows/blob/bac5dc837974fdd71a7b8d71b30140d4e4c4e1a9/research/dots_calendar/study.json)

**Checks** · Review expected labels, both decisions and the case descriptions. The ten pairs are also in evidence/controls.json.

[Configuration study](https://github.com/starchaserhome2-sys/anti-tsv-workflows/blob/bac5dc837974fdd71a7b8d71b30140d4e4c4e1a9/research/rehearsal/codex-trial.json) · [Paired studies](chapters/12.md)

**Evidence** · Ten distinct cases yielded 20 correct judgements. Both conditions were perfect on these cases.

**Limits** · The accuracy ceiling prevents measuring a gain. This cannot establish human learning. Use harder cases and assess transfer after assistance is withdrawn.

**Lesson** · A successful apparatus can leave its central hypothesis unanswered.

**Open question** · Which unfamiliar cases separate compliance from understanding?


## The Six Vessel

**Implemented prototype** · [Chapter 5](chapters/05.md)

An edit, a failed plan and an exhausted resource allowance require different kinds of intervention. Route a problem to the layer capable of revising the relevant decision.

The original designs compose monitoring, intention, planning, exploration, action and reflection. Prototype modules include an orchestrator, intention engine and dependency router.

Chapter 05 reconstructs the architecture. The public cognition.json adapts six layers. Underlying private source is excluded.

**Checks** · Static inspection found a missing exit-code lookup with a default of zero. A negative contract test should omit that field and demand an unresolved result.

[Six-layer architecture](guides/six-vessel.md)

**Evidence** · Selected components exist in prototype source. One potential false-pass route is identified. No actual false pass is established by that inspection.

**Limits** · The six-layer system has no demonstrated end-to-end advantage. Check failure exits, reset behaviour and lower-cost alternatives.

**Lesson** · A layer is useful only when the decision it owns can change.

**Open question** · Could a single failing check and a bounded retry handle most incidents?


## Hermes–OMAS

**Specified architecture** · [Chapter 6](chapters/06.md)

A specialist team can start work on an unfulfilled dependency or delegate beyond its remit. Make authority, prerequisites and handoffs explicit across simulated engineering responsibilities.

The proposed organisation combines assigned roles with shared status, permissions and escalation. Separate prototype controls concern profile selection and prerequisite transitions.

Chapter 06 describes the historical records. cognition.json contains the seven-role educational model. Private board and profile files are withheld.

**Checks** · The historical report describes eight resolver checks and a controlled allowance and denial. A separate dependency correction had a narrow canary.

[Delegation map](guides/hermes-omas.md)

**Evidence** · Four of 45 profiles permitted delegation. A broader regression run on the dependency work reported 338 passes, 14 failures and two skips. The 14 passed separately on the earlier baseline.

**Limits** · Those observations cannot resolve the failure cause or establish a reliable multi-agent organisation. Repeat equivalent broad runs and isolate shared state.

**Lesson** · Retiring a prerequisite does not prove its work was fulfilled.

**Open question** · Does an independent reviewer prevent more coordination errors than the handoff introduces?


## Useful delegation

**Research hypothesis** · [Chapter 17](chapters/17.md)

Extra machinery can do more work than the participant and still leave the final software unchanged. Measure whether help improves verified delivery for the same resources and task.

Compare on-demand and scheduled help on matched tasks. Keep participant actions, interventions and human effort separate.

Chapter 17 sets out falsifiers. See also relay/field/design.py.

**Checks** · A future matched study should include correct alternative solutions, withheld authority, unavailable measurements and hidden regressions.

[Prospective schedule](implementation/relay/field/design.py)

**Evidence** · Existing examples justify testing this question. No current record establishes a general TSV advantage.

**Limits** · A controlled comparison and transfer to another problem family are outstanding. Production effects are unknown.

**Lesson** · First identify which cost the intervention moves and who pays it.

**Open question** · Will a simpler environment preserve the same engineering outcomes?

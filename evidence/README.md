# What the experiments establish

**Ntshembho Mhlongo · Independent AI engineering research · Records through 15 December 2026**

Two hosted participants changed a queue selector. I have no verdict on either change. Two earlier reviewers got every case right without a lesson, and the reviewers given the lesson tied them. These are useful results for different reasons. The first exposes a missing measurement after an edit. The second exposes a measurement with no room for improvement.

I directed the questions, requirements, intervention design and acceptance criteria. AI assistants helped implement and test the apparatus, collect the records, reconcile the measurements and prepare this publication. The organisations and responsibilities in the exercises are simulated. This work has no independent peer-review claim.

## Find an observation

[All 15 transcripts](../sessions/README.md) · [Ultra at the edit](../sessions/orchestration-ultra-l3-01-f.md#request-6) · [Measurements and 42 supporting observations](findings.md) · [Experimental conditions](../guides/conditions.md)

Each transcript links to its own approved record. Each supporting observation below has a matching entry in the [findings](findings.md) with its sample, limitation and next question.

| File | Contents | Useful first question |
| --- | --- | --- |
| [observations.json](observations.json) | Twelve Relay assignments, six proposed conditions, 15 actual engineering sessions, supporting observations and request accounting | Which revision did a public check examine? |
| [controls.json](controls.json) | Paired Codex decisions, 16 SQL records, 33 signed-task reports, measured workloads and five assessment examples | Can the verifier distinguish a real fault from unavailable evidence? |
| [Anti-TSV implementation and studies](https://github.com/starchaserhome2-sys/anti-tsv-workflows) | Public implementation, native checks, client observations and assessor scorecards | What remains after the process that wrote the result has closed? |

The documents use the public Anti-TSV material corresponding to revision `bac5dc837974fdd71a7b8d71b30140d4e4c4e1a9`. See the [configuration decisions](https://github.com/starchaserhome2-sys/anti-tsv-workflows/blob/bac5dc837974fdd71a7b8d71b30140d4e4c4e1a9/research/rehearsal/codex-trial.json), [calendar scorecard](https://github.com/starchaserhome2-sys/anti-tsv-workflows/blob/bac5dc837974fdd71a7b8d71b30140d4e4c4e1a9/research/dots_calendar/study.json), [calendar checks](https://github.com/starchaserhome2-sys/anti-tsv-workflows/blob/bac5dc837974fdd71a7b8d71b30140d4e4c4e1a9/research/dots_calendar/evidence.json) and [client compatibility report](https://github.com/starchaserhome2-sys/anti-tsv-workflows/blob/bac5dc837974fdd71a7b8d71b30140d4e4c4e1a9/hosts/compatibility.md). The data here omit private prompts, participant replies, generated source, personal material and local operating records.

## 1 · Does a written lesson help another reviewer?

**11 December · Simulate Learning.** Two fresh Codex sessions per study requested GPT-6.2 Astra. The first received the baseline and the second received a lesson from an earlier repair. They judged the same five incidents within each study. The configuration cases asked about callbacks, payloads and rollback. The calendar cases asked whether observed coverage justified the reported decision. The outcome compared with the answer key was the choice to accept or hold.

| Study | Baseline | With lesson | Accept / hold in each condition | Public row IDs |
| --- | --- | --- | --- | --- |
| Configuration | 5/5 | 5/5 | 2 / 3 | `codex-1-baseline`, `codex-1-lesson` |
| Calendar | 5/5 | 5/5 | 3 / 2 | `codex-2-baseline`, `codex-2-lesson` |

There were ten distinct incidents, twenty judgements, four sessions and 24 completed MCP calls. The ten rows under `reviewerCases` preserve both decisions side by side. Each condition scored 10/10 across these cases. The result leaves no measurable accuracy gain. It cannot rule out a benefit on harder incidents, establish learning or separate session-order effects. I would add cases where the baseline makes mistakes and alternate which condition runs first. Session token reports include cached inputs. Never add the cached count to the reported input total.

## 2 · Can a tool hand work to another process?

**11 December · Anti-TSV.** Each record below answers a different interface question. A working integration can coexist with an inactive control.

| Record | Procedure and observation | Boundary and next question |
| --- | --- | --- |
| `tool-host`, `hermes-tool` | Deterministic drivers performed nine transitions through five roles in Codex and Hermes Agent. Both retrieved the same accepted dossier at revision 9 after reconnecting. | This exercises the host registries. Test simultaneous writers before inferring isolation. |
| `codex-skill`, `codex-hook` | The documented skill probe used an identifier supplied by the skill. A separate Codex profile marked the hooks untrusted. Both case openings reached the journal, including the deliberately different case. Zero audit rows. | Explicit skill invocation does not enforce scope. Registration, blocking and audit each need their own check. |
| `hermes-profile` | The skill was discovered. Hooks lacked consent and a model-backed attempt stopped before a tool call. | The registry handoff and an autonomous model turn are different claims. Verify profile readiness separately. |
| `antigravity-sdk`, `antigravity-acp` | An SDK loopback exercised two callback decisions. In another test a CLI model turn opened a case. Codex retrieved all 14 expected snapshot fields. A previous print-mode attempt timed out. | SDK callbacks provide no evidence of CLI hook loading. Check conflicts across clients next. |
| `calendar-tests`, `calendar-trace` | The archived code passed its 13 contemporary tests and failed 10 of 11 later cases. Maintained code passed all 24. One of ten paired calls changed its verdict under a controlled fault. | A green suite belongs to a source and a definition of coverage. Follow a caller that acts on the verdict. |

The handoff and calendar results have retained structured records. Skill discovery, trust, consent, SDK callback observations and the earlier timeout come from the project’s dated written reports. The hosts were not rerun for this publication.

## 3 · Can Benchline detect its own mistakes?

These are deterministic exercises, controlled failures or measurements of prepared software. There are **zero hosted model requests in these controls**. A row can summarise multiple related cases. The sample field specifies the unit.

| Find by ID | Design and recorded result | What I learned and would test next |
| --- | --- | --- |
| `sql-examples` | Four assignments with four variants each. Eight accepted. A queue shortcut passed the visible example but selected 19 where the tie required 7. | Keep order-sensitive held-out cases. Challenge the evaluator with a different correct query. |
| `diagnostics`, `sql-time` | Simulated timeout and worker failure had each allowed a second reply to determine a score. The correction retained unknown outcomes. An invalid query could still be repaired. In nine timer controls, separating startup from execution distinguished delays before and after dispatch. | Test interruption at each boundary. The timing exercise says little about future machine or service speed. |
| `returns-grid` | The same 3,888 operator combinations were checked under each of two expiry policies. In each set, four passed public examples and two passed every check. | The finite search exposes false confidence. Extend the recovery cases beyond a single restart. |
| `operator-e`, `operator-f` | With prepared proposals, explicit search used three probes and scheduled search used five. Both decisions were accepted. | The search space and proposal order could explain the difference. Vary both before drawing a scheduling conclusion. |
| `repair-validity` | An induced outage erased the first assessment. The revised rule preserved final acceptance and withheld repair credit. | A verified final outcome can coexist with unknown improvement. Check every dependent comparison. |
| `scripted-shift`, `budget` | Six prepared trajectories reached an accepted revision after repair. A different scripted pair stopped with no edit after ten simulated requests in E and nine in F. | The scripts test reachable paths and resource limits. Probe what happens when assistance consumes the opportunity to act. |
| `matrix`, `workcounts` | Three prepared variants on each of eleven signed assignments. Twenty-one reports show no failed checks. At 64 tools the partial solution used 576 visits and 65 database reads against limits of 1,152 and six. | One resource can improve while another exceeds its limit. Measure both and challenge valid alternatives. |
| `tests-only`, `current-proof`, `null-snapshot` | Two weak suites missed the same six faults. A stale result withheld all gates. Three malformed observations that had passed now leave mandatory evidence unknown. A recorded rollback defect still fails. | Test missing nested data and incorrect-but-complete records separately. A replay of a captured result is distinct from a fresh execution. |
| `authority`, `policy` | Both authority variants escalated without edits, but the actor changed. Policy reconciliation corrected two stale assumptions in four component pairs. The same revision won the separate integrated selection with and without the mechanism. | Ask when a local difference changes a downstream decision. Keep automatic referrals separate from participant judgement. |

The `matrix` in the controls file describes prepared variants, not the proposed hosted campaign. L3-10 requires an authority decision and has no implementation row. In `assessment`, `null` means unavailable. In particular, the stale proof does not establish five software failures.

## 4 · What could a hosted participant actually do?

**14 December · OpenRouter.** The metadata-only rows `route-privacy` and `route-status` preserve the retention conflict and nonzero endpoint status that stopped admission. Public metadata could rule out a route under my criteria. It could not establish account behaviour, a final charge or a reason for the status. Any future admission would need fresh evidence.

**15 December · NVIDIA NIM.** Every hosted engineering assignment below is L3-01. The original desk permitted one path per read. Later interfaces added grouped retrieval, changed command formats and then used native functions and scheduled work. The supervised task remained the cutoff. No principal comparison or repeat trial was run.

| Series | Engineering sessions | Engineering requests | Diagnostics | With usage / all requests | Known input / output tokens |
| --- | --- | --- | --- | --- | --- |
| Lightning and Bolt | 7 | 58 | 2 | 58 / 60 | 254,246 / 952 |
| Super VL and Ultra | 8 | 41 | 9 | 48 / 50 | 330,527 / 119,930 |

- **Connectivity and rejection.** `stage-A` is the exact Lightning echo. `bolt-f` and `bolt-diagnostic` received HTTP 400. Neither has a verifiable model action. Five further Bolt conditions remained unrun. Test request compatibility before assigning an engineering task.
- **Single-file exploration.** `lightning-a` through `lightning-f` contain 42 reads, four listings, eight searches and three malformed search responses. In A, B and D a parse failure stopped the session. C, E and F exhausted ten requests. Measure whether grouped retrieval helps without changing the other treatments.
- **Endpoint identity.** Two of nine later diagnostics failed strict response-label checks. Seven narrow challenges passed. The public Super VL name describes the requested endpoint. Checkpoint equivalence remains unresolved. Retain the mismatch when interpreting later data.
- **Grouped reads, line commands and functions.** Six A sessions exposed invalid edit formats, repeat reads, a dispatch of uncertain delivery, an HTTP 503 response and verification requests that could not run. Even the five valid native calls in Ultra A left the source untouched. Hold the interface fixed in a future comparison.
- **Automatic assistance.** `orchestration-super-l3-01-f` changed the queue on turn two. `orchestration-ultra-l3-01-f` changed it on turn six. The controller attempted a check after each edit. Neither check ran. Ultra made three more requests to check the changed draft without an execution result. Neither session submitted. A matched E/F study would be needed to isolate scheduling.

The **41** later engineering requests account for 329,605 known input and 119,727 known output tokens. All nine diagnostics supplied usage, adding 922 input and 203 output. The unresolved dispatch and the 503 have unknown usage. There is no valid denominator for cost per accepted implementation.

## Read a trace

- `sessions` contains one row per engineering attempt. `studies` contains the diagnostics and other experiments. `study` identifies the procedure. `condition` only means A–F in an experiment that specifies those conditions. `phase` distinguishes calibration from exploration. The two generations of the desk are different.
- `date` and `startUTC` give the start of a session. Control rows with month precision identify the period represented by the records. `seconds` includes service and tool time. `firstEditSeconds` includes the controller work through the end of the edit turn.
- In `events`, positive `step` values count dispatches. Step zero records automatic intake where present. `controller` lists scheduled operations. A warning from the common progress rule is distinct from an automatic operation. `elapsedSeconds` is available for later participant steps. A repeat may be perfectly valid.
- `check` identifies the revision, whether a public check ran and the result. `editedChecks` counts attempts on a draft, including unavailable ones. `executedChecks` counts completed public checks on any revision. A `null` decision means no independent verdict. `edits` counts applied changesets, not proposals.
- `metered` counts requests with usage. `input` and `output` are known provider-reported subtotals. A missing receipt remains unknown. The public data do not estimate price, recover private text or authenticate model identity.

## Recalculate the later series

This optional Python example reads only the public JSON in this directory. The website needs no interpreter.

```python
import json
from pathlib import Path

data = json.loads(Path("observations.json").read_bytes())
runs = [r for r in data["sessions"] if r["model"] in {"Super VL", "Ultra"}]
diag = [r for r in data["studies"] if r["study"] == "Endpoint diagnostics"]
turns = [e for r in runs for e in r["events"] if e["step"] > 0]
known = [r for r in turns + diag if r["input"] is not None]
assert (len(runs), len(turns), len(diag), len(known)) == (8, 41, 9, 48)
assert sum(r["input"] for r in known) == 330527
assert sum(r["output"] for r in known) == 119930
assert sum(e["kind"] == "patch" for e in turns) == 2
assert sum(r["submissions"] for r in runs) == 0
checks = [e["check"] for e in turns if "check" in e]
assert len(checks) == 9
assert sum(c["ran"] and c["passed"] for c in checks) == 2
drafts = [c for c in checks if c["revision"] == "draft"]
assert len(drafts) == 5 and all(not c["ran"] for c in drafts)
```

For publication, the local reconciliation checked 729 linked records in 26 chronological journals, compared retained terminal digests where present, matched request reservations to receipts and checked the published totals against the earlier exports. The example above independently tests the arithmetic available to a reader. The public projection cannot reproduce a private journal, execute a withheld participant change or certify the identity of an external service.

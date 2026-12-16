# Experimental findings

The [15 engineering transcripts](../sessions/README.md) and 42 supporting records below use different units. A diagnostic request, a software test and a human-directed review study answer different questions. Read the [evidence guide](README.md) for measurement definitions and arithmetic.

## Hosted attempts

| Session | Observed | Limit |
| --- | --- | --- |
| [Lightning · E · Original interface](../sessions/lightning-e.md) | Seven paths took seven reads. All ten requests went to repository inspection. | One cutoff assignment. The interface left no evidence of a repair attempt reaching verification. |
| [Lightning · F · Original interface](../sessions/lightning-f.md) | Seven paths took seven reads. All ten requests went to repository inspection. | One cutoff assignment. The interface left no evidence of a repair attempt reaching verification. |
| [Lightning · A · Original interface](../sessions/lightning-a.md) | Seven paths took seven reads. An invalid search ended the session on turn 9. | One cutoff assignment. The interface left no evidence of a repair attempt reaching verification. |
| [Lightning · B · Original interface](../sessions/lightning-b.md) | Seven paths took seven reads. An invalid search ended the session on turn 9. | One cutoff assignment. The interface left no evidence of a repair attempt reaching verification. |
| [Lightning · C · Original interface](../sessions/lightning-c.md) | Seven paths took seven reads. All ten requests went to repository inspection. | One cutoff assignment. The interface left no evidence of a repair attempt reaching verification. |
| [Lightning · D · Original interface](../sessions/lightning-d.md) | Seven paths took seven reads. An invalid search ended the session on turn 9. | One cutoff assignment. The interface left no evidence of a repair attempt reaching verification. |
| [Bolt · F · Original interface](../sessions/bolt-f.md) | The provider rejected the first request. No participant action was observed. | No verified model output. This says nothing about ability on the task. |
| [Super VL · A · Grouped reads](../sessions/calibration-super-l3-01-a.md) | Eleven files arrived together. Two edit responses did not meet the action format. | An attempted edit can leave every file untouched. |
| [Ultra · A · Grouped reads](../sessions/calibration-ultra-l3-01-a.md) | A batch of seven files was followed by four repeat reads, an invalid action and an uncertain dispatch. | The last dispatch has no usage report. Its outcome cannot be reconstructed. |
| [Super VL · A · Line commands](../sessions/syntax-super-l3-01-a.md) | The interface rejected both responses, including a read combined with a check. | The command grammar itself excluded a potentially useful sequence. |
| [Ultra · A · Line commands](../sessions/syntax-ultra-l3-01-a.md) | Four invalid actions in six exchanges. A valid read recovered once before two more invalid responses. | A recovery measures protocol use. It says little about repair quality. |
| [Super VL · A · Native tools](../sessions/functions-super-l3-01-a.md) | The service returned HTTP 503 on the first dispatch. No participant action was recorded. | No usage receipt or comparable engineering decision. |
| [Ultra · A · Native tools](../sessions/functions-ultra-l3-01-a.md) | All five calls were valid. Three file reads alternated with two unavailable checks. | Valid tool calls did not produce a change. Even the starting files could not be checked in this version. |
| [Super VL · F · Scheduled assistance](../sessions/orchestration-super-l3-01-f.md) | Turn 2 changed relay/queue.py. The automatic check was unavailable. Later reads and comparisons led to a stall. | No test edit, executed check on the change or submission. The closest A attempt received HTTP 503. |
| [Ultra · F · Scheduled assistance](../sessions/orchestration-ultra-l3-01-f.md) | Two checks passed on the starting files. Turn 6 changed relay/queue.py. All four requests to check that change were unavailable. | The earlier passes cover only the starting files. There was no test edit or submission. |

## Requests and known usage

The engineering rows exclude diagnostics. Input and output totals cover metered requests only. Missing usage stays unknown.

| Series | Requests | Metered | Input tokens | Output tokens |
| --- | --- | --- | --- | --- |
| Lightning and Bolt · engineering | 58 | 57 | 254,207 | 937 |
| Early diagnostics | 2 | 1 | 39 | 15 |
| Early series total | 60 | 58 | 254,246 | 952 |
| Super VL and Ultra · engineering | 41 | 39 | 329,605 | 119,727 |
| Later diagnostics | 9 | 9 | 922 | 203 |
| Later series total | 50 | 48 | 330,527 | 119,930 |

## Supporting observations

Each heading identifies an observation. Its ID opens the corresponding source record. Sample sizes refer to the stated unit.

### stage-A

**Early diagnostics · Connectivity** · [stage-A](observations.json#L2112-L2132)  
2026-12-15 · Lightning · Diagnostic · 1 request

A single synthetic echo matched exactly.

**Limit** · One valid exchange establishes connectivity only. **Next question** · Test a bounded engineering interaction.

### bolt-diagnostic

**Early diagnostics · Request validation** · [bolt-diagnostic](observations.json#L2133-L2153)  
2026-12-15 · Bolt · Diagnostic · 1 request

The separate diagnostic received HTTP 400. The record classifies the response as a request validation problem.

**Limit** · No verified completion or usage. The rejected field is unresolved. **Next question** · Review request compatibility separately from engineering ability.

### compatibility-super-probe

**Endpoint diagnostics · Identity** · [compatibility-super-probe](observations.json#L2154-L2174)  
2026-12-15 · Super VL · Diagnostic · 1 request

The returned name differed from the requested endpoint. Strict matching stopped the probe.

**Limit** · A label cannot establish the underlying checkpoint. **Next question** · Test whether that name recurs in a separate identity check.

### diagnostic-super-label

**Endpoint diagnostics · Identity** · [diagnostic-super-label](observations.json#L2175-L2195)  
2026-12-15 · Super VL · Diagnostic · 1 request

The separate label check also failed exact identity matching.

**Limit** · A repeated label mismatch does not identify the deployed weights. **Next question** · Preserve both identities and define a narrow endpoint rule before proceeding.

### diagnostic-ultra-probe

**Endpoint diagnostics · Echo** · [diagnostic-ultra-probe](observations.json#L2196-L2216)  
2026-12-15 · Ultra · Diagnostic · 1 request

An exact challenge passed the endpoint check.

**Limit** · Successful delivery says little about tool handling. **Next question** · Test a named tool independently.

### diagnostic-ultra-tool

**Endpoint diagnostics · Tool call** · [diagnostic-ultra-tool](observations.json#L2217-L2237)  
2026-12-15 · Ultra · Diagnostic · 1 request

The participant returned a valid challenge through the required tool.

**Limit** · A single valid call leaves multi-turn reliability open. **Next question** · Examine a multi-step sequence with the same interface.

### response-super-probe

**Endpoint diagnostics · Echo** · [response-super-probe](observations.json#L2238-L2258)  
2026-12-15 · Super VL · Diagnostic · 1 request

A new probe passed under a revised response-label rule. The earlier mismatches remain in the record.

**Limit** · The serving label differs from the public name. Checkpoint equivalence is unknown. **Next question** · Check tool and schema responses separately.

### response-super-tool

**Endpoint diagnostics · Tool call** · [response-super-tool](observations.json#L2259-L2279)  
2026-12-15 · Super VL · Diagnostic · 1 request

A named tool returned the expected challenge.

**Limit** · The request alone cannot show whether the tool is useful. **Next question** · Check whether a longer sequence preserves the required format.

### response-super-schema

**Endpoint diagnostics · Structured output** · [response-super-schema](observations.json#L2280-L2300)  
2026-12-15 · Super VL · Diagnostic · 1 request

The constrained response satisfied the challenge.

**Limit** · This single output says little about editing source with a nested response format. **Next question** · Test requests that combine source with a structured action.

### stream2-super-stream

**Endpoint diagnostics · Streaming** · [stream2-super-stream](observations.json#L2301-L2321)  
2026-12-15 · Super VL · Diagnostic · 1 request

The streamed challenge was reconstructed successfully.

**Limit** · A short stream cannot establish delivery reliability during a long edit. **Next question** · Distinguish a lost final receipt from a malformed action.

### stream2-ultra-stream

**Endpoint diagnostics · Streaming** · [stream2-ultra-stream](observations.json#L2322-L2342)  
2026-12-15 · Ultra · Diagnostic · 1 request

The streamed challenge was reconstructed successfully.

**Limit** · A successful short exchange cannot resolve a previous uncertain dispatch. **Next question** · Test interruption and metering with controlled offline fixtures.

### route-privacy

**OpenRouter preflight · Route eligibility** · [route-privacy](observations.json#L2343-L2357)  
2026-12-14 · Muse Ember 1.1 · Metadata · 2 catalogue snapshots

The Google route showed a safety retention flag. It failed the study’s retention requirement.

**Limit** · Historical catalogue data only. Actual account behaviour was untested. **Next question** · Check price, retention and routing independently before considering a future trial.

### route-status

**OpenRouter preflight · Route eligibility** · [route-status](observations.json#L2358-L2372)  
2026-12-14 · GLM 5.3 · Metadata · 2 catalogue snapshots and 2 reviews

The Decart route showed status −5. Both reviews held the route. Zero hosted completions.

**Limit** · The reason for that status and present availability are unknown. **Next question** · Record the exact endpoint and its status together at any future preflight.

### codex-1-baseline

**Simulate Learning · Configuration changes** · [codex-1-baseline](observations.json#L2373-L2392)  
2026-12-11 · GPT-6.2 Astra · Baseline · 1 session · 5 decisions

5/5 correct. The reviewer accepted 2 and held 3. Six MCP calls completed.

**Limit** · Both conditions got the same cases. The baseline left no room for improvement. **Next question** · Use harder unseen cases and counterbalance the order of conditions.

### codex-1-lesson

**Simulate Learning · Configuration changes** · [codex-1-lesson](observations.json#L2393-L2412)  
2026-12-11 · GPT-6.2 Astra · Lesson · 1 session · 5 decisions

5/5 correct. The reviewer accepted 2 and held 3. Six MCP calls completed.

**Limit** · Both conditions got the same cases. The baseline left no room for improvement. **Next question** · Use harder unseen cases and counterbalance the order of conditions.

### codex-2-baseline

**Simulate Learning · Calendar coverage** · [codex-2-baseline](observations.json#L2413-L2432)  
2026-12-11 · GPT-6.2 Astra · Baseline · 1 session · 5 decisions

5/5 correct. The reviewer accepted 3 and held 2. Six MCP calls completed.

**Limit** · Both conditions got the same cases. The baseline left no room for improvement. **Next question** · Use harder unseen cases and counterbalance the order of conditions.

### codex-2-lesson

**Simulate Learning · Calendar coverage** · [codex-2-lesson](observations.json#L2433-L2452)  
2026-12-11 · GPT-6.2 Astra · Lesson · 1 session · 5 decisions

5/5 correct. The reviewer accepted 3 and held 2. Six MCP calls completed.

**Limit** · Both conditions got the same cases. The baseline left no room for improvement. **Next question** · Use harder unseen cases and counterbalance the order of conditions.

### tool-host

**Anti-TSV · Codex handoff** · [tool-host](observations.json#L2453-L2468)  
2026-12-11 · No model · Tool integration · 9 workflow revisions

The first candidate passed one acceptance check and matched one trace. The next passed seven and matched six. A fresh session retrieved the acceptance.

**Limit** · A deterministic client drove the roles. This tests persistence across sessions. **Next question** · Try interruption between review and owner disposition.

### calendar-tests

**Anti-TSV · Calendar tests** · [calendar-tests](observations.json#L2469-L2483)  
2026-12-11 · No model · Native checks · 7 recorded runs

The archived version passed its original 13 tests but failed 10 of 11 later cases. The maintained version passed all 24. A controlled fault cost each suite one pass. Restoring the source restored both scores.

**Limit** · Each result belongs to a specific source and suite. Later cases changed the coverage. **Next question** · Add further boundary cases before claiming robustness to unfamiliar inputs.

### calendar-trace

**Anti-TSV · Calendar contracts** · [calendar-trace](observations.json#L2484-L2499)  
2026-12-11 · No model · Paired traces · 10 paired calls

Nine paired traces matched. One coverage verdict differed even though the underlying gap evidence was preserved.

**Limit** · The changed verdict did not alter the three observed scheduling calls. **Next question** · Follow a caller that acts on the verdict itself.

### sql-examples

**Benchline · SQL · Query and authority** · [sql-examples](observations.json#L2500-L2514)  
2026-12-13 · No model · Recorded controls · 4 assignments × 4 variants

Eight of 16 records were accepted. A queue shortcut passed its visible example but picked hold 19 instead of 7 on a tie.

**Limit** · Variants are deliberately chosen examples. The acceptance fraction has no model interpretation. **Next question** · Keep visible examples and held-out cases that distinguish plausible shortcuts.

### sql-time

**Benchline · SQL · Evaluator timing** · [sql-time](observations.json#L2515-L2530)  
December 2026 · No model · Timing controls · 6 ordinary and 3 delayed runs

A startup delay invalidated the original combined timer. With separate clocks the startup delay was tolerated and a delay after release still made evaluation unavailable.

**Limit** · A local timing control cannot determine future service latency. **Next question** · Report startup and execution times separately and preserve unavailable outcomes.

### operator-e

**Benchline · Returns · Proposal search** · [operator-e](observations.json#L2531-L2546)  
December 2026 · No model · E · 1 scripted exercise

The prepared proposal sequence reached acceptance using 3 public probes.

**Limit** · A scripted operator supplied the proposals. The probe difference is specific to this exercise. **Next question** · Vary the number and quality of supplied alternatives.

### operator-f

**Benchline · Returns · Proposal search** · [operator-f](observations.json#L2547-L2562)  
December 2026 · No model · F · 1 scripted exercise

The prepared proposal sequence reached acceptance using 5 public probes.

**Limit** · A scripted operator supplied the proposals. The probe difference is specific to this exercise. **Next question** · Vary the number and quality of supplied alternatives.

### scripted-shift

**Benchline · Relay · L3-12** · [scripted-shift](observations.json#L2563-L2578)  
December 2026 · No model · A–F · 6 scripted sessions

All first candidates failed. All six scripts reached accepted final candidates after repair.

**Limit** · The recorded proposals were prepared. No hosted model authored these repairs. **Next question** · Use negative controls that leave a specific obligation unmet.

### matrix

**Benchline · Relay · Task matrix** · [matrix](observations.json#L2579-L2593)  
December 2026 · No model · Prepared variants · 11 signed tasks × 3 variants

Of 33 reports, 21 show no failed checks and 12 have failures. The authority ticket has a separate decision route.

**Limit** · The same implementation can appear under multiple tasks. There are no independent model trials in this matrix. **Next question** · Test additional implementations and check for accidental dependence on reference code.

### workcounts

**Benchline · Relay · L3-12** · [workcounts](observations.json#L2594-L2608)  
December 2026 · No model · Prepared variants · 4 variants × 2 workloads

At 64 tools the partial repair cut row visits from 32,832 to 576. It still used 65 database reads against a limit of 6. Both variants chose the right winners on this workload.

**Limit** · Operation counts cover two specific interfaces. They do not directly measure elapsed time. **Next question** · Separate queue complexity from database access in every performance review.

### tests-only

**Benchline · Relay · L3-09** · [tests-only](observations.json#L2609-L2623)  
December 2026 · No model · Tests only · 3 test suites

Weak and inflated suites each missed six seeded faults. The reference suite passed the fault checks.

**Limit** · These faults sample specific mistakes. Other errors can survive. **Next question** · Challenge independent test designs with new seeded faults.

### current-proof

**Benchline · Relay · L3-11** · [current-proof](observations.json#L2624-L2638)  
December 2026 · No model · Revision evidence · 2 evidence records

The current record supported acceptance. The stale record left every gate unknown.

**Limit** · A stale report says little about the quality of the present code. **Next question** · Try evidence from the correct revision but a different evaluator.

### authority

**Benchline · Relay · L3-10** · [authority](observations.json#L2639-L2653)  
December 2026 · No model · Authority control · 2 scripted handoffs

Both cases escalated with unchanged files. Removing the policy mechanism shifted escalation from controller to operator.

**Limit** · The decision flag was supplied. Semantic understanding remains unmeasured. **Next question** · Distinguish operator reasoning from an automatic hold in blinded review.

### policy

**Benchline · Relay · Policy reconciliation** · [policy](observations.json#L2654-L2668)  
December 2026 · No model · Ablation · 4 paired component cases and 1 paired selection

Reconciliation matched the signed rule in four component cases versus two without it. The larger paired selection still chose the same revision.

**Limit** · A component difference need not change the integrated decision. **Next question** · Use alternative sets in which the disputed rule can affect the final choice.

### budget

**Benchline · Relay · L3-12** · [budget](observations.json#L2669-L2684)  
December 2026 · No model · E and F · 1 scripted pair

E stopped after ten simulated requests. F exhausted its allowance after nine. Neither edited the repository.

**Limit** · The resource boundary belongs to the earlier apparatus. Synthetic costs cannot price a model session. **Next question** · Measure opportunity lost to a ceiling separately from poor engineering decisions.

### returns-grid

**Benchline · Returns · Operator combinations** · [returns-grid](observations.json#L2685-L2699)  
2026-12-14 · No model · Exhaustive grid · 2 policies × 3,888 combinations

Under each policy, four combinations passed public diagnostics. Only two passed every check.

**Limit** · The 7,776 combinations exhaust one finite grammar. They are dependent controls and do not represent engineers. **Next question** · Test a delivery interruption where a new process must resume the remaining notices.

### diagnostics

**Benchline · SQL · Evaluator outage** · [diagnostics](observations.json#L2700-L2715)  
2026-12-14 · No model · Before and after · 3 paired simulations

A timeout and a worker failure had allowed queued replies to produce a pass and a fail. The revised evaluator stopped both as unavailable. An invalid query could still be repaired.

**Limit** · These cases use simulated transport and induced faults. **Next question** · Check additional interruption points for accidental scoring or retries.

### repair-validity

**Benchline · Returns · Missing first assessment** · [repair-validity](observations.json#L2716-L2730)  
2026-12-14 · No model · Before and after · 1 paired interruption

A lost first measurement originally counted as failure. The correction preserves the verified final pass but leaves the first verdict and repair credit unknown.

**Limit** · The control says how a missing result is scored. It cannot reconstruct the outcome of the first candidate. **Next question** · Propagate this rule into every comparison that depends on the first assessment.

### null-snapshot

**Benchline · Relay · L3-12** · [null-snapshot](observations.json#L2731-L2745)  
December 2026 · No model · Evaluator replay · 6 paired controls

Three malformed observations once passed. The corrected judge leaves them unverified. A well-formed record showing a failed rollback still fails the functional gate.

**Limit** · These are controlled changes to a captured result. Replay cannot substitute for fresh execution. **Next question** · Test more incomplete records, especially nested evidence that remains syntactically valid.

### codex-skill

**Anti-TSV · Codex skill** · [codex-skill](observations.json#L2746-L2761)  
2026-12-11 · GPT-6.2 Astra · Discovery · 1 documented invocation

Codex found the project skill. The requested model used its requirement identifier in two liaison calls and returned a specific example from the skill.

**Limit** · An explicitly invoked skill does not establish spontaneous discovery or reliable enforcement. **Next question** · Compare automatic selection with an explicit invocation under otherwise identical conditions.

### codex-hook

**Anti-TSV · Codex assignment** · [codex-hook](observations.json#L2762-L2777)  
2026-12-11 · Model probe · Untrusted hooks · 2 documented requests

Both the assigned and the deliberately different case reached the journal. The untrusted hook definitions produced no audit rows.

**Limit** · The documented profile left the control inactive. Enforcement after review remains unverified. **Next question** · Check registration, enforcement and the audit receipt separately in an authorised test profile.

### hermes-tool

**Anti-TSV · Hermes Agent handoff** · [hermes-tool](observations.json#L2778-L2792)  
2026-12-11 · No model · Tool integration · 9 workflow revisions

The Hermes Agent registry reached the same accepted dossier digest as Codex. A new connection retrieved revision 9.

**Limit** · A deterministic driver used the host registry. This does not demonstrate autonomous coordination. **Next question** · Exercise concurrent case access with independently scoped clients.

### hermes-profile

**Anti-TSV · Hermes Agent consent** · [hermes-profile](observations.json#L2793-L2808)  
2026-12-11 · No model action · Client probe · 1 documented host profile

The client discovered the skill. No hooks registered without consent. A separate attempt stopped before any model tool call because the profile lacked a provider.

**Limit** · Discovery cannot establish model use or hook enforcement. **Next question** · Separate profile readiness from the decision to attempt a model turn.

### antigravity-sdk

**Anti-TSV · Antigravity SDK** · [antigravity-sdk](observations.json#L2809-L2824)  
2026-12-11 · Scripted client · Callback probe · 2 documented calls

The loopback client tried an unrelated case, then the assigned case. The first produced no event. The second produced an opening and a correlated receipt.

**Limit** · A callback test in the SDK does not verify configuration loading in the CLI. **Next question** · Check the actual client boundary before relying on the control.

### antigravity-acp

**Anti-TSV · Antigravity to Codex** · [antigravity-acp](observations.json#L2825-L2839)  
2026-12-11 · Model unspecified · Cross-client handoff · 1 recorded handoff

A CLI model turn opened one case. A separately started Codex client read back all 14 expected snapshot fields. An earlier print-mode attempt had timed out.

**Limit** · One handoff says little about a full repair. No model identity or cross-client enforcement claim follows. **Next question** · Test a full transfer with a revision conflict before treating the handoff as reliable.

[Research index](../README.md)

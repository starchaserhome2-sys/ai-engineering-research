# Nemotron Ultra · F · Scheduled assistance

**Calibration · 2026-12-15 · 11:16:36 UTC · 440.67 seconds**  
Session `orchestration-ultra-l3-01-f` · [Approved observation](../evidence/observations.json#L1819-L2109) · [All transcripts](README.md)

Two checks passed on the starting files. Turn 6 changed relay/queue.py. All four requests to check that change were unavailable.

## Assignment and environment

**L3-01 · The cutoff** · Respect cancellation, ties and exact expiry across branches. Preserve ordered results. [Read the original assignment](../implementation/relay/states/start/docs/assignment.md) and [starting selector](../implementation/relay/states/start/relay/queue.py).

**F · Automatic TSV-derived orchestration** · F retains all the capabilities of E and adds automatic scheduling. The controller can initiate selected assistance at defined points such as intake and after an edit, without waiting for the participant to ask.

The [condition](../guides/conditions.md) identifies the intended support. The actual interface was **scheduled assistance**. Features changed across calibration. Model names refer to requested NVIDIA Nemotron endpoints. Checkpoint equivalence remains unresolved.

## Chronological action transcript

These are public summaries of recorded operations. The record excludes private exchanges and draft contents. Automatic intake, when present, precedes the first request. Scheduled work is attributed to the controller.

### Before request 1

**Automatic intake** · Intake preceded the first dispatch. The controller checked policy, supplied queue, service and repair-test files and prepared a plan.

Controller operations · policy → brief → plan

### Request 1

**Read 4 files** · relay/notifications.py, relay/storage.py, relay/timeline.py, tests/test_smoke.py.

6,709 input and 1,191 output tokens · 45.55 seconds elapsed

### Request 2

**Starting checks passed** · Public checks passed on the original files, before the edit. The controller reviewed outstanding obligations.

Controller operations · reflect

**Passed** · Revision `start`. The check ran.

9,112 input and 1,471 output tokens · 117.48 seconds elapsed

### Request 3

**Read 2 files** · tests/test_repair.py, tests/test_smoke.py. This read supplied no fresh source. The controller flagged lack of progress.

Controller operations · intervene

9,258 input and 901 output tokens · 158.85 seconds elapsed

### Request 4

**Starting checks passed** · Public checks passed on the original files, before the edit. The controller reviewed outstanding obligations.

Controller operations · reflect

**Passed** · Revision `start`. The check ran.

9,234 input and 1,297 output tokens · 216.99 seconds elapsed

### Request 5

**Save a note** · The participant stored a note for this session.

9,372 input and 1,166 output tokens · 268.54 seconds elapsed

### Request 6

**Edit applied** · relay/queue.py changed in the draft. The automatic check could not run on that revision. The controller requested a check, reviewed dependencies, prepared a plan and reviewed outstanding obligations.

Controller operations · check → impact → plan → reflect

**Unavailable** · Revision `draft`. The check did not run. No result is available.

9,589 input and 571 output tokens · 293.39 seconds elapsed

### Request 7

**Check unavailable** · The requested check could not run on the edited draft. The controller flagged lack of progress and reviewed outstanding obligations.

Controller operations · intervene → reflect

**Unavailable** · Revision `draft`. The check did not run. No result is available.

10,217 input and 61 output tokens · 298.51 seconds elapsed

### Request 8

**Read 2 files** · relay/queue.py, tests/test_repair.py.

9,863 input and 308 output tokens · 326.27 seconds elapsed

### Request 9

**Check unavailable** · The requested check could not run on the edited draft. The interface issued a progress warning. The controller flagged lack of progress and reviewed outstanding obligations.

Controller operations · intervene → reflect

**Unavailable** · Revision `draft`. The check did not run. No result is available.

9,503 input and 996 output tokens · 369.88 seconds elapsed

### Request 10

**Inspect changes** · The participant requested the difference from the starting revision.

9,973 input and 668 output tokens · 394.81 seconds elapsed

### Request 11

**Read 1 file** · tests/test_repair.py. This read supplied no fresh source. The controller flagged lack of progress.

Controller operations · intervene

9,709 input and 311 output tokens · 412.83 seconds elapsed

### Request 12

**Check unavailable** · The requested check could not run on the edited draft. The interface issued a progress warning. The controller flagged lack of progress and reviewed outstanding obligations.

Controller operations · intervene → reflect

**Unavailable** · Revision `draft`. The check did not run. No result is available.

9,584 input and 394 output tokens · 429.87 seconds elapsed

### Request 13

**Read 1 file** · tests/test_repair.py. This read supplied no fresh source. The session ended for insufficient progress. The controller flagged lack of progress.

Controller operations · intervene

10,058 input and 470 output tokens · 440.67 seconds elapsed

## Where the session stopped

**Stalled after intervention** · 13 requests · 13 with usage · 1 applied edits · 0 submissions.

The earlier passes cover only the starting files. There was no test edit or submission. The record contains no independent acceptance decision.

For this calibration the public check could run only on the issued starting files. The draft needed a separate assessment. An unavailable check cannot settle correctness. Requests 2 and 4 passed on the original. Request 6 changed the queue. Its automatic check and requests 7, 9 and 12 supplied no result on the draft. I would [withhold acceptance](../guides/acceptance.md) pending evidence on the actual change.

[Separate evidence by revision in the desk tests](../implementation/relay/tests/test_studio.py#L242) · [Execution policy](../implementation/relay/field/design.py)

[Explore this session interactively](https://ntshembho-mhlongo.stunningcalf2.chatgpt.site/#lab-events/orchestration-ultra-l3-01-f)

[Interpretation and limitations](../chapters/14.md) · [Findings](../evidence/findings.md) · [Research index](../README.md)

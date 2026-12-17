# Engineering the environment around intelligence

**[Ntshembho Mhlongo](https://github.com/starchaserhome2-sys) · Independent AI engineering research · South Africa · December 2026**

**What engineering responsibilities can we delegate to artificial intelligence, and how can we establish whether the resulting software deserves to be trusted?**

A library allocates a returned drill to the right borrower. The software marks the pickup notice as sent, then stops before recording a receipt. On restart, the only retry is skipped. A test that checks the borrower alone would pass. How would you test the repair?

I designed Relay, a fictional tool lending service, so readers can examine that question through requirements, code, tests and recorded model sessions. My [engineering journey](JOURNEY.md) began with a spreadsheet and a private quantitative system. The [implementation map](INSIDE.md) shows which ideas reached a prototype and which still need testing.

[All 17 chapters](chapters/README.md) · [Implementation and tests](implementation/README.md) · [Hosted attempts](sessions/README.md) · [Authorship](AUTHORSHIP.md)

[Personal Engineering Website](https://ntshembho-mhlongo.stunningcalf2.chatgpt.site/) · [Try the acceptance exercise](https://ntshembho-mhlongo.stunningcalf2.chatgpt.site/#lab-gates) · [Inspect the Ultra edit](https://ntshembho-mhlongo.stunningcalf2.chatgpt.site/#lab-events/orchestration-ultra-l3-01-f/6)

## Start with one decision

![One revision, five obligations. A known failure rejects the change. Unresolved evidence alone withholds acceptance. Only five passes permit acceptance.](figures/decision.svg)

1. **Two minutes** · Read the [five-gate decision table](guides/acceptance.md). Change the evidence for a passing repair from current to unavailable. Which decision survives?
2. **Five minutes** · Follow [Nemotron Ultra through all 13 requests](sessions/orchestration-ultra-l3-01-f.md). Two checks passed before the queue edit. The edited draft received no execution result.
3. **Thirty minutes** · Walk through [Relay, the synthetic lending service](guides/relay.md). Compare [partial delivery](implementation/relay/states/partial/relay/service.py) and [reference delivery](implementation/relay/states/reference/relay/service.py). Read the [interruption tests](implementation/relay/tests/test_judge.py) alongside the [four recorded outcomes](guides/acceptance.md#four-prepared-revisions).

## What changed after the first trials

Across six Nemotron Lightning sessions, reading files one at a time accounted for **42 of 57 requests**. I directed a change to let an agent request several files together. [Trace the bottleneck](chapters/07.md) and [inspect the grouped-read implementation](implementation/relay/field/studio_source.py#L166-L185).

The [15 hosted attempts](sessions/README.md) comprised six Lightning runs, a rejected Bolt request and eight later calibration attempts with Super VL or Ultra, including one service error. All concerned the same reservation expiry rule. The later attempts produced two draft edits. Neither was submitted or independently verified. The models and interfaces varied, so I cannot attribute the edits to grouped reads.

## Follow a research question

| Question | Design and evidence |
| --- | --- |
| Does a lesson improve model review? | [Simulate Learning](chapters/02.md) · [Ten paired incidents](chapters/12.md). Both conditions scored 10/10. The ceiling leaves the effect unresolved. |
| Who can authorise a change? | [Enterprise responsibilities](chapters/04.md) · [Hermes–OMAS delegation map](guides/hermes-omas.md) · [Policy controls](implementation/relay/tests/test_ablation.py). An automatic referral and a participant decision have different owners. |
| When should a retry become a new plan? | [The Six Vessel architecture](guides/six-vessel.md) · [Historical implementation boundaries](chapters/05.md). Six proposed layers, one scripted recovery case. |
| What does an assistant need to see? | [Three retrieval paths](guides/context.md) · [A structured prompt](guides/prompt.md) · [Lightning F](sessions/lightning-f.md). The two alternative retrieval paths are illustrations. |
| How does a requirement reach release? | [Agentic software development lifecycle](guides/lifecycle.md) · [Practical Anti-TSV tooling](chapters/11.md) · [Public Anti-TSV implementation](https://github.com/starchaserhome2-sys/anti-tsv-workflows). |
| How could we test scheduling? | [Benchline design and twelve tasks](guides/conditions.md) · [Research observations](evidence/findings.md). The planned comparison of the six environments remains open. |

The [publication case study](chapters/15.md) explains why I made the work inspectable without running the laboratory. The [research roadmap](chapters/17.md) describes tests that could change my conclusions.

## Read the evidence in context

The [evidence guide](evidence/README.md) includes units, limits and a reproducible calculation. The [implementation guide](implementation/README.md) distinguishes preserved source from extracts. This is a curated reading collection. The full execution environment, private records and model-generated drafts are excluded. Some imports require the historical workspace. The original [foundation licence](implementation/foundations/LICENCE) accompanies the code it covers.

I set the research questions, requirements, engineering constraints and acceptance criteria. AI assistants contributed substantially to investigation, design, implementation, tests and writing. Organisational responsibilities are simulated. The research carries no claim of formal peer review or production validation.

[References by chapter](REFERENCES.md) · [Contributions and limits](AUTHORSHIP.md)

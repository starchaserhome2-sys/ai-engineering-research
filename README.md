# Engineering the environment around intelligence

**[Ntshembho Mhlongo](https://github.com/starchaserhome2-sys) · Independent AI engineering research · South Africa · December 2026**

A returned drill goes to the right borrower. The worker stops between recording a pickup and acknowledging the event. When the desk reopens, the notice is missing. How could a reviewer tell whether an AI-generated repair actually solved the problem?

I design agentic developer tools, model engineering responsibilities and study which obligations a human reviewer can verify. This publication follows that question from simulated work to source code and actual model sessions.

[All 17 chapters](chapters/README.md) · [Implementation and tests](implementation/README.md) · [Hosted attempts](sessions/README.md) · [Authorship](AUTHORSHIP.md)

[Personal Engineering Website](https://ntshembho-mhlongo.stunningcalf2.chatgpt.site/) · [Try the acceptance exercise](https://ntshembho-mhlongo.stunningcalf2.chatgpt.site/#lab-gates) · [Inspect the Ultra edit](https://ntshembho-mhlongo.stunningcalf2.chatgpt.site/#lab-events/orchestration-ultra-l3-01-f/6)

## Start with one decision

![One revision, five obligations. A known failure rejects the change. Unresolved evidence alone withholds acceptance. Only five passes permit acceptance.](figures/decision.svg)

1. **Two minutes** · Read the [five-gate decision table](guides/acceptance.md). Change the evidence for a passing repair from current to unavailable. Which decision survives?
2. **Five minutes** · Follow [Nemotron Ultra through all 13 requests](sessions/orchestration-ultra-l3-01-f.md). Two checks passed before the queue edit. The edited draft received no execution result.
3. **Thirty minutes** · Walk through [Relay, the synthetic lending service](guides/relay.md). Compare [partial delivery](implementation/relay/states/partial/relay/service.py) and [reference delivery](implementation/relay/states/reference/relay/service.py). Read the [interruption tests](implementation/relay/tests/test_judge.py) alongside the [four recorded outcomes](guides/acceptance.md#four-prepared-revisions).

## Follow a research question

| Question | Design and evidence |
| --- | --- |
| Does a lesson improve model review? | [Simulate Learning](chapters/02.md) · [Ten paired incidents](chapters/12.md). Both conditions scored 10/10. The ceiling leaves the effect unresolved. |
| Who can authorise a change? | [Enterprise responsibilities](chapters/04.md) · [Hermes–OMAS delegation map](guides/hermes-omas.md) · [Policy controls](implementation/relay/tests/test_ablation.py). An automatic referral and a participant decision have different owners. |
| When should a retry become a new plan? | [The Six Vessel architecture](guides/six-vessel.md) · [Historical implementation boundaries](chapters/05.md). Six proposed layers, one scripted recovery case. |
| What does an assistant need to see? | [Three retrieval paths](guides/context.md) · [A structured prompt](guides/prompt.md) · [Lightning F](sessions/lightning-f.md). The two alternative retrieval paths are illustrations. |
| How does a requirement reach release? | [Agentic software development lifecycle](guides/lifecycle.md) · [Practical Anti-TSV tooling](chapters/11.md) · [Public Anti-TSV implementation](https://github.com/starchaserhome2-sys/anti-tsv-workflows). |
| Did scheduling improve delivery? | [Benchline design and twelve tasks](guides/conditions.md) · [Research observations](evidence/findings.md). Fifteen attempts, two edits, zero submissions. The planned comparison remains unrun. |

My private quantitative project MLQAHFTSS prompted questions about continuity and delegation. The [decision history](JOURNEY.md) and [case study](chapters/15.md) explain why I made the publication usable without operating the laboratory. The [capability assessments](INSIDE.md) distinguish prototypes, exercised components, empirical observations and proposals. The [research roadmap](chapters/17.md) describes tests that could change my conclusions.

## Read the evidence in context

The [evidence guide](evidence/README.md) includes units, limits and a reproducible calculation. The [implementation guide](implementation/README.md) distinguishes preserved source from extracts. This is a curated reading collection. The full execution environment, private records and model-generated drafts are excluded. Some imports require the historical workspace. The original [foundation licence](implementation/foundations/LICENCE) accompanies the code it covers.

I set the research questions, requirements, engineering constraints and acceptance criteria. AI assistants contributed substantially to investigation, design, implementation, tests and writing. Organisational responsibilities are simulated. The research carries no claim of formal peer review or production validation.

[References by chapter](REFERENCES.md) · [Contributions and limits](AUTHORSHIP.md)

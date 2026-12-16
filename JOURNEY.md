# Engineering decisions

I reconstruct my early decisions from recollection. Later entries draw on project records. These are independent investigations and simulated professional responsibilities.

## 01 · Financial freedom and technical analysis

Starting point · I wanted to investigate my trading ideas systematically. That ambition led me into software.

**Constraint** · Looking back at a chart, it was easy to recognise a pattern. Could I describe the same decision precisely enough to make it repeatable?

**Evidence** · My early research notes and my 2022 web CV both trace my interest back to quantitative work and large spreadsheets.

**Decision** · I began asking which observations a rule needed and which parts of the analysis I could automate.

**Lesson** · A financial ambition gave me an engineering problem. The work here makes no claim about trading returns.

[Follow the engineering work](chapters/01.md)

## 02 · When the spreadsheet became a design choice

Early experiments · I remember planning to implement ideas from my trading studies in Excel. The timing of the work changed my choice of tool.

**Constraint** · I wanted to refresh the analysis as observations arrived, repeat it and inspect failures. The workbook I had in mind looked increasingly difficult to manage.

**Evidence** · My earlier work establishes the spreadsheet starting point. The judgement about real-time operation is my recollection of that particular design.

**Decision** · I chose to pursue Python for the automation and keep spreadsheets available for exploration.

**Lesson** · A tool can be useful for discovering a rule and awkward for operating it under my constraints.

[Follow the engineering work](chapters/09.md)

## 03 · My first GitHub CV

October 2022 · A personal HTML page put my change of direction into words.

**Constraint** · How could I show that I was learning to build software while I was still finding my way around programming?

**Evidence** · My October 2022 page mentions the spreadsheets and lists a Python financial calculator and a task manager among my early projects.

**Decision** · I used the web page to show what I had practised. I completed the HyperionDev Software Engineer Bootcamp that year.

**Lesson** · Today I would also show where a program fails, who is affected and how I checked the fix.

[Follow the engineering work](chapters/03.md)

## 04 · A second way to study

From 2022 · I started experimenting with ChatGPT out of curiosity. The useful questions soon went beyond a suggested fix.

**Constraint** · A fluent answer could conceal my own uncertainty about the requirement. I needed a way to discover what I had missed.

**Evidence** · In later work I used assistants to compare designs, organise research, turn concerns into requirements and examine failures with me.

**Decision** · I began asking what each alternative assumed, then turning one assumption into something we could try.

**Lesson** · I learn more when I can predict what a change will do before I see the result.

[Follow the engineering work](chapters/02.md)

## 05 · Data science alongside software engineering

2024–2026 · I studied towards a BSc in Information Technology specialising in Data Science at Eduvos.

**Constraint** · Programming gave me a way to express an idea. I also needed to judge what I could infer from a dataset.

**Evidence** · My coursework included algorithms, linear algebra, machine learning and a data science project. I sat my final examinations in 2026.

**Decision** · I pursued software and data science as foundations for quantitative work and, increasingly, AI evaluation.

**Lesson** · A module gives me concepts to draw on. Deciding whether to release a change calls for practice with consequences.

[Follow the engineering work](chapters/03.md)

## 06 · A candlestick prototype

Early independent work · I remember taking my independently directed pattern-recognition prototype into demo testing.

**Constraint** · Could I move a trading idea from a description to a program that actually responded to observations?

**Evidence** · An early repository description records the Python pattern-recognition idea. The demo milestone comes from my own account. I have no published run record for it.

**Decision** · I took the experience as a reason to attempt a more ambitious independent project.

**Lesson** · Getting a program to run and establishing the value of its decisions require different evidence.

[Follow the engineering work](chapters/01.md)

## 07 · MLQAHFTSS and the cost of a design

Independent quantitative engineering · My most mature independent project forced me to think about the life of a system after the first prototype.

**Constraint** · A broad design assumed resources and operational support I could not take for granted. A change in one component could alter the behaviour of another.

**Evidence** · The project records trace a move from cloud-oriented proposals towards local development, shared interfaces and smaller changes that I could review through their callers.

**Decision** · I asked assistants to work from explicit requirements, preserve reusable components and distinguish a prerequisite from an integrated result.

**Lesson** · I can share how I direct the engineering while protecting the quantitative methods. A component check leaves the whole system open to further review.

[Follow the engineering work](chapters/09.md)

## 08 · Simulate Learning

A parallel line of research · I tried to learn a profession by modelling the decisions behind the job titles.

**Constraint** · I could pass a module and still be unsure what to hand a colleague who needed to act on my work.

**Evidence** · My early research notes and manifesto modelled a financial technology organisation and a software team. I used this fictional company to examine inputs, responsibilities and handoffs.

**Decision** · I began to study a role, make a decision in context and revise my understanding after seeing what the next role needed.

**Lesson** · Continuous thinking, learning and doing became a research philosophy. The simulation offers practice, with no employment or measured learning outcome implied.

[Follow the engineering work](chapters/02.md)

## 09 · The Six Vessel

Workspace design and prototypes · I wanted to preserve useful engineering knowledge between interactions with a model.

**Constraint** · Complex work meant explaining the same files again, moving errors between interfaces and balancing cost, context and differences between models.

**Evidence** · The design records describe interacting planning, action and reflection loops. Prototype source covers selected mechanisms including task planning and feedback.

**Decision** · I explored how a workspace could recognise a failed attempt, recover relevant evidence and choose between repair, replanning and human help.

**Lesson** · An implemented component answers a narrower question than a working cognitive architecture.

[Follow the engineering work](chapters/05.md)

## 10 · Hermes–OMAS

September 2026 records · Once I had several specialist roles, I had to decide which ones could create more work.

**Constraint** · A reviewer can be qualified to identify a defect without having authority to launch a repair.

**Evidence** · An archived configuration assigned delegation to four of 45 profiles. Limited runtime checks included an allowed child task and a restricted profile without that tool.

**Decision** · I made delegation an explicit decision for each role and explored how specialists might coordinate through a common operating procedure.

**Lesson** · Testing a permission boundary gives me evidence for that boundary. A complete autonomous engineering organisation remains an ambition.

[Follow the engineering work](chapters/06.md)

## 11 · An assignment that stopped too early

26 November 2026 · I challenged a workflow that treated a prerequisite as the engineering outcome.

**Constraint** · The proposed work could finish with a preparatory change while the behaviour I had requested was still absent.

**Evidence** · My intervention and the assistant’s response are recorded. The guidance was revised. A separate decision still blocked the wider work.

**Decision** · I asked for a reusable instruction that kept the requested behaviour in view and named the decision still needed.

**Lesson** · A clearer assignment can be valuable even while the software remains unverified.

[Follow the engineering work](chapters/09.md)

## 12 · From a project list to inspectable work

December 2026 · My CV moved from describing a private system towards showing the engineering method behind it.

**Constraint** · I could put an architecture on a CV. How could an engineer challenge the way I made a decision without access to the private project?

**Evidence** · My specialist CV emphasised developer tooling and integration. A later AI engineering version led with The Six Vessel, Anti-TSV and Hermes–OMAS and linked directly to research.

**Decision** · I chose public examples that let someone follow a requirement into an implementation, test and recorded decision.

**Lesson** · The most useful link on a CV can be the example on which a reviewer disagrees with me.

[Follow the engineering work](INSIDE.md)

## 13 · Anti-TSV inside existing tools

11–12 December 2026 · I extracted parts of The Six Vessel into a smaller workflow that could run through existing AI clients.

**Constraint** · Waiting for the full workspace would postpone a basic test. Could another role recover the exact repair and its verification?

**Evidence** · A scripted Codex handoff returned the faulty candidate, accepted the repair at revision nine and recovered that decision in a fresh session. A separate client check exposed a gap in how case assignments were enforced.

**Decision** · I used the Model Context Protocol and a shared journal to give each role a small set of actions.

**Lesson** · A tool can enforce some decisions directly. Its presence alone tells me little about how a model will use it.

[Follow the engineering work](chapters/11.md)

## 14 · A perfect score with no room to improve

11 December 2026 studies · I tested whether a written lesson helped a fresh AI reviewer judge unfamiliar incidents.

**Constraint** · The handoff worked. I still wanted to know whether giving a reviewer the benefit of a previous repair would change its decisions.

**Evidence** · Two studies produced 20 judgements on ten distinct cases. Baseline and lesson conditions each got all ten right.

**Decision** · I kept the zero gain and moved towards a harder task in which a participant had to change software and justify the result.

**Lesson** · A perfect baseline can be poor evidence for an improvement hypothesis.

[Follow the engineering work](chapters/12.md)

## 15 · An experiment a visitor could run

13 December 2026 · I wanted to let another engineer change the environment around a model and see what happened.

**Constraint** · The appeal of a hosted model and an existing agent harness was obvious. Comparing workflows also meant knowing which tools, instructions and retries were involved.

**Evidence** · The early feasibility review examined DeepSeek Harness, OpenCode, Codex, Inspect and Harbor. A small command-line design offered a narrower way to observe requests.

**Decision** · I pursued a portable experiment with a separate evaluator and a synthetic organisation called Relay.

**Lesson** · For another engineer to reproduce the demonstration, I had to account for the execution environment.

[Follow the engineering work](chapters/13.md)

## 16 · When a free route failed the brief

14–15 December 2026 · I initially selected OpenRouter to compare hosted models without additional expenditure.

**Constraint** · A zero price in a model catalogue did not settle availability, data handling or support for the controls I wanted.

**Evidence** · The endpoint review found no route meeting all of my conditions. A subsequent direct NVIDIA NIM trial returned the expected synthetic text.

**Decision** · I separated the direct trial from the earlier route policy and kept its connectivity check out of the engineering results.

**Lesson** · A provider can answer a tiny request and still reject an engineering request. Record each step separately.

[Follow the engineering work](chapters/15.md)

## 17 · Seven reads in ten turns

15 December 2026 · The first Nemotron Lightning runs revealed how much of the request budget went into navigation.

**Constraint** · Each participant chose to inspect the same seven files. The interface allowed just one path per read.

**Evidence** · Three sessions stopped on invalid search actions. Three reached the ten-request ceiling. No session submitted a repair.

**Decision** · I changed the interface to offer a repository map, grouped reads and corrective feedback. The next design allowed work to continue while the participant made progress.

**Lesson** · The interaction budget and the unit of work have to be designed together.

[Follow the engineering work](guides/context.md)

## 18 · Two edits and an unanswered question

15 December 2026 · The redesigned interface recorded a change to the queue in each of two hosted sessions.

**Constraint** · Could automatic guidance help a model reach an independently verified implementation?

**Evidence** · Eight Super VL and Ultra calibration sessions yielded two applied edits, both under automatic guidance. Neither edit was executed or submitted. Checks on the starting files could not decide either case.

**Decision** · I kept the edits as observations and left the comparison open. The apparatus changed between attempts.

**Lesson** · A revision proves the file changed. The next question is whether the changed behaviour can be tested safely.

[Follow the engineering work](sessions/README.md)

## 19 · A workstation has an availability requirement

15 December 2026 · A proposed way to isolate unfamiliar code put the machine I relied on for other work at risk.

**Constraint** · Independent execution had become a dependency of an increasingly ambitious research platform.

**Evidence** · During an attempt to enable local virtualisation, startup failed before sign-in. Recovery and rollback followed. The precise technical cause remains unresolved.

**Decision** · I withdrew the infrastructure requirement and stopped using the workstation as an experimental execution target.

**Lesson** · I could act on the availability risk without claiming to have diagnosed the exact fault.

[Follow the engineering work](chapters/15.md)

## 20 · A publication with experiments inside it

December 2026 · I returned to the visitor’s task. Can another engineer examine the decisions, challenge the evidence and understand my contribution?

**Constraint** · A general research platform was becoming a separate long-term product. Finishing it would delay the very work I wanted people to see.

**Evidence** · I already had purpose-built examples, public code, test records, real sessions and useful failures to investigate.

**Decision** · I preserved the research software separately and made this publication usable in a browser. Recorded observations sit alongside clearly labelled exercises.

**Lesson** · I want my work judged by what another engineer can inspect, including the points where the evidence runs out.

[Follow the engineering work](INSIDE.md)

[Research index](README.md)

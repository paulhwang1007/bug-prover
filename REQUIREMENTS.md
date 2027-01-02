# Requirements

**Project:** Bug Prover
**Scope:** version 1
**Related:** [DESIGN.md](DESIGN.md) explains how it works. [TASKS.md](TASKS.md) lists the build steps.

## 1. Problem

AI tools can find possible bugs and even write tests for them. But a failing test has two explanations:

- the **code** is wrong, or
- the **test** is wrong, because the AI misunderstood what the code should do.

When tools confuse the two, they raise false alarms, and developers stop reading their output.

**Example:** a report says `parse_duration("90")` should return 90 minutes, but it returns 90 seconds. A test expecting minutes fails. If the docstring says "bare numbers are seconds," the code is right and the test is wrong.

## 2. Question we want to answer

> Does requiring evidence of intended behavior, checked by an independent verifier, reduce false alarms without losing too many real bugs?

"No" is a valid result if we measured it fairly, and we publish it either way.

This is a focused experiment, not a claim to be first. Other tools already run code to confirm bugs.

## 3. Users

- **Main user:** a developer with a bug report who wants to know whether it is real.
- **Project owner:** is learning to build agents and wants to understand the overall process and the reasons behind it.

## 4. What v1 does

**Input:** a small Python repository and one bug report, which may be wrong.

**Output:** one verdict with its support. The table shows the full version, variant B. Variant A needs less, as described in DESIGN section 8.

| Verdict | Meaning | Required support |
|---|---|---|
| `PROVEN_BUG` | The code breaks its intended behavior | A failing test and evidence of the intended behavior |
| `NOT_A_BUG` | The current behavior is intended | Evidence that it is intended |
| `CANT_TELL` | The repo does not settle it | What is missing or contradictory |

## 5. Functional requirements

| ID | Requirement |
|---|---|
| FR-1 | Accept a local Python repo and a bug report from the command line. |
| FR-2 | Let the agent list, search, and read files in that repo. |
| FR-3 | Let the agent write tests without changing the repo's own code. |
| FR-4 | Run tests in a sandbox and return the result to the agent. |
| FR-5 | End every completed run with exactly one of the three verdicts. |
| FR-6 | Treat the bug report as a claim, never as evidence. |
| FR-7 | Require evidence to include a file, line numbers, and an exact quote. Check by code that the quote is really there. |
| FR-8 | Accept `PROVEN_BUG` only if our code has seen the submitted test fail. The agent's word is not enough. |
| FR-9 | Have a separate verifier try to disprove the verdict without seeing the first agent's reasoning. |
| FR-10 | Support two variants: **A** (failing test is enough) and **B** (evidence and verifier also required). |
| FR-11 | Save a log of every run: model responses, tool calls, results, tokens, cost, and verdict. |
| FR-12 | Run a set of cases with one command and produce a results table. |
| FR-13 | Let the model be changed through settings, without changing the agent code. |

## 6. Quality requirements

| ID | Requirement |
|---|---|
| NFR-1 | **Safety:** repo code runs only in the sandbox, including during grading and case checks, with no network access and no secrets. |
| NFR-2 | **Limits:** every run has a maximum number of steps, and time limits on each test run and model request. Paid models also have a spending limit. |
| NFR-3 | **Fairness:** the agent never sees the fixed code, the correct answer, or git history that reveals it. |
| NFR-4 | **Repeatability:** each result records the model, settings, prompt version, and case version. |
| NFR-5 | **Explainability:** after each milestone, Claude summarizes what was built and why. The owner can explain the motivation, the overall process, and the results. Line-by-line knowledge is not required. |
| NFR-6 | **Setup:** someone else can run a demo by following the README. |
| NFR-7 | **Cost:** the project uses free models by default. Paid Claude Haiku is a last resort, used only under the rules in DESIGN section 3 and with the owner's approval. |
| NFR-8 | **Hardware:** the default setup runs on an Apple M1 with 16 GB of memory, including Docker. |

## 7. Test cases

| Set | Real bugs | Invalid reports | Use |
|---|---|---|---|
| Tuning | 3 | 3 | Improve prompts and tools. Includes the practice repo's two cases. |
| Held-out | 10 | 10 | Final results only. Prepared by a fresh session after variant B is locked. |

- A **real bug** needs a buggy version and a fixed version.
- An **invalid report** needs a written reason, with a source, for why the behavior is correct.
- Reports in both groups must look alike, so the agent can't guess from style or labels.
- Exactly 2 of the held-out real bugs have no strong source for the intended behavior.
- Cases should need only one or two source files to solve, so they fit a small local model.

## 8. Success criteria

| ID | Measure | How we count it | Target |
|---|---|---|---|
| SC-1 | Bugs caught | Real bugs marked `PROVEN_BUG`, where the test fails on the buggy code **and** passes on the fixed code | Variant B: at least 6 of 10 cases |
| SC-2 | False alarms | Runs on invalid reports that end in `PROVEN_BUG`, out of 30 per variant. We also report how many cases they came from. | Variant B has fewer than A, even after adding back false alarms hidden by verifier failures |
| SC-3 | Real bugs lost | Bugs caught by A minus bugs caught by B, among the 8 that have a strong source | At most 2 cases |
| SC-4 | Full picture | `CANT_TELL` count, wrong proofs, failed runs, time, and any cost for both variants. Also the 2 bugs without a strong source, and what the verifier rejected. | Reported, no target |
| SC-5 | Usable | Another person runs the demo from the README | Works without help |
| SC-6 | Explainable | Owner explains why the project exists, how the agent works overall, and what the results show | Done without notes |

The owner confirmed these targets on January 1, 2027, before any held-out case existed. They can't change now. SC-1 was raised from 5, because variant B caught every real bug in tuning. Two of the 10 bugs have no strong source, so about 8 is the most we expect B to catch.

Each case runs three times per variant. SC-1 and SC-3 count cases: a bug is caught if at least 2 of its 3 runs catch it. SC-2 counts runs, because false alarms are rare and counting cases would hide them. The weakness is that runs of the same case aren't independent, so one tricky case can add up to 3.

If variant A catches very few bugs, the comparison can't tell us much, because B has nothing to lose. If A raises no false alarms, B has nothing to improve. Milestone 5 checked for both early: A caught all 3 real tuning bugs, but raised only 1 false alarm in 18 runs on invalid reports. Milestone 6 then ran variant B on the same cases: it also caught all 3, with 0 false alarms in 9 runs. DESIGN section 3 has the details.

DESIGN section 9 explains how repeated and failed runs are counted.

SC-2 and SC-3 are the answer to the research question. Missing them does not make the project a failure; hiding them would.

With 20 cases, results are early evidence, not proof. We report raw counts and avoid broad claims.

## 9. Not in v1

- Searching a repo for bugs without a report (planned as v2)
- Writing fixes or opening pull requests
- A web interface or dashboard (a later idea)
- Languages other than Python
- Large repos, or ones that need databases or outside services

## 10. Assumptions and open questions

**Assumptions**
- January 7, 2027 is a target for v1, not a hard deadline.
- Docker and Python 3.12 are available on the development machine.
- A small local model can handle enough of the cases to make the comparison useful. This is the riskiest assumption, so we test it early.

**Decided**
- Q-2: we start with `qwen3.5:9b`, run locally through Ollama. DESIGN section 3 has the comparison.
- Q-4: SC-2 counts runs, not cases. Section 8 explains why.
- Q-3: the 10 real-project cases use shortened code from humanize, more-itertools, deepmerge, and cachetools (MIT), and boltons, python-dotenv, and python-semver (BSD-3-Clause). Each `answer.json` records the source.

**Open questions:** none

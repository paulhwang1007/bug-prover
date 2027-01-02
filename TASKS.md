# Tasks

**Related:** [REQUIREMENTS.md](REQUIREMENTS.md) defines what we're building. [DESIGN.md](DESIGN.md) explains how it works.

**Target for v1:** January 7, 2027. This is a goal, not a hard deadline.

## How we work

- **Claude** writes the code and works through each milestone without stopping.
- After each milestone, Claude pauses with a short summary: what was built, why it matters, and how it fits into the agent.
- **You** commit and push to GitHub at each pause.
- Each milestone gets a new session, which picks up from `CLAUDE.md` and this file.
- Claude asks first before installing or downloading anything, spending money, or switching models.

Tasks are done by Claude unless marked **You**.

## Milestone 1: Practice repo

*Why: see for ourselves that a failing test can be wrong.*

- [x] 1.1 Set up the project folders.
- [x] 1.2 Write a shipping cost calculator with a clear docstring, plus a buggy version.
- [x] 1.3 Write one report for the real bug and one that is convincing but wrong.
- [x] 1.4 Write a test for each report and record the correct answers.
- [x] 1.5 Run the tests on the buggy and fixed code.

**Done when:** the real-bug test fails on the buggy code and passes on the fixed code. The invalid-report test fails on both.

## Milestone 2: Docker sandbox

*Why: the agent runs code we don't fully trust, so it needs a safe place to do it.*
*Covers: FR-4, NFR-1, NFR-2*

- [x] 2.1 Write one shared Dockerfile with Python and pytest.
- [x] 2.2 Write `sandbox.py` with the limits in DESIGN section 5. It takes a code folder and a test file.
- [x] 2.3 Test pass, fail, broken test, no tests found, and timeout.
- [x] 2.4 Confirm that a test can't reach the network or change the repo.
- [x] 2.5 Move the case checks in `tests/test_cases.py` into the sandbox, and confirm the right copy of the code is loaded.

**Done when:** all five result types are reported correctly, and the safety checks pass.

## Milestone 3: Tools

*Why: a model can only produce text. Tools let it act.*
*Covers: FR-2, FR-3, NFR-1*

- [x] 3.1 Write `list_files`, `read_file`, and `search_code`.
- [x] 3.2 Write `write_test`, and connect `run_tests` to the sandbox.
- [x] 3.3 Write the description the model sees for each tool.
- [x] 3.4 Test bad inputs and attempts to read outside the repo.

**Done when:** every tool works from plain Python, with no model involved.

## Milestone 4: Agent loop and variant A

*Why: the loop turns a model with tools into an agent.*
*Covers: FR-1, FR-5, FR-8, FR-11, FR-13, NFR-2, NFR-4, NFR-5, NFR-7, NFR-8*

- [x] 4.1 **You:** Approve installing Ollama and downloading two or three small models.
- [x] 4.2 Compare the models with Docker running. **You** approve the pick (Q-2).
- [x] 4.3 Write the shared `send` function, with adapters for Ollama and the fake model.
- [x] 4.4 Write the loop, including limits, stop reasons, and badly formed tool calls.
- [x] 4.5 Add `submit_verdict` with variant A's rules, and confirm by code that the test failed.
- [x] 4.6 Write the instructions, including checking what the code is meant to do.
- [x] 4.7 Add logs, token counts, time per run, and the details NFR-4 requires, saved as JSON.
- [x] 4.8 Add loop tests using the fake model.
- [x] 4.9 Add the command for running one case, and run both practice cases.

**Done when:** variant A gives a verdict on both practice cases. The verdicts don't need to be right yet.

## Milestone 5: Cases and grading

*Why: without measuring, we'd only be guessing that the agent works.*
*Covers: FR-10, FR-12, NFR-3, NFR-4, NFR-7*

*From Milestone 4:*
- *The chosen model raised no false alarms on the practice cases or on four harder trial cases. Make the two new invalid reports convincing, and watch the early warning in DESIGN section 3.*
- *A test with a missing import also counts as `FAILED`. Each log's `error_types` shows this, such as `NameError`. Count them in 5.3.*
- *`run_case` in `cli.py` runs one case and returns the result and its log path. The log includes the submitted test's code, which the grader needs.*

- [x] 5.1 Prepare four more tuning cases, for 3 real and 3 invalid in total.
- [x] 5.2 Write the grader and results table, including failed and repeated runs, and check them by hand on the tuning cases.
- [x] 5.3 Run variant A on the tuning set and group its failures by cause.
- [x] 5.4 Do the model check in DESIGN section 3. Allow one round of fixes, then ask **you** before moving up a step.
- [x] 5.5 Count A's false alarms, and follow the early warning in DESIGN section 3 if there are none.

**Done when:** the chosen model passes the model check, and we know whether A raises false alarms.

## Milestone 6: Evidence and verifier (variant B)

*Why: this is our main idea. A claim needs proof, and someone independent should check it.*
*Covers: FR-6, FR-7, FR-9, FR-10*

*From Milestone 5:*
- *`qwen3.5:9b` passed the model check. Variant A caught every real tuning bug, and raised 1 false alarm in 18 runs on invalid reports. DESIGN section 3 has the results.*
- *That false alarm was `tuning-2`. The model saw the line that settles it and left it out of its explanation, so the verifier has to look for sources that point the other way.*
- *Don't revise the tuning reports again. The one allowed revision is used.*
- *`evaluate.py` runs only variant A so far. It needs a way to choose the variant, and the verdict from before the verifier.*
- *A request is refused above about 12,300 tokens, and one run ended at about 13,000. Evidence will make runs longer, so watch for `CONTEXT_FULL`.*
- *Three runs of all six cases took 70 to 81 minutes.*

- [x] 6.1 Write the code that checks quotes.
- [x] 6.2 Write the evidence rules and the verifier's instructions.
- [x] 6.3 Connect the verifier, and confirm it can't see the investigator's explanation or conversation. Save the verdict before and after it.
- [x] 6.4 Run variant B on the tuning set. Change one thing at a time and record each result.

**Done when:** variant B completes all six tuning cases.

## Milestone 7: Final comparison

*Why: this answers the project's main question.*
*Covers: NFR-3, SC-1 to SC-4*

*From Milestone 6:*
- *Variant B got all 18 tuning runs right, with no failed runs, and we didn't need to change its first prompts. DESIGN section 3 has the results.*
- *On these cases, A and B can barely be told apart. If A raises few false alarms on the held-out cases too, the comparison won't show much. Settle Q-4 in 7.2, before anyone sees those results.*
- *Time for 7.1: A averages 4.2 minutes per run and B 6.9. For 20 cases, that is about 4 hours for one run each, or 11 for three. An evaluation can be stopped and continued with the same command.*
- *The results table already shows the outcome before the verifier, what it rejected, and false alarms hidden by its failures.*
- *`evaluate.py` refuses to continue if the prompts, tool descriptions or settings changed. It doesn't notice other code changes, such as the layout of the verifier's first message, so lock the code too in 7.3.*
- *The session for 7.4 must not open `prompts/`, `evidence.py`, `verifier.py`, `runs/`, or DESIGN sections 3, 6 and 7. The case rules are in DESIGN section 9 and REQUIREMENTS section 7.*

*Decided in 7.1 and 7.2, before any held-out case existed:*
- *Three runs per case, about 11 hours in total. REQUIREMENTS section 8 has the final targets and how each is counted.*
- *DESIGN section 9 explains the lock and the check to do before each final run.*
- *Commands for 7.8, one at a time, with the Mac plugged in:*
  - *`caffeinate -i python3 -m bugprover.evaluate runs/final-a.json --variant A --set held-out --repeats 3`*
  - *`caffeinate -i python3 -m bugprover.evaluate runs/final-b.json --variant B --set held-out --repeats 3`*

*From 7.4 and 7.5:*
- *`final-1` to `final-20` are ready. Don't open them in the session that runs the comparison until every run is finished.*
- *If Docker says a case folder doesn't exist, list `cases/` and `grading/` from inside a container. Run the full test suite once before the final runs.*

- [x] 7.1 Estimate the time and any cost, and suggest one or three runs per case.
- [x] 7.2 **You:** Confirm the targets and the number of runs.
- [x] 7.3 Lock the prompts and settings. **You** commit and tag this version.
- [x] 7.4 Have a fresh session prepare the 20 held-out cases, as described in DESIGN section 9 (Q-3).
- [x] 7.5 In that session, check that no case reveals its answer through git history, labels, or wording.
- [x] 7.6 Have the blind checker answer all 20 cases.
- [ ] 7.7 **You:** Review each disagreement, plus three random cases.
- [ ] 7.8 Run A and B on the held-out set.
- [ ] 7.9 Read the log for every false alarm and missed bug.
- [ ] 7.10 Write up what the results show and what they don't.

**Done when:** every success measure has a raw count, including any that look bad.

## Milestone 8: Share it

*Covers: NFR-5, NFR-6, SC-5, SC-6*

- [ ] 8.1 Write a README with the problem, a short recording of one run, the results, failures, and limits. Add an MIT license.
- [ ] 8.2 Make the demo run with one command after setup.
- [ ] 8.3 Check for secrets, and confirm the licenses of any copied code.
- [ ] 8.4 **You:** Ask someone else to run the demo from the README.
- [ ] 8.5 Write a resume bullet using only measured results.
- [ ] 8.6 **You:** Practice explaining why you built it, how it works overall, and what you found.

**Done when:** someone else has run it, and you can explain it without notes.

## Next: v2

- Find bugs without a report, using the same verifier

## Later ideas

- A dashboard for exploring runs and results
- Run the same cases on a stronger model, to see how much the model matters compared with the design
- Suggest and test a fix, then draft a pull request for a person to approve

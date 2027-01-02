# Bug Prover: Design

**Related:** [REQUIREMENTS.md](REQUIREMENTS.md) defines what we're building. [TASKS.md](TASKS.md) lists the build steps.

## 1. Overview

Bug Prover reads a bug report and a copy of a small Python repo, then decides whether the report is true. A failing test isn't enough to decide, because the test itself may be wrong. This project measures whether also requiring evidence of what the code is *meant* to do reduces false alarms. TASKS.md shows what has been built so far.

**Key terms**

| Term | Meaning |
|---|---|
| `PROVEN_BUG` | The code breaks its intended behavior |
| `NOT_A_BUG` | The current behavior is intended |
| `CANT_TELL` | The repo doesn't settle it |
| False alarm | An invalid report marked `PROVEN_BUG` |
| Investigator | The agent that studies the report and proposes a verdict |
| Verifier | A second agent that tries to disprove that verdict |
| Variant A | The baseline: the investigator alone |
| Variant B | The investigator, plus required evidence and the verifier |
| Tuning cases | 3 real bugs and 3 invalid reports, used to improve the agent. Includes the two practice cases. |
| Held-out cases | 20 other cases, used only for the final results |

Claude Code builds the project. The model *inside* the agent is separate, and is chosen in section 3.

```text
 bug report + repo copy
          |
          v
  +----------------+   tool call    +-----------------------+
  | Investigator   | -------------> | Tools (our code)      |
  | (LLM in a loop)| <------------- | list, search, read,   |
  +----------------+    result      | write test, run tests |
          |                         +-----------------------+
          | verdict                            | run tests
          v                                    v
  +----------------+                +-----------------------+
  | Checks by code |                | Docker sandbox        |
  +----------------+                | no network, no secrets|
          |                         +-----------------------+
          | variant B only
          v
  +----------------+
  | Verifier       |  fresh context, tries to disprove it
  +----------------+
          |
          v
   final verdict + log
```

**Main principle:** the model suggests; our code checks. In both variants, our code confirms that a test really failed. In variant B, it also confirms that quotes exist.

## 2. Key decisions

| Decision | Why | Trade-off |
|---|---|---|
| Write our own agent loop, without a framework | The loop is the thing to learn, and we need full control of logging and limits | More code than using a framework |
| Start with one investigator agent | Simpler to debug, and gives us a baseline | May be slower on large repos, which are out of scope |
| Make the verifier separate | We expect a fresh context to repeat fewer of the investigator's mistakes. This is part of what we're testing. | Extra time per run, and cost on a paid model |
| Run the agent on the host, and only tests in Docker | Any API key stays out of the sandbox | We must guard file access on the host too |
| Keep the model swappable and start with a free local one | No bill, private, and free to rerun. Lets us improve the design before paying for a stronger model. | Slower and less reliable. Needs smaller cases. |
| Use local files for cases and logs, with results saved as JSON | Easy to read, compare, and share, and a later dashboard can use them | Would not suit thousands of runs |

## 3. Agent loop

The model keeps no memory between requests in this setup, so we send the conversation each time.

1. Start with the instructions, bug report, and tool list.
2. Send the conversation to the model.
3. Add the model's **entire** response to the conversation, unchanged.
4. Check why the model stopped. Providers use different names for this, so our code converts them to these:

| Stop reason | What we do |
|---|---|
| `TOOL_CALLS` | Run every requested tool and return all results in one message |
| `DONE` with no verdict | Ask for a verdict once, then record a failed run |
| `CUT_OFF` | Record a failed run. Never run a cut-off tool call. |
| `REFUSED`, `ERROR`, or anything else | Record a failed run with the reason |

5. Repeat until there is an accepted verdict or a limit is reached.

**Rules**
- The conversation only grows. We never edit or delete earlier messages.
- A tool failure goes back to the model as an error it can respond to. It does not crash the run.
- A badly formed tool call is handled the same way. We count these, since small models may make more of them.
- Before each request, compare the token count so far with the model's context length. If it won't fit, stop and record a failed run. Never let old messages disappear silently.
- A failed run is **not** the same as `CANT_TELL`. One is our system failing; the other is an answer.

**Starting limits:** 30 model calls each for the investigator and verifier, 60 seconds per test run, and 10 minutes per model request. We adjust these during tuning, once we know how fast the model is.

### Swappable model

The loop never talks to a provider directly. It calls one function in our code:

```text
send(conversation, tools) -> reply
    text, tool calls, stop reason, token counts, original response
```

Each provider has a small **adapter** that converts to and from this format. We begin with two: a fake model with scripted replies for testing, and a local model through Ollama. Others are added only if needed.

### Which model we use

| Step | Model | Cost | When |
|---|---|---|---|
| 1 | Local model through Ollama | Free | Default |
| 2 | Another provider's free tier | Free | The local model fails the check below |
| 3 | Claude Haiku 5.5 (`claude-haiku-5-5`) | Paid | The free tier fails too, and the owner approves |

**Check:** variant A catches at least 2 of the 3 real tuning bugs.

**Early warning:** at the same time, count A's false alarms on the 3 invalid tuning reports. If there are none, B may have nothing to improve. We may revise those reports once to make them more convincing, and we disclose it. This is a warning, not a pass or fail rule, because three reports are a small sample.

**Before moving up a step**, do one round of improving the prompts, tools, or output size, and record the result. This helps separate a weak design from a weak model. The local model gets about one day in total.

**Rules**
- Variants A and B always use the same model and settings in a comparison.
- Never switch models automatically or in the middle of a comparison.
- Hosted models receive only public or practice code. Free tiers may use what we send to improve their products.
- Haiku needs a hard spending limit before its first run, $10 at most.

**Chosen local model:** `qwen3.5:9b`, set in `cli.py`. On an M1 Mac, Ollama downloads the version made for Apple chips (7.6 GB).

| Setting | Value | Why |
|---|---|---|
| Context length | 16,384 tokens | The longest run so far used about 13,000. Ollama's default of 4,096 is too small. |
| Longest reply | 4,096 tokens | Kept free in the context before every request |
| Temperature | 0.6 | Some variety between repeated runs |
| Thinking | Off | At 6 to 10 tokens a second, it would make runs much slower |

We compared three models with Docker running, using the same prompt and settings:

| Model | Practice cases right (1 run each) | Harder cases right (4 cases, 2 runs each) | Average time, harder cases | Memory |
|---|---|---|---|---|
| `qwen3.5:9b` | 2 of 2 | 8 of 8 | 3.2 min | 7.8 GB |
| `qwen3.5:4b` | 2 of 2 | 6 of 8 | 2.5 min | 4.1 GB |
| `granite4.2:8b` | 1 of 2, with a false alarm | Not run | | 7.9 GB |

Before the harder runs, we decided to keep the 9b only if it got at least 2 more right. It met that exactly. The 4b raised one false alarm and once reached the call limit. The harder cases were 2 real bugs and 2 invalid reports, written only for this comparison and not kept in the repo. This is a small sample for choosing a model, not a project result.

### Tuning results for variant A

We ran all six tuning cases three times each, then revised the reports once and ran them all again. The model, settings, and prompt (version `0b65b9fee244`) were the same both times.

| | First reports | Revised reports |
|---|---|---|
| Real bugs caught | 3 of 3 cases, 9 of 9 runs | 3 of 3 cases, 9 of 9 runs |
| False alarms | 0 of 3 cases, 0 of 9 runs | 0 of 3 cases, **1 of 9 runs** |
| Wrong proofs, missed bugs, no answers | 0 | 0 |
| Failed runs and badly formed tool calls | 0 | 0 |
| Submitted tests with errors such as `NameError` | 0 | 0 |
| Average time per run | 3.9 min | 4.5 min* |

\* The Mac ran low on power and slept for 8 hours during the last run, which finished after it woke. That run's recorded time of 14.3 minutes may be too high. The next longest was 11.7.

A case counts only if the same thing happened in at least 2 of its 3 runs (section 9).

**Model check:** passed, so we stay on step 1. No round of fixes was needed.

**Early warning:** it applied after the first round, so we used the one allowed revision. Each report now quotes a true line from the repo and suggests a cause. In the invalid reports, the quote leaves out the line that settles the question. We revised the real reports the same way so the two groups still look alike. No repo code changed. The first versions are kept as `grading/<case-id>/first_report.md`.

**The one false alarm** was on `tuning-2`. The model read the README line that settles the question, decided it was "poorly worded or ambiguous", and submitted `PROVEN_BUG`. Its explanation never mentioned that line.

**What this means:** variant A can raise false alarms, but rarely. Counted by case, it still has none, so variant B may have little to improve. We won't revise these reports again.

### Tuning results for variant B

We ran all six tuning cases three times each, on the revised reports, with the same model and settings as variant A. The prompt version was `945b38874643`. This was the first version we tried, and the results gave no reason to change it.

| | A, both rounds (36 runs) | B (18 runs) |
|---|---|---|
| Real bugs caught | 18 of 18 runs | 9 of 9 runs |
| False alarms | 1 of 18 runs | 0 of 9 runs |
| `CANT_TELL` | 0 | 0 |
| Failed runs, including verifier failures | 0 | 0 |
| Badly formed tool calls | 0 | 2, both fixed by the model |
| Average time per run | 4.2 min | 6.9 min, including 2.5 for the verifier |
| Most tokens in one conversation | 13,036 | 8,055 |

**Before and after the verifier:** identical. The investigator was right in all 18 runs, and the verifier answered `UPHOLD` every time. So these runs don't show whether evidence or the verifier helps.

**Quote checks:** our code sent back two submissions, both in the same `tuning-3` run, because a quote wasn't on the lines given. The model fixed it.

**Can the verifier reject?** Always answering `UPHOLD` would have scored the same, so we tested it separately. For each invalid case, we wrote a false `PROVEN_BUG` by hand, with a test that really fails and a true quote that leaves out the line that settles the question. The verifier rejected all 3, and named the missing line each time. This was one run per case, with verdicts we wrote ourselves, so it shows only that the verifier can catch this kind of mistake. It isn't counted in the table.

**What this means:** B lost no real bugs here. It had no false alarms, but one in A's 18 runs against none in B's 9 could easily be chance. Only the held-out cases can answer the main question.

We paused this evaluation twice. The run in progress each time was stopped before it had a result, and started over.

### Working within a small model's limits

- Choose a model that supports tool calls and leaves enough memory for Docker.
- Set its context length on purpose instead of trusting the default.
- Keep instructions short, tools few, and tool outputs small.
- Use cases that need only one or two source files.
- Record time per run, so we know how long the final comparison will take.

## 4. Tools

| Tool | Input | Returns |
|---|---|---|
| `list_files` | Folder, or nothing for the whole repo | File paths |
| `search_code` | Text | Matching lines with file and line number |
| `read_file` | File, optional line range | Numbered lines |
| `write_test` | Test code | Test ID, saved outside the repo copy |
| `run_tests` | Test ID | Result type and shortened output |
| `submit_verdict` | Verdict, explanation, test ID, and evidence in variant B | Accepted, or what is missing |

**Rules**
- Check all inputs before using them.
- Reject any path outside the repo copy, including through symbolic links.
- Limit the size of every output, and say clearly when something was cut off.
- Write errors that say what to do next, such as "File not found. Use `list_files` to see available paths."
- `search_code` matches plain text, ignoring case. It doesn't accept patterns, because a badly written one can freeze our program.
- A mistake by the model raises `ToolError`, which the loop sends back to it. Any other error is a problem in our system and stops the run.
- A badly formed call, such as an unknown tool or wrong arguments, raises `BadCall`, a kind of `ToolError`. This is how we count them.
- The first accepted verdict ends the run. Any later calls in the same reply are ignored.

The verifier gets only `list_files`, `search_code`, and `read_file`, plus its own tool for submitting a decision.

## 5. Sandbox

A Docker **image** is a saved environment. A **container** is a temporary running copy of it. We start a new container for every test run and delete it afterward.

**One way to run case code:** a single function takes a folder of code and a test file, and runs them in the sandbox. The agent, the grader, and our checks that cases are set up correctly all use it.

**Loading the right code:** the image contains only Python, pytest, and any dependencies, never the project being tested. The chosen code folder is mounted at the same fixed path every time, and the test is mounted separately. This prevents a test meant for the fixed code from quietly running on the buggy code. All cases share one image unless a case needs extra dependencies.

Network access is allowed while **building** the image, to install dependencies. It is turned off while **running** tests. Building can also run code from packages, so we use only repos and dependencies we have reviewed.

| Docker setting | Purpose |
|---|---|
| `--network none` | Blocks network access |
| `--read-only` and a read-only repo mount | Prevents changes to the code being tested |
| `--tmpfs /tmp` | Gives tests a small temporary place to write |
| `--memory`, `--cpus`, `--pids-limit` | Stops runaway code from using up the machine |
| `--user` with a non-root user | Limits what code can do inside the container |
| `--cap-drop ALL`, `--security-opt no-new-privileges` | Removes special system permissions |

Our code also enforces the time limit, and deletes the container after every run, including one that runs over. We pass in no environment secrets and never mount the home folder or the Docker socket.

Docker lowers the risk but is not perfect isolation, which is another reason to use only code we have reviewed.

**Test results**

| pytest exit code | Recorded as |
|---|---|
| 0 | `PASSED` |
| 1 | `FAILED` |
| 2, 3, 4 | `BROKEN`: the test did not run properly |
| 5 | `NO_TESTS` |
| Stopped by us | `TIMEOUT` |
| Anything else, such as running out of memory | `BROKEN`, with the exit code logged |

If Docker itself can't start, that is an error in our system, not a test result, so the run stops. Docker can exit with code 1 when it can't connect, the same code as a failed test. So we read the exit code from the container itself, and treat a missing container as a system error.

Only `FAILED` can support `PROVEN_BUG`. We run a submitted test twice and reject it if the results differ.

A typo inside a test also gives exit code 1, so a failure can be misleading. The investigator must explain the failure, and in variant B the verifier checks it. We also log the error type. If tuning shows that typos are common, we can add a filter to both variants.

## 6. Evidence (variant B only)

Each piece of evidence contains:

```json
{
  "file": "durations.py",
  "start_line": 4,
  "end_line": 4,
  "quote": "Bare numbers are seconds.",
  "supports": "parse_duration('90') should return 90 seconds"
}
```

Our code checks that the file exists and the quote appears on those lines. Only spacing may differ, because a sentence can continue on the next line. A wrong quote goes back to the model with the real text of those lines, so it can fix it. `supports` is one sentence stating the expected behavior, and the verifier treats it as a claim to test. The bug report and the agent's own tests can't be used as evidence. Both are kept outside the repo copy, so the file check refuses them.

**Strong sources** can prove intended behavior:
- Documentation and docstrings
- Existing tests
- How other code calls the function

**Weak sources** can support a claim but not prove it alone:
- Type hints
- Names
- Crashes

A crash isn't proof because some are intentional, such as rejecting bad input.

**Conflict rule:** if any strong sources disagree with each other, the verdict is `CANT_TELL`. A specific statement that narrows a general one is not a disagreement, and the specific one wins.

Our code can't tell a strong source from a weak one. The investigator is told these rules, and the verifier judges whether they were followed.

## 7. Verifier (variant B only)

The verifier runs on `PROVEN_BUG` and `NOT_A_BUG`. It skips `CANT_TELL`, since it couldn't change the result.

**It sees:** the bug report, proposed verdict, evidence, and repo. For `PROVEN_BUG`, it also sees the submitted test and its output.

**It does not see:** the investigator's explanation or conversation. Otherwise it may simply agree with a convincing argument. The separation isn't complete, because the evidence and test comments can still carry some of that argument.

**It tries to answer:**
1. Does the evidence actually say what the verdict claims?
2. For `PROVEN_BUG`, does the test check that behavior, and fail for that reason?
3. Does any strong source point the other way?

It returns `UPHOLD`, `REJECT`, or `UNSURE`, with a reason.

**Policy**
- `UPHOLD` keeps the verdict.
- `REJECT` or `UNSURE` changes it to `CANT_TELL`.
- If the verifier crashes, is cut off, or reaches a limit, the whole run is a **failed run**, not `CANT_TELL`. The command line says so and doesn't present the unchecked verdict as final.

We save the verdict from before and after the verifier. There is no second attempt in v1, because back-and-forth would make the effect harder to measure.

## 8. Variants

**What each verdict needs**

| Verdict | A: baseline | B: evidence and verifier |
|---|---|---|
| `PROVEN_BUG` | Test that our code saw fail | The same, plus evidence and `UPHOLD` from the verifier |
| `NOT_A_BUG` | Explanation | Explanation, evidence, and `UPHOLD` from the verifier |
| `CANT_TELL` | Explanation of what's missing | The same. No evidence or verifier. |

**What stays the same:** the model, settings, limits, and the instruction to check what the code is meant to do. The investigator's tools are the same too, except that A's `submit_verdict` has no evidence field. The investigator isn't told that a verifier follows. B's instructions are A's, word for word, with the evidence rules added at the end (`prompts/evidence.md`). Those rules also tell it to look for every strong source, so that extra push is part of what B tests.

**Which part helped:** B's verdict before the verifier shows the effect of requiring evidence alone. Comparing it with the final verdict shows what the verifier added, with no extra model runs. We also report how many true proofs and how many false alarms the verifier rejected, since a verifier that rejected at random would reduce false alarms too.

The **main comparison** is A against B's final verdict. We chose this in advance, so we can't pick the best-looking number later.

## 9. Cases and grading

```text
cases/<case-id>/
  report.md        given to the agent
  repo/            given to the agent, without .git
  Dockerfile       only if the case needs extra dependencies
grading/<case-id>/
  answer.json      expected verdict, reason, and source
  reference_test.py  our own test, used to check the case is set up correctly
  first_report.md  the report before its one revision, for tuning cases only
  fixed/           fixed code, for real bugs only
```

Each run copies only the repo into a separate working folder, without git history or compiled Python files, which could reveal the fixed code. Links are copied as links, so they can't pull in outside files. The report goes straight into the conversation. The `grading` folder is outside anything the agent can read.

Each `answer.json` also has `set` (`tuning` or `held-out`), `source` (`handmade`, or the real project it came from), and `has_written_evidence`, which is false only for the 2 bugs without a strong source. The final results are split using these fields.

### Grading

| Case | Verdict is `PROVEN_BUG` | `NOT_A_BUG` | `CANT_TELL` | Failed run |
|---|---|---|---|---|
| Real bug | **Caught** if the test passes on the fixed code; otherwise **wrong proof** | Missed | No answer | Not caught |
| Invalid report | **False alarm** | Correct | No answer | Counted separately |

After a run, the grader runs the investigator's submitted test on the fixed code, in the sandbox. The agent never learns the result.

**Failed runs** always count in the total, and we don't retry them. To make sure B can't look better by breaking, we only say B has fewer false alarms if that is still true after adding back any verifier failure where the earlier verdict was a false alarm.

**Repeated runs:** results can vary between runs, so the final comparison uses three per case and variant. The owner confirmed this before any held-out case existed. A bug counts as caught if that happened in at least 2 of its 3 runs. False alarms are compared by run instead (SC-2), because they are rare and counting cases would hide them. We report both counts, and every run. From the tuning averages, all 120 runs should take about 11 hours: 4.2 for A and 6.9 for B. Real-project code may take longer.

### The locked version

The owner tags the locked version `v1-locked` in git. From then until the final runs are finished, `bugprover/`, `prompts/`, and the `Dockerfile` must not change, and the sandbox image must not be rebuilt. This command must print nothing before each final run:

```bash
git diff v1-locked -- bugprover prompts Dockerfile
```

The prompt versions must be `0b65b9fee244` for A and `945b38874643` for B. The model settings must match the tuning runs, including the Ollama version (`0.40.26`) and the model's digest, its exact version (`d63f830f28d5`). Every run log records both.

### Case rules

- At least 10 of the 20 held-out cases come from real projects, and half of those are real bugs. The rest are handmade. Results for real-project and handmade cases are reported separately.
- Exactly 2 of the 10 held-out real bugs have no strong source for the intended behavior. We report them separately. `CANT_TELL` is a reasonable answer for them, but it still counts as not caught, because missing these bugs is a real cost of requiring evidence.
- Case names are neutral, such as `practice-1`, so they don't give away the answer.
- An invalid report's repo must not contain a different known bug, which would confuse the grading.

### Preparing the held-out cases

If the same session wrote both the cases and variant B, it could shape one to suit the other without meaning to. So:

1. We finish and lock variant B first.
2. A fresh Claude Code session prepares the cases from the case rules alone, without seeing B's instructions.
3. The session that built B doesn't read the cases before the final runs.

Both sessions are still Claude, so the README will mention this.

### Checking the answers

A separate agent in Claude Code gets each report and repo, but not our answer, and decides for itself. The owner reviews every disagreement plus three random cases. The checker may share Claude's blind spots, so the README will say how many answers were checked only by AI and how many the owner reviewed.

## 10. Code layout

```text
bugprover/
  cli.py           commands
  agent.py         the loop
  models.py        adapters for each model provider
  tools.py         tool definitions and code
  sandbox.py       Docker test runner
  evidence.py      quote checks
  verifier.py      independent check
  runlog.py        logs, time, cost, model, settings, and versions
  evaluate.py      runs cases and grades them
prompts/           versioned instructions
cases/             what the agent sees
grading/           answers, hidden from the agent
runs/              logs, not committed to git
tests/             tests for our own code
```

## 11. Testing our own code

- **Tools:** normal use, bad input, and attempts to read outside the repo
- **Sandbox:** every result type, blocked network, and loading the right copy of the code
- **Model adapter:** a small local server that imitates Ollama
- **Loop:** the fake model's scripted responses, so tests are free and repeatable
- **Grader:** one example for every cell in the grading table

## 12. Risks

| Risk | Response |
|---|---|
| The model remembers famous bugs from training | Include recent or handmade cases, and note each case's source and date |
| `CANT_TELL` becomes an easy way to avoid false alarms | Always report it beside bugs caught |
| Old repos are hard to install | Choose small projects with few dependencies |
| Text in a repo tries to instruct the agent | Treat repo content as data, limit the tools, and keep secrets out |
| We tune to the final cases | Lock variant B before the held-out cases are prepared |
| Variant A raises too few false alarms to improve on | Check early, using the warning in section 3 |
| The local model is too weak to give a useful answer | Test it early, then follow the steps in section 3 |
| The model and Docker run out of memory | Use a smaller model and limit the sandbox's memory |
| The final comparison takes too long | Estimate from tuning runs, run overnight, and save progress after each case |
| A paid model costs more than expected | Free by default, with owner approval and a hard limit for Haiku |

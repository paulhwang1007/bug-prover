# Design

**Related:** [REQUIREMENTS.md](REQUIREMENTS.md) defines what we're building. [TASKS.md](TASKS.md) lists the build steps.

Items marked **Proposed** are starting points for the project owner to accept or change.

## 1. Overview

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

**Main principle:** the model suggests; our code checks. Anything code can confirm, such as whether a test failed or a quote exists, is never taken on the model's word.

## 2. Key decisions

| Decision | Why | Trade-off |
|---|---|---|
| Write our own agent loop, without a framework | The loop is the thing to learn, and we need full control of logging and limits | More code than using a framework |
| Start with one investigator agent | Simpler to debug, and gives us a baseline | May be slower on large repos, which are out of scope |
| Make the verifier separate | A fresh context is less likely to repeat the first agent's mistake | Extra time per run, and cost on a paid model |
| Run the agent on the host, and only tests in Docker | Any API key stays out of the sandbox | We must guard file access on the host too |
| Keep the model swappable and start with a free local one | No bill, private, and easy to repeat. Lets us improve the design before paying for a stronger model. | Slower and less reliable. Needs smaller cases. |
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
- If the conversation no longer fits in the model's context, stop and record a failed run. Never let old messages disappear silently.
- A failed run is **not** the same as `CANT_TELL`. One is our system failing; the other is an answer.

**Proposed limits:** 30 model calls per agent and 60 seconds per test run.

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

**Before moving up a step**, do one round of improving the prompts, tools, or output size, and record the result. This helps separate a weak design from a weak model. The local model gets about one day in total.

**Rules**
- Variants A and B always use the same model and settings in a comparison.
- Never switch models automatically or in the middle of a comparison.
- Hosted models receive only public or practice code. Free tiers may use what we send to improve their products.
- Haiku needs a hard spending limit before its first run, $10 at most.

### Working within a small model's limits

- Choose a model that supports tool calls and leaves enough memory for Docker.
- Set its context length on purpose instead of trusting the default.
- Keep instructions short, tools few, and tool outputs small.
- Use cases that need only one or two source files.
- Record time per run, so we know how long the final comparison will take.

## 4. Tools

| Tool | Input | Returns |
|---|---|---|
| `list_files` | Folder | File paths |
| `search_code` | Text or pattern | Matching lines with file and line number |
| `read_file` | File, optional line range | Numbered lines |
| `write_test` | Test code | Test ID, saved outside the repo copy |
| `run_tests` | Test ID | Result type and shortened output |
| `submit_verdict` | Verdict, test ID, evidence, explanation | Accepted, or what is missing |

**Rules**
- Check all inputs before using them.
- Reject any path outside the repo copy, including through symbolic links.
- Keep outputs short, and say clearly when something was cut off.
- Write errors that say what to do next, such as "File not found. Use `list_files` to see available paths."

The verifier gets only `list_files`, `search_code`, and `read_file`, plus its own tool for submitting a decision.

## 5. Sandbox

A Docker **image** is a saved environment. A **container** is a temporary running copy of it. We build one image per case repo, then start a new container for every test run and delete it afterward.

Network access is allowed while **building** the image, to install dependencies. It is turned off while **running** tests. Building can also run code from packages, so we use only repos and dependencies we have reviewed.

| Docker setting | Purpose |
|---|---|
| `--network none` | Blocks network access |
| `--read-only` and a read-only repo mount | Prevents changes to the code being tested |
| `--tmpfs /tmp` | Gives tests a small temporary place to write |
| `--memory`, `--cpus`, `--pids-limit` | Stops runaway code from using up the machine |
| `--user` with a non-root user | Limits what code can do inside the container |
| `--cap-drop ALL`, `--security-opt no-new-privileges` | Removes special system permissions |
| `--rm` | Deletes the container when it finishes |

Our code also enforces the time limit and stops the container if it runs over. We pass in no environment secrets and never mount the home folder or the Docker socket.

Docker lowers the risk but is not perfect isolation. We should not run code we believe is malicious.

**Test results**

| pytest exit code | Recorded as |
|---|---|
| 0 | `PASSED` |
| 1 | `FAILED` |
| 2, 3, 4 | `BROKEN`: the test did not run properly |
| 5 | `NO_TESTS` |
| Stopped by us | `TIMEOUT` |

Only `FAILED` can support `PROVEN_BUG`. We run a submitted test twice and reject it if the results differ.

`FAILED` still isn't enough: a typo inside a test also gives exit code 1. The agent must explain the failure, and variant B's verifier checks it.

## 6. Evidence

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

Our code checks that the file exists and the quote appears on those lines. The verifier judges whether the quote really supports the claim. The bug report and the agent's own tests can't be used as evidence.

**Strength order:**
1. Documentation and docstrings
2. Existing tests
3. How other code calls the function
4. Type hints, names, and crashes, which can support a claim but not prove it alone

A crash isn't proof because some are intentional, such as rejecting bad input.

**Conflict rule:** if strong sources disagree, return `CANT_TELL`.

## 7. Verifier

**It sees:** the bug report, proposed verdict, test, test output, evidence, and repo.

**It does not see:** the investigator's explanation or conversation. Otherwise it may simply agree with a convincing argument.

**It tries to answer:**
1. Does the evidence actually say what the verdict claims?
2. Does the test check that behavior, and fail for that reason?
3. Is there stronger evidence pointing the other way?

It returns `UPHOLD`, `REJECT`, or `UNSURE`, with a reason.

**Policy:** `UPHOLD` keeps the verdict. Anything else changes it to `CANT_TELL`. There is no second attempt in v1, because back-and-forth would make the effect harder to measure.

## 8. Variants

| | A: baseline | B: ours |
|---|---|---|
| Same model, settings, tools, and limits for the investigator | Yes | Yes |
| Told to check what the code is meant to do | Yes | Yes |
| `PROVEN_BUG` needs a test that failed | Yes | Yes |
| Evidence required and checked | No | Yes |
| Verifier | No | Yes |

Both variants get the same instruction about intended behavior, so A is a fair opponent. The difference is that B must prove it.

B adds two things at once, so this comparison shows their **combined** effect. To see which one helped, we can later add a variant with evidence but no verifier.

## 9. Cases and grading

```text
cases/<case-id>/
  report.md        given to the agent
  repo/            given to the agent, without .git
  Dockerfile       used to build the test environment
grading/<case-id>/
  answer.json      expected verdict, reason, and source
  reference_test.py  our own test for this report
  fixed/           fixed code, for real bugs only
```

Each run copies only the report and repo into a separate working folder. The `grading` folder is outside anything the agent can read.

| Case | Agent says `PROVEN_BUG` | `NOT_A_BUG` | `CANT_TELL` |
|---|---|---|---|
| Real bug | **Caught** if the test passes on the fixed code; otherwise **wrong proof** | Missed | No answer |
| Invalid report | **False alarm** | Correct | No answer |

**Case rules**
- At least 10 of the 20 held-out cases come from real projects, split evenly between real bugs and invalid reports. Claude writes the rest. Results are reported separately for each group.
- Two or three of the real bugs have no written evidence of the intended behavior. They are labeled, and `CANT_TELL` on them counts as not caught.
- Case names are neutral, such as `practice-1`, so they don't give away the answer.
- An invalid report's repo must not contain a different known bug, which would confuse the grading.

**Checking the answers:** a separate agent in Claude Code gets each report and repo, but not our answer, and decides for itself. The owner reviews every disagreement plus three random cases. The checker may share Claude's blind spots, so the README will say that most answers were checked by AI.

After a run, the grader runs the test on the fixed code. The agent never learns the result.

Model results can vary between runs. We aim for three runs per case and variant if time and budget allow, and report every run.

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
  runlog.py        logs, time, and cost
  evaluate.py      runs cases and grades them
prompts/           versioned instructions
cases/             what the agent sees
grading/           answers, hidden from the agent
runs/              logs, not committed to git
tests/             tests for our own code
```

## 11. Testing our own code

- **Tools:** normal use, bad input, and attempts to read outside the repo
- **Sandbox:** pass, fail, broken test, timeout, and blocked network
- **Loop:** the fake model's scripted responses, so tests are free and repeatable
- **Grader:** one example for every cell in the grading table

## 12. Risks

| Risk | Response |
|---|---|
| The model remembers famous bugs from training | Include recent or handmade cases, and note each case's source and date |
| `CANT_TELL` becomes an easy way to avoid false alarms | Always report it beside bugs caught |
| Old repos are hard to install | Choose small projects with few dependencies |
| Text in a repo tries to instruct the agent | Treat repo content as data, limit the tools, and keep secrets out |
| We tune to the final cases | Lock prompts before running the held-out set |
| The local model is too weak to give a useful answer | Test it early, then follow the steps in section 3 |
| The model and Docker run out of memory | Use a smaller model and limit the sandbox's memory |
| The final comparison takes too long | Estimate from tuning runs, run overnight, and save progress after each case |
| A paid model costs more than expected | Free by default, with owner approval and a hard limit for Haiku |

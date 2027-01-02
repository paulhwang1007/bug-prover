# Bug Prover

An agent that reads a bug report and decides whether the bug is real. A failing test isn't enough, because the test itself can be wrong. The agent must also show what the code is meant to do.

This is a portfolio project. The goal is a working agent with honest, measured results.

## Where things are

- `TASKS.md`: the plan and current progress. Read this first, and continue from the first unchecked task.
- `REQUIREMENTS.md`: what v1 must do and how we measure success.
- `DESIGN.md`: how it works and why. Read the relevant section before building a part.
- `cases/`: what the agent sees. `grading/`: the answers, which the agent must never see.

If a decision changes, update these files in the same turn. Check off tasks only once they're done and tested.

## How we work

- Claude writes the code and works through a whole milestone without stopping.
- At the end of each milestone, pause and summarize in plain language what was built, why it matters, and how it fits into the agent. Focus on purpose and process. Go into code details only when asked.
- The user commits and pushes at each pause. Don't commit or push. Suggest a commit message instead.
- Use a new session for each milestone, to clear old context. Before ending one, put anything the next session needs in these files, since it won't see the old chat.
- Work directly on `main`. Don't create branches or propose them.
- Ask before installing or downloading anything, spending money, or switching models.
- The user is new to building agents and to Docker, and fairly comfortable with Python. Explain new terms briefly.

## Rules that are easy to break

- **Free models first:** local model through Ollama, then a hosted free tier, then Claude Haiku. Follow the limits in DESIGN section 3. Haiku always needs the user's approval and a spending limit.
- **Limited hardware:** everything must run on an M1 Mac with 16 GB of memory, with Docker running.
- **No agent frameworks.** We write our own loop, and it reaches every model through the shared `send` function.
- **Code checks the model's claims.** Never take its word that a test failed or a quote exists.
- **Run case code only in the Docker sandbox** once it exists, with no network and no secrets.
- **Keep answers hidden.** Nothing the agent sees may reveal them, including folder names, git history, and wording.
- **Fair comparison:** variants A and B use the same model, settings, and instruction to check intended behavior.
- **Don't prepare or read the held-out cases in the session that builds variant B.** A fresh session prepares them after B is locked (DESIGN section 9).
- **Don't tune on the held-out cases,** and don't change them or the targets after seeing results. Report raw counts, including bad ones.
- **The repo is public.** Never add secrets or personal information.

## Commands

Build the sandbox image once, and again after changing the `Dockerfile`:

```bash
docker build -t bugprover-sandbox - < Dockerfile
```

Start the local model server, and leave it running in its own terminal. The model is downloaded once with `ollama pull qwen3.5:9b`:

```bash
ollama serve
```

Check one bug report with variant B. Add `--variant A` for the baseline. Docker must be running, and the log is saved in `runs/`:

```bash
python3 -m bugprover.cli cases/practice-1/report.md cases/practice-1/repo
```

Run the tuning cases three times each and grade them. This takes about 75 minutes for variant A and 2 hours for B. Use a new file name for each evaluation. If one stops partway, the same command continues it:

```bash
python3 -m bugprover.evaluate runs/tuning.json --variant B
```

Run all checks. Docker must be running:

```bash
python3 -m pytest tests
```

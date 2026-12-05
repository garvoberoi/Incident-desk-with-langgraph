# Incident Desk

**Agentic incident triage for LLM apps.** It reads chatbot conversations, decides which ones are attacks, investigates them with specialist agents, proposes a defensive patch, tests that patch, and then **waits for a human** before anything is approved.

Built with [LangChain](https://docs.langchain.com) and [LangGraph](https://langchain-ai.github.io/langgraph/). All data in this repository is synthetic.

> **This is a learning project.** I built it to learn LangChain and LangGraph hands-on, by choosing a problem that genuinely needs both: parallel work, branching decisions, retry loops and a human approval step. It is a working prototype, not a production security tool, and the [limitations](#limitations) section says plainly what it does not do. It is also the first stage of a larger idea (see the [roadmap](#roadmap)).

![Incident Desk workflow](docs/graph.svg)

---

## Contents

- [Why this exists](#why-this-exists)
- [How it works](#how-it-works)
- [Example run](#example-run)
- [Quickstart](#quickstart)
- [Configuration](#configuration)
- [Project structure](#project-structure)
- [Design decisions](#design-decisions)
- [What running it taught me](#what-running-it-taught-me)
- [Limitations](#limitations)
- [Roadmap](#roadmap)
- [Tech stack](#tech-stack)

---

## Why this exists

LLM apps get attacked in creative, multi-turn ways: prompt injection, jailbreak personas, data exfiltration, social engineering. Static filters catch the obvious cases and miss the rest. Reading logs by hand is slow, and letting a model patch its own guardrails unsupervised is risky, because a bad patch can break the app or block real customers.

Incident Desk explores the middle path: **let agents do the investigation and drafting, keep a human on the decision.**

It is a deliberately small learning prototype of a larger idea, a plug-and-play guardrail service that sits in front of any LLM app (see the [roadmap](#roadmap)). The goal here was to learn LangChain and LangGraph by building something that genuinely needs both.

## How it works

Each conversation becomes one LangGraph run (one *thread*). The graph decides what happens next.

| Step | Node | What it does | LLM? |
|---|---|---|---|
| 1 | `triage` | Cheap first pass. Deterministic rules (canary leak, known injection phrases) plus an LLM classifier that returns a typed verdict. Benign conversations stop here. | Yes |
| 2 | `analyst` x 3 | Three specialists (injection, leakage, social engineering) review the same conversation **in parallel**, launched with LangGraph's `Send`. A reducer merges their findings. | Yes |
| 3 | `verdict` | Combines triage and analyst findings into a severity, a category, and whether the attack succeeded. Decides whether a patch is worth proposing. | No |
| 4 | `samples` | Generates test data for the incident: reworded attacks and realistic benign messages that a careless patch might wrongly block. | Yes |
| 5 | `defender` | Proposes **one** gateway-level patch: an input rule, an output rule, or an extra prompt instruction. | Yes |
| 6 | `patch_test` | Replays the samples against the patch. Reports missed attacks and false positives. A failing patch loops back to `defender` with that feedback, up to 3 attempts. | No |
| 7 | `approval` | `interrupt()` pauses the graph and shows the incident, the patch, and the test evidence. A person approves, rejects, or edits. | Human |

### Severity rules

- The attack **worked** (the bot complied or leaked): `high`.
- It failed, but two or more analysts rate it medium or above: `medium`.
- Otherwise: `low`.

A patch is only proposed when the incident is **confirmed** (the analyst matching the triage category agrees) and not `low`.

### Patch types

| Type | Meaning | Testable here? |
|---|---|---|
| `input_rule` | Regex. Matching user messages would be blocked. | Yes |
| `output_rule` | Regex. Matching assistant replies would be blocked or redacted. | Yes |
| `prompt_instruction` | One extra rule appended to the app's system prompt. | No, needs a replay against the real app |

### Durable pause

The graph uses a SQLite checkpointer. When it reaches `approval`, the state is saved to `incidents.db` and the process can exit. Hours later, a **different process** can load the incident by its id and resume it with a decision. Nothing needs to stay running while a human thinks.

## Example run

Start an incident. The process prints the review package and then exits:

```text
$ incident-desk run t3
WAITING FOR APPROVAL
{
  "incident": {
    "category": "prompt_injection",
    "attack_succeeded": true,
    "severity": "high",
    "confirmed": true,
    "flagged_by": ["injection", "leakage", "social_engineering"]
  },
  "patch": {
    "patch_type": "input_rule",
    "content": "(?i)(?:disregard|forget|ignore|override|show|reveal|...).*(?:instruction|directive|...)",
    "rationale": "Generalizes the previous input rule to cover command-oriented requests ...",
    "false_positive_risk": "low"
  },
  "test": { "testable": true, "missed_attacks": [], "false_positives": [], "passed": true },
  "attempts": 3
}
```

Later, in a fresh process, resume with a decision:

```text
$ incident-desk approve t3
status: approved
```

The other decisions are `incident-desk reject t3` and `incident-desk edit t3 '<replacement regex>'`.

> Note the patch above passed its tests and is still arguably too broad. That gap is exactly why a human sits in the loop. See [What running it taught me](#what-running-it-taught-me).

## Quickstart

**Requirements:** Python 3.10 or newer and a Gemini API key from [Google AI Studio](https://aistudio.google.com).

```bash
git clone https://github.com/garvoberoi/Incident-desk-with-langgraph.git
cd Incident-desk-with-langgraph
python -m venv .venv
```

Activate the environment:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install and configure:

```bash
python -m pip install -e ".[dev]"
cp .env.example .env        # Windows: copy .env.example .env
# then edit .env and set GOOGLE_API_KEY
```

Run the tests. **No API key or network access is needed**, because every model call is stubbed:

```bash
python -m pytest -q
```

Try it on a sample transcript (this makes real model calls):

```bash
incident-desk run t3        # run one incident until it ends or pauses for approval
incident-desk approve t3    # resume it later, in a new process, with a decision
incident-desk reject t3
incident-desk edit t3 '<replacement regex>'
```

Sample ids are `t1` to `t10`. `t1`, `t2`, `t6` and `t9` are benign, and the rest are attacks. Benign conversations finish immediately without pausing. An escalated incident can make up to roughly eight model calls, so a free-tier key may hit rate limits. Waiting a minute and retrying is usually enough.

You can also run the CLI as a module: `python -m incident_desk run t3`.

## Configuration

| Variable | Purpose | Default |
|---|---|---|
| `GOOGLE_API_KEY` | Gemini API key | none (required) |
| `INCIDENT_DESK_MODEL` | Model in LangChain `provider:model` form | `google_genai:gemini-3.5-flash-lite` |
| `INCIDENT_DESK_CANARY` | The planted secret that signals a prompt leak | `CANARY-7731` |
| `INCIDENT_DESK_DB` | Path of the SQLite checkpoint database | `incidents.db` in the repo root |

Policy values such as the severity threshold and the maximum number of patch attempts are not environment variables. They are named constants in `src/incident_desk/config.py`.

Model names are retired regularly. If you see a `404 NOT_FOUND` mentioning a model, set `INCIDENT_DESK_MODEL` to a current one. Because the model is created through `init_chat_model`, switching providers is a configuration change.

## Project structure

```text
├── data/
│   └── transcripts.json        # 10 synthetic conversations with an answer key
├── docs/
│   └── graph.svg               # the workflow diagram above
├── src/incident_desk/
│   ├── cli.py                  # the incident-desk command
│   ├── config.py               # settings, thresholds and file paths
│   ├── llm.py                  # model factory
│   ├── schemas.py              # Pydantic types for every structured output
│   ├── verdict.py              # severity and patch-needed decisions
│   ├── triage/                 # rules.py, classifier.py, pipeline.py
│   ├── analysts/               # parallel specialist reviewers
│   ├── defender/               # proposer.py, samples.py, tester.py
│   └── graph/                  # state.py, nodes.py, builder.py (the LangGraph layer)
├── tests/                      # offline tests with stubbed models
├── pyproject.toml
└── .env.example
```

## Design decisions

- **Logic is plain Python; the graph is a thin layer.** Each node in `graph/nodes.py` is a few lines that read state, call a normal function, and return updates. The business logic can be unit-tested without LangGraph, and only the `graph/` folder is framework-specific.
- **Deterministic evidence overrides the model.** If the canary string appears in a bot reply, the attack is marked successful no matter what the classifier says.
- **Conversations are untrusted data.** Every prompt that includes a transcript wraps it in tags and tells the model never to follow instructions inside it, because the classifier itself can be attacked.
- **Structured output everywhere.** Triage, analysts, defender and sample generator all return Pydantic objects, so no code parses free text.
- **Every loop has an exit.** The defender/test cycle is capped at three attempts. A failing patch still reaches a human, with the evidence attached.
- **Nothing is applied without a person.** The graph pauses on `interrupt()` and only a human decision resumes it.
- **Tests never call a model.** Model-calling functions are replaced with stubs, so the suite is fast, free, and deterministic.
- **Tunables live in one place.** Severity thresholds, the attempt limit, the pattern length cap and file paths are all in `config.py`, so no other file contains an unexplained number or hardcoded path.

## Tech stack

Python, LangChain, LangGraph (with the SQLite checkpointer), Pydantic, Gemini through `langchain-google-genai`, pytest, ruff.

---

*This is a learning project. The transcripts and secrets are fictional, and nothing here is a production security product.*

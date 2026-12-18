# Beacon QA

Turns raw requirements — a spec document, a Jira epic, a pile of files in a
zip — into user flows, a test plan, and a tagged, prioritized test case set,
without anyone retyping the same coverage checklist for the hundredth time.

It runs entirely against a model you host yourself with [Ollama](https://ollama.com),
so there's no API bill and no requirement data leaving your machine.

## How it's put together

A small team of specialist agents hands work down the line, each one
reading the last one's output plus a shared set of house standards:

```mermaid
flowchart TD
    A[Requirements analyst] -->|organized brief + project profile| C[User flow writer + reviewer]
    C -->|approved user flows| D[Test plan author + reviewer]
    D -->|approved test plan| E[Test case writer + reviewer]
    E -->|approved test cases| F{Figma file configured?}
    F -->|yes| G[UI/UX reviewer]
    F -->|no| H[Export]
    G --> H
    H --> I[(Excel / CSV / Markdown / TestRail)]
```

Each writer/reviewer pair runs as its own small round-robin conversation
that ends the moment the reviewer says the stage's approval word
(`FLOW_APPROVED`, `PLAN_APPROVED`, `CASES_APPROVED`) — that's the
termination condition for those stages, rather than a fixed number of
turns. The whole run is driven by one coordinator (`src/beacon_qa/workflow.py`)
that saves progress after every stage, so an interrupted run resumes from
wherever it left off instead of starting over.

| Stage | Who | What it produces |
|---|---|---|
| Intake | Requirements analyst | Requirements text pulled from every source, plus an organized brief and project profile |
| User flows | User flow writer + flow reviewer | `user_flows.md` |
| Test plan | Test plan author + plan reviewer | `test_plan.md` |
| Test cases | Test case writer + case reviewer | Tagged, prioritized test case set |
| UI/UX (optional) | UI/UX reviewer | Extra cases from a Figma file, if one's configured |
| Export | — (plain export) | Excel, CSV, Markdown, and/or a TestRail upload |

Every agent is built from one factory (`src/beacon_qa/agent_factory.py`) —
same model client, same lookup of its brief — so adding a role later is one
new entry, not a new file format to learn.

## Setting up Ollama

1. Install it:
   - macOS / Windows: download the installer from <https://ollama.com/download>
   - Linux: `curl -fsSL https://ollama.com/install.sh | sh`
2. Pull a model (this is the one `config/settings.yaml` defaults to):
   ```bash
   ollama pull llama3.1:8b
   ```
   Anything you've pulled works — update `model.name` in `config/settings.yaml`
   to match. Bigger tags (e.g. `qwen2.5:14b`) write noticeably better test
   plans if your machine has the memory for them; smaller ones (e.g.
   `llama3.2:3b`) run faster on a laptop with no GPU.
3. Make sure the server's running: `ollama serve` (it's already running in
   the background after install on macOS/Windows — `ollama list` is a quick
   way to check).

## Setting up the project

```bash
cd beacon-qa
python3 -m venv .venv
source .venv/bin/activate   # .venv\Scripts\activate on Windows
pip install -r requirements.txt
```

Copy the credentials template and fill in only what you're actually using
— every integration below is optional:

```bash
cp config/credentials.example.yaml config/credentials.yaml
```

Review `config/settings.yaml` — model tag, session usage ceiling, which
exporters are on, whether Figma review is on. Nothing in it is a secret, so
it's fine to keep under version control; `config/credentials.yaml` is
gitignored and should never be committed.

## Running it

```bash
python3 main.py --source ./requirements/spec.docx
python3 main.py --source ./requirements/spec.pdf --source jira:PROJ-123
python3 main.py --source ./requirements/bundle.zip
```

Supported source formats: Word (`.docx`), PDF, HTML, Markdown, plain text,
JSON, XML, a zipped bundle of any of those, and `jira:<KEY>` to pull an
epic (or a whole project, given a bare project key) straight from Jira —
fill in the `jira` block in `config/credentials.yaml` first.

The run doesn't stop to ask anything — where the requirements are silent or
ambiguous, the requirements analyst flags it inline in the brief, and
whichever agent hits that gap downstream states the assumption it made
rather than picking a reading silently. Check the brief and the generated
output for those notes if you want to go back and tighten the source
requirements.

A run that gets interrupted, or that hits the usage ceiling below, can be
picked back up:

```bash
python3 main.py --list-runs
python3 main.py --resume <run_id>
```

Output lands in `output/<run_id>/` — `test_cases.xlsx`, `test_cases.csv`,
`user_flows.md`, `test_plan.md`, `test_cases.md`, and a TestRail upload if
that exporter's switched on. The test plan and test cases are written to
these files right after each one is produced, not batched up for the end
of the run — if a run is interrupted partway through, whatever's already
been generated is already sitting in `output/<run_id>/`, not just in the
resumable state file.

## Keeping usage in check

`config/settings.yaml` sets a soft ceiling (`session_budget.max_usage_percent`,
80% by default) on how much of the model's context window one run is
allowed to spend. Crossing it stops the pipeline cleanly before the next
stage, after saving everything already finished — nothing's half-written,
and the run resumes later the same way an interruption would. A warning is
logged earlier, at `warn_at_percent`, so you see it coming.

## Turning on the optional pieces

**TestRail** — fill in the `testrail` block in `config/credentials.yaml`
and set `exporters.testrail: true` in `config/settings.yaml`. Cases upload
grouped into sections by the user flow they're linked to. If your TestRail
instance has custom fields for severity, tags, or platform, map them under
`testrail.custom_field_map` in `config/settings.yaml` — leave a field blank
to skip it.

**Figma UI/UX review** — fill in `figma.api_token` in `config/credentials.yaml`,
then set `figma.enabled: true` and `figma.file_key` in `config/settings.yaml`.
This adds a UI/UX reviewer pass that writes layout, state-coverage, and
accessibility test cases from the actual frames and design comments in that
file.

**Confluence** — credentials are read the same way as the others; wire up
a reader the same way `document_intake/jira_reader.py` does if your
requirements live there instead of in files or Jira.

## The house standards

`docs/test_plan_best_practices.md`, `docs/test_case_best_practices.md`, and
`docs/user_flow_best_practices.md` are what every agent is actually
measured against — the tag list, the severity/priority scales, the
coverage checklist, the required test plan sections. They're plain
Markdown on purpose: read them, edit them when the team's standard
changes, and the next run picks up the new version automatically. Nothing
about them is hardcoded into the agents themselves.

## Logs and where things are kept

Every run writes a detailed log to `logs/run-<timestamp>.log` — the
console only shows the current stage, so a run can be handed off for
troubleshooting without re-running it. Run state is saved to
`state/<run_id>.json` after every stage.

## Running the test suite

```bash
python3 -m unittest discover -s tests
```

The pipeline test (`tests/test_pipeline_end_to_end.py`) runs the whole
coordinator against a scripted model client, so it checks the stage wiring
and termination conditions without needing an Ollama server running.

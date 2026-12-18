<div align="center">
  <h1>🧬 EvoCode</h1>
  <p><strong>A Recursive Evolutionary AI Engine for Autonomous Polyglot Code Generation &amp; Self-Improvement</strong></p>
  <p>Multi-agent, multi-language, Docker-sandboxed code generation powered by the <strong>EvoGenesis</strong> genetic algorithm, TF-IDF vector memory, and recursive Meta-Evolution.</p>

  <p>
    <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+" />
    <img src="https://img.shields.io/badge/Languages-Python%20%7C%20Java%20%7C%20C%2B%2B-orange" alt="Polyglot" />
    <img src="https://img.shields.io/badge/Sandbox-Docker%20Isolated-2496ED?logo=docker&logoColor=white" alt="Docker Sandbox" />
    <img src="https://img.shields.io/badge/Tests-107%2F107%20Passing-2ea44f" alt="107 Tests Passing" />
    <img src="https://img.shields.io/badge/License-Apache%202.0-blue.svg" alt="License: Apache 2.0" />
  </p>
</div>

---

## 📑 Table of Contents

1. [Introduction](#introduction)
2. [Key Features](#key-features)
3. [System Architecture](#system-architecture)
4. [Evolutionary Agents & Pipeline](#evolutionary-agents--pipeline)
5. [Meta-Evolution (Recursive Self-Improvement)](#meta-evolution-recursive-self-improvement)
6. [Benchmark Results & Verification](#benchmark-results--verification)
7. [System Requirements](#system-requirements)
8. [Installation & Setup](#installation--setup)
9. [Usage Instructions](#usage-instructions)
10. [Project Structure](#project-structure)
11. [Configuration (Environment Variables)](#configuration-environment-variables)
12. [Troubleshooting & Logs](#troubleshooting--logs)
13. [License](#license)

---

<a id="introduction"></a>
## 🚀 Introduction

**EvoCode** moves software generation beyond stateless, single-shot LLM prompting. Powered by the **EvoGenesis** co-evolutionary multi-agent algorithm, EvoCode evolves candidate solutions simultaneously across **Python**, **Java**, and **C++** inside a verified feedback loop:

1. A **specialized agency pipeline** designs, implements, statically reviews, debugs, and refactors candidate solutions.
2. A **network-isolated Docker sandbox** (`evocode-sandbox`) compiles and executes candidates against real and ephemeral test suites, capturing exact runtime (`ms`), peak memory (`KB`), and crash traces.
3. A **multiplicative fitness scorer** grades candidates on correctness, speed, memory efficiency, cyclomatic complexity, and defensive robustness.
4. **Diagnosis-driven mutation & cross-language crossover** breed stronger solutions over generations, while **TF-IDF vector memory** reuses distilled lessons from past runs.
5. **Recursive Meta-Evolution** monitors agent performance, rewrites underperforming agent methods using AST-scoped patching, verifies safety via a non-LLM static `Referee`, and benchmarks challengers in subprocess duels (`MetaArena`) before atomically upgrading `src/agents/*.py`.

---

<a id="key-features"></a>
## ✨ Key Features

- 🌐 **Polyglot Co-Evolution (`Python`, `Java`, `C++`):** Runs all three languages concurrently in a single population, sharing winning algorithmic strategies across language boundaries via genetic crossover.
- 🛡️ **Hermetic Docker Sandboxing:** Executes untrusted code inside ephemeral `--network none`, `--memory 256m`, `--cpus 0.5`, non-root `evocode-sandbox` containers with injected language-specific test harnesses.
- 🧠 **Multi-Agent Agency Pipeline:** Splits cognitive load across `TemplateAgent`, `ArchitectAgent`, `GeneratorAgent`, `ReviewerAgent`, `TesterAgent`, `EvoFixerAgent`, `OptimizerAgent`, `CodeValidatorAgent`, `CriticAgent`, and `MutatorAgent`.
- 📚 **Semantic Vector Memory:** Distills execution logs into structured `LESSON:` passages in `memory/agent_memory.txt` and retrieves relevant past runs via TF-IDF unigram+bigram cosine similarity (`balanced`, `successes`, and `failures` prioritization, with pure-Python fallback).
- 🤖 **Generalized Recursive Meta-Evolution:** Monitors `generator.py`, `architect.py`, `reviewer.py`, `optimizer.py`, `bugfixer.py`, and `template.py`, safely proposing, reviewing, static-checking, and benchmarking source-code upgrades.
- 🔄 **3-Tier LLM Fallback Chain:** Routes completions through **Groq Cloud (Tier 1, round-robin rotating keys)** → **Ollama Local (Tier 2)** → **OpenRouter (Tier 3)** with token-bucket rate limiting, `tenacity` retries, and call budget enforcement.
- 📊 **Research & Ablation Harness:** Includes a 100-problem benchmark (`benchmark_suite.json`), reproducible `--seed`, baseline modes (`single-shot`, `iterative`, `static-pop`), and component ablation flags (`evaluate_research.py`).
- ✅ **Automated Test Suite:** **107/107** unit and integration tests passing across Phases 2–20 (`pytest tests/`).

---

<a id="system-architecture"></a>
## 🏗️ System Architecture

```mermaid
flowchart TD
    A["Entry Points: run_autonomous.py | chat.py | evaluate_research.py"] --> B["EvoFlowOrchestrator (src/evoflow.py)"]
    B --> C["Agency Layer (src/agents/)\nTemplate -> Architect -> Generator -> Reviewer\n-> Tester -> BugFixer -> Optimizer"]
    B --> D["Evolutionary Engine (src/orchestration/)\nEvoEvaluator | EvoBreeder | MetaEvolutionRunner"]
    B --> E["Meta-Evolution (src/meta_evolution/)\nWatcher -> CloneBuilder -> SourceJudge\n-> Referee -> MetaArena"]
    C --> F["Docker Sandbox (src/sandbox.py)\nPython | Java | C++"]
    D --> F
    E --> G["Upgraded Agent Source\nsrc/agents/*.py"]
    F --> H["FitnessScorer\nCorrectness x Quality"]
    H --> I["Memory & Telemetry\nagent_memory.txt | structured_reports/ | evocode.db"]
    I --> C
    J["EvoClient (src/client.py)\nGroq (Tier 1) -> Ollama (Tier 2) -> OpenRouter (Tier 3)"] --> C
    J --> E
```

For deeper algorithmic, architectural, and workflow specifications, see [`algorithm.md`](algorithm.md), [`architecture.md`](architecture.md), and [`workflow.md`](workflow.md).

---

<a id="evolutionary-agents--pipeline"></a>
## 🧬 Evolutionary Agents & Pipeline

Within each generation, [`EvoEvaluator`](src/orchestration/evaluator.py) runs candidates concurrently (`asyncio.gather`) through the following stages:

1. **`TemplateAgent`** — Produces clean language-specific function/class skeletons (`Python`, `Java`, `C++`) so generators preserve exact signatures.
2. **`ArchitectAgent`** — Produces a concise algorithmic blueprint (data structures, target complexity, edge cases) guided by `AgentGenome` strategy genes.
3. **`GeneratorAgent`** — Synthesizes code using the template, architect plan, genome parameters, retrieved historical memory, and any reflection/crossover instructions.
4. **`ReviewerAgent`** — Performs static pre-execution inspection for off-by-one errors, wrong return types, and unhandled edge cases before sandbox execution.
5. **`TesterAgent` & `PropertyTester`** — Guards against hardcoded/cheating outputs and augments the 80% base test split with ephemeral property-based test cases.
6. **`Sandbox` (Docker Execution)** — Injects a language-specific telemetry harness and runs the candidate in an isolated container.
7. **`EvoFixerAgent` (BugFixer)** — Triggered *only* on runtime/compile crashes; reads the exact deduplicated crash trace and applies a surgical patch (kept only if test passes improve).
8. **`OptimizerAgent`** — Triggered *only* when 100% of tests pass; refactors for complexity and idiomatic style, re-validating against the sandbox before accepting.
9. **`FitnessScorer`** — Evaluates candidate quality using a multiplicative correctness gate:
   $$\text{Fitness} = \text{Correctness Rate} \times \left(0.30 \cdot \text{Runtime} + 0.20 \cdot \text{Memory} + 0.20 \cdot \text{Efficiency} + 0.20 \cdot \text{Complexity} + 0.10 \cdot \text{Robustness}\right)$$
   *(Zero passed tests strictly yields `0.0` fitness; polyglot complexity uses `radon`/`lizard` with a lexical branch fallback.)*
10. **`EvoBreeder` & `MutatorAgent`** — Preserves top elites, generates targeted mutations driven by `CriticAgent` failure diagnoses, injects cross-language crossover instructions from winning solutions, and validates mutations via `CanaryPipeline`.

---

<a id="meta-evolution-recursive-self-improvement"></a>
## 🤖 Meta-Evolution (Recursive Self-Improvement)

EvoCode monitors its own agent codebase and evolves underperforming Python source files through a 5-stage safety-gated loop:

- **`Watcher`** ([`src/meta_evolution/watcher.py`](src/meta_evolution/watcher.py)): Chronologically scans recent `structured_reports/*.json` runs (accounting for `final_evaluation` when present). Emits an `UpgradeTrigger` if rolling success drops below `50%` (or when `--force-meta-evolution` is passed), halting after `3` consecutive failed upgrade attempts.
- **`CloneBuilder`** ([`src/meta_evolution/clone_builder.py`](src/meta_evolution/clone_builder.py)): Uses Python `ast` to extract a single target method (`_build_system_prompt`, `plan`, `review`, `optimize`, `fix`, `generate`), spawns 2 parallel LLM Architects to propose patches, preserves indentation, and validates syntax.
- **`SourceJudge`** ([`src/meta_evolution/source_judge.py`](src/meta_evolution/source_judge.py)): Spawns 2 LLM judges to review both proposals against the original file and vote on the superior patch.
- **`Referee`** ([`src/meta_evolution/referee.py`](src/meta_evolution/referee.py)): Hardcoded, **non-LLM** static safety gate that verifies AST syntax, enforces an explicit top-level import whitelist (`ALLOWED_TOP_LEVEL_IMPORTS`), restricts file writes to `src/agents/` and `staging/`, and blocks references to locked system files (`system_guard.py`, `sandbox.py`, `evoflow.py`, `arena.py`).
- **`MetaArena`** ([`src/meta_evolution/meta_arena.py`](src/meta_evolution/meta_arena.py)): Runs isolated subprocess Fast Duels (`Original` vs. `Challenger`) on `benchmark_suite.json` and ranks candidates by normalized duel fitness:
  $$\text{Score} = \text{clamp}_{[0, 1]}\left(0.45 \cdot \text{Mean Fitness} + 0.35 \cdot \text{Max Fitness} + 0.20 \cdot \text{Correctness Rate} - 0.10 \cdot \text{Crash Rate}\right)$$
  Winning challengers atomically replace the target agent file in `src/agents/`; ties or regressions automatically restore the original.

---

<a id="benchmark-results--verification"></a>
## 📊 Benchmark Results & Verification

Aggregate telemetry computed directly across all **76 completed JSON runs** in [`structured_reports/`](structured_reports/) (**401 generations**, **1,200 candidate evaluations**):

| Metric | Value | Details |
|---|---|---|
| **Completed Runs** | **76** | `75` evolve mode, `1` baseline (`1,200` total candidate evaluations) |
| **Solved / Unsolved Runs** | **47 / 29** | `61.84%` problem solve rate (`final_evaluation` / winning candidate) |
| **Best Candidate Test Accuracy** | **82.38%** | `332 / 403` winning/`final_evaluation` tests (`50.90%` micro across `3,436 / 6,751` total evals) |
| **Highest Recorded Fitness** | **0.9500** | Multi-gen runs (`n=27`) improved pop mean by `+16.60%` (`0.3455` → `0.4028`) |
| **Live Meta-Evolution Duel** | **Promoted** | `src/agents/reviewer.py` evolved via `MetaArena` (`0.8367` vs `0.8351` normalized score) |
| **Automated Test Suite** | **107 / 107** | All unit & integration tests passing (`pytest tests/ -q`) |

---

<a id="system-requirements"></a>
## 💻 System Requirements

1. **OS:** Windows 10/11, macOS, or Linux.
2. **Python:** Version 3.10 or higher (tested on Python 3.12 / 3.13).
3. **Docker Engine:** Docker Desktop (Windows/macOS) or Docker Daemon (Linux) **must be running** for sandbox execution.
4. **LLM Providers:**
   - **Groq API Key(s)** (Tier 1 primary — supports multiple comma-separated keys for automatic 429 rotation).
   - **Ollama** (Tier 2 local fallback — e.g., `qwen2.5-coder:7b` or `llama3`).
   - **OpenRouter API Key** (Tier 3 cloud safety net).

---

<a id="installation--setup"></a>
## 🛠️ Installation & Setup

### 1. Clone the Repository
```bash
git clone https://github.com/your-username/EvoCode.git
cd EvoCode
```

### 2. Create & Activate a Virtual Environment
```bash
python -m venv evo_env
```
- **Windows (PowerShell):** `evo_env\Scripts\activate`
- **macOS / Linux:** `source evo_env/bin/activate`

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Build the Docker Sandbox Image
```bash
docker build -t evocode-sandbox -f Dockerfile.sandbox .
```

### 5. Configure Environment Variables
```bash
cp .env.example .env
```
Edit `.env` with your Groq, Ollama, and/or OpenRouter credentials. Note that regardless of comment labels in `.env.example`, `EvoClient` routes calls in order: **Groq (Tier 1)** → **Ollama Local (Tier 2)** → **OpenRouter (Tier 3)**.

---

<a id="usage-instructions"></a>
## 🎮 Usage Instructions

### Autonomous Pipeline (`run_autonomous.py`)
Run on the built-in 100-problem benchmark or let EvoCode generate problems autonomously:
```bash
python run_autonomous.py --runs 5 --gens 3 --dataset benchmark_suite.json
```

**Trigger / Force Live Meta-Evolution:**
```bash
# Run problems, synthesize memory, and upgrade a specific agent if warranted (or forced)
python run_autonomous.py --memory-only --force-meta-evolution --meta-target generator.py
python run_autonomous.py --runs 3 --gens 2 --dataset benchmark_suite.json --force-meta-evolution --meta-target reviewer.py
```

**Baselines, Reproducibility & Ablation Flags:**
```bash
# Compare against standard LLM baselines (single-shot | iterative | static-pop | none)
python run_autonomous.py --dataset benchmark_suite.json --runs 10 --baseline single-shot --seed 42

# Custom population size & component ablation flags
python run_autonomous.py --runs 5 --gens 3 --pop-size 3 \
  --disable-memory --disable-critic --disable-mutation \
  --disable-architect --disable-reviewer --disable-optimizer \
  --disable-collaboration --disable-property-testing --skip-meta-evolution

# Synthesize memory from existing structured_reports/ without running Docker
python run_autonomous.py --memory-only
```

### Interactive Chat Mode (`chat.py`)
Solve custom programming questions interactively via `ProblemParserAgent` + 3-round polyglot evolution:
```bash
python chat.py
```

### Research Ablation Harness (`evaluate_research.py`)
Run all 5 systematic ablation conditions and aggregate metrics:
```bash
python evaluate_research.py            # Full 5-condition evaluation
python evaluate_research.py --dry-run  # Fast 1-problem sanity check
```

### Automated Test Suite (`pytest`)
```bash
pytest tests/ -v
pytest tests/test_phase19_agency_layer.py -v
pytest tests/test_phase20_polyglot_and_meta.py -v
```

---

<a id="project-structure"></a>
## 📁 Project Structure

```text
EvoCode/
├── .env.example                     # Environment configuration template
├── Dockerfile.sandbox               # Python 3.12 + g++ + JDK + JSON libs (non-root sandbox_user)
├── requirements.txt                 # Python dependencies
├── pytest.ini                       # Pytest configuration
├── benchmark_suite.json             # 100-problem polyglot benchmark dataset
├── LICENSE                          # Apache License 2.0 (Copyright 2026 Sayed Seratul Mustakim)
├── run_autonomous.py                # Main autonomous training & meta-evolution CLI
├── chat.py                          # Interactive terminal problem-solving CLI
├── evaluate_research.py             # 5-condition ablation evaluation harness
├── algorithm.md                     # EvoGenesis algorithm & mathematical specification
├── architecture.md                  # Detailed system architecture design doc
├── workflow.md                      # Step-by-step operational workflow specification
├── src/
│   ├── evoflow.py                   # EvoFlowOrchestrator (core generational loop & reporting)
│   ├── client.py                    # 3-Tier LLM Fallback Client (Groq -> Ollama -> OpenRouter)
│   ├── sandbox.py                   # Isolated Docker runner & Python/Java/C++ test harnesses
│   ├── fitness_scorer.py            # Multiplicative fitness scorer (Correctness x Quality)
│   ├── genome.py                    # Pydantic v2 multi-domain Agent/Critic/Mutator/Evaluator genomes
│   ├── event_logger.py              # SQLite telemetry logger (results/evocode.db)
│   ├── system_guard.py              # Snapshot, rollback & crash-quarantine guard
│   ├── collaboration.py             # Cross-lineage conceptual crossover manager
│   ├── property_tester.py           # Ephemeral property-based test case generator
│   ├── test_augmentor.py            # Deterministic test-suite expansion
│   ├── canary.py                    # Pre-promotion canary validation pipeline
│   ├── candidate_verifier.py        # 5-stage deterministic candidate genome verifier
│   ├── clone_manager.py             # Isolated candidate genome cloning & SHA-256 diffing
│   ├── arena.py                     # Offline simulated ArenaReferee for genome clones
│   ├── guarded_selection.py         # Regression-safe candidate selection gate
│   ├── population.py                # Active population registry & culling
│   ├── environment.py               # Adaptive environmental pressure profile
│   ├── evolution_trigger.py         # Stagnation & category-weakness TriggerMonitor
│   ├── memory_manager.py            # Immutable EvolutionEvent & lineage JSON store
│   ├── budget_tracker.py            # Global LLM call budget tracker
│   ├── rate_limiter.py              # Token-bucket RPM/TPM rate limiter
│   ├── baselines.py                 # Baseline execution helpers
│   ├── llm/                         # Provider implementations (groq, ollama, openrouter, base)
│   ├── cloning/                     # Clone models and dotted-path diff utilities
│   ├── orchestration/               # EvoEvaluator, EvoBreeder, MetaEvolutionRunner
│   ├── agents/                      # Specialized agents
│   │   ├── template.py              # TemplateAgent (polyglot scaffolds)
│   │   ├── architect.py             # ArchitectAgent (algorithmic planning)
│   │   ├── generator.py             # GeneratorAgent (polyglot code gen + memory injection)
│   │   ├── reviewer.py              # ReviewerAgent (pre-execution static review)
│   │   ├── bugfixer.py              # EvoFixerAgent (stack-trace surgical patching)
│   │   ├── optimizer.py             # OptimizerAgent (post-correctness complexity refactoring)
│   │   ├── tester.py                # TesterAgent (anti-cheating verification)
│   │   ├── code_validator.py        # CodeValidatorAgent (post-sandbox correctness audit)
│   │   ├── critic.py                # CriticAgent (rule-based failure classifier)
│   │   ├── mutator.py               # MutatorAgent (hybrid LLM + rule-based genome mutation)
│   │   ├── hypothesis_engine.py     # HypothesisEngine (evolution hypothesis formulation)
│   │   ├── problem_parser.py        # ProblemParserAgent (NL query -> problem JSON)
│   │   ├── evaluators.py            # Runtime, Memory, Efficiency, Complexity & Robustness scorers
│   │   └── memory_agent.py          # MemoryHistorianAgent (lesson distillation & TF-IDF search)
│   └── meta_evolution/              # Source-level self-improvement engine
│       ├── watcher.py               # Chronological report monitor & UpgradeTrigger emitter
│       ├── clone_builder.py         # AST method extraction & parallel Architect patching
│       ├── source_judge.py          # 2-LLM committee voting on candidate patches
│       ├── referee.py               # Hardcoded AST syntax, import whitelist & path safety gate
│       └── meta_arena.py            # Subprocess Fast Duel & atomic agent promotion
├── memory/                          # Distilled persistent lessons (agent_memory.txt)
├── structured_reports/              # Timestamped JSON reports from EvoFlow runs
├── results/                         # SQLite telemetry (evocode.db) & generated plots
├── analysis/                        # Plotting scripts (fitness_curves, generalization_gap, etc.)
└── tests/                           # 18 test suites across Phases 2–20 (107 passing tests)
```

---

<a id="configuration-environment-variables"></a>
## ⚙️ Configuration (Environment Variables)

| Variable | Tier / Role | Description | Example |
|---|---|---|---|
| `GROQ_API_KEYS` | Tier 1 (Primary) | Comma-separated Groq keys for automatic 429 key rotation (`GROQ_API_KEY` / `GROQ_API_KEY_1` also supported). | `gsk_xxx,gsk_yyy` |
| `GROQ_MODEL` | Tier 1 (Primary) | Model ID used on Groq Cloud. | `openai/gpt-oss-120b` |
| `GROQ_RPM` / `GROQ_TPM` | Tier 1 (Primary) | Rate-limiter thresholds (defaults: `30` RPM, `14400` TPM). | `30` / `14400` |
| `OLLAMA_BASE_URL` | Tier 2 (Local Fallback) | OpenAI-compatible local Ollama endpoint. | `http://localhost:11434/v1` |
| `OLLAMA_MODEL` | Tier 2 (Local Fallback) | Local Ollama model name (Tier 2 is disabled if unset). | `qwen2.5-coder:7b` |
| `OPENROUTER_API_KEY` | Tier 3 (Cloud Fallback) | OpenRouter API key used if Groq and Ollama both fail. | `sk-or-v1-xxx` |
| `OPENROUTER_MODEL` | Tier 3 (Cloud Fallback) | Model ID on OpenRouter (`OPENROUTER_RPM=10`, `OPENROUTER_TPM=0`). | `anthropic/claude-3.5-sonnet` |
| `EVOCODE_REPORT_DIR` | General | Output directory for JSON run logs (default: `structured_reports`). | `structured_reports` |
| `TOTAL_CALL_BUDGET` | General | Hard cap on total LLM API calls per client instance (default: `9999`). | `500` |

---

<a id="troubleshooting--logs"></a>
## 🔧 Troubleshooting & Logs

- **Docker Not Running:** Ensure Docker Desktop / Daemon is started and the `evocode-sandbox` image is built (`docker image inspect evocode-sandbox`). Until Docker is running, you can still run `python run_autonomous.py --memory-only` and `pytest tests/`.
- **Groq `429 Too Many Requests`:** Add multiple comma-separated keys to `GROQ_API_KEYS` in `.env` so `GroqProvider` automatically rotates keys and falls back to Tier 2 (Ollama) if all keys saturate.
- **Inspecting Run Artifacts:**
  - **Run JSONs:** [`structured_reports/`](structured_reports/) contains per-problem generational evaluations, test telemetry, and fitness breakdowns.
  - **SQLite Telemetry:** `results/evocode.db` records `llm_calls`, `test_results`, `fitness_scores`, `mutations`, `agent_genomes`, `critic_feedback`, `validation_results`, and `population_stats`.
  - **Memory Store:** [`memory/agent_memory.txt`](memory/agent_memory.txt) stores human-readable lessons indexed by `# SOURCE_REPORT:` sentinels.
  - **Meta-Evolution Staging:** Temporary patches are written to `src/meta_evolution/staging/` and automatically cleaned up after `MetaArena` duels.

---

<a id="license"></a>
## 📄 License

Copyright 2026 **Sayed Seratul Mustakim**

Licensed under the **Apache License, Version 2.0** (the "License"); you may not use this project except in compliance with the License. See the [`LICENSE`](LICENSE) file in this repository or visit http://www.apache.org/licenses/LICENSE-2.0 for the full license text and conditions.

```text
Copyright 2026 Sayed Seratul Mustakim

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
```

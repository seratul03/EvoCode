<div align="center">
  <h1>🔄 EvoCode Operational Workflow</h1>
  <p><strong>End-to-End Execution Pipeline, Conditional Agent Gating, Memory Synthesis &amp; Meta-Evolution</strong></p>
  <p>
    <a href="README.md"><img src="https://img.shields.io/badge/Docs-README-1f6feb" alt="README" /></a>
    <a href="architecture.md"><img src="https://img.shields.io/badge/Docs-Architecture-0969da" alt="Architecture" /></a>
    <a href="algorithm.md"><img src="https://img.shields.io/badge/Docs-Algorithm%20%26%20Math-8957e5" alt="Algorithm & Math" /></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-blue.svg" alt="License: Apache 2.0" /></a>
  </p>
</div>

> This document traces every operational stage in **EvoCode**, from pre-flight Docker checks and problem ingestion through generational co-evolution, closed-loop feedback, persistent memory synthesis, and safety-gated Meta-Evolution.

---

## 📑 Table of Contents

1. [Closed-Loop Operational Paradigm](#closed-loop-operational-paradigm)
2. [Entry Modes: Autonomous Pipeline vs. Interactive Chat & Research](#entry-modes)
3. [Autonomous Pipeline Workflow (`run_autonomous.py`)](#autonomous-pipeline-workflow)
4. [Inside a Single Generation (`EvoFlow` Agency Pipeline)](#generation-pipeline-evoflow)
5. [Selection, Breeding, Cross-Language Crossover & Canary Gating](#selection-breeding--canary-gating)
6. [Final Hidden Evaluation & TriggerMonitor Lifecycle](#final-evaluation--triggermonitor)
7. [Memory Synthesis Workflow (`MemoryHistorianAgent`)](#memory-synthesis-workflow)
8. [Meta-Evolution Workflow (`Watcher` to `MetaArena`)](#meta-evolution-workflow)
9. [Baseline Comparison & Ablation Modes](#baseline--ablation-modes)
10. [License & Documentation Cross-References](#license--cross-references)

---

<a id="closed-loop-operational-paradigm"></a>
## 🔁 1. Closed-Loop Operational Paradigm

In contrast to single-shot prompt-response generation, EvoCode implements an empirical closed feedback loop:

$$\text{Problem Definition} \rightarrow \text{Genome Initialization} \rightarrow \text{Code Generation} \rightarrow \text{Testing} \rightarrow \text{Fitness Evaluation} \rightarrow \text{Selection} \rightarrow \text{Criticism} \rightarrow \text{Mutation/Crossover} \rightarrow \text{Next Generation} \rightarrow \text{Final Validation}$$

Every phase records telemetry to SQLite ([`results/evocode.db`](src/event_logger.py)) and structured JSON logs (`structured_reports/*.json`), enabling continuous post-run memory synthesis and recursive self-improvement.

```mermaid
flowchart TD
    S["Start: run_autonomous.py or chat.py"] --> DK["1. Pre-Flight Docker Check: docker info"]
    DK --> IN{"2. Input Source"}
    IN -->|"--dataset benchmark_suite.json"| LOAD["Load Pre-Defined JSON Problems"]
    IN -->|"Autonomous Mode"| GENP["LLM Generates Problem Mix: 80% Unique / 10% Same-Topic / 10% Clone"]
    IN -->|"chat.py"| PARSE["ProblemParserAgent Parses NL Query"]
    LOAD --> LOOP["3. EvoFlowOrchestrator: Per-Problem Generational Loop"]
    GENP --> LOOP
    PARSE --> LOOP

    subgraph GENLOOP["Within Generation g = 1..G"]
        PREP["TemplateAgent (Polyglot Skeletons) + ArchitectAgent (Plan)"] --> POP["Concurrent Async Evaluation (asyncio.gather across pop_size)"]
        POP --> STATS["Compute Pop Stats, Mean, Variance & Circuit Breaker Check"]
        STATS -->|"Passed All Tests (Evolve Mode)?"| EXIT["Early Stop -> Final Evaluation"]
        STATS -->|"Not Solved and g < G"| BREED["Viability Gate -> Top-k Elitism -> Crossover -> Mutator -> CanaryPipeline"]
        BREED -->|"Next Generation"| POP
    end

    LOOP --> GENLOOP
    EXIT --> FIN["4. Final Eval on 100% Hidden Suite + TriggerMonitor Check"]
    FIN --> SAVE["5. Write JSON Report to structured_reports/"]
    SAVE --> MEM["6. MemoryHistorianAgent Synthesizes New Reports -> memory/agent_memory.txt"]
    MEM --> META["7. Meta-Evolution Check: Watcher -> CloneBuilder -> SourceJudge -> Referee -> MetaArena"]
```

---

<a id="entry-modes"></a>
## 🎮 2. Entry Modes: Autonomous Pipeline vs. Interactive Chat & Research

| Entry Point | Purpose | Key Mechanics |
|---|---|---|
| [`run_autonomous.py`](run_autonomous.py) | Self-training, benchmarking, memory synthesis, and Meta-Evolution | Checks `docker info` (unless `--memory-only`), runs `--runs` problems in parallel via `asyncio.gather()`, executes `MemoryHistorianAgent.synthesize_latest()`, and triggers `_run_meta_evolution_phase()` |
| [`chat.py`](chat.py) | Interactive developer CLI | Accepts natural-language prompt, extracts JSON spec + arity-checked tests via [`ProblemParserAgent`](src/agents/problem_parser.py), and runs `EvoFlowOrchestrator(pop_size=3)` for `3` generations (`disable_circuit_breaker=True`) so Python, Java, and C++ all complete full optimization |
| [`evaluate_research.py`](evaluate_research.py) | Automated scientific ablation suite | Sequentially runs 5 experimental conditions (`1_single_agent_no_evolution`, `2_multi_agent_no_evolution`, `3_evocode_no_memory`, `4_evocode_no_collaboration`, `5_evocode_full`) and aggregates metrics across `structured_reports/` |

---

<a id="autonomous-pipeline-workflow"></a>
## 🎬 3. Autonomous Pipeline Workflow (`run_autonomous.py`)

When invoked without `--memory-only`:

1. **Docker Health Verification:** Executes `docker info`. If Docker is unavailable, aborts cleanly and advises `--memory-only`.
2. **Problem Ingestion / Generation:**
   - **Dataset mode (`--dataset`):** Reads pre-validated benchmark problems (e.g., the 100-problem [`benchmark_suite.json`](benchmark_suite.json)), sliced to `--runs`.
   - **Autonomous generation mode:** Scans `structured_reports/*.json` via `_get_next_problem_id()` and generates $n$ problems targeting an experiential diversity split (when $n \ge 3$): $\approx 80\%$ **Unique** problems avoiding recent titles, $\approx 10\%$ **Same-Topic** variations to stress transfer learning, and $\approx 10\%$ **Identical** clones spaced across the batch to measure memory recall acceleration.
3. **Concurrent Orchestrator Execution:** Spawns an isolated `EvoFlowOrchestrator` per problem (`asyncio.gather`) and runs `num_generations` (`--gens`) cycles.
4. **Report Persistence:** Saves every problem's generation history, test telemetry, fitness values, and final evaluation to `structured_reports/<DDMMYYYY_HH-MM-SS>.json`.
5. **Memory Synthesis & Meta-Evolution:** Runs `MemoryHistorianAgent.synthesize_latest(n_reports=actual_runs)`, then checks `Watcher` (unless `--skip-meta-evolution` is active without `--force-meta-evolution`).

---

<a id="generation-pipeline-evoflow"></a>
## 🏗️ 4. Inside a Single Generation (`EvoFlow` Agency Pipeline)

Each generation $g \in \{1, \dots, G\}$ follows a deterministic sequence inside [`EvoEvaluator`](src/orchestration/evaluator.py):

```mermaid
sequenceDiagram
    participant Orch as EvoFlowOrchestrator
    participant TA as TemplateAgent & ArchitectAgent
    participant Gen as GeneratorAgent (+ Memory)
    participant Rev as ReviewerAgent
    participant Test as TesterAgent & PropertyTester
    participant Sbx as Docker Sandbox
    participant Fix as EvoFixerAgent (On Crash)
    participant Opt as OptimizerAgent (On 100% Pass)
    participant Eval as FitnessScorer & CriticAgent

    Orch->>TA: Generate polyglot skeletons + algorithmic plan once per problem
    par For each genome i = 0 .. pop_size-1
        Gen->>Rev: Synthesize code (Python / Java / C++) -> Static pre-check
        Rev->>Test: Reject cheating (TesterAgent) + add 5 ephemeral property tests
        Test->>Sbx: Run isolated Docker container (80% base + ephemeral tests)
        alt crash_tests non-empty
            Sbx->>Fix: Extract deduplicated trace -> Surgical repair
            Fix->>Sbx: Re-run sandbox (keep patch iff fixed_passed > passed)
        end
        alt passed == total > 0
            Sbx->>Opt: Refactor complexity & style without altering output
            Opt->>Sbx: Re-verify 100% pass (keep iff 0 regressions & 0 crashes)
        end
    end
    Sbx->>Eval: Normalize runtime/memory across population -> Multiplicative Fitness + Critic Diagnosis
```

### Step-by-Step Operational Rules

1. **One-Time Problem Scaffolding (`TemplateAgent` & `ArchitectAgent`):** Executed once per problem and cached on `problem["templates"]` and `problem["architect_plan"]` (`temperature = 0.0`, max 400 tokens for Architect).
2. **Code Synthesis (`GeneratorAgent`):** Injects:
   - `AgentGenome.system_instruction_variant` (`standard`, `expert_coder`, or `pedantic_reviewer`) + language safety & loop-guard rules.
   - Top $k=5$ retrieved memories from [`memory/agent_memory.txt`](memory/agent_memory.txt) (truncated to `2000` chars).
   - Prepared function template skeleton (`templates[language]`), algorithmic plan, past code/critic feedback (with explicit `"DO NOT repeat"` warning on `break_cache_loop`), and cross-language `crossover_instruction`.
3. **Pre-Execution Static Review (`ReviewerAgent`):** Skips files $> 4000$ chars or syntactically invalid Python (`ast.parse`). Adds language-specific null/pointer/bounds checks for Java and C++. Revises code only if concrete bugs are detected.
4. **Anti-Cheat & Ephemeral Test Augmentation (`TesterAgent` + `PropertyTester`):** Combines $80\%$ static base split ($\max(1, \lfloor 0.8|T| \rfloor)$) with $5$ generated ephemeral tests. If `TesterAgent` flags hardcoded answers (`INVALID`), sandbox execution is skipped and fitness becomes `0.0`.
5. **Sandboxed Execution & Crash Repair (`Sandbox` + `EvoFixerAgent`):** Executes inside `evocode-sandbox` (`--network none --memory 256m --cpus 0.5`). If crashes occur, `EvoFixerAgent` applies a crash-trace patch and keeps it strictly iff `fixed_passed > passed`.
6. **Post-Correctness Optimization (`OptimizerAgent`):** Invoked **only** when `passed == total > 0`. Refactors for asymptotic complexity and idiomatic style, re-running the full evaluation test suite and reverting immediately if even one test breaks or crashes.
7. **Semantic Validation & Co-Evolutionary Scoring (`CodeValidatorAgent`, `FitnessScorer`, `CriticAgent`):**
   - `CodeValidatorAgent` checks execution fidelity (overriding `is_correct = False` if crash rate $> 20\%$).
   - `FitnessScorer` computes multiplicative fitness using cross-population `min_runtime`/`max_runtime` and `min_memory`/`max_memory`.
   - 100% crash rate fast-tracks Critic diagnosis (`severity = 1.0`, `recommended_mutations = ["fix_crash"]`) without extra LLM calls.
   - Assigns co-evolutionary feedback scores `critic_fitness` ($\pm 1.0$) and `mutator_fitness` ($F_{\text{child}} - F_{\text{parent}}$).
8. **Circuit Breaker Check:** In `evolve` mode (when `disable_circuit_breaker=False`), if *any* candidate passes $100\%$ of generation evaluation tests (`passed_tests == total_tests > 0`), remaining generations terminate early and execution jumps directly to Final Evaluation.

---

<a id="selection-breeding--canary-gating"></a>
## 🧬 5. Selection, Breeding, Cross-Language Crossover & Canary Gating

When $g < G$ and no early stop occurred, [`EvoBreeder.select_and_breed()`](src/orchestration/breeder.py) constructs generation $g + 1$:

1. **Viability Gate (Layer 3A):** Retains only candidates with `passed_tests >= 1`. Falls back to least-bad selection across all candidates only if every candidate scored `0` passed tests.
2. **Elitist Truncation Selection:** Sorts viable candidates descending by fitness and preserves top $k = \min(2, |\mathcal{V}|)$ elites in place (`survivors`); logs culled indices (`killed`). Separate rankings (`top_crit_results`, `top_mut_results`) select elite Critic and Mutator genomes.
3. **Cross-Language Crossover + Hybrid Mutation (`MutatorAgent`):** For every culled slot, extracts the top global survivor's winning code (`winner_code`, `winner_language`) and generates a conceptual cross-language adaptation instruction targeting `target_language`, then mutates the parent genome via random exploration (`random() < mutation_rate`), LLM mutation guided by failure-prioritized memory (`_llm_mutate()`), or deterministic rule handlers (`break_cache_loop`, `fix_crash`, `simplify_logic`, `add_error_handling`, `fix_edge_cases`, `increase_reasoning_steps`, `change_prompt_style`).
4. **Canary Staging Gate (`CanaryPipeline`):** Tests the mutated `AgentGenome` in `target_language` on 2 baseline problems from [`data/train_problems.json`](data/train_problems.json). If *any* canary test fails, the mutation is rejected and a deep copy of the proven parent genome is retained instead.
5. **Co-Evolving Supporting Genomes:** Applies uniform $\pm 0.1$ drift to `CriticGenome.strictness_threshold`, `MutatorGenome.mutation_rate`, and `EvaluatorGenome.sensitivity` (clamped to valid bounds).

---

<a id="final-evaluation--triggermonitor"></a>
## 🏁 6. Final Evaluation & `TriggerMonitor` Lifecycle

After the generation loop terminates for a problem in [`src/evoflow.py`](src/evoflow.py):

1. **Full Hidden Suite Verification (`Final Evaluation`):** Selects the highest-fitness genome from the final evaluated generation and runs its code in Docker against **100%** of `problem["tests"]` (including the 20% held-out split excluded during evolution), logging accuracy (`passed / total`), runtime (`ms`), peak memory (`KB`), and crash count under `problem_report["final_evaluation"]`.
2. **True Fitness Computation & Trigger Monitoring:** Computes $\text{TrueFitness} = F_{\text{best}} \times \frac{\text{FinalPassed}}{\max(\text{FinalTotal}, 1)}$ and records `(agent_id, category, true_fitness, is_passed)` into [`TriggerMonitor`](src/evolution_trigger.py).
3. **Guarded Genome-Level Self-Evolution:** If `TriggerMonitor.evaluate()` yields $E \ge 0.45$ and `enable_evolution=True`, queries [`CollaborationManager`](src/collaboration.py) for successful donor hypotheses in the weak category, snapshots workspaces via [`SystemGuard`](src/system_guard.py), and executes `MetaEvolutionRunner` (`HypothesisEngine -> CloneManager -> CandidateVerifier -> ArenaReferee -> GuardedSelector -> PopulationManager -> EnvironmentManager`), rolling back cleanly on any unhandled exception.

---

<a id="memory-synthesis-workflow"></a>
## 🧠 7. Memory Synthesis Workflow (`MemoryHistorianAgent`)

Following problem runs (or directly via `python run_autonomous.py --memory-only`), [`MemoryHistorianAgent`](src/agents/memory_agent.py) executes:

1. **Delta Detection:** Inspects `memory/agent_memory.txt` for `# SOURCE_REPORT:<filename>` markers and selects unprocessed JSON reports sorted newest-first.
2. **Context Compression & Synthesis:** Extracts problem title, final outcome, generation fitness trajectory, crash/error summaries, and winning language insights, calling `EvoClient` to synthesize `< 300`-word markdown passages containing `LESSON:` lines.
3. **Persistent Append & Vector Indexing:** Appends entries delimited by `---` plus `# SOURCE_REPORT:<filename>`. Subsequent runs load `memory/agent_memory.txt` via `TfidfVectorizer(stop_words="english", ngram_range=(1, 2))` cosine similarity (`balanced`, `successes`, or `failures`).

---

<a id="meta-evolution-workflow"></a>
## 🤖 8. Meta-Evolution Workflow (`Watcher` to `MetaArena`)

When Meta-Evolution executes at the end of `run_autonomous.py` (`--force-meta-evolution`, optional `--meta-target <file>`, or when rolling pass rate drops below `50%`):

```mermaid
flowchart LR
    W["1. Watcher: Scan Last 10 Reports (Rate < 50% or --force)"] --> CB["2. CloneBuilder: AST Extract 1 Method + 2 Parallel LLM Patches"]
    CB --> SJ["3. SourceJudge: 2 LLM Judges Vote Proposal A vs B"]
    SJ --> REF["4. Referee (Non-LLM): Syntax + Import Whitelist + Write-Prefix + Locked Files"]
    REF -->|"PASS"| MA["5. MetaArena Fast Duel: Original vs Challenger Subprocess"]
    REF -->|"FAIL"| HALT["Disqualify & Increment Consecutive Failure Counter (Halt at 3)"]
    MA -->|"Challenger Wins"| PROM["Atomic Replace src/agents/<target>.py & Reset Failure Counter"]
    MA -->|"Original Wins / Tie"| RB["Restore .meta_backup & Increment Failure Counter"]
```

Live execution example verified in the repository: running `python run_autonomous.py --memory-only --force-meta-evolution --meta-target reviewer.py` spawned 2 Architect patches, resolved via `SourceJudge` (Proposal A) and `Referee` (`PASS`), and promoted [`src/agents/reviewer.py`](src/agents/reviewer.py) after winning its `MetaArena` duel (`0.8367` challenger vs. `0.8351` original normalized score).

---

<a id="baseline--ablation-modes"></a>
## 📊 9. Baseline Comparison & Ablation Modes

[`run_autonomous.py`](run_autonomous.py) and [`EvoBreeder`](src/orchestration/breeder.py) implement four comparison baselines and nine modular ablation toggles:

| Mode / Flag | Configuration Applied | Purpose |
|---|---|---|
| `--baseline single-shot` (`baseline_a`) | `pop_size=1`, `gens=1`, evolution/memory/collab/meta-evolution OFF | Pure single-attempt LLM baseline |
| `--baseline iterative` (`baseline_b`) | `pop_size=1`, passes `past_code` + `critic_feedback` without genome mutation/memory/crossover | Standard iterative self-debugging baseline |
| `--baseline static-pop` (`baseline_c`) | Preserves full `pop_size`, feeds `past_code` + `critic_feedback`, disables genetic mutation/memory/crossover | Un-evolved static population sampling |
| `--single-agent` | Python generator only (`pop_size` copies of `GeneratorAgent("Python")`) | Quantifies value of Python+Java+C++ polyglot competition |
| Component Ablation Flags | `--disable-evolution`, `--disable-memory`, `--disable-collaboration`, `--disable-critic`, `--disable-property-testing`, `--disable-mutation`, `--disable-architect`, `--disable-reviewer`, `--disable-optimizer`, `--skip-meta-evolution` | Isolates causal contribution of every architectural subsystem |

---

<a id="license--cross-references"></a>
## 📄 10. License & Documentation Cross-References

- **Copyright & License:** Copyright 2026 **Sayed Seratul Mustakim**, licensed under the [**Apache License, Version 2.0**](LICENSE).
- **Related Technical Documents:**
  - [`README.md`](README.md) — Overview, installation, CLI reference, and verified telemetry across 76 reports
  - [`architecture.md`](architecture.md) — Layered system topology, schemas, Docker sandboxing, and safety gates
  - [`algorithm.md`](algorithm.md) — Complete formal problem statement, mathematical formulations, and pseudocode

<div align="center">
  <h1>🏛️ EvoCode System Architecture</h1>
  <p><strong>Layered Engineering Design, Mathematical Models, Co-Evolutionary Schemas &amp; Defense-in-Depth Safety</strong></p>
  <p>
    <a href="README.md"><img src="https://img.shields.io/badge/Docs-README-1f6feb" alt="README" /></a>
    <a href="workflow.md"><img src="https://img.shields.io/badge/Docs-Workflow-2ea44f" alt="Workflow" /></a>
    <a href="algorithm.md"><img src="https://img.shields.io/badge/Docs-Algorithm%20%26%20Math-8957e5" alt="Algorithm & Math" /></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-blue.svg" alt="License: Apache 2.0" /></a>
  </p>
</div>

> This document specifies the complete software architecture, mathematical models, schema boundaries, sandboxing controls, and recursive self-improvement subsystem of **EvoCode**, aligned directly with the implementation and technical specification.

---

## 📑 Table of Contents

1. [High-Level Layered Architecture](#high-level-layered-architecture)
2. [Layer 1: Intelligence Layer (3-Tier LLM Client & Rate Control)](#layer-1-intelligence-layer)
3. [Layer 2: Agency Layer & Pydantic Genome Schema](#layer-2-agency-layer--genome-schema)
4. [Layer 3: Execution & 4-Layer Evaluation Hierarchy](#layer-3-execution--4-layer-evaluation-hierarchy)
5. [Orchestration Engine (`EvoFlowOrchestrator`)](#orchestration-engine)
6. [Secure Docker Sandboxing & AST Isolation](#secure-docker-sandboxing)
7. [Persistent Memory & Semantic Vector Architecture](#persistent-memory--vector-architecture)
8. [Meta-Evolution & Defense-in-Depth Safety Architecture](#meta-evolution--safety-architecture)
9. [Telemetry, Storage & Persistence Topology](#telemetry-storage--persistence)
10. [License & Documentation Cross-References](#license--cross-references)

---

<a id="high-level-layered-architecture"></a>
## 🏗️ 1. High-Level Layered Architecture

EvoCode decomposes autonomous polyglot software synthesis and repair into four cooperating architectural layers:

| Architectural Layer | Core Responsibility | Primary Modules |
|---|---|---|
| **Intelligence Layer** | Resilient 3-tier LLM routing, key rotation, retry backoff, token-bucket rate control, and hard budget caps | [`src/client.py`](src/client.py), [`src/llm/`](src/llm/groq_provider.py), [`src/rate_limiter.py`](src/rate_limiter.py), [`src/budget_tracker.py`](src/budget_tracker.py) |
| **Agency Layer** | Specialized cognitive personas, declarative Pydantic v2 strategy genomes, and reflection/mutation logic | [`src/agents/`](src/agents/generator.py), [`src/genome.py`](src/genome.py) |
| **Execution Layer** | Hermetic multi-language Docker execution, property-based testing, and multiplicative multi-objective fitness scoring | [`src/sandbox.py`](src/sandbox.py), [`src/property_tester.py`](src/property_tester.py), [`src/fitness_scorer.py`](src/fitness_scorer.py), [`src/agents/evaluators.py`](src/agents/evaluators.py) |
| **Meta & Persistence Layer** | Generational orchestration, TF-IDF vector memory, stagnation triggers, AST-gated source upgrades, and duel promotion | [`src/evoflow.py`](src/evoflow.py), [`src/orchestration/`](src/orchestration/evaluator.py), [`src/meta_evolution/`](src/meta_evolution/watcher.py), [`src/system_guard.py`](src/system_guard.py) |

```mermaid
flowchart TD
    UI["Entry Points: run_autonomous.py | chat.py | evaluate_research.py"] --> ORCH["EvoFlowOrchestrator (src/evoflow.py)"]

    subgraph META["Meta and Orchestration Control Plane"]
        ORCH --> EVAL["EvoEvaluator (src/orchestration/evaluator.py)"]
        ORCH --> BREED["EvoBreeder (src/orchestration/breeder.py)"]
        ORCH --> TRIG["TriggerMonitor (src/evolution_trigger.py)"]
        TRIG --> GUARD["SystemGuard (src/system_guard.py)"]
        MEV["Meta-Evolution Engine: Watcher -> CloneBuilder -> SourceJudge -> Referee -> MetaArena"]
    end

    subgraph AGENCY["Agency Layer (src/agents/)"]
        TPL["TemplateAgent"] --> ARCH["ArchitectAgent"]
        ARCH --> GEN["GeneratorAgent"]
        GEN --> REV["ReviewerAgent"]
        TEST["TesterAgent"]
        FIX["EvoFixerAgent"]
        OPT["OptimizerAgent"]
        VAL["CodeValidatorAgent"]
        CRIT["CriticAgent"]
        MUT["MutatorAgent"]
    end

    subgraph EXEC["Execution and Scoring Layer"]
        PROP["PropertyTester (src/property_tester.py)"] --> SBX["Docker Sandbox (evocode-sandbox)"]
        SBX --> FIT["FitnessScorer (src/fitness_scorer.py)"]
    end

    subgraph INTEL["Intelligence Layer (src/client.py)"]
        T1["Tier 1: Groq Cloud (Rotating Keys)"] --> T2["Tier 2: Ollama Local (Qwen2.5-Coder)"]
        T2 --> T3["Tier 3: OpenRouter Cloud"]
    end

    subgraph STORE["Persistence Layer"]
        DB["SQLite Telemetry (results/evocode.db)"]
        REP["JSON Reports (structured_reports/)"]
        MEM["TF-IDF Vector Memory (memory/agent_memory.txt)"]
    end

    EVAL --> TPL
    REV --> TEST
    TEST --> SBX
    SBX --> FIX
    SBX --> OPT
    FIT --> CRIT
    BREED --> MUT
    INTEL --> AGENCY
    INTEL --> MEV
    MEV --> GEN
    FIT --> DB
    EVAL --> REP
    REP --> MEM
    MEM --> GEN
    MEM --> MUT
```

---

<a id="layer-1-intelligence-layer"></a>
## 🔌 2. Layer 1: Intelligence Layer (3-Tier LLM Client & Rate Control)

[`EvoClient`](src/client.py) decouples all agent reasoning from underlying inference backends through a prioritized **3-tier fallback chain** guarded by [`CallBudgetTracker`](src/budget_tracker.py) and per-provider [`TokenBucketRateLimiter`](src/rate_limiter.py) instances:

1. **Tier 1 — Groq Cloud (`src/llm/groq_provider.py`):** Primary high-speed cloud provider (`GroqProvider`). Loads comma-separated `GROQ_API_KEYS`, indexed `GROQ_API_KEY_*`, or `GROQ_API_KEY` into a round-robin client pool. On HTTP `429 Too Many Requests` / rate-limit errors, automatically rotates keys before triggering retries or falling back. Defaults: `GROQ_RPM = 30`, `GROQ_TPM = 14400`.
2. **Tier 2 — Ollama Local (`src/llm/ollama_provider.py`):** Local OpenAI-compatible inference fallback (`http://localhost:11434/v1`, e.g., `qwen2.5-coder:7b`) providing deterministic local survivability when cloud quotas exhaust. Enabled whenever `OLLAMA_MODEL` is set.
3. **Tier 3 — OpenRouter Cloud (`src/llm/openrouter_provider.py`):** Final cloud safety net (`OPENROUTER_RPM = 10`, `OPENROUTER_TPM = 0`).

### Rate-Limiting Mathematics (`TokenBucketRateLimiter`)

Both Requests-Per-Minute ($\text{RPM}$) and Tokens-Per-Minute ($\text{TPM}$) limits are enforced continuously using monotonic clock replenishment:

$$B_{\text{rpm}}(t) = \min\!\left(C_{\text{rpm}},\; B_{\text{rpm}}(t_0) + (t - t_0)\frac{\text{RPM}}{60}\right), \qquad t_{\text{wait,rpm}} = \frac{1.0 - B_{\text{rpm}}(t)}{\text{RPM} / 60}$$

$$B_{\text{tpm}}(t) = \min\!\left(C_{\text{tpm}},\; B_{\text{tpm}}(t_0) + (t - t_0)\frac{\text{TPM}}{60}\right), \qquad t_{\text{wait,tpm}} = \frac{-B_{\text{tpm}}(t)}{\text{TPM} / 60}$$

Actual token usage from API responses is deducted asynchronously via `update_tokens(actual_tokens)` after completion.

---

<a id="layer-2-agency-layer--genome-schema"></a>
## 🧬 3. Layer 2: Agency Layer & Pydantic Genome Schema

Instead of hardcoding monolithic prompts, EvoCode models behavioral prompt configuration as typed **Pydantic v2 genomes** defined in [`src/genome.py`](src/genome.py). Four co-evolving genome classes share a lineage-tracking base (`BaseGenome`: `parent_id`, `parent_fitness`, `generation_id`):

| Genome Class | Role | Key Evolvable Parameters |
|---|---|---|
| **`AgentGenome`** | Solution synthesis & reflection state | `reasoning` (`planning_strategy`, `reasoning_depth=3`, `self_reflection_policy`), `coding` (`algorithm_selection_strategy`, `implementation_strategy`, `language_specific_policy`), `verification` (`test_generation_policy`, `verification_depth=5`, `failure_diagnosis_strategy`), `learning` (`memory_retrieval_strategy`, `experience_prioritization`), `evolution` (`experimentation_aggressiveness=0.1`, `evidence_threshold=3`, `modification_scope_preference`), `system_instruction_variant`, `temperature=0.5`, `past_code`, `critic_feedback`, `crossover_instruction` |
| **`CriticGenome`** | Failure classification strictness | `strictness_threshold=0.5` ($\in [0,1]$), `heuristic_weights` (`complexity`, `nesting`, `edge_cases`) |
| **`MutatorGenome`** | Mutation operator policy | `mutation_rate=0.1` ($\in [0,1]$), `strategy_preference` (`aggressive`, `conservative`, `balanced`) |
| **`EvaluatorGenome`** | Scoring curve calibration | `sensitivity=1.0` ($\ge 0.1$), `penalty_curve` (`linear`, `exponential`, `step`) |

### Multi-Agent Roles in the Agency Layer

| Agent | Module | Architectural Role |
|---|---|---|
| **`ProblemParserAgent`** | [`src/agents/problem_parser.py`](src/agents/problem_parser.py) | Parses interactive natural-language queries into validated problem JSON + arity-checked test cases |
| **`TemplateAgent`** | [`src/agents/template.py`](src/agents/template.py) | Emits exact function/class skeletons for `Python`, `Java` (`class Solution`), and `C++` |
| **`ArchitectAgent`** | [`src/agents/architect.py`](src/agents/architect.py) | Produces a concise language-agnostic algorithmic blueprint (`Algorithm Choice -> Data Structures -> Logic -> Edge Cases`) cached per problem |
| **`GeneratorAgent`** | [`src/agents/generator.py`](src/agents/generator.py) | Synthesizes code using template, architect plan, `AgentGenome` traits, retrieved memory (`<= 2000` chars), prior failure trace, and crossover hints |
| **`ReviewerAgent`** | [`src/agents/reviewer.py`](src/agents/reviewer.py) | Pre-execution static reviewer (size guard `<= 4000` chars, AST parse guard for Python) fixing edge/off-by-one/type defects before Docker execution |
| **`TesterAgent`** | [`src/agents/tester.py`](src/agents/tester.py) | LLM anti-cheating gate returning `VALID`/`INVALID` to catch hardcoded switch/lookup solutions |
| **`EvoFixerAgent`** | [`src/agents/bugfixer.py`](src/agents/bugfixer.py) | Deduplicates crash traces and proposes surgical repairs **only when crashes occur** (`crash_tests` non-empty) |
| **`OptimizerAgent`** | [`src/agents/optimizer.py`](src/agents/optimizer.py) | Refactors **only 100%-passing code** for lower time/space complexity and idiomatic style, retaining changes only if all tests still pass |
| **`CodeValidatorAgent`** | [`src/agents/code_validator.py`](src/agents/code_validator.py) | Post-sandbox semantic auditor computing confidence and overriding false positives if crash rate $> 20\%$ |
| **`CriticAgent`** | [`src/agents/critic.py`](src/agents/critic.py) | Zero-API deterministic classifier mapping sandbox failures to severity scores and concrete mutation tags |
| **`MutatorAgent`** | [`src/agents/mutator.py`](src/agents/mutator.py) | Hybrid LLM + rule-based mutator guided by failure-prioritized memory and cross-language winner code |

---

<a id="layer-3-execution--4-layer-evaluation-hierarchy"></a>
## 🗺️ 4. Layer 3: Execution & 4-Layer Evaluation Hierarchy

To eliminate false positives and overfitting, EvoCode enforces a **4-Layer Evaluation Protocol**:

1. **Layer 1 — Split Static Base Suite (`src/orchestration/evaluator.py`):** During evolution (`mode="evolve"`), the test suite $T$ is split 80/20:
   $$k = \max(1, \lfloor 0.8 \cdot |T| \rfloor), \qquad T_{\text{base}} = T[0:k]$$
   The remaining tests act as a hidden hold-out checked only during final evaluation after evolution concludes.
2. **Layer 2 — Property-Based Ephemeral Tests (`src/property_tester.py`):** Dynamically injects $n=5$ ephemeral boundary/random cases ($T_{\text{eval}} = T_{\text{base}} \cup T_{\text{prop}}$) unless `--disable-property-testing` is set.
3. **Layer 3A & 3B — Viability Gate & Multiplicative Fitness (`src/fitness_scorer.py`, `src/orchestration/breeder.py`):**
   - **Viability Gate (3A):** Any candidate with $N_{\text{passed}} = 0$ receives unconditional fitness $0.0$ ("LeetCode rule") and is filtered from the breeding pool $\mathcal{V}$ whenever at least one viable candidate exists.
   - **Multiplicative Fitness (3B):** With correctness rate $c(p) = \frac{N_{\text{passed}}}{\max(N_{\text{total}}, 1)}$ and sensitivity gene $\sigma \ge 0.1$:
     $$\text{Fitness}(p) = c(p) \times Q(p)$$
     $$Q(p) = 0.30 \cdot S_{\text{runtime}} + 0.20 \cdot S_{\text{memory}} + 0.20 \cdot S_{\text{efficiency}} + 0.20 \cdot S_{\text{complexity}} + 0.10 \cdot S_{\text{robustness}}$$
   Where sub-scores from [`src/agents/evaluators.py`](src/agents/evaluators.py) are:
   - **Runtime:** Min-max normalized against live population bounds $[r_{\min}, r_{\max}]$ (or baseline $1000\text{ ms}$), scaled by $\sigma$ and clamped to $[0, 1]$.
   - **Memory:** Min-max normalized against population peak KB $[m_{\min}, m_{\max}]$ (or baseline $50000\text{ KB}$), scaled by $\sigma$ and clamped to $[0, 1]$.
   - **Polyglot Cyclomatic Complexity:** Computed via `radon` (Python), `lizard` (Java/C++), or lexical branch counting ($1 + \sum \text{decision\_points}$ across `if`, `elif`, `for`, `while`, `case`, `catch`, `&&`, `||`, `?`):
     $$S_{\text{complexity}} = \text{clamp}_{[0, 1]}\!\left(\sigma \cdot \left(1 - \frac{\text{CC}}{20.0}\right)\right)$$
   - **Polyglot Robustness:** $+0.5$ for `try/except` or `try/catch` blocks plus $+0.5$ for explicit null/empty/boundary guards (`None`, `null`, `nullptr`, `NULL`, `empty`, `isEmpty`), scaled by $\sigma$ and capped at $1.0$.
4. **Layer 4 — Final Full-Suite & Held-Out Evaluation (`src/evoflow.py`):** Evaluates the winning candidate on 100% of problem tests $T$ (`final_evaluation`), gating true fitness by final accuracy:
   $$\text{TrueFitness} = F_{\text{best}} \times \frac{\text{FinalPassed}}{\max(\text{FinalTotal}, 1)}$$
   Also supports zero-evolution held-out benchmark sweeps via `EvoFlowOrchestrator.run_eval_only()` and [`EnvironmentManager`](src/environment.py) adaptive difficulty profiles.

---

<a id="orchestration-engine"></a>
## ⚙️ 5. Orchestration Engine (`EvoFlowOrchestrator`)

[`EvoFlowOrchestrator`](src/evoflow.py) coordinates four synchronized populations (`pop_generator`, `pop_critic`, `pop_mutator`, `pop_evaluator`) through three delegated modules inside [`src/orchestration/`](src/orchestration/evaluator.py):

- **[`EvoEvaluator`](src/orchestration/evaluator.py):** Generates per-problem templates and architectural plans once, evaluates all `pop_size` polyglot genomes concurrently with `asyncio.gather()`, extracts live population runtime/memory bounds (`pop_stats`), runs Critic & Fitness scoring, and records population variance (`statistics.variance` for SQLite telemetry; population variance $\sigma^2$ for report diversity).
- **[`EvoBreeder`](src/orchestration/breeder.py):** Enforces the Viability Gate, retains $k = \min(2, |\mathcal{V}|)$ elites, constructs cross-language crossover prompts linking the highest-scoring solution across Python/Java/C++, invokes [`MutatorAgent`](src/agents/mutator.py), verifies mutated genomes through [`CanaryPipeline`](src/canary.py), and perturbs co-evolving `CriticGenome`, `MutatorGenome`, and `EvaluatorGenome` hyperparameters.
- **[`MetaEvolutionRunner`](src/orchestration/meta_evolution_runner.py):** Interfaces with [`TriggerMonitor`](src/evolution_trigger.py), [`HypothesisEngine`](src/agents/hypothesis_engine.py), [`CloneManager`](src/clone_manager.py), 5-stage deterministic [`CandidateVerifier`](src/candidate_verifier.py), [`ArenaReferee`](src/arena.py), [`GuardedSelector`](src/guarded_selection.py), [`PopulationManager`](src/population.py) (max 5 active agents, SHA-256 deduplication), and [`EnvironmentManager`](src/environment.py).

---

<a id="secure-docker-sandboxing"></a>
## 🔒 6. Secure Docker Sandboxing & AST Isolation

Executing untrusted LLM-generated code directly on the host creates filesystem, network, and denial-of-service hazards. [`Sandbox`](src/sandbox.py) isolates every execution inside ephemeral containers built from [`Dockerfile.sandbox`](Dockerfile.sandbox):

- **Container Image (`Dockerfile.sandbox`):** Based on `python:3.12-slim`, installing `g++`, `default-jdk`, `nlohmann-json3-dev`, `libjsoncpp-dev`, and `/opt/java-libs/json.jar` (`org.json`), executing under a dedicated non-root user (`sandbox_user`).
- **Runtime Resource & Network Constraints (`src/sandbox.py`):**
  - `--rm` (ephemeral container auto-removal after execution)
  - `--network none` (total network air-gap)
  - `--memory 256m` (hard RAM cap)
  - `--cpus 0.5` (CPU core quota throttling)
  - `timeout = 60s` in orchestrator / canary instances (class default `30s`) via `subprocess.run(..., timeout=self.timeout_seconds)`
- **Ephemeral Per-Candidate Workspace & Harness Injection:** Generates isolated workspaces with JSON-driven test runners for:
  - **Python:** `python <file>` with `tracemalloc` peak memory tracking and microsecond timing.
  - **Java:** `javac -cp /opt/java-libs/json.jar Solution.java && java -cp .:/opt/java-libs/json.jar SandboxRunner`.
  - **C++:** `g++ -std=c++17 -I/usr/include solution.cpp -o sol && ./sol`.

---

<a id="persistent-memory--vector-architecture"></a>
## 🧠 7. Persistent Memory & Semantic Vector Architecture

[`MemoryHistorianAgent`](src/agents/memory_agent.py) provides parameter-free continual learning across sessions without modifying model weights:

1. **Incremental Report Tracking:** Scans `memory/agent_memory.txt` for `# SOURCE_REPORT:<filename>` sentinel markers to synthesize only unprocessed JSON logs from `structured_reports/`.
2. **Lesson Distillation:** Distills raw multi-generation JSON dumps into structured passages under 300 words (`Problem: ... | Result: SOLVED/UNSOLVED | Best Fitness: ...` + strategy takeaways + `LESSON:` lines).
3. **TF-IDF Unigram + Bigram Cosine Retrieval:** Embeds stored passages $\mathcal{M}$ and the current query $q$ using `TfidfVectorizer(stop_words="english", ngram_range=(1, 2))` (falling back to a pure-Python word-vector cosine scorer if `scikit-learn` is unavailable):
   $$\text{sim}(q, m_j) = \frac{\mathbf{v}(q) \cdot \mathbf{v}(m_j)}{\|\mathbf{v}(q)\|_2 \, \|\mathbf{v}(m_j)\|_2}$$
4. **Experience Prioritization:** Supports three retrieval modes:
   - `successes`: Adds $+0.25$ similarity bonus to `SOLVED` passages (prioritized for generation).
   - `failures`: Adds $+0.25$ similarity bonus to unsolved passages (prioritized in `MutatorAgent._llm_mutate()` to avoid known crash traps).
   - `balanced`: Selects $\lfloor k/2 \rfloor$ top solved entries and $\lceil k/2 \rceil$ top failed entries.

---

<a id="meta-evolution--safety-architecture"></a>
## 🤖 8. Meta-Evolution & Defense-in-Depth Safety Architecture

EvoCode isolates **source-code self-modification** behind five sequential safety gates inside [`src/meta_evolution/`](src/meta_evolution/watcher.py) plus workspace guards in [`SystemGuard`](src/system_guard.py):

| Stage / Component | Module | Mechanism & Safety Invariant |
|---|---|---|
| **1. `Watcher`** | [`src/meta_evolution/watcher.py`](src/meta_evolution/watcher.py) | Deterministic monitor (zero LLM calls). Scans last $W=10$ chronological JSON reports. Emits `UpgradeTrigger` if rolling pass rate $< 0.50$ (or `force=True`) and halts at `max_failures = 3`. Targets `generator.py`, `architect.py`, `reviewer.py`, `optimizer.py`, `bugfixer.py`, or `template.py`. |
| **2. `CloneBuilder`** | [`src/meta_evolution/clone_builder.py`](src/meta_evolution/clone_builder.py) | Uses Python `ast` to extract *only* the target method (`_build_system_prompt`, `plan`, `review`, `optimize`, `fix`, `generate`), spawns 2 parallel LLM Architects, preserves 4-space indentation, and stages `staging/<agent>_proposal_{a,b}.py`. |
| **3. `SourceJudge`** | [`src/meta_evolution/source_judge.py`](src/meta_evolution/source_judge.py) | Spawns 2 independent LLM reviewers against the original source and proposals; votes A vs. B (ties default conservatively to A). |
| **4. `Referee`** | [`src/meta_evolution/referee.py`](src/meta_evolution/referee.py) | **Hardcoded, non-LLM AST safety gate.** Enforces (1) `ast.parse` syntax validity, (2) strict import whitelist (`ALLOWED_TOP_LEVEL_IMPORTS`), (3) safe-zone writes limited to `src/agents/` and `src/meta_evolution/staging/`, and (4) regex block against referencing locked files (`system_guard.py`, `sandbox.py`, `evoflow.py`, `arena.py`). |
| **5. `MetaArena`** | [`src/meta_evolution/meta_arena.py`](src/meta_evolution/meta_arena.py) | Runs isolated subprocess Fast Duels (`Original` vs. `Challenger`) on [`benchmark_suite.json`](benchmark_suite.json) (`600s` timeout) using backup-and-restore semantics and normalized duel scoring: $$S_{\text{duel}} = \text{clamp}_{[0, 1]}\!\left(0.45 \cdot \bar{f} + 0.35 \cdot f_{\max} + 0.20 \cdot \bar{c} - 0.10 \cdot r_{\text{crash}}\right)$$ Only a strict win (or verified challenger under explicit tie/force modes) atomically promotes to `src/agents/`. |
| **`SystemGuard` & `CloneManager`** | [`src/system_guard.py`](src/system_guard.py), [`src/clone_manager.py`](src/clone_manager.py) | Workspace snapshotting/rollback, 3-crash agent quarantine (`MAX_CRASHES = 3`), and control-plane write isolation (`workspaces/{agent_id}/candidates/`). |

---

<a id="telemetry-storage--persistence"></a>
## 🗄️ 9. Telemetry, Storage & Persistence Topology

| Artifact / Store | Format | Recorded Information |
|---|---|---|
| **SQLite Telemetry (`results/evocode.db`)** | Relational DB ([`src/event_logger.py`](src/event_logger.py)) | 8 indexed tables: `llm_calls`, `test_results`, `fitness_scores`, `mutations`, `agent_genomes`, `critic_feedback`, `validation_results`, `population_stats` |
| **Structured Run Reports (`structured_reports/*.json`)** | Timestamped JSON (`DDMMYYYY_HH-MM-SS.json`) | Mode, timestamps, per-problem generations, `gen_genome_snapshot`, generated code, test outputs, validation, fitness breakdown, critic diagnosis, selection/breeding mutations, `population_diversity`, `population_stats`, `final_evaluation` |
| **Persistent Semantic Memory ([`memory/agent_memory.txt`](memory/agent_memory.txt))** | Structured Plaintext + Sentinels | Distilled narrative entries delimited by `---` with `# SOURCE_REPORT:` tracking tags and `LESSON:` rules |
| **Immutable Evolution Lineage (`workspaces/_memory/`)** | JSON Event Store ([`src/memory_manager.py`](src/memory_manager.py)) | Immutable `EvolutionEvent` records powering cross-lineage `CollaborationManager` strategy lookup |

---

<a id="license--cross-references"></a>
## 📄 10. License & Documentation Cross-References

- **Copyright & License:** Copyright 2026 **Sayed Seratul Mustakim**, licensed under the [**Apache License, Version 2.0**](LICENSE).
- **Related Technical Documents:**
  - [`README.md`](README.md) — Quickstart, CLI flags, installation, and verified benchmark summary
  - [`workflow.md`](workflow.md) — End-to-end runtime execution sequences and conditional control flow
  - [`algorithm.md`](algorithm.md) — Formal mathematical optimization problem, equations, and pseudocode specifications

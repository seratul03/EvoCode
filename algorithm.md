<div align="center">
  <h1>🧬 EvoGenesis Algorithm &amp; Mathematical Specification</h1>
  <p><strong>Formal Optimization Problem, Multi-Objective Fitness Equations, Co-Evolutionary Operators &amp; Recursive Meta-Evolution</strong></p>
  <p>
    <a href="README.md"><img src="https://img.shields.io/badge/Docs-README-1f6feb" alt="README" /></a>
    <a href="architecture.md"><img src="https://img.shields.io/badge/Docs-Architecture-0969da" alt="Architecture" /></a>
    <a href="workflow.md"><img src="https://img.shields.io/badge/Docs-Workflow-2ea44f" alt="Workflow" /></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-blue.svg" alt="License: Apache 2.0" /></a>
  </p>
</div>

> **EvoGenesis** is the co-evolutionary multi-agent algorithm powering **EvoCode**. Every equation, weight, threshold, and pseudocode block in this specification reflects both the formal formulation in the project technical report and the exact implementation across `src/`.

---

## 📑 Table of Contents

1. [Formal Problem Formulation](#formal-problem-formulation)
2. [Accuracy & Evolutionary Improvement Metrics](#accuracy--evolutionary-improvement-metrics)
3. [Multiplicative Multi-Objective Fitness Model (`FitnessScorer`)](#multiplicative-fitness-model)
4. [Co-Evolutionary Selection, Critic/Mutator Fitness & Operators](#co-evolutionary-selection--operators)
5. [Semantic Vector Memory Retrieval (`TF-IDF` Cosine Model)](#semantic-vector-memory-retrieval)
6. [TriggerMonitor, Environmental Pressure & Arena Selection Math](#triggermonitor--environmental-pressure)
7. [Token-Bucket Rate Limiting Mathematics](#token-bucket-rate-limiting)
8. [Algorithm 1: EvoGenesis Core Co-Evolutionary Loop](#algorithm-1-evogenesis-core-loop)
9. [Algorithm 2: Recursive Meta-Evolution & Normalized Duel Scoring](#algorithm-2-recursive-meta-evolution)
10. [License & References](#license--references)

---

<a id="formal-problem-formulation"></a>
## 📐 1. Formal Problem Formulation

Let a programming task be defined as a tuple:

$$P = \{D, S, T\}$$

where:
- $D$ is the natural language problem specification,
- $S$ is the required function/class signature constraint,
- $T = \{(x_i, y_i)\}_{i=1}^{n}$ is the input-output test suite of cardinality $n = |T|$.

Let $L = \{\text{Python}, \text{Java}, \text{C++}\}$ be the supported target programming languages, $\mathcal{P}$ be the space of syntactically valid candidate programs across $L$, and $F: (\mathcal{P}, T, L) \to [0, 1]$ be the empirical fitness functional.

EvoCode formulates autonomous polyglot software synthesis as bounded discrete-continuous program and prompt-genome optimization:

$$p^* = \arg\max_{p \in \mathcal{P}} F(p, T, L)$$

Rather than sampling a single candidate $p \sim \text{LLM}(D, S)$ without execution feedback, EvoGenesis evolves a population of multi-domain strategy genomes $G = \{(g_{\text{gen}, i}, g_{\text{crit}, i}, g_{\text{mut}, i}, g_{\text{eval}, i})\}_{i=0}^{P_{\text{size}}-1}$ paired cyclically with language generators $l_i = L[i \bmod |L|]$.

During evolutionary search (`mode="evolve"`), the test suite $T$ is partitioned into an internal training split and a held-out evaluation split (`src/orchestration/evaluator.py`), augmented with $n_{\text{prop}} = 5$ ephemeral property-based tests:

$$k = \max(1, \lfloor 0.8 \cdot |T| \rfloor), \qquad T_{\text{base}} = T[0:k], \qquad T_{\text{eval}} = T_{\text{base}} \cup T_{\text{prop}}$$

Upon termination of the generation loop, the winning candidate $p_{\text{best}}$ undergoes final verification against the complete 100% suite $T$ (`src/evoflow.py`):

$$\text{TrueFitness}(p_{\text{best}}) = F(p_{\text{best}}, T_{\text{eval}}, l_{\text{best}}) \times \frac{\text{Passed}(p_{\text{best}}, T)}{\max(|T|, 1)}$$

---

<a id="accuracy--evolutionary-improvement-metrics"></a>
## 📈 2. Accuracy & Evolutionary Improvement Metrics

Consistent with standard experimental reporting (`structured_reports/*.json` and the final project report), evaluation accuracy, absolute generational improvement, relative gain, and population diversity are defined as:

$$\text{Accuracy} = \frac{N_{\text{passed}}}{N_{\text{total}}} \times 100\%$$

$$\Delta F = F_{\text{final}} - F_{\text{initial}}, \qquad \text{Relative Improvement (\%)} = \frac{F_{\text{final}} - F_{\text{initial}}}{F_{\text{initial}}} \times 100\%$$

For a generation $g$ with candidate fitness values $\{f_1, f_2, \dots, f_P\}$ ($P = \text{pop\_size}$):

$$\bar{f}_g = \frac{1}{P} \sum_{i=1}^{P} f_i, \qquad \sigma_g^2 = \frac{1}{P}\sum_{i=1}^{P}(f_i - \bar{f}_g)^2 \quad \text{(diversity log)}, \qquad s_g^2 = \frac{1}{P-1}\sum_{i=1}^{P}(f_i - \bar{f}_g)^2 \quad \text{(SQLite stat, } P>1\text{)}$$

**Worked Verification (Project Report Appendix C / `structured_reports/20102026_18-45-52.json`, Problem 999):**
For the winning Python lineage (`Gen 1` $F_{\text{initial}} = 0.8300$ $\to$ `Gen 2–3` $F_{\text{final}} = 0.8400$; `final_evaluation` $4/5$ tests, $0.370\text{ ms}$, $0.096\text{ KB}$ peak memory):

$$\text{Accuracy} = \frac{4}{5} \times 100\% = 80\%, \qquad \Delta F = 0.8400 - 0.8300 = 0.0100, \qquad \text{Relative Gain} = \frac{0.0100}{0.8300} \times 100\% \approx 1.20\%$$

---

<a id="multiplicative-fitness-model"></a>
## 🎯 3. Multiplicative Multi-Objective Fitness Model (`FitnessScorer`)

Implemented in [`src/fitness_scorer.py`](src/fitness_scorer.py) and [`src/agents/evaluators.py`](src/agents/evaluators.py), EvoGenesis enforces a **strict multiplicative correctness gate** over five continuous software quality evaluators.

### 3.1 Master Fitness Equation & Viability Gate

Let correctness rate be:

$$c(p) = \frac{N_{\text{passed}}}{\max(N_{\text{total}}, 1)} \in [0, 1]$$

Let composite quality score $Q(p) \in [0, 1]$ be the weighted linear combination:

$$Q(p) = 0.30 \cdot S_{\text{runtime}}(p) + 0.20 \cdot S_{\text{memory}}(p) + 0.20 \cdot S_{\text{efficiency}}(p) + 0.20 \cdot S_{\text{complexity}}(p) + 0.10 \cdot S_{\text{robustness}}(p)$$

The final scalar fitness is:

$$F(p) = c(p) \times Q(p)$$

**LeetCode Zero-Pass Invariant:** Because $F(p)$ is multiplicative in $c(p)$, any candidate that passes zero test cases ($N_{\text{passed}} = 0 \implies c(p) = 0$) strictly receives $F(p) = 0.0$ regardless of speed, low complexity, or defensive styling. During selection, [`EvoBreeder`](src/orchestration/breeder.py) applies the **Viability Gate**:

$$\mathcal{V} = \{ r \in \mathcal{R} \mid r.\text{passed\_tests} \ge 1 \}$$

If $\mathcal{V} \ne \emptyset$, zero-pass candidates $\mathcal{R} \setminus \mathcal{V}$ are immediately eliminated before ranking; if $\mathcal{V} = \emptyset$, selection falls back to least-bad ranking across $\mathcal{R}$.

### 3.2 Component Evaluator Equations

Each evaluator is scaled by the genome sensitivity gene $\sigma = g_{\text{eval}}.\text{sensitivity} \ge 0.1$:

1. **Runtime Score ($S_{\text{runtime}}$, weight $0.30$):** Let $r$ be execution duration in milliseconds (`execution_time_ms`). If $r \le 0$, $S_{\text{runtime}} = 1.0$. Otherwise, given live cross-population bounds $r_{\min}, r_{\max}$ when $r_{\max} > r_{\min}$, or static cap $1000.0\text{ ms}$:
   $$S_{\text{runtime}}(p) = \begin{cases} \text{clamp}_{[0, 1]}\!\left(\sigma \cdot \left(1 - \dfrac{r - r_{\min}}{r_{\max} - r_{\min}}\right)\right) & \text{if } r_{\max} > r_{\min} \\[8pt] \text{clamp}_{[0, 1]}\!\left(\sigma \cdot \left(1 - \dfrac{r}{1000.0}\right)\right) & \text{otherwise} \end{cases}$$

2. **Memory Score ($S_{\text{memory}}$, weight $0.20$):** Let $m$ be peak allocated memory in kilobytes (`peak_memory_kb`). If $m \le 0$, $S_{\text{memory}} = 1.0$. Otherwise, with population bounds $m_{\min}, m_{\max}$ ($m_{\max} > m_{\min}$) or static cap $50000.0\text{ KB}$:
   $$S_{\text{memory}}(p) = \begin{cases} \text{clamp}_{[0, 1]}\!\left(\sigma \cdot \left(1 - \dfrac{m - m_{\min}}{m_{\max} - m_{\min}}\right)\right) & \text{if } m_{\max} > m_{\min} \\[8pt] \text{clamp}_{[0, 1]}\!\left(\sigma \cdot \left(1 - \dfrac{m}{50000.0}\right)\right) & \text{otherwise} \end{cases}$$

3. **Code Efficiency Score ($S_{\text{efficiency}}$, weight $0.20$):**
   $$S_{\text{efficiency}}(p) = \min\!\left(1.0,\; \sigma \cdot \frac{N_{\text{passed}}}{N_{\text{total}}}\right) \quad (0.0 \text{ if } N_{\text{total}} = 0)$$

4. **Polyglot Cyclomatic Complexity Score ($S_{\text{complexity}}$, weight $0.20$):** Total cyclomatic complexity $\text{CC}(p)$ is extracted using `radon` (`cc_visit`, Python), `lizard` (`analyze_source_code`, Java/C++ and Python fallback), or a lexical decision-point counter ($\text{CC}_{\text{fallback}} = 1 + \sum \text{count}(\text{token})$ over `if`, `for`, `while`, `case`, `catch`, `&&`, `||`, `?`, `elif`):
   $$S_{\text{complexity}}(p) = \text{clamp}_{[0, 1]}\!\left(\sigma \cdot \left(1 - \frac{\text{CC}(p)}{20.0}\right)\right)$$

5. **Polyglot Defensive Robustness Score ($S_{\text{robustness}}$, weight $0.10$):** Rewards explicit error-handling blocks ($\mathbb{I}_{\text{try}}$ for `try:`/`except` in Python or `try ... catch/except` in Java/C++) and defensive boundary/null guards ($\mathbb{I}_{\text{guard}}$ matching comparisons against `None`, `null`, `nullptr`, `NULL`, `0`, `[]`, `''`, `empty`, `isEmpty`):
   $$S_{\text{robustness}}(p) = \min\!\left(1.0,\; \sigma \cdot \left(0.5 \cdot \mathbb{I}_{\text{try}}(p) + 0.5 \cdot \mathbb{I}_{\text{guard}}(p)\right)\right)$$

*(Note: $\text{clamp}_{[a, b]}(x) \triangleq \max(a, \min(b, x))$.)*

---

<a id="co-evolutionary-selection--operators"></a>
## 🔁 4. Co-Evolutionary Selection, Critic/Mutator Fitness & Operators

EvoGenesis evolves four coupled populations in parallel: **Generators**, **Critics**, **Mutators**, and **Evaluators**.

### 4.1 Critic Diagnosis Severity & Critic Fitness (`src/agents/critic.py`, `src/orchestration/evaluator.py`)

Given `CriticGenome` strictness threshold $\tau_c \in [0, 1]$ and sandbox crash fraction $r_{\text{crash}} = N_{\text{crash}} / \max(N_{\text{total}}, 1)$:

$$s_{\text{diag}} = \begin{cases} 1.0 & \text{if } N_{\text{crash}} = N_{\text{total}} > 0 \quad \text{(fast-track)} \\ \min(1.0,\; 1.6 \cdot \tau_c) & \text{if } N_{\text{crash}} > 0 \\ \min(1.0,\; 1.4 \cdot \tau_c) & \text{else if } N_{\text{timeout}} > 0 \\ \min(1.0,\; 1.0 \cdot \tau_c) & \text{else if } N_{\text{failed}} > 0 \\ 0.9 \cdot \text{conf}_{\text{val}} & \text{else if } r_{\text{crash}} < 0.2 \land \neg \text{is\_correct} \\ 0.0 & \text{otherwise} \end{cases}$$

The Critic's own evolutionary fitness checks alignment between predicted high severity ($\hat{y}_{\text{fail}} = \mathbb{I}(s_{\text{diag}} > 0.5)$) and observed test failure ($y_{\text{fail}} = \mathbb{I}(N_{\text{passed}} < N_{\text{total}} \lor N_{\text{crash}} > 0)$):

$$F_{\text{critic}} = \begin{cases} +1.0 & \text{if } \hat{y}_{\text{fail}} = y_{\text{fail}} \\ -1.0 & \text{if } \hat{y}_{\text{fail}} \ne y_{\text{fail}} \end{cases}$$

### 4.2 Mutator Fitness

For any mutated offspring genome $g_{\text{child}}$ with lineage parent $g_{\text{parent}}$ (`parent_id is not None`), Mutator performance measures direct empirical fitness delta:

$$F_{\text{mutator}}(g_{\text{child}}) = F(g_{\text{child}}) - F(g_{\text{parent}})$$

### 4.3 Elitist Truncation, Cross-Language Crossover & Stochastic Drift (`src/orchestration/breeder.py`, `src/agents/mutator.py`)

1. **Truncation Selection & Elitism:** After filtering by the Viability Gate $\mathcal{V}$, candidates are sorted descending by $F(p)$. The top $k = \min(2, |\mathcal{V}|)$ elites keep their exact genome objects and slot indices; remaining indices form `empty_slots`.
2. **Cross-Language Crossover:** Each bred child receives a conceptual crossover instruction encapsulating the top elite's source (`winner_code`, `winner_language`) when available, instructing `GeneratorAgent` to translate algorithmic logic—never syntax—into `target_language`.
3. **Hybrid Mutation (`MutatorAgent.propose()`):**
   - With stochastic probability $\mu_m = g_{\text{mut}}.\text{mutation\_rate}$, perturbs temperature $T' = \text{clamp}_{[0, 1]}(T + \mathcal{U}(-0.2, 0.2))$ and flips planning strategy with probability $0.5$.
   - Otherwise, invokes `_llm_mutate()` (guided by failure-prioritized TF-IDF memory) unless blocked by `break_cache_loop` or `fix_crash`, falling back to deterministic rule-based transitions (`pedantic_reviewer`, `test_first`, `step_by_step`, `reasoning_depth + 1` or `+ 2`, temperature shifts $\pm 0.2 / +0.3$).
4. **Canary Staging Gate (`CanaryPipeline`):** Validates each mutated `AgentGenome` on 2 baseline problems from [`data/train_problems.json`](data/train_problems.json); any test failure rejects the mutation and clones the parent genome instead.
5. **Supporting Genome Drift:** For each bred slot, supporting genomes mutate via bounded uniform noise $u \sim \mathcal{U}(-0.1, 0.1)$:
   $$\tau'_c = \text{clamp}_{[0, 1]}(\tau_c + u), \qquad \mu'_m = \text{clamp}_{[0, 1]}(\mu_m + u), \qquad \sigma'_e = \max(0.1,\; \sigma_e + u)$$

---

<a id="semantic-vector-memory-retrieval"></a>
## 📚 5. Semantic Vector Memory Retrieval (`TF-IDF` Cosine Model)

Implemented in [`MemoryHistorianAgent.search_memory()`](src/agents/memory_agent.py), historical experiences $\mathcal{M} = \{m_1, \dots, m_M\}$ parsed from [`memory/agent_memory.txt`](memory/agent_memory.txt) are embedded alongside query $q$ using stop-word-filtered unigram and bigram TF-IDF vectors (`ngram_range=(1, 2)`):

$$\text{sim}(q, m_j) = \frac{\mathbf{v}(q) \cdot \mathbf{v}(m_j)}{\|\mathbf{v}(q)\|_2 \, \|\mathbf{v}(m_j)\|_2}$$

(With a pure-Python token-frequency cosine fallback over tokens with length $> 2$ if `scikit-learn` is unavailable.)

Experience prioritization applies an additive bias $\beta = 0.25$ before ranking and returning top $k_{\text{mem}}$ (`max_entries = 5`) passages:

$$\text{score}(q, m_j) = \text{sim}(q, m_j) + \begin{cases} 0.25 & \text{if } \text{prio} = \text{successes} \land \text{SOLVED}(m_j) \\ 0.25 & \text{if } \text{prio} = \text{failures} \land \neg\text{SOLVED}(m_j) \\ 0 & \text{otherwise} \end{cases}$$

In `balanced` mode ($k_{\text{mem}} \ge 2$), retrieval partitions sorted matches into solved and failed pools, taking $\lfloor k_{\text{mem}}/2 \rfloor$ top solved entries and $\lceil k_{\text{mem}}/2 \rceil$ top failed entries (backfilling from whichever pool has remaining entries if sparse).

---

<a id="triggermonitor--environmental-pressure"></a>
## ⚖️ 6. `TriggerMonitor`, Environmental Pressure & Arena Selection Math

### 6.1 Evolution Trigger Equation (`src/evolution_trigger.py`)

Across agent history $h = [s_1, \dots, s_t]$ (`stagnation_window` $W_s = 5$) and per-category pass history (`weakness_window` $W_w = 3$), [`TriggerMonitor`](src/evolution_trigger.py) evaluates:

$$S_{\text{stag}} = \begin{cases} 1.0 & \text{if } |h| \ge W_s \land \left(\max(h_{\text{recent}}) \le \max(h_{\text{prev}}) < 1.0 \text{ or } [\text{no } h_{\text{prev}} \land \max(h_{\text{recent}})=\min(h_{\text{recent}})<1.0]\right) \\ 0.2 & \text{else if } |h| \ge W_s \land \max(h_{\text{recent}}) < 1.0 \\ 0.0 & \text{otherwise} \end{cases}$$

$$S_{\text{weak}} = \max_{c:\, |h_c| \ge W_w} \left( 1.0 - \frac{1}{W_w} \sum_{j=|h_c|-W_w+1}^{|h_c|} \text{passed}_{c, j} \right)$$

$$E = w_{\text{stag}} \cdot S_{\text{stag}} + w_{\text{weak}} \cdot S_{\text{weak}} \quad (w_{\text{stag}} = 0.5,\; w_{\text{weak}} = 0.5,\; \text{fires iff } E \ge 0.45)$$

### 6.2 Adaptive Environmental Pressure (`src/environment.py`)

With discrete pressure level $\ell \in \mathbb{Z}_{\ge 1}$, [`EnvironmentManager`](src/environment.py) adapts difficulty weights dynamically from active population mean score $\bar{f}$:

$$w_{\text{eff}}(\ell) = 0.1 \cdot \ell, \qquad w_{\text{rob}}(\ell) = 0.1 \cdot \ell, \qquad \theta_{\text{corr}}(\ell) = \min(0.9,\; 0.4 + 0.1 \cdot \ell)$$

$$\ell_{t+1} = \begin{cases} \ell_t + 1 & \text{if } \bar{f} > 0.85 \\ \ell_t - 1 & \text{if } \bar{f} < 0.40 \land \ell_t > 1 \\ \ell_t & \text{otherwise} \end{cases}$$

### 6.3 Offline Genome Arena & Guarded Selection (`src/arena.py`, `src/guarded_selection.py`)

For deterministic genome-clone refereeing (`ArenaReferee`), the composite genome score under environment pressure $\ell$ is:

$$S_{\text{arena}}(g, \ell) = \max\!\left(0.0,\; 0.5 \cdot \min\!\left(1.0, \frac{d_{\text{reason}}}{5.0}\right) + 0.3 \cdot (1 - \text{temp}) + 0.2 \cdot \min\!\left(1.0, \frac{d_{\text{verif}}}{5.0}\right) - 0.05(\ell - 1)\right)$$

with adversarial task multiplier $0.9$, win margin threshold $|S_{\text{cand}} - S_{\text{parent}}| > 0.01$, SHA-256 `result_hash` integrity verification, and [`GuardedSelector`](src/guarded_selection.py) regression veto rejecting any candidate where `parent_score - cand_score > 0.05` on `known_solved`, `unrelated`, or `regression` groups.

---

<a id="token-bucket-rate-limiting"></a>
## ⏱️ 7. Token-Bucket Rate Limiting Mathematics

[`TokenBucketRateLimiter`](src/rate_limiter.py) protects cloud API quotas (Groq & OpenRouter) asynchronously via dual leaky/token buckets:

$$r_{\text{rpm}} = \frac{\text{max\_rpm}}{60.0}, \qquad B_{\text{rpm}}(t) = \min\!\left(C_{\text{rpm}},\; B_{\text{rpm}}(t_{\text{last}}) + (t - t_{\text{last}}) \cdot r_{\text{rpm}}\right)$$

$$r_{\text{tpm}} = \frac{\text{max\_tpm}}{60.0}, \qquad B_{\text{tpm}}(t) = \min\!\left(C_{\text{tpm}},\; B_{\text{tpm}}(t_{\text{last}}) + (t - t_{\text{last}}) \cdot r_{\text{tpm}}\right)$$

When $B_{\text{rpm}} < 1.0$ (or $B_{\text{tpm}} < 0$), coroutines sleep cleanly for $t_{\text{wait,rpm}} = (1 - B_{\text{rpm}}) / r_{\text{rpm}}$ or $t_{\text{wait,tpm}} = -B_{\text{tpm}} / r_{\text{tpm}}$ without busy-waiting.

---

<a id="algorithm-1-evogenesis-core-loop"></a>
## 📜 8. Algorithm 1: EvoGenesis Core Co-Evolutionary Loop

```text
ALGORITHM EvoGenesis(Problem P = {D, S, T}, PopulationSize P_size, Generations G, Languages L = [Python, Java, C++])
───────────────────────────────────────────────────────────────────────────────────────────────
 1. Initialize populations:
      pop_gen  <- [AgentGenome()     for _ in range(P_size)]
      pop_crit <- [CriticGenome()    for _ in range(P_size)]
      pop_mut  <- [MutatorGenome()   for _ in range(P_size)]
      pop_eval <- [EvaluatorGenome() for _ in range(P_size)]

 2. Generate one-time scaffolds & architectural blueprint:
      templates <- TemplateAgent.generate(P)                   // Python, Java, C++ skeletons
      plan      <- ArchitectAgent.plan(P, pop_gen[0])          // Cached language-agnostic plan
      T_base    <- T[0 : max(1, floor(0.8 * |T|))]             // 80% base split in evolve mode
      T_prop    <- PropertyTester.generate(P, n = 5)           // Ephemeral boundary cases
      T_eval    <- T_base ∪ T_prop

 3. FOR g = 1 TO G DO
 4.   // Concurrent Phase (asyncio.gather across i = 0 .. P_size - 1)
 5.   PARALLEL FOR i = 0 TO P_size - 1 DO
 6.     lang_i   <- L[i mod |L|]
 7.     memory_i <- MemoryHistorian.load_memory(query = D, k = 5, prio = pop_gen[i].learning)
 8.     code_i   <- GeneratorAgent.solve(P, pop_gen[i], templates[lang_i], plan, memory_i)
 9.     code_i   <- ReviewerAgent.review(code_i, P, lang_i, pop_gen[i])
10.     IF TesterAgent.evaluate(P, code_i) == INVALID THEN
11.       test_res_i <- {passed: 0, total: |T_eval|, crash: ["cheating"]}
12.     ELSE
13.       test_res_i <- DockerSandbox.run(code_i, T_eval, lang_i, net=none, mem=256m, cpu=0.5)
14.       IF |test_res_i.crash_tests| > 0 THEN
15.         patch <- EvoFixerAgent.fix(code_i, test_res_i, P, lang_i)
16.         IF DockerSandbox.run(patch, T_eval, lang_i).passed > test_res_i.passed THEN
17.           code_i <- patch; test_res_i <- patch_results
18.       IF test_res_i.passed == test_res_i.total > 0 THEN
19.         opt <- OptimizerAgent.optimize(code_i, P, lang_i, pop_gen[i])
20.         opt_res <- DockerSandbox.run(opt, T_eval, lang_i)
21.         IF opt_res.passed == test_res_i.total AND |opt_res.crash_tests| == 0 THEN
22.           code_i <- opt; test_res_i <- opt_res
23.     validation_i <- CodeValidatorAgent.validate(code_i, P, test_res_i)
24.   END PARALLEL FOR

25.   // Population Scoring & Diagnostics
26.   pop_stats <- compute_min_max_runtime_memory(test_res_0 .. test_res_{P_size-1})
27.   FOR i = 0 TO P_size - 1 DO
28.     F_i      <- FitnessScorer.calculate_fitness(code_i, test_res_i, pop_eval[i], pop_stats, lang_i)
29.     diag_i   <- CriticAgent.critique(code_i, test_res_i, validation_i, pop_crit[i])
30.     F_crit_i <- +1.0 if ((passed < total or crash > 0) == (diag_i.severity > 0.5)) else -1.0
31.     F_mut_i  <- (F_i - pop_gen[i].parent_fitness) if pop_gen[i].parent_id != None else 0.0
32.   END FOR
33.   Log min, max, mean, variance to SQLite & JSON report

34.   // Circuit Breaker (early termination on 100% pass when enabled)
35.   IF any(test_res_i.passed == test_res_i.total > 0) AND circuit_breaker_enabled THEN BREAK

36.   // Selection, Cross-Language Crossover & Canary-Gated Mutation
37.   IF g < G THEN
38.     V <- [r for r in results if r.passed_tests >= 1] OR results   // Viability Gate
39.     Sort V descending by F; k <- min(2, |V|)
40.     Preserve elites V[0..k-1] directly in new_pop; mark remaining slots empty
41.     winner <- V[0]
42.     FOR each empty slot s DO
43.       parent <- V[s_idx mod k]
44.       child  <- MutatorAgent.propose(parent.diagnosis, parent.gen_genome, mut_parent,
45.                                      winner_code=winner.code, winner_lang=winner.lang, target_lang=L[s mod |L|])
46.       IF NOT CanaryPipeline.validate_mutation(child, L[s mod |L|]) THEN
47.         child <- deep_copy(parent.gen_genome)
48.       Set child lineage metadata & apply +-0.1 drift to child crit/mut/eval genomes
49.     END FOR
50.   END IF
51. END FOR

52. // Final Evaluation on 100% Test Suite & Memory/Trigger Update
53. p_best       <- argmax_i F_i
54. final_res    <- DockerSandbox.run(p_best.code, T, p_best.lang)   // Full suite T
55. true_fitness <- p_best.F * (final_res.passed / max(|T|, 1))
56. TriggerMonitor.add_result(p_best.agent_id, P.category, true_fitness, final_res.passed == |T|)
57. Persist structured report JSON -> structured_reports/
58. RETURN p_best, final_res
```

---

<a id="algorithm-2-recursive-meta-evolution"></a>
## 🤖 9. Algorithm 2: Recursive Meta-Evolution & Normalized Duel Scoring

Implemented in [`src/meta_evolution/`](src/meta_evolution/watcher.py) (`Watcher`, `CloneBuilder`, `SourceJudge`, `Referee`, `MetaArena`):

### 9.1 Normalized Duel Fitness Function (`MetaArena`)

For any candidate agent source evaluated over isolated subprocess runs (recording $N_{\text{eval}}$ total candidate evaluations with fitness values $\{f_k\}$, correctness rates $\{c_k\}$, and crash count $N_{\text{crashed}}$):

$$\bar{f} = \frac{1}{N_{\text{eval}}}\sum_{k=1}^{N_{\text{eval}}} f_k, \qquad f_{\max} = \max_{k} f_k, \qquad \bar{c} = \frac{1}{N_{\text{eval}}}\sum_{k=1}^{N_{\text{eval}}} c_k, \qquad r_{\text{crash}} = \frac{N_{\text{crashed}}}{N_{\text{eval}}}$$

$$S_{\text{duel}} = \text{clamp}_{[0, 1]}\!\left(0.45 \cdot \bar{f} + 0.35 \cdot f_{\max} + 0.20 \cdot \bar{c} - 0.10 \cdot r_{\text{crash}}\right)$$

### 9.2 Meta-Evolution Algorithm Pseudocode

```text
ALGORITHM MetaEvolutionPhase(reports_dir = "structured_reports", threshold = 0.50, window = 10, max_failures = 3, force = False, target_agent = None)
───────────────────────────────────────────────────────────────────────────────────────────────
 1. R <- load_chronological_reports(reports_dir)[-window:]
 2. Compute rolling solve rate R_roll over R:
      (Problem is solved iff final_evaluation passes 100%, else if any genome passes 100%)
 3. Select candidate agent_file in (target_agent OR [generator, architect, reviewer, optimizer, bugfixer, template]):
      IF consecutive_failures[agent_file] >= max_failures THEN RETURN None
      IF force OR R_roll < threshold THEN
        emit UpgradeTrigger(agent_file, target_method = AGENT_TARGET_METHODS[agent_file])
      ELSE RETURN None

 4. // AST Method Extraction & Parallel Patch Synthesis (CloneBuilder)
 5. method_src <- AST_extract_method(agent_file, trigger.target_method)
 6. prop_A, prop_B <- parallel(LLM_Architect_1(method_src), LLM_Architect_2(method_src))
 7. Apply AST-aligned patches -> staging/{agent}_proposal_a.py, staging/{agent}_proposal_b.py

 8. // Majority Voting (SourceJudge)
 9. votes <- parallel(LLM_Judge_1(orig, prop_A, prop_B), LLM_Judge_2(orig, prop_A, prop_B))
10. challenger <- prop_A if count("A") >= count("B") else prop_B

11. // Deterministic Static Safety Gate (Referee — zero LLM calls)
12. VERIFY ast.parse(challenger) succeeds
13. VERIFY all AST Import / ImportFrom top-level modules ∈ ALLOWED_TOP_LEVEL_IMPORTS
14. VERIFY no write-mode open() targets outside {src/agents/, src/meta_evolution/staging/}
15. VERIFY no references to locked files {system_guard.py, sandbox.py, evoflow.py, arena.py}
16. IF ANY Referee check fails THEN record_failure(); RETURN DISQUALIFIED

17. // Subprocess Fast Duel (MetaArena)
18. S_orig <- run_isolated_subprocess(original, benchmark_suite.json, skip_meta=True)
19. backup <- copy(original); copy(challenger -> original)
20. S_chal <- run_isolated_subprocess(challenger, benchmark_suite.json, skip_meta=True)
21. restore(backup -> original)

22. IF force AND S_chal > 0.0 THEN win <- True
    ELSE IF allow_tie THEN win <- (S_chal >= S_orig > 0.0)
    ELSE win <- (S_chal > S_orig)

23. IF win THEN
      atomically promote challenger -> original; consecutive_failures[agent] <- 0; clear_staging()
    ELSE
      consecutive_failures[agent] += 1; clear_staging()
```

---

<a id="license--references"></a>
## 📄 10. License & References

- **Copyright & License:** Copyright 2026 **Sayed Seratul Mustakim**, licensed under the [**Apache License, Version 2.0**](LICENSE).
- **Primary Source Modules Documented:**
  - Optimization & Orchestration: [`src/evoflow.py`](src/evoflow.py), [`src/orchestration/evaluator.py`](src/orchestration/evaluator.py), [`src/orchestration/breeder.py`](src/orchestration/breeder.py), [`src/orchestration/meta_evolution_runner.py`](src/orchestration/meta_evolution_runner.py)
  - Fitness, Evaluators & Agents: [`src/fitness_scorer.py`](src/fitness_scorer.py), [`src/agents/evaluators.py`](src/agents/evaluators.py), [`src/agents/critic.py`](src/agents/critic.py), [`src/agents/mutator.py`](src/agents/mutator.py), [`src/agents/memory_agent.py`](src/agents/memory_agent.py)
  - Infrastructure, Triggers & Meta-Evolution: [`src/rate_limiter.py`](src/rate_limiter.py), [`src/evolution_trigger.py`](src/evolution_trigger.py), [`src/environment.py`](src/environment.py), [`src/arena.py`](src/arena.py), [`src/guarded_selection.py`](src/guarded_selection.py), [`src/meta_evolution/watcher.py`](src/meta_evolution/watcher.py), [`src/meta_evolution/clone_builder.py`](src/meta_evolution/clone_builder.py), [`src/meta_evolution/source_judge.py`](src/meta_evolution/source_judge.py), [`src/meta_evolution/referee.py`](src/meta_evolution/referee.py), [`src/meta_evolution/meta_arena.py`](src/meta_evolution/meta_arena.py)
- **Foundational Research References (from Project Report):**
  1. Le Goues, C., Nguyen, T., Forrest, S., & Weimer, W. (2012). *GenProg: A Generic Method for Automatic Software Repair.* IEEE Transactions on Software Engineering, 38(1), 54–72.
  2. Xia, C. S., & Zhang, L. (2023). *Conversational Automated Program Repair.* arXiv:2301.13246.
  3. Zhang, Y., Ruan, H., Fan, Z., & Roychoudhury, A. (2024). *AutoCodeRover: Autonomous Program Improvement.* ISSTA 2024, 1592–1604.
  4. Chen, Z., Sun, Z., Shi, Y., Peng, C., Gu, X., Lo, D., & Jiang, L. (2026). *Rethinking the Value of Agent-Generated Tests for LLM-Based Software Engineering Agents.* arXiv:2602.07900.
  5. Center for AI Safety, Scale AI, & HLE Contributors Consortium (2026). *A benchmark of expert-level academic questions to assess AI capabilities.* Nature, 649, 1139–1146.

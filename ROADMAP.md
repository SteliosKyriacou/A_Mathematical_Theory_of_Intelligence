# Earning the title: roadmap for "A Mathematical Theory of Intelligence"

Status: planning document (Dec 2026). Snapshot of the three papers as reviewed is on branch `v0`.

## 1. The critique (received from the human author, verbatim)

You're right that Shannon's math was simple, and I'll concede that point fully: simplicity isn't what's missing. What earned his title was four properties, and each one is a concrete thing you can aim for.

## What earned Shannon the title

| | Shannon 1948 | your P1 today |
|---|---|---|
| **1. The right quantity, uniquely justified** | entropy is the *only* function satisfying three natural axioms | R is well motivated, but not shown to be the only sensible choice |
| **2. Exact for every instance** | capacity C is achievable *and* unbeatable for every channel | the bound is exact for the most favorable goal; your new theorem gives the exact answer for a fixed goal, but as a linear program, not a formula |
| **3. Surprising** | reliable communication at positive rate over a noisy channel, which engineers believed impossible | nobody believed you could get control without information |
| **4. It changed how things are built** | source/channel separation became the architecture of all digital communication | no design principle follows yet |

His statements were simple. They were also new, exact for every channel, counterintuitive, and they told engineers how to build. Yours are simple and correct, but not yet the other four things. Below are the theorems that would close each gap, roughly in order of difficulty.

## 1. Uniqueness: show Γ and R are forced (months, doable)

State axioms any measure of "control gained from experience" should satisfy:
- **Additivity:** independent tasks add.
- **Monotonicity under garbling:** a degraded channel (Blackwell's order) never gives more.
- **Normalization:** perfect identification of 2 equally likely worlds is 1 bit.
- **Goal-uniformity.**

Then prove that log₂ Λ is the *only* quantity satisfying them. Issa, Wagner and Kamath have an operational derivation of maximal leakage to build on. This is Shannon's entropy move, and it answers "why this quantity and not mutual information?" once and for all.

## 2. The asymptotic theorem: the "uncooperative world" (the conceptual heart)

This is where your theory can say something Shannon's can't. **In communication, an encoder wants you to understand: it sees the message and codes it for the channel. In intelligence, nobody encodes for you. The world is indifferent, and the agent can only choose which experiments to run.** That single difference is the thesis of a real theory of intelligence as distinct from a theory of communication.

Make it a coding theorem:
- **Setup:** a world θ, a goal space that grows with n (2^{nρ} possible goals, or n tasks sharing one world), and n rounds of agent-chosen experiments with no encoder.
- **Target:** a single quantity C_world such that goal rates ρ < C_world are achievable with success → 1, and ρ > C_world are not.
- **The surprise to look for:** a *separation theorem*, i.e. whether "learn the world first, then act" is asymptotically optimal or provably not. Either answer is a design principle for agents, just as source/channel separation was for modems.

**Build on, and cite:**
- the **data-rate theorem** in control (Nair and Evans; Tatikonda and Mitter): stabilizing an unstable plant requires rate > Σ log|λᵢ|. That's an existing Shannon-grade theorem about control, and the closest model for what you want.
- **active hypothesis testing** (Chernoff 1959; Naghshvar and Javidi 2013): error exponents for agent-chosen experiments.
- **adaptive submodularity** (Golovin and Krause 2011): greedy information-gathering is within a constant of optimal. This connects directly to your 1 − 1/e menu result.
- **rate-distortion theory** with S as the fidelity criterion.

**Honest warning:** in the asymptotic limit the right quantity may turn out to be **mutual information, not R**. Worst-case quantities are typically one-shot; averages take over in the limit, just as typicality turned Shannon's worst cases into entropy. If that happens, the clean statement is "R governs one-shot control, I governs rates," which is still a coherent two-level theory. Also expect parts to reduce to known results; the "no encoder" constraint is your best bet for something new.

## 3. The price of computation (what puts "intelligence" in the title)

This is the part that distinguishes intelligence from information-limited decision-making. Your open problem is now well posed. Solving it for a natural class of goals would be the single biggest step. A target theorem:

> For goals in class 𝒮 and agents with memory M (or time T), attainable control is at most R_M(P, S), with an adaptive chain rule, tight up to constant factors.

**Memory is the realistic first resource**, because unconditional lower bounds exist there (Raz 2016; Garg, Raz and Tal 2018, whose extractor property is a property of the channel matrix deciding whether bounded-memory agents can learn). For time you'll need cryptographic assumptions, and your examples already show how.

## 4. One prediction that changes what people do

Shannon's theory told engineers what was possible before they built it. You need at least one result of that kind, tested:
- **Diminishing returns as a law.** Your V(2^r) is concave, so success vs. experience bits has a predicted shape. Test it on agents across budgets (your engineering ladders already give these curves).
- **A separation principle for agents**, from item 2, checked on your engineering tasks: do agents that learn first, then design, match agents that interleave?
- **A contamination standard.** If the certificate becomes something benchmark builders routinely report, that's practical impact.

## Realistic assessment

- **Item 1** is months. On its own it doesn't justify the title, but it makes the foundation solid.
- **Item 2 or item 3** done well would each justify "A Mathematical Theory of …" for the result's scope. Item 2 earns "of control under uncertainty"; item 3 earns "of intelligence".
- **Both** would be a landmark. That's years, not weeks, and it's what most people who reach for this title never deliver.

**My advice:** publish P1 now under a narrower title, as the one-shot theory. Then write the paper that proves the uncooperative-world coding theorem or the memory-bounded experience theorem, and give *that* paper the big title. Shannon called his work "A Mathematical Theory" only after he had the coding theorem in hand, and the same order of work is what would make the title stick for you.

Additional author instruction: "also I really dont like the wordl example, i much prefere the battleship one" — Battleship replaces Wordle as the running example.

## 2. Response

We agree with the diagnosis (the four properties: unique quantity, exact for every instance, surprising, changes design) and with the advice on ordering: the big title should rest on a coding theorem; the author's decision is to keep the title on P1 and grow P1 until it has one. Three corrections to the proposed route:

### 2.1 Uniqueness: the stated axioms do not single out R
Additivity over independent tasks, monotonicity under Blackwell garbling and the 1-bit normalisation are satisfied by Shannon capacity and by every Sibson/Rényi α-capacity, α ∈ [1, ∞]. So "log Λ is the only quantity satisfying them" is false as stated. The theorem to prove instead:

* **α-family theorem.** The control-relevant measures of an experiment form the Sibson α-capacity family C_α. R = C_∞ = log Λ (Λ = Σ_y max_θ P(y|θ)).
* **Characterisation.** C_∞ is the unique member (and, more strongly, the unique functional within a natural class) that gives an *exact* one-shot bound on control gain for *every* goal and prior — the "goal-uniformity" axiom is the one doing the work and must be stated operationally (Issa–Wagner–Kamath's guessing derivation is the template).
* **Two levels.** C_1 (Shannon capacity / mutual information) governs rates; C_∞ governs one-shot control. The reviewer's "honest warning" becomes structure: one family, two operational regimes.

Estimated effort: weeks.

### 2.2 The uncooperative-world coding theorem
With one fixed world the agent eventually learns everything, so a rate statement needs a world that grows with n: e.g. θ = (θ_1,…,θ_n) with i.i.d. components and goals of rate ρ over the components, with agent-chosen experiments and no encoder. This is source-over-channel transmission where the *agent* chooses channel inputs but nobody codes the source. Expected results:

* **Achievability/converse:** a single C_world (a max over experiment designs of a mutual-information quantity, against a rate–distortion function of the goal class S).
* **Separation:** "learn the world, then act" is asymptotically optimal in the i.i.d. setting (design principle for agents).
* **The price of an indifferent world:** a strict rate gap versus the cooperative (encoded) case except when source and experiment channel are matched — the analogue of Gastpar's "to code or not to code". This gap is the genuinely new quantity and the thesis "intelligence ≠ communication".
* Build on and cite: data-rate theorem (Nair–Evans; Tatikonda–Mitter), active hypothesis testing (Chernoff 1959; Naghshvar–Javidi 2013), adaptive submodularity (Golovin–Krause 2011), rate–distortion with S as fidelity, Gastpar et al. 2003.

Estimated effort: weeks for the clean finite-alphabet i.i.d. case; general worlds longer.

### 2.3 Price of computation
The general memory-bounded theorem R_M(P,S) is research-level (years). A clean first instance is in reach: Raz (2016) / Garg–Raz–Tal (2018) give a world (parity learning) where experience reveals many bits yet any agent with memory below ~n²/c has essentially zero control — the first example where memory, not experience, binds. State it in our language; leave R_M for natural goal classes as the open problem.

### 2.4 Predictions that change practice
* **Diminishing-returns law:** V(2^r) concave ⇒ predicted shape of success vs. experience bits; test on the existing engineering ladders.
* **Separation principle test:** blind agents that explore-then-design vs. interleave, on the engineering tasks.
* **Contamination standard:** package the certificate as a benchmark-builder report.

## 3. Plan

**Phase A — P1 becomes the one-shot theory (days)**
1. Title: **kept as "A Mathematical Theory of Intelligence"** (author decision). Strategy: the paper is rewritten in stages until its content earns the title — the one-shot theory, the α-family characterisation, the uncooperative-world coding theorem and the memory-bounded results are folded into P1 as they are proved (P4 material may merge into P1 rather than appear separately).
2. Replace Wordle with Battleship as the running example in P1, with a Battleship kernel formalised in Lean.
3. Add the α-family theorem and the operational characterisation of R (§2.1), proved in Lean where feasible.
4. Diminishing-returns test on existing ladders.

**Phase B — coding theorem (developed in papers/p4_theory, to be folded into P1) (weeks)**
1. Uncooperative-world coding theorem (achievability, converse, separation, the no-encoder gap) for i.i.d.-component worlds; Lean where feasible.
2. Raz-parity instance: the first memory-binding example.
3. Separation experiment with blind agents on the engineering tasks.

**Phase C — later**
Memory-bounded experience theorem for natural goal classes; contamination-certificate toolkit.

Open author decisions: whether Wordle is also removed from P3 (Battleship-only, Wordle to an appendix).

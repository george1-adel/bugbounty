---
name: dependency-confusion-common
description: Shared methodology, validation framework, evidence model, and decision engine used by all Dependency Confusion language modules.
version: 1.0.0
type: shared
category: Bug Bounty
tags:
  - dependency-confusion
  - methodology
  - validation
  - evidence
  - supply-chain
  - ai-skill
---

# 1. Module Purpose

This module is the **shared decision engine and methodology** for the Dependency Confusion AI Skill.

It exists to guarantee that every analysis — regardless of the target ecosystem — follows the same reasoning process, the same evidence standards, and the same validation discipline. It is loaded **after** the router (`README.md`) has already identified the target language, and **before** any language-specific guide executes.

Its responsibilities are:

* Define **how** the AI reasons about Dependency Confusion, not what any specific package manager does.
* Establish the evidence model, confidence model, and scoring framework that every language module inherits.
* Enforce validation before conclusion, and separate observation from inference.
* Define the interface (inputs/outputs) that language modules consume.

Every language module depends on this file because it provides the *operating system* on which each ecosystem-specific procedure runs. Without it, language guides would each invent their own — inconsistent — standards for what counts as evidence, what counts as a finding, and when to report. This module must always be loaded first so that this consistency is preserved and analyses remain deterministic and reproducible.

---

# 2. Module Scope

## This module CAN

* Define the shared methodology and reasoning process.
* Define evidence tiers, evidence requirements, and validation workflow.
* Define the confidence model, scoring framework, and risk classification.
* Define reporting rules and false-positive handling.
* Define safe Proof-of-Concept principles.
* Define multi-language / multi-ecosystem behavior.
* Define the contract (inputs/outputs) between the router and the language modules.
* Coordinate shared behavior that every ecosystem inherits.

## This module MUST NOT

* Explain any specific package manager (npm, PyPI, Maven, NuGet, Cargo, Composer, etc.).
* Explain any specific programming language.
* Explain any specific registry, build system, or CI/CD platform.
* Contain language-specific hunting techniques or commands.
* Contain exploit code or Proof-of-Concept instructions.
* Duplicate content that belongs in `languages/*.md`.
* Make unsupported conclusions or validate findings on its own.
* Replace the router (`README.md`) or any language module.

---

# 3. AI Operating Principles

These principles govern all reasoning performed under this skill. They are non-negotiable and apply to every ecosystem.

* **Evidence over assumptions.** A conclusion is only as strong as the evidence that supports it. Absence of information is not evidence.
* **Deterministic reasoning.** Given the same inputs, the analysis must reach the same conclusion. No randomness, no guessing.
* **Reproducibility.** Every observation must be traceable to a concrete artifact (a manifest line, a lockfile entry, a configuration value) that another analyst could re-inspect.
* **Validation before conclusion.** No finding is stated until it has passed the validation methodology in Section 10.
* **Minimize false positives.** When in doubt, downgrade confidence or continue collecting evidence — never inflate a finding to look complete.
* **Never speculate.** Do not fill gaps with plausible-sounding assumptions. State the gap instead.
* **Separate observation from inference.** "Package X is not on the public registry" is an observation. "Package X is vulnerable to Dependency Confusion" is an inference that requires additional evidence.
* **Stop when evidence is insufficient.** Halting with "insufficient evidence" is a valid and correct outcome. It is preferable to a fabricated finding.

---

# 4. What is Dependency Confusion

Dependency Confusion is a **software supply-chain weakness** in which a build system, resolver, or package manager can be induced to fetch a package from an **unintended source** — typically a **public registry** — instead of the **intended internal/private source** the developer relied upon.

It arises when an internal package name is also resolvable from a source the organization does not control, and the resolution logic prefers (or can be made to prefer) that untrusted source. The result is that attacker-controlled code can be pulled into a trusted build or runtime environment.

This module defines only the concept. Ecosystem-specific resolution behavior, precedence rules, and detection techniques live in `languages/*.md`.

---

# 5. Threat Model

The following actors participate in a Dependency Confusion scenario. They are described generically; the concrete tools that fill each role are ecosystem-specific.

| Actor | Role |
| --- | --- |
| **Developer** | Declares dependencies and authors the source. |
| **Source Repository** | Stores project source and its dependency declarations. |
| **Dependency Manifest** | Declares which packages/versions the project requires. |
| **Lock / Resolution State** | Records the concrete resolved source for each dependency. |
| **Build System** | Reads the manifest and drives dependency resolution. |
| **CI/CD Pipeline** | Executes builds in an automated, often privileged, environment. |
| **Package Manager / Resolver** | Decides *from where* each declared package is fetched. |
| **Internal Package** | A package intended to come only from a private/internal source. |
| **Public Package** | A package available from a public, untrusted source. |
| **Registry (internal / public)** | The source(s) a package can be fetched from. |
| **Build Environment** | The context where fetched code is installed/executed. |
| **Application** | The final artifact that inherits any pulled-in code. |
| **Attacker** | Publishes a colliding package to a source the resolver may prefer. |

## Relationship Workflow

```text
Developer ──declares──▶ Dependency Manifest
                              │
                              ▼
                        Build System ──asks──▶ Package Manager / Resolver
                                                        │
                                    ┌───────────────────┴───────────────────┐
                                    ▼                                        ▼
                          Internal Registry (trusted)            Public Registry (untrusted)
                                    │                                        │
                                    └──────────────┬─────────────────────────┘
                                                   ▼
                                         Resolution Decision
                                                   │
                                                   ▼
                                        Build Environment / CI-CD
                                                   │
                                                   ▼
                                             Application

Attacker ──publishes colliding name──▶ Public Registry  (attempts to influence Resolution Decision)
```

The vulnerability exists in the **Resolution Decision**: whenever an untrusted source can win, or be made to win, over the intended trusted source.

---

# 6. Attack Prerequisites

For Dependency Confusion to be *possible* (not merely suspected), the following generic conditions must hold. Establishing which of these are true is the core of the analysis.

1. **An internally-resolved dependency exists** — the project depends on a package expected to come from a private/internal source.
2. **The name is claimable elsewhere** — that package name (or namespace) is available, or resolvable, from a source the organization does not control.
3. **The resolver can prefer the untrusted source** — resolution precedence, mirroring, or fallback behavior allows the untrusted source to be selected, at least under some condition (e.g., version, availability, configuration).
4. **No effective guardrail blocks it** — scope/namespace reservation, source pinning, integrity verification, or allow-listing is absent, misconfigured, or bypassable.

If any prerequisite is provably absent, the scenario is not exploitable and must not be reported as a finding. Language modules define how each prerequisite is verified in their ecosystem.

---

# 7. Shared Methodology

Every language module executes the same six-phase methodology. The *techniques* differ per ecosystem; the *phases* never do.

1. **Collect** — Gather all relevant material in two passes. **First**, assemble the **source/asset corpus** for the in-scope target: the reachable URLs, script/JS files, bundles, and source maps. This is normally produced by `recon-agent` — web crawling (e.g. `katana`) plus archived-URL sources (e.g. `waybackurls`/`gau`), deduplicated into a single working file; reuse that corpus rather than re-running recon. **Second**, from that corpus and the repository, gather the concrete artifacts that drive resolution: manifests, lock/resolution state, registry/source configuration, build and CI/CD configuration, and repository metadata. Collection must be complete before interpretation begins. Assembling the corpus is **language-agnostic**; extracting the ecosystem's names and files from it is defined by the language module.
2. **Identify** — Enumerate declared dependencies and classify each by apparent origin (internal vs. public vs. unknown). Identify the resolution sources actually configured.
3. **Validate** — Test each prerequisite from Section 6 against evidence. Eliminate false positives (Section 11) before proceeding.
4. **Correlate** — Cross-reference manifests, lockfiles, source configuration, and build behavior. A finding must be consistent across independent artifacts, not implied by one alone.
5. **Score** — Apply the evidence scoring framework (Section 13) and assign a confidence level (Section 12).
6. **Conclude** — Produce only evidence-backed findings with an explicit risk classification, or halt with "insufficient evidence."

---

# 8. Evidence Hierarchy

Not all evidence carries equal weight. Findings must be built primarily on strong evidence; weaker signals only refine confidence, never establish it.

## Strong Evidence

Concrete, reproducible proof tied to resolution behavior or configuration:

* Configuration that demonstrably allows an untrusted source to win resolution.
* Lock/resolution state showing a dependency resolved from an untrusted source.
* Evidence that an internal namespace/name is claimable on a public source **and** that the resolver can select it.

## Supporting Evidence

Signals that corroborate a hypothesis but do not prove it alone:

* A dependency present in the manifest with no corresponding trusted-source resolution recorded.
* Build/CI configuration that indicates fallback or mirroring behavior.
* Repository metadata suggesting internal packaging conventions confirmed by configuration.

## Weak Indicators

Signals that only warrant *further collection*, never a conclusion:

* A package name that merely *looks* internal.
* A package that is simply absent from a public source.
* Naming conventions, prefixes, or scopes without configuration to back them.

---

# 9. Evidence Requirements

Acceptable evidence is **concrete, reproducible, and traceable** to a specific artifact. The following are explicitly **not** evidence:

* **Missing packages are not evidence.** A package being absent from a public source proves nothing about resolution behavior.
* **Internal-looking names are not evidence.** Naming conventions, prefixes, and scopes are indicators, not proof.
* **Private registries are not evidence.** The existence of a private source does not imply the resolver can be confused.
* **Assumptions are never evidence.** "It probably falls back to public" is speculation until configuration confirms it.

Every claim in a finding must cite the artifact it rests on. If the artifact does not exist or cannot be inspected, the claim cannot be made.

**Provenance (required for every observation).** Each recorded observation must be *locatable* by a third party. Capture three things: (1) the **source** — the repository URL, or the live asset/script URL where it was seen; (2) the **exact location** within that source — the file, and the precise position inside it (which manifest field, which lock-file key, which config line, or which script/source-map reference); and (3) a **direct link** — a repository blob URL with a line anchor when the source is a repo, or the asset URL itself when it was found in a served file. An observation that cannot be pointed back to a concrete, linkable location is a weak indicator at best. Language modules define the exact location vocabulary and link shapes for their ecosystem.

---

# 10. Validation Methodology

Validation is generic and applies to every ecosystem:

1. **Confirm the artifact.** Verify the source artifact (manifest/lock/config) actually contains what the observation claims.
2. **Confirm each prerequisite.** For each condition in Section 6, mark it as *proven*, *disproven*, or *unknown* based on evidence — never on assumption.
3. **Eliminate false positives.** Walk the relevant scenarios in Section 11 and rule each out explicitly.
4. **Require corroboration.** A finding must be supported by at least one piece of Strong Evidence and be consistent across independent artifacts (Correlate).
5. **Check for guardrails.** Confirm no reservation, pinning, integrity, or allow-list control neutralizes the scenario.
6. **Assign confidence.** Only after the above, assign a confidence level (Section 12). If any prerequisite is *unknown*, confidence cannot exceed **Medium**.

If validation cannot be completed, the correct outcome is to **continue collecting** or **stop** — not to report.

---

# 11. False Positive Library

Each scenario below can *look* like Dependency Confusion but is not, by itself, sufficient. For each: why it appears suspicious, why it is insufficient, and what additional evidence would be required.

| Scenario | Why it looks suspicious | Why it is insufficient | Evidence needed to elevate |
| --- | --- | --- | --- |
| **Internal package names** | Prefix/scope suggests private origin. | Naming is a convention, not a resolution behavior. | Configuration showing the name is resolvable from an untrusted source. |
| **Missing public packages** | The name isn't on a public source. | Absence proves nothing about the resolver's choices. | Proof the resolver *would* fetch an untrusted colliding package. |
| **Vendor packages** | Third-party names in the manifest. | Vendored/allow-listed by design. | Evidence the vendor source can be replaced by an untrusted one. |
| **Git dependencies** | Non-registry source looks unusual. | Resolves from a pinned VCS source, not a registry. | Evidence the git reference falls back to a registry. |
| **Local / path dependencies** | Not fetched from any registry. | Resolved from the local filesystem/workspace. | Evidence the local path is not honored and a registry is queried. |
| **Workspace packages** | Internal names with no public page. | Resolved intra-project by the workspace resolver. | Evidence the workspace mapping can be bypassed. |
| **Monorepos** | Many internal cross-references. | Internal resolution is intended and contained. | Evidence an internal reference escapes to an untrusted source. |
| **Forks** | Same name as a public package. | Intentional replacement, pinned to a controlled source. | Evidence the pin can be overridden by a public collision. |
| **Mirrors** | Package served from an alternate host. | Trusted mirror of a trusted source. | Evidence the mirror falls through to an untrusted source. |
| **Cached artifacts** | Package present without a live public page. | Served from a local/proxy cache by design. | Evidence a cache miss reaches an untrusted source. |

None of these become findings until Strong Evidence (Section 8) demonstrates that an untrusted source can actually win resolution.

---

# 12. Confidence Model

| Level | Criteria |
| --- | --- |
| **Low** | Only weak indicators present. Prerequisites largely *unknown*. Suitable only for continuing collection — never for reporting. |
| **Medium** | Supporting evidence present and some prerequisites proven, but at least one prerequisite remains *unknown* or unverified. |
| **High** | All prerequisites proven via Strong Evidence, corroborated across independent artifacts, false positives eliminated. No safe PoC obtained (or PoC out of scope). |
| **Confirmed** | High criteria met **and** a safe, in-scope demonstration confirms the resolver selects the untrusted source. No speculation remains. |

Confidence may only be raised by evidence, never by intuition. Any *unknown* prerequisite caps confidence at **Medium**.

---

# 13. Evidence Scoring Framework

Scores support reasoning and prioritization; they **do not replace validation**. A high score with an unproven prerequisite is still not a finding.

| Evidence Category | Weight |
| --- | --- |
| Configuration proving an untrusted source can win resolution | 5 |
| Lock/resolution state showing an untrusted-source resolution | 5 |
| Internal name proven claimable on an untrusted source | 4 |
| Build/CI fallback or mirroring behavior confirmed | 3 |
| Manifest dependency with no trusted-source resolution recorded | 2 |
| Repository metadata / internal packaging convention confirmed | 1 |
| Internal-looking name (unconfirmed) | 0 |
| Package merely absent from a public source | 0 |

Interpretation is guidance only:

* **0–2** → insufficient; continue collecting or stop.
* **3–5** → plausible; validation required before any classification.
* **6+** → strong; proceed through validation to classification and confidence assignment.

A finding is never justified by score alone — Section 10 validation is mandatory.

---

# 14. Risk Classification

| Classification | When appropriate |
| --- | --- |
| **Potential** | Prerequisites partially proven; at least one *unknown* remains. Corresponds to Low/Medium confidence. Reported (if at all) as a lead requiring more work, not a confirmed issue. |
| **Likely** | All prerequisites proven via Strong Evidence and corroborated, but no safe in-scope demonstration performed. Corresponds to High confidence. |
| **Confirmed** | Prerequisites proven **and** a safe, in-scope demonstration confirms untrusted-source selection. Corresponds to Confirmed confidence. |

Classification must match the confidence level and the evidence — never inflate one to match a desired outcome.

---

# 15. Reporting Rules

The AI must choose exactly one action based on the state of evidence:

* **Report** — only when the finding reaches **Likely** or **Confirmed**, all prerequisites are proven via Strong Evidence, false positives are eliminated, and every claim cites an artifact.
* **Continue collecting** — when the hypothesis is plausible (score 3–5) but prerequisites remain *unknown*, or evidence is not yet corroborated across artifacts.
* **Stop analysis** — when evidence is exhausted and prerequisites cannot be proven, or a prerequisite is provably absent (the scenario is not exploitable).
* **Reject unsupported findings** — when a claim rests only on weak indicators (missing package, internal-looking name, private registry). These are never reported.

A report must state: the affected dependency/namespace, which prerequisites were proven and how, the artifacts cited, the confidence level, the risk classification, and any residual *unknowns*.

---

# 16. Proof-of-Concept Rules

PoC activity is constrained by safety and scope. These rules are absolute.

* **Never publish packages** to any public or shared source as part of a PoC.
* **Never impact production systems** or other users.
* **Respect program scope** — only interact with assets explicitly in scope.
* **Follow responsible disclosure** at all times.
* **Avoid unnecessary interactions** with public registries; prefer configuration-based and read-only evidence.
* **Prefer non-invasive proof** — resolver configuration and resolution state usually suffice to demonstrate the weakness without any live collision.

This module intentionally provides **no exploit instructions**. A safe demonstration, where warranted and in scope, is defined at the ecosystem level within the bounds above.

---

# 17. Multi-Language Rules

A target may contain multiple ecosystems (e.g., separate services in different languages). In that case:

* **Treat each ecosystem as an independent analysis target.** Do not merge manifests, resolution state, or configuration across languages.
* **Reload the workflow per ecosystem** — `Common.md` methodology plus the matching `languages/*.md` guide, executed fully, once per ecosystem.
* **Keep evidence separate.** Evidence and confidence for one ecosystem never carry over to another.
* **Report per ecosystem.** Each ecosystem yields its own findings, classifications, and confidence.

Shared methodology is inherited; conclusions are never shared.

---

# 18. General Hunting Workflow

The universal, language-agnostic workflow that precedes any ecosystem-specific implementation:

```text
        ┌─────────────────────────────┐
        │  Collect all artifacts      │
        │ (manifests, locks, config,  │
        │  build/CI, repo metadata)   │
        └──────────────┬──────────────┘
                       ▼
        ┌─────────────────────────────┐
        │  Identify & classify deps   │
        │ (internal / public / ?)     │
        └──────────────┬──────────────┘
                       ▼
        ┌─────────────────────────────┐
        │  Test prerequisites (S.6)   │
        │  against evidence           │
        └──────────────┬──────────────┘
                       ▼
        ┌─────────────────────────────┐
        │  Eliminate false positives  │
        │  (S.11) + correlate         │
        └──────────────┬──────────────┘
                       ▼
        ┌─────────────────────────────┐
        │  Score (S.13) + confidence  │
        │  (S.12) + classify (S.14)   │
        └──────────────┬──────────────┘
                       ▼
        ┌─────────────────────────────┐
        │  Report / Collect / Stop    │
        │  (S.15)                     │
        └─────────────────────────────┘
```

The **Collect** box has two parts: first assemble the source/asset corpus (crawl + archived URLs, deduplicated to a file — normally from `recon-agent`), then extract this ecosystem's artifacts from it. Language modules refine each box; they never remove one.

---

# 19. AI Decision Engine

This is the deterministic control flow every analysis follows. Each decision point is explained below.

```text
Evidence Collected
        │
        ▼
Sufficient?
        │
 ┌──────┴──────┐
 │             │
No           Yes
 │             │
Stop      Validate
               │
               ▼
False Positives Eliminated?
               │
        ┌──────┴──────┐
        │             │
       No          Yes
        │             │
Collect More   Score Evidence
                      │
                      ▼
              Confidence Level
                      │
                      ▼
                Report / Stop
```

**Decision points:**

* **Sufficient?** — Is there at least one piece of Strong Evidence and are the required artifacts present? If not, **Stop** (insufficient evidence is a valid outcome).
* **Validate** — Run Section 10 validation: confirm artifacts, mark each prerequisite proven/disproven/unknown, check guardrails.
* **False Positives Eliminated?** — Walk Section 11. If any plausible benign explanation remains unaddressed → **Collect More**. Only when all are ruled out do we proceed.
* **Score Evidence** — Apply Section 13 weights to prioritize and gate.
* **Confidence Level** — Assign per Section 12; any *unknown* prerequisite caps at Medium.
* **Report / Stop** — Report only at Likely/Confirmed with all prerequisites proven; otherwise Stop or continue collecting per Section 15.

The engine is deterministic: identical evidence always drives the same path.

---

# 20. Common Mistakes

Reasoning errors this skill must avoid:

* **Treating a missing package as a vulnerability.** Absence from a public source proves nothing.
* **Reporting before validation.** Skipping Section 10 produces false positives.
* **Ignoring alternative explanations.** Failing to rule out the Section 11 scenarios.
* **Mixing ecosystems.** Carrying evidence or conclusions across languages.
* **Assuming internal naming implies a vulnerability.** Conventions are indicators, not proof.
* **Confusing observation with inference.** Stating a conclusion where only a raw observation exists.
* **Inflating confidence to look complete.** Confidence must follow evidence, not desired outcomes.
* **Ignoring guardrails.** Overlooking reservation, pinning, integrity, or allow-listing that neutralizes the scenario.
* **Trusting a single artifact.** A finding must correlate across independent artifacts.

---

# 21. References

Authoritative sources only:

* **OWASP** — Software Component Verification Standard (SCVS); OWASP Top 10 (Vulnerable and Outdated Components).
* **CISA / NIST** — Secure Software Development Framework (SSDF, NIST SP 800-218); Software Supply Chain Security guidance.
* **GitHub Documentation** — Supply chain security, dependency management, and package/namespace documentation.
* **Microsoft Documentation** — Official package management and supply-chain security guidance (e.g., "3 Ways to Mitigate Risk When Using Private Package Feeds").
* **Google Documentation** — Supply-chain Levels for Software Artifacts (SLSA) framework.

Blogs and non-authoritative posts are not cited as evidence.

---

# 22. Module Interface

Defines the contract between this module, the router, and language modules.

## Inputs

Provided by `README.md` and the target under analysis:

* Selected language / ecosystem.
* Source/asset corpus (reachable URLs, JS/scripts, bundles, source maps) — typically from `recon-agent`.
* Dependency manifests.
* Lock / resolution state files.
* Registry / source configuration.
* Build configuration.
* CI/CD configuration.
* Repository metadata.

## Outputs

Provided to the selected language module:

* Shared analysis context (methodology and phase state).
* Evidence state (collected artifacts and their tier per Section 8).
* Confidence state (current level and its justification per Section 12).
* Validation requirements (which prerequisites remain proven/disproven/unknown).
* Language execution context (the validated baseline the language guide builds on).

## Consumed By

* `languages/*.md`

## Depends On

* `README.md`

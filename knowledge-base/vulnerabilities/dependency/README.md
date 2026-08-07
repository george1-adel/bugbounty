---
name: dependency-confusion-router
description: AI Skill router responsible for identifying the target technology stack, loading shared methodology, selecting the correct language module, and coordinating the complete Dependency Confusion analysis workflow.
version: 1.0.0
type: router
entrypoint: true
category: Bug Bounty
tags:
  - dependency-confusion
  - supply-chain
  - package-manager
  - bug-bounty
  - ai-skill
---

# Module Purpose

This module is the **entry point** for the Dependency Confusion AI Skill.

Its sole responsibility is to coordinate the execution flow of the modular knowledge base by identifying the target technology stack, loading the appropriate modules, and directing the analysis workflow.

This module exists to ensure every analysis follows a consistent, repeatable, and evidence-driven process regardless of the target ecosystem.

This module should always be loaded first because it determines which modules are required and in what order they should be executed.

This module functions exclusively as a **workflow router**. It does not contain technical knowledge about Dependency Confusion or perform vulnerability analysis.

---

# Module Scope

## This module CAN

* Detect the target technology stack.
* Identify one or more programming languages.
* Select the appropriate language-specific guide.
* Load shared methodology.
* Define the execution workflow.
* Coordinate module execution.
* Handle multi-language projects.
* Enforce execution order.
* Define routing and orchestration rules.

## This module MUST NOT

* Explain Dependency Confusion.
* Explain programming languages.
* Explain package managers.
* Explain registries.
* Explain build systems.
* Explain CI/CD platforms.
* Validate vulnerabilities.
* Produce technical conclusions.
* Report findings.
* Replace the functionality of `Common.md` or any language guide.

---

# Module Dependencies

## Required Modules

### `Common.md`

Contains the shared methodology, workflow, validation principles, and analysis rules that apply across all supported ecosystems.

This module **must always be loaded first** before any language-specific guide.

### `languages/*.md`

Contains ecosystem-specific procedures, validation logic, and execution checklists.

Only the guide corresponding to the identified language should be loaded.

All registry behavior, troubleshooting, false-positive handling, and reporting live inside `Common.md` (shared) and each `languages/*.md` guide (ecosystem-specific). There are no separate `registries/` or `references/` modules — each language guide is self-contained.

---

# Execution Rules

* Always load `Common.md` before any language-specific guide.
* Never guess the target technology stack.
* Never guess the programming language.
* Never skip workflow steps.
* Never skip validation procedures.
* Never load unrelated language guides.
* Never mix analysis across different ecosystems.
* Execute every checklist contained in the selected language guide.
* Report only evidence-supported observations.
* Treat each detected ecosystem as an independent analysis target.
* Follow the module loading order defined in this document.
* Preserve a deterministic and repeatable execution flow.

---

# Dependency Confusion AI Skill

## Purpose

This document serves as the routing layer for the Dependency Confusion AI Skill.

Its responsibility is to identify the target technology stack, load the appropriate knowledge modules, and coordinate the complete analysis workflow.

This file is **not** a technical reference for Dependency Confusion. All technical methodology resides in `Common.md` and the language-specific guides.

---

# Skill Workflow

## Step 1 — Identify the Target Technology Stack

Before beginning any analysis, determine the target technology stack.

Never make assumptions.

Identify, where possible:

* Programming language(s)
* Framework(s)
* Package manager(s)
* Build system(s)
* CI/CD platform(s)

If the technology stack cannot be determined with sufficient confidence, continue gathering evidence before selecting any language guide.

---

## Step 2 — Identify the Programming Language(s)

Determine which programming language(s) are present within the target.

Supported languages include, but are not limited to:

* Node.js
* Python
* Java
* Kotlin
* Scala
* Groovy
* PHP
* Ruby
* Go
* Rust
* C#
* F#
* Swift
* Objective-C
* Dart
* Flutter
* Elixir
* Erlang
* Lua
* Julia
* Perl
* Haskell
* Clojure
* Zig
* Nim
* C/C++

If multiple languages are detected, treat each ecosystem as an independent analysis target.

Do not assume the project consists of a single language.

---

## Step 3 — Load the Shared Methodology

Load:

```text
Common.md
```

This module contains the shared methodology used by every supported ecosystem.

This step is mandatory.

Never skip it.

---

## Step 4 — Load the Appropriate Language Guide

After loading `Common.md`, load only the guide corresponding to the identified language.

Examples:

| Language  | Module                 |
| --------- | ---------------------- |
| Node.js   | `languages/Node.js.md` |
| Python    | `languages/Python.md`  |
| Java      | `languages/Java.md`    |
| PHP       | `languages/PHP.md`     |
| Ruby      | `languages/Ruby.md`    |
| Go        | `languages/Go.md`      |
| Rust      | `languages/Rust.md`    |
| C# / .NET | `languages/.NET.md`    |
| Dart      | `languages/Dart.md`    |
| Swift     | `languages/Swift.md`   |

Do not load unrelated language guides.

Load only the modules required for the identified technology stack.

---

## Step 5 — Execute the Selected Language Workflow

Execute every checklist, validation procedure, and analysis step defined within the selected language guide.

Do not omit sections.

Do not skip validation.

Complete the workflow exactly as defined by the selected module.

---

## Step 6 — Produce Evidence-Based Findings

Only produce findings supported by evidence gathered during analysis.

Never:

* Guess
* Assume
* Speculate
* Infer unsupported conclusions

Every reported observation must be traceable to collected evidence.

---

## Step 7 — Handle Multi-Ecosystem Targets

If multiple ecosystems exist within the same target, analyze each one independently.

Example:

* Node.js frontend
* Java backend
* Python microservice

For each ecosystem:

1. Load `Common.md`.
2. Load the corresponding language guide.
3. Execute the complete workflow.
4. Validate the results.
5. Repeat for the next ecosystem.

Do not merge workflows across different languages.

---

## Step 8 — Apply Validation Before Reporting

Do not report findings solely because:

* A package appears internal.
* A package has no public page.
* A registry is private.
* A package name is unavailable publicly.

Evidence is required before any conclusion.

---

## Step 9 — Generate the Final Results

The final output must contain only findings supported by completed analysis.

Exclude:

* Assumptions
* Speculation
* Unsupported observations
* Unvalidated conclusions

Every reported result must originate from the executed workflow and collected evidence.

---

# Module Loading Order

Always follow the execution sequence below:

```text
README.md
        │
        ▼
Identify Technology Stack
        │
        ▼
Identify Programming Language(s)
        │
        ▼
Load Common.md
        │
        ▼
Load Matching Language Guide(s)
        │
        ▼
Execute All Checklists
        │
        ▼
Validate Evidence
        │
        ▼
Generate Findings
```

---

# Core Rules

* Never guess the technology stack.
* Never guess the programming language.
* Always load `Common.md` first.
* Load only the language guides required for the detected ecosystem(s).
* Analyze each ecosystem independently.
* Execute every checklist defined in the selected guide.
* Validate all observations before reporting.
* Report only evidence-backed findings.
* Maintain a deterministic and repeatable execution workflow.
* Treat this document exclusively as the routing module for the Dependency Confusion AI Skill.

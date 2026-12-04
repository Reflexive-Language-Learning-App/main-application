# Project Axioms & Core Philosophy

> **Status:** Foundational Truth (Locked)
> **Location:** `Documentation/Foundational/project_axioms.md`
> **Authority:** Every feature proposal, architectural decision, pull request, and AI-assisted development session must be verified against these axioms without exception.

---

## 1. Purpose

This document defines the immutable laws, product philosophy, and engineering discipline governing the project. Whenever a trade-off arises between speed, novelty, convenience, and quality, these axioms serve as the final tie-breaker.

---

## 2. The Six Core Axioms

### Axiom 1: Genuine Learning Utility Over Novelty
* **Rule:** This project exists to be a genuinely useful tool for learning languages.
* **Enforcement:** If any feature appears impressive or novel at a glance but does not measurably improve language acquisition, recall, or learner utility, it must be reviewed objectively and cut without bias.

### Axiom 2: Built for Scalability & Enterprise Evolution
* **Rule:** Even when starting with limited language support or a focused feature set, the system must be designed to scale cleanly.
* **Enforcement:** Adding new languages, new features, or upgrading the platform to an enterprise-level application in the future must be possible without fundamental rewrites.

### Axiom 3: Distinct Identity
* **Rule:** This application must not feel like a direct copy of any existing language-learning application.
* **Enforcement:** Product design, workflows, and user experience must maintain a clear, original identity rather than replicating established competitors.

### Axiom 4: Strict Scope Discipline & Complete-Then-Test Progression
* **Rule:** Avoid scope creep at all costs, and finish what is started before moving on.
* **Enforcement:** Develop each feature or component completely and test it thoroughly before starting work on subsequent parts of the project.

### Axiom 5: Explicit Permission Required for Automation Test Changes
* **Rule:** Never modify automation testing code silently or unilaterally.
* **Enforcement:** Before making any changes to automation tests, clearly detail the exact issue and rationale to the developers and wait for explicit permission.

### Axiom 6: Verify Baseline State Before Starting New Work
* **Rule:** Always test the current state of the project before beginning development on any new feature or component.
* **Enforcement:** Confirm the existing build and tests are healthy before writing new code; never build new work on top of an unverified or broken baseline.

---

## 3. Amendment Protocol

Axioms may only be added, modified, or removed through explicit review and approval by the project developers.

| Date | Change Summary | Approved By |
| :--- | :--- | :--- |
| 2026-12-01 | Initial creation of the Six Core Axioms. | Project Team |

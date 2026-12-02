# Proposal

Ideas, planned features, and open questions that are documented but **not being worked on**. This is the **future**.

| Doc | Kind | Holds |
|---|---|---|
| [`tech_stack.md`](tech_stack.md) | Stack proposal | Concrete V1 stack: Vue 3 + Vite PWA frontend, FastAPI modular-monolith backend, Postgres via Neon, Cloudflare R2, $0/month hosting tier. Pending developer sign-off before promotion to `Foundational/`. |
| [`pre_implementation_decisions.md`](pre_implementation_decisions.md) | Open questions | Decisions that are expensive to change once code exists (scoring wire contract, anti-cheat timing, hosting cold-starts, auth, pooling, concurrency model, platform choice, and more), ordered by priority. Each item resolves by promotion into `Foundational/` or explicit deferral — not by being discovered mid-implementation. |

Remaining candidates for this folder: data schema and the other still-unreviewed feature details sketched in [`../Foundational/initial Idea.md`](../Foundational/initial%20Idea.md) — none of that is settled yet, and each needs its own proposal before it can graduate to [`../Foundational/`](../Foundational/README.md).

**Rules for this folder**

- Nothing here is promised or built. Claims about "today" must still be true.
- Promote to [`../Implementation/`](../Implementation/README.md) when someone commits to building it: `git mv` it, then split into stages.
- Delete a proposal that's rejected or obsolete; git history keeps it.
- Per [Axiom 1](../Foundational/project_axioms.md), a proposal that's novel but doesn't measurably improve learning utility or recall gets cut here, not promoted.
- Per [Axiom 3](../Foundational/project_axioms.md), a proposal that would make the product feel like a direct copy of an existing language-learning app gets reviewed for distinct identity before being promoted.

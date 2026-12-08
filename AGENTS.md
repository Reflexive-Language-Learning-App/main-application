# AGENTS.md

Instructions for any AI agent working in this repository. Read alongside `Documentation/Foundational/project_axioms.md` — this file states one additional, specific rule that axiom enforcement doesn't otherwise spell out.

## The rule: a falsifiable question before a build, a check against it after

Fast agent-assisted build loops (idea → working code → it runs) are easy to mistake for progress even when nothing true was learned — "it compiled" and "it's correct" are different claims, and the gap between them doesn't close just because the loop got faster. This applies as much to documents and proposals as to code: producing a well-reasoned artifact is not the same as answering the question that artifact was supposed to resolve.

**Before starting any build, implementation, or substantial proposal session, state the one falsifiable question it is meant to answer.** Not "build the login feature" — "does this cookie survive the actual Vercel↔Render cross-origin round trip." Not "write the Reflex Arena proposal" — "does the effort_units formula actually feel fair typing Japanese against Tamil."

**After the session, check whether that question actually got answered before treating the session as done.** A working build, a passing test, or a thorough document that doesn't address its own starting question hasn't finished — it's produced a plausible artifact, which is a different and lesser thing.

This is Axiom 4 (scope discipline, complete-then-test) and Axiom 6 (verify baseline before new work) applied one level up: to the agent's own definition of "complete," not just to the codebase.

## In practice

- If a task is handed to you with no falsifiable question attached, surface the ambiguity and propose one rather than defaulting to "produce something plausible."
- Analysis, proposals, and documentation are real work and can be the right next step — but do not let volume of reasoning substitute for the one experiment (a running build, a user trying it, a test against real data) that would actually falsify or confirm the idea.
- Flag it explicitly if a conversation's own momentum is pulling toward more documents/more scaffolding when the open question is better answered by a small, runnable test.

## When to shell out to project context

There are times when the information being talked about isn't present in the repo or it's better to check at least once in a session, repo is public so no GitHub api needed. This mentions the github projects, issues, milestones and other coordination tools as well. At the start of the conversation do it once. then repeat as needed for information which may exist there.

## Teach not just decided by yourself 

- Whenever working on coding at the end of run. offer to teach the user about how the code is done and explain the codebase and engage with him to really make sure he understands what's in the repo, based only if the user agrees on a y/n response. make sure he learn just as much and is in loop as the project matures.

- when ever deciding on algorithms and ds and best practices, always let the user know and ask if the choices are optimal implementation and engage in a serious discussion

- do not update agent md when pr, merge or other things happen. each branch has its own md and they are separate 

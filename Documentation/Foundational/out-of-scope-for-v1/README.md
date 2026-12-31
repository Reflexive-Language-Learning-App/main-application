# Index of Compromises for V1

It covers decision and scope normalisation done to make v1 `The MVP` happen.

| Doc | Holds |
|---|---|
| [`identity-auth.md`](identity-auth.md) | Login/session/account-handling cuts: `fastapi-users` as the interim vehicle, stateless JWT reset/verify tokens, soft email-verification gate, deactivate-not-delete, console-log email delivery, and GitHub OAuth/guest mode/rate limiting all deferred post-V1. |
| [`track-a.md`](track-a.md) | Track A TA-1 to TA-3.5: placeholders, untuned rating values and other defaults to review later. |

**Rules for this folder**

Same rules as [`../README.md`](../README.md) — settled, not a plan. Add a row here, with its own doc, whenever a slice graduating into [`../design-notes.md`](../README.md) leaves a deliberate cut or default behind; link back to the still-open proposal or implementation doc for whatever was deferred, don't restate it.


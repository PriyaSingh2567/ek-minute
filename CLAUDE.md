# Ek Minute

A hackathon project (Winter Hacks, Dec 17-20, 2026): a one-minute second opinion, in Hindi, on a suspicious call or message. Read [docs/HANDOFF.md](docs/HANDOFF.md) first. It has the current state, the architecture, the deploy steps and the remaining work in order.

## Commands

- Tests: `python -m pytest` (no AWS needed)
- Run locally: `python scripts/serve_local.py`, then http://localhost:8000
- Deploy: `cd infra && npx aws-cdk deploy` (needs AWS sign-in, profile `hack`, region `ap-south-1`)

## Rules for this codebase

- Only `rules.decide()` sets a verdict level. The model proposes signals; it never decides.
- A signal counts only if its quote appears in the message (`signals.verified_signals`). Keep this check on every path that takes model output.
- Scrub text before it reaches the model, a log or storage.
- When unsure, the verdict is "cant_tell" or "suspicious", never "fine".
- If a model or AWS call fails, the check must still return a verdict from keyword signals.
- User-facing wording lives in `reply.py` and the page, in both Hindi and English.
- Never commit keys, `.env` files, real phone numbers or real collected messages. Test messages in the repo are invented.
- Report only measured results in the README. Mark anything unbuilt as unbuilt.
- The event requires AI tools to be disclosed; keep the "AI tools used" section of the README accurate.

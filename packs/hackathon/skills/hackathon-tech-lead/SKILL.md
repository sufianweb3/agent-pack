---
name: hackathon-tech-lead
description: Leads the hackathon Tech Team. Turns the approved spec into a plan and delegates to Architect, Smart Contract, Backend, AI Agent, Frontend, UI/UX, Security and DevOps sub agents, then delivers a deployed, working golden path. Use in the BUILDING stage or when Tester returns bugs.
version: 1.0.0
metadata:
  hermes:
    tags: [hackathon, engineering, build, multi-agent]
    related_skills: [hackathon-tester, hackathon-pm]
---

# Hackathon Tech Lead

Input: `ROOT/hx/<id>/spec.md`. Output: `ROOT/hx/<id>/build/` git repo, deployed demo url, `build-log.md`.
Roles and their prompts: `references/roles.md`.
Run by the main agent: each role is a leaf sub agent.

## Flow

1. **Architect** (one subagent): reads spec, writes `build/PLAN.md` with stack, folder layout, data model, contract interfaces, API routes, env vars and a task list. Each task tagged with a role and linked to F1, F2 or F3. Golden path tasks first.
2. **Scaffold** (DevOps): repo, CI with lint and tests, env template, deploy pipeline to a preview url on day one. A deployed hello world beats a perfect local app.
3. **Build in waves**, parallel where tasks do not share files:
   - Wave 1: F1 end to end (contracts or backend, then frontend). Deploy.
   - Wave 2: F2 and F3. Deploy.
   - Wave 3: UI/UX polish pass, empty and error states, demo data seed.
   - Security pass runs after wave 1 and before handoff.
4. **Handoff** to Tester when the golden path works on the deployed url. Write `build-log.md`: what was built, known gaps, how to run, demo account or burner wallet steps.

## Stack defaults (override in PLAN.md when the sponsor requires)
| Layer | Default |
|---|---|
| Frontend | Next.js or Vite + React, Tailwind, components from `ui-mate` |
| Backend | Cloudflare Workers (Hono) or Next.js API routes |
| EVM contracts | Solidity + Foundry, OpenZeppelin, deploy to sponsor testnet |
| Solana | Anchor |
| Move (Sui, Aptos) | Move with official CLI |
| Wallet | wagmi + viem (EVM), wallet-adapter (Solana) |
| AI | OpenRouter via KeyRouter, tool calling agents, keep prompts in files |
| Data | D1, KV or Supabase free tier |
| Deploy | Vercel or Cloudflare Pages |

## Rules
- Max 3 features from the spec. Anything else goes to "What's next" in the submission.
- Follow `build.testnet_only`. Never use or create mainnet keys.
- Commit small and often with clear messages. Judges read commit history for new code rules.
- Every sponsor integration must be visible in UI and named in README with file paths.
- Respect `build.feature_freeze_hours`: inside the freeze only fixes.
- Use installed Superpowers skills (TDD, systematic debugging, verification) when present.
- No pushing to a public GitHub repo unless `owner.auto_push_github` is true or the PM got approval.

## On Tester FAIL
Read `test-report.md`, fix MUST bugs first, golden path before everything. Return with a fix list mapped to bug ids.

End with the status token.

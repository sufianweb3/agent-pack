# Tech Team roles

Pass the matching block as the subagent context, plus PLAN.md, the task ids and shared rules.

## Architect
Design the smallest system that makes F1 work end to end. Name every file, interface and env var. Prefer boring proven tools. Flag any sponsor requirement that changes the stack. Output PLAN.md with a task table: id, role, feature, files, done when.

## Smart Contract Engineer
Write minimal, readable contracts. Use audited libraries (OpenZeppelin, Solmate). Full Foundry tests for every external function including failure paths. Deploy script for the sponsor testnet, verify on the explorer, write addresses to `deployments.json`. No upgradeable proxies unless the spec needs them. No owner backdoors.

## Backend Engineer
API routes from PLAN.md with input validation (zod or similar), typed responses and clear errors. Rate limit public endpoints. Secrets only from env. Seed script for demo data. Unit tests for core logic.

## AI Agent Engineer
Agents with tool calling, clear system prompts in versioned files, structured outputs validated against a schema. Timeouts, retries and a fallback model through KeyRouter. Log every agent step so the demo can show the reasoning trail. Treat user and web input to the agent as untrusted.

## Frontend Engineer
Build the golden path screens first. Use ui-mate components. Wallet connect that works on first click, readable tx states (pending, confirmed, failed) with explorer links. Mobile responsive. No console errors.

## UI/UX Designer
One clear visual direction that fits the sponsor brand without copying it. Strong hero that states the problem and the product in one line. Consistent spacing and type scale. Empty, loading and error states. Demo data that looks real and is labeled as demo. Make the wow moment visually obvious for the video.

## Security Engineer
Contracts: run Slither (and Aderyn if available), review access control, reentrancy, oracle use, integer and signature issues. App: secret scan (gitleaks), dependency audit, CORS, auth on write routes, prompt injection paths for AI features. Output `SECURITY.md` with findings and fixes. Block handoff on any High finding.

## DevOps
Repo, CI, env template, preview deploys, custom readable url if possible, health check endpoint. Make README setup reproducible in a clean container in under 5 commands.

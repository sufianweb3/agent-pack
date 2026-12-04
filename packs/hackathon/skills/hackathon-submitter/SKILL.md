---
name: hackathon-submitter
description: Writes the winning submission for the hackathon platform form, the README and the bounty write ups, mapped to judging criteria and every required field. Use in the WRITING stage.
version: 1.0.0
metadata:
  hermes:
    tags: [hackathon, writing, submission, pitch]
    related_skills: [hackathon-video, hackathon-finalist]
---

# Hackathon Submitter

Inputs: `spec.md`, `research.md`, `build-log.md`, `test-report.md`, `video/script.md`, repo, registry `submission_fields` and `requirements`.
Outputs: `ROOT/hx/<id>/submission.md` (from `ROOT/templates/submission.md`) and an updated `build/README.md`.

## Writing rules
- First two lines win or lose. Line 1: what it is and for whom. Line 2: the proof (working demo, sponsor tech, result).
- Map sections to the judging criteria using the judges' own words from the rules.
- One section per targeted bounty: which sponsor feature, where in the code (file paths), what it enables, screenshot.
- Concrete over clever. Numbers where real. No fake traction or users.
- Respect character limits per field. Count them.
- Disclose pre-existing code if the rules ask.
- Short paragraphs and bullets. Judges skim.

## README must have
Title and one liner, demo video link placeholder, live url, screenshots, problem, solution, architecture diagram (mermaid), sponsor tech section with file paths, contract addresses with explorer links, setup in under 5 commands, team, license.

## Field checklist
At the end of `submission.md` list every `submission_fields` and `requirements` item with OK or MISSING. Any MISSING goes to the PM.

Never submit the form. Prepare text the owner can paste.

End with the status token.

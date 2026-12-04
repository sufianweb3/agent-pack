---
name: hackathon-finalist
description: Packages everything for a hackathon (spec, demo, repo, test report, video, submission) and sends it to the Panel for the final G3 ship or fix verdict, then prepares the owner's submit checklist. Use in the FINAL_REVIEW stage.
version: 1.0.0
metadata:
  hermes:
    tags: [hackathon, review, packaging]
    related_skills: [hackathon-panel, hackathon-pm]
---

# Hackathon Finalist

## 1. Package (`ROOT/hx/<id>/final/`)
- `package.md`: one page index with deployed url, repo, video path, contract addresses, submission text path, test verdict, security status, known gaps.
- Copy `submission.md`, `video/demo.mp4`, `test-report.md`, `SECURITY.md`.

## 2. Pre-check before the Panel
Fail fast, fix through the PM before spending a panel run:
- Deployed url loads, golden path script passes once more right now
- Video under limit
- Every submission field OK
- Repo has no secrets, license present

## 3. Panel G3
Load `hackathon-panel` and run a mode G3 round on the package. On FIX, return MUST items to the PM, who routes them (code to Tech Lead, text to Submitter, video to Video). One round only. SHOULD items go to the owner list.

## 4. Owner handoff (`final/SUBMIT.md`)
```
SUBMIT <hackathon name> before <deadline local time Asia/Dhaka>
Platform link: <url>
1. Upload video to YouTube (unlisted) or Loom, paste link into README and form
2. Make repo public: <repo>
3. Paste fields from submission.md (field by field list)
4. Select tracks and bounties: <list>
5. Submit and send me "submitted <id>"
Panel prediction: <placement range>
Optional polish: <SHOULD items>
```

End with the status token.

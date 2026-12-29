# BLACKWALL release quality gate v1.1.0
For each project, mark PASS, FAIL, BLOCKED, or N/A and give evidence/reason. Required applicable gates must PASS; blocked and failed gates prevent READY. N/A must be explained. Use actual project commands, not arbitrary tools.

| Gate | Required evidence |
|---|---|
| Scope & baseline | Commit/branch and baseline results; clear requirements and actual changed files |
| Expert judgment | Acceptance criteria, relevant invariants and risks; alternatives/tradeoffs for material decisions; reasoned simplest robust approach. |
| Functionality | Main use cases, regression and relevant bad/edge inputs, expected/observed results |
| Build & maintainability | Build/lint/type/test commands appropriate to stack; no new critical regressions |
| Independent verification | Acceptance-to-test mapping; representative negative, boundary and regression cases; independent oracle/review for significant risk when feasible; actual command/results, not assumed. |
| Integration & recovery | Real integration or explicitly labeled isolated simulation; failures, retry/idempotency/concurrency as applicable |
| Operational resilience | Relevant state, failure, retry, concurrency, observable recovery, compatibility and rollback evidence; cost/resource constraints respected. |
| Security & privacy | Input/auth/config/secrets/dependencies checks; sanitized test data and artifacts |
| UX & brand | Real UI states and keyboard access where applicable. Apply the Mandatory Visual Quality Gate below to every visual. |
| Documentation | README setup/test/demo, truthful status, requirements and limitations |
| Visual architecture | Actual node-based workflow and source trace, dark SVG/PNG, README integration and inspected output; optional light variant only if requested. |
| Portfolio evidence | Preview matches tested state; accurate project type, authorship, screenshots and links; no client or performance fabrication |
| Approval | Reviewable diff and handoff; JK explicitly approves any public push, post, production deployment or client contact |

## Mandatory Visual Quality Gate

Applies to every current and future BLACKWALL project across Codex, Antigravity and any other agent. Follow BRAND_GUIDELINES and VISUAL_ARCHITECTURE_V1 for identity, authorized client exceptions and diagram requirements.

1. Inspect every exported image, screenshot, illustration, workflow and architecture diagram individually at its intended display size. Require sharp detail, legible text without excessive zoom, sufficient contrast, consistent alignment, balanced spacing and clear edge padding. Reject tiny type, overlap, clipping, blur and labels touching borders. Use a narrow layout or split dense visuals when needed.
2. For GitHub delivery, verify each asset on the actual GitHub page at desktop and mobile widths after an authorized push. Check the rendered README, linked views, loading and responsive selection. Record commit, paths, viewport sizes and visual evidence. Distinguish emulation from physical devices. Local previews alone cannot pass this check. Never publish to obtain evidence without authorization.
3. Correct every defect and repeat the affected checks. Any defect is FAIL. Missing required access or evidence is BLOCKED. Do not mark a project DONE or approved until this gate passes. Document N/A only for genuinely absent visual or GitHub scope.

## Handoff
Project/version/branch/commit; what changed; exact files and artifacts; commands + counted results where measurable; explicit failed/blocked/skipped checks; risk/limitations; rollback path; next step; publication status. A quality gate is not proof of perfection, nor a substitute for human review.

A material release must be evaluated against EXPERT_ENGINEERING_STANDARD.md. Do not misrepresent a quality gate as a certification. Required gates must pass with evidence; risk-based N/A decisions must be explained. No approval or release action is implied by a passing technical gate.

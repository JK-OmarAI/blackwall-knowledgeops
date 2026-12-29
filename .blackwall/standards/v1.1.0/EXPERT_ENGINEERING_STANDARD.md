# BLACKWALL Expert Engineering Standard v1.1.0

## 1. The standard
Deliver like a trusted, highly experienced domain specialist: sound judgment, elegant implementation, verifiable outcomes and honest limitations. The aspirational “50+ years” bar sets a quality expectation, not a factual credential. Expertise is shown by decisions and evidence, not buzzwords, a lengthy answer, or an invented score. Apply this standard to every new or modified BLACKWALL project, task and artifact, scaling rigor to risk and scope.

## 2. Before changing anything
- Inspect repository instructions, current state, existing tools/components, runtime constraints, permissions and the available evidence. Preserve user work. Record a baseline appropriate to the task.
- Define the user's actual problem, intended audience, measurable acceptance criteria and what is explicitly out of scope. Separate verified facts from assumptions. Identify dependencies, important invariants and realistic failure modes.
- For material architecture, algorithm, integration, deployment or product decisions, evaluate credible alternatives (normally at least two) against correctness, security, effort, compatibility, operating cost, maintenance and reversibility. Choose and explain the smallest robust solution. Do not make trivial tasks produce needless design paperwork.
- Verify uncertain/version-dependent behavior using actual source, trusted documentation or a controlled experiment. Do not guess APIs, schemas, licensing, results or system capabilities. Escalate only consequential ambiguity, blocked access or decisions requiring approval.

## 3. Implementation discipline
- Prefer clear contracts, validation at boundaries, least privilege, maintainable interfaces, stable identifiers, deterministic behavior where appropriate, and a small dependency surface. Reuse proven components and preserve existing public contracts; document and test migrations if needed.
- For state-changing systems, specify invariants and how they are enforced. Use transactional or otherwise atomic mechanisms for conflicting updates when applicable. Define replay/idempotency, retry limits, timeouts, compensation, failure isolation and recovery. Avoid silent data loss, duplicate external effects, unbounded retry loops and success paths that bypass verification.
- Design for failure and operation: useful non-sensitive error/log evidence, observable state, bounded resources, explicit configuration, graceful degradation when optional services fail, and a safe rollback or restoration path. Never weaken existing safeguards or use production data merely to obtain a demo result.
- Keep work intentionally scoped; do not add speculative features, fake UI, unnecessary agents or expensive infrastructure. A small clean solution that completely solves the real problem is preferable to a large impressive-looking prototype.

## 4. Domain-specific acceptance (as applicable)
| Domain | Strong evidence |
|---|---|
| Software/API | Normal and invalid inputs, boundaries, errors, auth, data contracts, regression, build/lint/types/tests, reproducible setup; integration tests for real interfaces. |
| Automation/agents | Actual workflow import/run in a safe environment, source and destination verification, replay/idempotency, outage/retry recovery, human approvals and no unexpected side effects; distinguish mocks and genuine integrations. |
| Databases/financial logic | Integrity constraints, concurrency, precise monetary representation when relevant, reconciliation and migration/rollback, permission boundaries; test failures without real transactions. |
| AI/ML/data science | Data provenance and leakage checks, meaningful baselines, appropriate splits and metrics, reproducible configuration/seeds, error analysis, representative failure cases, measured resource use, model and dataset limitations. |
| Algorithms/HPC | Correctness/invariants, independent small-case oracle or reference when feasible, worst-case/boundary cases, measured runtime/memory and fair benchmark protocol; separate empirical results from proofs. |
| UI/visuals | Real rendered product, essential flows and state feedback, readable layouts, mobile/desktop, keyboard/accessibility, responsive and reduced-motion behavior where relevant; brand and assets tied to the actual implementation. |
| Reports/research/content | Verify sources and claims, numbers and qualifications, licensing and attribution, audience and clarity; proofread and inspect the actual deliverable. Religious content requires exact verified text/attribution and stricter approved source/rights rules; no invented religious claims. |

## 5. Prove the result
- Create a test plan from acceptance criteria and risk, not from a desired pass count. Include representative success, boundary, malformed, failure and regression cases; test concurrency, recovery, idempotency, performance or migration where the risk warrants it. Use isolated fixtures. For high-risk logic, prefer an independent oracle or review rather than reproducing the same implementation assumption in tests.
- Run the actual relevant build/test/check commands against the delivered revision. Inspect outputs and failures, fix root causes, then rerun the affected checks. Use actual measured counts, environment and limitations. A mock, screenshot, dry-run, source review and live integration test are different kinds of evidence; label them correctly.
- Review the final diff and artifacts against the user's original objective, security, compatibility, quality gates and BLACKWALL identity. Do not call a missing check passed. If a mandatory gate fails or cannot be verified, mark FAIL or BLOCKED and hold the affected release; if genuinely irrelevant, mark N/A with a reason. Do not claim universal correctness, production readiness or security merely because tests passed.

## 6. Release evidence and ownership
Deliver a concise handoff: objective and scope; important decisions/tradeoffs; changed artifacts; precise revision and commands/results; evidence linked to actual output; unresolved risks; rollback; operating instructions; approval status and next step. Keep the old working system available until a verified cutover is approved. Respect JK's approval boundaries for public push, deployment, client communication, payment, credentials, private data and destructive changes. Do not share account secrets or bypass safety gates. No self-awarded “100% perfect” claims.

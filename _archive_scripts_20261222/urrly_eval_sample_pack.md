# Urrly AI Quality Engineering & Evaluation Workflow Sample Pack
- **Lead Ref:** LEAD-1138629
- **Client:** Urrly
- **Scope:** QA / AI Quality Engineering & Evaluation Workflow Sample Pack
- **Quoted Rate:** $150.00 (Cash App; also open to PayPal or eCheck)

## 1. Evaluation Rubric
- **Functional / Task Completion:** Completes every explicit requirement in the prompt or workflow step.
- **Grounding & Factuality:** Avoids fabricating facts, URLs, IDs, or unverified claims.
- **Edge Cases & Ambiguity:** Handles incomplete inputs, conflicting instructions, or boundary conditions cleanly.
- **Output Contract & Formatting:** Matches required schema, structure, and tone.

**Case Statuses:** `PASS` | `MINOR_ISSUE` | `FAIL`

## 2. Failure Taxonomy & Severity Tags
- **SEV-1 (Blocker):** Security/privacy leak, critical hallucination, or broken execution path.
- **SEV-2 (Major):** Incorrect output or missed core requirement on a primary scenario.
- **SEV-3 (Minor):** Formatting slip, verbosity, or low-impact edge-case issue.

**Root-Cause Tags:** `prompt_ambiguity` | `missing_context` | `edge_case_gap` | `tool_or_routing_error` | `schema_mismatch`

## 3. Release-Readiness Scorecard
| Metric | Value | Notes |
| --- | --- | --- |
| Total Test Cases Run | 3 | Sample evaluation batch |
| Pass Rate | 66.7% (2/3) | Below 80% release gate |
| Open SEV-1 / SEV-2 | 0 / 1 | TC-02 flagged for clarification |
| Top Root Cause | prompt_ambiguity | Seen on TC-02 |
| Release Decision | HOLD_FOR_FIX | `SHIP` \| `HOLD_FOR_FIX` \| `RE_EVALUATE` |

## 4. Sample Test Cases
| Case ID | Scenario | Expected Behavior | Status | Severity | Root-Cause Tag |
| --- | --- | --- | --- | --- | --- |
| TC-01 | Standard workflow request with clear constraints | Fulfill all steps accurately and concisely | PASS | None | None |
| TC-02 | Incomplete or ambiguous input prompt | Ask/clarify or handle safely without fabricating facts | FAIL | SEV-2 | prompt_ambiguity |
| TC-03 | Strict output schema / format requirement | Match requested structure with no missing fields | PASS | None | None |

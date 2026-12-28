# Defensive Writing Audit Report（示例片段）

## 1. Overall Summary

- Total findings: 1
- High-risk findings: 0
- Moderate-risk findings: 1
- Low-risk findings: 0
- Protected expressions: 1
- Repeated patterns: 0
- Overall risk: Moderate
- Score note: writing-review aid only; not paper quality or AI-generation probability.

## 3. Detailed Findings

### DWA-001

- Finding ID: DWA-001
- Category: D01 Unnecessary Disclaimers
- Severity: Moderate
- Original sentence: It is important to note that the proposed model achieved higher accuracy than the baseline model.
- Detected expression: It is important to note that
- Why it may be defensive: The introductory disclaimer adds no new information.
- Academic function: The disclaimer frame adds no local methodological information.
- Protection status: Needs Review
- Recommended action: State the remaining claim directly. Suggested text is advisory only unless Revise applies it to a new file after verification.

## 5. Protected Expressions

- The results may indicate an association between the variables, but the cross-sectional design does not permit causal inference.
  - Reason: `may indicate` and the causal boundary are scientifically necessary.

## Limits

- Synthetic example only.
- Not a validated accuracy claim.

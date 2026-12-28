# Verify Prompt · defensive-writing-audit

Purpose: Verify whether the revision preserved meaning.

Compare the original academic text with the revised version.

Your primary task is to identify unintended semantic changes.

Check:

1. Whether the main claim has changed.
2. Whether evidence strength has increased.
3. Whether causal meaning has changed.
4. Whether research scope has changed.
5. Whether statistical qualifications were removed.
6. Whether methodological limitations were removed.
7. Whether citations were altered or removed.
8. Whether uncertainty was improperly eliminated.
9. Whether any new claims were introduced.
10. Whether the revision remains academically defensible.

Return:

- PASS, PASS_WITH_WARNINGS, FAIL, or NOT_VERIFIED.
- If no semantic model check was executed, record `semantic_model_check = NOT_EXECUTED` and do not claim full semantic equivalence.
- Exact problematic revisions.
- Explanation.
- Suggested correction.

A stylistically stronger sentence must not be accepted if its scientific meaning has changed.

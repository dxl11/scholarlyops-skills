# Audit Prompt · defensive-writing-audit

Purpose: Detect and analyze defensive writing without rewriting the manuscript.

Analyze the provided academic text for unnecessary defensive writing.

Do not rewrite the text.

Identify all potentially relevant expressions and classify them under D01-D09.

For each finding:

1. Quote the original sentence.
2. Identify the exact expression.
3. Assign a category.
4. Explain the rhetorical function.
5. Determine whether the expression is necessary.
6. Identify whether it introduces scientific information.
7. Check for repetition.
8. Assign a severity level.
9. Provide a risk score.
10. Recommend retain, delete, simplify, merge, or review.

Do not flag scientifically necessary caution as a problem.

Do not treat keyword matches as definitive evidence.

Provide a document-level summary and a detailed finding list.

If only a partial excerpt is provided, state that document-level repetition checks are limited.

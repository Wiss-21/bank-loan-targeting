---
name: question-first-analysis
description: Use when analysing a dataset to answer a business question. Starts from the decision to be made, checks the data before using it, measures uncertainty, and ends with a recommendation and honest limits.
---

# Question-first analysis

The analysis serves a decision. Never start from the data and look for something interesting.

## 1. Write the question and the decision (before touching data)
- One business question, in plain words.
- The decision it supports: who acts, and what would they do differently depending on the answer?
- If either is missing, ask the user. Do not invent them.

## 2. Check the data before using it
- Row counts, keys (are ids unique?), date range, missing values, duplicates.
- Verify any code or label meaning against the documentation. If it cannot be verified, say "assumed" in the write-up.
- Note what the data cannot tell you (e.g. no causes, small samples, old data).

## 3. Build measures from what was known at decision time
- A prediction or comparison may only use information available *before* the outcome. Check for leakage (e.g. balances measured after a loan was paid out).

## 4. Analyse simply first
- Start with the simplest method that could answer the question. Add complexity only if it changes the answer.
- Cross-check the result with a plain rule or a simple count.

## 5. Measure uncertainty
- Give sample sizes next to every rate or average.
- Use a confidence range or a significance test for any claim of "A differs from B". If ranges overlap, say there is no evidence of a difference.
- For groupings or models, check stability: different random starts, resampled data.

## 6. Write the result, in this order
1. **Answer** in two or three sentences (the recommendation).
2. **Evidence**: the few tables or charts that carry the answer.
3. **Limits**: what the data cannot show, written so a sceptical reader would agree. Separate what was measured from what was assumed.
4. **Next step**: what extra data or test would settle the remaining doubt.

## Rules
- Never state a number that was not computed in this analysis.
- Match the wording to the evidence: "no riskier" is not "safer".
- Tag unverified claims as assumptions.

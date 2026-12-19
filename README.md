# Which clients should a bank lend to, and on what terms?

**Business question:** Which groups of clients does this bank have, which group is the best target for a new loan offer, and where does repayment risk sit: in the client, in the loan, or in how the two match?

**Everything is in one notebook:** [`notebooks/fintech_bank_loan_targeting.ipynb`](notebooks/fintech_bank_loan_targeting.ipynb). It holds the SQL, the grouping, the chart, the repayment checks and the limits, with results saved in the file so it reads on GitHub without running anything. Every number in its result and limits write-ups is generated from the data.

**Data:** the Berka dataset (PKDD'99 discovery challenge), a real anonymised Czech bank, 1993-1998 (4,500 accounts, 682 loans, over a million transactions). 4,499 accounts are analysed; one was dropped for having under 3 months of history. The method carries over to a modern bank; the numbers do not.

## Approach
1. **SQL (DuckDB)** builds one row per account owner. Borrowers are measured up to (not including) the day of their loan; non-borrowers up to a randomly drawn pseudo-date at a comparable account age, so both are measured over similar stretches of their life.
2. **Clustering (k-means)** groups clients on four behaviour measures only: average balance, money in, money out and cash share. Age and district describe the groups afterwards but are not used to form them.
3. **Repayment checks** use loans issued up to 1997 (loans from 1998 have had almost no time to go bad), with 95% ranges and an exact test for the group difference.
4. **Loan characteristics** are examined in a logistic regression that controls for loan length and issue year, with finished-unpaid and in-arrears loans analysed separately, plus robustness checks and a time split.

## Result
| Group | Accounts | Typical client | Loans | Bad loans (B or D) |
|---|---|---|---|---|
| G1 most active | 2,653 | median money in 20,679 per month, balance 41,660, age 38, 8% hold a card | 626 borrowers; 484 loans issued up to 1997 | 65 (13.4%, range 10.7% to 16.8%) |
| G2 least active | 1,846 | median money in 5,293 per month, balance 21,220, age 52, 0% hold a card | 56 borrowers; 40 loans issued up to 1997 | 7 (17.5%, range 8.7% to 32.0%) |

*"Loans" counts loans issued up to 1997 only; "borrowers" is every account with a loan.*

**Suggested target:** the most active group, 2,027 accounts that do not yet have a loan, because they move far more money each month and so are the clients most likely to be able to carry repayments. This is a business assumption, not a repayment finding. Ten other random draws of the pseudo-dates gave between 2,017 and 2,061 such accounts, but individual accounts can switch group (agreement with the main run 0.88 or better).

**What the data can and cannot say**
- The repayment difference between the two groups (13.4% against 17.5%) is **not distinguishable from chance** (p = 0.47); the least-active group has only 40 loans.
- Among borrowers split into thirds by money in per month, bad-loan rates are 17.7%, 11.5%, 12.0%. The ranges overlap, so activity alone does not clearly predict repayment.
- The groups are only **weakly separated** (silhouette 0.48). They are very stable under refitting (agreement with the full fit at least 0.98 on 80% resamples, 1 = identical), but stable is not the same as real: the groups are useful labels, not natural boundaries.
- The recommended group is also younger (median age 38 against 52) and far more likely to be borrowers already (24% against 3%). Part of that comes from the bank's own past lending choices, and an activity-based rule would in practice favour younger clients.
- Repayment is only observed for loans the bank approved, and many loans were still running when the data ends. The meaning of the loan status codes (A to D) and of the second account holder (DISPONENT) comes from the dataset's documentation and was not verified.

## Where does repayment risk sit?
Using the 524 loans issued up to 1997 (72 bad). A logistic regression holds loan length and issue year fixed. Odds ratios are **per one standard deviation** of each factor (loan amount and balance on a log scale); 1 means no link.

| Factor | Bad (B or D) | Finished unpaid (B) | In arrears (D) |
|---|---|---|---|
| Loan amount | 2.82 (1.85 to 4.30) | 2.42 (1.29 to 4.53) | 2.73 (1.60 to 4.68) |
| Client's balance before the loan | 0.52 (0.40 to 0.67) | 0.65 (0.46 to 0.91) | 0.51 (0.36 to 0.72) |

- **Both the loan and the client matter.** Larger loans go with more bad loans (at a given length, a larger loan means a higher monthly instalment), and a larger balance goes with fewer, in both outcome types. Balance is a client trait, but it moves closely with money in per month, so the two cannot be told apart.
- **One ratio summarises it well.** Loan amount divided by balance fits almost as well as amount and balance separately (AIC 380.7 against 379.8; lower is better) and far better than amount alone (404.6) or balance alone (407.2). There is no sign of an interaction (p = 0.3).
- **In plain rates** (thirds cut within each loan length, low / middle / high loan-to-balance): short loans, 12-24 months: 0.2 to 1.2x balance (71 loans): 5.6%; 1.2 to 1.9x balance (71 loans): 14.1%; 1.9 to 12.7x balance (71 loans): 18.3%. Long loans, 36-60 months: 0.3 to 3.1x balance (104 loans): 4.8%; 3.1 to 5.5x balance (103 loans): 10.7%; 5.5 to 66.9x balance (104 loans): 27.9%.
- **Robustness.** Dropping 1997 loans and/or 60-month loans (which have had less time to show up as bad) leaves the odds ratios similar: amount 2.36 (1.40 to 3.99) and balance 0.44 (0.30 to 0.64) in the most restricted sample (263 loans, 38 bad).
- **Out of sample, only modest.** Fitted on loans to 1995 (211 loans, 30 bad) and scored on 1996-97 (313 loans, 42 bad), the model's AUC is 0.69 (0.5 = guessing); loan length alone gives 0.52.

**Suggested approach:** offer loans to the most active group, but check each offer's size against the client's balance before approving it. This is an **association among loans the bank approved**, not proof that capping loan sizes would lower defaults. It is exploratory work on one dataset with 72 bad loans. The two main odds ratios are far from 1 and would survive a multiple-testing correction; the secondary patterns would not necessarily. The data has no prices, margins or losses given default, so it cannot say what terms would be *profitable*, only where repayment problems concentrated. Test it on new data before using it.

## Reproduce
1. Download the Berka tables (client, account, disp, district, loan, card, order, trans as `;`-separated `.csv`) into `data/raw/`. The raw data is not in this repository because its licence could not be confirmed.
2. `pip install -r requirements.txt` (exact tested versions in `requirements-tested.txt`).
3. Open the notebook from the `notebooks/` folder and run all cells (about two minutes).

## Claude tools built for this project
See [`claude-tools/`](claude-tools/): a skill (`question-first-analysis`), a reviewer agent that audited this analysis three times, and an MCP server (`mcp-server/bank_server.py`) that lets Claude query the data read-only.

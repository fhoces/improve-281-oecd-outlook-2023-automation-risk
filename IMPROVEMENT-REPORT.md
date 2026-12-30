# Improvement report: share of US employment in the occupations at the highest risk of automation

| | |
|---|---|
| Study | OECD Employment Outlook 2023: Artificial Intelligence and the Labour Market |
| Authors | OECD, 2023 (the measure is from Lassébie and Quintini, 2022) |
| Version used | The report (https://doi.org/10.1787/08785bba-en) and its companion working paper (https://doi.org/10.1787/646aad77-en) |
| Census score before | 3 of 6: code not published (the Figure 3.5 data file holds typed results; no code) |
| Census score after | 5 of 6 since 29 December 2026 (matches, from processed data or inputs as printed), under the match rule of that date: within 10 percent of the printed number (note of 29 December 2026 below). Before: 4 of 6: the calculation runs from public files and the main number misses; mark "ratings read off a figure" |
| Date | 2026-12-25 |
| Done by | Claude Opus, under the census project's improvement protocol |
| Cost | 4.94 dollars at API list prices: 2.04 for the searches, the code and its checks and 2.90 for the second check and this repository |

## 1. Summary
The OECD published the results of Figure 3.5 but no code and no table of the expert ratings behind it. This improvement reads the ratings from the drawings of the companion paper and runs the whole calculation for the United States on public data.
It finds the same 23 occupation groups at the highest risk as the paper. Their share of US employment in 2019 comes out at 23.25 percent, against 21.18 percent in the OECD's file, so the main number is missed by about 10 percent.
The 27 percent printed in the text of the report is the mean over 27 countries. It cannot be computed here, because the European survey files are not public.

## 2. What the authors published
- The report, the companion paper, and one data file for each figure. The file of Figure 3.5 (https://stat.link/xkr98z) holds one typed share per country. The file of Figure 3.4 (https://stat.link/36psan) holds the degree of automatability of 22 broad occupations.
- The average expert rating of each skill and ability appears only as a mark in Figures 1 and 2 of the companion paper.
- Searches on 2026-12-25: GitHub repositories (two searches) and GitHub code (one search), nothing; DataCite, no candidate. Earlier searches of the census (Zenodo, OSF, Harvard Dataverse, Hugging Face) returned nothing of the authors.

## 3. What was improved
- `code/read_figures.py` reads the 98 average ratings from the drawings of the companion paper, and the bars of its Figures A C.1 and A C.2.
- `code/run_all.py` combines the ratings with the importance values of O*NET 26.2, ranks 95 occupation groups, takes the top quartile, and computes its share of US employment from the 12 monthly files of the 2019 Current Population Survey (CPS).
- `code/diagnostics.py` holds calculations made after the miss, to explain it.

## 4. How it was checked
All choices were written down before any result was seen (`log/frozen.txt`). The full list is in `out/checks.txt`.

| Check | Ours | Target | Result |
|---|---|---|---|
| US share at the highest risk, percent (Figure 3.5) | 23.25 | 21.18 | missed (the band was 4 percent) |
| Names in the top quartile of 95 groups (companion, Figures A C.1 and A C.2) | 23 | 23 | passed |
| 22 broad occupations, largest difference in degree (Figure 3.4) | 0.263 | at most 0.02 | missed |
| 22 broad occupations, places in the order that agree | 15 | 22 | missed |
| 95 groups, largest difference in degree | 0.299 | at most 0.02 | missed |
| Reading of the drawings: largest distance of a mode from a whole number | 0.003 | under 0.02 | passed |
| Draws that give all 23 names at the top, under 1000 random orders of the ratings | 0 draws | 0 | passed |
| CPS employment, each month of 2019, largest difference from the published level | 470 persons | at most 500 | passed |

Two of the tests that must miss did so: the lowest quartile, and the ratings in reverse order (37.85 percent each). The companion's other definition of high risk also gave a value far below the band (7.31 percent).
One test fell short. When the ratings are given to the items in random order, 13.4 percent of 1000 draws still land within 4 percent of the published share. The limit set in advance was 5 percent. So the share alone is a weak test of the ratings. The degrees of the 22 broad occupations are a sharper test: none of the 1000 draws met its rule of 0.02, and our own calculation does not meet it either. The names at the top are a test of middling strength: no random order gave all 23, but 56 of the 1000 gave 20 or more, and the closest gave 22.

What the diagnostics say (made after the result was seen; they replace nothing):
- The ranking does not explain the missed share. With the paper's own ranking in place of ours the share is also 23.25 percent. The difference therefore comes from the employment data, from the occupation codes, or from how the quartile is counted. The paper does not describe these steps in enough detail to say which.
- Occupation codes matter. The default uses the SOC 2018 groups of O*NET 26.2, where stock clerks belong to the material moving workers. With the SOC 2010 groups the same 23 names hold 22.27 percent, still outside the band.
- 24 groups in place of 23 give 23.85 percent. March 2019 only gives 23.15. Ages 16 to 64 give 23.49. Employees only give 23.43.
- Our order of occupations is close to the paper's (rank correlation 0.99), but our degrees are closer together: 2.13 to 2.35 for the 22 broad occupations, against 2.02 to 2.61 in the OECD's file. Three other readings of the importance weights did not give the published degrees.
- The inputs do not seem to be the cause of the narrow range. Figure 5 of the companion uses the same ratings and importance values without the weights. Our shares of highly automatable items agree with its bars within 0.1 points for 15 of the 22 broad occupations, and so do our shares of bottleneck items. The wider published range most likely comes from a step of the weighting that the papers do not describe.
- The companion's Figure 6 applies its other definition of high risk to the United States. Its bar stands near 10.6 percent (read by eye), against 7.31 percent here.

**Second check (2026-12-25).** A new helper computed the main number with separate code, before opening ours, and found the same 23.25 percent. It read all 98 ratings from the drawing again. The weights were compared with the words of the paper and kept: the companion standardises because the sums differ between occupations, and the calculation divides by each occupation's sum. Two things were corrected, and neither moves the main number:
- The total of CPS employment was compared with a figure typed from memory. It is now compared with the published monthly series, and all 12 months agree.
- The test with the companion's other definition left out two items drawn at 3.4999, which the paper counts as 3.5. The result was 0.83 percent before and is 7.31 percent after.

## 5. What it does not do
- It does not compute the 27 percent printed in the text. That is the mean over 27 countries, and the European Labour Force Survey files are not public.
- It does not reproduce the published degrees of automatability, only the names at the top and nearly the same order.
- It does not redo the expert survey. The single answers of the experts are not published.
- The measure covers AI together with other automation technologies, as in the report.

## 6. Choices the paper does not state
All choices are in `out/choices.tsv`. Those that matter most:
- Importance values run from 1 to 5 and are divided by their sum for each occupation.
- The degree of an occupation group is the simple mean over its O*NET occupations.
- The top quartile counts each of the 95 groups once and holds 23 groups.
- Employment is the main job of all employed persons aged 16 and over, mean of 12 months, with the CPS weights.
- A Census occupation code that reaches several groups is split between them.

## 7. How to get the data
Every input is free and needs no account. Addresses, dates and checksums are in `inputs/SOURCES.tsv`. The companion paper must be saved from its page in a browser, because the OECD's site refuses scripts. O*NET 26.2 and its crosswalk are at onetcenter.org, the CPS files and the occupation code list at census.gov, the monthly employment level at fred.stlouisfed.org. The repository holds no data.

## 8. How to run it
From the folder `improved/`. Python 3.11 with the packages in `requirements.txt`.

    python3 code/run_all.py <inputs folder>
    python3 code/diagnostics.py <inputs folder>

Each takes under a minute. `sh test/clean_run.sh python3` runs the code from a clean copy and compares the results.

## 9. Files
- `code/`: the three programs.
- `inputs/SOURCES.tsv`: the list of inputs.
- `log/frozen.txt`: the choices written before any result.
- `out/`: checks, choices, diagnostics, and our 95 occupation groups.
- `test/`: the run from a clean copy.

## Note of 29 December 2026: the 10 percent match rule

On 29 December 2026 the project lead changed the census project's match rule: a re-run number matches when it is within 10 percent of the printed number and in the same direction. The condition that it also round to the printed digits was dropped, and a printed bound is compared as the printed number. This report was written under the earlier rule (within 4 percent, and in some cases rounding to the printed digits). Nothing in the code or the outputs changed. 23.25 percent against the 21.18 of the OECD's file is 9.8 percent above: a match, close to the limit of the rule.

29 December 2026: level 4 to 5, match rule changed to within 10 percent of the printed number (was 4 percent and rounding).

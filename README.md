# Improvement of "OECD Employment Outlook 2023: Artificial Intelligence and the Labour Market" (OECD)

OECD Publishing, 2023. The measure of automation risk is from Lassébie and Quintini (2022), OECD Social, Employment and Migration Working Paper 282.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

**Level since 29 December 2026: 5 of 6.** The census project's match rule changed that day to within 10 percent of the printed number, with no rounding condition; see the note of that date at the end of the report. 29 December 2026: level 4 to 5, match rule changed to within 10 percent of the printed number (was 4 percent and rounding).

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the two papers
by the census project, for the share of US employment in the occupations at the highest risk of automation in 2019 (Figure 3.5). The code gives
23.25 percent and the OECD's data file 21.18 percent, so the number is not reproduced. Everything is in `improved/`. It holds none of the authors'
materials and no input data.

## Where to get the original materials

- **The report**: https://doi.org/10.1787/08785bba-en. Data files of its figures: https://stat.link/36psan (Figure 3.4) and https://stat.link/xkr98z
  (Figure 3.5). The authors published no code.
- **The companion paper**, with the expert ratings as drawings: https://doi.org/10.1787/646aad77-en.
- **O*NET 26.2**, its crosswalk and its list of occupations (public): https://www.onetcenter.org.
- **Current Population Survey**, 12 basic monthly files of 2019, and the 2010 occupation code list (public): US Census Bureau.
- **Monthly employment level** (public): series LNU02000000 at https://fred.stlouisfed.org.
- **European Union Labour Force Survey**, needed for the average of 27 countries: not public, and not used here.

The full address, date and checksum of each input are in `improved/inputs/SOURCES.tsv`.

## Running

Python 3.11. From `improved/`, with the files of `inputs/SOURCES.tsv` in `inputs/`:

    pip install -r requirements.txt
    python3 code/run_all.py inputs
    python3 code/diagnostics.py inputs
    sh test/clean_run.sh python3

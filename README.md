# Improvement of "Artificial Intelligence and Employment: New Cross-Country Evidence" (Georgieff and Hyee)

OECD Social, Employment and Migration Working Paper No. 265, 2021 (journal version: Frontiers in Artificial Intelligence, 2022).

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

**Level since 31 December 2026.** The study as published: 3 of 6. With this improvement: 3 of 6. The level of the study as published went from 2 to 3: a file that the OECD posted with a later report holds one output of the paper, the average exposure to AI of each occupation. The improvement no longer raises the level. It still adds code for the exposure of each country and occupation and for the regressions, which the authors did not publish. See the note of that date at the end of the report.

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, for the chain behind Table 2 (exposure to AI and employment growth, 2012 to 2019, by level of computer use), with tests on
made-up files. Our code has never run on the authors' data. Everything is in `improved/`. It holds none of the authors' materials and no input data.

## Where to get the original materials

- **The paper**: https://doi.org/10.1787/c2c1d276-en (journal version: https://doi.org/10.3389/frai.2022.832736). The authors published no code
  for it. The average exposure of the 36 occupations is posted with a later OECD report (https://stat.link/2q5i1s). Section 2 of the report lists the places searched.
- **Matrix of AI applications and abilities** (Felten, Raj and Seamans, public): https://github.com/AIOE-Data/AIOE, file
  `Input/mturk_mapping_matrix.dta`. Put it in `inputs/frs/`. The tests need it too.
- **Progress scores of the nine AI applications** (Felten, Raj and Seamans, 2019): not public; from those authors. File
  `inputs/private/eff_progress.csv`, columns `applications,score`.
- **The 33 PIAAC tasks, their 12 groups and the link of 35 abilities to the tasks**: made by the authors, not published; from the authors. Files
  `inputs/private/task_categories.csv` (`task,category`) and `inputs/private/ability_task_link.csv` (`ability,task,link`).
- **PIAAC** (OECD Survey of Adult Skills): public-use files at https://webfs.oecd.org/piaac/ for most countries. Austria, Estonia and Finland
  need the national files with two-digit occupations, on application.
- **Employment**: EU-LFS microdata from Eurostat, on application by a research body (Eurostat's free table lfsa_egai2d can stand in for the
  counts); US CPS basic monthly files from the Census Bureau (public); ENOE from INEGI (public). Crosswalks: Census Bureau, BLS and INEGI.

## Running

Python 3.11 with pandas, numpy and statsmodels (statsmodels for the tests only). From `improved/`:

    python3 test/make_fake.py <path to mturk_mapping_matrix.dta> fake   # made-up files
    python3 test/test_all.py fake out                                  # tests
    python3 test/planted.py fake out                                   # planted errors, each must be caught
    python3 code/run_all.py <inputs folder> out                        # with real inputs, laid out as in the head of code/run_all.py

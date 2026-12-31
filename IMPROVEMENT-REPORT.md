# Improvement report: code for the main regression of the cross-country study of AI exposure and employment

| | |
|---|---|
| Study | Artificial Intelligence and Employment: New Cross-Country Evidence |
| Authors | Alexandre Georgieff and Raphaela Hyee, 2021 (journal version 2022) |
| Version used | OECD Social, Employment and Migration Working Paper No. 265, 2021, https://doi.org/10.1787/c2c1d276-en (journal version: Frontiers in Artificial Intelligence 2022, https://doi.org/10.3389/frai.2022.832736) |
| Census score before | 3 of 6 since 31 December 2026: with a later report of its own, the OECD posted the average exposure to AI of each of the 36 occupations, an output of this paper; no code is published. The main result, on employment, is at level 2 without this improvement. Before that date: 2 of 6: method described in detail; no code or data published |
| Census score after | 3 of 6: the code now exists; it cannot run, because the authors' link of abilities to tasks and two other pieces are not published; mark "our code, never run on the authors' data" |
| Date | 28 December 2026 |
| Done by | Opus 5.5 (search, code and tests), under the census project's improvement protocol |
| Cost | 6.75 dollars at API list prices: 3.32 for the searches, the code and its checks and 3.43 for the second check and this repository |

## 1. Summary
The paper describes its method in detail, and no code or data of the authors was found when this work was done (see the note of 31 December 2026). This improvement adds Python code, written from the paper, for its main result: Table 2, column 4, where in occupations with high computer use the coefficient on exposure to AI is 85.73 (robust standard error 36.46, 274 country-occupation cells), so that one standard deviation more exposure (0.067) goes with 5.7 percentage points more employment growth from 2012 to 2019. The code goes from the survey records to the four columns of Table 2 and was tested on made-up files only, so the score with it means that the method now exists as code that someone holding the missing pieces can run.

## 2. What the authors published
The paper and its journal version. The journal version states that the data are public and points to the OECD page of the Survey of Adult Skills (PIAAC); its supplementary file holds more tables and figures of results, not the exposure scores and not the link of abilities to tasks (read on 23 December 2026). On 28 December 2026 these places were searched: the DataCite index (which covers openICPSR, Harvard Dataverse, ICPSR and Zenodo), four GitHub searches by title, author and topic, and the public repository of Felten, Raj and Seamans, whose exposure measure the paper adapts. No package of the authors was found.

## 3. What was improved
Two modules, a runner and a settings file, in `improved/code/`.
- `chain.py` holds each step of the paper. Progress of AI by ability: the shares of the Felten, Raj and Seamans matrix of applications and abilities, times the progress scores of the nine applications, summed (note to Figure 3). Average frequency of each PIAAC task by country and two-digit ISCO-08 occupation. Ability intensity: within each of the 12 task groups, the sum of the frequencies of the tasks linked to the ability, divided by the number of tasks in the group, summed over groups (note 26). Exposure of each cell: progress weighted by ability intensity. Scaling to a minimum of 0 and a maximum of 1. Share of workers who use a computer at work and its terciles (note 50). Employment of each cell from labour force survey records (EU-LFS, US CPS, Mexico's ENOE), through occupation crosswalks where needed (note 35), and its percentage change from 2012 to 2019. Equation (1): least squares with country fixed effects and robust standard errors, for all cells and for each tercile.
- A reader for Eurostat's free table of employment by two-digit occupation (lfsa_egai2d), as a stand-in for the EU-LFS records. It is off by default.
- `run_all.py` runs the chain from one folder of inputs and stops with a clear message when an input is missing. It writes the cells and the four columns of Table 2, with the standard deviation of exposure among high computer use cells.
- `settings.json` holds every open choice of section 6 as a named switch.

## 4. How it was checked
The builder ran the checks below on made-up files. A second agent then wrote its own version of the chain from the paper, before reading this code, and ran it on the same files.
- A separate implementation of the exposure score, the computer share and the terciles, written apart by matrix algebra, gives the same scaled exposure for all 828 made-up cells (largest gap below 1e-13) and the same terciles.
- The made-up files plant a different slope in each tercile (-20, 10 and 80). The chain gives them back to 12 digits, with 276 cells in each tercile (23 countries times 36 occupations).
- Hand cases: a weighted task mean, the coding of skipped computer questions, the computer share, employment through two crosswalks with equal splits, the Eurostat reader. All pass.
- The coefficient and the robust standard error agree with the statsmodels package to 12 digits.
- Seven planted errors were each caught by at least one test: weights dropped, terciles by country, scaling over the wrong cells, skipped computer questions left blank, ten applications in place of nine, classical standard errors, growth in log points.
- Second check: the separate chain of the second agent gave the same four columns as the code on the made-up files (column 4: 80.0000 in both). It found that the made-up survey files carried an occupation code 36, which ISCO-08 does not have, so that the tests ran on 37 occupations (849 cells). The made-up files were corrected, the code now stops on a code outside ISCO-08, and a test checks that the sample holds 36 occupations.
- Second check: three more planted errors were each caught: Greece's code in the EU-LFS records left unmatched, "don't know" answers on computer use counted as "no", and ability intensity divided by the number of linked tasks in a group instead of the group's size.
- The arithmetic of note 56 holds: 0.067 times 85.73 is 5.74.
- A clean copy of the code and tests gave identical outputs.
- Not checked: no number of the paper could be compared, because the code has never run on the authors' inputs.

## 5. What it does not do
It does not give any number of the paper. The made-up files give no evidence about AI and employment. It does not build the task list, the task groups or the link of abilities to tasks: the authors made these by hand and have not published them. It does not cover the controls of Table 3, the working-hours results (Tables 4 and 5) or the results with job postings.

## 6. Choices the paper does not state
Each is a switch in `settings.json`; the full list with the place in the paper is in `improved/out/choices.tsv`.
- The value given to each survey answer: 1 (never) to 5 (every day), as coded in the PIAAC files.
- PIAAC sampling weights in the cell means: used.
- Questions on computer tasks skipped by those who use no computer at work: coded "never".
- PIAAC respondents: all with a valid two-digit occupation of the current job (ISCO2C).
- The exposure score divides by the sum of ability intensities, as Felten, Raj and Seamans do.
- Scaling to 0 and 1 over the cells of the regression; the paper says "the full sample of occupation-country cells", the same words it uses for the terciles, whose printed sizes (274 each, 822 in all) tie them to the regression sample.
- PIAAC year of Greece and Slovenia: 2015 (the paper names exceptions for Hungary, Lithuania and Mexico only).
- Occupation crosswalks for the US and Mexico, and an equal split of a worker across several target codes.
- The 36 occupations: all two-digit ISCO-08 groups except the armed forces, the two IT groups the paper excludes, subsistence farmers and street vendors. The paper excludes the IT groups in note 23; the last two are our inference, from their absence among the 36 names of Figure 4.
- The cells over which exposure is scaled to 0 and 1 change the size of the coefficient: on the made-up files, scaling over every cell, the excluded occupations included, moves column 4 from 80 to about 142.
- Column names of the survey records (EU-LFS: COUNTRY, YEAR, QUARTER, ILOSTAT, ISCO3D, COEFF; CPS: HRYEAR4, HRMONTH, PEMLR, PTIO1OCD, PWCMPWGT; ENOE: YEAR, QUARTER, CLASE2, P3, FAC) were written from the public documentation as known to us and have not been checked against the files. They are settings, to be confirmed by whoever holds the files.

## 7. How to get the data
- Felten, Raj and Seamans matrix of applications and abilities: public, in their GitHub repository (AIOE-Data/AIOE, folder Input). Obtained.
- Progress scores of the nine AI applications used by Felten, Raj and Seamans (2019): not in their public repository, which sets all applications to 1. From those authors.
- The 33 PIAAC tasks, their 12 groups and the link of 35 abilities to them: made by the authors, not published. From the authors.
- PIAAC: public-use files from the OECD for most countries. The public files of Austria, Estonia and Finland carry no two-digit occupation; these need the national restricted files, on application.
- EU-LFS records: from Eurostat, on application by a research body. Eurostat's free table lfsa_egai2d gives employment by country, two-digit occupation and year, and can stand in for the counts, with small cells suppressed and today's revised series.
- US CPS basic monthly files: public, from the Census Bureau. ENOE: public, from INEGI. Crosswalks: Census Bureau (census codes to SOC 2010), BLS (SOC 2010 to ISCO-08), INEGI (SINCO to ISCO-08).
The repository holds no data.

## 8. How to run it
Python 3.11 with pandas 2.2, numpy 1.26 and statsmodels 0.14 (statsmodels for the tests only). From the folder `improved/`:
- Made-up files: `python3 test/make_fake.py <the Felten, Raj and Seamans matrix .dta> <folder>`
- Tests: `python3 test/test_all.py <folder> out` and `python3 test/planted.py <folder> out`
- With real inputs laid out as in the head of `code/run_all.py`: `python3 code/run_all.py <inputs folder> out`

## 9. Files
- `improved/code/`: `chain.py`, `run_all.py`, `settings.json`.
- `improved/test/`: `make_fake.py` (made-up files), `independent.py` (the separate implementation), `test_all.py`, `planted.py`, `gate_isco2c.py` (the count of two-digit occupation codes in the PIAAC public files).
- `improved/out/`: `checks.txt`, `planted.txt`, `choices.tsv`.
- `improved/inputs/SOURCES.tsv`: each input, its public address, date and checksum. The inputs themselves are not in the repository.

## Note of 31 December 2026: the level of the study

Some levels of the census changed on this date, after a second assessment of its studies. Nothing in the code or the results of this repository changed. The level of the study as published went from 2 to 3: a file that the OECD posted with a later report holds one output of the paper, the average exposure to AI of each occupation. The improvement no longer raises the level. It still adds code for the exposure of each country and occupation and for the regressions, which the authors did not publish. The file is the spreadsheet of Figure 3.2 of the OECD Employment Outlook 2023, https://stat.link/2q5i1s. It does not hold the exposure by country, which the regressions need, and it was not used here. The census now takes column 1 of Table 2 as the main result (no clear relation over all occupations), and column 4 as a second result; the code computes all four columns. The level with this improvement stays at 3, now equal to the level as published.

31 December 2026: as published 2 to 3 of 6; with this improvement 3 of 6, unchanged.

# Code for Table 2 of Georgieff and Hyee (OECD, 2021), written from the paper

The report is in [../IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

- `code/chain.py`: each step of the paper, from survey records to equation (1). `code/run_all.py`: runs the chain from one folder of inputs.
  `code/settings.json`: every open choice as a named switch (listed with its place in the paper in `out/choices.tsv`).
- `test/make_fake.py`: made-up files shaped like the inputs. `test/independent.py`: a separate implementation of the exposure score.
  `test/test_all.py` and `test/planted.py`: the tests and the planted errors. `test/gate_isco2c.py`: counts two-digit occupation codes in
  PIAAC public-use files.
- `out/`: the results of the tests on made-up files and the list of choices. No number of the paper comes from made-up files.

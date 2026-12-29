"""Tests of the chain on made-up files. python3 test/test_all.py <made-up inputs folder> [<out folder>]

Writes each check with its pair of numbers. Printed targets of the paper appear only in check_printed_arithmetic,
on values the paper prints (note 56), never in code/.
"""
import json, os, sys, tempfile
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "code"))
sys.path.insert(0, HERE)
import chain  # noqa: E402
import run_all  # noqa: E402
import independent as ind  # noqa: E402

SLOPES = {"low": -20.0, "medium": 10.0, "high": 80.0}


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(b))


def run_tests(inp, overrides=None):
    cfg = json.load(open(os.path.join(HERE, "..", "code", "settings.json")))
    cfg.update(overrides or {})
    cfg_path = os.path.join(tempfile.mkdtemp(), "settings.json")
    json.dump(cfg, open(cfg_path, "w"))
    res = []

    def chk(name, ours, target, ok):
        res.append((name, ours, target, bool(ok)))

    # 1. Ability progress against the separate implementation (real public FRS matrix, made-up EFF scores).
    matrix = pd.read_stata(os.path.join(inp, "frs", "mturk_mapping_matrix.dta"))
    eff = pd.read_csv(os.path.join(inp, "private", "eff_progress.csv"))
    p = chain.ability_progress(matrix, eff, cfg)
    q = ind.progress(inp)
    d = float((p - q[p.index]).abs().max())
    chk("ability progress, max gap to the separate code", d, 0.0, d < 1e-9 and len(p) == 52)

    # 2. Weighted task mean and the valid skip after 'no computer', on a hand-made cell.
    hand = pd.DataFrame({"CNTRYID": ["208"] * 3, "ISCO2C": ["24"] * 3, "SPFWT0": ["1", "3", "4"],
                         "G_Q04": ["1", "1", "2"], "C_D05": ["1"] * 3, "F_Q02a": ["5", "1", "N"], "G_Q05a": ["5", "3", "V"]})
    f = chain.task_frequency(hand, ["F_Q02a", "G_Q05a"], cfg)
    chk("weighted mean, F_Q02a (1*5+3*1)/4", float(f["F_Q02a"].iloc[0]), 2.0, close(f["F_Q02a"].iloc[0], 2.0))
    chk("valid skip after no computer is 'never', G_Q05a (5+9+4)/8", float(f["G_Q05a"].iloc[0]), 2.25,
        close(f["G_Q05a"].iloc[0], 2.25))
    cs = chain.computer_share(hand, cfg)
    chk("computer share (1+3)/8", float(cs["computer_share"].iloc[0]), 0.5, close(cs["computer_share"].iloc[0], 0.5))

    # 3. Employment from records through a two-step crosswalk with equal splits.
    rec = pd.DataFrame({"HRYEAR4": ["2012"] * 3 + ["2019"], "HRMONTH": ["1", "2", "1", "1"], "PEMLR": ["1", "2", "4", "1"],
                        "PTIO1OCD": ["100", "100", "100", "100"], "PWCMPWGT": ["10", "30", "99", "40"]})
    cw1 = pd.DataFrame({"a": ["100", "100"], "b": ["S1", "S2"]})
    cw2 = pd.DataFrame({"a": ["S1", "S2", "S2"], "b": ["2411", "2421", "3311"]})
    e = chain.employment_from_records(rec, cfg["employment_sources"]["cps"], [cw1, cw2], cfg)
    got = e.set_index(["isco2", "year"])["employment"].to_dict()
    want = {(24, 2012): 20 * (0.5 + 0.25), (33, 2012): 20 * 0.25, (24, 2019): 40 * 0.75, (33, 2019): 40 * 0.25}
    chk("employment, monthly mean through split crosswalks", got, want, all(close(got.get(k, -1), v) for k, v in want.items()))

    # 3b. The free Eurostat stand-in: only total sex, the chosen age band and two-digit codes are kept.
    es = pd.DataFrame({"freq": "A", "isco08": ["OC24", "OC24", "OC24", "OC2", "OC24"], "age": ["Y_GE15", "Y15-64", "Y_GE15", "Y_GE15", "Y_GE15"],
                       "sex": ["T", "T", "M", "T", "T"], "unit": "THS_PER", "geo": ["AT", "AT", "AT", "AT", "EL"],
                       "TIME_PERIOD": ["2012"] * 5, "OBS_VALUE": ["101.5", "100.9", "60", "500", "7"]})
    ee = chain.employment_from_eurostat(es, cfg)
    chk("Eurostat stand-in rows kept", ee.values.tolist(), [["AUT", 24, 2012, 101.5], ["GRC", 24, 2012, 7.0]],
        ee.values.tolist() == [["AUT", 24, 2012, 101.5], ["GRC", 24, 2012, 7.0]])

    # 4. Regression against statsmodels (OLS, country dummies, HC1).
    import statsmodels.api as sm
    rng = np.random.default_rng(3)
    s = pd.DataFrame({"country": rng.choice(list("ABCDE"), 200), "exposure": rng.random(200)})
    s["growth"] = 3 + 40 * s["exposure"] + rng.normal(0, 10, 200)
    r = chain.regress(s, cfg)
    X = pd.get_dummies(s["country"], dtype=float)
    X.insert(0, "exposure", s["exposure"])
    m = sm.OLS(s["growth"], X).fit(cov_type="HC1")
    chk("coefficient vs statsmodels", r["coef"], float(m.params["exposure"]), close(r["coef"], m.params["exposure"]))
    chk("HC1 s.e. vs statsmodels", r["se"], float(m.bse["exposure"]), close(r["se"], m.bse["exposure"]))

    # 5. End to end on the made-up files: the planted slope of each tercile comes back, N splits in thirds.
    out = tempfile.mkdtemp()
    t2, cells = run_all.main(inp, out, cfg_path)
    planted = pd.read_csv(os.path.join(inp, "planted_cells.csv"))
    chk("sample cells vs separate code", len(cells), len(planted), len(cells) == len(planted))
    mg = cells.merge(planted, on=["country", "isco2"], suffixes=("", "_p"))
    gap = float((mg["exposure"] - mg["exposure_p"]).abs().max()) if len(mg) else np.inf
    chk("scaled exposure, max gap to separate code", gap, 0.0, gap < 1e-9)
    agree = float((mg["computer_group"].astype(str) == mg["computer_group_p"].astype(str)).mean()) if len(mg) else 0
    chk("tercile agreement with separate code", agree, 1.0, agree == 1.0)
    for g, b in SLOPES.items():
        chk(f"planted slope, {g} computer use", t2[g]["coef"], b, close(t2[g]["coef"], b, 1e-6))
    occ = sorted(cells["isco2"].unique())
    chk("occupations in the sample: 36, none outside ISCO-08", len(occ), 36, len(occ) == 36 and set(occ) <= set(cfg["isco08_groups"]))
    ns = [t2[g]["n"] for g in SLOPES]
    chk("N per tercile equal", ns, [len(cells) / 3] * 3, max(ns) - min(ns) <= 1)
    sd = cells.loc[cells["computer_group"] == "high", "exposure"].std()
    chk("s.d. of exposure among high computer use", t2["sd_exposure_high"], float(sd), close(t2["sd_exposure_high"], sd))
    return res


def check_printed_arithmetic():
    """Note 56 of the paper: 0.067 * 85.73 = 5.74 (a check on printed values only)."""
    v = 0.067 * 85.73
    return [("note 56: 0.067 * 85.73", round(v, 2), 5.74, round(v, 2) == 5.74)]


def main(inp, out_dir):
    res = run_tests(inp) + check_printed_arithmetic()
    lines = [f"{'PASS' if ok else 'FAIL'}  {name}: ours {ours} / target {target}" for name, ours, target, ok in res]
    os.makedirs(out_dir, exist_ok=True)
    open(os.path.join(out_dir, "checks.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"{sum(r[3] for r in res)} of {len(res)} passed")
    return all(r[3] for r in res)


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "out") else 1)

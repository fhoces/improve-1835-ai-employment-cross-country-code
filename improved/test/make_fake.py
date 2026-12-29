"""Made-up inputs that look like the real ones (column names, codes, blanks, sizes as the paper and the files describe).

python3 test/make_fake.py <real FRS matrix .dta> <out folder> [seed]
Made-up data never count as a result. The growth of each cell is planted from an exposure computed by the test's
own code (test/independent.py), with a different slope in each tercile of computer use, so the chain must give the
planted slopes back exactly.
"""
import json, os, shutil, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import independent as ind  # noqa: E402

PIAAC_ITEMS = (["F_Q02a", "F_Q02b", "F_Q02c", "F_Q02d", "F_Q02e", "F_Q03a", "F_Q03b", "F_Q03c", "F_Q04a", "F_Q04b",
                "F_Q05a", "F_Q05b", "F_Q06b", "F_Q06c"] + [f"G_Q01{c}" for c in "abcdefgh"] + [f"G_Q02{c}" for c in "abcd"]
               + [f"G_Q03{c}" for c in "bcdfgh"] + [f"G_Q05{c}" for c in "acdefgh"])
LOST = ["controlprecision", "multilimbcoordination", "responseorientation", "reactiontime", "speedoflimbmovement",
        "explosivestrength", "extentflexibility", "dynamicflexibility", "grossbodycoordination", "grossbodyequilibrium",
        "farvision", "nightvision", "peripheralvision", "glaresensitivity", "hearingsensitivity", "auditoryattention",
        "soundlocalization"]
ISO = {"AUT": "40", "BEL": "56", "CZE": "203", "DNK": "208", "EST": "233", "FIN": "246", "FRA": "250", "DEU": "276",
       "GRC": "300", "HUN": "348", "IRL": "372", "ITA": "380", "LTU": "440", "MEX": "484", "NLD": "528", "NOR": "578",
       "POL": "616", "SVN": "705", "SVK": "703", "ESP": "724", "SWE": "752", "GBR": "826", "USA": "840"}
A2 = {"AUT": "AT", "BEL": "BE", "CZE": "CZ", "DNK": "DK", "EST": "EE", "FIN": "FI", "FRA": "FR", "DEU": "DE", "GRC": "EL",
      "HUN": "HU", "IRL": "IE", "ITA": "IT", "LTU": "LT", "NLD": "NL", "NOR": "NO", "POL": "PL", "SVN": "SI", "SVK": "SK",
      "ESP": "ES", "SWE": "SE", "GBR": "UK"}
ISCO2 = [1, 2, 3, 11, 12, 13, 14, 21, 22, 23, 24, 25, 26, 31, 32, 33, 34, 35, 41, 42, 43, 44, 51, 52, 53, 54, 61, 62,
         63, 71, 72, 73, 74, 75, 81, 82, 83, 91, 92, 93, 94, 95, 96]
SLOPES = {"low": -20.0, "medium": 10.0, "high": 80.0}


def main(frs, out, seed=7):
    rng = np.random.default_rng(seed)
    if os.path.exists(out):
        shutil.rmtree(out)
    for sub in ("frs", "private", "piaac", "employment/eu_lfs", "employment/cps", "employment/enoe", "employment/crosswalks"):
        os.makedirs(os.path.join(out, sub))
    shutil.copy(frs, os.path.join(out, "frs", "mturk_mapping_matrix.dta"))
    matrix = pd.read_stata(frs)
    abil = [c for c in matrix.columns if c not in ("application_id", "applications")]

    # Authors' private pieces, made up: EFF scores, 33 of the 39 items in 12 groups, a 0/1 link of 35 abilities.
    pd.DataFrame({"applications": matrix["applications"], "score": rng.uniform(0.2, 1.0, len(matrix)).round(3)}) \
        .to_csv(os.path.join(out, "private", "eff_progress.csv"), index=False)
    tasks = sorted(rng.choice(PIAAC_ITEMS, 33, replace=False).tolist())
    cats = np.concatenate([np.arange(12), rng.integers(0, 12, 21)])
    rng.shuffle(cats)
    pd.DataFrame({"task": tasks, "category": [f"group_{c + 1:02d}" for c in cats]}) \
        .to_csv(os.path.join(out, "private", "task_categories.csv"), index=False)
    kept = [a for a in abil if a not in LOST]
    assert len(kept) == 35, len(kept)
    rows = [(a, t, int(rng.random() < 0.3)) for a in kept for t in tasks]
    lk = pd.DataFrame(rows, columns=["ability", "task", "link"])
    for a in kept:  # every kept ability linked to at least one task (paper: 35 of 52 are)
        if lk.loc[lk.ability == a, "link"].sum() == 0:
            lk.loc[(lk.ability == a) & (lk.task == tasks[0]), "link"] = 1
    lk.to_csv(os.path.join(out, "private", "ability_task_link.csv"), index=False)

    # PIAAC-like person files, one per country, with blanks, valid skips and non-response codes.
    # task profile by occupation; occupations outside the sample get wider profiles, so that scaling over the wrong
    # set of cells moves the result (planted error T3)
    amp = {o: (2.0 if o in (25, 35, 63, 95, 1) else 0.6) for o in ISCO2}
    occ_level = {(o, t): 3.0 + amp[o] * rng.normal() for o in ISCO2 for t in PIAAC_ITEMS}
    occ_comp = {o: rng.uniform(0.05, 0.95) for o in ISCO2}
    for c, num in ISO.items():
        n = int(rng.integers(1100, 1500))
        isco = rng.choice(ISCO2, n).astype(object)
        isco[rng.random(n) < 0.12] = "9996"
        isco[rng.random(n) < 0.06] = "9995"
        d = pd.DataFrame({"CNTRYID": num, "CNTRYID_E": num, "SPFWT0": rng.uniform(50, 900, n).round(6), "ISCO2C": isco,
                          "C_D05": rng.choice(["1", "1", "1", "2", "3"], n)})
        cvals = []
        for o in isco:
            p = occ_comp.get(o, 0.5) if isinstance(o, (int, np.integer)) else 0.5
            cvals.append("1" if rng.random() < p else "2")
        d["G_Q04"] = cvals
        for t in PIAAC_ITEMS:
            lev = np.array([occ_level.get((o, t), 3.0) if isinstance(o, (int, np.integer)) else 3.0 for o in isco])
            v = np.clip(np.round(lev + rng.normal(0, 1.2, n)), 1, 5).astype(int).astype(str).astype(object)
            v[rng.random(n) < 0.03] = "N"
            if t.startswith("G_Q05"):
                v[d["G_Q04"].values == "2"] = "V"
            d[t] = v
        d.loc[d["ISCO2C"] == "9996", PIAAC_ITEMS + ["G_Q04"]] = "V"
        d.loc[rng.random(n) < 0.004, "G_Q04"] = "D"
        d.to_csv(os.path.join(out, "piaac", f"prg{c.lower()}p1.csv"), index=False)

    raw = ind.cells_raw(out)  # exposure and computer share by the test's own code
    k = len(raw) % 3  # the paper's sample (822) splits in exact thirds: drop k cells (no 2012 count) to do the same
    mid = raw["exposure_raw"].rank().sub(len(raw) / 2).abs().sort_values().index[:k]
    gone = set(zip(raw.loc[mid, "country"], raw.loc[mid, "isco2"]))
    cells = ind.finish(raw.drop(index=mid))
    allx = ind.cells_raw(out, keep_excluded=True)["exposure_raw"]
    print(f"exposure range, sample cells {cells.exposure_raw.min():.4f} to {cells.exposure_raw.max():.4f}; "
          f"all cells {allx.min():.4f} to {allx.max():.4f}")
    cells["growth"] = 5.0 + cells["country"].map({c: i for i, c in enumerate(ISO)}) * 0.5 \
        + cells["exposure"] * cells["computer_group"].map(SLOPES).astype(float)
    planted = dict(zip(zip(cells.country, cells.isco2), cells.growth))

    # Employment records. Base level per cell; 2019 = 2012 * (1 + growth / 100); cells outside the sample get noise.
    def level(c, o):
        return float(rng.uniform(20, 400))
    eu, cps, enoe = [], [], []
    census_codes = {o: [f"{o}{k:02d}0" for k in range(3)] for o in ISCO2}
    soc_codes = {o: [f"{o // 10 + 10}-{o:02d}{k}0" for k in range(2)] for o in ISCO2}
    sinco = {o: [f"{o}{k}{k}" for k in range(2)] for o in ISCO2}
    for c in ISO:
        for o in ISCO2:
            base = level(c, o)
            g = planted.get((c, o), float(rng.normal(5, 20)))
            for yr, tot in ((2012, base), (2019, base * (1 + g / 100))):
                if yr == 2012 and (c, o) in gone:
                    continue
                for per in ((1, 2, 3, 4) if c != "USA" else range(1, 13)):
                    if c in A2:
                        k = 6
                        w = tot / k * 1000
                        for i in range(k):
                            eu.append((A2[c], yr, per, "1", f"{o:02d}{i % 10}", w))
                        eu.append((A2[c], yr, per, "2", f"{o:02d}0", 5000.0))  # unemployed: must not count
                    elif c == "USA":
                        # employed persons coded 1 or 2 (at work, absent); census codes map to two SOC codes each
                        for code in census_codes[o]:
                            cps.append((yr, per, "1", code, tot / 3 * 1000))
                        cps.append((yr, per, "4", census_codes[o][0], 9999.0))
                    else:
                        for code in sinco[o]:
                            enoe.append((yr, per, "1", code, tot / 2 * 1000))
                        enoe.append((yr, per, "2", sinco[o][0], 7777.0))
    pd.DataFrame(eu, columns=["COUNTRY", "YEAR", "QUARTER", "ILOSTAT", "ISCO3D", "COEFF"]).to_csv(
        os.path.join(out, "employment", "eu_lfs", "eulfs_made_up.csv"), index=False)
    pd.DataFrame(cps, columns=["HRYEAR4", "HRMONTH", "PEMLR", "PTIO1OCD", "PWCMPWGT"]).to_csv(
        os.path.join(out, "employment", "cps", "cps_made_up.csv"), index=False)
    pd.DataFrame(enoe, columns=["YEAR", "QUARTER", "CLASE2", "P3", "FAC"]).to_csv(
        os.path.join(out, "employment", "enoe", "enoe_made_up.csv"), index=False)
    # Crosswalks: census -> two SOC codes; SOC -> ISCO-08 four digits (all in the same two-digit group); SINCO -> ISCO.
    c2s = [(cc, sc) for o in ISCO2 for cc in census_codes[o] for sc in soc_codes[o]]
    s2i = [(sc, f"{o:02d}{k}1") for o in ISCO2 for sc in soc_codes[o] for k in range(2)]
    si2 = [(sc, f"{o:02d}{k}2") for o in ISCO2 for sc in sinco[o] for k in range(3)]
    pd.DataFrame(c2s, columns=["census2010", "soc2010"]).to_csv(os.path.join(out, "employment", "crosswalks", "census2010_soc2010.csv"), index=False)
    pd.DataFrame(s2i, columns=["soc2010", "isco08"]).to_csv(os.path.join(out, "employment", "crosswalks", "soc2010_isco08.csv"), index=False)
    pd.DataFrame(si2, columns=["sinco", "isco08"]).to_csv(os.path.join(out, "employment", "crosswalks", "sinco_isco08.csv"), index=False)
    cells.to_csv(os.path.join(out, "planted_cells.csv"), index=False)
    print(f"made-up inputs in {out}: {len(cells)} sample cells; slopes planted {SLOPES}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 7)

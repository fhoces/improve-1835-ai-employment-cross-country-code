"""One command for the whole chain: python3 code/run_all.py <inputs folder> [<out folder>]

Layout of the inputs folder (see IMPROVEMENT-REPORT.md, section 7):
  frs/mturk_mapping_matrix.dta          public (github.com/AIOE-Data/AIOE, Input/)
  private/eff_progress.csv              applications,score            (FRS 2019 EFF scores; not public)
  private/task_categories.csv           task,category                 (authors' 33 tasks in 12 groups; not public)
  private/ability_task_link.csv         ability,task,link             (authors' manual link; not public)
  piaac/*.csv                           PIAAC files with two-digit ISCO for the 23 countries
  employment/eu_lfs/*.csv               EU-LFS records (application)  or  employment/eurostat/lfsa_egai2d.csv (free stand-in)
  employment/cps/*.csv, employment/enoe/*.csv, employment/crosswalks/*.csv
"""
import glob, json, os, sys
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chain  # noqa: E402


def need(path):
    if not glob.glob(path):
        raise SystemExit(f"STOP: input missing: {path}")
    return sorted(glob.glob(path))


def read_csvs(pattern, cols=None):
    return pd.concat([pd.read_csv(f, dtype=str, usecols=cols) for f in need(pattern)], ignore_index=True)


def main(inp, out, cfg_path=os.path.join(HERE, "settings.json")):
    cfg = json.load(open(cfg_path))
    j = lambda *p: os.path.join(inp, *p)
    matrix = pd.read_stata(need(j("frs", "mturk_mapping_matrix.dta"))[0])
    eff = pd.read_csv(need(j("private", "eff_progress.csv"))[0]) if cfg["eff_source"] == "file" else None
    cats = pd.read_csv(need(j("private", "task_categories.csv"))[0], dtype=str)
    link = pd.read_csv(need(j("private", "ability_task_link.csv"))[0], dtype=str)
    tasks = list(cats["task"])
    pc = cfg["piaac"]
    piaac = read_csvs(j("piaac", "*.csv"), cols=lambda c: c in set(tasks) | {pc["country"], pc["isco2"], pc["weight"], pc["computer"], pc["employed"]})

    progress = chain.ability_progress(matrix, eff, cfg)
    freq = chain.task_frequency(piaac, tasks, cfg)
    expo = chain.exposure(freq, link, cats, progress, cfg)
    comp = chain.computer_share(piaac, cfg)

    parts = []
    srcs = cfg["employment_sources"]
    cw_dir = j("employment", "crosswalks")
    if cfg["eu_lfs_source"] == "eurostat_lfsa_egai2d":
        parts.append(chain.employment_from_eurostat(pd.read_csv(need(j("employment", "eurostat", "lfsa_egai2d.csv"))[0], dtype=str), cfg))
    else:
        parts.append(chain.employment_from_records(read_csvs(j("employment", "eu_lfs", "*.csv")), srcs["eu_lfs"], [], cfg))
    for name in ("cps", "enoe"):
        src = srcs[name]
        cws = [pd.read_csv(need(os.path.join(cw_dir, f))[0], dtype=str) for f in src["crosswalk"]]
        parts.append(chain.employment_from_records(read_csvs(j("employment", name, "*.csv")), src, cws, cfg))
    emp = pd.concat(parts, ignore_index=True)
    gr = chain.growth(emp, cfg)

    s = chain.assemble(expo, comp, gr, cfg)
    res = chain.table2(s, cfg)
    os.makedirs(out, exist_ok=True)
    s.to_csv(os.path.join(out, "cells.csv"), index=False)
    json.dump(res, open(os.path.join(out, "table2.json"), "w"), indent=1)
    lines = [f"{k:7s} coef {v['coef']:.4f}  se {v['se']:.4f}  N {v['n']}  R2 {v['r2']:.3f}" for k, v in res.items() if isinstance(v, dict)]
    lines.append(f"s.d. of exposure, high computer use: {res['sd_exposure_high']:.4f}; times column 4 coef: {res['sd_exposure_high'] * res['high']['coef']:.3f}")
    open(os.path.join(out, "table2.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return res, s


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: python3 code/run_all.py <inputs folder> [<out folder>]")
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "out")

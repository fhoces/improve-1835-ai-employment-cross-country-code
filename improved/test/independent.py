"""A second, separate implementation of the exposure score, computer share and terciles, written from the frozen note
(log/frozen.txt) with the frozen choices fixed here, by matrix algebra instead of loops. Used to plant the growth in the
made-up files and to check the chain. It shares no code with code/chain.py."""
import glob, os
import numpy as np
import pandas as pd

COUNTRIES = {"40": "AUT", "56": "BEL", "203": "CZE", "208": "DNK", "233": "EST", "246": "FIN", "250": "FRA", "276": "DEU",
             "300": "GRC", "348": "HUN", "372": "IRL", "380": "ITA", "440": "LTU", "484": "MEX", "528": "NLD", "578": "NOR",
             "616": "POL", "705": "SVN", "703": "SVK", "724": "ESP", "752": "SWE", "826": "GBR", "840": "USA"}
EXCLUDED = {1, 2, 3, 25, 35, 63, 95}


def progress(inp):
    m = pd.read_stata(os.path.join(inp, "frs", "mturk_mapping_matrix.dta"))
    e = pd.read_csv(os.path.join(inp, "private", "eff_progress.csv"))
    m = m[m["applications"].str.lower() != "instrumental track recognition"]
    sc = m["applications"].map(dict(zip(e["applications"], e["score"]))).values
    ab = [c for c in m.columns if c not in ("application_id", "applications")]
    return pd.Series(sc @ m[ab].values, index=ab)


def cells_raw(inp, keep_excluded=False):
    cats = pd.read_csv(os.path.join(inp, "private", "task_categories.csv"))
    link = pd.read_csv(os.path.join(inp, "private", "ability_task_link.csv"))
    tasks = list(cats["task"])
    p = progress(inp)
    L = link.pivot(index="task", columns="ability", values="link").loc[tasks]
    L = L.loc[:, L.sum() > 0]
    nk = cats["category"].map(cats["category"].value_counts()).values
    W = L.values / nk[:, None]                      # task x ability: link / size of the task's group
    pv = p[L.columns].values
    out = []
    for f in sorted(glob.glob(os.path.join(inp, "piaac", "*.csv"))):
        d = pd.read_csv(f, dtype=str)
        c = COUNTRIES.get(d["CNTRYID"].iloc[0])
        if c is None:
            continue
        o = pd.to_numeric(d["ISCO2C"], errors="coerce")
        d = d[(o >= 1) & (o <= 96)].copy()
        d["o"] = o[(o >= 1) & (o <= 96)].astype(int)
        w = d["SPFWT0"].astype(float)
        X = d[tasks].apply(pd.to_numeric, errors="coerce")
        for t in tasks:
            if t.startswith("G_Q05"):
                X.loc[X[t].isna() & (d["G_Q04"] == "2"), t] = 1.0
        comp = pd.to_numeric(d["G_Q04"], errors="coerce")
        for occ, idx in d.groupby("o").groups.items():
            Xi, wi = X.loc[idx], w.loc[idx]
            f_t = np.array([np.nansum(Xi[t] * wi) / wi[Xi[t].notna()].sum() if Xi[t].notna().any() else np.nan for t in tasks])
            A = f_t @ W
            ci = comp.loc[idx]
            ok = ci.isin([1, 2])
            share = float((wi[ok] * (ci[ok] == 1)).sum() / wi[ok].sum()) if ok.any() else np.nan
            out.append({"country": c, "isco2": occ, "exposure_raw": float(A @ pv / A.sum()), "computer_share": share})
    s = pd.DataFrame(out)
    if keep_excluded:
        return s.dropna()
    return s[~s["isco2"].isin(EXCLUDED)].dropna().sort_values(["country", "isco2"]).reset_index(drop=True)


def finish(s):
    s = s.copy().reset_index(drop=True)
    s["exposure"] = (s["exposure_raw"] - s["exposure_raw"].min()) / (s["exposure_raw"].max() - s["exposure_raw"].min())
    order = s["computer_share"].rank(method="first")
    n = len(s)
    s["computer_group"] = np.where(order <= n / 3, "low", np.where(order <= 2 * n / 3, "medium", "high"))
    return s

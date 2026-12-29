"""Chain of Georgieff and Hyee (OECD WP 265, 2021), Table 2, written from the paper.

Our code, never run on the authors' data. Each step names its place in the paper.
Every open choice is a key of settings.json.
"""
import numpy as np
import pandas as pd

GEO2 = {"AT": "AUT", "BE": "BEL", "CZ": "CZE", "DK": "DNK", "EE": "EST", "FI": "FIN", "FR": "FRA", "DE": "DEU",
        "EL": "GRC", "GR": "GRC", "HU": "HUN", "IE": "IRL", "IT": "ITA", "LT": "LTU", "NL": "NLD", "NO": "NOR",
        "PL": "POL", "SI": "SVN", "SK": "SVK", "ES": "ESP", "SE": "SWE", "UK": "GBR", "GB": "GBR"}
MISSING_CODES = {"V", "D", "R", "N", ".", "", "9995", "9996", "9997", "9998", "9999"}


def _num(s):
    s = s.astype(str).str.strip()
    s = s.where(~s.isin(MISSING_CODES))
    return pd.to_numeric(s, errors="coerce")


# C1. Progress of AI by ability (Figure 3 note): sum over applications of share * EFF score.
def ability_progress(matrix, eff, cfg):
    m = matrix.copy()
    m["applications"] = m["applications"].astype(str).str.strip().str.lower()
    drop = [a.lower() for a in cfg["applications_excluded"]]
    m = m[~m["applications"].isin(drop)]
    if cfg["eff_source"] == "file":
        e = eff.copy()
        e["applications"] = e["applications"].astype(str).str.strip().str.lower()
        m = m.merge(e[["applications", "score"]], on="applications", how="left", validate="1:1")
        if m["score"].isna().any():
            raise SystemExit("STOP: an application of the matrix has no EFF score: "
                             + ", ".join(m.loc[m["score"].isna(), "applications"]))
    else:
        m["score"] = 1.0
    abil = [c for c in m.columns if c not in ("application_id", "applications", "score")]
    p = (m[abil].mul(m["score"], axis=0)).sum(axis=0)
    return pd.Series(p.values, index=pd.Index(abil, name="ability"), name="progress")


# C2. Average frequency of each task by country and two-digit ISCO-08 (note 26, note 54).
def task_frequency(piaac, tasks, cfg):
    pc = cfg["piaac"]
    d = piaac.copy()
    d["country"] = d[pc["country"]].astype(str).str.strip().map(cfg["iso_numeric"])
    d["isco2"] = _num(d[pc["isco2"]])
    d = d[d["country"].notna() & d["isco2"].between(1, 96)]
    if cfg["employed_only"]:
        d = d[_num(d[pc["employed"]]) == 1]
    w = pd.to_numeric(d[pc["weight"]], errors="coerce") if cfg["use_weights"] else pd.Series(1.0, index=d.index)
    comp = _num(d[pc["computer"]])
    out = {}
    for t in tasks:
        x = _num(d[t])
        if cfg["ict_skip_as_never"] and t.startswith(pc["ict_items_prefix"]):
            x = x.where(~(x.isna() & (comp == 2)), 1.0)
        if cfg["answer_scale"] == "zero_4":
            x = x - 1
        out[t] = x
    x = pd.DataFrame(out, index=d.index)
    rows = []
    for (c, o), g in d.groupby(["country", "isco2"]):
        wg = w.loc[g.index]
        r = {"country": c, "isco2": int(o)}
        for t in tasks:
            v = x.loc[g.index, t]
            ok = v.notna() & wg.notna()
            r[t] = np.average(v[ok], weights=wg[ok]) if ok.any() else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


# C6 (first half). Share of workers using a computer at work, by cell (note 50).
def computer_share(piaac, cfg):
    pc = cfg["piaac"]
    d = piaac.copy()
    d["country"] = d[pc["country"]].astype(str).str.strip().map(cfg["iso_numeric"])
    d["isco2"] = _num(d[pc["isco2"]])
    d = d[d["country"].notna() & d["isco2"].between(1, 96)]
    if cfg["employed_only"]:
        d = d[_num(d[pc["employed"]]) == 1]
    comp = _num(d[pc["computer"]])
    d = d[comp.isin([1, 2])]
    w = pd.to_numeric(d[pc["weight"]], errors="coerce") if cfg["use_weights"] else pd.Series(1.0, index=d.index)
    d = d.assign(use=(comp.loc[d.index] == 1).astype(float), w=w)
    g = d.groupby(["country", "isco2"])
    return (g.apply(lambda z: np.average(z["use"], weights=z["w"]), include_groups=False)
            .rename("computer_share").reset_index().astype({"isco2": int}))


# C3 and C4. Ability intensity and exposure by cell (note 26; section 3.1.1).
def exposure(freq, link, categories, progress, cfg):
    cat = categories.set_index("task")["category"]
    n_k = cat.value_counts()
    lk = link[link["link"].astype(int) == 1]
    abilities = sorted(set(lk["ability"]) & set(progress.index))
    missing = sorted(set(lk["ability"]) - set(progress.index))
    if missing:
        raise SystemExit("STOP: abilities of the link not in the FRS matrix: " + ", ".join(missing))
    A = pd.DataFrame(0.0, index=freq.index, columns=abilities)
    for a in abilities:
        for t in lk.loc[lk["ability"] == a, "task"]:
            A[a] += freq[t] / n_k[cat[t]]
    p = progress[abilities]
    num = A.mul(p, axis=1).sum(axis=1)
    e = num / A.sum(axis=1) if cfg["normalise"] else num
    return freq[["country", "isco2"]].assign(exposure_raw=e.values)


# C7. Employment by country, two-digit ISCO-08 and year, from person records (note 35).
def employment_from_records(rec, src, crosswalks, cfg):
    d = rec.copy()
    if src.get("country"):
        c = d[src["country"]].astype(str).str.strip()
        d["country"] = c.map(GEO2).fillna(c)
    else:
        d["country"] = src["country_value"]
    ev = src["employed_value"]
    ev = ev if isinstance(ev, list) else [ev]
    d = d[d[src["employed"]].astype(str).str.strip().isin(ev)]
    d["year"] = pd.to_numeric(d[src["year"]], errors="coerce").astype("Int64")
    d = d[d["year"].isin(cfg["years"])]
    d["w"] = pd.to_numeric(d[src["weight"]], errors="coerce")
    occ = d[src["occ"]].astype(str).str.strip()
    if src.get("occ_digits"):
        d["isco2"] = pd.to_numeric(occ.str[:2], errors="coerce")
        d["share"] = 1.0
    else:
        cur = pd.DataFrame({"row": d.index, "code": occ.values})
        cur["share"] = 1.0
        for cw in crosswalks:
            cw = cw.astype(str)
            cw.columns = ["code", "target"]
            if cfg["crosswalk_split"] == "first":
                cw = cw.drop_duplicates("code")
            n = cw.groupby("code")["target"].transform("size")
            cw = cw.assign(k=1.0 / n)
            cur = cur.merge(cw, on="code", how="inner")
            cur["share"] = cur["share"] * cur["k"]
            cur = cur[["row", "target", "share"]].rename(columns={"target": "code"})
        cur["isco2"] = pd.to_numeric(cur["code"].str.strip().str[:2], errors="coerce")
        d = d.drop(columns=[c for c in ("share",) if c in d]).loc[cur["row"]].assign(
            isco2=cur["isco2"].values, share=cur["share"].values)
    d = d[d["isco2"].between(1, 96)]
    d["wx"] = d["w"] * d["share"]
    per = d.groupby(["country", "isco2", "year", src["period"]])["wx"].sum().reset_index()
    ann = per.groupby(["country", "isco2", "year"])["wx"].mean().rename("employment").reset_index()
    return ann


def employment_from_eurostat(tsv, cfg):
    """lfsa_egai2d in the SDMX-CSV layout (geo, isco08, age, sex, TIME_PERIOD, OBS_VALUE): free stand-in for EU-LFS."""
    d = tsv.copy()
    d = d[d["isco08"].astype(str).str.match(r"^OC\d\d$") & (d["sex"] == "T") & (d["age"] == cfg["eurostat_age"])]
    d["country"] = d["geo"].map(GEO2)
    d["isco2"] = d["isco08"].str[2:].astype(int)
    d["year"] = d["TIME_PERIOD"].astype(int)
    d["employment"] = pd.to_numeric(d["OBS_VALUE"], errors="coerce")
    return d.loc[d["country"].notna(), ["country", "isco2", "year", "employment"]]


def growth(emp, cfg):
    y0, y1 = cfg["years"]
    w = emp.pivot_table(index=["country", "isco2"], columns="year", values="employment").reset_index()
    if cfg["growth"] == "percent":
        w["growth"] = 100 * (w[y1] / w[y0] - 1)
    else:
        w["growth"] = 100 * np.log(w[y1] / w[y0])
    return w[["country", "isco2", "growth"]]


# C5, C6 (second half), C8. Sample, scaling and terciles.
def assemble(expo, comp, gr, cfg):
    allcells = expo.merge(comp, on=["country", "isco2"], how="outer").merge(gr, on=["country", "isco2"], how="outer")
    allcells = allcells[allcells["country"].isin(cfg["countries"])]
    bad = sorted(set(allcells["isco2"].dropna().astype(int)) - set(cfg["isco08_groups"]))
    if bad:
        raise SystemExit("STOP: codes that are not ISCO-08 sub-major groups: " + ", ".join(map(str, bad)))
    s = allcells[~allcells["isco2"].isin(cfg["excluded_isco2"])].dropna(subset=["exposure_raw", "computer_share", "growth"]).copy()
    base = s if cfg["scale_over"] == "sample" else allcells.dropna(subset=["exposure_raw"])
    lo, hi = base["exposure_raw"].min(), base["exposure_raw"].max()
    s["exposure"] = (s["exposure_raw"] - lo) / (hi - lo)
    if cfg["tercile_method"] == "rank":
        r = s["computer_share"].rank(method="first")
        s["computer_group"] = pd.qcut(r, 3, labels=["low", "medium", "high"])
    elif cfg["tercile_method"] == "per_country":
        s["computer_group"] = s.groupby("country")["computer_share"].transform(
            lambda z: pd.qcut(z.rank(method="first"), 3, labels=False)).map({0: "low", 1: "medium", 2: "high"})
    else:
        s["computer_group"] = pd.qcut(s["computer_share"], 3, labels=["low", "medium", "high"])
    return s.reset_index(drop=True)


# C9. Equation (1): OLS with country fixed effects, robust (HC1) standard errors, unweighted.
def regress(s, cfg):
    X = pd.get_dummies(s["country"], dtype=float)
    X.insert(0, "exposure", s["exposure"].values)
    X = X.values
    y = s["growth"].values
    n, k = X.shape
    XtX_inv = np.linalg.pinv(X.T @ X)
    b = XtX_inv @ X.T @ y
    u = y - X @ b
    if cfg["se_type"] == "HC1":
        meat = (X * u[:, None] ** 2).T @ X
        V = XtX_inv @ meat @ XtX_inv * n / (n - k)
    else:
        V = XtX_inv * (u @ u) / (n - k)
    r2 = 1 - (u @ u) / ((y - y.mean()) @ (y - y.mean()))
    return {"coef": float(b[0]), "se": float(np.sqrt(V[0, 0])), "n": int(n), "r2": float(r2)}


def table2(s, cfg):
    out = {"all": regress(s, cfg)}
    for g in ("low", "medium", "high"):
        out[g] = regress(s[s["computer_group"] == g].reset_index(drop=True), cfg)
    out["sd_exposure_high"] = float(s.loc[s["computer_group"] == "high", "exposure"].std())
    return out

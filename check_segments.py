"""Rebuild the four segments and test whether they differ in late payment. Writes outputs/*.csv.

    python check_segments.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import adjusted_rand_score, roc_auc_score, silhouette_score
from sklearn.model_selection import GroupKFold

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)
CREDIT = ["open_month", "end_month", "window", "total_months", "delinquent_months", "sta_rate"]

df = pd.read_csv(ROOT / "data" / "merged_data.csv")
app = [c for c in df.columns if c not in ["id", *CREDIT]]  # what the customer said on the application
profile = pd.factorize(df[app].astype(str).agg("|".join, axis=1))[0]
df["late"] = (df.delinquent_months > 0).astype(int)  # at least one month 30 or more days late

# the notebook's steps: one column per category, scale, principal components, K-means on the first three
X = df.drop(columns=["id", "flag_mobil", "flag_work_phone", "flag_phone", "flag_email", "open_month", "end_month", "total_months", "late"])
Z = pd.get_dummies(X, drop_first=True).astype(float)
Z = (Z - Z.mean()) / Z.std()
w, V = np.linalg.eigh(np.cov(Z.T.to_numpy()))
w, V = w[::-1] / w.sum(), V[:, ::-1]
S = Z.to_numpy() @ V[:, :3]
print(f"accounts {len(df):,}, different applications {profile.max() + 1:,}, accounts that share an application {df.duplicated(app, keep=False).mean():.0%}")
print(f"variation kept: 3 components {w[:3].sum():.1%}, 10 components {w[:10].sum():.1%}, columns {Z.shape[1]}")
print("weight of the repayment fields in the three components (share of 1.0):",
      {c: float((V[Z.columns.get_loc(c), :3] ** 2).max().round(4)) for c in ("delinquent_months", "sta_rate", "window")})

pick = lambda s: np.random.default_rng(s).choice(len(S), int(0.2 * len(S)), replace=False)
base = KMeans(4, n_init=25, random_state=0).fit(S[pick(123)])
df["k"] = base.predict(S)
print(f"silhouette {silhouette_score(S[pick(123)], base.labels_):.3f}, agreement with ten other samples {np.mean([adjusted_rand_score(df.k, KMeans(4, n_init=25, random_state=s).fit(S[pick(s)]).predict(S)) for s in range(10)]):.2f}")
S10 = Z.to_numpy() @ V[:, :10]
print(f"with ten components: agreement {adjusted_rand_score(df.k, KMeans(4, n_init=25, random_state=0).fit_predict(S10)):.2f}")

# name the segments by what they are, not by their number
t = df.assign(pens=df.name_income_type == "Pensioner", higher=df.name_education_type == "Higher education",
              single=df.name_family_status.isin(["Single / not married", "Separated", "Widow"]), age=-df.days_birth / 365, years=np.where(df.days_employed < 0, -df.days_employed / 365, np.nan))
g = t.groupby("k").agg(accounts=("id", "size"), age=("age", "mean"), income_median=("amt_income_total", "median"), children=("cnt_children", "mean"), pensioner=("pens", "mean"),
                       higher_education=("higher", "mean"), living_alone=("single", "mean"), years_employed=("years", "mean"), months_observed=("window", "mean"), late=("late", "mean"))
names = {g.pensioner.idxmax(): "Pensioners", g.living_alone.drop(g.pensioner.idxmax()).idxmax(): "Single or separated, working"}
rest = [k for k in g.index if k not in names]
names[g.loc[rest, "higher_education"].idxmax()] = "Higher education, higher income"
names[[k for k in rest if k not in names][0]] = "Families, secondary education"
g["segment"] = g.index.map(names)

# the same application appears in several accounts, so resample applications instead of accounts
a = df.assign(g=profile).groupby(["g", "k"]).late.agg(["size", "sum"]).reset_index()
rng, boot = np.random.default_rng(1), []
for _ in range(2000):
    r = np.bincount(rng.integers(0, profile.max() + 1, profile.max() + 1), minlength=profile.max() + 1)[a.g]
    q = a.assign(n=a["size"] * r, b=a["sum"] * r).groupby("k")[["n", "b"]].sum()
    boot.append((q.b / q.n).to_numpy())
g["late_low"], g["late_high"] = np.percentile(boot, [2.5, 97.5], axis=0)
g["share"] = g.accounts / len(df)
g = g.sort_values("late", ascending=False)
g.round(4).to_csv(OUT / "segments.csv", index=False)
print("\n", g.round(3).to_string(index=False))
B = np.array(boot)
hi, lo = g.index[0], g.index[-1]
print(f"\nhighest minus lowest late rate: {g.late.iloc[0] - g.late.iloc[-1]:.3f}, 95% range {np.percentile(B[:, hi] - B[:, lo], [2.5, 97.5]).round(3)}")

# can segments, or all application fields, tell who will be late? (same application never in both train and test)
A = pd.get_dummies(df[app], drop_first=True).astype(float)
A = ((A - A.mean()) / A.std().replace(0, np.nan)).fillna(0)
p, pk = np.zeros(len(df)), np.zeros(len(df))
for tr, te in GroupKFold(5).split(A, df.late, profile):
    p[te] = LogisticRegression(C=0.1, max_iter=2000).fit(A.iloc[tr], df.late.iloc[tr]).predict_proba(A.iloc[te])[:, 1]
    pk[te] = df.k.iloc[te].map(df.iloc[tr].groupby("k").late.mean())
auc = pd.DataFrame([("Guessing", 0.5), ("The four segments", roc_auc_score(df.late, pk)), ("All application fields", roc_auc_score(df.late, p)), ("Months observed only", roc_auc_score(df.late, df.window))], columns=["method", "auc"])
auc.round(3).to_csv(OUT / "auc.csv", index=False)
print("\n", auc.round(3).to_string(index=False))
m = df.groupby(pd.cut(df.window, [-1, 6, 12, 24, 36, 60], labels=["0–6", "7–12", "13–24", "25–36", "37–60"]), observed=True).late.agg(["size", "mean"]).reset_index()
m.columns = ["months_observed", "accounts", "late"]
m.round(4).to_csv(OUT / "late_by_months.csv", index=False)
print("\n", m.round(3).to_string(index=False), f"\nall accounts late at least once: {df.late.mean():.3f}")

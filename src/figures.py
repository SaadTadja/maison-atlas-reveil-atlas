# Graphiques du support de soutenance et de la note de décision (mêmes données que le notebook et Power BI)
import json
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "dashboard" / "donnees"
OUT = ROOT / "docs" / "figures"; OUT.mkdir(parents=True, exist_ok=True)
BLEU, VERT, GRIS, ROUGE, ORANGE, ENCRE = "#105B85", "#7FA11A", "#9AA5AD", "#E0643A", "#E8A33D", "#1F2A33"
COUL = {"Offre A": BLEU, "Offre B": VERT, "Témoin": GRIS}
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 12, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#C9D1D8", "axes.labelcolor": ENCRE, "xtick.color": ENCRE, "ytick.color": ENCRE,
                     "savefig.dpi": 200, "savefig.bbox": "tight", "savefig.transparent": False, "figure.facecolor": "white"})
fr = lambda v, d=0: f"{v:,.{d}f}".replace(",", " ").replace(".", ",")

cmd = pd.read_csv(D / "fact_commandes.csv", dtype={"code_promo": str})
cmd["date"] = pd.to_datetime(cmd.date_id.astype(str))
cl = pd.read_csv(D / "dim_client.csv")
tr = pd.read_csv(D / "fact_test_reveil.csv")
eff = pd.read_csv(D / "res_effets.csv")
upl = pd.read_csv(D / "res_uplift_segments.csv")
bil = pd.read_csv(D / "res_bilan.csv").set_index("offre")
proj = pd.read_csv(D / "res_projection.csv")
ct = pd.read_csv(D / "fact_contacts.csv")
chiffres = {}

# 1. CA mensuel
m = cmd[cmd.date <= "2026-10-25"].set_index("date").resample("MS").ca_net.sum() / 1e6
fig, ax = plt.subplots(figsize=(10, 3.6))
cols = [ROUGE if d == pd.Timestamp("2026-09-01") else BLEU for d in m.index]
ax.bar(m.index, m.values, width=22, color=cols)
ax.set_ylabel("CA net (M MAD)")
for d, t in [("2025-11-01", "Black Friday"), ("2026-01-01", "Soldes"), ("2026-03-01", "Ramadan"), ("2026-07-01", "Soldes d'été"), ("2026-09-01", "Campagne")]:
    ax.annotate(t, (pd.Timestamp(d), m.loc[d]), textcoords="offset points", xytext=(0, 5), ha="center", fontsize=10,
                color=ROUGE if t == "Campagne" else ENCRE)
ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%m/%y"))
fig.savefig(OUT / "ca_mensuel.png"); plt.close(fig)

# 2. Segments RFM
seg = cl.segment_rfm.value_counts().sort_values()
fig, ax = plt.subplots(figsize=(6.2, 3.6))
c = [ROUGE if "Endormis" in s else (GRIS if s == "Jamais acheté" else BLEU) for s in seg.index]
ax.barh(seg.index, seg.values, color=c)
for i, v in enumerate(seg.values): ax.text(v + 60, i, fr(v), va="center", fontsize=10)
ax.set_xticks([]); ax.spines["bottom"].set_visible(False)
fig.savefig(OUT / "rfm.png"); plt.close(fig)

# 3. Endormis : ancienneté et segments k-means
camp = cl[cl.segment_endormi.notna()]
fig, axes = plt.subplots(1, 2, figsize=(10, 3.4))
t = camp.tranche_recence.value_counts().sort_index()
axes[0].bar(t.index, t.values, color=[ORANGE, ROUGE, "#9E3B1E"])
for i, v in enumerate(t.values): axes[0].text(i, v + 30, fr(v), ha="center", fontsize=11)
axes[0].set_title("Ancienneté du dernier achat", fontsize=12); axes[0].set_yticks([])
k = camp.segment_endormi.value_counts().sort_values()
axes[1].barh(k.index, k.values, color=ROUGE)
for i, v in enumerate(k.values): axes[1].text(v + 20, i, fr(v), va="center", fontsize=10)
axes[1].set_title("Segments k-means", fontsize=12); axes[1].set_xticks([])
plt.tight_layout(); fig.savefig(OUT / "endormis.png"); plt.close(fig)

# 4. Entonnoir
c1 = ct[ct.campagne_id == "C1"]
ach = tr.set_index("client_id").achat_30j
rows = {}
for o, g in [("C1-A", "Offre A"), ("C1-B", "Offre B")]:
    d = c1[c1.offre_id == o]
    rows[g] = [len(d), d.delivre.sum(), d[d.canal_contact == "Email"].ouvert.sum(), d.clique.sum(), ach.reindex(d.client_id).sum()]
etapes = ["Envoyés", "Délivrés", "Ouverts (email)", "Cliqués", "Acheteurs 30 j"]
fig, ax = plt.subplots(figsize=(6.4, 3.4))
y = np.arange(len(etapes))
for j, g in enumerate(["Offre A", "Offre B"]):
    v = np.array(rows[g], dtype=float)
    ax.barh(y + (j - .5) * .38, v, height=.36, color=COUL[g], label=g)
    for i, x in enumerate(v): ax.text(x + 25, i + (j - .5) * .38, fr(x), va="center", fontsize=9)
ax.set_yticks(y); ax.set_yticklabels(etapes); ax.invert_yaxis(); ax.set_xticks([]); ax.legend(frameon=False, loc="lower right")
fig.savefig(OUT / "entonnoir.png"); plt.close(fig)

# 5. Résultats par groupe
g = tr.groupby("groupe_test").agg(taux=("achat_30j", "mean"), marge=("marge_nette", "mean"), desabo=("desabonne", "mean")).reindex(["Offre A", "Offre B", "Témoin"])
chiffres["taux"] = g.taux.to_dict(); chiffres["marge"] = g.marge.to_dict()
fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
for ax, (cname, t_, f) in zip(axes, [("taux", "Taux de réachat à 30 j", lambda v: fr(v * 100, 1) + " %"),
                                      ("marge", "Marge nette par client ciblé (MAD)", lambda v: fr(v, 1))]):
    ax.bar(g.index, g[cname], color=[COUL[i] for i in g.index], width=.6)
    for i, v in enumerate(g[cname]): ax.text(i, v, f(v), ha="center", va="bottom", fontsize=13, fontweight="bold")
    ax.set_title(t_, fontsize=12); ax.set_yticks([]); ax.spines["left"].set_visible(False)
plt.tight_layout(); fig.savefig(OUT / "resultats.png"); plt.close(fig)

# 6. Forest plot : écart vs témoin, fourchette à 95 %
fig, axes = plt.subplots(1, 2, figsize=(11, 3.2))
for ax, ind, unite in [(axes[0], "Taux de réachat 30 j (pts)", "points de réachat vs témoin"), (axes[1], "Marge nette par client (MAD)", "MAD par client ciblé")]:
    e = eff[eff.indicateur == ind].iloc[::-1].reset_index(drop=True)
    for i, x in e.iterrows():
        c = BLEU if x.comparaison == "Offre A vs Témoin" else VERT if x.comparaison == "Offre B vs Témoin" else ORANGE
        ax.plot([x.ic_bas, x.ic_haut], [i, i], color=c, lw=4, solid_capstyle="round"); ax.plot(x.ecart, i, "o", color=c, ms=10)
        ax.text(x.ic_haut + (0.3 if "pts" in ind else 1.2), i, (f"{x.ecart:+.1f}  " + ("p<0.001" if x.p_value < .001 else f"p={x.p_value:.3f}")).replace(".", ","), va="center", fontsize=10)
    ax.axvline(0, color=ENCRE, lw=1); ax.set_yticks(range(len(e))); ax.set_yticklabels(e.comparaison); ax.set_xlabel(unite)
    ax.set_xlim(e.ic_bas.min() - 2, e.ic_haut.max() + (5 if "pts" in ind else 22))
plt.tight_layout(); fig.savefig(OUT / "forest.png"); plt.close(fig)

# 7. Uplift par ancienneté (réachat et marge)
u = upl[upl.dimension == "tranche_recence"]
fig, axes = plt.subplots(1, 2, figsize=(11, 3.4))
for ax, (col, t_) in zip(axes, [("uplift_pts", "Uplift du réachat (points vs témoin)"), ("delta_marge", "Δ marge nette par client (MAD vs témoin)")]):
    segs = list(dict.fromkeys(u.segment)); x = np.arange(len(segs))
    for j, o in enumerate(["Offre A", "Offre B"]):
        v = u[u.offre == o].set_index("segment").reindex(segs)[col]
        ax.bar(x + (j - .5) * .38, v, width=.36, color=COUL[o], label=o)
        for i, val in enumerate(v): ax.text(i + (j - .5) * .38, val, f"{val:+.0f}", ha="center", va="bottom" if val >= 0 else "top", fontsize=10)
    ax.axhline(0, color=ENCRE, lw=1); ax.set_xticks(x); ax.set_xticklabels(segs); ax.set_title(t_, fontsize=12); ax.set_yticks([])
    ax.spines["left"].set_visible(False)
axes[0].legend(frameon=False)
plt.tight_layout(); fig.savefig(OUT / "uplift_recence.png"); plt.close(fig)

# 8. Bilan économique : marge incrémentale, coûts, gain net
fig, ax = plt.subplots(figsize=(7.2, 3.3))
lab = ["Marge incrémentale", "Messages + création", "Gain net"]
x = np.arange(3)
for j, o in enumerate(["Offre A", "Offre B"]):
    b = bil.loc[o]; v = [b.marge_incrementale_avant_couts, -(b.cout_messages + b.creation), b.gain_net]
    ax.bar(x + (j - .5) * .38, v, width=.36, color=COUL[o], label=o)
    for i, val in enumerate(v): ax.text(i + (j - .5) * .38, val, fr(val), ha="center", va="bottom" if val >= 0 else "top", fontsize=10)
ax.axhline(0, color=ENCRE, lw=1); ax.set_xticks(x); ax.set_xticklabels(lab); ax.set_yticks([]); ax.spines["left"].set_visible(False)
ax.legend(frameon=False); ax.set_title("MAD", fontsize=10, loc="left")
fig.savefig(OUT / "bilan.png"); plt.close(fig)

chiffres["bilan"] = bil.to_dict(orient="index"); chiffres["projection"] = proj.to_dict(orient="records")
(OUT / "chiffres.json").write_text(json.dumps(chiffres, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
print("figures ok :", sorted(p.name for p in OUT.glob("*.png")))

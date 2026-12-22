# Génère G3_notebook.ipynb (exécuté ensuite par nbclient)
import nbformat as nbf
from pathlib import Path

cells = []
def md(s): cells.append(nbf.v4.new_markdown_cell(s.strip("\n")))
def code(s): cells.append(nbf.v4.new_code_cell(s.strip("\n")))

md(r"""
# Maison Atlas : la campagne « Réveil Atlas » a-t-elle marché ?
**ESITH · Analyse de la performance · Projet de groupe · Groupe 3 · Objectif A**

ADDIHAMID Ikram · AIT BENDRA Asma · EL MAQHOR Salma · TADJAOUI Saad

**La question du comité.** Le 8 septembre 2026, Maison Atlas a contacté ses clients endormis (aucun achat depuis 120 jours ou plus), tirés au sort en trois groupes :

| Groupe | Part | Ce qu'il reçoit |
|---|---|---|
| Offre A | 40 % | 20 % de remise sur toute la commande (code `REVEIL20`) |
| Offre B | 40 % | livraison offerte sans minimum + sélection personnalisée (code `LIVRAISON0`) |
| Témoin | 20 % | rien |

Trois réponses attendues : **est-ce que ça a marché ? est-ce que ça rapporte ? que fait-on maintenant, et pour qui ?**

**Plan** (une étape = une séance du cours)
1. Préparer les données
2. Poser le cadre de mesure (séance 1)
3. Comprendre les clients : RFM et segmentation (séance 2)
4. Mesurer l'effet de la campagne : le test A/B (séance 3)
5. Trouver pour qui ça marche (ciblage, uplift)
6. Décider : bilan économique et verdict
7. Export des tables pour le tableau de bord Power BI
""")

code(r"""
import warnings; warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest, confint_proportions_2indep
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

pd.set_option("display.max_columns", 40); pd.set_option("display.width", 200)
pd.set_option("display.float_format", lambda v: f"{v:,.2f}".replace(",", " "))
plt.rcParams.update({"figure.figsize": (9, 4), "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": .25})
BLEU, VERT, GRIS, ROUGE, ORANGE = "#105B85", "#7FA11A", "#9AA5AD", "#E0643A", "#E8A33D"
COUL = {"Offre A": BLEU, "Offre B": VERT, "Témoin": GRIS}

# Dossier des données : on cherche les CSV à côté du notebook ou dans le dossier du projet
for d in [Path("../data/raw"), Path("data/raw"), Path("csv"), Path("../Projet_Maison_Atlas/Projet_Maison_Atlas_Etudiants/csv")]:
    if (d / "fact_commandes.csv").exists():
        DATA = d; break
print("Données lues dans :", DATA.as_posix())

REF = pd.Timestamp("2026-09-07")          # date de référence (calcul de la cible)
LANCEMENT = pd.Timestamp("2026-09-08")
FIN_FENETRE = pd.Timestamp("2026-10-07")  # fenêtre de mesure : 30 jours
EXTRACTION = pd.Timestamp("2026-10-25")
""")

# ---------------------------------------------------------------- 1
md(r"""
---
## 1. Préparer les données
### 1.1 Charger les 10 tables et vérifier les clés primaires
""")
code(r"""
tables = {
    "dim_client": "client_id", "dim_produit": "produit_id", "dim_magasin": "magasin_id", "dim_date": "date_id",
    "dim_campagne": "campagne_id", "dim_offre": "offre_id", "fact_commandes": "commande_id",
    "fact_lignes_commande": "ligne_id", "fact_retours": "retour_id", "fact_contacts": "contact_id",
}
brut = {n: pd.read_csv(DATA / f"{n}.csv", dtype={"code_promo": str}) for n in tables}

controle = pd.DataFrame([{
    "table": n, "lignes": len(d), "colonnes": d.shape[1],
    "clé primaire": pk, "clé unique ?": d[pk].is_unique, "clés en double": int(d[pk].duplicated().sum()),
    "lignes 100 % identiques": int(d.duplicated().sum()), "valeurs manquantes": int(d.isna().sum().sum()),
} for n, (d, pk) in ((n, (brut[n], pk)) for n, pk in tables.items())])
controle
""")
md(r"""
**Conclusion.** Trois tables ont une clé primaire **non unique** : `dim_client` (14), `fact_commandes` (45) et `fact_lignes_commande` (260). Dans les trois cas ce sont des lignes copiées à l'identique : de vrais doublons, à retirer avant tout calcul. Les valeurs manquantes sont à examiner une par une : certaines sont normales (`code_promo` vide = pas de code), d'autres non (`age`).
""")

md("### 1.2 Chercher les défauts, table par table")
code(r"""
cl, co, li = brut["dim_client"].copy(), brut["fact_commandes"].copy(), brut["fact_lignes_commande"].copy()
re, ct, pr = brut["fact_retours"].copy(), brut["fact_contacts"].copy(), brut["dim_produit"].copy()

# Âges impossibles
print("Âges hors de [16 ; 100] :", cl.loc[(cl.age < 16) | (cl.age > 100), "age"].value_counts().to_dict())
print("Âges manquants :", cl.age.isna().sum())

# Saisies incohérentes de la ville
print("\nOrthographes de ville suspectes :")
print(cl.ville.value_counts().loc[lambda s: s.index.str.strip().str.lower().isin(
    ["casablanca", "casa", "marrakech", "marrakesh", "rabat", "tanger", "tangier", "fès", "fes"])])
""")
code(r"""
# Commandes de test : client 0 (inexistant), code TEST, articles à 1 MAD
test = co[(co.client_id == 0) | (co.code_promo == "TEST")]
print("Commandes de test :", len(test), "| clients :", test.client_id.unique(), "| codes :", test.code_promo.unique())
print("Lignes de ces commandes :", li.commande_id.isin(test.commande_id).sum(),
      "| prix unitaire :", li.loc[li.commande_id.isin(test.commande_id), "prix_unitaire_mad"].unique())
print("Client 0 présent dans dim_client ?", (cl.client_id == 0).any())

# Contrôles de cohérence des montants
print("\nbrut ≠ quantité × prix :", (abs(li.montant_brut_mad - li.quantite * li.prix_unitaire_mad) > .01).sum(),
      "| net ≠ brut − remise :", (abs(li.montant_net_mad - (li.montant_brut_mad - li.remise_mad)) > .01).sum(),
      "| montants négatifs :", (li.montant_net_mad < 0).sum())
r = re.merge(li.drop_duplicates(), on="ligne_id", suffixes=("", "_l"))
print("Retours > quantité achetée :", (r.quantite_retournee > r.quantite).sum(),
      "| remboursement > montant payé :", (r.montant_rembourse_mad > r.montant_net_mad + .01).sum())
print("Retours dont la ligne n'existe pas :", (~re.ligne_id.isin(li.ligne_id)).sum())
""")
code(r"""
# Délai entre commande et retour : les commandes récentes n'ont pas encore tous leurs retours
r = re.merge(co.drop_duplicates()[["commande_id", "date_id"]], on="commande_id", suffixes=("_retour", "_cmd"))
delai = (pd.to_datetime(r.date_id_retour.astype(str)) - pd.to_datetime(r.date_id_cmd.astype(str))).dt.days
print("Délai commande → retour (jours) :", delai.describe()[["min", "50%", "max"]].to_dict())
print("→ une commande passée après le", (EXTRACTION - pd.Timedelta(days=int(delai.max()))).date(),
      "n'a pas encore tous ses retours (extraction le 25/10/2026).")
""")
md(r"""
**Conclusion.** En plus des doublons, on trouve :
- **20 commandes de test** (client 0, qui n'existe pas dans `dim_client`, code `TEST`, articles à 1 MAD) ;
- **9 âges impossibles** (0, 117, 150 ans) et 381 âges non renseignés ;
- **une vingtaine d'orthographes** différentes pour la même ville (« Casa », « casablanca », « Marrakesh »…).

Les montants sont cohérents (brut, remise, net) et aucun retour ne dépasse ce qui a été acheté. Les retours arrivent jusqu'à **24 jours** après la commande : les commandes passées après le 1er octobre n'ont pas encore tous leurs retours. On en tient compte dans le bilan (§ 6).
""")

md("### 1.3 Nettoyer : le tableau des défauts")
code(r"""
journal = []
def note(defaut, table, n, action): journal.append({"Défaut trouvé": defaut, "Table": table, "Lignes": n, "Ce qu'on a fait": action})

n = cl.duplicated().sum(); cl = cl.drop_duplicates(); note("Clients en double (copie exacte)", "dim_client", n, "Supprimés")
n = co.duplicated().sum(); co = co.drop_duplicates(); note("Commandes en double (copie exacte)", "fact_commandes", n, "Supprimées")
n = li.duplicated().sum(); li = li.drop_duplicates(); note("Lignes de commande en double (copie exacte)", "fact_lignes_commande", n, "Supprimées")

ids_test = co.loc[(co.client_id == 0) | (co.code_promo == "TEST"), "commande_id"]
note("Commandes de test (client 0, code TEST, prix 1 MAD)", "fact_commandes", len(ids_test), "Supprimées (ce ne sont pas de vrais clients)")
note("Lignes des commandes de test", "fact_lignes_commande", int(li.commande_id.isin(ids_test).sum()), "Supprimées")
co = co[~co.commande_id.isin(ids_test)]; li = li[~li.commande_id.isin(ids_test)]

imp = (cl.age < 16) | (cl.age > 100)
note("Âge impossible (0, 117, 150 ans)", "dim_client", int(imp.sum()), "Mis à vide (inconnu), pas inventé")
cl.loc[imp, "age"] = np.nan
note("Âge non renseigné", "dim_client", int(cl.age.isna().sum()) - int(imp.sum()), "Gardé vide ; médiane seulement pour le k-means")

villes = {"casablanca": "Casablanca", "casa": "Casablanca", "marrakesh": "Marrakech", "marrakech": "Marrakech",
          "rabat": "Rabat", "tanger": "Tanger", "tangier": "Tanger", "fès": "Fès", "fes": "Fès"}
avant = cl.ville.copy()
cl["ville"] = cl.ville.str.strip().apply(lambda v: villes.get(v.lower(), v))
note("Ville saisie de plusieurs façons (Casa, CASABLANCA, Fes…)", "dim_client", int((avant != cl.ville).sum()), "Harmonisée (27 → 15 villes)")

note("Code promo vide", "fact_commandes", int(co.code_promo.isna().sum()), "Normal : commande sans code")
note("« ouvert » vide (SMS ou témoin : non mesurable)", "fact_contacts", int(ct.ouvert.isna().sum()), "Normal : laissé vide, pas compté comme 0")
note("Retours encore incomplets (commandes après le 01/10/2026)", "fact_retours", "-", "Signalé ; marge corrigée au § 6")

journal = pd.DataFrame(journal)
print("Villes distinctes après nettoyage :", cl.ville.nunique())
journal
""")
code(r"""
apres = pd.DataFrame({"avant": [len(brut[n]) for n in ["dim_client", "fact_commandes", "fact_lignes_commande"]],
                      "après": [len(cl), len(co), len(li)]}, index=["dim_client", "fact_commandes", "fact_lignes_commande"])
apres["retirées"] = apres["avant"] - apres["après"]
assert cl.client_id.is_unique and co.commande_id.is_unique and li.ligne_id.is_unique
assert co.client_id.isin(cl.client_id).all() and li.commande_id.isin(co.commande_id).all()
apres
""")
md(r"""
**Conclusion.** Après nettoyage, toutes les clés primaires sont uniques et toutes les clés étrangères retrouvent leur dimension. On a retiré 79 commandes (45 doublons et 20 tests, plus les 14 doublons clients) et 280 lignes. Ces volumes sont faibles mais pas sans effet : les 20 commandes de test sont sur le site web, et une partie des doublons tombe pendant la campagne.

*Ce qu'on n'a pas retiré :* 6 paires de commandes passées le même jour par le même client, au même endroit. Elles ont des **produits différents** : ce sont deux vraies commandes, pas des doublons.
""")

md("### 1.4 La table « commandes enrichies »")
code(r"""
li = li.merge(pr[["produit_id", "cout_unitaire_mad", "categorie"]], on="produit_id", how="left")
li["cout_produits"] = li.quantite * li.cout_unitaire_mad
re = re.merge(li[["ligne_id", "cout_unitaire_mad"]], on="ligne_id", how="left")
re["cout_recupere"] = re.quantite_retournee * re.cout_unitaire_mad   # le produit retourné revient en stock

par_cmd = li.groupby("commande_id").agg(ca_net=("montant_net_mad", "sum"), ca_brut=("montant_brut_mad", "sum"),
                                        remise=("remise_mad", "sum"), cout_produits=("cout_produits", "sum"),
                                        nb_articles=("quantite", "sum"))
ret_cmd = re.groupby("commande_id").agg(montant_retourne=("montant_rembourse_mad", "sum"), cout_recupere=("cout_recupere", "sum"))

cmd = (co.merge(par_cmd, on="commande_id", how="left").merge(ret_cmd, on="commande_id", how="left"))
cmd[["montant_retourne", "cout_recupere"]] = cmd[["montant_retourne", "cout_recupere"]].fillna(0)
cmd["date"] = pd.to_datetime(cmd.date_id.astype(str), format="%Y%m%d")
# Marge d'une commande (définition du PDF « Modèle de données »)
cmd["marge"] = cmd.ca_net - cmd.cout_produits + cmd.frais_livraison_factures_mad - cmd.cout_livraison_mad
# Marge après retours : on rembourse le client, on récupère le produit
cmd["marge_apres_retours"] = cmd.marge - cmd.montant_retourne + cmd.cout_recupere
print(cmd.shape)
cmd[["commande_id", "date", "client_id", "canal_vente", "code_promo", "nb_articles", "ca_net", "cout_produits", "marge", "montant_retourne", "marge_apres_retours"]].head()
""")
md(r"""
**Conclusion.** Chaque commande porte maintenant son CA net (après remises), son coût, sa marge, son nombre d'articles et le montant retourné. On garde deux marges :
- la **marge** du PDF ;
- la **marge après retours**, qui retire le montant remboursé et rajoute le coût du produit revenu en stock.

C'est la seconde qui compte pour le bilan : une vente retournée ne rapporte rien.
""")

# ---------------------------------------------------------------- 2
md(r"""
---
## 2. Poser le cadre de mesure (séance 1)

### 2.1 L'hypothèse
> **Si** on envoie aux clients endormis (sans achat depuis 120 jours ou plus) une offre de retour (A : 20 % de remise, ou B : livraison offerte + sélection personnalisée), **alors** la part de ceux qui rachètent dans les 30 jours dépasse d'au moins 4 points celle du groupe témoin (le niveau naturel, sans message), **parce que** l'offre leur rappelle la marque et leur donne une raison concrète de revenir, et ce **sans détruire la marge** ni faire fuir les abonnés.

### 2.2 L'arbre d'indicateurs
```
                         CA net (12 mois)
          ┌──────────────────┼──────────────────┐
   Clients actifs     ×   Fréquence      ×   Panier moyen
          │             (commandes /client)   (CA / commande)
   ┌──────┴───────┐
 nouveaux     clients réactivés  ◄── NOTRE OBJECTIF : « Réveil Atlas »
 clients      (endormis qui        agit sur ce levier
              rachètent)
               ├─ taux de réachat à 30 j   (métrique primaire)
               ├─ marge par client         (garde-fou 1)
               └─ désabonnements           (garde-fou 2)
```
La campagne n'agit ni sur le recrutement ni (directement) sur le panier : elle cherche à **remettre dans les clients actifs** des clients qui en sont sortis.

### 2.3 La métrique primaire et les garde-fous

| | Indicateur | Population | Période | Calcul |
|---|---|---|---|---|
| **Primaire** | **Taux de réachat à 30 jours** | les 5 060 clients tirés au sort, chacun dans son groupe d'origine, **qu'il ait ouvert ou non** (intention de traiter) | 08/09 → 07/10/2026 | clients avec ≥ 1 commande valide ÷ clients du groupe |
| Garde-fou 1 | **Marge nette par client ciblé** | idem | idem | (marge après retours des commandes − coût du message) ÷ clients du groupe |
| Garde-fou 2 | **Taux de désabonnement** | clients contactés | message du 08/09 | désabonnés ÷ contactés (témoin = 0 par construction) |
| Suivi | Taux de retour | commandes de la fenêtre | idem | montant remboursé ÷ CA net |

**Pourquoi l'intention de traiter ?** Comparer les seuls clients qui ont ouvert le message au témoin serait un biais de sélection : ceux qui ouvrent sont déjà les plus attachés à la marque (piège n° 1 de la liste des consignes).
""")

md("### 2.4 Les indicateurs de base : 12 mois avant le 07/09/2026")
code(r"""
h12 = cmd[(cmd.date > REF - pd.Timedelta(days=365)) & (cmd.date <= REF)]
base = pd.Series({
    "CA net (MAD)": h12.ca_net.sum(),
    "Commandes": len(h12),
    "Clients actifs (≥ 1 commande)": h12.client_id.nunique(),
    "Fréquence (commandes / client actif)": len(h12) / h12.client_id.nunique(),
    "Panier moyen (MAD)": h12.ca_net.mean(),
    "Articles par commande": h12.nb_articles.mean(),
    "Marge (MAD)": h12.marge.sum(),
    "Taux de marge": h12.marge.sum() / h12.ca_net.sum(),
    "Taux de retour (montant)": h12.montant_retourne.sum() / h12.ca_net.sum(),
})
print("Contrôle de l'arbre : clients × fréquence × panier =",
      f"{base['Clients actifs (≥ 1 commande)'] * base['Fréquence (commandes / client actif)'] * base['Panier moyen (MAD)']:,.0f} MAD")
base.to_frame("12 mois au 07/09/2026")
""")
code(r"""
mens = cmd[cmd.date <= EXTRACTION].set_index("date").resample("MS").agg({"ca_net": "sum", "client_id": "nunique"})
fig, ax = plt.subplots(figsize=(10, 3.6))
ax.bar(mens.index, mens.ca_net / 1e6, width=20, color=BLEU)
ax.set_title("CA net mensuel (millions de MAD) : forte saisonnalité"); ax.set_ylabel("M MAD")
for d, t in [("2025-11-01", "Black Friday"), ("2026-01-01", "Soldes"), ("2026-03-01", "Ramadan / Aïd"), ("2026-07-01", "Soldes d'été")]:
    ax.annotate(t, (pd.Timestamp(d), mens.ca_net.loc[d] / 1e6), textcoords="offset points", xytext=(0, 4), ha="center", fontsize=8)
ax.axvline(LANCEMENT, color=ROUGE, ls="--"); ax.text(LANCEMENT, ax.get_ylim()[1] * .9, " campagne", color=ROUGE)
plt.show()
""")

code(r"""
# Combien de clients sont endormis au 07/09/2026 ?
derniere = cmd[cmd.date <= REF].groupby("client_id").date.max()
recence_all = (REF - cl.client_id.map(derniere)).dt.days
etat = pd.cut(recence_all, [-1, 119, 10_000], labels=["Actif (< 120 j)", "Endormi (≥ 120 j)"]).cat.add_categories("Jamais acheté").fillna("Jamais acheté")
clients_achat = (etat != "Jamais acheté").sum()
print(etat.value_counts().to_string())
print(f"\n→ Endormis : {(etat == 'Endormi (≥ 120 j)').sum() / len(cl):.0%} de tous les clients inscrits, {(etat == 'Endormi (≥ 120 j)').sum() / clients_achat:.0%} des clients qui ont déjà acheté.")
""")
md(r"""
**Conclusion.** Sur les 12 mois précédant la campagne, Maison Atlas fait environ **80 M MAD** de CA net avec 17 200 clients actifs, 5,8 commandes par client et un panier de 807 MAD. Septembre est un mois calme, sans temps fort commercial : un avant/après aurait été trompeur (saisonnalité). C'est pour ça qu'il faut le témoin. Au 07/09, **5 664 clients sont endormis** : 28 % des inscrits (le « 1 client sur 4 » de l'énoncé), soit un tiers des clients qui ont déjà acheté. En plus, 2 692 inscrits n'ont jamais acheté : ils ne sont pas dans la cible de la campagne.
""")

md("### 2.5 L'entonnoir de la campagne")
code(r"""
c1 = ct[ct.campagne_id == "C1"].copy()
c1["groupe_test"] = c1.offre_id.map({"C1-A": "Offre A", "C1-B": "Offre B", "C1-T": "Témoin"})
fen = cmd[(cmd.date >= LANCEMENT) & (cmd.date <= FIN_FENETRE)]
acheteurs = set(fen.client_id)
code_util = {"Offre A": set(fen.loc[fen.code_promo == "REVEIL20", "client_id"]), "Offre B": set(fen.loc[fen.code_promo == "LIVRAISON0", "client_id"])}

rows = []
for g in ["Offre A", "Offre B"]:
    d = c1[c1.groupe_test == g]
    em = d[d.canal_contact == "Email"]
    rows.append({"groupe": g, "1. Envoyés": len(d), "2. Délivrés": d.delivre.sum(), "3. Ouverts (email)": em.ouvert.sum(),
                 "4. Cliqués": d.clique.sum(), "5. Acheteurs (30 j)": d.client_id.isin(acheteurs).sum(),
                 "dont avec le code": d.client_id.isin(code_util[g]).sum()})
ent = pd.DataFrame(rows).set_index("groupe").T
ent
""")
code(r"""
fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), sharey=True)
for ax, g in zip(axes, ["Offre A", "Offre B"]):
    v = ent[g].iloc[:5]
    ax.barh(v.index[::-1], v.values[::-1], color=COUL[g])
    for i, (k, x) in enumerate(zip(v.index[::-1], v.values[::-1])):
        ax.text(x + 20, i, f"{x:,}".replace(",", " ") + f"  ({x / v.iloc[0]:.0%})", va="center", fontsize=9)
    ax.set_title(g); ax.set_xlim(0, 2600)
plt.suptitle("Entonnoir de la campagne Réveil Atlas"); plt.tight_layout(); plt.show()

tx = ent.iloc[:5].div(ent.iloc[:5].shift(1)).iloc[1:]
tx.index = ["délivré / envoyé", "ouvert / délivré", "cliqué / délivré", "acheteur / délivré"]
tx.loc["ouvert / délivré"] = [ent.loc["3. Ouverts (email)", g] / c1[(c1.groupe_test == g) & (c1.canal_contact == "Email")].delivre.sum() for g in ["Offre A", "Offre B"]]
tx.loc["cliqué / délivré"] = ent.loc["4. Cliqués"] / ent.loc["2. Délivrés"]
tx.loc["acheteur / délivré"] = ent.loc["5. Acheteurs (30 j)"] / ent.loc["2. Délivrés"]
(tx.astype(float) * 100).round(1).rename(lambda s: s + " (%)")
""")
md(r"""
**Conclusion.** Les deux messages arrivent aussi bien (94 % délivrés). L'offre A est plus ouverte (35 % contre 30 % des emails délivrés) et plus cliquée (14 % contre 11 %) : « 20 % de remise » accroche plus que « livraison offerte ». **Attention, l'entonnoir ne mesure pas l'effet** : une partie des acheteurs serait revenue sans aucun message. C'est le témoin qui nous dira combien (§ 4).
""")

# ---------------------------------------------------------------- 3
md(r"""
---
## 3. Comprendre les clients (séance 2)
### 3.1 RFM au 07/09/2026
On calcule, pour chaque client qui a déjà acheté, sa **R**écence (jours depuis le dernier achat), sa **F**réquence (nombre de commandes) et son **M**ontant (CA net), à partir des commandes jusqu'au 07/09/2026 inclus. On les note de 1 à 4 par quartile (4 = le meilleur).
""")
code(r"""
hist = cmd[cmd.date <= REF]
g = hist.groupby("client_id")
rfm = pd.DataFrame({"recence": (REF - g.date.max()).dt.days, "frequence": g.size(), "montant": g.ca_net.sum(),
                    "panier_moyen": g.ca_net.mean(), "articles_moy": g.nb_articles.mean()})
# Catégorie favorite (là où le client a le plus dépensé) et canal le plus utilisé
cat_fav = (li.merge(hist[["commande_id", "client_id"]], on="commande_id").groupby(["client_id", "categorie"]).montant_net_mad.sum()
             .reset_index().sort_values("montant_net_mad").drop_duplicates("client_id", keep="last").set_index("client_id").categorie)
rfm["categorie_favorite"] = cat_fav
rfm["part_en_ligne"] = g.apply(lambda d: (d.canal_vente != "Magasin").mean())

rfm["R"] = pd.qcut(rfm.recence.rank(method="first"), 4, labels=[4, 3, 2, 1]).astype(int)
rfm["F"] = pd.qcut(rfm.frequence.rank(method="first"), 4, labels=[1, 2, 3, 4]).astype(int)
rfm["M"] = pd.qcut(rfm.montant.rank(method="first"), 4, labels=[1, 2, 3, 4]).astype(int)

def segment_rfm(x):
    if x.recence >= 120: return "Endormis à forte valeur" if x.M >= 3 else "Endormis à faible valeur"
    if x.R >= 3 and x.F >= 3 and x.M >= 3: return "Champions"
    if x.F >= 3: return "Fidèles"
    if x.R >= 3: return "Nouveaux / occasionnels"
    return "À risque"
rfm["segment_rfm"] = rfm.apply(segment_rfm, axis=1)

portrait = rfm.groupby("segment_rfm").agg(clients=("recence", "size"), recence_moy=("recence", "mean"), commandes_moy=("frequence", "mean"),
                                          montant_moy=("montant", "mean"), panier_moy=("panier_moyen", "mean"))
portrait["part"] = portrait.clients / portrait.clients.sum()
portrait.sort_values("montant_moy", ascending=False)
""")
md(r"""
**Conclusion.** Les règles RFM découpent la base en six segments lisibles. Deux d'entre eux forment la cible de la campagne : les **endormis à forte valeur**, qui ont beaucoup acheté avant de disparaître, et les **endormis à faible valeur**. Les Champions (31 % des acheteurs, 11 commandes en moyenne) pèsent l'essentiel du CA. Un tiers des acheteurs est endormi, dont 1 516 « à forte valeur » (près de 6 000 MAD dépensés en moyenne). Nous avons ajouté une règle métier aux scores du cours : à 120 jours sans achat, un client est endormi quelle que soit sa note R. C'est la définition de la campagne.
""")

md(r"""
### 3.2 Segmentation des endormis par k-means
Les règles RFM ne voient que trois chiffres. Pour la population de la campagne (les 5 060 clients tirés au sort), on laisse un algorithme chercher des groupes sur six variables : récence, fréquence, montant, panier moyen, part des achats en ligne, application installée.
""")
code(r"""
pop = c1[["client_id", "groupe_test", "canal_contact", "cout_contact_mad", "delivre", "ouvert", "clique", "desabonne"]].merge(
        rfm.reset_index(), on="client_id", how="left").merge(cl, on="client_id", how="left")
print("Clients de la campagne :", len(pop), "| sans historique d'achat :", pop.recence.isna().sum(),
      "| récence min :", pop.recence.min(), "jours (aucun client actif ne s'est glissé dans la cible)")

vars_km = ["recence", "frequence", "montant", "panier_moyen", "part_en_ligne", "application_installee"]
Xk = pop[vars_km].copy()
Xk[["frequence", "montant", "panier_moyen"]] = np.log1p(Xk[["frequence", "montant", "panier_moyen"]])  # montants très asymétriques
Xk = StandardScaler().fit_transform(Xk)

inerties, silh = [], []
for k in range(2, 9):
    km = KMeans(n_clusters=k, n_init=10, random_state=0).fit(Xk)
    inerties.append(km.inertia_); silh.append(silhouette_score(Xk, km.labels_, sample_size=3000, random_state=0))
fig, ax = plt.subplots(1, 2, figsize=(10, 3.2))
ax[0].plot(range(2, 9), inerties, marker="o", color=BLEU); ax[0].set_title("Méthode du coude"); ax[0].set_xlabel("k")
print("Silhouette par k :", {k: round(v, 3) for k, v in zip(range(2, 9), silh)})
ax[1].plot(range(2, 9), silh, marker="o", color=VERT); ax[1].set_title("Score de silhouette (plus haut = mieux)"); ax[1].set_xlabel("k")
plt.tight_layout(); plt.show()
""")
code(r"""
K = 4
km = KMeans(n_clusters=K, n_init=10, random_state=0).fit(Xk)
pop["groupe_km"] = km.labels_
prof = pop.groupby("groupe_km")[vars_km].mean()
prof["clients"] = pop.groupby("groupe_km").size()
prof
""")
code(r"""
# Nommer les groupes à partir de leur portrait (le travail de l'analyste)
noms = {}
for gk, x in prof.iterrows():
    if gk == prof.recence.idxmax():
        noms[gk] = "Perdus de longue date"            # le plus ancien dernier achat
    elif gk == prof.montant.idxmin():
        noms[gk] = "Petits acheteurs occasionnels"    # 1 commande, petit panier
    elif gk == prof.application_installee.idxmax():
        noms[gk] = "Connectés à l'appli"              # tous ont l'appli, achètent surtout en ligne
    else:
        noms[gk] = "Anciens bons clients"             # plus gros montant, sans appli
pop["segment_endormi"] = pop.groupe_km.map(noms)
prof.index = prof.index.map(noms)
prof.round(2)
""")
md(r"""
**Conclusion.** Le coude s'adoucit vers k = 4 et la silhouette ne désigne pas de valeur nettement meilleure. Nous retenons **k = 4**, assez peu de groupes pour qu'ils soient lisibles et utilisables par le marketing, ce qui reste un choix d'analyste. Les quatre groupes sont nommés à partir de leur portrait :
- **Anciens bons clients** (~1 560) : 4 commandes et 4 300 MAD en moyenne avant de partir, sans l'application ;
- **Connectés à l'appli** (~1 230) : tous ont l'application, 78 % de leurs achats en ligne, endormis depuis 200 jours ;
- **Petits acheteurs occasionnels** (~930) : une seule commande, petit panier (350 MAD) ;
- **Perdus de longue date** (~1 350) : près de 300 jours sans achat, peu de commandes mais chères.

On vérifie au § 5 si la campagne marche différemment selon ces groupes.
""")

md("### 3.3 Portrait de la population A : les clients endormis")
code(r"""
pop["tranche_recence"] = pd.cut(pop.recence, [119, 180, 270, 400], labels=["120-180 j", "181-270 j", "271 j et +"])
pop["joignable_par"] = np.where(pop.optin_email == 1, "Email", "SMS seulement")
pop["application"] = pop.application_installee.map({1: "Appli installée", 0: "Sans appli"})

fig, axes = plt.subplots(1, 4, figsize=(15, 3.2))
for ax, (col, t) in zip(axes, [("tranche_recence", "Ancienneté du dernier achat"), ("segment_endormi", "Segment k-means"),
                               ("canal_prefere", "Canal préféré"), ("categorie_favorite", "Catégorie favorite")]):
    v = pop[col].value_counts(normalize=True).sort_index() if col == "tranche_recence" else pop[col].value_counts(normalize=True).sort_values()
    ax.barh(v.index.astype(str), v.values, color=BLEU); ax.set_title(t, fontsize=10)
    for i, x in enumerate(v.values): ax.text(x, i, f" {x:.0%}", va="center", fontsize=8)
    ax.set_xlim(0, v.max() * 1.3); ax.set_xticks([])
plt.tight_layout(); plt.show()

comp = pd.DataFrame({"Endormis (cible C1)": pop[["age", "frequence", "montant", "panier_moyen", "application_installee", "optin_email"]].mean(),
                     "Tous les acheteurs": rfm.join(cl.set_index("client_id"))[["age", "frequence", "montant", "panier_moyen", "application_installee", "optin_email"]].mean()})
comp
""")
md(r"""
**Conclusion.** Les endormis ne sont pas des « petits » clients. Leur panier moyen est même **plus élevé** que celui de l'ensemble des acheteurs (1 040 contre 880 MAD), mais ils ont acheté deux fois moins souvent : 2,7 commandes avant de disparaître. Plus d'un tiers est parti depuis plus de 9 mois. La majorité préfère le magasin, et seule une minorité a installé l'application. Un sur sept n'est joignable que par SMS.
""")

# ---------------------------------------------------------------- 4
md(r"""
---
## 4. Mesurer l'effet de la campagne (séance 3) : le test A/B
### 4.1 Le tirage au sort est-il propre ?
Deux vérifications **avant** de regarder le moindre résultat : les effectifs collent-ils au plan 40/40/20 ? Les trois groupes se ressemblent-ils avant la campagne ?
""")
code(r"""
eff = pop.groupe_test.value_counts().reindex(["Offre A", "Offre B", "Témoin"])
attendu = np.array([.4, .4, .2]) * eff.sum()
chi2, p_srm = stats.chisquare(eff.values, attendu)
print(f"Test du χ² (la répartition colle-t-elle au 40/40/20 prévu ?) : p = {p_srm:.3f}")
pd.DataFrame({"clients": eff, "part observée": eff / eff.sum(), "part prévue": [.4, .4, .2]})
""")
code(r"""
pre12 = cmd[(cmd.date > REF - pd.Timedelta(days=365)) & (cmd.date <= REF)].groupby("client_id").agg(commandes_12m=("commande_id", "size"), ca_12m=("ca_net", "sum"))
pop = pop.merge(pre12, on="client_id", how="left").fillna({"commandes_12m": 0, "ca_12m": 0})
pop["femme"] = (pop.sexe == "F").astype(int)
cov = ["recence", "frequence", "montant", "panier_moyen", "commandes_12m", "ca_12m", "age", "femme",
       "application_installee", "optin_email", "optin_sms", "part_en_ligne"]
equi = pop.groupby("groupe_test")[cov].mean().T
# écart standardisé : (moyenne offre − moyenne témoin) / écart-type ; < 0,1 = groupes comparables
for g in ["Offre A", "Offre B"]:
    equi[f"écart std {g[-1]} vs T"] = (equi[g] - equi["Témoin"]) / pop[cov].std()
    equi[f"p-value {g[-1]} vs T"] = [stats.ttest_ind(pop.loc[pop.groupe_test == g, c].dropna(), pop.loc[pop.groupe_test == "Témoin", c].dropna(), equal_var=False).pvalue for c in cov]
equi.round(3)
""")
md(r"""
**Conclusion.** Le tirage est propre :
- les effectifs (2 025 / 2 025 / 1 010) respectent **exactement** le 40/40/20 prévu ;
- avant la campagne, les trois groupes ont la même récence, le même historique d'achat, le même âge et les mêmes canaux. Tous les écarts standardisés sont sous 0,1. Seul le panier moyen passé du groupe A est à la limite (p ≈ 0,05, +5 %) : sur 24 comparaisons, le hasard en produit une de ce type, et cela ne favorise pas A puisque le panier n'est pas la métrique primaire ;
- la récence minimale est de 120 jours : aucun client actif ne s'est glissé dans la cible.

Le témoin est donc un **contrefactuel crédible**, et tout écart après le 8 septembre peut être attribué aux offres.
""")

md("### 4.2 Les résultats par groupe (fenêtre de 30 jours, intention de traiter)")
code(r"""
res30 = fen.groupby("client_id").agg(commandes_30j=("commande_id", "size"), ca_30j=("ca_net", "sum"), remise_30j=("remise", "sum"),
                                     marge_30j=("marge", "sum"), marge_ap_30j=("marge_apres_retours", "sum"),
                                     retour_30j=("montant_retourne", "sum"), articles_30j=("nb_articles", "sum"),
                                     livraison_offerte_30j=("cout_livraison_mad", lambda s: 0))
# livraison offerte = frais que le client aurait payés (25 MAD sous 400 MAD en ligne) mais n'a pas payés grâce au code
fen_b = fen[fen.code_promo == "LIVRAISON0"]
res30["livraison_offerte_30j"] = fen_b.assign(v=np.where((fen_b.canal_vente != "Magasin") & (fen_b.ca_net < 400), 25, 0)).groupby("client_id").v.sum()
pop = pop.merge(res30.fillna(0), on="client_id", how="left")
cols30 = ["commandes_30j", "ca_30j", "remise_30j", "marge_30j", "marge_ap_30j", "retour_30j", "articles_30j", "livraison_offerte_30j"]
pop[cols30] = pop[cols30].fillna(0)
pop["achat_30j"] = (pop.commandes_30j > 0).astype(int)
# Retours pas encore arrivés (commandes du 02/10 au 07/10) : on applique le taux de retour historique.
# Perte d'un retour = montant remboursé − coût du produit récupéré.
recent = fen[fen.date > EXTRACTION - pd.Timedelta(days=24)]
TAUX_RET_HIST = base["Taux de retour (montant)"]
TAUX_MARGE_PROD = (h12.ca_net.sum() - h12.cout_produits.sum()) / h12.ca_net.sum()
pop["retours_manquants"] = pop.client_id.map(recent.groupby("client_id").ca_net.sum()).fillna(0) * TAUX_RET_HIST * TAUX_MARGE_PROD
# Garde-fou 1 : marge nette par client ciblé
pop["marge_nette"] = pop.marge_ap_30j - pop.retours_manquants - pop.cout_contact_mad

tab = pop.groupby("groupe_test").agg(clients=("client_id", "size"), acheteurs=("achat_30j", "sum"), taux_achat=("achat_30j", "mean"),
                                     commandes_par_client=("commandes_30j", "mean"), ca_par_client=("ca_30j", "mean"),
                                     remise_par_client=("remise_30j", "mean"), marge_nette_par_client=("marge_nette", "mean"),
                                     desabonnement=("desabonne", "mean"), cout_message_par_client=("cout_contact_mad", "mean"))
tab["panier_moyen"] = pop.groupby("groupe_test").ca_30j.sum() / pop.groupby("groupe_test").commandes_30j.sum()
tab["taux_retour"] = pop.groupby("groupe_test").retour_30j.sum() / pop.groupby("groupe_test").ca_30j.sum()
tab.T
""")
code(r"""
fig, axes = plt.subplots(1, 3, figsize=(13, 3.4))
for ax, (c, t, f) in zip(axes, [("taux_achat", "Taux de réachat à 30 j (primaire)", "{:.1%}"),
                                ("marge_nette_par_client", "Marge nette par client ciblé (MAD)", "{:.1f}"),
                                ("desabonnement", "Taux de désabonnement", "{:.2%}")]):
    v = tab[c]; ax.bar(v.index, v.values, color=[COUL[i] for i in v.index])
    for i, x in enumerate(v.values): ax.text(i, x, f.format(x), ha="center", va="bottom", fontsize=10)
    ax.set_title(t, fontsize=10); ax.set_yticks([])
plt.tight_layout(); plt.show()
""")
md(r"""
**Conclusion.**
- **Sans aucun message, 12,1 % des endormis rachètent quand même dans le mois** : c'est le contrefactuel.
- Avec l'offre A, ils sont 18,4 % ; avec l'offre B, 16,6 %.
- Le CA par client est le même avec A et B (~196 MAD contre 144 MAD pour le témoin).
- Sur la marge, le classement s'inverse : **B rapporte environ 75 MAD par client ciblé, A 60 MAD, le témoin 54 MAD**. A brade 20 % sur des achats dont une partie aurait eu lieu de toute façon : son panier moyen tombe à 904 MAD, contre 1 013 MAD pour le témoin.
- A fait aussi fuir plus d'abonnés (1,3 % contre 0,5 %).
""")

md("### 4.3 L'écart avec le témoin : est-il réel ? (fourchette et p-value)")
code(r"""
def test_prop(g1, g0, col="achat_30j"):
    a, b = pop.loc[pop.groupe_test == g1, col], pop.loc[pop.groupe_test == g0, col]
    z, p = proportions_ztest([a.sum(), b.sum()], [len(a), len(b)])
    lo, hi = confint_proportions_2indep(a.sum(), len(a), b.sum(), len(b), method="newcomb")
    return a.mean(), b.mean(), a.mean() - b.mean(), lo, hi, p

def test_moy(g1, g0, col):
    a, b = pop.loc[pop.groupe_test == g1, col], pop.loc[pop.groupe_test == g0, col]
    t = stats.ttest_ind(a, b, equal_var=False); ci = t.confidence_interval(0.95)
    return a.mean(), b.mean(), a.mean() - b.mean(), ci.low, ci.high, t.pvalue

lignes = []
for g1, g0 in [("Offre A", "Témoin"), ("Offre B", "Témoin"), ("Offre A", "Offre B")]:
    for nom, f, col in [("Taux de réachat 30 j (pts)", test_prop, "achat_30j"), ("CA par client (MAD)", test_moy, "ca_30j"),
                        ("Marge nette par client (MAD)", test_moy, "marge_nette"), ("Désabonnement (pts)", test_prop, "desabonne")]:
        m1, m0, d, lo, hi, p = f(g1, g0, col)
        k = 100 if "pts" in nom else 1
        lignes.append({"comparaison": f"{g1} vs {g0}", "indicateur": nom, "groupe 1": m1 * k, "groupe 2": m0 * k,
                       "écart": d * k, "IC 95 % bas": lo * k, "IC 95 % haut": hi * k, "p-value": p,
                       "conclusion": "significatif" if p < .05 else "pas concluant"})
effets = pd.DataFrame(lignes)
effets.style.format({"groupe 1": "{:.2f}", "groupe 2": "{:.2f}", "écart": "{:+.2f}", "IC 95 % bas": "{:+.2f}", "IC 95 % haut": "{:+.2f}", "p-value": "{:.4f}"}).hide(axis="index")
""")
code(r"""
fig, axes = plt.subplots(1, 2, figsize=(12, 3.3))
for ax, ind, unite in [(axes[0], "Taux de réachat 30 j (pts)", "points"), (axes[1], "Marge nette par client (MAD)", "MAD par client ciblé")]:
    e = effets[effets.indicateur == ind].iloc[::-1]
    for i, (_, x) in enumerate(e.iterrows()):
        c = BLEU if x["comparaison"].startswith("Offre A vs T") else VERT if x["comparaison"].startswith("Offre B") else ORANGE
        ax.plot([x["IC 95 % bas"], x["IC 95 % haut"]], [i, i], color=c, lw=3); ax.plot(x["écart"], i, "o", color=c, ms=8)
        ax.text(x["IC 95 % haut"], i + .18, f" {x['écart']:+.1f}  [{x['IC 95 % bas']:+.1f} ; {x['IC 95 % haut']:+.1f}]  p={x['p-value']:.3f}", fontsize=8)
    ax.axvline(0, color="k", lw=1); ax.set_yticks(range(len(e))); ax.set_yticklabels(e.comparaison); ax.set_title(ind); ax.set_xlabel(unite)
plt.tight_layout(); plt.show()
""")
md(r"""
**Conclusion : les deux offres marchent, et l'effet est réel.**
- **Offre A** : **+6,3 points** de réachat contre le témoin, fourchette [+3,6 ; +8,9], p < 0,001.
- **Offre B** : **+4,5 points**, fourchette [+1,9 ; +7,0], p ≈ 0,001.
- **A contre B, sur le réachat** : A fait revenir un peu plus de monde (+1,8 point), mais la fourchette contient zéro [−0,5 ; +4,2]. On ne peut pas dire laquelle réveille le mieux.
- **Sur la marge, seule B est prouvée.** B fait **+21 MAD par client ciblé** [+5 ; +37], p ≈ 0,01. A fait +7 MAD, avec une fourchette [−8 ; +21] qui contient zéro.
- **B bat A sur la marge** : +15 MAD par client [+2 ; +27], p ≈ 0,02.

C'est exactement la différence entre **significatif** et **rentable** : A est significative sur le réachat, mais elle ne gagne pas d'argent de façon prouvée.
""")

md("### 4.4 Garde-fous et pièges vérifiés")
code(r"""
gf = pd.DataFrame({
    "Désabonnement": tab.desabonnement,
    "Taux de retour (montant)": tab.taux_retour,
    "Panier moyen (MAD)": tab.panier_moyen,
    "Remise moyenne par commande (MAD)": pop.groupby("groupe_test").remise_30j.sum() / pop.groupby("groupe_test").commandes_30j.sum(),
}).T
print("Commandes passées avec le code, par groupe (contamination ?) :")
w = fen.merge(pop[["client_id", "groupe_test"]], on="client_id")
print(pd.crosstab(w.groupe_test, w.code_promo.fillna("sans code")))
gf
""")
code(r"""
# Effet de nouveauté / achats simplement avancés ? On regarde après la fenêtre (08/10 → 25/10)
apres = cmd[(cmd.date > FIN_FENETRE) & (cmd.date <= EXTRACTION)].groupby("client_id").size()
pop["achat_apres"] = pop.client_id.map(apres).fillna(0).gt(0).astype(int)
print("Part qui achète entre le 08/10 et le 25/10 (après la fin de l'offre) :")
print(pop.groupby("groupe_test").achat_apres.mean().map("{:.1%}".format).to_string())
_, _, d, lo, hi, p = test_prop("Offre B", "Témoin", "achat_apres"); print(f"B − témoin : {d*100:+.1f} pts [{lo*100:+.1f} ; {hi*100:+.1f}], p = {p:.2f}")

# Retours encore incomplets : part du CA de la fenêtre passé après le 01/10
print(f"\nCA de la fenêtre dont les retours ne sont pas tous arrivés : {recent.ca_net.sum() / fen.ca_net.sum():.0%} du CA (commandes du 02/10 au 07/10)")
""")
md(r"""
**Conclusion des garde-fous.**
- **Désabonnement.** L'offre A double les désabonnements par rapport à B (1,3 % contre 0,5 %). Le niveau reste faible, mais il faut le surveiller.
- **Retours.** Le taux de retour monte à 9 % avec l'offre A, contre 5 % pour le témoin et 6 % pour B : on achète « parce que c'est en promo », puis on renvoie.
- **Contamination.** Aucun client témoin n'a utilisé `REVEIL20` ou `LIVRAISON0` : les codes ne se sont pas partagés.
- **Après la fenêtre.** Une fois l'offre finie, les trois groupes rachètent au même rythme. Les offres n'ont pas seulement **avancé** des achats qui auraient eu lieu en octobre, mais l'effet ne dure pas au-delà de l'offre : il faudra relancer.
- **Retours incomplets.** 15 % du CA de la fenêtre (commandes du 02/10 au 07/10) n'a pas encore tous ses retours. La marge nette inclut déjà une correction prudente (§ 4.2).
- **Pièges évités.** Comparaison en intention de traiter (pas les seuls ouvreurs), une seule métrique primaire décidée avant, fenêtre fixe de 30 jours, effectifs vérifiés.
""")

md("### 4.5 Le test avait-il assez de monde ?")
code(r"""
def taille(p0, effet):              # règle du pouce de la séance 3 (puissance 80 %, seuil 5 %)
    p1 = p0 + effet; var = p0 * (1 - p0) + p1 * (1 - p1)
    return int(2.8 ** 2 * var / effet ** 2)
p0 = tab.loc["Témoin", "taux_achat"]
for e in [.02, .03, .04, .05]:
    print(f"Pour voir +{e*100:.0f} pts à partir de {p0:.1%} : {taille(p0, e):>5} clients par groupe")
print("\nNotre test : 2 025 par offre, 1 010 au témoin → il voit +4 à +5 pts, pas +2 pts.")
""")
md(r"""
**Conclusion.** Avec 1 010 clients au témoin, le test ne pouvait détecter que des effets d'environ +4 points ou plus. Il était donc tout juste assez grand pour l'offre B (+4,5 points), et trop petit pour départager A et B sur le réachat (+1,8 point) ou pour lire des sous-segments avec précision. C'est une **limite** à dire au comité, et un argument pour le prochain test (§ 6).
""")

# ---------------------------------------------------------------- 5
md(r"""
---
## 5. Trouver pour qui ça marche (uplift par segment)
Le test donne un effet **moyen**. On le recoupe maintenant par segment pour savoir **sur qui** l'offre change quelque chose. *Prudence (séance 3) : chaque case a peu de monde, on lit des ordres de grandeur, et un sous-groupe surprenant est une hypothèse à retester.*
""")
code(r"""
def uplift(dim):
    out = []
    for val, d in pop.groupby(dim, observed=True):
        t = d[d.groupe_test == "Témoin"]
        for g in ["Offre A", "Offre B"]:
            o = d[d.groupe_test == g]
            if len(t) < 30: continue
            lo, hi = confint_proportions_2indep(o.achat_30j.sum(), len(o), t.achat_30j.sum(), len(t), method="newcomb")
            out.append({"dimension": dim, "segment": val, "offre": g, "n offre": len(o), "n témoin": len(t),
                        "taux témoin": t.achat_30j.mean(), "taux offre": o.achat_30j.mean(),
                        "uplift (pts)": (o.achat_30j.mean() - t.achat_30j.mean()) * 100, "IC bas": lo * 100, "IC haut": hi * 100,
                        "Δ marge nette / client (MAD)": o.marge_nette.mean() - t.marge_nette.mean()})
    return pd.DataFrame(out)

dims = ["tranche_recence", "segment_endormi", "segment_rfm", "canal_prefere", "categorie_favorite", "application", "joignable_par", "niveau_fidelite"]
upl = pd.concat([uplift(d) for d in dims], ignore_index=True)
upl.pivot_table(index=["dimension", "segment"], columns="offre", values=["uplift (pts)", "Δ marge nette / client (MAD)"], sort=False).round(1)
""")
code(r"""
fig, axes = plt.subplots(2, 2, figsize=(13, 7))
for ax, dim in zip(axes.flat, ["tranche_recence", "segment_endormi", "joignable_par", "canal_prefere"]):
    u = upl[upl.dimension == dim]; segs = list(dict.fromkeys(u.segment))
    for j, g in enumerate(["Offre A", "Offre B"]):
        v = u[u.offre == g].set_index("segment").reindex(segs)
        y = np.arange(len(segs)) + (j - .5) * .3
        ax.errorbar(v["uplift (pts)"], y, xerr=[v["uplift (pts)"] - v["IC bas"], v["IC haut"] - v["uplift (pts)"]], fmt="o", color=COUL[g], capsize=3, label=g)
    ax.axvline(0, color="k", lw=1); ax.set_yticks(range(len(segs))); ax.set_yticklabels(segs); ax.set_title(f"Uplift du réachat par {dim}", fontsize=10)
    ax.set_xlabel("points vs témoin (IC 95 %)")
axes[0, 0].legend(); plt.tight_layout(); plt.show()
""")
md(r"""
**Conclusion : l'effet dépend surtout de l'ancienneté de l'endormissement.**
- **120 à 180 jours.** C'est là que l'offre change vraiment les choses : A fait +16 points, B +12 points, et B y gagne environ +50 MAD de marge par client.
- **181 à 270 jours.** L'effet sur le réachat est faible (+3 points), mais B y reste rentable (environ +24 MAD par client).
- **Au-delà de 270 jours.** Plus rien : ces clients sont perdus, avec ou sans offre (uplift ≈ 0, Δ marge négatif). Leur envoyer une remise, c'est payer pour rien.
- **SMS seulement.** L'offre B n'y fait presque rien. Un SMS ne peut pas porter une « sélection personnalisée », et il coûte 4 fois plus cher qu'un email.
- **Segments k-means.** Le même message apparaît : l'offre marche sur les « Anciens bons clients » et les « Connectés à l'appli », pas sur les « Perdus de longue date ».
- **Autres axes.** Les écarts par canal, catégorie ou application sont plus faibles et leurs fourchettes se chevauchent : on ne s'en sert pas pour cibler. Les clients Or réagissent fortement à B (+13,5 points), mais ils ne sont que 85 au témoin.
""")

md("### 5.1 La cible recommandée pour la prochaine vague")
code(r"""
pop["cible_reco"] = ((pop.recence <= 270) & (pop.joignable_par == "Email")).astype(int)

def bilan_sous_pop(d, nom):
    out = []
    t = d[d.groupe_test == "Témoin"]
    for g in ["Offre A", "Offre B"]:
        o = d[d.groupe_test == g]
        _, _, du, lo, hi, p = (lambda a, b: (a.mean(), b.mean(), a.mean() - b.mean(),
                                *confint_proportions_2indep(a.sum(), len(a), b.sum(), len(b), method="newcomb"),
                                proportions_ztest([a.sum(), b.sum()], [len(a), len(b)])[1]))(o.achat_30j, t.achat_30j)
        tt = stats.ttest_ind(o.marge_nette, t.marge_nette, equal_var=False); ci = tt.confidence_interval()
        out.append({"population": nom, "offre": g, "clients (offre)": len(o), "uplift réachat (pts)": du * 100,
                    "IC réachat": f"[{lo*100:+.1f} ; {hi*100:+.1f}]", "p réachat": p,
                    "Δ marge nette / client": o.marge_nette.mean() - t.marge_nette.mean(),
                    "IC marge": f"[{ci.low:+.0f} ; {ci.high:+.0f}]", "p marge": tt.pvalue})
    return out

comp_cible = pd.DataFrame(bilan_sous_pop(pop, "Tous les endormis (campagne actuelle)") +
                          bilan_sous_pop(pop[pop.cible_reco == 1], "Cible recommandée : 120-270 j, joignables par email") +
                          bilan_sous_pop(pop[pop.cible_reco == 0], "Hors cible : 271 j et + ou SMS seulement"))
comp_cible.round(3)
""")
md(r"""
**Conclusion : la cible recommandée est les endormis depuis 120 à 270 jours, joignables par email, avec l'offre B.** Elle représente 58 % des endormis (2 939 sur 5 060).
- **Sur cette cible**, l'offre B fait **+8 points de réachat** [+4 ; +11] et **environ +42 MAD de marge nette par client** [+20 ; +64], soit deux fois le gain moyen de la campagne actuelle.
- **Hors cible** (271 jours et plus, ou joignables seulement par SMS), aucune des deux offres ne fait rien de mesurable. **On ne les contacte plus** avec une offre payante.
- **L'offre A** fait revenir un peu plus de monde mais gagne moins, car la remise de 20 % est offerte aussi à ceux qui seraient revenus seuls. Elle sert de comparaison, pas de solution.

*Limite : cette cible a été trouvée en regardant les résultats. C'est une hypothèse solide, mais elle doit être confirmée par le prochain test (§ 6).*
""")

# ---------------------------------------------------------------- 6
md(r"""
---
## 6. Décider (séance 4) : bilan économique et verdict
### 6.1 Le bilan de la campagne qui a eu lieu
**Marge incrémentale** = (marge après retours par client du groupe − même chose pour le témoin) × clients du groupe. Ce chiffre est **déjà net des remises et de la livraison offerte** : elles ont réduit le CA net ou les frais facturés. On retire ensuite le coût des messages et le budget de création (25 000 MAD, partagé à parts égales entre A et B).

**Retours manquants :** déjà corrigés au § 4.2 (taux de retour historique de 6,2 % appliqué aux commandes du 02/10 au 07/10).
""")
code(r"""
BUDGET = brut["dim_campagne"].set_index("campagne_id").loc["C1", "budget_creation_mad"]
bil = []
mT = pop.loc[pop.groupe_test == "Témoin", "marge_nette"].mean()
for g in ["Offre A", "Offre B"]:
    d = pop[pop.groupe_test == g]; n = len(d)
    marge_inc_brute = (d.marge_ap_30j - d.retours_manquants).mean() * n - mT * n
    bil.append({"offre": g, "clients ciblés": n,
                "acheteurs en plus (vs témoin)": (d.achat_30j.mean() - tab.loc["Témoin", "taux_achat"]) * n,
                "CA en plus (MAD)": (d.ca_30j.mean() - pop.loc[pop.groupe_test == "Témoin", "ca_30j"].mean()) * n,
                "remises accordées (MAD)": d.remise_30j.sum(),
                "livraisons offertes (MAD)": d.livraison_offerte_30j.sum(),
                "marge incrémentale avant coûts (MAD)": marge_inc_brute,
                "coût des messages (MAD)": d.cout_contact_mad.sum(),
                "création (MAD)": BUDGET / 2})
bil = pd.DataFrame(bil).set_index("offre")
bil["gain net (MAD)"] = bil["marge incrémentale avant coûts (MAD)"] - bil["coût des messages (MAD)"] - bil["création (MAD)"]
bil["gain net par MAD dépensé"] = bil["gain net (MAD)"] / (bil["coût des messages (MAD)"] + bil["création (MAD)"] + bil["remises accordées (MAD)"] + bil["livraisons offertes (MAD)"])
bil.loc["Campagne (A + B)"] = bil.sum(numeric_only=True)
bil.loc["Campagne (A + B)", "gain net par MAD dépensé"] = bil.loc["Campagne (A + B)", "gain net (MAD)"] / bil.loc["Campagne (A + B)", ["coût des messages (MAD)", "création (MAD)", "remises accordées (MAD)", "livraisons offertes (MAD)"]].sum()
bil.T.round(2)
""")
code(r"""
# Combien coûte un client réellement réveillé ? (incrémentalité, séance 3)
for g in ["Offre A", "Offre B"]:
    d = pop[pop.groupe_test == g]
    ach_code = d.client_id.isin(code_util[g]).sum()
    inc = bil.loc[g, "acheteurs en plus (vs témoin)"]
    cout_total = bil.loc[g, ["remises accordées (MAD)", "livraisons offertes (MAD)", "coût des messages (MAD)", "création (MAD)"]].sum()
    print(f"{g} : {d.achat_30j.sum()} acheteurs, dont {inc:.0f} incrémentaux seulement "
          f"(les autres seraient revenus sans rien) → coût par client réveillé : {cout_total / inc:,.0f} MAD")
""")
code(r"""
fig, ax = plt.subplots(figsize=(10, 3.8))
for i, g in enumerate(["Offre A", "Offre B"]):
    b = bil.loc[g]; x0 = 0
    for k, c, sgn in [("marge incrémentale avant coûts (MAD)", COUL[g], 1), ("coût des messages (MAD)", ROUGE, -1), ("création (MAD)", ORANGE, -1)]:
        v = sgn * b[k]; ax.barh(i, v, left=x0 if sgn < 0 else 0, color=c, alpha=.9 if sgn > 0 else .7)
        if sgn < 0: x0 += v
        else: x0 = v
    ax.text(max(b["marge incrémentale avant coûts (MAD)"], 0) + 1500, i, f"gain net {b['gain net (MAD)']:+,.0f} MAD".replace(",", " "), va="center", fontweight="bold")
ax.set_yticks([0, 1]); ax.set_yticklabels(["Offre A", "Offre B"]); ax.axvline(0, color="k", lw=1)
ax.set_title("Bilan : marge incrémentale (couleur) moins coûts des messages (rouge) et de la création (orange)"); ax.set_xlabel("MAD")
plt.tight_layout(); plt.show()
""")
md(r"""
**Conclusion.**
- **Offre A : à l'équilibre, elle ne rapporte rien.** Gain net autour de 0 MAD : 63 k MAD de remises pour ~128 clients réellement réveillés, soit **environ 590 MAD par client réveillé**. La remise est surtout offerte aux ~245 acheteurs qui seraient revenus seuls.
- **Offre B : rentable.** Gain net d'environ **+30 k MAD**, soit **environ 150 MAD par client réveillé**.
- **Campagne entière : environ +30 k MAD**, presque entièrement grâce à B.

Les remises et la livraison offerte sont déjà comptées dans la marge. Il ne faut pas les retirer une deuxième fois.
""")

md("### 6.2 Projection : que rapporterait l'offre B étendue à la cible recommandée ?")
code(r"""
cible = pop[pop.cible_reco == 1]
cT, cB = cible[cible.groupe_test == "Témoin"], cible[cible.groupe_test == "Offre B"]
gain_client = cB.marge_nette.mean() - cT.marge_nette.mean()
tt = stats.ttest_ind(cB.marge_nette, cT.marge_nette, equal_var=False); ci = tt.confidence_interval()
taille_cible = len(cible)   # tous les endormis 120-270 j joignables par email au 07/09 (y compris ceux qui avaient eu A ou le témoin)

# Flux : combien de clients franchissent le cap des 120 jours sans achat en un an ?
d = cmd.sort_values("date")[["client_id", "date"]]
d["suivante"] = d.groupby("client_id").date.shift(-1).fillna(EXTRACTION + pd.Timedelta(days=10_000))
d["passage_120"] = d.date + pd.Timedelta(days=120)
flux = d[(d.suivante > d.passage_120) & (d.passage_120 > REF - pd.Timedelta(days=365)) & (d.passage_120 <= REF)]
part_email = (pop.optin_email == 1).mean()
flux_an = len(flux) * part_email
print(f"Clients qui deviennent endormis (cap des 120 j) en 12 mois : {len(flux):,} → joignables par email ≈ {flux_an:,.0f}".replace(",", " "))

scen = pd.DataFrame({
    "Clients contactés": [taille_cible, flux_an],
    "Gain net par client (MAD)": [gain_client] * 2,
    "IC bas (MAD)": [ci.low] * 2, "IC haut (MAD)": [ci.high] * 2,
}, index=["Vague 2 : stock actuel de la cible", "Programme permanent : 1 an de nouveaux endormis (120 j, email)"])
scen["Marge incrémentale (MAD)"] = scen["Clients contactés"] * scen["Gain net par client (MAD)"]
scen["Fourchette basse"] = scen["Clients contactés"] * scen["IC bas (MAD)"]
scen["Fourchette haute"] = scen["Clients contactés"] * scen["IC haut (MAD)"]
scen["Création (MAD)"] = [BUDGET / 2, BUDGET]   # une vague réutilise la création ; un programme annuel la renouvelle
scen["Gain net (MAD)"] = scen["Marge incrémentale (MAD)"] - scen["Création (MAD)"]
scen.round(0)
""")
md(r"""
**Conclusion.**
- **Vague 2.** L'offre B, envoyée par email aux ~2 900 endormis de 120 à 270 jours, rapporterait **environ 110 k MAD nets** (fourchette basse positive). Ce chiffre est optimiste : une partie de ces clients a déjà reçu une offre en septembre.
- **Programme permanent.** Un email automatique envoyé à chaque client qui franchit les 120 jours concernerait ~8 400 clients par an (joignables par email), pour **environ 330 k MAD nets par an**.
- **Ordre de grandeur.** C'est utile mais modeste face aux 80 M MAD de CA : cette campagne ne change pas l'entreprise, elle récupère proprement des clients qu'on perdait.
""")

md(r"""
### 6.3 Le verdict

> **Garder l'offre B (livraison offerte + sélection), arrêter l'offre A, et la réserver aux endormis depuis 120 à 270 jours joignables par email, en gardant un témoin de 10 % pour confirmer.**

| | |
|---|---|
| **Est-ce que ça a marché ?** | Oui. Les deux offres font revenir plus de clients que le témoin : +6,3 points pour A, +4,5 points pour B, tous deux significatifs. |
| **Est-ce que ça rapporte ?** | B oui : +21 MAD de marge par client ciblé (prouvé) et environ +30 k MAD nets. A non : gain nul, environ 590 MAD par client réveillé, plus de retours et de désabonnements. |
| **Pour qui ?** | Les endormis récents (120 à 270 jours) joignables par email. Plus personne au-delà de 270 jours, ni par SMS seul. |
| **Décision** | **Modifier puis étendre** : offre B seule, cible restreinte, holdout de 10 %. |

**Les limites**
- La marge par client est très dispersée : les fourchettes en dirhams sont larges (B : +5 à +37 MAD par client).
- Cette cible a été trouvée **après** avoir vu les résultats, comme toute lecture par sous-groupe. Il faut la confirmer.
- L'effet ne dure pas au-delà de l'offre : il n'y a pas de rachat supplémentaire après le 07/10. Il ne faut pas compter sur une « réactivation durable ».
- Les retours de début octobre sont estimés, pas observés.

**Le prochain test.** Sur la cible recommandée, tirer au sort trois groupes :
- **B** (livraison offerte + sélection) ;
- **B'** (sélection personnalisée seule, sans livraison offerte), pour savoir si c'est la livraison ou la sélection qui fait revenir ;
- **témoin à 10 %**.

Métrique primaire : la **marge nette par client à 30 jours**. Le test doit être dimensionné pour la marge, et non pour le taux de réachat, soit environ 2 000 clients par groupe en cumulant plusieurs vagues mensuelles de nouveaux endormis.
""")

# ---------------------------------------------------------------- 7
md(r"""
---
## 7. Export des tables nettoyées pour Power BI
Le tableau de bord lit **les tables nettoyées par ce notebook**, pour que les chiffres du support, du notebook et du tableau de bord soient identiques. On y ajoute la table client du test (une ligne par client tiré au sort) et les résultats statistiques (fourchettes, p-values), que Power BI ne sait pas calculer simplement.
""")
code(r"""
OUT = Path("../dashboard/donnees"); OUT.mkdir(parents=True, exist_ok=True)

# Dimensions
dim_client = cl.merge(rfm[["recence", "frequence", "montant", "R", "F", "M", "segment_rfm", "categorie_favorite"]].reset_index(), on="client_id", how="left")
dim_client["etat_07_09"] = dim_client.client_id.map(dict(zip(cl.client_id, etat))).astype(str)
dim_client["segment_rfm"] = dim_client.segment_rfm.fillna("Jamais acheté")
dim_client = dim_client.merge(pop[["client_id", "segment_endormi", "tranche_recence", "joignable_par"]], on="client_id", how="left")
dim_client["tranche_recence"] = dim_client.tranche_recence.astype(str).replace("nan", "")
for c in ["segment_endormi", "joignable_par", "categorie_favorite"]: dim_client[c] = dim_client[c].fillna("")
dim_client.to_csv(OUT / "dim_client.csv", index=False, encoding="utf-8")
for n in ["dim_produit", "dim_magasin", "dim_date", "dim_campagne", "dim_offre"]:
    brut[n].to_csv(OUT / f"{n}.csv", index=False, encoding="utf-8")

# Faits nettoyés
cmd_out = cmd[["commande_id", "date_id", "client_id", "magasin_id", "canal_vente", "code_promo", "frais_livraison_factures_mad",
               "cout_livraison_mad", "nb_articles", "ca_brut", "remise", "ca_net", "cout_produits", "marge", "montant_retourne", "marge_apres_retours"]]
cmd_out.to_csv(OUT / "fact_commandes.csv", index=False, encoding="utf-8")
li[["ligne_id", "commande_id", "produit_id", "quantite", "prix_unitaire_mad", "montant_brut_mad", "remise_mad", "montant_net_mad", "cout_produits"]].to_csv(OUT / "fact_lignes_commande.csv", index=False, encoding="utf-8")
re[["retour_id", "ligne_id", "commande_id", "date_id", "quantite_retournee", "montant_rembourse_mad", "motif"]].to_csv(OUT / "fact_retours.csv", index=False, encoding="utf-8")
ct.to_csv(OUT / "fact_contacts.csv", index=False, encoding="utf-8")

# Table du test : une ligne par client tiré au sort
test_out = pop[["client_id", "groupe_test", "canal_contact", "delivre", "ouvert", "clique", "desabonne", "cout_contact_mad",
                "achat_30j", "commandes_30j", "ca_30j", "remise_30j", "livraison_offerte_30j", "marge_ap_30j", "retour_30j", "retours_manquants", "marge_nette", "cible_reco"]].copy()
test_out["offre_id"] = test_out.groupe_test.map({"Offre A": "C1-A", "Offre B": "C1-B", "Témoin": "C1-T"})
test_out["cible_reco"] = test_out.cible_reco.map({1: "Cible recommandée", 0: "Hors cible"})
test_out.to_csv(OUT / "fact_test_reveil.csv", index=False, encoding="utf-8")

# Résultats statistiques (tableaux pour les pages « Résultats » et « Recommandation »)
# (noms de colonnes simples, sans espaces ni symboles, pour Power BI)
effets.set_axis(["comparaison", "indicateur", "valeur_groupe_1", "valeur_groupe_2", "ecart", "ic_bas", "ic_haut", "p_value", "conclusion"], axis=1) \
      .to_csv(OUT / "res_effets.csv", index=False, encoding="utf-8")
upl.assign(segment=upl.segment.astype(str)).set_axis(["dimension", "segment", "offre", "n_offre", "n_temoin", "taux_temoin", "taux_offre",
          "uplift_pts", "ic_bas", "ic_haut", "delta_marge"], axis=1).to_csv(OUT / "res_uplift_segments.csv", index=False, encoding="utf-8")
bil.reset_index().set_axis(["offre", "clients_cibles", "acheteurs_en_plus", "ca_en_plus", "remises", "livraisons_offertes",
          "marge_incrementale_avant_couts", "cout_messages", "creation", "gain_net", "gain_par_mad_depense"], axis=1).to_csv(OUT / "res_bilan.csv", index=False, encoding="utf-8")
scen.reset_index(names="scenario").set_axis(["scenario", "clients", "gain_par_client", "ic_bas", "ic_haut", "marge_incrementale",
          "fourchette_basse", "fourchette_haute", "creation", "gain_net"], axis=1).to_csv(OUT / "res_projection.csv", index=False, encoding="utf-8")
journal.astype(str).set_axis(["defaut", "table_concernee", "lignes", "action"], axis=1).to_csv(OUT / "res_qualite_donnees.csv", index=False, encoding="utf-8")
for f in sorted(OUT.glob("*.csv")): print(f"{f.name:32s} {sum(1 for _ in open(f, encoding='utf-8')) - 1:>8} lignes")
""")
md(r"""
**Conclusion.** Les 16 tables sont dans `dashboard/donnees/`. Le fichier Power BI les lit directement. Les chiffres du tableau de bord sont donc ceux du notebook.

---
### En une phrase
**Les deux offres réveillent des clients. Seule l'offre B (livraison offerte) le fait de façon rentable, et seulement sur les endormis récents (120 à 270 jours) joignables par email : on la garde pour eux, on arrête l'offre A et on confirme avec un témoin de 10 %.**
""")

nb = nbf.v4.new_notebook(); nb["cells"] = cells
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, Path(__file__).resolve().parents[1] / "notebooks" / "G3_notebook.ipynb")
print("ok", len(cells), "cellules")

# Maison Atlas : « Réveil Atlas », mesurer l'impact d'une campagne de réactivation par test A/B

Projet de groupe du module **Analyse de la performance : expérimentation et mesure d'impact** (ESITH, cycle ingénieur Génie Industriel, 2026).
Encadrant : Achraf Ballari · Groupe 3 : Ikram ADDIHAMID, Asma AIT BENDRA, Salma EL MAQHOR, Saad TADJAOUI.

> **English summary.** Maison Atlas (a fictional Moroccan retailer) ran a randomized A/B test on 5,060 lapsed customers (no purchase for 120+ days): offer A, a 20 % discount; offer B, free delivery plus personalized picks; and a 20 % control group. Both offers increased 30-day repurchase (+6.3 pts and +4.5 pts, p ≤ 0.001). **Only offer B raised margin, and the effect is statistically significant** (+21 MAD per targeted customer, 95 % CI [+5 ; +37]). Offer A broke even, because the discount mostly went to customers who would have come back anyway. Uplift analysis shows the effect is concentrated on customers lapsed 120–270 days who can be reached by email. Recommendation: keep B, drop A, target that segment and keep a 10 % holdout. Deliverables: a Python notebook (pandas, scikit-learn, statsmodels), a Power BI dashboard, a 12-slide deck and a one-page decision memo.

---

## La question
Le 08/09/2026, les clients sans achat depuis 120 jours ou plus ont été **tirés au sort** en trois groupes :

| Groupe | Part | Offre |
|---|---|---|
| A | 40 % | 20 % de remise (`REVEIL20`) |
| B | 40 % | livraison offerte + sélection personnalisée (`LIVRAISON0`) |
| Témoin | 20 % | aucun message |

Le comité de direction attend trois réponses : **est-ce que ça a marché ? est-ce que ça rapporte ? que fait-on, et pour qui ?**

## Les résultats

| vs témoin (30 jours, intention de traiter) | Réachat | Marge nette / client ciblé |
|---|---|---|
| Offre A | **+6,3 pts** [+3,6 ; +8,9], p < 0,001 | +6 MAD [−8 ; +21], *pas concluant* |
| Offre B | **+4,5 pts** [+1,9 ; +7,0], p = 0,001 | **+21 MAD [+5 ; +37], p = 0,009** |

![Résultats](docs/figures/forest.png)

- **Significatif ne veut pas dire rentable.** A fait revenir plus de clients, mais elle donne sa remise à des acheteurs qui seraient revenus seuls : environ 590 MAD par client réellement réveillé, contre environ 150 MAD pour B. A fait aussi monter les retours (9 % contre 5 %) et double les désabonnements.
- **Bilan :** environ **+31 k MAD nets** pour la campagne (B : +30,5 k MAD, A : à l'équilibre).
- **Pour qui :** l'effet se concentre sur les endormis de **120 à 270 jours joignables par email**. Sur cette cible, B fait +8 pts de réachat et **+42 MAD de marge par client**. Au-delà de 270 jours, il n'y a plus d'effet.

![Uplift par ancienneté](docs/figures/uplift_recence.png)

**Décision :** garder l'offre B, arrêter l'offre A, cibler les clients endormis depuis 120 à 270 jours joignables par email et garder un témoin de 10 %. Prochain test : B contre B' (sélection seule, sans livraison offerte) contre témoin, avec la marge nette à 30 jours comme métrique primaire.

## La démarche (une étape = une séance du cours)
1. **Préparation des données.** Contrôle des clés primaires. Suppression des doublons et des 20 commandes de test, âges impossibles mis à vide, villes harmonisées. Construction d'une table « commandes enrichies » (CA net, coût, marge, articles, retours).
2. **Cadre de mesure.** Hypothèse, arbre d'indicateurs (CA = clients actifs × fréquence × panier), une métrique primaire et deux garde-fous, entonnoir de la campagne.
3. **Segmentation.** Scores RFM au 07/09/2026, puis k-means (k = 4) sur les endormis.
4. **Test A/B.**
   - Contrôle du tirage : répartition 40/40/20 vérifiée par un χ², équilibre des groupes vérifié par les écarts standardisés.
   - Effets : z-test de proportions et t de Welch, avec intervalles de confiance à 95 %.
   - Garde-fous, contamination entre groupes, effet après la fin de l'offre, puissance du test.
5. **Ciblage.** Uplift par segment et définition de la cible recommandée.
6. **Décision.** Bilan en dirhams (marge incrémentale, remises, messages, création), projection et limites.
7. **Tableau de bord Power BI.** 4 pages, modèle en constellation, 45 mesures DAX.

## Structure du dépôt
```
├── data/raw/            # les 10 tables CSV de la base Maison Atlas (fournies pour le cours)
├── notebooks/           # G3_notebook.ipynb : analyse complète, étapes 1 à 6
├── dashboard/
│   ├── G3_dashboard.pbix                  # tableau de bord Power BI (données incluses)
│   ├── G3_dashboard.pbip                  # même rapport en format projet (texte, versionnable)
│   ├── G3_dashboard.SemanticModel/        # modèle TMDL : tables, relations, mesures DAX
│   ├── G3_dashboard.Report/               # pages et visuels (PBIR)
│   └── donnees/                           # (généré par le notebook, non versionné)
├── reports/             # support de soutenance (PDF, PPTX), note de décision, export HTML du notebook
├── docs/figures/        # graphiques utilisés dans le support
└── src/                 # scripts qui génèrent le notebook, le projet Power BI, les figures et le support
```

## Reproduire
```bash
pip install -r requirements.txt
python src/run_notebook.py      # exécute le notebook et écrit reports/G3_notebook.html et dashboard/donnees/
```
- **Power BI :** ouvrez `dashboard/G3_dashboard.pbix`. Pour le format projet (`.pbip`), lancez d'abord le notebook, puis réglez le paramètre `DossierDonnees` (*Transformer les données → Gérer les paramètres*) sur le chemin absolu de `dashboard/donnees/`, et actualisez.
- **Support :** `python src/figures.py && python src/build_slides.py` (PDF via Microsoft Edge) et `cd src/pptx && npm install && node build_pptx.js` (PPTX).

## Données
La base Maison Atlas est un jeu de données **fictif**, fourni dans le cadre du cours : 14 mois d'activité, environ 20 000 clients, 114 000 commandes. Elle n'est incluse ici que pour rendre l'analyse reproductible.

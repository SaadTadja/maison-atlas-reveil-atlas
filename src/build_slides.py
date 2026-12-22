# Support de soutenance (12 slides) et note de décision (1 page) : HTML -> PDF via Edge headless
import base64, json, subprocess
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
(ROOT / "build").mkdir(exist_ok=True)
FIG = ROOT / "docs" / "figures"
D = ROOT / "dashboard" / "donnees"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
img = lambda n: "data:image/png;base64," + base64.b64encode((FIG / n).read_bytes()).decode()
sg = lambda v, d=1: f"{v:+.{d}f}".replace(".", ",")
fr = lambda v, d=0: f"{v:,.{d}f}".replace(",", " ").replace(".", ",")

bil = pd.read_csv(D / "res_bilan.csv").set_index("offre")
proj = pd.read_csv(D / "res_projection.csv")
q = pd.read_csv(D / "res_qualite_donnees.csv")
eff = pd.read_csv(D / "res_effets.csv")
def e(comp, ind):
    r = eff[(eff.comparaison == comp) & (eff.indicateur.str.startswith(ind))].iloc[0]
    return r
rA, rB = e("Offre A vs Témoin", "Taux"), e("Offre B vs Témoin", "Taux")
mA, mB, mAB = e("Offre A vs Témoin", "Marge"), e("Offre B vs Témoin", "Marge"), e("Offre A vs Offre B", "Marge")
pv = lambda p: "p < 0,001" if p < .001 else f"p = {p:.3f}".replace(".", ",")
ic = lambda r, d=1: f"[{r.ic_bas:+.{d}f} ; {r.ic_haut:+.{d}f}]".replace(".", ",")

CSS = """
@page { size: 1280px 720px; margin: 0 }
* { box-sizing: border-box; margin: 0; padding: 0 }
body { font-family: 'Segoe UI', Arial, sans-serif; color: #1F2A33; -webkit-print-color-adjust: exact; print-color-adjust: exact }
.s { width: 1280px; height: 720px; position: relative; overflow: hidden; page-break-after: always; background: #fff; padding: 46px 64px 40px }
.s:last-child { page-break-after: auto }
.k { font-size: 15px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: #7FA11A; margin-bottom: 6px }
h1 { font-size: 34px; line-height: 1.18; color: #105B85; margin-bottom: 20px; max-width: 1120px }
h2 { font-size: 20px; color: #105B85; margin-bottom: 8px }
p, li { font-size: 18px; line-height: 1.45 }
ul { padding-left: 22px } li { margin-bottom: 7px }
.foot { position: absolute; bottom: 16px; left: 64px; right: 64px; display: flex; justify-content: space-between; font-size: 12px; color: #8A96A0; border-top: 1px solid #E3E8EC; padding-top: 7px }
.row { display: flex; gap: 28px } .col { flex: 1 }
.box { background: #F3F6F8; border-radius: 10px; padding: 16px 20px }
.box.v { background: #EEF4E1 } .box.r { background: #FBEAE3 } .box.b { background: #E5EEF4 }
.kpis { display: flex; gap: 16px; margin: 4px 0 18px } .kpi { flex: 1; background: #F3F6F8; border-radius: 10px; padding: 12px 16px }
.kpi b { display: block; font-size: 30px; color: #105B85; line-height: 1.1 } .kpi span { font-size: 14px; color: #55636E }
.kpi.v b { color: #5E7A0E } .kpi.r b { color: #C04A22 }
table { border-collapse: collapse; width: 100%; font-size: 15px } th { background: #105B85; color: #fff; text-align: left; padding: 7px 10px; font-weight: 600 }
td { padding: 6px 10px; border-bottom: 1px solid #E3E8EC } td.n, th.n { text-align: right }
img.full { width: 100%; display: block }
.verdict { background: #7FA11A; color: #fff; border-radius: 12px; padding: 18px 24px; font-size: 22px; font-weight: 600; line-height: 1.35 }
.tag { display: inline-block; background: #105B85; color: #fff; border-radius: 4px; padding: 1px 8px; font-size: 14px; margin-right: 6px }
.cover { background: linear-gradient(135deg, #105B85 0%, #0B3F5C 100%); color: #fff; padding: 90px 80px }
.cover h1 { color: #fff; font-size: 48px; max-width: 1000px } .cover p { font-size: 20px; color: #D5E3EC }
.small { font-size: 14px !important; color: #55636E }
"""
def foot(n): return f'<div class="foot"><span>Maison Atlas · Réveil Atlas · Groupe 3 · ESITH</span><span>{n} / 12</span></div>'

bA, bB, bT = bil.loc["Offre A"], bil.loc["Offre B"], bil.loc["Campagne (A + B)"]
pv2, pp = proj.iloc[0], proj.iloc[1]

slides = []
# 1 couverture
slides.append(f"""<div class="s cover">
<div class="k" style="color:#B9D46A">ESITH · Analyse de la performance · Projet de groupe · Objectif A</div>
<h1>« Réveil Atlas » : la campagne a-t-elle marché, rapporte-t-elle, et pour qui ?</h1>
<p style="margin-top:26px">Comité de direction Maison Atlas · 13 novembre 2026</p>
<p style="margin-top:70px;font-size:18px">Groupe 3 : ADDIHAMID Ikram · AIT BENDRA Asma · EL MAQHOR Salma · TADJAOUI Saad</p>
<p class="small" style="color:#9DB8CA;margin-top:8px">Encadrant : Achraf Ballari</p></div>""")
# 2 question
slides.append(f"""<div class="s"><div class="k">1 · La question</div>
<h1>1 client sur 4 n'achète plus. Deux offres pour le réveiller ont été testées le 8 septembre.</h1>
<div class="row"><div class="col">
<h2>Le dispositif : un vrai test A/B</h2>
<p>5 060 clients sans achat depuis ≥ 120 jours, <b>tirés au sort</b> :</p>
<table style="margin:10px 0 14px"><tr><th>Groupe</th><th class="n">Part</th><th>Ce qu'il reçoit</th></tr>
<tr><td><span class="tag">A</span>Offre A</td><td class="n">40 %</td><td>20 % de remise (REVEIL20)</td></tr>
<tr><td><span class="tag" style="background:#7FA11A">B</span>Offre B</td><td class="n">40 %</td><td>Livraison offerte + sélection perso (LIVRAISON0)</td></tr>
<tr><td><span class="tag" style="background:#9AA5AD">T</span>Témoin</td><td class="n">20 %</td><td>Rien : ce qui se serait passé sans nous</td></tr></table>
<p class="small">Mesure sur 30 jours : du 08/09 au 07/10/2026.</p></div>
<div class="col"><h2>Les 3 questions du comité</h2>
<div class="box b" style="margin-bottom:12px"><p><b>1. Est-ce que ça a marché ?</b> Plus de clients reviennent-ils qu'avec le témoin ?</p></div>
<div class="box b" style="margin-bottom:12px"><p><b>2. Est-ce que ça rapporte ?</b> En dirhams, après remises, livraison, messages et création.</p></div>
<div class="box b"><p><b>3. Que fait-on, et pour qui ?</b> Étendre, modifier puis retester, ou arrêter.</p></div>
</div></div>{foot(2)}</div>""")
# 3 données
rows = "".join(f"<tr><td>{r.defaut}</td><td>{r.table_concernee}</td><td class='n'>{r.lignes}</td><td>{r.action}</td></tr>" for r in q.itertuples() if not r.defaut.startswith(("Code promo", "« ouvert")))
slides.append(f"""<div class="s"><div class="k">2 · Les données</div>
<h1>La base n'était pas propre : 79 commandes et 280 lignes retirées avant tout calcul.</h1>
<table>{"<tr><th>Défaut trouvé</th><th>Table</th><th class='n'>Lignes</th><th>Ce qu'on a fait</th></tr>" + rows}</table>
<div class="row" style="margin-top:16px"><div class="col box"><p><b>10 tables, 14 mois</b> (01/09/2025 → 25/10/2026). Après nettoyage, toutes les clés sont uniques et toutes les relations retrouvent leur dimension.</p></div>
<div class="col box"><p><b>Gardé volontairement :</b> 6 paires de commandes du même client le même jour, avec des produits différents. Ce sont de vrais achats, pas des doublons.</p></div></div>{foot(3)}</div>""")
# 4 cadre
slides.append(f"""<div class="s"><div class="k">3 · Le cadre de mesure</div>
<h1>On juge sur une seule métrique décidée à l'avance, avec deux garde-fous.</h1>
<div class="box b" style="margin-bottom:16px"><p><b>Hypothèse.</b> Si on envoie aux endormis (≥ 120 j) une offre de retour, alors leur taux de réachat à 30 jours dépasse celui du témoin d'au moins 4 points, parce que l'offre leur donne une raison de revenir, sans détruire la marge.</p></div>
<div class="row"><div class="col">
<h2>Arbre d'indicateurs</h2>
<p style="font-family:Consolas,monospace;font-size:17px;line-height:1.7;white-space:pre;background:#F3F6F8;border-radius:10px;padding:14px 18px">CA net (80,3 M MAD sur 12 mois)
 = Clients actifs  ×  Fréquence  ×  Panier moyen
     17 201            5,8          807 MAD
     │
     └─ clients réactivés  ◄ Réveil Atlas agit ici
        (5 664 endormis au 07/09)</p></div>
<div class="col"><table><tr><th></th><th>Indicateur (population : les 5 060 tirés au sort)</th></tr>
<tr><td><b>Primaire</b></td><td><b>Taux de réachat à 30 j</b> : clients avec ≥ 1 commande valide ÷ clients du groupe, ouvert ou pas (intention de traiter)</td></tr>
<tr><td style="white-space:nowrap">Garde-fou 1</td><td><b>Marge nette par client ciblé</b> : marge après retours − coût du message</td></tr>
<tr><td style="white-space:nowrap">Garde-fou 2</td><td><b>Taux de désabonnement</b></td></tr></table>
<p class="small" style="margin-top:10px">Comparer les seuls clients qui ont ouvert le message au témoin serait un biais de sélection : on compare des groupes entiers.</p></div></div>{foot(4)}</div>""")
# 5 clients
slides.append(f"""<div class="s"><div class="k">4 · Les clients</div>
<h1>Un tiers des acheteurs est endormi, et ce ne sont pas de petits clients.</h1>
<div class="kpis"><div class="kpi"><b>80,3 M</b><span>CA net 12 mois (MAD)</span></div><div class="kpi"><b>17 201</b><span>clients actifs</span></div>
<div class="kpi"><b>807 MAD</b><span>panier moyen</span></div><div class="kpi r"><b>5 664</b><span>endormis au 07/09 (≥ 120 j)</span></div></div>
<div class="row"><div class="col" style="flex:1.1"><img class="full" src="{img('rfm.png')}"></div>
<div class="col"><h2>Segments RFM au 07/09/2026</h2><ul>
<li><b>Champions</b> (31 %) : 11 commandes par an, l'essentiel du CA.</li>
<li><b>Endormis à forte valeur</b> : 1 516 clients, ~5 900 MAD dépensés avant de partir.</li>
<li>Panier moyen des endormis : <b>1 040 MAD</b> (880 MAD pour l'ensemble des acheteurs), mais 2,7 commandes seulement.</li></ul></div></div>{foot(5)}</div>""")
# 6 segments endormis
slides.append(f"""<div class="s"><div class="k">4 · Les clients</div>
<h1>Quatre profils d'endormis, et plus d'un tiers est parti depuis plus de 9 mois.</h1>
<img class="full" src="{img('endormis.png')}" style="margin-bottom:12px">
<div class="row"><div class="col box"><p><b>Anciens bons clients</b> : 4 commandes, 4 300 MAD, sans l'appli.</p></div>
<div class="col box"><p><b>Connectés à l'appli</b> : 78 % des achats en ligne.</p></div>
<div class="col box"><p><b>Petits acheteurs occasionnels</b> : 1 commande, ~350 MAD.</p></div>
<div class="col box r"><p><b>Perdus de longue date</b> : ~300 jours sans achat.</p></div></div>
<p class="small" style="margin-top:8px">k-means sur 6 variables standardisées (récence, fréquence, montant, panier, part en ligne, appli), k = 4.</p>{foot(6)}</div>""")
# 7 tirage + entonnoir
slides.append(f"""<div class="s"><div class="k">5 · Le résultat et sa fiabilité</div>
<h1>Le tirage au sort est propre : le témoin est un bon contrefactuel.</h1>
<div class="row"><div class="col"><h2>Vérifié avant de regarder les résultats</h2><ul>
<li>Effectifs <b>2 025 / 2 025 / 1 010</b> : exactement 40/40/20 (χ², p = 0,998).</li>
<li>Avant la campagne, mêmes récence, historique d'achat, âge, canaux et appli : tous les écarts standardisés sont &lt; 0,1.</li>
<li>Aucun client actif dans la cible (récence minimale de 120 jours).</li>
<li>Aucun code utilisé par le témoin : pas de contamination.</li></ul>
<div class="box" style="margin-top:12px"><p>Sans le témoin, on aurait cru à un effet de 18 % de réachat. En réalité, <b>12 % des endormis reviennent seuls</b>.</p></div></div>
<div class="col"><h2>Entonnoir des messages</h2><img class="full" src="{img('entonnoir.png')}">
<p class="small">L'entonnoir décrit, il ne mesure pas l'effet : une partie des acheteurs serait revenue sans message.</p></div></div>{foot(7)}</div>""")
# 8 résultat
slides.append(f"""<div class="s"><div class="k">5 · Le résultat et sa fiabilité</div>
<h1>Les deux offres réveillent des clients, mais seule B gagne de l'argent de façon prouvée.</h1>
<img class="full" src="{img('resultats.png')}" style="height:232px;width:auto;margin:0 auto 4px">
<img class="full" src="{img('forest.png')}" style="height:232px;width:auto;margin:0 auto">
<p class="small" style="text-align:center">Écart avec le témoin, intervalle de confiance à 95 % : si la barre touche le 0, ce n'est pas concluant.</p>{foot(8)}</div>""")
# 9 garde-fous
slides.append(f"""<div class="s"><div class="k">5 · Le résultat et sa fiabilité</div>
<h1>Significatif ne veut pas dire rentable : A fait revenir plus de monde, mais B rapporte plus.</h1>
<table><tr><th>vs témoin</th><th class="n">Réachat 30 j</th><th class="n">Marge nette / client</th><th class="n">Désabonnement</th><th class="n">Taux de retour</th><th class="n">Panier</th></tr>
<tr><td><b>Offre A</b> (−20 %)</td><td class="n">{sg(rA.ecart, 1)} pts {ic(rA)}<br><span class="small">{pv(rA.p_value)}</span></td><td class="n">{sg(mA.ecart, 1)} MAD {ic(mA)}<br><span class="small">{pv(mA.p_value)} : pas concluant</span></td><td class="n">1,3 %</td><td class="n">9 %</td><td class="n">904 MAD</td></tr>
<tr><td><b>Offre B</b> (livraison)</td><td class="n">{sg(rB.ecart, 1)} pts {ic(rB)}<br><span class="small">{pv(rB.p_value)}</span></td><td class="n"><b>{sg(mB.ecart, 1)} MAD {ic(mB)}</b><br><span class="small">{pv(mB.p_value)} : significatif</span></td><td class="n">0,5 %</td><td class="n">6 %</td><td class="n">1 054 MAD</td></tr>
<tr><td>Témoin</td><td class="n">12,1 %</td><td class="n">54 MAD</td><td class="n">0 %</td><td class="n">5 %</td><td class="n">1 013 MAD</td></tr></table>
<div class="row" style="margin-top:18px"><div class="col box r"><p><b>Offre A</b> : la remise de 20 % est donnée aussi à ceux qui seraient revenus seuls. Le panier baisse, les retours montent, les désabonnements doublent.</p></div>
<div class="col box v"><p><b>B bat A sur la marge</b> : {sg(-mAB.ecart, 1)} MAD par client [{sg(-mAB.ic_haut, 1)} ; {sg(-mAB.ic_bas, 1)}], {pv(mAB.p_value)}. Sur le réachat, A et B ne se départagent pas (p = 0,13).</p></div></div>
<p class="small" style="margin-top:12px">Pièges évités : intention de traiter, une seule métrique primaire fixée avant, fenêtre fixe de 30 j, effectifs vérifiés. Les retours de début octobre, pas encore tous arrivés, sont estimés. Après le 07/10, les trois groupes rachètent au même rythme : l'effet dure le temps de l'offre.</p>{foot(9)}</div>""")
# 10 pour qui
slides.append(f"""<div class="s"><div class="k">6 · Pour qui ça marche</div>
<h1>L'offre ne marche que sur les endormis récents : au-delà de 270 jours, plus rien.</h1>
<img class="full" src="{img('uplift_recence.png')}" style="height:300px;width:auto;margin:0 auto 10px">
<div class="row"><div class="col box v"><p><b>Cible recommandée : endormis de 120 à 270 j joignables par email</b> (2 939 clients, 58 %). Avec l'offre B : <b>+8 pts de réachat [+4 ; +11]</b> et <b>+42 MAD de marge par client [+20 ; +64]</b>.</p></div>
<div class="col box r"><p><b>Ne plus contacter avec une offre payante :</b> 271 jours et plus, et les clients joignables seulement par SMS. Aucun effet mesurable, et le SMS coûte 4 fois plus cher qu'un email.</p></div></div>
<p class="small" style="margin-top:8px">Cible trouvée en lisant les résultats par segment : c'est une hypothèse forte, à confirmer par le prochain test.</p>{foot(10)}</div>""")
# 11 décision
slides.append(f"""<div class="s"><div class="k">7 · La décision et le bilan</div>
<h1>Bilan : la campagne rapporte {fr(bT.gain_net / 1000)} k MAD nets, presque entièrement grâce à B.</h1>
<div class="row"><div class="col" style="flex:1.15"><img class="full" src="{img('bilan.png')}" style="height:250px;width:auto">
<table style="margin-top:6px;font-size:14px"><tr><th>MAD</th><th class="n">Offre A</th><th class="n">Offre B</th></tr>
<tr><td>Marge incrémentale (déjà nette des remises et de la livraison)</td><td class="n">{fr(bA.marge_incrementale_avant_couts)}</td><td class="n">{fr(bB.marge_incrementale_avant_couts)}</td></tr>
<tr><td>dont remises accordées</td><td class="n">{fr(bA.remises)}</td><td class="n">{fr(bB.remises)}</td></tr>
<tr><td>− messages − création (25 000 partagés)</td><td class="n">−{fr(bA.cout_messages + bA.creation)}</td><td class="n">−{fr(bB.cout_messages + bB.creation)}</td></tr>
<tr><td><b>Gain net</b></td><td class="n"><b>{fr(bA.gain_net)}</b></td><td class="n"><b>{fr(bB.gain_net)}</b></td></tr>
<tr><td>Coût par client réellement réveillé</td><td class="n">~590</td><td class="n">~150</td></tr></table></div>
<div class="col"><div class="verdict">Garder l'offre B, arrêter l'offre A, et réserver B aux endormis de 120 à 270 jours joignables par email, avec un témoin de 10 %.</div>
<h2 style="margin-top:18px">Si on l'étend (offre B, cible recommandée)</h2><ul>
<li>Vague 2 sur le stock actuel ({fr(pv2.clients)} clients) : <b>~{fr(pv2.gain_net / 1000)} k MAD nets</b>.</li>
<li>Programme permanent, un email au 120ᵉ jour (~{fr(pp.clients)} clients par an) : <b>~{fr(pp.gain_net / 1000)} k MAD par an</b>, fourchette de {fr((pp.fourchette_basse - pp.creation) / 1000)} à {fr((pp.fourchette_haute - pp.creation) / 1000)} k MAD.</li></ul></div></div>{foot(11)}</div>""")
# 12 limites + démo
slides.append(f"""<div class="s"><div class="k">7 · Limites et prochain test</div>
<h1>Ce qu'on ne sait pas encore, et comment le vérifier.</h1>
<div class="row"><div class="col"><h2>Limites</h2><ul>
<li>La marge par client est très dispersée : les fourchettes en dirhams sont larges.</li>
<li>La cible a été trouvée après coup, en lisant par segment : à confirmer.</li>
<li>L'effet ne dure pas au-delà de l'offre (pas de réachat supplémentaire après le 07/10).</li>
<li>Les retours de début octobre sont estimés (taux historique de 6,2 %).</li>
<li>Le test n'avait pas assez de monde pour départager A et B sur le réachat.</li></ul></div>
<div class="col"><h2>Le prochain test</h2><div class="box b"><p>Sur la cible recommandée, tirage au sort :<br>
<b>B</b> (livraison offerte + sélection) · <b>B'</b> (sélection seule, sans livraison) · <b>témoin 10 %</b>.</p>
<p style="margin-top:8px">Métrique primaire : <b>marge nette par client à 30 j</b>. Garde-fous : désabonnement, retours. ~2 000 clients par groupe, en cumulant les vagues mensuelles. Il dira si c'est la livraison ou la sélection qui fait revenir.</p></div>
<h2 style="margin-top:18px">Démonstration du tableau de bord</h2>
<p>4 pages : Vue d'ensemble · Clients et segments · Résultats de la campagne · Recommandation. Filtres par région, segment, canal et cible.</p></div></div>{foot(12)}</div>""")

html = f"<!doctype html><html lang='fr'><head><meta charset='utf-8'><title>G3 soutenance</title><style>{CSS}</style></head><body>{''.join(slides)}</body></html>"
(ROOT / "build" / "soutenance.html").write_text(html, encoding="utf-8")

# ---- note de décision (1 page A4)
note = f"""<!doctype html><html lang='fr'><head><meta charset='utf-8'><title>G3 décision</title><style>
@page {{ size: A4; margin: 14mm 15mm }} * {{ box-sizing: border-box; margin: 0; padding: 0 }}
body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #1F2A33; font-size: 10.6pt; line-height: 1.38; -webkit-print-color-adjust: exact; print-color-adjust: exact }}
h1 {{ font-size: 17pt; color: #105B85; margin-bottom: 2px }} .sub {{ color: #6B7884; font-size: 9pt; margin-bottom: 10px }}
h2 {{ font-size: 11.5pt; color: #105B85; margin: 10px 0 4px; text-transform: uppercase; letter-spacing: .04em }}
.verdict {{ background: #7FA11A; color: #fff; border-radius: 8px; padding: 10px 14px; font-size: 12.2pt; font-weight: 600 }}
table {{ border-collapse: collapse; width: 100%; font-size: 9.6pt; margin-top: 4px }} th {{ background: #105B85; color: #fff; text-align: left; padding: 4px 7px }}
td {{ padding: 3.5px 7px; border-bottom: 1px solid #E3E8EC }} .n {{ text-align: right }}
ul {{ padding-left: 16px }} li {{ margin-bottom: 2px }} .row {{ display: flex; gap: 14px }} .col {{ flex: 1 }}
.kpis {{ display: flex; gap: 8px; margin: 6px 0 }} .kpi {{ flex: 1; background: #F1F5F8; border-radius: 6px; padding: 6px 8px }}
.kpi b {{ display: block; font-size: 15pt; color: #105B85 }} .kpi span {{ font-size: 8.4pt; color: #55636E }} .kpi.v b {{ color: #5E7A0E }}
.foot {{ margin-top: 10px; font-size: 8pt; color: #8A96A0; border-top: 1px solid #E3E8EC; padding-top: 4px }}
</style></head><body>
<h1>Réveil Atlas : note de décision pour le comité</h1>
<div class="sub">Maison Atlas · Groupe 3 (ADDIHAMID I., AIT BENDRA A., EL MAQHOR S., TADJAOUI S.) · ESITH · 13/11/2026</div>
<h2>La question</h2>
<p>Le 08/09/2026, les 5 060 clients sans achat depuis ≥ 120 jours ont été tirés au sort : <b>offre A</b>, 20 % de remise (40 %) ; <b>offre B</b>, livraison offerte + sélection personnalisée (40 %) ; <b>témoin</b> sans message (20 %). La campagne a-t-elle fait revenir des clients ? Rapporte-t-elle ? Que faire maintenant, et pour qui ?</p>
<h2>La décision</h2>
<div class="verdict">Garder l'offre B, arrêter l'offre A, et réserver B aux endormis de 120 à 270 jours joignables par email, en gardant un témoin de 10 % pour confirmer.</div>
<h2>Le résultat (30 jours, tous les clients tirés au sort, ouvert ou non)</h2>
<div class="kpis"><div class="kpi"><b>12,1 %</b><span>reviennent sans message (témoin)</span></div>
<div class="kpi"><b>{sg(rA.ecart, 1)} pts</b><span>réachat offre A {ic(rA)}, {pv(rA.p_value)}</span></div>
<div class="kpi"><b>{sg(rB.ecart, 1)} pts</b><span>réachat offre B {ic(rB)}, {pv(rB.p_value)}</span></div>
<div class="kpi v"><b>{sg(mB.ecart, 0)} MAD</b><span>marge nette / client, offre B {ic(mB, 0)}</span></div></div>
<p>Les deux offres font revenir des clients, et l'effet est réel. Mais <b>seule B augmente la marge de façon prouvée</b>. L'offre A fait {sg(mA.ecart, 0)} MAD par client, fourchette {ic(mA, 0)} : pas concluant. A donne sa remise de 20 % aussi aux clients qui seraient revenus seuls. Son panier baisse (904 contre 1 013 MAD), ses retours montent (9 % contre 5 %) et ses désabonnements doublent (1,3 % contre 0,5 %). B bat A sur la marge : {sg(-mAB.ecart, 0)} MAD par client, {pv(mAB.p_value)}.</p>
<h2>Les chiffres clés en dirhams</h2>
<table><tr><th></th><th class="n">Offre A</th><th class="n">Offre B</th><th class="n">Total</th></tr>
<tr><td>Clients en plus qui achètent (vs témoin)</td><td class="n">{fr(bA.acheteurs_en_plus)}</td><td class="n">{fr(bB.acheteurs_en_plus)}</td><td class="n">{fr(bT.acheteurs_en_plus)}</td></tr>
<tr><td>Marge incrémentale (nette de remises, livraison, retours)</td><td class="n">{fr(bA.marge_incrementale_avant_couts)}</td><td class="n">{fr(bB.marge_incrementale_avant_couts)}</td><td class="n">{fr(bT.marge_incrementale_avant_couts)}</td></tr>
<tr><td>dont remises accordées</td><td class="n">{fr(bA.remises)}</td><td class="n">{fr(bB.remises)}</td><td class="n">{fr(bT.remises)}</td></tr>
<tr><td>Messages + création (25 000 MAD partagés)</td><td class="n">−{fr(bA.cout_messages + bA.creation)}</td><td class="n">−{fr(bB.cout_messages + bB.creation)}</td><td class="n">−{fr(bT.cout_messages + bT.creation)}</td></tr>
<tr><td><b>Gain net de la campagne</b></td><td class="n"><b>{fr(bA.gain_net)}</b></td><td class="n"><b>{fr(bB.gain_net)}</b></td><td class="n"><b>{fr(bT.gain_net)}</b></td></tr>
<tr><td>Coût par client réellement réveillé</td><td class="n">~590</td><td class="n">~150</td><td></td></tr></table>
<div class="row"><div class="col"><h2>Pour qui</h2><ul>
<li><b>120 à 270 jours, joignables par email</b> (2 939 clients) : avec B, +8 pts de réachat [+4 ; +11] et +42 MAD par client [+20 ; +64].</li>
<li><b>271 jours et plus, ou SMS seulement</b> : aucun effet mesurable. On ne les contacte plus avec une offre payante.</li></ul>
<h2>Si on étend B à la cible</h2><ul>
<li>Vague 2 : ~{fr(pv2.gain_net / 1000)} k MAD nets.</li>
<li>Email automatique au 120ᵉ jour : ~{fr(pp.gain_net / 1000)} k MAD par an, fourchette de {fr((pp.fourchette_basse - pp.creation) / 1000)} à {fr((pp.fourchette_haute - pp.creation) / 1000)} k.</li></ul></div>
<div class="col"><h2>Limites</h2><ul>
<li>Les fourchettes en dirhams sont larges : la marge par client est très dispersée.</li>
<li>La cible a été identifiée après coup : elle reste à confirmer.</li>
<li>L'effet s'arrête avec l'offre ; les retours de début octobre sont estimés.</li></ul>
<h2>Prochain test</h2>
<p>Sur la cible : B contre B' (sélection seule, sans livraison offerte) contre témoin 10 %. Métrique primaire : marge nette à 30 jours, avec ~2 000 clients par groupe.</p></div></div>
<div class="foot">Sources : base Maison Atlas nettoyée (doublons et commandes de test retirés), notebook G3_notebook.ipynb, tableau de bord G3_dashboard. Fourchettes à 95 %.</div>
</body></html>"""
(ROOT / "build" / "decision.html").write_text(note, encoding="utf-8")

for src, dst in [("soutenance.html", "G3_soutenance.pdf"), ("decision.html", "G3_decision.pdf")]:
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={ROOT / 'reports' / dst}",
                    (ROOT / "build" / src).as_uri()], check=True, timeout=120)
    print("ok", dst)

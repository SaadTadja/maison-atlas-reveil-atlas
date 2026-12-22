// Version PowerPoint (éditable) du support de soutenance G3 : texte et tableaux natifs, graphiques en images
const pptxgen = require("pptxgenjs");
const path = require("path");
const FIG = path.join(__dirname, "..", "..", "docs", "figures");
const OUT = path.join(__dirname, "..", "..", "reports", "G3_soutenance.pptx");

const BLEU = "105B85", VERT = "7FA11A", ROUGE = "C04A22", ENCRE = "1F2A33", GRIS = "55636E";
const FOND = "F3F6F8", FV = "EEF4E1", FR = "FBEAE3", FB = "E5EEF4";
const F = "Calibri";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.title = "Réveil Atlas - Groupe 3";
pres.author = "Groupe 3 ESITH";

pres.defineSlideMaster({
  title: "CONTENU",
  background: { color: "FFFFFF" },
  objects: [
    { line: { x: 0.67, y: 7.0, w: 12.0, h: 0, line: { color: "E3E8EC", width: 0.75 } } },
    { text: { text: "Maison Atlas · Réveil Atlas · Groupe 3 · ESITH", options: { x: 0.67, y: 7.03, w: 8, h: 0.3, fontFace: F, fontSize: 10, color: "8A96A0", margin: 0 } } },
  ],
  slideNumber: { x: 12.0, y: 7.03, w: 0.67, h: 0.3, fontFace: F, fontSize: 10, color: "8A96A0", align: "right" },
});

const img = (n) => path.join(FIG, n);
function head(s, kicker, title) {
  s.addText(kicker.toUpperCase(), { x: 0.67, y: 0.42, w: 12, h: 0.3, fontFace: F, fontSize: 13, bold: true, color: VERT, charSpacing: 1, margin: 0, isTextBox: true });
  s.addText(title, { x: 0.67, y: 0.72, w: 12, h: 1.05, fontFace: F, fontSize: 28, bold: true, color: BLEU, valign: "top", margin: 0, isTextBox: true });
}
function box(s, x, y, w, h, fill, runs, size = 15) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill }, rectRadius: 0.1 });
  s.addText(runs, { x: x + 0.15, y: y + 0.08, w: w - 0.3, h: h - 0.16, fontFace: F, fontSize: size, color: ENCRE, valign: "middle", margin: 0, isTextBox: true });
}
const b = (t) => ({ text: t, options: { bold: true } });
const t = (t) => ({ text: t });
function bullets(s, items, x, y, w, h, size = 16) {
  s.addText(items.map((it, i) => ({ text: Array.isArray(it) ? it.map(r => r.text).join("") : it, options: { bullet: true, breakLine: i < items.length - 1, paraSpaceAfter: 6 } })),
    { x, y, w, h, fontFace: F, fontSize: size, color: ENCRE, valign: "top", margin: 0, isTextBox: true });
}
function richBullets(s, items, x, y, w, h, size = 16) {
  const runs = [];
  items.forEach((it, i) => {
    it.forEach((r, j) => runs.push({ text: r.text, options: { ...(r.options || {}), ...(j === 0 ? { bullet: true } : {}), ...(j === it.length - 1 && i < items.length - 1 ? { breakLine: true } : {}), paraSpaceAfter: 6 } }));
  });
  s.addText(runs, { x, y, w, h, fontFace: F, fontSize: size, color: ENCRE, valign: "top", margin: 0, isTextBox: true });
}
const H = (txt) => ({ text: txt, options: { bold: true, color: "FFFFFF", fill: { color: BLEU } } });
function table(s, rows, x, y, w, colW, size = 13) {
  s.addTable(rows, { x, y, w, colW, fontFace: F, fontSize: size, color: ENCRE, border: { type: "solid", pt: 0.5, color: "E3E8EC" }, margin: 0.06, valign: "middle" });
}
const R = (v) => ({ text: v, options: { align: "right" } });

// 1 ─ couverture
let s = pres.addSlide();
s.background = { color: "0B3F5C" };
s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 13.333, h: 7.5, fill: { color: BLEU } });
s.addText("ESITH · ANALYSE DE LA PERFORMANCE · PROJET DE GROUPE · OBJECTIF A", { x: 0.83, y: 0.95, w: 11.5, h: 0.4, fontFace: F, fontSize: 14, bold: true, color: "B9D46A", charSpacing: 1, margin: 0, isTextBox: true });
s.addText("« Réveil Atlas » : la campagne a-t-elle marché, rapporte-t-elle, et pour qui ?", { x: 0.83, y: 1.5, w: 10.8, h: 2.0, fontFace: F, fontSize: 40, bold: true, color: "FFFFFF", valign: "top", margin: 0, isTextBox: true });
s.addText("Comité de direction Maison Atlas · 13 novembre 2026", { x: 0.83, y: 3.75, w: 10, h: 0.45, fontFace: F, fontSize: 20, color: "D5E3EC", margin: 0, isTextBox: true });
s.addText("Groupe 3 : ADDIHAMID Ikram · AIT BENDRA Asma · EL MAQHOR Salma · TADJAOUI Saad", { x: 0.83, y: 5.45, w: 11, h: 0.4, fontFace: F, fontSize: 18, color: "FFFFFF", margin: 0, isTextBox: true });
s.addText("Encadrant : Achraf Ballari", { x: 0.83, y: 5.9, w: 6, h: 0.35, fontFace: F, fontSize: 14, color: "9DB8CA", margin: 0, isTextBox: true });
s.addNotes("Présentation du groupe et du sujet : objectif A, la campagne de réactivation Réveil Atlas.");

// 2 ─ question
s = pres.addSlide({ masterName: "CONTENU" });
head(s, "1 · La question", "1 client sur 4 n'achète plus. Deux offres pour le réveiller ont été testées le 8 septembre");
s.addText("Le dispositif : un vrai test A/B", { x: 0.67, y: 1.95, w: 5.9, h: 0.4, fontFace: F, fontSize: 19, bold: true, color: BLEU, margin: 0, isTextBox: true });
s.addText([t("5 060 clients sans achat depuis ≥ 120 jours, "), b("tirés au sort"), t(" :")], { x: 0.67, y: 2.4, w: 5.9, h: 0.4, fontFace: F, fontSize: 16, color: ENCRE, margin: 0, isTextBox: true });
table(s, [[H("Groupe"), H("Part"), H("Ce qu'il reçoit")],
  ["Offre A", R("40 %"), "20 % de remise (REVEIL20)"],
  ["Offre B", R("40 %"), "Livraison offerte + sélection perso (LIVRAISON0)"],
  ["Témoin", R("20 %"), "Rien : ce qui se serait passé sans nous"]], 0.67, 2.9, 5.9, [1.2, 0.8, 3.9], 14);
s.addText("Mesure sur 30 jours : du 08/09 au 07/10/2026.", { x: 0.67, y: 4.75, w: 5.9, h: 0.35, fontFace: F, fontSize: 13, color: GRIS, margin: 0, isTextBox: true });
s.addText("Les 3 questions du comité", { x: 6.95, y: 1.95, w: 5.7, h: 0.4, fontFace: F, fontSize: 19, bold: true, color: BLEU, margin: 0, isTextBox: true });
box(s, 6.95, 2.45, 5.7, 0.95, FB, [b("1. Est-ce que ça a marché ? "), t("Plus de clients reviennent-ils qu'avec le témoin ?")]);
box(s, 6.95, 3.55, 5.7, 0.95, FB, [b("2. Est-ce que ça rapporte ? "), t("En dirhams, après remises, livraison, messages et création.")]);
box(s, 6.95, 4.65, 5.7, 0.95, FB, [b("3. Que fait-on, et pour qui ? "), t("Étendre, modifier puis retester, ou arrêter.")]);
s.addNotes("Le contexte : 1 client sur 4 n'achète plus. Le 8 septembre, les 5 060 clients endormis ont été tirés au sort en trois groupes. Le témoin est notre contrefactuel : ce qui se serait passé sans campagne. Nous répondons aux trois questions du comité.");

// 3 ─ données
s = pres.addSlide({ masterName: "CONTENU" });
head(s, "2 · Les données", "La base n'était pas propre : 79 commandes et 280 lignes retirées avant tout calcul");
table(s, [[H("Défaut trouvé"), H("Table"), H("Lignes"), H("Ce qu'on a fait")],
  ["Clients en double (copie exacte)", "dim_client", R("14"), "Supprimés"],
  ["Commandes en double (copie exacte)", "fact_commandes", R("45"), "Supprimées"],
  ["Lignes de commande en double", "fact_lignes_commande", R("260"), "Supprimées"],
  ["Commandes de test (client 0, code TEST, prix 1 MAD)", "fact_commandes", R("20"), "Supprimées (pas de vrais clients)"],
  ["Lignes des commandes de test", "fact_lignes_commande", R("20"), "Supprimées"],
  ["Âge impossible (0, 117, 150 ans)", "dim_client", R("9"), "Mis à vide (inconnu), pas inventé"],
  ["Âge non renseigné", "dim_client", R("380"), "Gardé vide ; médiane seulement pour le k-means"],
  ["Ville saisie de plusieurs façons (Casa, CASABLANCA…)", "dim_client", R("386"), "Harmonisée (27 → 15 villes)"],
  ["Retours encore incomplets (commandes après le 01/10)", "fact_retours", R("-"), "Signalé ; marge corrigée"]], 0.67, 1.9, 12, [4.6, 2.4, 0.9, 4.1], 13);
box(s, 0.67, 5.85, 5.85, 0.95, FOND, [b("10 tables, 14 mois. "), t("Après nettoyage, toutes les clés sont uniques et toutes les relations retrouvent leur dimension.")], 14);
box(s, 6.82, 5.85, 5.85, 0.95, FOND, [b("Gardé volontairement : "), t("6 paires de commandes du même client le même jour, avec des produits différents : de vrais achats.")], 14);
s.addNotes("On a vérifié l'unicité des clés et cherché les défauts. Les doublons et les 20 commandes de test (client 0, code TEST, articles à 1 MAD) ont été retirés. Les âges impossibles sont mis à vide plutôt qu'inventés. Les retours de début octobre ne sont pas encore tous arrivés : on en tient compte dans la marge.");

// 4 ─ cadre de mesure
s = pres.addSlide({ masterName: "CONTENU" });
head(s, "3 · Le cadre de mesure", "On juge sur une seule métrique décidée à l'avance, avec deux garde-fous");
box(s, 0.67, 1.85, 12, 0.9, FB, [b("Hypothèse. "), t("Si on envoie aux endormis (≥ 120 j) une offre de retour, alors leur taux de réachat à 30 jours dépasse celui du témoin d'au moins 4 points, parce que l'offre leur donne une raison de revenir, sans détruire la marge.")], 15);
s.addText("Arbre d'indicateurs", { x: 0.67, y: 3.0, w: 5.6, h: 0.4, fontFace: F, fontSize: 19, bold: true, color: BLEU, margin: 0, isTextBox: true });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.67, y: 3.5, w: 5.6, h: 2.6, fill: { color: FOND }, line: { color: FOND }, rectRadius: 0.1 });
s.addText("CA net (80,3 M MAD sur 12 mois)\n = Clients actifs  ×  Fréquence  ×  Panier\n     17 201          5,8         807 MAD\n     │\n     └─ clients réactivés  ◄ Réveil Atlas\n        (5 664 endormis au 07/09)",
  { x: 0.85, y: 3.6, w: 5.3, h: 2.4, fontFace: "Courier New", fontSize: 14, color: ENCRE, valign: "top", margin: 0, isTextBox: true });
table(s, [[H(""), H("Indicateur (les 5 060 clients tirés au sort)")],
  [{ text: "Primaire", options: { bold: true } }, [b("Taux de réachat à 30 j"), t(" : clients avec ≥ 1 commande ÷ clients du groupe, ouvert ou pas (intention de traiter)")]],
  ["Garde-fou 1", [b("Marge nette par client ciblé"), t(" : marge après retours − coût du message")]],
  ["Garde-fou 2", [b("Taux de désabonnement")]]].map(r => r.map(c => Array.isArray(c) ? { text: c } : c)), 6.6, 3.0, 6.07, [1.35, 4.72], 14);
s.addText("Comparer les seuls clients qui ont ouvert le message au témoin serait un biais de sélection : on compare des groupes entiers.", { x: 6.6, y: 5.45, w: 6.07, h: 0.65, fontFace: F, fontSize: 13, color: GRIS, margin: 0, isTextBox: true });
s.addNotes("Notre hypothèse et notre arbre : CA = clients actifs × fréquence × panier. Réveil Atlas agit sur les clients actifs. Une seule métrique primaire, le taux de réachat à 30 jours, en intention de traiter. Deux garde-fous : la marge nette par client et les désabonnements.");

// 5 ─ clients
s = pres.addSlide({ masterName: "CONTENU" });
head(s, "4 · Les clients", "Un tiers des acheteurs est endormi, et ce ne sont pas de petits clients");
[["80,3 M", "CA net 12 mois (MAD)", BLEU], ["17 201", "clients actifs", BLEU], ["807 MAD", "panier moyen", BLEU], ["5 664", "endormis au 07/09 (≥ 120 j)", ROUGE]].forEach((k, i) => {
  const x = 0.67 + i * 3.06;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.85, w: 2.85, h: 1.1, fill: { color: FOND }, line: { color: FOND }, rectRadius: 0.1 });
  s.addText([{ text: k[0], options: { fontSize: 30, bold: true, color: k[2], breakLine: true } }, { text: k[1], options: { fontSize: 13, color: GRIS } }], { x: x + 0.18, y: 1.9, w: 2.5, h: 1.0, fontFace: F, valign: "middle", margin: 0, isTextBox: true });
});
s.addImage({ path: img("rfm.png"), altText: "Clients par segment RFM", x: 0.67, y: 3.2, w: 6.2, h: 3.6, sizing: { type: "contain", w: 6.2, h: 3.6 } });
s.addText("Segments RFM au 07/09/2026", { x: 7.2, y: 3.25, w: 5.5, h: 0.4, fontFace: F, fontSize: 19, bold: true, color: BLEU, margin: 0, isTextBox: true });
richBullets(s, [[b("Champions"), t(" (31 %) : 11 commandes par an, l'essentiel du CA.")],
  [b("Endormis à forte valeur"), t(" : 1 516 clients, ~5 900 MAD dépensés avant de partir.")],
  [t("Panier moyen des endormis : "), b("1 040 MAD"), t(" (880 MAD pour l'ensemble), mais 2,7 commandes seulement.")]], 7.2, 3.8, 5.5, 2.9, 16);
s.addNotes("80 millions de CA, 17 200 clients actifs. Au 07/09, 5 664 clients sont endormis : un tiers des acheteurs. Ce ne sont pas de petits clients : leur panier est même plus élevé, mais ils achètent deux fois moins souvent.");

// 6 ─ segments des endormis
s = pres.addSlide({ masterName: "CONTENU" });
head(s, "4 · Les clients", "Quatre profils d'endormis, et plus d'un tiers est parti depuis plus de 9 mois");
s.addImage({ path: img("endormis.png"), altText: "Endormis par ancienneté et par segment k-means", x: 0.67, y: 1.8, w: 12, h: 3.6, sizing: { type: "contain", w: 12, h: 3.6 } });
[[FOND, "Anciens bons clients", " : 4 commandes, 4 300 MAD, sans l'appli."], [FOND, "Connectés à l'appli", " : 78 % des achats en ligne."],
 [FOND, "Petits acheteurs occasionnels", " : 1 commande, ~350 MAD."], [FR, "Perdus de longue date", " : ~300 jours sans achat."]].forEach((c, i) =>
  box(s, 0.67 + i * 3.06, 5.5, 2.85, 1.0, c[0], [b(c[1]), t(c[2])], 14));
s.addText("k-means sur 6 variables standardisées (récence, fréquence, montant, panier, part en ligne, appli), k = 4.", { x: 0.67, y: 6.6, w: 12, h: 0.3, fontFace: F, fontSize: 12, color: GRIS, margin: 0, isTextBox: true });
s.addNotes("Le k-means sur six variables standardisées donne quatre profils. Le coude s'adoucit vers k = 4 et la silhouette est plate : c'est un choix d'analyste pour rester lisible. Plus d'un tiers des endormis est parti depuis plus de 270 jours.");

// 7 ─ tirage + entonnoir
s = pres.addSlide({ masterName: "CONTENU" });
head(s, "5 · Le résultat et sa fiabilité", "Le tirage au sort est propre : le témoin est un bon contrefactuel");
s.addText("Vérifié avant de regarder les résultats", { x: 0.67, y: 1.9, w: 5.9, h: 0.4, fontFace: F, fontSize: 19, bold: true, color: BLEU, margin: 0, isTextBox: true });
richBullets(s, [[t("Effectifs "), b("2 025 / 2 025 / 1 010"), t(" : exactement 40/40/20 (χ², p = 0,998).")],
  [t("Avant la campagne, mêmes récence, historique d'achat, âge, canaux et appli : écarts standardisés < 0,1.")],
  [t("Aucun client actif dans la cible (récence minimale de 120 jours).")],
  [t("Aucun code utilisé par le témoin : pas de contamination.")]], 0.67, 2.4, 5.9, 2.7, 16);
box(s, 0.67, 5.3, 5.9, 1.2, FOND, [t("Sans le témoin, on aurait cru à 18 % de réachat dû à l'offre. En réalité, "), b("12 % des endormis reviennent seuls"), t(".")], 15);
s.addText("Entonnoir des messages", { x: 6.95, y: 1.9, w: 5.7, h: 0.4, fontFace: F, fontSize: 19, bold: true, color: BLEU, margin: 0, isTextBox: true });
s.addImage({ path: img("entonnoir.png"), altText: "Entonnoir des messages par offre", x: 6.95, y: 2.4, w: 5.7, h: 3.3, sizing: { type: "contain", w: 5.7, h: 3.3 } });
s.addText("L'entonnoir décrit, il ne mesure pas l'effet : une partie des acheteurs serait revenue sans message.", { x: 6.95, y: 5.85, w: 5.7, h: 0.6, fontFace: F, fontSize: 13, color: GRIS, margin: 0, isTextBox: true });
s.addNotes("Avant de lire les résultats, on vérifie le tirage : la répartition 40/40/20 est exacte et les groupes se ressemblaient avant la campagne. Le témoin est donc un contrefactuel crédible. Point clé : 12 % des endormis reviennent seuls, sans aucun message.");

// 8 ─ résultat
s = pres.addSlide({ masterName: "CONTENU" });
head(s, "5 · Le résultat et sa fiabilité", "Les deux offres réveillent des clients, mais seule B gagne de l'argent de façon prouvée");
s.addImage({ path: img("resultats.png"), altText: "Taux de réachat et marge nette par groupe", x: 2.0, y: 1.75, w: 9.3, h: 2.55, sizing: { type: "contain", w: 9.3, h: 2.55 } });
s.addImage({ path: img("forest.png"), altText: "Écarts avec le témoin et intervalles de confiance à 95 %", x: 1.3, y: 4.35, w: 10.7, h: 2.2, sizing: { type: "contain", w: 10.7, h: 2.2 } });
s.addText("Écart avec le témoin, intervalle de confiance à 95 % : si la barre touche le 0, ce n'est pas concluant.", { x: 0.67, y: 6.6, w: 12, h: 0.3, fontFace: F, fontSize: 12, color: GRIS, align: "center", margin: 0, isTextBox: true });
s.addNotes("En haut, les taux et les marges par groupe. En bas, les écarts avec leur fourchette : si la barre touche 0, on ne peut pas conclure. À gauche, les deux offres font revenir des clients : A +6,3 points, B +4,5 points. À droite, seule B gagne de la marge de façon prouvée : +21 MAD par client. A contre B : A rapporte 15 MAD de moins, et c'est prouvé.");

// 9 ─ significatif ≠ rentable
s = pres.addSlide({ masterName: "CONTENU" });
head(s, "5 · Le résultat et sa fiabilité", "Significatif ne veut pas dire rentable : A fait revenir plus de monde, mais B rapporte plus");
table(s, [[H("vs témoin"), H("Réachat 30 j"), H("Marge nette / client"), H("Désabonnement"), H("Taux de retour"), H("Panier")],
  [{ text: "Offre A (−20 %)", options: { bold: true } }, R("+6,3 pts [+3,6 ; +8,9]\np < 0,001"), R("+6,4 MAD [−8,2 ; +21,1]\np = 0,387 : pas concluant"), R("1,3 %"), R("9 %"), R("904 MAD")],
  [{ text: "Offre B (livraison)", options: { bold: true } }, R("+4,5 pts [+1,9 ; +7,0]\np = 0,001"), { text: "+21,2 MAD [+5,3 ; +37,2]\np = 0,009 : significatif", options: { align: "right", bold: true } }, R("0,5 %"), R("6 %"), R("1 054 MAD")],
  ["Témoin", R("12,1 %"), R("54 MAD"), R("0 %"), R("5 %"), R("1 013 MAD")]], 0.67, 1.9, 12, [2.2, 2.4, 2.9, 1.5, 1.5, 1.5], 14);
box(s, 0.67, 4.55, 5.85, 1.35, FR, [b("Offre A"), t(" : la remise de 20 % est donnée aussi à ceux qui seraient revenus seuls. Le panier baisse, les retours montent, les désabonnements doublent.")], 15);
box(s, 6.82, 4.55, 5.85, 1.35, FV, [b("B bat A sur la marge"), t(" : +14,8 MAD par client [+2,2 ; +27,4], p = 0,021. Sur le réachat, A et B ne se départagent pas (p = 0,13).")], 15);
s.addText("Pièges évités : intention de traiter, une seule métrique primaire fixée avant, fenêtre fixe de 30 j, effectifs vérifiés. Retours de début octobre estimés. Après le 07/10, les trois groupes rachètent au même rythme : l'effet dure le temps de l'offre.", { x: 0.67, y: 6.05, w: 12, h: 0.75, fontFace: F, fontSize: 13, color: GRIS, margin: 0, isTextBox: true });
s.addNotes("C'est le cœur du cours : significatif ne veut pas dire rentable. A est significative sur le réachat, mais sa marge n'est pas prouvée, car la remise de 20 % est offerte à des clients qui seraient revenus seuls. B gagne 21 MAD par client, avec moins de retours et de désabonnements.");

// 10 ─ pour qui
s = pres.addSlide({ masterName: "CONTENU" });
head(s, "6 · Pour qui ça marche", "L'offre ne marche que sur les endormis récents : au-delà de 270 jours, plus rien");
s.addImage({ path: img("uplift_recence.png"), altText: "Uplift du réachat et de la marge selon l'ancienneté", x: 1.3, y: 1.8, w: 10.7, h: 3.2, sizing: { type: "contain", w: 10.7, h: 3.2 } });
box(s, 0.67, 5.15, 5.85, 1.3, FV, [b("Cible recommandée : 120 à 270 j joignables par email"), t(" (2 939 clients, 58 %). Avec B : "), b("+8 pts de réachat [+4 ; +11]"), t(" et "), b("+42 MAD de marge par client [+20 ; +64]"), t(".")], 15);
box(s, 6.82, 5.15, 5.85, 1.3, FR, [b("Ne plus contacter avec une offre payante :"), t(" 271 jours et plus, et les clients joignables seulement par SMS. Aucun effet mesurable ; le SMS coûte 4 fois plus cher qu'un email.")], 15);
s.addText("Cible trouvée en lisant les résultats par segment : c'est une hypothèse forte, à confirmer par le prochain test.", { x: 0.67, y: 6.55, w: 12, h: 0.35, fontFace: F, fontSize: 12, color: GRIS, margin: 0, isTextBox: true });
s.addNotes("On sait que B marche en moyenne, mais une moyenne cache des écarts. On a cherché sur qui l'offre change vraiment quelque chose : c'est l'uplift.\n\nGraphique de gauche : chez les clients partis depuis 120 à 180 jours, l'effet est fort, +16 points avec A et +11 avec B. Entre 181 et 270 jours, environ +3 points. Au-delà de 270 jours, plus rien.\n\nGraphique de droite : B rapporte 51 MAD de plus par client chez les 120-180 jours, encore 24 MAD chez les 181-270 jours. Au-delà de 270 jours, la marge devient négative.\n\nCible recommandée : les endormis de 120 à 270 jours joignables par email, 2 939 clients. Avec B : +8 points de réachat et +42 MAD de marge par client, deux fois mieux que la moyenne.\n\nOn ne contacte plus les plus de 270 jours, ni les clients SMS seulement : aucun effet, et un SMS coûte 4 fois plus cher.\n\nHonnêteté : cette cible a été trouvée en lisant les résultats, c'est une hypothèse à confirmer.");

// 11 ─ bilan
s = pres.addSlide({ masterName: "CONTENU" });
head(s, "7 · La décision et le bilan", "Bilan : la campagne rapporte 31 k MAD nets, presque entièrement grâce à B");
s.addImage({ path: img("bilan.png"), altText: "Bilan économique par offre", x: 0.67, y: 1.8, w: 6.3, h: 2.75, sizing: { type: "contain", w: 6.3, h: 2.75 } });
table(s, [[H("MAD"), H("Offre A"), H("Offre B")],
  ["Marge incrémentale (nette des remises et de la livraison)", R("13 410"), R("43 386")],
  ["dont remises accordées", R("62 630"), R("0")],
  ["− messages − création (25 000 partagés)", R("−12 860"), R("−12 860")],
  [{ text: "Gain net", options: { bold: true } }, { text: "550", options: { bold: true, align: "right" } }, { text: "30 526", options: { bold: true, align: "right" } }],
  ["Coût par client réellement réveillé", R("~590"), R("~150")]], 0.67, 4.65, 6.3, [4.1, 1.1, 1.1], 13);
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.3, y: 1.85, w: 5.37, h: 1.55, fill: { color: VERT }, line: { color: VERT }, rectRadius: 0.12 });
s.addText("Garder l'offre B, arrêter l'offre A, et réserver B aux endormis de 120 à 270 jours joignables par email, avec un témoin de 10 %.", { x: 7.5, y: 1.9, w: 5.0, h: 1.45, fontFace: F, fontSize: 18, bold: true, color: "FFFFFF", valign: "middle", margin: 0, isTextBox: true });
s.addText("Si on l'étend (offre B, cible recommandée)", { x: 7.3, y: 3.65, w: 5.37, h: 0.4, fontFace: F, fontSize: 18, bold: true, color: BLEU, margin: 0, isTextBox: true });
richBullets(s, [[t("Vague 2 sur le stock actuel (2 939 clients) : "), b("~111 k MAD nets"), t(".")],
  [t("Programme permanent, un email au 120ᵉ jour (~8 406 clients par an) : "), b("~327 k MAD par an"), t(", fourchette de 144 à 510 k MAD.")]], 7.3, 4.15, 5.37, 2.3, 16);
s.addNotes("La marge incrémentale est la marge gagnée en plus du témoin, déjà nette des remises, de la livraison et des retours : on ne les compte pas deux fois.\n\nOffre A : 13 410 MAD de marge incrémentale ; après messages et création, il reste 550 MAD. On a donné 62 630 MAD de remises à des clients qui seraient surtout revenus seuls : environ 590 MAD par client réellement réveillé.\n\nOffre B : 43 386 MAD de marge incrémentale, 30 526 MAD nets, environ 150 MAD par client réveillé. Au total, 31 000 MAD nets, presque tout grâce à B.\n\n[Pause] Notre décision : garder B, arrêter A, réserver B aux endormis de 120 à 270 jours joignables par email, avec un témoin de 10 %.\n\nSi on l'étend : une vague 2 rapporterait environ 111 000 MAD ; un email automatique au 120e jour, environ 327 000 MAD par an.");

// 12 ─ limites
s = pres.addSlide({ masterName: "CONTENU" });
head(s, "7 · Limites et prochain test", "Ce qu'on ne sait pas encore, et comment le vérifier");
s.addText("Limites", { x: 0.67, y: 1.9, w: 5.9, h: 0.4, fontFace: F, fontSize: 19, bold: true, color: BLEU, margin: 0, isTextBox: true });
bullets(s, ["La marge par client est très dispersée : les fourchettes en dirhams sont larges.",
  "La cible a été trouvée après coup, en lisant par segment : à confirmer.",
  "L'effet ne dure pas au-delà de l'offre (pas de réachat supplémentaire après le 07/10).",
  "Les retours de début octobre sont estimés (taux historique de 6,2 %).",
  "Le test n'avait pas assez de monde pour départager A et B sur le réachat."], 0.67, 2.4, 5.9, 4.2, 16);
s.addText("Le prochain test", { x: 6.95, y: 1.9, w: 5.7, h: 0.4, fontFace: F, fontSize: 19, bold: true, color: BLEU, margin: 0, isTextBox: true });
box(s, 6.95, 2.4, 5.7, 2.5, FB, [t("Sur la cible recommandée, tirage au sort : "), b("B"), t(" (livraison offerte + sélection) · "), b("B'"), t(" (sélection seule, sans livraison) · "), b("témoin 10 %"), t(".\n\nMétrique primaire : "), b("marge nette par client à 30 j"), t(". ~2 000 clients par groupe en cumulant les vagues mensuelles. Il dira si c'est la livraison ou la sélection qui fait revenir.")], 15);
s.addText("Démonstration du tableau de bord", { x: 6.95, y: 5.15, w: 5.7, h: 0.4, fontFace: F, fontSize: 19, bold: true, color: BLEU, margin: 0, isTextBox: true });
s.addText("4 pages : Vue d'ensemble · Clients et segments · Résultats de la campagne · Recommandation. Filtres par région, segment, canal et cible.", { x: 6.95, y: 5.6, w: 5.7, h: 0.9, fontFace: F, fontSize: 15, color: ENCRE, margin: 0, isTextBox: true });
s.addNotes("Cinq limites : fourchettes larges en dirhams ; cible trouvée après coup ; l'effet s'arrête avec l'offre ; retours de début octobre estimés ; test trop petit pour départager A et B sur le réachat.\n\nProchain test, sur la cible : B, B' (sélection sans livraison offerte) et témoin 10 %. Métrique primaire : marge nette à 30 jours, environ 2 000 clients par groupe. Il dira si c'est la livraison ou la sélection qui fait revenir.\n\nDémo Power BI (2 min) : page 1, 80 M MAD et la saisonnalité ; page 3, filtrer 271 j et + puis Cible recommandée ; page 4, le verdict et le bilan.");

pres.writeFile({ fileName: OUT }).then(f => console.log("écrit :", f));

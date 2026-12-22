# Génère le projet Power BI G3_dashboard (format .pbip : modèle TMDL + rapport PBIR)
import json, shutil, uuid
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1] / "dashboard"
DATA = ROOT / "donnees"
NAME = "G3_dashboard"
SM, RP = ROOT / f"{NAME}.SemanticModel", ROOT / f"{NAME}.Report"
for d in (SM, RP):
    if d.exists(): shutil.rmtree(d)
uid = lambda: str(uuid.uuid4())
def w(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
def wj(path, obj): w(path, json.dumps(obj, indent=2, ensure_ascii=False))

# ------------------------------------------------------------------ fichiers projet
wj(ROOT / f"{NAME}.pbip", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
   "version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}})
for d, t in ((SM, "SemanticModel"), (RP, "Report")):
    wj(d / ".platform", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
       "metadata": {"type": t, "displayName": NAME}, "config": {"version": "2.0", "logicalId": uid()}})
wj(SM / "definition.pbism", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
   "version": "4.2", "settings": {}})
wj(RP / "definition.pbir", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
   "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})

# ------------------------------------------------------------------ modèle sémantique
DATES = {"date", "debut_semaine", "date_inscription", "date_lancement", "date_fin", "date_ouverture"}
HIDDEN_KEYS = {"client_id", "date_id", "magasin_id", "produit_id", "commande_id", "ligne_id", "offre_id", "campagne_id", "date_envoi_id", "retour_id", "contact_id"}
TABLES = ["dim_client", "dim_produit", "dim_magasin", "dim_date", "dim_campagne", "dim_offre",
          "fact_commandes", "fact_lignes_commande", "fact_retours", "fact_contacts", "fact_test_reveil",
          "res_effets", "res_uplift_segments", "res_bilan", "res_projection", "res_qualite_donnees"]
SORT_BY = {("dim_date", "nom_mois"): "mois"}
FORMATS = {"ca_net": "#,0", "marge": "#,0", "montant_net_mad": "#,0", "p_value": "0.0000"}

def col_type(s, name):
    if name in DATES: return "dateTime", "type date"
    if pd.api.types.is_integer_dtype(s): return "int64", "Int64.Type"
    if pd.api.types.is_float_dtype(s):
        if name.endswith("_id") or name in ("age",): return "int64", "Int64.Type"
        return "double", "type number"
    return "string", "type text"

# Noms lisibles pour les tables de résultats (le nom technique reste dans sourceColumn)
NICE = {"res_effets": {"comparaison": "Comparaison", "indicateur": "Indicateur", "valeur_groupe_1": "Groupe 1", "valeur_groupe_2": "Groupe 2",
                       "ecart": "Écart", "ic_bas": "IC 95 % bas", "ic_haut": "IC 95 % haut", "p_value": "p-value", "conclusion": "Conclusion"},
        "res_bilan": {"offre": "Offre", "clients_cibles": "Clients ciblés", "acheteurs_en_plus": "Acheteurs en plus", "ca_en_plus": "CA en plus",
                      "remises": "Remises", "livraisons_offertes": "Livraisons offertes", "marge_incrementale_avant_couts": "Marge incrémentale",
                      "cout_messages": "Messages", "creation": "Création", "gain_net": "Gain net", "gain_par_mad_depense": "Gain par MAD dépensé"},
        "res_projection": {"scenario": "Scénario", "clients": "Clients contactés", "gain_par_client": "Gain / client", "ic_bas": "IC bas / client",
                           "ic_haut": "IC haut / client", "marge_incrementale": "Marge incrémentale", "fourchette_basse": "Fourchette basse",
                           "fourchette_haute": "Fourchette haute", "creation": "Création", "gain_net": "Gain net"},
        "res_qualite_donnees": {"defaut": "Défaut trouvé", "table_concernee": "Table", "lignes": "Lignes", "action": "Action"},
        "res_uplift_segments": {"uplift_pts": "Uplift (pts)", "delta_marge": "Δ marge / client"}}
RES_FMT = {"res_effets": "#,0.00", "res_bilan": "#,0", "res_projection": "#,0", "res_uplift_segments": "#,0.0"}

def tmdl_name(n): return n if n.replace("_", "").isalnum() and n.isascii() else "'" + n.replace("'", "''") + "'"

table_cols = {}
for t in TABLES:
    df = pd.read_csv(DATA / f"{t}.csv", nrows=50000, dtype={"code_promo": str})
    cols = [(c, *col_type(df[c], c)) for c in df.columns]
    table_cols[t] = cols
    lines = [f"table {t}", f"\tlineageTag: {uid()}"]
    if t == "dim_date": lines.append("\tdataCategory: Time")
    lines.append("")
    for c, dt, mt in cols:
        lines.append(f"\tcolumn {tmdl_name(NICE.get(t, {}).get(c, c))}")
        lines.append(f"\t\tdataType: {dt}")
        if t == "dim_date" and c == "date": lines.append("\t\tisKey")
        if t.startswith("res_") or c in HIDDEN_KEYS: pass
        if c in HIDDEN_KEYS and not t.startswith("res_") and t.startswith("fact"): lines.append("\t\tisHidden")
        if dt == "dateTime": lines.append("\t\tformatString: Short Date")
        elif c in FORMATS: lines.append(f"\t\tformatString: {FORMATS[c]}")
        elif t in RES_FMT and dt == "double": lines.append(f"\t\tformatString: {RES_FMT[t]}")
        lines.append(f"\t\tlineageTag: {uid()}")
        summ = "sum" if (dt in ("double", "int64") and t.startswith("fact") and c not in HIDDEN_KEYS and not c.endswith("_id")) else "none"
        lines.append(f"\t\tsummarizeBy: {summ}")
        lines.append(f"\t\tsourceColumn: {c}")
        if (t, c) in SORT_BY: lines.append(f"\t\tsortByColumn: {SORT_BY[(t, c)]}")
        if dt == "dateTime": lines += ["", "\t\tannotation UnderlyingDateTimeDataType = Date"]
        lines.append("")
    types = ", ".join(f'{{"{c}", {mt}}}' for c, _, mt in cols)
    lines += [f"\tpartition {t} = m", "\t\tmode: import", "\t\tsource =",
              "\t\t\t\tlet",
              f'\t\t\t\t    Source = Csv.Document(File.Contents(DossierDonnees & "{t}.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
              "\t\t\t\t    Entetes = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
              f'\t\t\t\t    Types = Table.TransformColumnTypes(Entetes, {{{types}}}, "en-US")',
              "\t\t\t\tin", "\t\t\t\t    Types", ""]
    w(SM / "definition" / "tables" / f"{t}.tmdl", "\n".join(lines))

# Mesures (table dédiée)
M = []   # (dossier, nom, expression, format)
def mes(folder, name, expr, fmt=None): M.append((folder, name, expr, fmt))
PERIODE_12M = "dim_date[date] > DATE ( 2025, 9, 7 ), dim_date[date] <= DATE ( 2026, 9, 7 )"
mes("1 Activité", "CA net", "SUM ( fact_commandes[ca_net] )", "#,0")
mes("1 Activité", "Commandes", "COUNTROWS ( fact_commandes )", "#,0")
mes("1 Activité", "Clients acheteurs", "DISTINCTCOUNT ( fact_commandes[client_id] )", "#,0")
mes("1 Activité", "Panier moyen", "DIVIDE ( [CA net], [Commandes] )", "#,0")
mes("1 Activité", "Fréquence d'achat", "DIVIDE ( [Commandes], [Clients acheteurs] )", "0.00")
mes("1 Activité", "Articles par commande", "DIVIDE ( SUM ( fact_commandes[nb_articles] ), [Commandes] )", "0.00")
mes("1 Activité", "Marge", "SUM ( fact_commandes[marge] )", "#,0")
mes("1 Activité", "Taux de marge", "DIVIDE ( [Marge], [CA net] )", "0.0%")
mes("1 Activité", "Montant retourné", "SUM ( fact_commandes[montant_retourne] )", "#,0")
mes("1 Activité", "Taux de retour", "DIVIDE ( [Montant retourné], [CA net] )", "0.0%")
mes("1 Activité", "Retours à la date de retour",
    "CALCULATE ( SUM ( fact_retours[montant_rembourse_mad] ), USERELATIONSHIP ( fact_retours[date_id], dim_date[date_id] ) )", "#,0")
mes("1 Activité", "CA net 12 mois", f"CALCULATE ( [CA net], {PERIODE_12M} )", "#,0")
mes("1 Activité", "Commandes 12 mois", f"CALCULATE ( [Commandes], {PERIODE_12M} )", "#,0")
mes("1 Activité", "Clients actifs 12 mois", f"CALCULATE ( [Clients acheteurs], {PERIODE_12M} )", "#,0")
mes("1 Activité", "Panier moyen 12 mois", f"CALCULATE ( [Panier moyen], {PERIODE_12M} )", "#,0")
mes("1 Activité", "Marge 12 mois", f"CALCULATE ( [Marge], {PERIODE_12M} )", "#,0")
mes("1 Activité", "Taux de retour 12 mois", f"CALCULATE ( [Taux de retour], {PERIODE_12M} )", "0.0%")
mes("2 Clients", "Clients", "COUNTROWS ( dim_client )", "#,0")
mes("2 Clients", "Clients endormis", 'CALCULATE ( [Clients], dim_client[etat_07_09] = "Endormi (≥ 120 j)" )', "#,0")
mes("2 Clients", "Part endormis", 'DIVIDE ( [Clients endormis], CALCULATE ( [Clients], dim_client[etat_07_09] <> "Jamais acheté" ) )', "0.0%")
mes("2 Clients", "Clients de la campagne", 'CALCULATE ( [Clients], KEEPFILTERS ( dim_client[segment_endormi] <> "" ) )', "#,0")
mes("2 Clients", "Montant moyen par client", "AVERAGE ( dim_client[montant] )", "#,0")
mes("2 Clients", "Récence moyenne (jours)", "AVERAGE ( dim_client[recence] )", "#,0")
mes("2 Clients", "Commandes moyennes par client", "AVERAGE ( dim_client[frequence] )", "0.0")
T_FILTRE = 'REMOVEFILTERS ( dim_offre ), REMOVEFILTERS ( fact_test_reveil[groupe_test] ), fact_test_reveil[offre_id] = "C1-T"'
mes("3 Test A/B", "Clients tirés au sort", "COUNTROWS ( fact_test_reveil )", "#,0")
mes("3 Test A/B", "Acheteurs 30 j", "SUM ( fact_test_reveil[achat_30j] )", "#,0")
mes("3 Test A/B", "Taux de réachat 30 j", "AVERAGE ( fact_test_reveil[achat_30j] )", "0.0%")
mes("3 Test A/B", "Taux de réachat témoin", f"CALCULATE ( [Taux de réachat 30 j], {T_FILTRE} )", "0.0%")
mes("3 Test A/B", "Écart vs témoin (pts)",
    'IF ( ISBLANK ( [Clients tirés au sort] ) || ( MIN ( fact_test_reveil[offre_id] ) = "C1-T" && MAX ( fact_test_reveil[offre_id] ) = "C1-T" ), BLANK (), ( [Taux de réachat 30 j] - [Taux de réachat témoin] ) * 100 )',
    '+0.0;-0.0;0.0')
mes("3 Test A/B", "CA par client 30 j", "AVERAGE ( fact_test_reveil[ca_30j] )", "#,0")
mes("3 Test A/B", "Marge nette par client", "AVERAGE ( fact_test_reveil[marge_nette] )", "#,0.0")
mes("3 Test A/B", "Marge nette par client témoin", f"CALCULATE ( [Marge nette par client], {T_FILTRE} )", "#,0.0")
mes("3 Test A/B", "Δ marge vs témoin (MAD)",
    'IF ( ISBLANK ( [Clients tirés au sort] ) || ( MIN ( fact_test_reveil[offre_id] ) = "C1-T" && MAX ( fact_test_reveil[offre_id] ) = "C1-T" ), BLANK (), [Marge nette par client] - [Marge nette par client témoin] )',
    '+#,0.0;-#,0.0;0')
mes("3 Test A/B", "Marge incrémentale (MAD)",
    'SUMX ( FILTER ( VALUES ( fact_test_reveil[offre_id] ), fact_test_reveil[offre_id] <> "C1-T" ),\n'
    '    CALCULATE ( [Clients tirés au sort] ) * ( CALCULATE ( [Marge nette par client] ) - [Marge nette par client témoin] ) )', "#,0")
mes("3 Test A/B", "Création (MAD)",
    '12500 * COUNTROWS ( FILTER ( VALUES ( fact_test_reveil[offre_id] ), fact_test_reveil[offre_id] <> "C1-T" ) )', "#,0")
mes("3 Test A/B", "Gain net (MAD)", "[Marge incrémentale (MAD)] - [Création (MAD)]", "#,0")
mes("3 Test A/B", "Remises accordées", "SUM ( fact_test_reveil[remise_30j] )", "#,0")
mes("3 Test A/B", "Coût des messages", "SUM ( fact_test_reveil[cout_contact_mad] )", "#,0")
mes("3 Test A/B", "Taux de désabonnement", "AVERAGE ( fact_test_reveil[desabonne] )", "0.00%")
mes("3 Test A/B", "Taux de retour 30 j", "DIVIDE ( SUM ( fact_test_reveil[retour_30j] ), SUM ( fact_test_reveil[ca_30j] ) )", "0.0%")
mes("4 Entonnoir", "Messages envoyés", 'CALCULATE ( COUNTROWS ( fact_contacts ), fact_contacts[groupe] = "Traitement" )', "#,0")
mes("4 Entonnoir", "Messages délivrés", "SUM ( fact_contacts[delivre] )", "#,0")
mes("4 Entonnoir", "Messages ouverts", "SUM ( fact_contacts[ouvert] )", "#,0")
mes("4 Entonnoir", "Messages cliqués", "SUM ( fact_contacts[clique] )", "#,0")
mes("4 Entonnoir", "Taux de clic", "DIVIDE ( [Messages cliqués], [Messages délivrés] )", "0.0%")

ml = ["table _Mesures", f"\tlineageTag: {uid()}", ""]
for folder, name, expr, fmt in M:
    if "\n" in expr:
        ml.append(f"\tmeasure {tmdl_name(name)} =")
        ml += ["\t\t\t" + l for l in expr.split("\n")]
    else:
        ml.append(f"\tmeasure {tmdl_name(name)} = {expr}")
    if fmt: ml.append(f"\t\tformatString: {fmt}")
    ml.append(f"\t\tdisplayFolder: {folder}")
    ml.append(f"\t\tlineageTag: {uid()}")
    ml.append("")
ml += ["\tcolumn Valeur", "\t\tdataType: double", "\t\tisHidden", f"\t\tlineageTag: {uid()}", "\t\tsummarizeBy: none", "\t\tsourceColumn: Valeur", "",
       "\tpartition _Mesures = m", "\t\tmode: import", "\t\tsource =", "\t\t\t\tlet", "\t\t\t\t    Source = #table(type table [Valeur = number], {})",
       "\t\t\t\tin", "\t\t\t\t    Source", ""]
w(SM / "definition" / "tables" / "_Mesures.tmdl", "\n".join(ml))

dossier = str(DATA.resolve()) + "\\"
w(SM / "definition" / "expressions.tmdl",
  f'expression DossierDonnees = "{dossier}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
  f"\tlineageTag: {uid()}\n\n\tannotation PBI_ResultType = Text\n")

REL = [("fact_commandes", "client_id", "dim_client", "client_id", True),
       ("fact_commandes", "date_id", "dim_date", "date_id", True),
       ("fact_commandes", "magasin_id", "dim_magasin", "magasin_id", True),
       ("fact_lignes_commande", "commande_id", "fact_commandes", "commande_id", True),
       ("fact_lignes_commande", "produit_id", "dim_produit", "produit_id", True),
       ("fact_retours", "ligne_id", "fact_lignes_commande", "ligne_id", True),
       ("fact_retours", "date_id", "dim_date", "date_id", False),
       ("fact_contacts", "client_id", "dim_client", "client_id", True),
       ("fact_contacts", "date_envoi_id", "dim_date", "date_id", True),
       ("fact_contacts", "offre_id", "dim_offre", "offre_id", True),
       ("dim_offre", "campagne_id", "dim_campagne", "campagne_id", True),
       ("fact_test_reveil", "client_id", "dim_client", "client_id", True),
       ("fact_test_reveil", "offre_id", "dim_offre", "offre_id", True)]
rl = []
for f, fc, t, tc, active in REL:
    rl.append(f"relationship {uid()}")
    if not active: rl.append("\tisActive: false")
    rl += [f"\tfromColumn: {f}.{fc}", f"\ttoColumn: {t}.{tc}", ""]
w(SM / "definition" / "relationships.tmdl", "\n".join(rl))

w(SM / "definition" / "database.tmdl", "database\n\tcompatibilityLevel: 1601\n")
w(SM / "definition" / "model.tmdl", "\n".join([
    "model Model", "\tculture: fr-FR", "\tdefaultPowerBIDataSourceVersion: powerBI_V3", "\tsourceQueryCulture: fr-FR",
    "\tdataAccessOptions", "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", "",
    "annotation PBI_QueryOrder = " + json.dumps(["DossierDonnees"] + TABLES + ["_Mesures"]), "",
    "annotation __PBI_TimeIntelligenceEnabled = 0", "", 'annotation PBI_ProTooling = ["DevMode"]', "",
    "ref expression DossierDonnees", ""] + [f"ref table {t}" for t in TABLES + ["_Mesures"]] + [""]))

# ------------------------------------------------------------------ rapport
DEF = RP / "definition"
wj(DEF / "version.json", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
wj(DEF / "report.json", {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.3.0/schema.json",
    "themeCollection": {"baseTheme": {"name": "CY24SU06", "reportVersionAtImport": {"visual": "1.8.91", "report": "2.0.91", "page": "1.3.91"}, "type": "SharedResources"}},
    "resourcePackages": [{"name": "SharedResources", "type": "SharedResources", "items": [{"name": "CY24SU06", "path": "BaseThemes/CY24SU06.json", "type": "BaseTheme"}]}],
    "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True}})

BLEU, VERT, GRIS, ROUGE, ENCRE = "#105B85", "#7FA11A", "#9AA5AD", "#E0643A", "#252423"
lit = lambda v: {"expr": {"Literal": {"Value": v}}}
col = lambda c: {"solid": {"color": lit(f"'{c}'")}}
def fcol(t, c): return {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": NICE.get(t, {}).get(c, c)}}
def fmes(m): return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Mesures"}}, "Property": m}}
def proj(f):
    if "Measure" in f:
        p = f["Measure"]["Property"]; return {"field": f, "queryRef": f"_Mesures.{p}", "nativeQueryRef": p}
    t, c = f["Column"]["Expression"]["SourceRef"]["Entity"], f["Column"]["Property"]
    return {"field": f, "queryRef": f"{t}.{c}", "nativeQueryRef": c, "active": True}
def container(title=None, bg=True, bgcolor="#FFFFFF"):
    o = {"title": [{"properties": {"show": lit("true" if title else "false"), **({"text": lit(f"'{title}'"), "fontSize": lit("11D"), "fontColor": col(ENCRE)} if title else {})}}],
         "background": [{"properties": {"show": lit("true" if bg else "false"), **({"color": col(bgcolor), "transparency": lit("0D")} if bg else {})}}],
         "border": [{"properties": {"show": lit("false")}}]}
    if bg and bgcolor == "#FFFFFF": o["dropShadow"] = [{"properties": {"show": lit("true")}}]
    return o

class Page:
    def __init__(self, key, display):
        self.key, self.display, self.visuals, self.z = key, display, [], 1000
    def add(self, name, x, y, wdt, h, visual):
        self.z += 10
        self.visuals.append({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/1.0.0/schema.json",
                             "name": name, "position": {"x": x, "y": y, "z": self.z, "width": wdt, "height": h}, "visual": visual})
    # --- types de visuels
    def text(self, name, x, y, wdt, h, runs, bg=False, size="11pt", bgcolor="#FFFFFF"):
        paras = []
        for r in runs:
            if isinstance(r, str): r = (r, {})
            txt, st = r
            paras.append({"textRuns": [{"value": txt, "textStyle": {"fontFamily": "Segoe UI", "fontSize": st.get("size", size),
                          "color": st.get("color", ENCRE), **({"fontWeight": "bold"} if st.get("bold") else {})}}],
                          "horizontalTextAlignment": "left"})
        self.add(name, x, y, wdt, h, {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": paras}}]},
                                       "visualContainerObjects": container(None, bg, bgcolor), "drillFilterOtherVisuals": True})
    def card(self, name, x, y, measure, label, wdt=190, h=92, color=BLEU):
        self.add(name, x, y, wdt, h, {"visualType": "card", "query": {"queryState": {"Values": {"projections": [proj(fmes(measure))]}}},
            "objects": {"labels": [{"properties": {"fontSize": lit("22D"), "color": col(color), "labelDisplayUnits": lit("1D")}}],
                        "categoryLabels": [{"properties": {"show": lit("false")}}]},
            "visualContainerObjects": container(label), "drillFilterOtherVisuals": True})
    def chart(self, name, x, y, wdt, h, vtype, cat, measures, title, series=None, color=BLEU, sort_desc=False, labels=True):
        qs = {"Category": {"projections": [proj(cat)]}, "Y": {"projections": [proj(fmes(m)) for m in measures]}}
        if series: qs["Series"] = {"projections": [proj(series)]}
        v = {"visualType": vtype, "query": {"queryState": qs}, "objects": {
                "labels": [{"properties": {"show": lit("true" if labels else "false"), "fontSize": lit("9D")}}],
                "legend": [{"properties": {"show": lit("true" if (series or len(measures) > 1) else "false"), "position": lit("'Top'")}}],
                "valueAxis": [{"properties": {"showAxisTitle": lit("false")}}],
                "categoryAxis": [{"properties": {"showAxisTitle": lit("false")}}]},
             "visualContainerObjects": container(title), "drillFilterOtherVisuals": True}
        if not series and len(measures) == 1:
            v["objects"]["dataPoint"] = [{"properties": {"fill": col(color)}}]
        if sort_desc:
            v["query"]["sortDefinition"] = {"sort": [{"field": fmes(measures[0]), "direction": "Descending"}], "isDefaultSort": True}
        else:
            v["query"]["sortDefinition"] = {"sort": [{"field": cat, "direction": "Ascending"}], "isDefaultSort": True}
        self.add(name, x, y, wdt, h, v)
    def table(self, name, x, y, wdt, h, fields, title):
        projs = [dict(proj(f), active=True) if "Measure" in f else proj(f) for f in fields]
        self.add(name, x, y, wdt, h, {"visualType": "tableEx", "query": {"queryState": {"Values": {"projections": projs}}},
            "objects": {"columnHeaders": [{"properties": {"fontSize": lit("9D"), "fontColor": col("#FFFFFF"), "backColor": col(BLEU)}}],
                        "values": [{"properties": {"fontSize": lit("9D")}}]},
            "visualContainerObjects": container(title), "drillFilterOtherVisuals": True})
    def slicer(self, name, x, y, field, title, wdt=200, h=60):
        self.add(name, x, y, wdt, h, {"visualType": "slicer", "query": {"queryState": {"Values": {"projections": [proj(field)]}}},
            "objects": {"data": [{"properties": {"mode": lit("'Dropdown'")}}],
                        "header": [{"properties": {"show": lit("true"), "text": lit(f"'{title}'"), "fontSize": lit("9D")}}]},
            "visualContainerObjects": container(None, True), "drillFilterOtherVisuals": True})
    def write(self):
        wj(DEF / "pages" / self.key / "page.json", {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/1.0.0/schema.json",
            "name": self.key, "displayName": self.display, "displayOption": "FitToPage", "height": 720, "width": 1280,
            "objects": {"background": [{"properties": {"color": col("#F3F5F7"), "transparency": lit("0D")}}],
                        "outspace": [{"properties": {"color": col("#F3F5F7"), "transparency": lit("0D")}}]}})
        for v in self.visuals:
            wj(DEF / "pages" / self.key / "visuals" / v["name"] / "visual.json", v)

def bandeau(p, titre, sous_titre):
    p.text(f"{p.key}_titre", 0, 0, 1280, 64, [(titre, {"size": "18pt", "bold": True, "color": "#FFFFFF"}),
                                              (sous_titre, {"size": "10pt", "color": "#DDE7EE"})], bg=True, bgcolor=BLEU)

pages = []
# ---- Page 1 : Vue d'ensemble
p = Page("p1_vue_ensemble", "1. Vue d'ensemble"); pages.append(p)
bandeau(p, "Maison Atlas : vue d'ensemble", "12 mois avant la campagne (08/09/2025 → 07/09/2026) · données nettoyées (doublons et tests retirés)")
for i, (m, l) in enumerate([("CA net 12 mois", "CA net 12 mois (MAD)"), ("Clients actifs 12 mois", "Clients actifs"), ("Commandes 12 mois", "Commandes"),
                            ("Panier moyen 12 mois", "Panier moyen (MAD)"), ("Marge 12 mois", "Marge (MAD)"), ("Taux de retour 12 mois", "Taux de retour")]):
    p.card(f"p1_kpi{i}", 16 + i * 208, 76, m, l, wdt=196)
p.chart("p1_tendance", 16, 182, 820, 300, "clusteredColumnChart", fcol("dim_date", "annee_mois"), ["CA net"], "CA net par mois (MAD) : la saisonnalité est forte", labels=False)
p.chart("p1_canal", 852, 182, 412, 300, "clusteredBarChart", fcol("fact_commandes", "canal_vente"), ["CA net"], "CA net par canal (MAD)", sort_desc=True, color=VERT)
p.chart("p1_region", 16, 494, 620, 214, "clusteredBarChart", fcol("dim_client", "region"), ["Clients acheteurs"], "Clients acheteurs par région", sort_desc=True)
p.text("p1_lecture", 652, 494, 400, 214, [("En 30 secondes", {"bold": True, "size": "12pt", "color": BLEU}),
        "• ~80 M MAD de CA net, ~17 200 clients actifs, panier ~807 MAD.",
        "• Pics : Black Friday, soldes, Ramadan. Septembre est un mois calme : un avant/après serait trompeur, d'où le groupe témoin.",
        "• 5 664 clients endormis (≥ 120 j sans achat) au 07/09 : c'est la cible de Réveil Atlas."], bg=True, size="10pt")
p.slicer("p1_f_region", 1068, 494, fcol("dim_client", "region"), "Région", wdt=196)
p.slicer("p1_f_canal", 1068, 566, fcol("fact_commandes", "canal_vente"), "Canal de vente", wdt=196)
p.slicer("p1_f_mois", 1068, 638, fcol("dim_date", "annee_mois"), "Mois", wdt=196)

# ---- Page 2 : Clients et segments
p = Page("p2_clients", "2. Clients et segments"); pages.append(p)
bandeau(p, "Clients et segments", "RFM au 07/09/2026 · segmentation k-means des 5 060 endormis de la campagne")
p.card("p2_k1", 16, 76, "Clients", "Clients inscrits")
p.card("p2_k2", 214, 76, "Clients endormis", "Clients endormis (≥ 120 j)", color=ROUGE)
p.card("p2_k3", 412, 76, "Part endormis", "Part des acheteurs endormis", color=ROUGE)
p.card("p2_k4", 610, 76, "Montant moyen par client", "Montant moyen / client (MAD)")
p.chart("p2_rfm", 16, 182, 600, 260, "clusteredBarChart", fcol("dim_client", "segment_rfm"), ["Clients"], "Clients par segment RFM", sort_desc=True)
p.table("p2_portrait", 632, 182, 632, 260, [fcol("dim_client", "segment_rfm"), fmes("Clients"), fmes("Récence moyenne (jours)"),
        fmes("Commandes moyennes par client"), fmes("Montant moyen par client")], "Portrait des segments RFM")
p.chart("p2_km", 16, 454, 420, 254, "clusteredBarChart", fcol("dim_client", "segment_endormi"), ["Clients de la campagne"], "Endormis de la campagne : segments k-means", sort_desc=True, color=ROUGE)
p.chart("p2_rec", 452, 454, 380, 254, "clusteredColumnChart", fcol("dim_client", "tranche_recence"), ["Clients de la campagne"], "Endormis par ancienneté du dernier achat", color=ROUGE)
p.slicer("p2_f_region", 848, 76, fcol("dim_client", "region"), "Région", wdt=200)
p.slicer("p2_f_canal", 1064, 76, fcol("dim_client", "canal_prefere"), "Canal préféré", wdt=200)
p.text("p2_lecture", 848, 454, 416, 254, [("À retenir", {"bold": True, "size": "12pt", "color": BLEU}),
        "• Les endormis ne sont pas de petits clients : panier ~1 040 MAD, mais 2,7 commandes seulement.",
        "• 4 profils d'endormis : Anciens bons clients, Connectés à l'appli, Petits acheteurs occasionnels, Perdus de longue date.",
        "• Plus d'un tiers est parti depuis plus de 270 jours."], bg=True, size="10pt")

# ---- Page 3 : Résultats de la campagne
p = Page("p3_resultats", "3. Résultats de la campagne"); pages.append(p)
bandeau(p, "Réveil Atlas : résultats du test A/B", "Clients endormis tirés au sort 40/40/20 · fenêtre de 30 jours (08/09 → 07/10/2026) · intention de traiter")
p.chart("p3_taux", 16, 76, 400, 270, "clusteredColumnChart", fcol("dim_offre", "nom_offre"), ["Taux de réachat 30 j"], "Taux de réachat à 30 j (métrique primaire)")
p.chart("p3_marge", 432, 76, 400, 270, "clusteredColumnChart", fcol("dim_offre", "nom_offre"), ["Marge nette par client"], "Marge nette par client ciblé (MAD, garde-fou 1)", color=VERT)
p.table("p3_kpi", 848, 76, 416, 270, [fcol("dim_offre", "nom_offre"), fmes("Clients tirés au sort"), fmes("Écart vs témoin (pts)"),
        fmes("Δ marge vs témoin (MAD)"), fmes("Taux de désabonnement"), fmes("Taux de retour 30 j")], "Écarts avec le témoin (réagit aux filtres)")
p.table("p3_effets", 16, 358, 816, 350, [fcol("res_effets", "comparaison"), fcol("res_effets", "indicateur"), fcol("res_effets", "ecart"),
        fcol("res_effets", "ic_bas"), fcol("res_effets", "ic_haut"), fcol("res_effets", "p_value"), fcol("res_effets", "conclusion")],
        "Fiabilité : écart, intervalle de confiance à 95 % et p-value (calculés dans le notebook)")
p.slicer("p3_f_rec", 848, 358, fcol("dim_client", "tranche_recence"), "Ancienneté du dernier achat", wdt=200)
p.slicer("p3_f_km", 1064, 358, fcol("dim_client", "segment_endormi"), "Segment k-means", wdt=200)
p.slicer("p3_f_canal", 848, 430, fcol("dim_client", "joignable_par"), "Joignable par", wdt=200)
p.slicer("p3_f_cible", 1064, 430, fcol("fact_test_reveil", "cible_reco"), "Cible recommandée ?", wdt=200)
p.text("p3_lecture", 848, 502, 416, 206, [("Lecture", {"bold": True, "size": "12pt", "color": BLEU}),
        "• Les 2 offres font revenir plus de clients que le témoin (A +6,3 pts, B +4,5 pts, p ≤ 0,001).",
        "• Seule B gagne de la marge de façon prouvée : +21 MAD par client [+5 ; +37].",
        "• A : 2× plus de désabonnements, plus de retours."], bg=True, size="10pt")

# ---- Page 4 : Recommandation
p = Page("p4_reco", "4. Recommandation"); pages.append(p)
bandeau(p, "Recommandation au comité", "Bilan en dirhams, cible de la prochaine vague, prochain test")
p.text("p4_verdict", 16, 76, 1248, 84, [("Verdict : garder l'offre B (livraison offerte + sélection), arrêter l'offre A, et la réserver aux endormis de 120 à 270 jours joignables par email, avec un témoin de 10 %.",
        {"bold": True, "size": "14pt", "color": "#FFFFFF"})], bg=True, bgcolor=VERT)
p.card("p4_k1", 16, 172, "Gain net (MAD)", "Gain net de la campagne (MAD)", wdt=240, color=VERT)
p.card("p4_k2", 16, 276, "Marge incrémentale (MAD)", "Marge incrémentale après messages (MAD)", wdt=240)
p.card("p4_k3", 16, 380, "Remises accordées", "Remises accordées (MAD)", wdt=240, color=ROUGE)
p.chart("p4_uplift", 272, 172, 500, 300, "clusteredBarChart", fcol("dim_client", "tranche_recence"), ["Δ marge vs témoin (MAD)"],
        "Δ marge nette par client vs témoin, selon l'ancienneté (MAD)", series=fcol("dim_offre", "nom_offre"))
p.table("p4_bilan", 788, 172, 476, 300, [fcol("res_bilan", "offre"), fcol("res_bilan", "marge_incrementale_avant_couts"),
        fcol("res_bilan", "cout_messages"), fcol("res_bilan", "creation"), fcol("res_bilan", "gain_net")], "Bilan économique (MAD)")
p.table("p4_proj", 16, 484, 760, 224, [fcol("res_projection", "scenario"), fcol("res_projection", "clients"), fcol("res_projection", "gain_par_client"),
        fcol("res_projection", "fourchette_basse"), fcol("res_projection", "fourchette_haute"), fcol("res_projection", "gain_net")], "Projection : offre B sur la cible recommandée (MAD)")
p.text("p4_next", 792, 484, 472, 224, [("Limites et prochain test", {"bold": True, "size": "12pt", "color": BLEU}),
        "• Cible trouvée après coup : à confirmer.",
        "• Effet limité à la durée de l'offre ; retours de début octobre estimés.",
        "• Prochain test sur la cible : B vs B' (sélection seule, sans livraison offerte) vs témoin 10 %, métrique primaire = marge nette à 30 j."], bg=True, size="10pt")

for p in pages: p.write()
wj(DEF / "pages" / "pages.json", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json",
   "pageOrder": [p.key for p in pages], "activePageName": pages[0].key})
w(ROOT / ".gitignore", "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")
print("PBIP généré :", ROOT, "|", len(M), "mesures |", sum(len(p.visuals) for p in pages), "visuels")

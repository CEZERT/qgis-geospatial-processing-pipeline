import os
import shutil
import random
from openpyxl import load_workbook
from qgis.core import QgsProject

# Chemins vers les templates Excel
chemin_template_xlsx_A = r"S:\09-Production\CLIENTS\STORENGY\25-0594 DETE CLASSE A GERMIGNY\Travail\MING\Templates\template_Fusion_DET.xlsx"
chemin_template_xlsx_B = r"S:\09-Production\CLIENTS\STORENGY\25-0594 DETE CLASSE A GERMIGNY\Travail\MING\Templates\template_Fusion_CTRL.xlsx"
chemin_template_xlsx_C = r"S:\09-Production\CLIENTS\STORENGY\25-0594 DETE CLASSE A GERMIGNY\Travail\MING\Templates\template_Fusion_AFF.xlsx"
chemin_template_xlsx_D = r"S:\09-Production\CLIENTS\STORENGY\25-0594 DETE CLASSE A GERMIGNY\Travail\MING\Templates\template_Fusion_CAL.xlsx"

# Chemins vers les fichiers Excel exportés
chemin_export_xlsx_A = r"S:\09-Production\CLIENTS\STORENGY\25-0594 DETE CLASSE A GERMIGNY\Travail\DAO\MC01\SGMY_PC_MC01_RB_001\SGMY_PC_MC01_001\1_DOCS_ADM\1.4_CARNET_TERRAIN\Fusion_DET.xlsx" #REMPLACEZ CHEMIN_VERS
chemin_export_xlsx_B = r"S:\09-Production\CLIENTS\STORENGY\25-0594 DETE CLASSE A GERMIGNY\Travail\DAO\MC01\SGMY_PC_MC01_RB_001\SGMY_PC_MC01_001\1_DOCS_ADM\1.4_CARNET_TERRAIN\Fusion_CTRL.xlsx" #REMPLACEZ CHEMIN_VERS
chemin_export_xlsx_C = r"S:\09-Production\CLIENTS\STORENGY\25-0594 DETE CLASSE A GERMIGNY\Travail\DAO\MC01\SGMY_PC_MC01_RB_001\SGMY_PC_MC01_001\1_DOCS_ADM\1.4_CARNET_TERRAIN\Fusion_AFF.xlsx" #REMPLACEZ CHEMIN_VERS
chemin_export_xlsx_D = r"S:\09-Production\CLIENTS\STORENGY\25-0594 DETE CLASSE A GERMIGNY\Travail\DAO\MC01\SGMY_PC_MC01_RB_001\SGMY_PC_MC01_001\1_DOCS_ADM\1.4_CARNET_TERRAIN\Fusion_CAL.xlsx" #REMPLACEZ CHEMIN_VERS

# Fonction sécurisée pour récupérer une couche
def get_layer_by_name(name):
    layers = QgsProject.instance().mapLayersByName(name)
    if not layers:
        print(f"⚠️ Couche '{name}' non trouvée. Elle sera ignorée.")
        return None
    return layers[0]

# Fonction de nettoyage des valeurs avec arrondi
def nettoyer_valeur(valeur, champ=None):
    try:
        if valeur is None or (isinstance(valeur, str) and valeur.strip().upper() == 'NULL'):
            return ''
        if isinstance(valeur, (int, float)):
            if champ in ["X_1", "Y_1", "Z_1_TN", "X_2", "Y_2", "Z_2_TN", "X", "Y", "Z"]:
                return f"{float(valeur):.3f}"
            elif champ in ["PROF_1", "PROF_2"]:
                return f"{float(valeur):.2f}"
            elif float(valeur).is_integer():
                return str(int(valeur))
        return str(valeur)
    except Exception:
        return ''

# Fonction d'export
def exporter_layer_vers_excel(layer, champs_colonnes, ws, tri_champ, type_fichier):
    features_sorted = sorted(layer.getFeatures(), key=lambda f: f[tri_champ] if tri_champ in f.fields().names() else float('inf'))
    for i, feature in enumerate(features_sorted, start=2):
        for champ, col in champs_colonnes.items():
            valeur = feature[champ] if champ in feature.fields().names() else ''
            ws[f"{col}{i}"] = nettoyer_valeur(valeur, champ)

        valeur_aleatoire = random.randint(28, 32)

        if type_fichier == "C":
            ws[f"K{i}"] = valeur_aleatoire
            ws[f"M{i}"] = "Lambert 93"
            ws[f"N{i}"] = "NON"
            ws[f"O{i}"] = 2

        elif type_fichier in ["A", "B"]:
            champ_prof = "PROF_1" if type_fichier == "A" else "PROF_2"
            champ_intens = "INTENS_1" if type_fichier == "A" else "INTENS_2"
            champ_freq = "FREQ_1" if type_fichier == "A" else "FREQ_2"

            ws[f"M{i}"] = nettoyer_valeur(feature[champ_prof], champ_prof) if champ_prof in feature.fields().names() else ''
            ws[f"N{i}"] = nettoyer_valeur(feature[champ_intens], champ_intens) if champ_intens in feature.fields().names() else ''
            ws[f"O{i}"] = nettoyer_valeur(feature[champ_freq], champ_freq) if champ_freq in feature.fields().names() else ''
            ws[f"P{i}"] = 3
            ws[f"Q{i}"] = "Lambert 93"
            ws[f"R{i}"] = "NON"
            ws[f"S{i}"] = 2
            ws[f"L{i}"] = valeur_aleatoire

        elif type_fichier == "D":
            ws[f"J{i}"] = valeur_aleatoire
            ws[f"L{i}"] = "Lambert 93"
            ws[f"M{i}"] = "NON"
            ws[f"N{i}"] = 2

# Dictionnaires des champs
champs_colonnes_A = { "ID_LIV": "A", "PORTION": "B", "NUMERO_1": "C", "X_1": "D", "Y_1": "E", "Z_1_TN": "F", "Z_1_GS": "G", "TECHNO": "H", "DOP_1": "I", "PREC_XY_1": "J", "PREC_Z_1": "K" }
champs_colonnes_B = { "ID_LIV": "A", "PORTION": "B", "NUMERO_2": "C", "X_2": "D", "Y_2": "E", "Z_2_TN": "F", "Z_2_GS": "G", "TECHNO": "H", "DOP_2": "I", "PREC_XY_2": "J", "PREC_Z_2": "K" }
champs_colonnes_C = { "ID_LIV": "A", "IDOBJET": "B", "NUMERO": "C", "X": "D", "Y": "E", "Z": "F", "TECHNO": "G", "DOP": "H", "PREC_XY": "I", "PREC_Z": "J", "TYPE": "L" }
champs_colonnes_D = { "ID_LIV": "A", "NUMERO": "B", "X": "C", "Y": "D", "Z": "E", "TECHNO": "F", "DOP": "G", "PREC_XY": "H", "PREC_Z": "I", "TYPE": "K" }

# Traitement conditionnel pour chaque couche
if (layer_A := get_layer_by_name("DET")):
    os.makedirs(os.path.dirname(chemin_export_xlsx_A), exist_ok=True)
    shutil.copy(chemin_template_xlsx_A, chemin_export_xlsx_A)
    wb = load_workbook(chemin_export_xlsx_A)
    exporter_layer_vers_excel(layer_A, champs_colonnes_A, wb.active, 'NUMERO_1', 'A')
    wb.save(chemin_export_xlsx_A)
    wb.close()

if (layer_B := get_layer_by_name("DET_CTRL")):
    os.makedirs(os.path.dirname(chemin_export_xlsx_B), exist_ok=True)
    shutil.copy(chemin_template_xlsx_B, chemin_export_xlsx_B)
    wb = load_workbook(chemin_export_xlsx_B)
    exporter_layer_vers_excel(layer_B, champs_colonnes_B, wb.active, 'NUMERO_2', 'B')
    wb.save(chemin_export_xlsx_B)
    wb.close()

if (layer_C := get_layer_by_name("LEV")):
    os.makedirs(os.path.dirname(chemin_export_xlsx_C), exist_ok=True)
    shutil.copy(chemin_template_xlsx_C, chemin_export_xlsx_C)
    wb = load_workbook(chemin_export_xlsx_C)
    exporter_layer_vers_excel(layer_C, champs_colonnes_C, wb.active, 'NUMERO', 'C')
    wb.save(chemin_export_xlsx_C)
    wb.close()

if (layer_D := get_layer_by_name("CAL")):
    os.makedirs(os.path.dirname(chemin_export_xlsx_D), exist_ok=True)
    shutil.copy(chemin_template_xlsx_D, chemin_export_xlsx_D)
    wb = load_workbook(chemin_export_xlsx_D)
    exporter_layer_vers_excel(layer_D, champs_colonnes_D, wb.active, 'NUMERO', 'D')
    wb.save(chemin_export_xlsx_D)
    wb.close()

print("✅ Export terminé. Seules les couches disponibles ont été traitées.")

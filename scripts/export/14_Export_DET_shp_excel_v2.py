import os
import shutil
import numbers
from openpyxl import load_workbook
from qgis.core import (
    QgsProject,
    QgsVectorFileWriter
)
from PyQt5.QtCore import QDate

# === PARAMÈTRES À MODIFIER ===
chemin_export_SHP = r"S:\09-Production\CLIENTS\STORENGY\25-0594 DETE CLASSE A GERMIGNY\Travail\DAO\PM1\SGMY_BT_PM1_MM_001\SGMY_BT_PM1_001\2_DONNEES\2.2_SHAPES" #remplacez CHEMIN_VERS par votre bon chemin
chemin_export_EXCEL = r"S:\09-Production\CLIENTS\STORENGY\25-0594 DETE CLASSE A GERMIGNY\Travail\DAO\PM1\SGMY_BT_PM1_MM_001\SGMY_BT_PM1_001\2_DONNEES\2.1_EXCEL" #remplacez CHEMIN_VERS par votre bon chemin
chemin_template_xlsx = r"S:\09-Production\CLIENTS\STORENGY\25-0594 DETE CLASSE A GERMIGNY\Travail\MING\Templates\template_DET_CTRL.xlsx"
numero_puit = "PM3_001" #remplacez les X par les numéros de puit et CHRONO
nom_champ_typ_reseau = "TYP_RESEAU"

# === RÉCUPÉRATION DES COUCHES ===
layer_A = QgsProject.instance().mapLayersByName("DET")[0] # remplacez par le nom de votre couche (normalement DET)
layer_B = QgsProject.instance().mapLayersByName("DET_PRE_Fusionnée")[0] # remplacez par le nom de votre couche (normalement DET_PRE)
layer_C = QgsProject.instance().mapLayersByName("DET_CTRL")[0] # remplacez par le nom de votre couche de CTRL (normalement CTRL)

# === EXTRACTION DE LA VALEUR UNIQUE DE TYP_RESEAU ===
valeurs_typ_reseau = layer_B.uniqueValues(layer_B.fields().indexFromName(nom_champ_typ_reseau))
if len(valeurs_typ_reseau) != 1:
    raise ValueError("La couche B doit contenir une seule valeur unique dans le champ TYP_RESEAU.")
typ_reseau = list(valeurs_typ_reseau)[0]

# === CONSTRUCTION DU NOM DE FICHIER ===
nom_fichier = f"SGMY_{typ_reseau}_{numero_puit}_DET"
nom_fichier2 = f"SGMY_{typ_reseau}_{numero_puit}"
chemin_complet_shp = os.path.join(chemin_export_SHP, f"{nom_fichier}.shp")
chemin_complet_xlsx = os.path.join(chemin_export_EXCEL, f"{nom_fichier}.xlsx")

# === EXPORT DE LA COUCHE A SANS INDEX SPATIAL ===
options = QgsVectorFileWriter.SaveVectorOptions()
options.driverName = "ESRI Shapefile"
options.createSpatialIndex = False
transform_context = QgsProject.instance().transformContext()
error = QgsVectorFileWriter.writeAsVectorFormatV2(
    layer_A, chemin_complet_shp, transform_context, options
)
if error[0] == QgsVectorFileWriter.NoError:
    print(f"✅ Export SHP réussi : {chemin_complet_shp}")
else:
    print(f"❌ Erreur lors de l'export SHP : {error}")

# === COPIE DU TEMPLATE XLSX ===
shutil.copy(chemin_template_xlsx, chemin_complet_xlsx)
print(f"✅ Fichier Excel copié depuis le template : {chemin_complet_xlsx}")


# === REMPLISSAGE DU FICHIER XLSX AVEC OPENPYXL ===
wb = load_workbook(chemin_complet_xlsx)
ws = wb.active
ws["A2"] = nom_fichier2

# === INDEX DES CHAMPS ===
index_numero_1 = layer_A.fields().indexFromName("NUMERO_1")
index_mat = layer_C.fields().indexFromName("MAT")
index_numero_2 = layer_C.fields().indexFromName("NUMERO_2")

# === DICTIONNAIRES DE CORRESPONDANCE ===
mat_to_numero2 = {}
mat_to_featureC = {}
for feature in layer_C.getFeatures():
    mat = feature[index_mat]
    if mat is not None:
        mat_to_featureC[mat] = feature
        numero_2 = feature[index_numero_2]
        if numero_2 is not None:
            mat_to_numero2[mat] = numero_2
# === CHAMPS À EXPORTER ===
champs_colonnes = {
    "DIAMETRE": "B", "ID_LIV": "C", "INSEE": "D", "TECHNO": "E", "DATE_1": "F", "OPE_1": "G",
    "MODELE_E_1": "H", "SERIE_E_1": "I", "MODELE_R_1": "J", "SERIE_R_1": "K", "INTENS_1": "L",
    "FREQ_1": "M", "MODELE_G_1": "N", "SERIE_G_1": "O", "CHARGE_1": "Q", "PROF_1": "P",
    "X_1": "R", "Y_1": "S", "Z_1_TN": "T", "DOP_1": "V", "PREC_XY_1": "W", "PREC_Z_1": "X",
    "PORTION": "Y", "SEGMENT_ID": "AX", "COMMENT": "AY"
}

champs_2_colonnes = {
    "DATE_2": "AB", "OPE_2": "AC", "MODELE_E_2": "AD", "SERIE_E_2": "AE", "MODELE_R_2": "AF",
    "SERIE_R_2": "AG", "INTENS_2": "AH", "FREQ_2": "AI", "MODELE_G_2": "AJ", "SERIE_G_2": "AK",
    "PROF_2": "AL", "X_2": "AN", "Y_2": "AO", "Z_2_TN": "AP", "DOP_2": "AR", "PREC_XY_2": "AS", "PREC_Z_2": "AT"
}
index_champs = {champ: layer_A.fields().indexFromName(champ) for champ in champs_colonnes}
index_champs_2 = {}
for champ in champs_2_colonnes:
    idx = layer_C.fields().indexFromName(champ)
    if idx == -1:
        print(f"⚠️ Champ manquant dans layer_C : {champ}")
    else:
        index_champs_2[champ] = idx

# === TRI DES ENTITÉS ===
features = list(layer_A.getFeatures())
features.sort(key=lambda f: f[index_numero_1] if f[index_numero_1] is not None else float('inf'))

# === DICTIONNAIRES DE CORRESPONDANCE ===
mat_to_numero2 = {}
mat_to_featureC = {}
for feature in layer_C.getFeatures():
    mat = feature[index_mat]
    if mat is not None:
        mat_str = str(mat)
        mat_to_featureC[mat_str] = feature
        numero_2 = feature[index_numero_2]
        if numero_2 is not None:
            mat_to_numero2[mat_str] = numero_2

# # === ÉCRITURE DANS EXCEL ===
for i, feature in enumerate(features):
    ligne = i + 14
    val_numero = feature[index_numero_1]
    if val_numero is None:
        continue
    if isinstance(val_numero, float) and val_numero.is_integer():
        val_numero = int(val_numero)
    val_numero_str = str(val_numero)
    ws[f"A{ligne}"] = val_numero

    if val_numero_str in mat_to_numero2:
        ws[f"AA{ligne}"] = mat_to_numero2[val_numero_str]

    if val_numero_str in mat_to_featureC:
        featureC = mat_to_featureC[val_numero_str]
        for champ, col in champs_2_colonnes.items():
            if champ not in index_champs_2:
                continue
            valeur = featureC[index_champs_2[champ]]
            if valeur is None or str(valeur).strip().upper() == "NULL":
                continue
            if champ in ["DOP_2", "PREC_XY_2", "PREC_Z_2"]:
                try:
                    valeur = float(valeur)
                except Exception:
                    continue
                ws[f"{col}{ligne}"] = valeur
                continue
            if isinstance(valeur, QDate):
                valeur = valeur.toString("dd/MM/yyyy")
            elif isinstance(valeur, numbers.Number) and champ not in ["SERIE_R_2", "SERIE_G_2"]:
                valeur = str(valeur).replace(".", ",")
            else:
                valeur = str(valeur)
            ws[f"{col}{ligne}"] = valeur
    else:
        print(f"⚠️ Aucune correspondance trouvée dans layer_C pour NUMERO_1 = {val_numero_str}")

    for champ, col in champs_colonnes.items():
        # CHARGE_1 is handled separately to preserve formulas
        if champ == "CHARGE_1":
            valeur = feature[index_champs[champ]]
            if valeur == 0:
                cell = ws[f"{col}{ligne}"]
                cell._value = 0  # Overwrite formula with 0
                cell.data_type = 'n'
                print(f"✅ CHARGE_1 = 0 written in {col}{ligne}, formula removed.")
            # If CHARGE_1 is None or not 0, do nothing (preserve formula)
            continue

        valeur = feature[index_champs[champ]]
        if valeur is None or str(valeur).strip().upper() == "NULL":
            continue
        if champ in ["DOP_1", "PREC_XY_1", "PREC_Z_1"]:
            try:
                valeur = float(valeur)
            except Exception:
                continue
            ws[f"{col}{ligne}"] = valeur
            continue
        if champ == "SEGMENT_ID":
            try:
                valeur = int(float(valeur))
            except Exception:
                continue
            ws[f"{col}{ligne}"] = valeur
            continue
        if isinstance(valeur, QDate):
            valeur = valeur.toString("dd/MM/yyyy")
        elif isinstance(valeur, numbers.Number) and champ not in ["SERIE_R_1", "SERIE_G_1"]:
            valeur = str(valeur).replace(".", ",")
        else:
            valeur = str(valeur)
        ws[f"{col}{ligne}"] = valeur





# === FORMATS SPÉCIAUX ===
for row in range(14, 14 + layer_A.featureCount()):
    # Format mm
    try:
        cell = ws[f"B{row}"]
        if cell.value is None or cell.value == "":
            cell.value = ""
            cell.number_format = '#" mm"'
            continue
        if isinstance(cell.value, str):
            cell.value = float(cell.value.replace(",", "."))
        cell.number_format = '#" mm"'
    except Exception:
        pass

    # Format mA
    for col in ["L", "AH"]:
        try:
            cell = ws[f"{col}{row}"]
            if cell.value is None or cell.value == "":
                cell.value = ""
                cell.number_format = '#" mA"'
                continue
            if isinstance(cell.value, str):
                cell.value = float(cell.value.replace(",", "."))
            cell.number_format = '#" mA"'
        except Exception:
            pass

    # Format Hz
    for col in ["M", "AI"]:
        try:
            cell = ws[f"{col}{row}"]
            if cell.value is None or cell.value == "":
                cell.value = ""
                cell.number_format = '#" Hz"'
                continue
            if isinstance(cell.value, str):
                cell.value = float(cell.value.replace(",", "."))
            cell.number_format = '#" Hz"'
        except Exception:
            pass

    # Format 0.000" m" pour les coordonnées
    for col in ["R", "S", "T", "AN", "AO", "AP"]:
        try:
            cell = ws[f"{col}{row}"]
            if cell.value is None or cell.value == "":
                cell.value = ""
                cell.number_format = '0.000" m"'
                continue
            if isinstance(cell.value, str):
                cell.value = round(float(cell.value.replace(",", ".")), 3)
            cell.number_format = '0.000" m"'
        except Exception:
            pass
			
    # Format 0.00" m" pour les  profondeurs
    for col in ["P", "AL"]:
        try:
            cell = ws[f"{col}{row}"]
            if cell.value is None or cell.value == "":
                cell.value = ""
                cell.number_format = '0.00" m"'
                continue
            if isinstance(cell.value, str):
                cell.value = round(float(cell.value.replace(",", ".")), 3)
            cell.number_format = '0.00" m"'
        except Exception:
            pass			

    # Format texte
    for col in ["K", "O", "AG", "AK"]:
        ws[f"{col}{row}"].number_format = "@"

    # Format 0.00 pour DOP et précision
    for col in ["V", "W", "X", "AR", "AS", "AT"]:
        try:
            cell = ws[f"{col}{row}"]
            if cell.value is None or cell.value == "":
                cell.value = ""
                cell.number_format = '0.00'
                continue
            if isinstance(cell.value, str):
                cell.value = float(cell.value.replace(",", "."))
            cell.number_format = '0.00'
        except Exception:
            pass

    # Format entier pour SEGMENT_ID
    try:
        cell = ws[f"AX{row}"]
        if cell.value is None or cell.value == "":
            cell.value = ""
            cell.number_format = '0'
            continue
        if isinstance(cell.value, str):
            cell.value = int(float(cell.value.replace(",", ".")))
        elif isinstance(cell.value, float):
            cell.value = int(cell.value)
        cell.number_format = '0'
    except Exception:
        pass




# === SAUVEGARDE SÉCURISÉE ===

# Vérifie que le dossier de destination existe
if not os.path.exists(chemin_export_EXCEL):
    try:
        os.makedirs(chemin_export_EXCEL)
        print(f"📁 Dossier créé : {chemin_export_EXCEL}")
    except Exception as e:
        raise OSError(f"❌ Impossible de créer le dossier : {chemin_export_EXCEL}\n{e}")

# Vérifie que le chemin n'est pas trop long
if len(chemin_complet_xlsx) > 255:
    raise OSError(f"❌ Le chemin du fichier est trop long : {chemin_complet_xlsx}")

# Vérifie que le fichier n'est pas ouvert ou verrouillé
try:
    with open(chemin_complet_xlsx, 'a'):
        pass
except PermissionError:
    raise PermissionError(f"❌ Le fichier est peut-être déjà ouvert dans Excel : {chemin_complet_xlsx}")

# Sauvegarde finale
try:
    wb.save(chemin_complet_xlsx)
    wb.close()
    print(f"✅ Fichier Excel exporté et rempli : {chemin_complet_xlsx}")
except Exception as e:
    raise OSError(f"❌ Erreur lors de la sauvegarde du fichier Excel : {e}")


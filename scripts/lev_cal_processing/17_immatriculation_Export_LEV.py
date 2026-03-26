import os
import shutil
import numbers
from openpyxl import load_workbook
from PyQt5.QtCore import QDate
from qgis.core import (
    QgsProject,
    QgsSpatialIndex,
    QgsVectorFileWriter,
    QgsPointXY
)

# === PARAMÈTRES ===
chemin_export_SHP = r"S:\09-Production\CLIENTS\STORENGY\25-0594 DETE CLASSE A GERMIGNY\Travail\DAO\PM6\SGMY_NG_PM6_RB_001\SGMY_NG_PM6_001\2_DONNEES\2.2_SHAPES" #remplacez CHEMIN_VERS par votre bon chemin
chemin_export_EXCEL = r"S:\09-Production\CLIENTS\STORENGY\25-0594 DETE CLASSE A GERMIGNY\Travail\DAO\PM6\SGMY_NG_PM6_RB_001\SGMY_NG_PM6_001\2_DONNEES\2.1_EXCEL" #remplacez CHEMIN_VERS par votre bon chemin
chemin_template_xlsx = r"S:\09-Production\CLIENTS\STORENGY\25-0594 DETE CLASSE A GERMIGNY\Travail\MING\Templates\template_LEV.xlsx"
numero_puit = "PM3_001" #remplacez les X par les numéros de puit et CHRONO
layer_LEV = QgsProject.instance().mapLayersByName("LEV")[0] #remplacez par le nom de votre couche (normalement LEV)O
champ_numero = "NUMERO"
numero_depart = 8000

# === EXTRACTION DE typ_reseau DEPUIS IDOBJET ===
valeurs_idobjet = layer_LEV.uniqueValues(layer_LEV.fields().indexFromName("IDOBJET"))
if not valeurs_idobjet:
    raise ValueError("❌ Aucune valeur trouvée dans le champ IDOBJET.")
idobjet = list(valeurs_idobjet)[0]
typ_reseau = idobjet.split("SGMY_")[1].split("_PM")[0]
valeur_id_liv = f"SGMY_{typ_reseau}_{numero_puit}"

# === CRÉATION D'UN INDEX SPATIAL ===
index_spatial = QgsSpatialIndex(layer_LEV.getFeatures())
features = list(layer_LEV.getFeatures())
points = [(f.id(), f.geometry().asPoint()) for f in features]

# === POINT DE DÉPART : NORD-OUEST ===
point_depart_id, point_depart = min(points, key=lambda p: (-p[1].y(), p[1].x()))
ordre_points = [point_depart_id]
visités = set(ordre_points)
courant = point_depart

# === TRI DE PROXIMITÉ ===
while len(ordre_points) < len(points):
    candidats = [p for p in points if p[0] not in visités]
    prochain_id, prochain_point = min(candidats, key=lambda p: courant.distance(QgsPointXY(p[1])))
    ordre_points.append(prochain_id)
    visités.add(prochain_id)
    courant = prochain_point

# === ATTRIBUTION DES NUMÉROS ET ID_LIV ===
layer_LEV.startEditing()
for i, fid in enumerate(ordre_points):
    feature = layer_LEV.getFeature(fid)
    feature[champ_numero] = numero_depart + i
    feature["ID_LIV"] = valeur_id_liv
    layer_LEV.updateFeature(feature)
layer_LEV.commitChanges()
print(f"✅ Numérotation et mise à jour ID_LIV terminées.")

# === EXPORT SHAPEFILE ===
nom_fichier = f"SGMY_{typ_reseau}_{numero_puit}_LEV"
chemin_complet_shp = os.path.join(chemin_export_SHP, f"{nom_fichier}.shp")
options = QgsVectorFileWriter.SaveVectorOptions()
options.driverName = "ESRI Shapefile"
options.createSpatialIndex = False
transform_context = QgsProject.instance().transformContext()
error = QgsVectorFileWriter.writeAsVectorFormatV2(layer_LEV, chemin_complet_shp, transform_context, options)
if error[0] == QgsVectorFileWriter.NoError:
    print(f"✅ Export SHP réussi : {chemin_complet_shp}")
else:
    print(f"❌ Erreur lors de l'export SHP : {error}")

# === EXPORT EXCEL ===
chemin_complet_xlsx = os.path.join(chemin_export_EXCEL, f"{nom_fichier}.xlsx")
shutil.copy(chemin_template_xlsx, chemin_complet_xlsx)
wb = load_workbook(chemin_complet_xlsx)
ws = wb.active
ws["A2"] = valeur_id_liv
champs_colonnes = {
    "NUMERO": "A", "IDOBJET": "B", "ID_LIV": "C", "INSEE": "D", "TECHNO": "E", "TYPE": "F",
    "DATE": "G", "OPE": "H", "MODELE_G": "I", "SERIE_G": "J", "X": "K", "Y": "L", "Z": "M",
    "DOP": "N", "PREC_XY": "O", "PREC_Z": "P", "COMMENT": "Q"
}
index_champs = {}
for champ in champs_colonnes:
    idx = layer_LEV.fields().indexFromName(champ)
    if idx == -1:
        print(f"⚠️ Champ manquant dans layer_LEV : {champ}")
    else:
        index_champs[champ] = idx

# === TRI PAR NUMERO CROISSANT ===
features_sorted = sorted(layer_LEV.getFeatures(), key=lambda f: f["NUMERO"] if f["NUMERO"] is not None else float('inf'))

for i, feature in enumerate(features_sorted):
    ligne = i + 14
    for champ, col in champs_colonnes.items():
        if champ not in index_champs:
            continue
        valeur = feature[index_champs[champ]]
        if valeur is None or str(valeur).strip().upper() == "NULL":
            continue
        if champ in ["DOP", "PREC_XY", "PREC_Z"]:
            try:
                valeur = float(valeur)
            except Exception:
                continue
            ws[f"{col}{ligne}"] = valeur
            continue
        if champ == "NUMERO":
            try:
                valeur = int(float(valeur))
            except Exception:
                continue
            ws[f"{col}{ligne}"] = valeur
            continue
        if isinstance(valeur, QDate):
            valeur = valeur.toString("dd/MM/yyyy")
        elif isinstance(valeur, numbers.Number) and champ not in ["SERIE_G"]:
            valeur = str(valeur).replace(".", ",")
        else:
            valeur = str(valeur)
        ws[f"{col}{ligne}"] = valeur

# === FORMATS SPÉCIAUX ===
for row in range(14, 14 + len(features_sorted)):
    for col in ["K", "L", "M"]:  # Coordonnées et Z
        try:
            cell = ws[f"{col}{row}"]
            if cell.value is None or cell.value == "":
                cell.value = ""
                cell.number_format = '0.00" m"'
                continue
            if isinstance(cell.value, str):
                cell.value = float(cell.value.replace(",", "."))
            cell.number_format = '0.00" m"'
        except Exception:
            pass
    for col in ["N", "O", "P"]:  # DOP, PREC_XY, PREC_Z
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
    for col in ["J"]:  # SERIE_G
        ws[f"{col}{row}"].number_format = "@"
    try:
        cell = ws[f"A{row}"]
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

wb.save(chemin_complet_xlsx)
wb.close()
print(f"✅ Fichier Excel exporté et rempli : {chemin_complet_xlsx}")

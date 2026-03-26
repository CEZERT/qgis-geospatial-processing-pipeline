import os
import shutil
import numbers
from openpyxl import load_workbook
from PyQt5.QtCore import QDate
from qgis.core import (
    QgsProject,
    QgsVectorFileWriter,
    QgsPointXY
)

# === PARAMÈTRES ===
chemin_export_SHP = r"S:\09-Production\CLIENTS\STORENGY\25-0594 DETE CLASSE A GERMIGNY\Travail\DAO\CR18\SGMY_BT_CR18_MM_001\SGMY_BT_CR18_001\2_DONNEES\2.2_SHAPES"
chemin_export_EXCEL = r"S:\09-Production\CLIENTS\STORENGY\25-0594 DETE CLASSE A GERMIGNY\Travail\DAO\CR18\SGMY_BT_CR18_MM_001\SGMY_BT_CR18_001\2_DONNEES\2.1_EXCEL"
chemin_template_xlsx = r"S:\09-Production\CLIENTS\STORENGY\25-0594 DETE CLASSE A GERMIGNY\Travail\MING\Templates\template_CAL.xlsx"
numero_puit = "PM3_001"
layer_CAL = QgsProject.instance().mapLayersByName("CAL")[0]
layer_DET = QgsProject.instance().mapLayersByName("DET")[0]  
numero_depart = 7000
champ_numero = "NUMERO"

# === EXTRACTION DE typ_reseau DEPUIS ID_LIV ===
valeurs_idliv = layer_DET.uniqueValues(layer_DET.fields().indexFromName("ID_LIV"))
if not valeurs_idliv:
    raise ValueError("❌ Aucune valeur trouvée dans le champ ID_LIV.")
idliv = list(valeurs_idliv)[0]
typ_reseau = idliv.split("SGMY_")[1].split("_PM")[0]
valeur_id_liv = f"SGMY_{typ_reseau}_{numero_puit}"

# === TRI DES POINTS PAR PROXIMITÉ (NORD-OUEST -> SUD-EST) ===
features = list(layer_CAL.getFeatures())
points = [(f.id(), f.geometry().asPoint()) for f in features]
point_depart_id, point_depart = min(points, key=lambda p: (-p[1].y(), p[1].x()))
ordre_points = [point_depart_id]
visités = set(ordre_points)
courant = point_depart

while len(ordre_points) < len(points):
    candidats = [p for p in points if p[0] not in visités]
    prochain_id, prochain_point = min(candidats, key=lambda p: courant.distance(QgsPointXY(p[1])))
    ordre_points.append(prochain_id)
    visités.add(prochain_id)
    courant = prochain_point

# === ATTRIBUTION DES NUMÉROS ET ID_LIV ===
layer_CAL.startEditing()
for i, fid in enumerate(ordre_points):
    feature = layer_CAL.getFeature(fid)
    feature[champ_numero] = numero_depart + i
    feature["ID_LIV"] = valeur_id_liv
    layer_CAL.updateFeature(feature)
layer_CAL.commitChanges()
print(f"✅ Numérotation et mise à jour ID_LIV terminées.")

# === EXPORT SHAPEFILE ===
nom_fichier = f"{valeur_id_liv}_CAL"
chemin_complet_shp = os.path.join(chemin_export_SHP, f"{nom_fichier}.shp")

options = QgsVectorFileWriter.SaveVectorOptions()
options.driverName = "ESRI Shapefile"
options.createSpatialIndex = False
transform_context = QgsProject.instance().transformContext()
error = QgsVectorFileWriter.writeAsVectorFormatV2(layer_CAL, chemin_complet_shp, transform_context, options)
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
    "NUMERO": "A", "ID_LIV": "B", "INSEE": "C", "TECHNO": "D", "TYPE": "E",
    "DATE": "F", "OPE": "G", "MODELE_G": "H", "SERIE_G": "I", "X": "J", "Y": "K", "Z": "L",
    "DOP": "M", "PREC_XY": "N", "PREC_Z": "O", "COMMENT": "P"
}
index_champs = {}
for champ in champs_colonnes:
    idx = layer_CAL.fields().indexFromName(champ)
    if idx != -1:
        index_champs[champ] = idx
    else:
        print(f"⚠️ Champ manquant : {champ}")

features_sorted = sorted(layer_CAL.getFeatures(), key=lambda f: f["NUMERO"] if f["NUMERO"] is not None else float('inf'))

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
        elif isinstance(valeur, numbers.Number) and champ != "SERIE_G":
            valeur = str(valeur).replace(".", ",")
        else:
            valeur = str(valeur)
        ws[f"{col}{ligne}"] = valeur

# === FORMATS SPÉCIAUX ===
for row in range(14, 14 + len(features_sorted)):
    for col in ["J", "K", "L"]:
        try:
            cell = ws[f"{col}{row}"]
            if isinstance(cell.value, str):
                cell.value = float(cell.value.replace(",", "."))
            cell.number_format = '0.00" m"'
        except:
            pass
    for col in ["M", "N", "O"]:
        try:
            cell = ws[f"{col}{row}"]
            if isinstance(cell.value, str):
                cell.value = float(cell.value.replace(",", "."))
            cell.number_format = '0.00'
        except:
            pass
    ws[f"I{row}"].number_format = "@"
    try:
        cell = ws[f"A{row}"]
        if isinstance(cell.value, str):
            cell.value = int(float(cell.value.replace(",", ".")))
        elif isinstance(cell.value, float):
            cell.value = int(cell.value)
        cell.number_format = '0'
    except:
        pass

wb.save(chemin_complet_xlsx)
wb.close()
print(f"✅ Fichier Excel exporté et rempli : {chemin_complet_xlsx}")

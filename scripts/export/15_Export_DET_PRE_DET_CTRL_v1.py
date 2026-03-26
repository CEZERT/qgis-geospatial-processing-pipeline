import os
from qgis.core import (
    QgsProject,
    QgsVectorFileWriter
)

# === PARAMÈTRES À MODIFIER ===
chemin_export = r"S:\09-Production\CLIENTS\STORENGY\25-0594 DETE CLASSE A GERMIGNY\Travail\DAO\PM1\SGMY_BT_PM1_MM_001\SGMY_BT_PM1_001\2_DONNEES\2.2_SHAPES" #remplacez CHEMIN_VERS par votre bon chemin
numero_puit = "PM3_001" #remplacez les X par les numéros de puit et CHRONO
nom_champ_typ_reseau = "TYP_RESEAU"

# === RÉCUPÉRATION DES COUCHES ===
layer_TRACE = QgsProject.instance().mapLayersByName("DET_PRE_Fusionnée")[0] #remplacez par le nom de votre couche (normalement DET_PRE_Fusionnée)
layer_CTRL = QgsProject.instance().mapLayersByName("DET_CTRL")[0] #remplacez par nom de votre couche (normalement DET_CTRL)

# === EXTRACTION DE LA VALEUR UNIQUE DE TYP_RESEAU ===
valeurs_typ_reseau = layer_TRACE.uniqueValues(layer_TRACE.fields().indexFromName(nom_champ_typ_reseau))
if len(valeurs_typ_reseau) != 1:
    raise ValueError("La couche TRACE doit contenir une seule valeur unique dans le champ TYP_RESEAU.")
typ_reseau = list(valeurs_typ_reseau)[0]

# === EXPORT DE LA COUCHE TRACE ===
nom_fichier_TRACE = f"SGMY_{typ_reseau}_{numero_puit}_DET_PRE"
chemin_complet_trace = os.path.join(chemin_export, f"{nom_fichier_TRACE}.shp")

options = QgsVectorFileWriter.SaveVectorOptions()
options.driverName = "ESRI Shapefile"
options.createSpatialIndex = False
transform_context = QgsProject.instance().transformContext()

error_trace = QgsVectorFileWriter.writeAsVectorFormatV2(
    layer_TRACE, chemin_complet_trace, transform_context, options
)

if error_trace[0] == QgsVectorFileWriter.NoError:
    print(f"Export TRACE réussi : {chemin_complet_trace}")
else:
    print(f"Erreur lors de l'export TRACE : {error_trace}")



# === EXPORT DE LA COUCHE CTRL ===
nom_fichier_CTRL = f"SGMY_{typ_reseau}_{numero_puit}_DET_CTRL"
chemin_complet_ctrl = os.path.join(chemin_export, f"{nom_fichier_CTRL}.shp")

error_ctrl = QgsVectorFileWriter.writeAsVectorFormatV2(
    layer_CTRL, chemin_complet_ctrl, transform_context, options
)

if error_ctrl[0] == QgsVectorFileWriter.NoError:
    print(f"Export CTRL réussi : {chemin_complet_ctrl}")
else:
    print(f"Erreur lors de l'export CTRL : {error_ctrl}")

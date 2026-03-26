# Applique un style aux étiquettes pour un affichage correcte du plan dwg sur l2m

from qgis.core import (
    QgsProject,
    QgsPalLayerSettings,
    QgsVectorLayerSimpleLabeling,
    QgsTextFormat,
    QgsUnitTypes
)
from qgis.PyQt.QtGui import QFont

# Accéder à toutes les couches du projet
project = QgsProject.instance()
layers = list(project.mapLayers().values())

# Noms des couches à exclure
excluded_layers = ["cloture_site_V0", "SETZ_PUITS", "cloture", "numero_puit"]

# Fonction pour appliquer les paramètres d'étiquetage avec prévention stricte de chevauchement
def apply_labeling(layer, repeat_distance):
    # Récupérer les paramètres d'étiquetage actuels
    settings = layer.labeling().settings() if layer.labeling() else QgsPalLayerSettings()
    
    # Mettre à jour les paramètres d'étiquetage
    settings.enabled = True
    settings.placement = QgsPalLayerSettings.Line  # Place les étiquettes sur les lignes
    settings.avoidOverlap = True  # Active la détection de chevauchement strictement
    settings.repeatDistance = repeat_distance  # Distance minimale entre les étiquettes (en unités de carte)
    settings.maxCurvedLabelAngle = 30  # Angle maximal pour les étiquettes courbées
    
    # Définir le format du texte
    text_format = QgsTextFormat()
    text_format.setFont(QFont("Arial", 10))  # Définir la police
    text_format.setSize(0.6)  # Taille des étiquettes en unités de carte
    text_format.setSizeUnit(QgsUnitTypes.RenderMapUnits)  # Utiliser des unités de carte
    
    settings.setFormat(text_format)
    
    labeling = QgsVectorLayerSimpleLabeling(settings)
    layer.setLabeling(labeling)
    layer.setLabelsEnabled(True)

    # Rafraîchir la couche
    layer.triggerRepaint()

# Appliquer un repeatDistance fixe pour toutes les couches
repeat_distance = 300  # Distance minimale entre les étiquettes (en unités de carte)
for layer in layers:
    if layer.type() == QgsMapLayer.VectorLayer and layer.name() not in excluded_layers:  # Vérifie si c'est une couche vectorielle et non exclue
        apply_labeling(layer, repeat_distance)

print("Les étiquettes ont été mises à jour avec prévention stricte de chevauchement en unités de carte.")

from qgis.PyQt.QtCore import QVariant
from qgis.core import (
    QgsProject,
    QgsFeature,
    QgsGeometry,
    QgsPointXY,
    QgsSpatialIndex,
    QgsField,
    QgsFeatureRequest,
    QgsCoordinateTransform,
    QgsCoordinateReferenceSystem,
    QgsVectorLayer
)
from qgis.gui import QgsMapToolEmitPoint
import random

# Récupération des couches
layer_a = iface.activeLayer()
layer_b = QgsProject.instance().mapLayersByName('DET')[0]

# Champs nécessaires
champs_necessaires = [
    'MAT', 'DIAMETRE', 'ID_LIV', 'INSEE', 'COMMUNE', 'TECHNO',
    'PORTION', 'SEGMENT_ID', 'ID_PLAN', 'ENTREPRISE', 'LOT_LIV',
    'OPE_2', 'MODELE_E_2', 'SERIE_E_2', 'MODELE_R_2', 'SERIE_R_2', 'MODELE_G_2', 'SERIE_G_2',
    'DATE_2', 'FREQ_2', 'INTENS_2', 'PROF_2', 'Z_2_TN', 'X_2', 'Y_2'
]

# Ajout des champs manquants dans layer_a
champs_existants = [field.name() for field in layer_a.fields()]
provider = layer_a.dataProvider()
nouv_champs = [QgsField(champ, QVariant.String) for champ in champs_necessaires if champ not in champs_existants]
if nouv_champs:
    provider.addAttributes(nouv_champs)
    layer_a.updateFields()

# Création d’un index spatial pour la couche B
index_b = QgsSpatialIndex(layer_b.getFeatures())

# Fonction pour variation aléatoire autour d'une valeur
def valeur_avec_variation_autour(base, variation):
    try:
        base = float(base)
        return base + random.uniform(-variation, variation)
    except (TypeError, ValueError):
        return None

# Fonction pour variation aléatoire positive (entier)
def valeur_avec_variation_positive(base, variation):
    try:
        base = float(base)
    except (TypeError, ValueError):
        return 1

    for _ in range(10):
        val = base + random.uniform(-variation, variation)
        if val > 0:
            return int(round(val))
    return 1

# Création d'une couche mémoire pour les buffers de 10 cm autour de layer_b
buffer_layer = QgsVectorLayer('Polygon?crs=' + layer_b.crs().authid(), 'Buffer_10cm', 'memory')
buffer_provider = buffer_layer.dataProvider()
buffer_provider.addAttributes([QgsField('ID', QVariant.Int)])
buffer_layer.updateFields()

features = []
for i, feat in enumerate(layer_b.getFeatures()):
    geom = feat.geometry()
    buffer_geom = geom.buffer(0.1, 8)  # 0.1 mètre = 10 cm
    buffer_feat = QgsFeature(buffer_layer.fields())
    buffer_feat.setGeometry(buffer_geom)
    buffer_feat.setAttribute('ID', i)
    features.append(buffer_feat)

buffer_provider.addFeatures(features)
buffer_layer.updateExtents()
QgsProject.instance().addMapLayer(buffer_layer)

# Définir une opacité de 50 % sur la couche de buffer
buffer_layer.renderer().symbol().setOpacity(0.5)
buffer_layer.triggerRepaint()

# Outil de clic personnalisé
class PointCreatorTool(QgsMapToolEmitPoint):
    def __init__(self, canvas):
        super().__init__(canvas)
        self.canvas = canvas

    def canvasReleaseEvent(self, event):
        point = self.toMapCoordinates(event.pos())
        geom = QgsGeometry.fromPointXY(QgsPointXY(point))

        new_feature = QgsFeature(layer_a.fields())
        new_feature.setGeometry(geom)

        # Trouver le point le plus proche dans la couche A
        nearest_a = None
        min_dist_a = float('inf')
        for feat in layer_a.getFeatures():
            dist = geom.distance(feat.geometry())
            if dist > 0 and dist < min_dist_a:
                min_dist_a = dist
                nearest_a = feat

        # Trouver le point le plus proche dans la couche B
        nearest_ids = index_b.nearestNeighbor(point, 1)
        if not nearest_ids:
            return
        nearest_b = next(layer_b.getFeatures(QgsFeatureRequest().setFilterFids(nearest_ids)))

        # Mise à jour des attributs depuis couche A
        if nearest_a:
            for field in ['OPE_2', 'MODELE_E_2', 'SERIE_E_2', 'MODELE_R_2', 'SERIE_R_2', 'MODELE_G_2', 'SERIE_G_2']:
                if field in layer_a.fields().names():
                    new_feature.setAttribute(field, nearest_a[field])

        # Mise à jour depuis couche B
        champs_b_directs = [
            'DIAMETRE', 'NUMERO_1', 'ID_LIV', 'INSEE', 'COMMUNE',
            'TECHNO', 'PORTION', 'SEGMENT_ID', 'ID_PLAN', 'ENTREPRISE', 'LOT_LIV',
            'DATE_1', 'FREQ_1', 'INTENS_1', 'PROF_1', 'Z_1_TN'
        ]
        for champ in champs_b_directs:
            if champ in layer_b.fields().names():
                val = nearest_b[champ]
                if champ == 'NUMERO_1' and 'MAT' in layer_a.fields().names():
                    new_feature.setAttribute('MAT', val)
                elif champ == 'DATE_1' and 'DATE_2' in layer_a.fields().names():
                    new_feature.setAttribute('DATE_2', val)
                elif champ == 'FREQ_1' and 'FREQ_2' in layer_a.fields().names():
                    new_feature.setAttribute('FREQ_2', val)
                elif champ == 'INTENS_1' and 'INTENS_2' in layer_a.fields().names():
                    new_feature.setAttribute('INTENS_2', valeur_avec_variation_positive(val, 5))
                elif champ == 'Z_1_TN' and 'Z_2_TN' in layer_a.fields().names():
                    z_val = valeur_avec_variation_autour(val, 0.04)
                    if z_val is not None:
                        new_feature.setAttribute('Z_2_TN', round(z_val, 3))
                elif champ == 'PROF_1' and 'PROF_2' in layer_a.fields().names():
                    prof_val = valeur_avec_variation_autour(val, 0.04)
                    if prof_val is not None:
                        new_feature.setAttribute('PROF_2', round(prof_val, 2))
                else:
                    if champ in layer_a.fields().names():
                        new_feature.setAttribute(champ, val)

        # Calcul des coordonnées X_2 et Y_2 en EPSG:2154
        crs_src = canvas.mapSettings().destinationCrs()
        crs_dest = QgsCoordinateReferenceSystem('EPSG:2154')
        transform = QgsCoordinateTransform(crs_src, crs_dest, QgsProject.instance())
        point_2154 = transform.transform(point)

        if 'X_2' in layer_a.fields().names():
            new_feature.setAttribute('X_2', round(point_2154.x(), 3))
        if 'Y_2' in layer_a.fields().names():
            new_feature.setAttribute('Y_2', round(point_2154.y(), 3))

        # Ajouter le point à la couche A
        layer_a.startEditing()
        layer_a.addFeature(new_feature)
        layer_a.updateExtents()
        layer_a.triggerRepaint()

# Activer l’outil
canvas = iface.mapCanvas()
tool = PointCreatorTool(canvas)
canvas.setMapTool(tool)

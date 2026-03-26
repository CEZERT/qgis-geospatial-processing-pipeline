from qgis.core import (
    QgsProject,
    QgsFeature,
    QgsGeometry,
    QgsWkbTypes,
    QgsDistanceArea,
    QgsCoordinateReferenceSystem,
    QgsField
)
from PyQt5.QtGui import QColor
from PyQt5.QtCore import QVariant

def copier_element(layer_a, layer_b, selected_feature_id):
    # Récupérer l'élément sélectionné dans la couche A
    feature_a = None
    for feature in layer_a.getFeatures():
        if feature.id() == selected_feature_id:
            feature_a = feature
            break

    if not feature_a:
        print("Élément non trouvé dans la couche A")
        return

    # Vérifier que la géométrie est un point
    if feature_a.geometry().type() != QgsWkbTypes.PointGeometry:
        print("La géométrie de l'entité sélectionnée n'est pas un point.")
        return

    point_xy = feature_a.geometry().asPoint()
    nouveau_point = QgsFeature()
    nouveau_point.setGeometry(QgsGeometry.fromPointXY(point_xy))

    # Récupérer les champs TYPE et Z
    try:
        type_valeur = feature_a['TYPE']
        type_valeur2 = feature_a['Z']
    except KeyError as e:
        print(f"Champ manquant dans la couche A : {e}")
        return

    attributs = [None] * len(layer_b.fields())
    try:
        attributs[layer_b.fields().indexFromName('X_1')] = point_xy.x()
        attributs[layer_b.fields().indexFromName('Y_1')] = point_xy.y()
    except IndexError:
        print("Les champs X_1 ou Y_1 n'existent pas dans la couche B")
        return

    point_amont, point_aval = trouver_points_proches(layer_b, point_xy)

    if not point_amont and not point_aval:
        print("Aucun point amont ni aval trouvé dans la couche B. Opération annulée.")
        return
    elif not point_amont:
        print("Point amont non trouvé. Utilisation du point aval uniquement.")
        closest_feature = point_aval
    elif not point_aval:
        print("Point aval non trouvé. Utilisation du point amont uniquement.")
        closest_feature = point_amont
    else:
        distance_amont = point_xy.distance(point_amont.geometry().asPoint())
        distance_aval = point_xy.distance(point_aval.geometry().asPoint())
        closest_feature = point_amont if distance_amont < distance_aval else point_aval

    # Champs spécifiques
    try:
        attributs[layer_b.fields().indexFromName('PROF_1')] = 0
        attributs[layer_b.fields().indexFromName('Z_1_TN')] = type_valeur2
        if type_valeur == "POINT DE SORTIE DE SOL SITE" or type_valeur == "LAMPADAIRE" or type_valeur == "CAPTEUR":
            attributs[layer_b.fields().indexFromName('COMMENT')] = type_valeur
        else:
            attributs[layer_b.fields().indexFromName('COMMENT')] = f"POINT {type_valeur} FICTIF"
        attributs[layer_b.fields().indexFromName('PORTION')] = 'P'
    except IndexError as e:
        print(f"Champ manquant dans la couche B : {e}")
        return

    for field_name in ['MODELE_E_1', 'SERIE_E_1', 'MODELE_R_1', 'SERIE_R_1']:
        try:
            attributs[layer_b.fields().indexFromName(field_name)] = None
        except IndexError:
            print(f"Le champ {field_name} n'existe pas dans la couche B")
            return

    for field_name in ['CHARGE_1', 'PROF_1', 'INTENS_1', 'FREQ_1']:
        try:
            attributs[layer_b.fields().indexFromName(field_name)] = 0
        except IndexError:
            print(f"Le champ {field_name} n'existe pas dans la couche B")
            return

    # Copier les autres champs depuis l'entité la plus proche
    for field in layer_b.fields():
        field_name = field.name()
        if field_name not in ['X_1', 'Y_1', 'Z_1_TN', 'PROF_1', 'COMMENT', 'MODEL_E_1', 'SERIE_E_1', 'MODELE_R_1', 'SERIE_R_1', 'INTENS_1', 'FREQ_1', 'CHARGE_1', 'PORTION']:
            try:
                attributs[layer_b.fields().indexFromName(field_name)] = closest_feature[field_name]
            except IndexError:
                print(f"Le champ {field_name} n'existe pas dans la couche B")
                return

    # Calcul de la distance au plus proche
    try:
        if point_amont and point_aval:
            distance_au_plus_proche = min(distance_amont, distance_aval)
        elif point_amont:
            distance_au_plus_proche = point_xy.distance(point_amont.geometry().asPoint())
        elif point_aval:
            distance_au_plus_proche = point_xy.distance(point_aval.geometry().asPoint())
        attributs[layer_b.fields().indexFromName('DISTANCE')] = distance_au_plus_proche
    except IndexError:
        print("Le champ DISTANCE n'existe pas dans la couche B")
        return

    nouveau_point.setAttributes(attributs)
    layer_b.startEditing()
    success, _ = layer_b.dataProvider().addFeatures([nouveau_point])
    if success:
        print("Point copié et ajouté avec succès dans la couche B")
        layer_b.commitChanges()
    else:
        print("Échec de l'ajout du point dans la couche B")
        layer_b.rollBack()
    layer_b.updateExtents()

def trouver_points_proches(layer, point_xy):
    distance_min_amont = float('inf')
    distance_min_aval = float('inf')
    point_amont = None
    point_aval = None

    for feature in layer.getFeatures():
        geom = feature.geometry()
        if geom.type() == QgsWkbTypes.PointGeometry:
            distance = point_xy.distance(geom.asPoint())
            if distance < distance_min_amont:
                distance_min_aval = distance_min_amont
                distance_min_amont = distance
                point_aval = point_amont
                point_amont = feature
            elif distance < distance_min_aval:
                distance_min_aval = distance
                point_aval = feature
    return point_amont, point_aval

# Utilisation
layer_a = iface.activeLayer()
layer_b = QgsProject.instance().mapLayersByName('DET')[0]

if layer_a and layer_b:
    selected_ids = layer_a.selectedFeatureIds()
    if selected_ids:
        copier_element(layer_a, layer_b, selected_ids[0])
    else:
        print("Aucune entité sélectionnée dans la couche A")
else:
    print("Couche A ou couche B non trouvée")

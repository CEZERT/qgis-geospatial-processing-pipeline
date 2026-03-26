from qgis.core import (
    QgsProject, QgsDistanceArea, QgsCoordinateTransform, QgsCoordinateReferenceSystem, QgsPointXY
)
from qgis.core import QgsVectorLayerSimpleLabeling, QgsPalLayerSettings, QgsTextFormat, QgsTextBufferSettings
from qgis.PyQt.QtGui import QColor, QFont

# Nom de la couche dans le projet QGIS
layer_name = "DET" #remplacez couche_DET par DET
layer = QgsProject.instance().mapLayersByName(layer_name)[0]

# Définir manuellement le numéro de puits
numero_puit = "PM3_001"  # À modifier manuellement par l'opérateur
diam_det = "100.0"   #....Diametre de la couche DET à renseigner par l'utilisateur

if not layer:
    print(f"Erreur : la couche '{layer_name}' n'a pas été trouvée dans le projet.")
else:
    layer.startEditing()

    # Préparer la transformation vers EPSG:2154
    crs_src = layer.crs()
    crs_dest = QgsCoordinateReferenceSystem("EPSG:2154")
    transform = QgsCoordinateTransform(crs_src, crs_dest, QgsProject.instance())

    # Réinitialiser les champs NUMERO_1 et DISTANCE, mettre à jour ID_LIV et calculer X_1 / Y_1
    for feature in layer.getFeatures():
        feature.setAttribute("NUMERO_1", None)
        feature.setAttribute("DISTANCE", None)

        typ_reseau = feature["ID_LIV"]
        if typ_reseau and "SGMY" not in typ_reseau:
            nouvelle_valeur = f"SGMY_{typ_reseau}_{numero_puit}"
            feature.setAttribute("ID_LIV", nouvelle_valeur)
            feature.setAttribute("DIAMETRE", diam_det)

        # Mise à jour des coordonnées X_1 et Y_1 en EPSG:2154
        geom = feature.geometry()
        if geom.isMultipart():
            pt = geom.asMultiPoint()[0]
        else:
            pt = geom.asPoint()

        pt_2154 = transform.transform(pt)
        feature.setAttribute("X_1", round(pt_2154.x(), 3))
        feature.setAttribute("Y_1", round(pt_2154.y(), 3))

        layer.updateFeature(feature)

    # Préparer les points à partir des champs X_1 et Y_1
    points = []
    for feature in layer.getFeatures():
        x = feature["X_1"]
        y = feature["Y_1"]
        if x is not None and y is not None:
            point = QgsPointXY(float(x), float(y))
            points.append({"feature": feature, "point": point})

    selected_features = layer.selectedFeatures()
    if not selected_features:
        print("Erreur : aucun point sélectionné.")
        layer.rollBack()
    else:
        start_feature = selected_features[0]
        x_start = start_feature["X_1"]
        y_start = start_feature["Y_1"]
        start_point = QgsPointXY(float(x_start), float(y_start))

        start_feature.setAttribute("NUMERO_1", 1000)
        start_feature.setAttribute("DISTANCE", 0.0)
        layer.updateFeature(start_feature)

        current_point = start_point
        remaining_points = [p for p in points if p["feature"].id() != start_feature.id()]
        distance_calc = QgsDistanceArea()

        for i in range(len(remaining_points)):
            next_point = min(remaining_points, key=lambda x: distance_calc.measureLine(current_point, x["point"]))
            distance = distance_calc.measureLine(current_point, next_point["point"])
            next_point["feature"].setAttribute("NUMERO_1", 1001 + i)
            next_point["feature"].setAttribute("DISTANCE", round(distance, 3))
            layer.updateFeature(next_point["feature"])
            current_point = next_point["point"]
            remaining_points.remove(next_point)

        if layer.commitChanges():
            print("Modifications enregistrées avec succès.")
        else:
            print("Erreur lors de l'enregistrement des modifications.")

        # Configuration des étiquettes
        label_settings = QgsPalLayerSettings()
        label_settings.fieldName = "NUMERO_1"
        label_settings.enabled = True
        text_format = QgsTextFormat()
        text_format.setFont(QFont("Arial", 8))
        text_format.setSize(8)
        text_format.setColor(QColor("black"))

        buffer_settings = QgsTextBufferSettings()
        buffer_settings.setEnabled(True)
        buffer_settings.setSize(1)
        buffer_settings.setColor(QColor("white"))

        text_format.setBuffer(buffer_settings)
        label_settings.setFormat(text_format)

        labeling = QgsVectorLayerSimpleLabeling(label_settings)
        layer.setLabeling(labeling)
        layer.setLabelsEnabled(True)
        layer.triggerRepaint()

        print("Les étiquettes du champ NUMERO_1 avec un buffer blanc sont maintenant affichées.")

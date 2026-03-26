import math
from qgis.core import (
    QgsProject,
    QgsVectorLayer,
    QgsGeometry,
    QgsFeature,
    QgsPointXY,
    QgsLineSymbol,
    QgsRuleBasedRenderer,
    QgsWkbTypes,
    QgsField,
    QgsPalLayerSettings,
    QgsVectorLayerSimpleLabeling,
    QgsTextFormat,
    QgsTextBufferSettings
)
from qgis.PyQt.QtCore import QVariant
from qgis.PyQt.QtGui import QColor

# calculer la distance entre deux points
def calculate_distance(point1, point2):
    return math.sqrt((point2.x() - point1.x())**2 + (point2.y() - point1.y())**2)

# calculer l'angle entre deux vecteurs
def calculate_angle(vector1, vector2):
    dot_product = vector1.x() * vector2.x() + vector1.y() * vector2.y()
    magnitude1 = math.sqrt(vector1.x()**2 + vector1.y()**2)
    magnitude2 = math.sqrt(vector2.x()**2 + vector2.y()**2)
    
    if magnitude1 == 0 or magnitude2 == 0:
        return 0
    
    angle = math.acos(dot_product / (magnitude1 * magnitude2))
    return math.degrees(angle)

# trouver le point le plus à l'extrémité
def find_extreme_points(points):
    min_x_point = min(points, key=lambda p: p.x())
    max_x_point = max(points, key=lambda p: p.x())
    min_y_point = min(points, key=lambda p: p.y())
    max_y_point = max(points, key=lambda p: p.y())
    
    return min_x_point, max_x_point, min_y_point, max_y_point

# Accéder à la couche DET
project = QgsProject.instance()
layer = project.mapLayersByName("DET")[0] #remplacer couche_DET par le nom de votre couche (normalement DET)

# Vérifier si la couche est une couche de points
if QgsWkbTypes.geometryType(layer.wkbType()) == QgsWkbTypes.PointGeometry:
    # Récupérer les points sélectionnés
    selected_features = layer.selectedFeatures()
    
    # Vérifier qu'il y a suffisamment de points sélectionnés
    if len(selected_features) < 3:
        print("Pas assez de points sélectionnés pour effectuer le traitement.")
    else:
        # Générer un nom unique pour la couche temporaire
        layer_name_base = "Lignes_de_sous-densité"
        existing_layers = [layer.name() for layer in project.mapLayers().values()]
        layer_name = layer_name_base
        counter = 1
        while layer_name in existing_layers:
            layer_name = f"{layer_name_base}_{counter}"
            counter += 1

        # Créer une nouvelle couche temporaire pour les lignes
        line_layer = QgsVectorLayer("LineString?crs=EPSG:2154", layer_name, "memory")
        line_layer.startEditing()
        
        # Ajouter les champs 'distance' et 'style' à la couche ligne
        line_layer.dataProvider().addAttributes([
            QgsField("distance", QVariant.Double, "numeric", 10, 3),
            QgsField("style", QVariant.String)
        ])
        line_layer.updateFields()
        
        # Initialiser la liste des points pour la ligne complète
        points = [feature.geometry().asPoint() for feature in selected_features]
        
        # Trouver les points les plus à l'extrémité
        min_x_point, max_x_point, min_y_point, max_y_point = find_extreme_points(points)
        
        # Déterminer le point de départ et le point de fin
        start_point = min_x_point if calculate_distance(min_x_point, max_x_point) > calculate_distance(min_y_point, max_y_point) else min_y_point
        end_point = max_x_point if calculate_distance(min_x_point, max_x_point) > calculate_distance(min_y_point, max_y_point) else max_y_point
        
        # Créer une ligne reliant tous les points de proche en proche
        current_point = start_point
        remaining_points = set(points)
        remaining_points.remove(current_point)
        
        previous_vector = None
        first_segment = True
        
        while remaining_points:
            next_point = min(remaining_points, key=lambda p: calculate_distance(current_point, p))
            distance = round(calculate_distance(current_point, next_point), 3)
            
            if first_segment and distance <= 3:
                style = 'courbe'
                color = 'blue'
                first_segment = False
            else:
                if previous_vector is not None:
                    current_vector = QgsPointXY(next_point.x() - current_point.x(), next_point.y() - current_point.y())
                    angle = calculate_angle(previous_vector, current_vector)
                    
                    if angle > 5:
                        style = 'courbe'
                        if distance > 2:
                            color = 'red'
                        else:
                            color = 'blue'
                    else:
                        style = 'droite'
                        if distance > 25:
                            color = 'red'
                        else:
                            color = 'blue'
                    
                    previous_vector = current_vector
                else:
                    style = 'droite'
                    color = 'blue'
                    previous_vector = QgsPointXY(next_point.x() - current_point.x(), next_point.y() - current_point.y())
            
            # Créer un segment de ligne avec la couleur et le style appropriés
            feature = QgsFeature()
            feature.setGeometry(QgsGeometry.fromPolylineXY([current_point, next_point]))
            feature.setAttributes([distance, style])
            line_layer.addFeature(feature)
            
            current_point = next_point
            remaining_points.remove(current_point)
        
        # Ajouter le segment final jusqu'au point de fin
        distance = round(calculate_distance(current_point, end_point), 2)
        
        if previous_vector is not None:
            current_vector = QgsPointXY(end_point.x() - current_point.x(), end_point.y() - current_point.y())
            angle = calculate_angle(previous_vector, current_vector)
            
            if angle > 5:
                style = 'courbe'
                if distance > 2:
                    color = 'red'
                else:
                    color = 'blue'
            else:
                style = 'droite'
                if distance > 25:
                    color = 'red'
                else:
                    color = 'blue'
        
        feature = QgsFeature()
        feature.setGeometry(QgsGeometry.fromPolylineXY([current_point, end_point]))
        feature.setAttributes([distance, style])
        line_layer.addFeature(feature)
        
        line_layer.commitChanges()
        
        # Appliquer un style basé sur des règles sur le champ 'distance' et 'style'
        root_rule = QgsRuleBasedRenderer.Rule(None)

        # Règle pour les distances inférieures à 25 en ligne droite (bleu)
        blue_rule_droite = QgsRuleBasedRenderer.Rule(QgsLineSymbol.createSimple({'color': 'blue', 'width': '0.8'}))
        blue_rule_droite.setFilterExpression('"distance" < 25 AND "style" = \'droite\'')
        root_rule.appendChild(blue_rule_droite)

        # Règle pour les distances inférieures à 2 en courbe (bleu)
        blue_rule_courbe = QgsRuleBasedRenderer.Rule(QgsLineSymbol.createSimple({'color': 'blue', 'width': '0.8'}))
        blue_rule_courbe.setFilterExpression('"distance" < 2 AND "style" = \'courbe\'')
        root_rule.appendChild(blue_rule_courbe)

        # Règle pour les distances supérieures ou égales à 25 en ligne droite (rouge)
        red_rule_droite = QgsRuleBasedRenderer.Rule(QgsLineSymbol.createSimple({'color': 'red', 'width': '0.8'}))
        red_rule_droite.setFilterExpression('"distance" >= 25 AND "style" = \'droite\'')
        root_rule.appendChild(red_rule_droite)

        # Règle pour les distances supérieures ou égales à 2 en courbe (rouge)
        red_rule_courbe = QgsRuleBasedRenderer.Rule(QgsLineSymbol.createSimple({'color': 'red', 'width': '0.8'}))
        red_rule_courbe.setFilterExpression('"distance" >= 2 AND "style" = \'courbe\'')
        root_rule.appendChild(red_rule_courbe)

        renderer = QgsRuleBasedRenderer(root_rule)


        
        line_layer.setRenderer(renderer)
        
        line_layer.triggerRepaint()
        
        # Ajouter la couche temporaire au projet
        QgsProject.instance().addMapLayer(line_layer)

        # Ajouter les étiquettes pour le champ 'distance'
        label_settings = QgsPalLayerSettings()
        label_settings.fieldName = "distance"
        label_settings.placement = QgsPalLayerSettings.Line
        label_settings.enabled = True

        text_format = QgsTextFormat()
        text_format.setSize(10)
        text_format.setColor(QColor("black"))

        # Ajouter un tampon avec un fond blanc
        buffer_settings = QgsTextBufferSettings()
        buffer_settings.setSize(1)
        buffer_settings.setColor(QColor("white"))
        buffer_settings.setEnabled(True)
        text_format.setBuffer(buffer_settings)

        label_settings.setFormat(text_format)

        labeling = QgsVectorLayerSimpleLabeling(label_settings)
        line_layer.setLabelsEnabled(True)
        line_layer.setLabeling(labeling)
        line_layer.triggerRepaint()

        print("La ligne reliant les points a été créée et ajoutée au projet avec les étiquettes.")
else:
    print("La couche DET n'est pas une couche de points.")

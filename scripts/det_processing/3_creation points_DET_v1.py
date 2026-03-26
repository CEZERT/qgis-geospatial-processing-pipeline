from qgis.core import (
    QgsProject,
    QgsPointXY,
    QgsFeature,
    QgsGeometry,
    QgsWkbTypes,
    QgsDistanceArea,
    QgsCoordinateReferenceSystem,
    QgsPalLayerSettings,
    QgsTextFormat,
    QgsTextBufferSettings,
    QgsVectorLayerSimpleLabeling,
)
from qgis.gui import QgsMapToolEmitPoint
from PyQt5.QtGui import QColor

class DensifierLineaire(QgsMapToolEmitPoint):
    def __init__(self, canvas, layer):
        self.canvas = canvas
        self.layer = layer
        QgsMapToolEmitPoint.__init__(self, self.canvas)
        print("Outil initialisé")
        print(f"Couche active : {self.layer.name()}")

        # Configurer les étiquettes
        self.configurer_etiquettes()

    def configurer_etiquettes(self):
        label_settings = QgsPalLayerSettings()
        label_settings.fieldName = "'Z_1_TN = ' || round(\"Z_1_TN\", 3) || ' P = ' || round(\"PROF_1\", 2)"
        label_settings.placement = QgsPalLayerSettings.AroundPoint  # Corrected placement for point layers
        label_settings.enabled = True

        text_format = QgsTextFormat()
        text_format.setSize(7)  # Diminuer la taille du texte
        text_format.setColor(QColor("black"))

        # Ajouter un tampon avec un fond blanc
        buffer_settings = QgsTextBufferSettings()
        buffer_settings.setSize(1)
        buffer_settings.setColor(QColor("white"))
        buffer_settings.setEnabled(True)
        text_format.setBuffer(buffer_settings)

        label_settings.setFormat(text_format)
        self.layer.setLabeling(QgsVectorLayerSimpleLabeling(label_settings))
        self.layer.setLabelsEnabled(True)
        self.canvas.refresh()

    def canvasReleaseEvent(self, event):
        point = self.toMapCoordinates(event.pos())
        print(f"Point cliqué : {point}")
        self.ajouter_point(point)

    def ajouter_point(self, point_xy):
        print(f"Ajout du point : {point_xy}")
        # Trouver les points amont et aval les plus proches
        point_amont, point_aval = self.trouver_points_proches(point_xy)
        #print(f"Points trouvés : amont={point_amont.id() if point_amont else None}, aval={point_aval.id() if point_aval else None}")

        if point_amont and point_aval:
            #print(f"Points trouvés : amont={point_amont.id()}, aval={point_aval.id()}")
            # Interpolation pondérée par l'inverse de la distance
            distance_amont = point_xy.distance(point_amont.geometry().asPoint())
            distance_aval = point_xy.distance(point_aval.geometry().asPoint())

            #print(f"Distances : amont={distance_amont}, aval={distance_aval}")

            if distance_amont == 0:
                z_nouveau_point = round(point_amont['Z_1_TN'],3)
                profondeur_nouveau_point = round(point_amont['PROF_1'],2)
            elif distance_aval == 0:
                z_nouveau_point = round(point_aval['Z_1_TN'],3)
                profondeur_nouveau_point = round(point_aval['PROF_1'],2)
            else:
                poids_amont = 1 / distance_amont
                poids_aval = 1 / distance_aval
                z_nouveau_point = round((point_amont['Z_1_TN'] * poids_amont + point_aval['Z_1_TN'] * poids_aval) / (poids_amont + poids_aval),3)
                profondeur_nouveau_point = round((point_amont['PROF_1'] * poids_amont + point_aval['PROF_1'] * poids_aval) / (poids_amont + poids_aval),2)

            # Créer un nouveau point
            nouveau_point = QgsFeature()
            nouveau_point.setGeometry(QgsGeometry.fromPointXY(point_xy))

            # Récupérer les attributs du point le plus proche
            if point_amont['COMMENT']:
                if point_aval['COMMENT']:
                    attributs = point_amont.attributes()
                else:
                    attributs = point_aval.attributes()
            else:
                attributs = point_amont.attributes()
            attributs[self.layer.fields().indexFromName('X_1')] = round(point_xy.x(),3)
            attributs[self.layer.fields().indexFromName('Y_1')] = round(point_xy.y(),3)
            attributs[self.layer.fields().indexFromName('Z_1_TN')] = z_nouveau_point
            attributs[self.layer.fields().indexFromName('PROF_1')] = profondeur_nouveau_point
            attributs[self.layer.fields().indexFromName('COMMENT')] = None

			

            # Définir les attributs du nouveau point
            nouveau_point.setAttributes(attributs)

            # Ajouter le point à la couche
            success, _ = self.layer.dataProvider().addFeatures([nouveau_point])
            if success:
                print("Point ajouté avec succès")
            else:
                print("Échec de l'ajout du point")
            self.layer.updateExtents()
            self.canvas.refresh()
        else:
            print("Points amont et aval non trouvés")

    def trouver_points_proches(self, point_xy):
        distance_min_amont = float('inf')
        distance_min_aval = float('inf')
        point_amont = None
        point_aval = None

        for feature in self.layer.getFeatures():
            geom = feature.geometry()
            if geom.type() == QgsWkbTypes.PointGeometry:
                distance = point_xy.distance(geom.asPoint())
                #print(f"Feature ID={feature.id()}, Distance={distance}")
                if distance < distance_min_amont:
                    distance_min_aval = distance_min_amont
                    distance_min_amont = distance
                    point_aval = point_amont
                    point_amont = feature
                elif distance < distance_min_aval:
                    distance_min_aval = distance
                    point_aval = feature
        #print(f"Points proches : amont={point_amont.id() if point_amont else None}, aval={point_aval.id() if point_aval else None}")
        return point_amont, point_aval

# Utilisation
canvas = iface.mapCanvas()
layer = iface.activeLayer()

# Création d'une couche mémoire pour les buffers de 2 m autour de layer
buffer_layer = QgsVectorLayer('Polygon?crs=' + layer.crs().authid(), 'Buffer_2m', 'memory')
buffer_provider = buffer_layer.dataProvider()
buffer_provider.addAttributes([QgsField('ID', QVariant.Int)])
buffer_layer.updateFields()

features = []
for i, feat in enumerate(layer.getFeatures()):
    geom = feat.geometry()
    buffer_geom = geom.buffer(2, 8)  # 0.1 mètre = 10 cm
    buffer_feat = QgsFeature(buffer_layer.fields())
    buffer_feat.setGeometry(buffer_geom)
    buffer_feat.setAttribute('ID', i)
    features.append(buffer_feat)

buffer_provider.addFeatures(features)
buffer_layer.updateExtents()
QgsProject.instance().addMapLayer(buffer_layer)

# Définir une opacité de 20 % sur la couche de buffer
buffer_layer.renderer().symbol().setOpacity(0.2)
buffer_layer.triggerRepaint()

if layer:
    print(f"Couche trouvée : {layer.name()}")
    outil = DensifierLineaire(canvas, layer)
    canvas.setMapTool(outil)
else:
    print("Aucune couche active trouvée")

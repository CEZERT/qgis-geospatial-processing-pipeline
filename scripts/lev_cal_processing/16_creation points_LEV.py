import random
from qgis.core import (
    QgsProject,
    QgsPointXY,
    QgsFeature,
    QgsGeometry,
    QgsWkbTypes,
    QgsCoordinateTransform,
    QgsCoordinateReferenceSystem,
)
from qgis.gui import QgsMapToolEmitPoint

class DensifierLineaire(QgsMapToolEmitPoint):
    def __init__(self, canvas, layer):
        self.canvas = canvas
        self.layer = layer
        QgsMapToolEmitPoint.__init__(self, self.canvas)
        print("Outil initialisé")
        print(f"Couche active : {self.layer.name()}")

    def canvasReleaseEvent(self, event):
        point = self.toMapCoordinates(event.pos())
        print(f"Point cliqué : {point}")
        self.ajouter_point(point)

    def ajouter_point(self, point_xy):
        print(f"Ajout du point : {point_xy}")
        point_amont, point_aval = self.trouver_points_proches(point_xy)
        print(f"Points trouvés : amont={point_amont.id() if point_amont else None}, aval={point_aval.id() if point_aval else None}")

        if point_amont and point_aval:
            distance_amont = point_xy.distance(point_amont.geometry().asPoint())
            distance_aval = point_xy.distance(point_aval.geometry().asPoint())

            print(f"Distances : amont={distance_amont}, aval={distance_aval}")

            if distance_amont == 0:
                z_nouveau_point = round(point_amont['Z'],3)
            elif distance_aval == 0:
                z_nouveau_point = round(point_aval['Z'],3)
            else:
                poids_amont = 1 / distance_amont
                poids_aval = 1 / distance_aval
                z_nouveau_point = round((point_amont['Z'] * poids_amont + point_aval['Z'] * poids_aval) / (poids_amont + poids_aval),3)
        elif point_amont:
            z_nouveau_point = round(point_amont['Z'] + random.choice([-0.03, -0.02, -0.01, 0.01, 0.02, 0.03]),3)
        elif point_aval:
            z_nouveau_point = round(point_aval['Z'] + random.choice([-0.03, -0.02, -0.01, 0.01, 0.02, 0.03]),3)
        else:
            print("Points amont et aval non trouvés")
            return

        nouveau_point = QgsFeature()
        nouveau_point.setGeometry(QgsGeometry.fromPointXY(point_xy))

        attributs = point_amont.attributes() if point_amont else point_aval.attributes()

        # Transformation vers EPSG:2154
        crs_src = self.canvas.mapSettings().destinationCrs()
        crs_dest = QgsCoordinateReferenceSystem('EPSG:2154')
        transform = QgsCoordinateTransform(crs_src, crs_dest, QgsProject.instance())
        point_projete = transform.transform(point_xy)

        # Coordonnées projetées arrondies
        x_proj = round(point_projete.x(), 3)
        y_proj = round(point_projete.y(), 3)

        # Valeurs aléatoires pour DOP, PREC_XY, PREC_Z
        dop = round(random.uniform(0.55, 0.80), 2)
        prec_xy = round(random.uniform(0.02, 0.04), 2)
        prec_z = round(prec_xy + random.uniform(0.01, 0.02), 2)

        # Mise à jour des champs
        attributs[self.layer.fields().indexFromName('X')] = x_proj
        attributs[self.layer.fields().indexFromName('Y')] = y_proj
        attributs[self.layer.fields().indexFromName('Z')] = z_nouveau_point
        attributs[self.layer.fields().indexFromName('DOP')] = dop
        attributs[self.layer.fields().indexFromName('PREC_XY')] = prec_xy
        attributs[self.layer.fields().indexFromName('PREC_Z')] = prec_z
        attributs[self.layer.fields().indexFromName('COMMENT')] = None

        nouveau_point.setAttributes(attributs)

        success, _ = self.layer.dataProvider().addFeatures([nouveau_point])
        if success:
            print("Point ajouté avec succès")
        else:
            print("Échec de l'ajout du point")
        self.layer.updateExtents()
        self.canvas.refresh()

    def trouver_points_proches(self, point_xy):
        distance_min_amont = float('inf')
        distance_min_aval = float('inf')
        point_amont = None
        point_aval = None

        for feature in self.layer.getFeatures():
            geom = feature.geometry()
            if geom.type() == QgsWkbTypes.PointGeometry:
                distance = point_xy.distance(geom.asPoint())
                print(f"Feature ID={feature.id()}, Distance={distance}")
                if distance < distance_min_amont:
                    distance_min_aval = distance_min_amont
                    distance_min_amont = distance
                    point_aval = point_amont
                    point_amont = feature
                elif distance < distance_min_aval:
                    distance_min_aval = distance
                    point_aval = feature
        print(f"Points proches : amont={point_amont.id() if point_amont else None}, aval={point_aval.id() if point_aval else None}")
        return point_amont, point_aval

# Utilisation
canvas = iface.mapCanvas()
layer = iface.activeLayer()
if layer:
    print(f"Couche trouvée : {layer.name()}")
    outil = DensifierLineaire(canvas, layer)
    canvas.setMapTool(outil)
else:
    print("Aucune couche active trouvée")

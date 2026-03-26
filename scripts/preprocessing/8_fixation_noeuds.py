from qgis.core import (
    QgsProject,
    QgsGeometry,
    QgsPointXY,
    QgsWkbTypes
)

# Paramètres
tolerance = 0.001  # en mètres
layerA = QgsProject.instance().mapLayersByName("DET_PRE")[0] #remplassez par DET_PRE
layerB = QgsProject.instance().mapLayersByName("DET")[0] #remplassez par DET

def find_nearest_point(point_geom, layer):
    nearest_geom = None
    min_distance = float('inf')
    for feat in layer.getFeatures():
        geom = feat.geometry()
        dist = point_geom.distance(geom)
        if dist < min_distance:
            min_distance = dist
            nearest_geom = geom
    return QgsPointXY(nearest_geom.asPoint().x(), nearest_geom.asPoint().y()), min_distance

layerA.startEditing()

# Ajuster les nœuds de A vers les points de B
for feat in layerA.getFeatures():
    geom = feat.geometry()
    if geom.type() == QgsWkbTypes.LineGeometry:
        vertices = list(geom.vertices())
        new_vertices = []
        for vertex in vertices:
            pt = QgsPointXY(vertex.x(), vertex.y())
            nearest_pt, dist = find_nearest_point(QgsGeometry.fromPointXY(pt), layerB)
            if dist > tolerance:
                new_vertices.append(QgsPointXY(nearest_pt.x(), nearest_pt.y()))
            else:
                new_vertices.append(pt)
        if new_vertices != [QgsPointXY(v.x(), v.y()) for v in vertices]:
            new_geom = QgsGeometry.fromPolylineXY(new_vertices)
            layerA.changeGeometry(feat.id(), new_geom)

layerA.commitChanges()
print("✅ Mise à jour terminée : tous les nœuds de A sont alignés sur les points les plus proches de B.")

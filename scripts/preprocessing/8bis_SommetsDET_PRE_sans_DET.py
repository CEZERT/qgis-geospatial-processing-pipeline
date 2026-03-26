from qgis.core import (
    QgsProject,
    QgsGeometry,
    QgsPointXY,
    QgsSpatialIndex,
    QgsRectangle,
    QgsVectorLayer,
    QgsFeature,
    QgsField
)
from qgis.PyQt.QtCore import QVariant

# --- Paramètres ---
nom_couche_lignes = "DET_PRE"   # nom de ta couche lignes/polygones
nom_couche_points = "DET"   # nom de ta couche de points
tol = 0.000001                   # tolérance pour comparer sommets / points

# --- Récupération des couches ---
couche_lignes = QgsProject.instance().mapLayersByName(nom_couche_lignes)[0]
couche_points = QgsProject.instance().mapLayersByName(nom_couche_points)[0]

# Index spatial pour la couche de points
index_points = QgsSpatialIndex(couche_points.getFeatures())

# Liste des sommets sans correspondance
sommets_sans_points = []

# --- Vérification ---
for feat in couche_lignes.getFeatures():
    geom = feat.geometry()
    sommets = [QgsPointXY(v) for v in geom.vertices()]
    
    for sommet in sommets:
        geom_sommet = QgsGeometry.fromPointXY(sommet).buffer(tol, 5)
        
        ids_candidats = index_points.intersects(geom_sommet.boundingBox())
        intersecte = False
        for id_pt in ids_candidats:
            pt_feat = couche_points.getFeature(id_pt)
            if geom_sommet.intersects(pt_feat.geometry()):
                intersecte = True
                break
        
        if not intersecte:
            sommets_sans_points.append((feat.id(), sommet))

# --- Résultat ---
if sommets_sans_points:
    # Création de la couche mémoire seulement si nécessaire
    vl = QgsVectorLayer("Point?crs=" + couche_lignes.crs().authid(), "sommets_sans_points", "memory")
    pr = vl.dataProvider()
    pr.addAttributes([QgsField("id_ligne", QVariant.Int)])
    vl.updateFields()
    
    for id_ligne, sommet in sommets_sans_points:
        f = QgsFeature(vl.fields())
        f.setGeometry(QgsGeometry.fromPointXY(sommet))
        f.setAttribute("id_ligne", id_ligne)
        pr.addFeature(f)
    
    vl.updateExtents()
    QgsProject.instance().addMapLayer(vl)
    print(f"⚠️ {len(sommets_sans_points)} sommets sans points DET trouvés → ajoutés dans la couche 'sommets_sans_points'.")
else:
    print("✅ Tous les sommets ont un point DET correspondant.")

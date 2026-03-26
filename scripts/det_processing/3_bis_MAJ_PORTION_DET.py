from qgis.core import (
    QgsProject,
    QgsSpatialIndex,
    edit
)

# Récupération des couches
layer_points = QgsProject.instance().mapLayersByName('DET')[0] #choisir sa couche DET
layer_lines = QgsProject.instance().mapLayersByName('Lignes_de_sous-densité')[0] #choisir la dernière couche créée par le controle de densité

# Création de l’index spatial pour la couche linéaire
index = QgsSpatialIndex(layer_lines.getFeatures())

# Mise à jour des entités de la couche A
with edit(layer_points):
    for point_feat in layer_points.getFeatures():
        current_portion = str(point_feat['PORTION'])

        # Ne pas modifier si PORTION contient déjà un "P"
        if 'P' in current_portion:
            continue

        geom = point_feat.geometry()
        ids = index.intersects(geom.boundingBox())
        styles = set()

        for line_id in ids:
            line_feat = layer_lines.getFeature(line_id)
            if geom.intersects(line_feat.geometry()) or geom.touches(line_feat.geometry()):
                style_value = str(line_feat['style']).lower()
                if style_value in ['droite', 'courbe']:
                    styles.add(style_value)

        # Application de la règle de priorité
        if 'courbe' in styles:
            new_value = 'C'
        elif 'droite' in styles:
            new_value = 'D'
        else:
            new_value = current_portion  # Pas de changement si aucune intersection

        point_feat['PORTION'] = new_value
        layer_points.updateFeature(point_feat)

print("Mise à jour du champ PORTION terminée.")

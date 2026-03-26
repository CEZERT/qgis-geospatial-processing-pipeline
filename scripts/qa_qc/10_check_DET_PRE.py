from qgis.core import (
    QgsProject, QgsVectorLayer, QgsFeature, QgsGeometry,
    QgsField, QgsFields, QgsWkbTypes, QgsFeatureRequest, QgsSpatialIndex
)
from qgis.PyQt.QtCore import QVariant

# Nom de la couche à traiter
layer = QgsProject.instance().mapLayersByName("DET_PRE")[0]  # Remplacez par le nom de votre couche

# Index spatial
index = QgsSpatialIndex(layer.getFeatures())

# Fonction pour trouver les entités connectées
def find_connected_lines(feature, features_dict, spatial_index):
    connected = [feature]
    queue = [feature]
    visited = set([feature.id()])
    while queue:
        current = queue.pop(0)
        geom = current.geometry()
        for fid in spatial_index.intersects(geom.boundingBox()):
            if fid not in visited and fid in features_dict:
                neighbor = features_dict[fid]
                if neighbor.geometry().touches(geom):
                    connected.append(neighbor)
                    queue.append(neighbor)
                    visited.add(fid)
    return connected

# Indices des champs
classe_idx = layer.fields().indexFromName("CLASSE_XY")
prob_idx = layer.fields().indexFromName("PROB")
obs_idx = layer.fields().indexFromName("OBS")

unique_classes = layer.uniqueValues(classe_idx)

# Vérification stricte : aucune entité de classe B ou C ne doit avoir PROB nul
for classe in ['B', 'C']:
    expr_null_prob = f'"CLASSE_XY" = \'{classe}\' AND "PROB" IS NULL'
    null_prob_feats = layer.getFeatures(QgsFeatureRequest().setFilterExpression(expr_null_prob))
    for feat in null_prob_feats:
        raise ValueError(f"❌ Erreur : Le champ PROB est vide ou nul pour une entité avec CLASSE_XY = '{classe}' (ID: {feat.id()})")

# Vérification préalable du champ OBS
for classe in unique_classes:
    if classe in ['B', 'C']:
        prob_values = layer.uniqueValues(prob_idx)
        for prob in prob_values:
            expr = f'"CLASSE_XY" = \'{classe}\' AND "PROB" = \'{prob}\''
            features = {f.id(): f for f in layer.getFeatures(QgsFeatureRequest().setFilterExpression(expr))}
            visited = set()
            for feat in features.values():
                if feat.id() not in visited:
                    group = find_connected_lines(feat, features, index)
                    visited.update(f.id() for f in group)

                    obs_value = group[0][obs_idx]
                    print(f"🔍 ID {group[0].id()} | CLASSE_XY = {classe} | OBS = {obs_value} ({type(obs_value)})")

                    if obs_value is None or str(obs_value).strip().upper() in ['', 'NULL']:
                        raise ValueError(f"❌ Erreur : Le champ OBS est vide ou nul pour une entité avec CLASSE_XY = '{classe}' (ID: {group[0].id()})")

# Contrôle de cohérence entre OBS et PROB
for feat in layer.getFeatures():
    classe = feat[classe_idx]
    if classe in ['B', 'C']:
        obs_val = feat[obs_idx]
        prob_val = feat[prob_idx]
        if obs_val and "PROFONDEUR" in str(obs_val).upper():
            if str(prob_val).strip().upper() != "PROFONDEUR":
                raise ValueError(
                    f"❌ Erreur : Le champ OBS contient 'PROFONDEUR' mais PROB ≠ 'PROFONDEUR' "
                    f"(ID: {feat.id()}, PROB: {prob_val})"
                )

# Si aucune erreur, on continue avec la création de la couche
output_layer = QgsVectorLayer("LineString?crs=" + layer.crs().authid(), "DET_PRE_Fusionnée", "memory")
output_provider = output_layer.dataProvider()
output_provider.addAttributes(layer.fields())
output_layer.updateFields()

for classe in unique_classes:
    if classe in ['B', 'C']:
        prob_values = layer.uniqueValues(prob_idx)
        for prob in prob_values:
            expr = f'"CLASSE_XY" = \'{classe}\' AND "PROB" = \'{prob}\''
            features = {f.id(): f for f in layer.getFeatures(QgsFeatureRequest().setFilterExpression(expr))}
            visited = set()
            for feat in features.values():
                if feat.id() not in visited:
                    group = find_connected_lines(feat, features, index)
                    visited.update(f.id() for f in group)
                    geom = QgsGeometry.unaryUnion([f.geometry() for f in group])
                    new_feat = QgsFeature(output_layer.fields())
                    new_feat.setGeometry(geom)
                    new_feat.setAttributes(group[0].attributes())
                    output_provider.addFeature(new_feat)
    else:
        expr = f'"CLASSE_XY" = \'{classe}\''
        features = {f.id(): f for f in layer.getFeatures(QgsFeatureRequest().setFilterExpression(expr))}
        visited = set()
        for feat in features.values():
            if feat.id() not in visited:
                group = find_connected_lines(feat, features, index)
                visited.update(f.id() for f in group)
                geom = QgsGeometry.unaryUnion([f.geometry() for f in group])
                new_feat = QgsFeature(output_layer.fields())
                new_feat.setGeometry(geom)
                new_feat.setAttributes(group[0].attributes())
                output_provider.addFeature(new_feat)

# Ajouter la couche au projet
QgsProject.instance().addMapLayer(output_layer)
print("✅ Fusion terminée. La nouvelle couche a été ajoutée au projet.")

# Mise à jour des champs NUMERO et Shape_leng
crs = output_layer.crs()
if not crs.isGeographic():
    output_layer.startEditing()
    field_names = [field.name() for field in output_layer.fields()]
    if "NUMERO" not in field_names:
        output_layer.dataProvider().addAttributes([QgsField("NUMERO", QVariant.Int)])
    if "Shape_Leng" not in field_names:
        output_layer.dataProvider().addAttributes([QgsField("Shape_Leng", QVariant.Double)])
    output_layer.updateFields()

    numero_idx = output_layer.fields().indexFromName("NUMERO")
    length_idx = output_layer.fields().indexFromName("Shape_Leng")

    for i, feat in enumerate(output_layer.getFeatures(), start=1):
        geom = feat.geometry()
        length = round(geom.length(), 3)
        output_layer.changeAttributeValue(feat.id(), numero_idx, i)
        output_layer.changeAttributeValue(feat.id(), length_idx, length)

    output_layer.commitChanges()
    print("✅ Champs NUMERO et Shape_leng mis à jour avec longueurs cartésiennes.")
else:
    print("❗ La couche est en coordonnées géographiques. Reprojete-la dans un SCR projeté (ex : EPSG:2154) pour des longueurs cartésiennes.")

# Mise à jour des champs CLASSE_Z et CLASSE_3D
output_layer.startEditing()
field_names = [field.name() for field in output_layer.fields()]
if "CLASSE_Z" not in field_names:
    output_layer.dataProvider().addAttributes([QgsField("CLASSE_Z", QVariant.String)])
if "CLASSE_3D" not in field_names:
    output_layer.dataProvider().addAttributes([QgsField("CLASSE_3D", QVariant.String)])
output_layer.updateFields()

classe_xy_idx = output_layer.fields().indexFromName("CLASSE_XY")
classe_z_idx = output_layer.fields().indexFromName("CLASSE_Z")
classe_3d_idx = output_layer.fields().indexFromName("CLASSE_3D")

for feat in output_layer.getFeatures():
    classe_xy_value = feat[classe_xy_idx]
    output_layer.changeAttributeValue(feat.id(), classe_z_idx, classe_xy_value)
    output_layer.changeAttributeValue(feat.id(), classe_3d_idx, classe_xy_value)

# Mise à jour des champs PROB et OBS
prob_idx = output_layer.fields().indexFromName("PROB")
obs_idx = output_layer.fields().indexFromName("OBS")

for feat in output_layer.getFeatures():
    if feat[classe_xy_idx] == 'A':
        output_layer.changeAttributeValue(feat.id(), prob_idx, None)
        output_layer.changeAttributeValue(feat.id(), obs_idx, None)
    else:
        obs_val = feat[obs_idx]
        if obs_val is not None:
            obs_upper = str(obs_val).upper()
            output_layer.changeAttributeValue(feat.id(), obs_idx, obs_upper)

output_layer.commitChanges()
print("✅ Champs CLASSE_Z, CLASSE_3D, PROB et OBS mis à jour.")

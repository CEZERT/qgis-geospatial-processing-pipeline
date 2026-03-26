from qgis.core import QgsProject, QgsGeometry

# Chargement des couches
layer_A = QgsProject.instance().mapLayersByName('DET')[0]  # Remplace par le nom réel
layer_B = QgsProject.instance().mapLayersByName('DET_PRE_Fusionnée')[0]

# Fonction de sélection du bon segment selon la logique complète
def get_segment_id(point_geom, segments):
    # Regrouper les segments par classe
    segments_by_class = {'A': [], 'B': [], 'C': []}
    for seg in segments:
        classe = seg['CLASSE_XY']
        if classe in segments_by_class:
            segments_by_class[classe].append(seg)

    # Cas 1 : A + C → garder C
    if segments_by_class['A'] and segments_by_class['C'] and not segments_by_class['B']:
        return segments_by_class['C'][0]['NUMERO']

    # Cas 2 : B + C → garder B
    if segments_by_class['B'] and segments_by_class['C']:
        return segments_by_class['B'][0]['NUMERO']

    # Cas 3 : A + B → garder B
    if segments_by_class['A'] and segments_by_class['B']:
        return segments_by_class['B'][0]['NUMERO']

    # Cas 4 : uniquement B ou A
    if segments_by_class['B']:
        return segments_by_class['B'][0]['NUMERO']
    if segments_by_class['A']:
        return segments_by_class['A'][0]['NUMERO']

    # Cas 5 : uniquement C
    if segments_by_class['C']:
        return segments_by_class['C'][0]['NUMERO']

    # Aucun segment valide
    return None

# Démarrer l'édition des deux couches
if not layer_A.isEditable():
    layer_A.startEditing()
if not layer_B.isEditable():
    layer_B.startEditing()

# Parcours des entités de la couche A
for feat_A in layer_A.getFeatures():
    point_geom = feat_A.geometry()
    if not point_geom or point_geom.isEmpty():
        continue

    buffer_geom = point_geom.buffer(0.01, 5)  # Rayon de recherche
    intersecting_segments = []

    # Recherche des entités de B qui intersectent le buffer
    for feat_B in layer_B.getFeatures():
        if feat_B.geometry().intersects(buffer_geom):
            intersecting_segments.append({
                'NUMERO': feat_B['NUMERO'],
                'CLASSE_XY': feat_B['CLASSE_XY'],
                'feature': feat_B
            })

    # Mise à jour du SEGMENT_ID si des segments sont trouvés
    if intersecting_segments:
        segment_id = get_segment_id(point_geom, intersecting_segments)
        if segment_id is not None:
            feat_A['SEGMENT_ID'] = segment_id
            layer_A.updateFeature(feat_A)

    # Mise à jour des attributs de la couche B si profondeur suffisante
    prof = feat_A['PROF_1']
    if prof is not None and prof >= 2.5:
        for seg in intersecting_segments:
            feat_B = seg['feature']
            if 2.5 <= prof < 6:
                feat_B['PROB'] = 'PROFONDEUR'
                feat_B['OBS'] = 'PROFONDEUR SUPERIEURE 2.5 m'
                feat_B['CLASSE_XY'] = 'B'
                feat_B['CLASSE_Z'] = 'B'
                feat_B['CLASSE_3D'] = 'B'
            elif prof >= 6:
                feat_B['PROB'] = 'PROFONDEUR'
                feat_B['OBS'] = 'PROFONDEUR SUPERIEURE 6 m'
                feat_B['CLASSE_XY'] = 'C'
                feat_B['CLASSE_Z'] = 'C'
                feat_B['CLASSE_3D'] = 'C'
                # Ne pas écraser SEGMENT_ID si déjà défini
                if feat_A['SEGMENT_ID'] is None:
                    feat_A['SEGMENT_ID'] = feat_B['NUMERO']
                    layer_A.updateFeature(feat_A)
            layer_B.updateFeature(feat_B)

# Sauvegarde des modifications
layer_A.commitChanges()
layer_B.commitChanges()
print("✅ Mise à jour terminée avec logique complète et édition activée.")

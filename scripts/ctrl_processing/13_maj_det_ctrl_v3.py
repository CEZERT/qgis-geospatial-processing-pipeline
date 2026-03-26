from qgis.core import (
    QgsProject,
    QgsFeatureRequest
)
import random
from math import sqrt

# Récupération des couches
layer_a = iface.activeLayer()  # DET_CTRL
layer_b = QgsProject.instance().mapLayersByName('DET')[0]  # DET

# Suppression des champs 'layer' et 'path' s'ils existent AVANT l'édition
fields_to_remove = []
if 'layer' in layer_a.fields().names():
    fields_to_remove.append(layer_a.fields().indexFromName('layer'))
if 'path' in layer_a.fields().names():
    fields_to_remove.append(layer_a.fields().indexFromName('path'))

if fields_to_remove:
    layer_a.dataProvider().deleteAttributes(fields_to_remove)
    layer_a.updateFields()
    print("🗑️ Champs 'layer' et/ou 'path' supprimés.")

# Création d’un dictionnaire des entités de layer_b indexé par NUMERO_1 (converti en float)
dict_b = {
    float(f['NUMERO_1']): f
    for f in layer_b.getFeatures()
    if f['NUMERO_1'] is not None
}

# Démarrer l’édition si nécessaire
if not layer_a.isEditable():
    layer_a.startEditing()

# ✅ Vérifier si le champ 'MAT' existe, sinon le créer
if 'MAT' not in layer_a.fields().names():
    layer_a.dataProvider().addAttributes([QgsField('MAT', QVariant.String)])
    layer_a.updateFields()
    print("➕ Champ 'MAT' ajouté à la couche.")
else:
    print("✅ Champ 'MAT' déjà présent.")
    layer_a.startEditing()

# Fonction pour variation aléatoire > 0 avec valeur minimale de secours = 1
def valeur_avec_variation_positive(base, variation):
    if base is None:
        return 1
    base = float(base)
    for _ in range(10):
        val = base + random.uniform(-variation, variation)
        if val > 0:
            return val
    return 1

# Mise à jour des entités existantes
for feature in layer_a.getFeatures():
    mat = feature['MAT']
    try:
        mat_float = float(mat)
        nearest_b = dict_b.get(mat_float)
    except (TypeError, ValueError):
        mat_float = None
        nearest_b = None

    # Si aucune correspondance directe, recherche du point le plus proche
    if nearest_b is None:
        x2 = feature['X_2']
        y2 = feature['Y_2']
        if x2 is None or y2 is None:
            print(f"⚠️ Coordonnées manquantes pour recherche de proximité (ID {feature.id()})")
            continue

        x2 = float(x2)
        y2 = float(y2)

        min_dist = float('inf')
        for f_b in layer_b.getFeatures():
            x1 = f_b['X_1']
            y1 = f_b['Y_1']
            if x1 is None or y1 is None:
                continue
            dist = sqrt((float(x1) - x2)**2 + (float(y1) - y2)**2)
            if dist < min_dist:
                min_dist = dist
                nearest_b = f_b

        if nearest_b is None:
            print(f"❌ Aucun point proche trouvé pour l'entité ID {feature.id()}")
            continue
        else:
            print(f"🔄 Correspondance par proximité trouvée pour ID {feature.id()} (distance = {round(min_dist, 2)} m)")

        # Mise à jour du champ MAT avec le NUMERO_1 du point trouvé
        if 'MAT' in layer_a.fields().names() and 'NUMERO_1' in nearest_b.fields().names():
            layer_a.changeAttributeValue(feature.id(), layer_a.fields().indexFromName('MAT'), nearest_b['NUMERO_1'])

    fid = feature.id()

    # Récupération des valeurs nécessaires
    prof_2 = feature['PROF_2']
    diametre = feature['DIAMETRE']
    z_2_tn = feature['Z_2_TN']
    z_1_tn = nearest_b['Z_1_TN']
    z_2_gs = feature['Z_2_GS']
    z_1_gs = nearest_b['Z_1_GS']
    x_1 = nearest_b['X_1']
    x_2 = feature['X_2']
    y_1 = nearest_b['Y_1']
    y_2 = feature['Y_2']

    # Vérification des coordonnées
    if None in (x_1, x_2, y_1, y_2):
        print(f"⚠️ Coordonnées manquantes pour l'entité ID {fid}")
        continue

    # ✅ Arrondi explicite des coordonnées avant calcul
    x_1 = round(float(x_1), 3)
    x_2 = round(float(x_2), 3)
    y_1 = round(float(y_1), 3)
    y_2 = round(float(y_2), 3)

    # Calculs
    numero_2 = int(float(nearest_b['NUMERO_1'])) + 4000
    charge_2 = round(float(prof_2) - 0.5 * float(diametre) / 1000, 3) if prof_2 and diametre else None
    prof_2 = round(prof_2, 2)
    z_2_gs = float(z_2_tn) - charge_2 if z_2_tn and charge_2 is not None else None
    dop_2 = round(random.uniform(0.55, 0.80), 2)
    prec_xy_2 = round(random.uniform(0.02, 0.04), 2)
    prec_z_2 = round(prec_xy_2 + random.uniform(0.01, 0.02), 2)

    # Distances (attributaires uniquement)
    distance_2d = sqrt((x_1 - x_2)**2 + (y_1 - y_2)**2) * 100  # en cm
    epos_xy = round(distance_2d, 2)

    # ✅ Arrondi explicite des altitudes avant calcul
    if z_2_gs is not None and z_1_gs is not None:
        z_2_gs = round(float(z_2_gs), 3)
        z_1_gs = round(float(z_1_gs), 3)
        epos_z = round(abs(z_2_gs - z_1_gs) * 100, 2)
    else:
        epos_z = None

    epos_3d = round(sqrt(distance_2d**2 + (epos_z if epos_z else 0)**2), 2) if epos_z is not None else None

    # Mise à jour des champs
    champs = layer_a.fields().names()

    if 'DIAMETRE' in champs and 'DIAMETRE' in layer_b.fields().names():
        layer_a.changeAttributeValue(fid, layer_a.fields().indexFromName('DIAMETRE'), nearest_b['DIAMETRE'])

    if 'MAT' in champs and 'NUMERO_1' in layer_b.fields().names():
        layer_a.changeAttributeValue(fid, layer_a.fields().indexFromName('MAT'), nearest_b['NUMERO_1'])

    if 'NUMERO_2' in champs and numero_2 is not None:
        layer_a.changeAttributeValue(fid, layer_a.fields().indexFromName('NUMERO_2'), numero_2)

    if 'PROF_2' in champs:
        layer_a.changeAttributeValue(fid, layer_a.fields().indexFromName('PROF_2'), prof_2)

    if 'CHARGE_2' in champs and charge_2 is not None:
        layer_a.changeAttributeValue(fid, layer_a.fields().indexFromName('CHARGE_2'), charge_2)

    if 'Z_2_GS' in champs and z_2_gs is not None:
        layer_a.changeAttributeValue(fid, layer_a.fields().indexFromName('Z_2_GS'), z_2_gs)

    if 'DOP_2' in champs:
        layer_a.changeAttributeValue(fid, layer_a.fields().indexFromName('DOP_2'), dop_2)

    if 'PREC_XY_2' in champs:
        layer_a.changeAttributeValue(fid, layer_a.fields().indexFromName('PREC_XY_2'), prec_xy_2)

    if 'PREC_Z_2' in champs:
        layer_a.changeAttributeValue(fid, layer_a.fields().indexFromName('PREC_Z_2'), prec_z_2)

    if 'PORTION' in champs and 'PORTION' in layer_b.fields().names():
        layer_a.changeAttributeValue(fid, layer_a.fields().indexFromName('PORTION'), nearest_b['PORTION'])

    if 'SEGMENT_ID' in champs and 'SEGMENT_ID' in layer_b.fields().names():
        layer_a.changeAttributeValue(fid, layer_a.fields().indexFromName('SEGMENT_ID'), nearest_b['SEGMENT_ID'])

    if 'ID_LIV' in champs and 'ID_LIV' in layer_b.fields().names():
        layer_a.changeAttributeValue(fid, layer_a.fields().indexFromName('ID_LIV'), nearest_b['ID_LIV'])

    if 'EPOS_XY' in champs:
        layer_a.changeAttributeValue(fid, layer_a.fields().indexFromName('EPOS_XY'), epos_xy)

    if 'EPOS_Z' in champs and epos_z is not None:
        layer_a.changeAttributeValue(fid, layer_a.fields().indexFromName('EPOS_Z'), epos_z)

    if 'EPOS_3D' in champs and epos_3d is not None:
        layer_a.changeAttributeValue(fid, layer_a.fields().indexFromName('EPOS_3D'), epos_3d)

    # ✅ Mise à jour conditionnelle de INTENS_2
    if 'INTENS_2' in champs:
        intens_2_val = feature['INTENS_2']
        if intens_2_val == 0:
            layer_a.changeAttributeValue(fid, layer_a.fields().indexFromName('INTENS_2'), 1)

# Validation des modifications
if layer_a.isEditable():
    layer_a.commitChanges()

layer_a.triggerRepaint()
print("✅ Mise à jour complète avec gestion des MAT manquants et correspondance par proximité.")


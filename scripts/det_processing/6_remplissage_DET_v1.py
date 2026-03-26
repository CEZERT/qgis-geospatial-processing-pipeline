from qgis.core import QgsProject, QgsDistanceArea

# Nom de la couche dans le projet QGIS
layer_name = "DET"  # Remplace par le nom exact de ta couche si différent
layer = QgsProject.instance().mapLayersByName(layer_name)[0]

if not layer:
    print(f"Erreur : la couche '{layer_name}' n'a pas été trouvée dans le projet.")
else:
    # Passer la couche en mode édition
    layer.startEditing()

    # Calculer les valeurs des champs CHARGE_1 et Z_1_GS
    for feature in layer.getFeatures():
        diametre = feature["DIAMETRE"]
        z_1_tn = feature["Z_1_TN"]
        
        # Vérifier que la profondeur est suffisamment importante pour que la charge soit positive
        if feature["PROF_1"] <= round(feature["DIAMETRE"] / 2000, 2) and feature["PROF_1"] != 0:
            prof_1 = round(feature["DIAMETRE"] / 2000, 2) + 0.01
        else:
            prof_1 = feature["PROF_1"]
            
        # Vérifier que l'intensité est supérieure à 0 mA
        if feature["INTENS_1"] == 0 and prof_1 > 0:
            intens_1 = 1
            feature.setAttribute("INTENS_1", intens_1)

        if prof_1 == 0:
            charge_1 = 0
            z_1_gs = z_1_tn
            feature.setAttribute("MODELE_E_1", None)
            feature.setAttribute("SERIE_E_1", None)
            feature.setAttribute("MODELE_R_1", None)
            feature.setAttribute("SERIE_R_1", None)
            feature.setAttribute("INTENS_1", None)
            feature.setAttribute("FREQ_1", None)
        else:
            # Calcul de CHARGE_1 avec arrondi
            charge_1 = round(prof_1 - (0.5 * diametre / 1000), 3)
            z_1_tn = round(float(z_1_tn), 3)
            z_1_gs = round(z_1_tn - charge_1, 3)

        # Mettre à jour les champs PROF_1, CHARGE_1 et Z_1_GS
        feature.setAttribute("PROF_1", prof_1)
        feature.setAttribute("CHARGE_1", charge_1)
        feature.setAttribute("Z_1_GS", z_1_gs)

        layer.updateFeature(feature)

    # Sauvegarder les modifications et quitter le mode édition
    if layer.commitChanges():
        print("✅ Modifications enregistrées avec succès.")
    else:
        print("❌ Erreur lors de l'enregistrement des modifications.")

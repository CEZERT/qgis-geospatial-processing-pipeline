from qgis.core import QgsProject

# Nom de la couche dans le projet QGIS
layer_name = "DET" #remplassez couche_DET par DET
layer = QgsProject.instance().mapLayersByName(layer_name)[0]

if not layer:
    print(f"Erreur : la couche '{layer_name}' n'a pas été trouvée dans le projet.")
else:
    # Calcul des différences de Z_1_GS
    def calculate_z_differences(layer):
        # Retrieve features sorted by NUMERO_1
        features = sorted(layer.getFeatures(), key=lambda f: f["NUMERO_1"])
        
        # Initialize list to store points with significant Z differences
        points_with_large_z_diff = []
        
        # Iterate over the features to calculate Z differences
        for i in range(1, len(features) - 1):
            prev_feature = features[i - 1]
            current_feature = features[i]
            next_feature = features[i + 1]
            
            z_current = current_feature["Z_1_GS"]
            z_prev = prev_feature["Z_1_GS"]
            z_next = next_feature["Z_1_GS"]
            
            if (z_current < z_prev and z_current < z_next) or (z_current > z_prev and z_current > z_next):
                diff1 = abs(z_current - z_prev)
                diff2 = abs(z_current - z_next)
                
                if diff1 > 0.5 and diff2 > 0.5:
                    points_with_large_z_diff.append({
                        "NUMERO_1": current_feature["NUMERO_1"],
                        "Z_1_GS": round(z_current, 3),
                        "Previous_NUMERO_1": prev_feature["NUMERO_1"],
                        "Previous_Z_1_GS": round(z_prev, 3),
                        "Next_NUMERO_1": next_feature["NUMERO_1"],
                        "Next_Z_1_GS": round(z_next, 3),
                        "Difference1": round(diff1, 3),
                        "Difference2": round(diff2, 3)
                    })
        
        return points_with_large_z_diff

    # Calculate Z differences and get points with large Z differences
    points_with_large_z_diff = calculate_z_differences(layer)

    # Print the results
    if points_with_large_z_diff:
        for point in points_with_large_z_diff:
            print(f"Point {point['NUMERO_1']} (Z_1_GS: {point['Z_1_GS']}) à une différence de Z de {point['Difference1']} m avec Point {point['Previous_NUMERO_1']} (Z_1_GS: {point['Previous_Z_1_GS']}) et une différence de Z de {point['Difference2']} m avec Point {point['Next_NUMERO_1']} (Z_1_GS: {point['Next_Z_1_GS']})\n")
    else:
        print("Aucune anomalie de Z_GS relevée")

# Copier les fichiers correspondant aux éléments sélectionnés d'une couche.

import os
import shutil
from qgis.core import QgsProject, QgsVectorLayer

# Obtenir la couche active
layer = iface.activeLayer()

# Chemin vers le nouvel emplacement
destination_path = r"S:\09-Production\CLIENTS\STORENGY\25-0594 DETE CLASSE A GERMIGNY\Travail\DAO\CR35\SGMY_MTH_CR35_HM_001\TRAITEMENT\DONNEE BRUTE"

# Vérifie si la couche est valide
if not layer.isValid():
    print("La couche n'est pas valide.")
else:
    # Obtenir les entités sélectionnées
    selected_features = layer.selectedFeatures()
    
    if not selected_features:
        print("Aucune entité sélectionnée.")
    else:
        # Créer le répertoire de destination s'il n'existe pas
        if not os.path.exists(destination_path):
            os.makedirs(destination_path)
        
        # Copier les fichiers des répertoires de données
        for feature in selected_features:
            data_directory = feature['path']
        # Assure-toi que le champ 'path' contient le chemin du répertoire
            if os.path.exists(data_directory):
                try:
                    for root, dirs, files in os.walk(data_directory):
                        for file in files:
                            src_file = os.path.join(root, file)
                            dest_file = os.path.join(destination_path, file)
                            shutil.copy2(src_file, dest_file)
                            print(f"Fichier {src_file} copié vers {dest_file}")
                except Exception as e:
                    print(f"Erreur lors de la copie des fichiers du répertoire {data_directory}: {e}")
            else:
                print(f"Le répertoire {data_directory} n'existe pas.")

print("Copie terminée.")






from qgis.core import (
    QgsProject,
    QgsLineSymbol,
    QgsRuleBasedRenderer
)
from qgis.PyQt.QtGui import QColor
# Définir manuellement le numéro de puits
numero_puit = "PM3_001"  # À modifier manuellement par l'opérateur
diam_det_pre = "100"   #....DN de la couche DET_PREà renseigner par l'utilisateur

# Récupérer la couche (remplace par le nom exact si besoin)
layer_name = "DET_PRE_Fusionnée" #Remplassez par DET_PRE

# Nom de la couche dans le projet QGIS
layer = QgsProject.instance().mapLayersByName(layer_name)[0]



if not layer:
    print(f"Erreur : la couche '{layer}' n'a pas été trouvée dans le projet.")
else:
    layer.startEditing()

    # Réinitialiser les champs NUMERO_1 et DISTANCE, mettre à jour ID_LIV et calculer X_1 / Y_1
    for feature in layer.getFeatures():
        typ_reseau = feature["ID_LIV"]
        if typ_reseau and "SGMY" not in typ_reseau:
            nouvelle_valeur = f"SGMY_{typ_reseau}_{numero_puit}"
            feature.setAttribute("ID_LIV", nouvelle_valeur)
            feature.setAttribute("DN", diam_det_pre)

            #print(nouvelle_valeur)
            
        layer.updateFeature(feature)
            
    if layer.commitChanges():
        print("Modifications enregistrées avec succès.")
    else:
        print("Erreur lors de l'enregistrement des modifications.")




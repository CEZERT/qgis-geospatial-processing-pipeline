#Appliquer un style catégorisé sur le champ d'une couche


#-------------------------pour Storengy-----------------------------------
from qgis.PyQt.QtGui import QColor
from qgis.core import QgsCategorizedSymbolRenderer, QgsRendererCategory, QgsSymbol
import random

# Fonction pour appliquer un style catégorisé avec des couleurs spécifiques par valeur du champ 'ID_LIV'
def apply_categorized_style():
    # Obtenir la couche active
    layer = iface.activeLayer()
    
    # Vérifier si la couche est valide
    if not layer:
        QMessageBox.information(None, "Information", "Aucune couche active.")
        return
    
    # Obtenir l'index du champ 'ID_LIV'
    id_liv_field_index = layer.fields().indexFromName('ID_LIV')
    
    # Vérifier si le champ 'ID_LIV' existe
    if id_liv_field_index == -1:
        QMessageBox.information(None, "Information", "Le champ 'ID_LIV' n'a pas été trouvé dans la couche.")
        return
    
    # Obtenir les valeurs uniques du champ 'ID_LIV'
    id_liv_values = set()
    for feature in layer.getFeatures():
        id_liv_values.add(feature.attributes()[id_liv_field_index])
    
    # Définir les couleurs spécifiques pour certaines valeurs
    color_mapping = {
        'EP': '#a47158',
        'FO': '#000000',
        'IA': '#aaaaaa', 'MG': '#aaaaaa', 'PG': '#aaaaaa', 'PA': '#aaaaaa', 'CA': '#aaaaaa',
        'UN': '#000000',
        'NG': '#FFA500',
        'FG': '#ff9e01',
        'HW': '#ffa9ff',
        'MTH': '#b700ff',
        'TEG': '#ffffff',
        'O': '#323232',
        'CW': '#33a02c',
        'AN': '#ff0109',
        'IW': '#0123ff', 'PW': '#0123ff',
        'BW': '#6bcee3',
        'CD': '#729b6f',
        'DO': '#ffd700',
        'FW': '#1f78b4',
        'WW': '#654321',
        'RW': '#191970',
        'BT': '#e31a1c', 'HT': '#e31a1c', 'MALT': '#e31a1c',
        'PC': '#20a086',
        'TA': '#ffbb01'
    }
    
    # Créer des catégories avec des couleurs spécifiques ou aléatoires
    categories = []
    for value in id_liv_values:
        symbol = QgsSymbol.defaultSymbol(layer.geometryType())
        color = color_mapping.get(value, QColor(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255)))
        symbol.setColor(QColor(color))
        category = QgsRendererCategory(value, symbol, str(value))
        categories.append(category)
    
    # Appliquer le renderer catégorisé à la couche
    renderer = QgsCategorizedSymbolRenderer('ID_LIV', categories)
    layer.setRenderer(renderer)
    
    # Rafraîchir la couche pour appliquer les changements
    layer.triggerRepaint()

# Exécuter la fonction pour appliquer le style catégorisé
apply_categorized_style()


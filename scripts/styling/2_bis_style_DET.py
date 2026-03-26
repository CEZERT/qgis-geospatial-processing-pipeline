from qgis.core import (
    QgsProject,
    QgsMarkerSymbol,
    QgsRuleBasedRenderer
)
from qgis.PyQt.QtGui import QColor

# Récupérer la couche
layer = QgsProject.instance().mapLayersByName("DET")[0] #remplacez par le nom de votre couche

# Créer la racine du rendu par règles
root_rule = QgsRuleBasedRenderer.Rule(None)

# Règle 1 : PROF_1 >= 6.0 → rouge, 4 mm
symbol_red = QgsMarkerSymbol.createSimple({'name': 'circle', 'color': 'red', 'size': '4'})
rule_red = QgsRuleBasedRenderer.Rule(symbol_red)
rule_red.setFilterExpression('"PROF_1" >= 6.0')
rule_red.setLabel('PROF_1 >= 6.0')

# Règle 2 : PROF_1 >= 2.5 et < 6.0 → orange, 4 mm
symbol_orange = QgsMarkerSymbol.createSimple({'name': 'circle', 'color': 'orange', 'size': '4'})
rule_orange = QgsRuleBasedRenderer.Rule(symbol_orange)
rule_orange.setFilterExpression('"PROF_1" >= 2.5 AND "PROF_1" < 6.0')
rule_orange.setLabel('2.5 <= PROF_1 < 6.0')

# Règle 3 : par défaut → bleu clair, 2 mm
symbol_default = QgsMarkerSymbol.createSimple({'name': 'circle', 'color': 'lightblue', 'size': '2'})
rule_default = QgsRuleBasedRenderer.Rule(symbol_default)
rule_default.setFilterExpression('\"PROF_1\" < 2.5 OR \"PROF_1\" IS NULL')
rule_default.setLabel('Autres')

# Ajouter les règles à la racine
root_rule.appendChild(rule_red)
root_rule.appendChild(rule_orange)
root_rule.appendChild(rule_default)

# Appliquer le rendu à la couche
renderer = QgsRuleBasedRenderer(root_rule)
layer.setRenderer(renderer)
layer.triggerRepaint()

print("✅ Style appliqué à la couche selon les valeurs de PROF_1.")

from qgis.core import (
    QgsProject,
    QgsLineSymbol,
    QgsRuleBasedRenderer
)
from qgis.PyQt.QtGui import QColor

# Récupérer la couche (remplace par le nom exact si besoin)
layer = QgsProject.instance().mapLayersByName("DET_PRE_Fusionnée")[0] #Remplacez par DET_PRE

# Créer la racine du rendu par règles
root_rule = QgsRuleBasedRenderer.Rule(None)

# Règle A : bleu
symbol_a = QgsLineSymbol.createSimple({'color': 'blue', 'width': '0.86'})
rule_a = QgsRuleBasedRenderer.Rule(symbol_a)
rule_a.setFilterExpression('"CLASSE_XY" = \'A\'')
rule_a.setLabel('CLASSE_XY = A')

# Règle B : orange
symbol_b = QgsLineSymbol.createSimple({'color': 'orange', 'width': '0.86'})
rule_b = QgsRuleBasedRenderer.Rule(symbol_b)
rule_b.setFilterExpression('"CLASSE_XY" = \'B\'')
rule_b.setLabel('CLASSE_XY = B')

# Règle C : rouge
symbol_c = QgsLineSymbol.createSimple({'color': 'red', 'width': '0.86'})
rule_c = QgsRuleBasedRenderer.Rule(symbol_c)
rule_c.setFilterExpression('"CLASSE_XY" = \'C\'')
rule_c.setLabel('CLASSE_XY = C')

# Ajouter les règles à la racine
root_rule.appendChild(rule_a)
root_rule.appendChild(rule_b)
root_rule.appendChild(rule_c)

# Appliquer le rendu à la couche
renderer = QgsRuleBasedRenderer(root_rule)
layer.setRenderer(renderer)
layer.triggerRepaint()

print("✅ Style appliqué à la couche selon les valeurs de CLASSE_XY.")

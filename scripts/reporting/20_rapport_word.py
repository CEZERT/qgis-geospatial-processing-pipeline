from qgis.core import (
    QgsProject, QgsLayout, QgsLayoutItemMap, QgsLayoutExporter,
    QgsUnitTypes, QgsReadWriteContext, QgsRectangle, QgsLayoutPoint, QgsLayoutSize
)
from qgis.utils import iface
from datetime import datetime
import docx
from docx import Document
from collections import defaultdict
import tempfile
import os
from docx.shared import Cm

def replace_placeholder(paragraph, placeholder, replacement):
    full_text = ''.join(run.text for run in paragraph.runs)
    if placeholder in full_text:
        new_text = full_text.replace(placeholder, replacement)
        for run in paragraph.runs:
            run.text = ''
        if paragraph.runs:
            paragraph.runs[0].text = new_text
        else:
            paragraph.add_run(new_text)

def replace_placeholder_all(doc, placeholder, replacement):
    for paragraph in doc.paragraphs:
        replace_placeholder(paragraph, placeholder, replacement)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    replace_placeholder(paragraph, placeholder, replacement)

def insert_image_at_placeholder(doc, placeholder, image_path, width_cm=10, height_cm=10):
    for paragraph in doc.paragraphs:
        if placeholder in paragraph.text:
            paragraph.clear()
            run = paragraph.add_run()
            run.add_picture(image_path, width=Cm(width_cm), height=Cm(height_cm))
            break

def generate_extent_image(layer_name='DET_PRE_Fusionnée'):
    layer = QgsProject.instance().mapLayersByName(layer_name)[0]
    project = QgsProject.instance()

    layout = QgsLayout(project)
    layout.initializeDefaults()

    map_item = QgsLayoutItemMap(layout)
    layout.addLayoutItem(map_item)

    map_item.attemptMove(QgsLayoutPoint(5, 5, QgsUnitTypes.LayoutMillimeters))
    map_item.attemptResize(QgsLayoutSize(300, 200, QgsUnitTypes.LayoutMillimeters))

    target_scale = 300
    map_item.setScale(target_scale)

    center = layer.extent().center()
    width_m = (500 / 1000.0) * target_scale
    height_m = (300 / 1000.0) * target_scale

    new_extent = QgsRectangle(
        center.x() - width_m / 2,
        center.y() - height_m / 2,
        center.x() + width_m / 2,
        center.y() + height_m / 2
    )

    map_item.setExtent(new_extent)

    visible_layers = [layer for layer in QgsProject.instance().layerTreeRoot().checkedLayers()]
    map_item.setLayers(visible_layers)

    image_path = os.path.join(tempfile.gettempdir(), "etendue.png")
    exporter = QgsLayoutExporter(layout)
    exporter.exportToImage(image_path, QgsLayoutExporter.ImageExportSettings())

    return image_path
	


def generate_atlas_images(layer_name='DET_PRE_Fusionnée'):
    import tempfile
    import os
    from PIL import Image

    layers = QgsProject.instance().mapLayersByName(layer_name)
    if not layers:
        raise ValueError(f"⚠️ La couche '{layer_name}' est introuvable dans le projet QGIS.")
    source_layer = layers[0]
    atlas_data = []

    features = sorted(
        [f for f in source_layer.getFeatures() if f['CLASSE_XY'] in ('B', 'C')],
        key=lambda f: f['CLASSE_XY']
    )

    for idx, feature in enumerate(features):
        classe = feature['CLASSE_XY']
        prob = str(feature['PROB']) if feature['PROB'] else ""
        obs = str(feature['OBS']) if feature['OBS'] else ""
        shape_leng = feature['Shape_leng'] if feature['Shape_leng'] else ""
        try:
            numero = int(feature['NUMERO']) if feature['NUMERO'] is not None else ""
        except (ValueError, TypeError):
            numero = ""

        # Créer une image blanche temporaire
        image_path = os.path.join(tempfile.gettempdir(), f"atlas_{classe}_{idx}.png")
        img = Image.new('RGB', (1000, 600), color='white')
        img.save(image_path)

        atlas_data.append((classe, image_path, prob, obs, numero, shape_leng))

    return atlas_data



from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def insert_atlas_images(doc, atlas_data, placeholder='{{atlas}}', width_cm=10, height_cm=10):
    from collections import defaultdict

    grouped = defaultdict(list)
    for item in atlas_data:
        grouped[item[0]].append(item)

    for paragraph in doc.paragraphs:
        if placeholder in paragraph.text:
            parent = paragraph._element.getparent()
            index = parent.index(paragraph._element)
            parent.remove(paragraph._element)

            for i, classe in enumerate(['B', 'C']):
                items = grouped.get(classe, [])
                count = len(items)
                intro_text = f"{count} tronçon{'s' if count != 1 else ''} classé{'s' if count != 1 else ''} en {classe}"

                # Phrase d’introduction en gras et taille 14
                intro_paragraph = doc.add_paragraph()
                run = intro_paragraph.add_run(intro_text)
                run.bold = True
                run.font.size = Pt(14)
                parent.insert(index, intro_paragraph._element)
                index += 1

                for _, image_path, prob, obs, numero, shape_leng in items:
                    # Texte descriptif
                    text = f"PROB : {prob} | OBS : {obs} | NUMERO : {numero} | Longueur : {shape_leng} m"
                    text_paragraph = doc.add_paragraph(text)
                    parent.insert(index, text_paragraph._element)
                    index += 1

                    # Image centrée avec cadre noir
                    image_paragraph = doc.add_paragraph()
                    image_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    run = image_paragraph.add_run()
                    run.add_picture(image_path, width=Cm(width_cm), height=Cm(height_cm))

                    # Bordure noire autour de l'image
                    p = image_paragraph._element
                    pPr = p.get_or_add_pPr()
                    pBdr = OxmlElement('w:pBdr')
                    for border_name in ('top', 'left', 'bottom', 'right'):
                        border = OxmlElement(f'w:{border_name}')
                        border.set(qn('w:val'), 'single')
                        border.set(qn('w:sz'), '8')
                        border.set(qn('w:space'), '4')
                        border.set(qn('w:color'), '000000')
                        pBdr.append(border)
                    pPr.append(pBdr)

                    parent.insert(index, image_paragraph._element)
                    index += 1

                # Saut de page après la première classe (B)
                if i == 0:
                    doc.add_page_break()
                    index += 1

            break


def generate_report(layer_name_det, layer_name_ctrl, template_path, output_path):
    layer_det = QgsProject.instance().mapLayersByName(layer_name_det)[0]
    layer_ctrl = QgsProject.instance().mapLayersByName(layer_name_ctrl)[0]

    dates = []
    nom_reseau = ""
    communes_set = set()
    livrable = ""
    intervenants_set = set()
    modele_to_ope = defaultdict(set)
    modele_to_ope_detection = defaultdict(set)

    for feature in layer_det.getFeatures():
        qdate = feature['DATE_1']
        if qdate:
            dates.append(qdate.toPyDate())

        if not nom_reseau:
            id_liv = feature['ID_LIV']
            if id_liv and '_' in id_liv:
                nom_reseau = id_liv.split('_', 1)[1]

        if not livrable:
            liv = feature['ID_LIV']
            if liv:
                livrable = str(liv)

        commune = feature['COMMUNE']
        if commune:
            communes_set.add(commune)

        ope1 = feature['OPE_1']
        modele1 = feature['MODELE_G_1']
        modele_r1 = feature['MODELE_R_1']
        if ope1 and modele1:
            intervenants_set.add(str(ope1))
            modele_to_ope[str(modele1)].add(str(ope1))
        elif ope1:
            intervenants_set.add(str(ope1))
        if ope1 and modele_r1:
            modele_to_ope_detection[str(modele_r1)].add(str(ope1))

    for feature in layer_ctrl.getFeatures():
        ope2 = feature['OPE_2']
        modele2 = feature['MODELE_G_2']
        modele_r2 = feature['MODELE_R_2']
        if ope2 and modele2:
            intervenants_set.add(str(ope2))
            modele_to_ope[str(modele2)].add(str(ope2))
        elif ope2:
            intervenants_set.add(str(ope2))
        if ope2 and modele_r2:
            modele_to_ope_detection[str(modele_r2)].add(str(ope2))

    dates = sorted(dates)
    date_debut = dates[0].strftime('%d/%m/%Y') if dates else ""
    date_fin = dates[-1].strftime('%d/%m/%Y') if dates else ""
    plage_dates = f"le {date_debut}" if date_debut == date_fin else f"du {date_debut} au {date_fin}"

    communes = ", ".join(sorted(communes_set))
    intervenants = "\n".join(sorted(intervenants_set))
    geolocalisation = ", ".join([f"{len(opes)} {model}" for model, opes in modele_to_ope.items()])
    detection = ", ".join([f"{len(opes)} {model}" for model, opes in modele_to_ope_detection.items()])

    # Traitement de la couche LEV pour la balise {{affleurant}}
    layer_lev = QgsProject.instance().mapLayersByName('LEV')
    affleurant_text = ""

    if layer_lev:
        layer_lev = layer_lev[0]
        idobjet_seen = set()
        type_counts = defaultdict(int)

        for feature in layer_lev.getFeatures():
            idobjet = feature['IDOBJET']
            type_objet = feature['TYPE']
            if idobjet and idobjet not in idobjet_seen:
                idobjet_seen.add(idobjet)
                if type_objet:
                    type_counts[type_objet.upper()] += 1

        affleurant_list = [f"{count} {type_label}" for type_label, count in type_counts.items()]
        affleurant_text = ", ".join(affleurant_list)

    # Traitement de la couche DET_PRE pour la balise {{recap_DET_PRE}}
    layer_det_pre = QgsProject.instance().mapLayersByName('DET_PRE_Fusionnée')
    recap_text = ""

    if layer_det_pre:
        layer_det_pre = layer_det_pre[0]
        total_length = 0.0
        class_lengths = defaultdict(float)
        classe_c_details = []

        for feature in layer_det_pre.getFeatures():
            length = feature['Shape_leng']
            classe = feature['CLASSE_XY']
            prob = feature['PROB']
            obs = feature['OBS']

            if length:
                total_length += length
                if classe:
                    class_lengths[classe] += length
                if classe == 'C':
                    prob_text = str(prob) if prob else ""
                    obs_text = str(obs) if obs else ""
                    if prob_text or obs_text:
                        classe_c_details.append(f"  - PROB : {prob_text} | OBS : {obs_text}")

        recap_lines = [f"Longueur totale : {round(total_length)} m"]

        for classe in sorted(class_lengths.keys()):
            length = class_lengths[classe]
            recap_lines.append(f"Classe {classe} : {round(length)} m")

        if classe_c_details:
            recap_lines.extend(classe_c_details)

        recap_text = "\n".join(recap_lines)

    image_path = generate_extent_image('DET_PRE_Fusionnée')

    doc = Document(template_path)

    placeholders = {
        '{{plage_dates}}': plage_dates,
        '{{nom_reseau}}': nom_reseau,
        '{{communes}}': communes,
        '{{livrable}}': livrable,
        '{{intervenants}}': intervenants,
        '{{geolocalisation}}': geolocalisation,
        '{{detection}}': detection,
        '{{affleurant}}': affleurant_text,
        '{{recap_DET_PRE}}': recap_text
    }

    for placeholder, value in placeholders.items():
        replace_placeholder_all(doc, placeholder, value)

    insert_image_at_placeholder(doc, '{{etendue}}', image_path, width_cm=10, height_cm=10)

    # 🔽 Ajout de l'atlas ici
    atlas_data = generate_atlas_images('DET_PRE_Fusionnée')
    insert_atlas_images(doc, atlas_data)

    doc.save(output_path)

	

# Exemple d'utilisation
generate_report(
    layer_name_det='DET',
    layer_name_ctrl='DET_CTRL',
    template_path=r"S:\09-Production\CLIENTS\STORENGY\25-0496 DETE CLASSE A ETREZ\Travail\MING\Templates\template_rapport.docx",
    output_path=r"S:\09-Production\CLIENTS\STORENGY\25-0594 DETE CLASSE A GERMIGNY\Travail\DAO\PM8\SGMY_PC_PM8_MY_001\TRAITEMENT\Rapport_d_intervention.docx"
)

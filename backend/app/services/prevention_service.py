"""Guides structurés d'orientation, prévention culturale et vigilance (Maïs, Arachide, Sorgho, Mil, Tomate, Niébé).

RÈGLE DE SÉCURITÉ AGRONOMIQUE (Sections 15, 16, 21, 67) :
- Ces fiches d'orientation sont explicitement marquées 'CADRE PRÉVENTIF — À VALIDER LOCALEMENT PAR UN AGRONOME'.
- Elles aident à observer, prévenir culturalement et préparer une escalade vers un agronome.
- Elles ne posent JAMAIS de diagnostic définitif automatique et ne prescrivent JAMAIS de pesticide, dose ou mélange.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

CROP_PREVENTION_GUIDES: Dict[str, Dict[str, Any]] = {
    "mais": {
        "crop_key": "mais",
        "crop_name": "Maïs",
        "zones_tchad": "Principalement zone soudanienne (Sud) et zones irriguées / bas-fonds bien arrosés",
        "validation_status": "cadre_pedagogique_a_valider_agronome_local",
        "disclaimer": (
            "Guide d'observation et de prévention culturale uniquement. Ne remplace pas un agronome et "
            "ne prescrit aucun pesticide ni dosage."
        ),
        "common_risks_to_watch": [
            {
                "category": "ravageur",
                "title": "Ravageurs foliaires / du cornet (ex. chenilles défoliatrices)",
                "visual_signs": "Trous irréguliers sur jeunes feuilles, sciure/déjections dans le cornet central.",
                "field_checks": "Inspecter le cornet central tôt le matin sur 10 à 20 plants répartis dans la parcelle.",
                "preventive_practices": [
                    "Semis groupé dès l'installation réelle des pluies pour éviter les décalages de cycle.",
                    "Désherbage précoce des bordures et suivi hebdomadaire dès la levée.",
                    "Ramassage manuel en cas de foyer très limité ; escalader vers un agent/agronome si l'attaque dépasse quelques plants.",
                ],
            },
            {
                "category": "maladie",
                "title": "Maladies foliaires / viroses (ex. stries jaunes, taches foliaires)",
                "visual_signs": "Rayures chlorotiques parallèles aux nervures ou taches allongées brunes/grises.",
                "field_checks": "Vérifier si les symptômes touchent des plants isolés ou toute une bande, et noter le stade.",
                "preventive_practices": [
                    "Utiliser des semences saines et variétés adaptées recommandées localement (ex. semences certifiées).",
                    "Rotation culturale (alterner maïs avec légumineuses comme arachide ou niébé).",
                    "Éviter l'excès d'humidité stagnante et éliminer les résidus fortement atteints après récolte.",
                ],
            },
            {
                "category": "stress_hydrique",
                "title": "Stress hydrique & carence nutritionnelle",
                "visual_signs": "Enroulement des feuilles en cornet aux heures chaudes, jaunissement en V des feuilles basses.",
                "field_checks": "Consulter le cumul pluviométrique 10 jours et vérifier l'humidité du sol à 10–15 cm.",
                "preventive_practices": [
                    "Sensibilité maximale à la floraison et au remplissage des grains : suivre la pluie mesurée.",
                    "Paillage / travail conservateur de l'eau et apport de matière organique bien décomposée.",
                    "Faire évaluer tout besoin en fertilisation par un agronome selon le sol local.",
                ],
            },
        ],
        "how_to_proceed_safely": [
            "1. Photographier nettement la feuille ET le plant entier (soleil dans le dos).",
            "2. Enregistrer le constat dans AGROSMART AI sans supposer la cause.",
            "3. Noter la pluie mesurée des 10 derniers jours et le stade du maïs.",
            "4. Soumettre le dossier à un agronome ou demander une visite terrain avant tout traitement phytosanitaire.",
        ],
    },
    "arachide": {
        "crop_key": "arachide",
        "crop_name": "Arachide",
        "zones_tchad": "Zone soudanienne et bande sud-sahélienne (sols légers sablonneux bien drainés)",
        "validation_status": "cadre_pedagogique_a_valider_agronome_local",
        "disclaimer": (
            "Guide d'observation et de prévention culturale uniquement. Ne remplace pas un agronome et "
            "ne prescrit aucun pesticide ni dosage."
        ),
        "common_risks_to_watch": [
            {
                "category": "maladie",
                "title": "Taches foliaires (ex. cercosporioses) & virose (ex. rosette)",
                "visual_signs": "Petites taches brunes/noires avec halo jaune sur feuilles, chute précoce des feuilles, ou plants rabougris en touffe jaune/verte.",
                "field_checks": "Vérifier l'âge de la culture, la densité de semis et la présence éventuelle de pucerons sous les jeunes pousses.",
                "preventive_practices": [
                    "Rotation culturale obligatoire (ne pas ressemer arachide sur arachide plusieurs années de suite).",
                    "Semis à densité recommandée localement et désherbage soigneux dès les premières semaines.",
                    "Arrachage précoce des quelques plants très rabougris si confirmé par un agent/agronome.",
                ],
            },
            {
                "category": "stress_hydrique",
                "title": "Sécheresse en fin de cycle & risque de moisissures post-récolte (aflatoxines)",
                "visual_signs": "Flétrissement en période de formation des gousses, gousses abîmées ou séchées lentement sur sol humide.",
                "field_checks": "Suivre le cumul de pluie mesurée et l'état de maturité avant arrachage.",
                "preventive_practices": [
                    "Récolter à maturité réelle sans laisser trop longtemps les gousses dans un sol desséché ou détrempé.",
                    "Sécher rapidement les gousses sur une surface propre et aérée (éviter le contact direct avec terre humide).",
                    "Trier et écarter les gousses moisies, cassées ou attaquées par les insectes avant stockage sec.",
                ],
            },
            {
                "category": "ravageur",
                "title": "Insectes piqueurs-suceurs & ravageurs du sol (termites, iules)",
                "visual_signs": "Gousses perforées ou galeries au collet, colonies d'insectes sur jeunes tiges.",
                "field_checks": "Examiner le collet et 2–3 pieds déterrés délicatement en bordure de zone atteinte.",
                "preventive_practices": [
                    "Éviter les retards de récolte (les termites attaquent davantage les gousses laissées en terre sèche).",
                    "Maintenir la parcelle propre et consulter un agronome local avant toute intervention.",
                ],
            },
        ],
        "how_to_proceed_safely": [
            "1. Prendre 2 photos nettes : feuilles touchées + vue d'ensemble de la zone.",
            "2. Vérifier la pluviométrie mesurée sur la parcelle et les dates de semis/désherbage.",
            "3. Ouvrir le fil de télé-conseil avec votre agent ou agronome avant tout achat de produit.",
            "4. En fin de cycle, prioriser un séchage propre et rapide pour préserver la qualité sanitaire.",
        ],
    },
    "sorgho": {
        "crop_key": "sorgho",
        "crop_name": "Sorgho (pluvial & berbéré)",
        "zones_tchad": "Sorgho pluvial (Sud/Centre) et sorgho de décrue berbéré (cuvettes sahéliennes et lacustres)",
        "validation_status": "cadre_pedagogique_a_valider_agronome_local",
        "disclaimer": "Guide préventif uniquement ; aucune prescription chimique automatique.",
        "common_risks_to_watch": [
            {
                "category": "autre",
                "title": "Plantes parasites (ex. Striga) & aléas pluviométriques",
                "visual_signs": "Plants chétifs, dessèchement précoce malgré humidité, apparition de petites fleurs violettes/roses au pied.",
                "field_checks": "Noter les zones touchées dans le carnet pour adapter la rotation de la saison suivante.",
                "preventive_practices": [
                    "Association ou rotation avec légumineuses (niébé, arachide) pour réduire la pression parasitaire.",
                    "Arrachage des plantes parasites avant leur floraison/grenaison.",
                    "Pour le berbéré : surveiller le retrait de l'eau et le repiquage au bon stade.",
                ],
            },
        ],
        "how_to_proceed_safely": [
            "1. Consigner les dates de semis/repiquage (même approximatives) et la pluie mesurée.",
            "2. Documenter tout symptôme d'épi ou de feuille par photo nette et solliciter l'agronome.",
        ],
    },
    "mil": {
        "crop_key": "mil",
        "crop_name": "Mil (mil chandelle)",
        "zones_tchad": "Bande sahélienne et zones agropastorales du Centre/Est",
        "validation_status": "cadre_pedagogique_a_valider_agronome_local",
        "disclaimer": "Guide préventif uniquement ; aucune prescription chimique automatique.",
        "common_risks_to_watch": [
            {
                "category": "maladie",
                "title": "Anomalies d'épis & ravageurs (mildiou, mineuse de l'épi, oiseaux)",
                "visual_signs": "Épis déformés/verdâtres, galeries dans l'épi, feuilles striées pâles.",
                "field_checks": "Observer précocement à l'épiaison et estimer l'étendue sur la parcelle.",
                "preventive_practices": [
                    "Semences saines, élimination des plants très déformés tôt en saison, rotation avec niébé.",
                    "Suivi des pauses sèches après semis pour décider rapidement d'un éventuel resemis.",
                ],
            },
        ],
        "how_to_proceed_safely": [
            "1. Mesurer la pluie locale après chaque averse pour suivre l'installation réelle de la saison.",
            "2. Escalader toute anomalie inhabituelle d'épi vers un agent ou agronome.",
        ],
    },
    "tomate": {
        "crop_key": "tomate",
        "crop_name": "Tomate (maraîchage)",
        "zones_tchad": "Périurbain N'Djamena, wadis, bassin du Lac et bas-fonds en contre-saison",
        "validation_status": "cadre_pedagogique_a_valider_agronome_local",
        "disclaimer": "Guide préventif uniquement ; aucune prescription chimique automatique.",
        "common_risks_to_watch": [
            {
                "category": "ravageur",
                "title": "Enroulement, piqueurs-suceurs & mineuses",
                "visual_signs": "Feuilles enroulées/jaunies, petits insectes blancs sous les feuilles, galeries sur feuilles ou fruits.",
                "field_checks": "Examiner la face inférieure des feuilles tôt le matin et vérifier la régularité d'arrosage.",
                "preventive_practices": [
                    "Pépinière protégée (filet fin) et repiquage de plants vigoureux uniquement.",
                    "Arrosage au pied (éviter de mouiller inutilement le feuillage le soir) et paillage.",
                    "Rotation hors solanacées et validation agronomique avant tout produit (respect strict des délais avant récolte).",
                ],
            },
        ],
        "how_to_proceed_safely": [
            "1. Photographier dessus ET dessous de la feuille + le collet.",
            "2. Demander l'avis d'un agronome dans le fil de télé-conseil avant tout traitement sur culture maraîchère.",
        ],
    },
}


def get_prevention_guides(crop: Optional[str] = None) -> List[Dict[str, Any]]:
    if not crop:
        return list(CROP_PREVENTION_GUIDES.values())
    key = crop.strip().lower().replace("ï", "i").replace("é", "e")
    if key in CROP_PREVENTION_GUIDES:
        return [CROP_PREVENTION_GUIDES[key]]
    return [
        g
        for k, g in CROP_PREVENTION_GUIDES.items()
        if key in k or key in g["crop_name"].lower().replace("ï", "i").replace("é", "e")
    ]


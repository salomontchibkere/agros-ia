"""Port d'abstraction IA & Contrôle qualité image/multimodal prudent avec abstention obligatoire (Sections 15–18 & Annexe 3)."""
from __future__ import annotations

import io
from typing import Any, Dict, List, Optional, Protocol

from PIL import Image, ImageStat


class PreAnalysisPort(Protocol):
    def evaluate(
        self,
        observation_id: str,
        image_bytes: Optional[bytes] = None,
        symptoms: Optional[List[str]] = None,
        crop_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        ...


class DisabledPreAnalysisAdapter:
    """Adaptateur par défaut pour la lecture d'observation : aucune inférence automatique silencieuse."""

    def evaluate(
        self,
        observation_id: str,
        image_bytes: Optional[bytes] = None,
        symptoms: Optional[List[str]] = None,
        crop_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        return {
            "enabled": False,
            "experimental": True,
            "observation_id": observation_id,
            "abstention": True,
            "status": "disabled_in_mvp_v1",
            "message": (
                "Aucun diagnostic automatique par IA n'est activé sans validation locale au Tchad. "
                "Vous pouvez lancer le contrôle qualité photo/vidéo + triage documentaire prudent pour préparer l'escalade agronome."
            ),
        }


def _build_crop_symptom_differential(crop_name: Optional[str], symptoms: List[str]) -> List[Dict[str, str]]:
    """
    Construit une grille différentielle documentaire prudente (NON un diagnostic)
    à partir de la culture déclarée et des symptômes cochés.
    ZÉRO prescription chimique ou certitude statistique inventée.
    """
    crop = (crop_name or "").lower()
    sym_set = set(symptoms or [])
    items: List[Dict[str, str]] = []

    if "mais" in crop or "maïs" in crop:
        if "trous_feuilles" in sym_set or "insectes_visibles" in sym_set:
            items.append({
                "category": "ravageur_prioritaire_mais",
                "hint": "Sur maïs avec trous/morsures foliaires : inspecter le cornet tôt le matin (sciure, larves compatibles avec chenille légionnaire ou foreur). Ne pas traiter sans avis agronome.",
            })
        if "jaunissement" in sym_set or "retard_croissance" in sym_set:
            items.append({
                "category": "carence_ou_virose_mais",
                "hint": "Jaunissement/stries sur maïs : vérifier l'humidité du sol, la présence de cicadelles (striure), le drainage et l'historique d'apports organiques.",
            })
    elif "arachide" in crop:
        if "taches_brunes" in sym_set:
            items.append({
                "category": "taches_foliaires_arachide",
                "hint": "Taches brunes/noires sur feuilles d'arachide : documenter la face inférieure, l'humidité ambiante et le stade cultural pour vérification agronome (ex. pistes fongiques foliaires).",
            })
        if "enroulement" in sym_set or "retard_croissance" in sym_set:
            items.append({
                "category": "pucerons_rosette_arachide",
                "hint": "Enroulement/nanisme sur arachide : vérifier la présence de pucerons sous les jeunes pousses et isoler les observations pour l'agronome.",
            })
    elif "tomate" in crop:
        if "taches_brunes" in sym_set or "fletrissement" in sym_set:
            items.append({
                "category": "taches_ou_fletrissement_tomate",
                "hint": "Sur tomate : éviter d'arroser le feuillage le soir, vérifier le collet et les tiges, et joindre photo + courte vidéo au dossier agronome.",
            })
    elif "sorgho" in crop or "mil" in crop:
        if "trous_feuilles" in sym_set or "jaunissement" in sym_set:
            items.append({
                "category": "vigilance_cereale_sahel",
                "hint": "Sur sorgho/mil : inspecter les épis, les tiges (foreurs), et la présence éventuelle de Striga au pied des plants.",
            })

    items.extend([
        {"category": "stress_hydrique", "hint": "Vérifier l'humidité du sol à 10 cm et la régularité des pluies/arrosages."},
        {"category": "chaleur", "hint": "Observer si le flétrissement ou l'enroulement s'accentue aux heures chaudes."},
        {"category": "ravageur", "hint": "Inspecter la face inférieure des feuilles, les cornets et le collet tôt le matin."},
        {"category": "carence", "hint": "Comparer avec l'analyse de sol réelle (pH, matière organique) et l'historique d'apports."},
        {"category": "maladie", "hint": "Seul un agronome qualifié peut confirmer une cause pathologique et recommander une conduite adaptée."},
    ])
    return items


def run_experimental_quality_and_abstention(
    observation_id: str,
    *,
    image_bytes: Optional[bytes],
    symptoms: List[str],
    crop_name: Optional[str],
    video_clips_count: int = 0,
    audio_clips_count: int = 0,
) -> Dict[str, Any]:
    """
    Mode expérimental contrôlé (Sections 15 & 16) :
    1) Contrôle technique réel de qualité photo (résolution, exposition, contraste, teintes végétales).
    2) Prise en compte transparente des clips vidéo / notes vocales et des symptômes déclarés.
    3) Politique d'abstention stricte tant qu'aucun modèle tchadien calibré et validé n'existe.
    4) ZÉRO diagnostic définitif et ZÉRO prescription de pesticide/dosage.
    """
    differential = _build_crop_symptom_differential(crop_name, symptoms)
    multimodal_summary = {
        "has_photo": image_bytes is not None,
        "video_clips_count": video_clips_count,
        "audio_clips_count": audio_clips_count,
        "symptoms_count": len(symptoms or []),
    }

    if not image_bytes:
        return {
            "observation_id": observation_id,
            "experimental": True,
            "model_version": "quality-gate-v2-multimodal-no-disease-classifier",
            "decision": "ABSTAIN_NO_PHOTO",
            "abstention": True,
            "calibrated_probability": False,
            "crop_declared": crop_name or "non précisée",
            "symptoms_reported": symptoms,
            "multimodal_inputs": multimodal_summary,
            "quality_checks": {"has_photo": False},
            "differential_checklist": differential,
            "recommended_next_step": (
                "Dossier multimodal enregistré (vidéo/audio/symptômes). Ajoutez une photo nette ou soumettez directement le dossier à un agronome."
                if (video_clips_count > 0 or audio_clips_count > 0)
                else "Ajoutez une photo nette (ou une capture depuis la caméra en direct) et soumettez le constat à un agronome."
            ),
            "safety_warning": (
                "Ceci n'est PAS un diagnostic et ne contient AUCUNE prescription de traitement. "
                "Ne jamais appliquer un pesticide sans avis agronomique validé."
            ),
        }

    with Image.open(io.BytesIO(image_bytes)) as img:
        rgb = img.convert("RGB")
        w, h = rgb.size
        gray = rgb.convert("L")
        stat = ImageStat.Stat(gray)
        mean_luma = round(float(stat.mean[0]), 1)
        std_contrast = round(float(stat.stddev[0]), 1)

        # Échantillonnage rapide des teintes végétales (vert/jaune-vert/brun foliaire)
        small = rgb.resize((64, 64))
        pixels = list(small.getdata())
        plant_like = sum(1 for r, g, b in pixels if (g >= r * 0.85 and g > b + 8) or (r > 90 and g > 80 and b < 90))
        plant_ratio = round(plant_like / len(pixels), 3)

    issues: List[str] = []
    if w < 160 or h < 160:
        issues.append("Résolution trop faible (approchez-vous de la plante).")
    if mean_luma < 35:
        issues.append("Photo trop sombre (prenez la photo à la lumière du jour, sans ombre portée).")
    if mean_luma > 235:
        issues.append("Photo surexposée / éblouie (placez le soleil dans votre dos).")
    if std_contrast < 14:
        issues.append("Contraste ou netteté insuffisant (stabilisez le téléphone 1 seconde).")
    if plant_ratio < 0.08:
        issues.append("Feuillage ou plante peu visible dans le cadre (recadrez sur la partie touchée).")

    quality_checks = {
        "has_photo": True,
        "width_px": w,
        "height_px": h,
        "mean_luminance": mean_luma,
        "contrast_stddev": std_contrast,
        "plant_tone_ratio": plant_ratio,
        "passed": len(issues) == 0,
        "issues": issues,
    }

    if issues:
        return {
            "observation_id": observation_id,
            "experimental": True,
            "model_version": "quality-gate-v2-multimodal-no-disease-classifier",
            "decision": "REJECT_IMAGE_QUALITY",
            "abstention": True,
            "calibrated_probability": False,
            "crop_declared": crop_name or "non précisée",
            "symptoms_reported": symptoms,
            "multimodal_inputs": multimodal_summary,
            "quality_checks": quality_checks,
            "differential_checklist": differential,
            "recommended_next_step": "Reprenez une photo nette (ou capture caméra) en suivant les conseils ci-dessus, ou demandez une visite terrain.",
            "safety_warning": "Image jugée insuffisamment exploitable : abstention automatique appliquée.",
        }

    return {
        "observation_id": observation_id,
        "experimental": True,
        "model_version": "quality-gate-v2-multimodal-no-disease-classifier",
        "decision": "ABSTAIN_NO_VALIDATED_TCHAD_MODEL",
        "abstention": True,
        "calibrated_probability": False,
        "crop_declared": crop_name or "non précisée",
        "symptoms_reported": symptoms,
        "multimodal_inputs": multimodal_summary,
        "quality_checks": quality_checks,
        "differential_checklist": differential,
        "recommended_next_step": (
            "Dossier visuel techniquement exploitable pour un humain. Soumettez-le à un agronome "
            "ou poursuivez dans le fil de télé-conseil pour recevoir une revue signée."
        ),
        "safety_warning": (
            "MODE EXPÉRIMENTAL — Abstention volontaire : aucun classifieur maladie n'a encore été entraîné "
            "et validé sur un corpus local tchadien (Annexe 3). Aucun diagnostic définitif ni pesticide n'est proposé."
        ),
    }


def get_preanalysis_adapter() -> PreAnalysisPort:
    return DisabledPreAnalysisAdapter()

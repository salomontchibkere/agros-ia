/**
 * Données publiques autonomes & connecteur météo Open-Meteo direct (Tchad — Africa/Ndjamena).
 * Permet un fonctionnement 100 % réel de l'Accueil, de la Météo 7 jours et des Guides Prévention
 * sur GitHub Pages (et hors-ligne) même sans serveur backend connecté.
 */

export interface PublicPreventionGuide {
  crop_key: string;
  crop_name: string;
  zones_tchad: string;
  disclaimer: string;
  common_risks_to_watch: Array<{
    title: string;
    category: string;
    visual_signs: string;
    preventive_practices: string[];
  }>;
  how_to_proceed_safely?: string[];
}

export const CHAD_LOCALITY_COORDS: Record<string, { name: string; lat: number; lon: number }> = {
  "TD-NDJ": { name: "N'Djamena (Chari-Baguirmi)", lat: 12.1348, lon: 15.0557 },
  "TD-MND": { name: "Moundou (Logone Occidental)", lat: 8.5667, lon: 16.0833 },
  "TD-SRH": { name: "Sarh (Moyen-Chari)", lat: 9.1429, lon: 18.3923 },
  "TD-DOB": { name: "Doba (Logone Oriental)", lat: 8.65, lon: 16.85 },
  "TD-PAL": { name: "Pala (Mayo-Kebbi Ouest)", lat: 9.3642, lon: 14.9046 },
  "TD-BNG": { name: "Bongor (Mayo-Kebbi Est)", lat: 10.2806, lon: 15.3722 },
  "TD-KMR": { name: "Koumra (Mandoul)", lat: 8.9126, lon: 17.5539 },
  "TD-ABE": { name: "Abéché (Ouaddaï)", lat: 13.8292, lon: 20.8324 },
  "TD-BOL": { name: "Bol (Lac)", lat: 13.4586, lon: 14.7147 },
  "TD-MGO": { name: "Mongo (Guéra)", lat: 12.1844, lon: 18.693 },
};

export interface PublicWeatherResponse {
  status: string;
  locality_code: string;
  locality_name: string;
  timezone: string;
  data_kind: string;
  source_name: string;
  resolution_note?: string;
  fetched_at_utc?: string;
  is_stale: boolean;
  stale_warning?: string | null;
  message?: string;
  daily_forecast: Array<{
    date: string;
    temp_max_c: number | null;
    temp_min_c: number | null;
    precipitation_mm_forecast: number | null;
    precipitation_prob_pct: number | null;
    wind_max_kmh?: number | null;
    humidity_mean_pct?: number | null;
    environmental_risk?: string;
  }>;
}

export async function fetchDirectOpenMeteo(localityCode: string): Promise<PublicWeatherResponse> {
  const code = localityCode.toUpperCase();
  const loc = CHAD_LOCALITY_COORDS[code] || CHAD_LOCALITY_COORDS["TD-NDJ"];
  const params = new URLSearchParams({
    latitude: String(loc.lat),
    longitude: String(loc.lon),
    daily:
      "temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,wind_speed_10m_max,relative_humidity_2m_mean",
    timezone: "Africa/Ndjamena",
    forecast_days: "7",
  });
  const res = await fetch(`https://api.open-meteo.com/v1/forecast?${params.toString()}`);
  if (!res.ok) {
    throw new Error(`Open-Meteo indisponible (HTTP ${res.status})`);
  }
  const raw = (await res.json()) as {
    daily?: {
      time?: string[];
      temperature_2m_max?: Array<number | null>;
      temperature_2m_min?: Array<number | null>;
      precipitation_sum?: Array<number | null>;
      precipitation_probability_max?: Array<number | null>;
      wind_speed_10m_max?: Array<number | null>;
      relative_humidity_2m_mean?: Array<number | null>;
    };
  };
  const daily = raw.daily || {};
  const dates = daily.time || [];
  const days = dates.map((d, i) => {
    const tMax = daily.temperature_2m_max?.[i] ?? null;
    const pMm = daily.precipitation_sum?.[i] ?? null;
    const wKmh = daily.wind_speed_10m_max?.[i] ?? null;
    let risk = "faible";
    if ((tMax !== null && tMax >= 41) || (pMm !== null && pMm >= 40) || (wKmh !== null && wKmh >= 45)) {
      risk = "eleve";
    } else if ((tMax !== null && tMax >= 38) || (pMm !== null && pMm >= 15) || (wKmh !== null && wKmh >= 30)) {
      risk = "modere";
    }
    return {
      date: d,
      temp_max_c: tMax,
      temp_min_c: daily.temperature_2m_min?.[i] ?? null,
      precipitation_mm_forecast: pMm,
      precipitation_prob_pct: daily.precipitation_probability_max?.[i] ?? null,
      wind_max_kmh: wKmh,
      humidity_mean_pct: daily.relative_humidity_2m_mean?.[i] ?? null,
      environmental_risk: risk,
    };
  });

  return {
    status: "ok",
    locality_code: code,
    locality_name: loc.name,
    timezone: "Africa/Ndjamena",
    data_kind: "forecast",
    source_name: "Open-Meteo (modèles globaux — accès direct navigateur)",
    resolution_note:
      "Modèle météorologique global interpolé au chef-lieu ; ne constitue pas une mesure exacte à la parcelle.",
    fetched_at_utc: new Date().toISOString(),
    is_stale: false,
    stale_warning: null,
    daily_forecast: days,
  };
}

export const OFFLINE_PREVENTION_GUIDES: Record<string, PublicPreventionGuide> = {
  mais: {
    crop_key: "mais",
    crop_name: "Maïs",
    zones_tchad: "Principalement zone soudanienne (Sud) et zones irriguées / bas-fonds bien arrosés",
    disclaimer:
      "Guide d'observation et de prévention culturale uniquement. Ne remplace pas un agronome et ne prescrit aucun pesticide ni dosage.",
    common_risks_to_watch: [
      {
        category: "ravageur",
        title: "Ravageurs foliaires / du cornet (ex. chenilles défoliatrices)",
        visual_signs: "Trous irréguliers sur jeunes feuilles, sciure/déjections dans le cornet central.",
        preventive_practices: [
          "Semis groupé dès l'installation réelle des pluies pour éviter les décalages de cycle.",
          "Désherbage précoce des bordures et suivi hebdomadaire dès la levée.",
          "Ramassage manuel en cas de foyer très limité ; escalader vers un agent/agronome si l'attaque dépasse quelques plants.",
        ],
      },
      {
        category: "maladie",
        title: "Maladies foliaires / viroses (ex. stries jaunes, taches foliaires)",
        visual_signs: "Rayures chlorotiques parallèles aux nervures ou taches allongées brunes/grises.",
        preventive_practices: [
          "Utiliser des semences saines et variétés adaptées recommandées localement.",
          "Rotation culturale (alterner maïs avec légumineuses comme arachide ou niébé).",
          "Éviter l'excès d'humidité stagnante et éliminer les résidus fortement atteints après récolte.",
        ],
      },
      {
        category: "stress_hydrique",
        title: "Stress hydrique & carence nutritionnelle",
        visual_signs: "Enroulement des feuilles en cornet aux heures chaudes, jaunissement en V des feuilles basses.",
        preventive_practices: [
          "Sensibilité maximale à la floraison et au remplissage des grains : suivre la pluie mesurée.",
          "Paillage / travail conservateur de l'eau et apport de matière organique bien décomposée.",
          "Faire évaluer tout besoin en fertilisation par un agronome selon le sol local.",
        ],
      },
    ],
  },
  arachide: {
    crop_key: "arachide",
    crop_name: "Arachide",
    zones_tchad: "Zone soudanienne et bande sud-sahélienne (sols légers sablonneux bien drainés)",
    disclaimer:
      "Guide d'observation et de prévention culturale uniquement. Ne remplace pas un agronome et ne prescrit aucun pesticide ni dosage.",
    common_risks_to_watch: [
      {
        category: "maladie",
        title: "Taches foliaires (ex. cercosporioses) & virose (ex. rosette)",
        visual_signs:
          "Petites taches brunes/noires avec halo jaune sur feuilles, chute précoce des feuilles, ou plants rabougris en touffe jaune/verte.",
        preventive_practices: [
          "Rotation culturale obligatoire (ne pas ressemer arachide sur arachide plusieurs années de suite).",
          "Semis à densité recommandée localement et désherbage soigneux dès les premières semaines.",
          "Arrachage précoce des quelques plants très rabougris si confirmé par un agent/agronome.",
        ],
      },
      {
        category: "stress_hydrique",
        title: "Sécheresse en fin de cycle & risque de moisissures post-récolte (aflatoxines)",
        visual_signs: "Flétrissement en période de formation des gousses, gousses abîmées ou séchées lentement sur sol humide.",
        preventive_practices: [
          "Récolter à maturité réelle sans laisser trop longtemps les gousses dans un sol desséché ou détrempé.",
          "Sécher rapidement les gousses sur une surface propre et aérée (éviter le contact direct avec terre humide).",
          "Trier et écarter les gousses moisies, cassées ou attaquées par les insectes avant stockage sec.",
        ],
      },
      {
        category: "ravageur",
        title: "Insectes piqueurs-suceurs & ravageurs du sol (termites, iules)",
        visual_signs: "Gousses perforées ou galeries au collet, colonies d'insectes sur jeunes tiges.",
        preventive_practices: [
          "Éviter les retards de récolte (les termites attaquent davantage les gousses laissées en terre sèche).",
          "Maintenir la parcelle propre et consulter un agronome local avant toute intervention.",
        ],
      },
    ],
  },
  sorgho: {
    crop_key: "sorgho",
    crop_name: "Sorgho (pluvial & berbéré)",
    zones_tchad: "Sorgho pluvial (Sud/Centre) et sorgho de décrue berbéré (cuvettes sahéliennes et lacustres)",
    disclaimer: "Guide préventif uniquement ; aucune prescription chimique automatique.",
    common_risks_to_watch: [
      {
        category: "autre",
        title: "Plantes parasites (ex. Striga) & aléas pluviométriques",
        visual_signs:
          "Plants chétifs, dessèchement précoce malgré humidité, apparition de petites fleurs violettes/roses au pied.",
        preventive_practices: [
          "Association ou rotation avec légumineuses (niébé, arachide) pour réduire la pression parasitaire.",
          "Arrachage des plantes parasites avant leur floraison/grenaison.",
          "Pour le berbéré : surveiller le retrait de l'eau et le repiquage au bon stade.",
        ],
      },
    ],
  },
  mil: {
    crop_key: "mil",
    crop_name: "Mil (mil chandelle)",
    zones_tchad: "Bande sahélienne et zones agropastorales du Centre/Est",
    disclaimer: "Guide préventif uniquement ; aucune prescription chimique automatique.",
    common_risks_to_watch: [
      {
        category: "maladie",
        title: "Anomalies d'épis & ravageurs (mildiou, mineuse de l'épi, oiseaux)",
        visual_signs: "Épis déformés/verdâtres, galeries dans l'épi, feuilles striées pâles.",
        preventive_practices: [
          "Semences saines, élimination des plants très déformés tôt en saison, rotation avec niébé.",
          "Suivi des pauses sèches après semis pour décider rapidement d'un éventuel resemis.",
        ],
      },
    ],
  },
  tomate: {
    crop_key: "tomate",
    crop_name: "Tomate (maraîchage)",
    zones_tchad: "Périurbain N'Djamena, wadis, bassin du Lac et bas-fonds en contre-saison",
    disclaimer: "Guide préventif uniquement ; aucune prescription chimique automatique.",
    common_risks_to_watch: [
      {
        category: "ravageur",
        title: "Enroulement, piqueurs-suceurs & mineuses",
        visual_signs:
          "Feuilles enroulées/jaunies, petits insectes blancs sous les feuilles, galeries sur feuilles ou fruits.",
        preventive_practices: [
          "Pépinière protégée (filet fin) et repiquage de plants vigoureux uniquement.",
          "Arrosage au pied (éviter de mouiller inutilement le feuillage le soir) et paillage.",
          "Rotation hors solanacées et validation agronomique avant tout produit (respect strict des délais avant récolte).",
        ],
      },
    ],
  },
};

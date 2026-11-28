import React, { useState } from "react";
import { AppLang } from "../i18n/translations";
import { assetUrl } from "../lib/api";
import { canSpeak, speakText, stopSpeaking } from "../lib/voiceUtils";

type CropCategory = "all" | "mais" | "arachide" | "tomate" | "sorgho_mil" | "sol";
type HealthFilter = "all" | "sain" | "malade";
type ViewMode = "compare" | "grid";

export interface AtlasCard {
  id: string;
  crop: Exclude<CropCategory, "all">;
  cropLabel: string;
  status: "sain" | "malade";
  statusLabel: string;
  title: string;
  image: string;
  visualSigns: string[];
  doNotConfuseWith: string;
  preventiveActions: string[];
  linkedSymptoms: string[];
}

export const ATLAS_CARDS: AtlasCard[] = [
  // --- MAÏS ---
  {
    id: "mais_sain",
    crop: "mais",
    cropLabel: "Maïs",
    status: "sain",
    statusLabel: "Plante saine ✓",
    title: "Maïs sain — Feuillage & Cornet de référence",
    image: "/atlas/mais_sain.svg",
    visualSigns: [
      "Feuilles dressées d'un vert uniforme et franc, sans taches ni trous.",
      "Cornet central propre (aucune sciure brune ni larve visible).",
      "Tige vigoureuse et croissance régulière sur l'ensemble de la parcelle.",
    ],
    doNotConfuseWith: "Un léger enroulement ponctuel à midi par forte chaleur peut être transitoire si le plant se redresse le matin.",
    preventiveActions: [
      "Maintenir un désherbage précoce (2–3 semaines après levée).",
      "Inspecter 10 plants au hasard chaque semaine tôt le matin.",
    ],
    linkedSymptoms: [],
  },
  {
    id: "mais_chenille",
    crop: "mais",
    cropLabel: "Maïs",
    status: "malade",
    statusLabel: "Ravageur / Dégâts ⚠️",
    title: "Maïs atteint — Trous foliaires & Sciure dans le cornet",
    image: "/atlas/mais_chenille.svg",
    visualSigns: [
      "Rangées de trous irréguliers ou fenêtres translucides sur les jeunes feuilles.",
      "Présence de sciure brunâtre (déjections) au cœur du cornet.",
      "Observation possible de petites larves tôt le matin ou en fin d'après-midi.",
    ],
    doNotConfuseWith: "Dégâts mécaniques de grêle/vent ou morsures ponctuelles de criquets en bordure de champ.",
    preventiveActions: [
      "Surveillance hebdomadaire dès la levée ; ramassage manuel précoce si attaque très localisée.",
      "Prendre photo + courte vidéo du cornet et soumettre à l'agronome avant toute intervention.",
    ],
    linkedSymptoms: ["trous_feuilles", "insectes_visibles"],
  },
  {
    id: "mais_jaunissement",
    crop: "mais",
    cropLabel: "Maïs",
    status: "malade",
    statusLabel: "Maladie / Carence ⚠️",
    title: "Maïs atteint — Jaunissement en V ou Stries parallèles",
    image: "/atlas/mais_jaunissement.svg",
    visualSigns: [
      "Jaunissement en forme de « V » partant de la pointe des feuilles basses (piste carence/eau).",
      "Ou stries vert pâle / jaunes parallèles aux nervures sur jeunes feuilles (piste striure virale).",
      "Croissance ralentie par taches dans le champ.",
    ],
    doNotConfuseWith: "Asphyxie racinaire temporaire après une forte pluie stagnante dans un bas-fond.",
    preventiveActions: [
      "Vérifier le drainage, la matière organique (compost) et la rotation avec une légumineuse (arachide/niébé).",
      "Utiliser des semences saines et demander une revue agronome avant tout apport correctif.",
    ],
    linkedSymptoms: ["jaunissement", "retard_croissance"],
  },

  // --- ARACHIDE ---
  {
    id: "arachide_saine",
    crop: "arachide",
    cropLabel: "Arachide",
    status: "sain",
    statusLabel: "Plante saine ✓",
    title: "Arachide saine — Folioles propres & Port vigoureux",
    image: "/atlas/arachide_saine.svg",
    visualSigns: [
      "Quatre folioles bien développées, vert brillant, sans points noirs ni halo jaune.",
      "Port bien étalé couvrant progressivement le sol meuble.",
      "Floraison jaune régulière au ras du sol sans nanisme.",
    ],
    doNotConfuseWith: "La fermeture naturelle des folioles en fin de journée (mouvement normal de la plante).",
    preventiveActions: [
      "Pratiquer la rotation culturale (ne pas resemer arachide sur arachide).",
      "Buttage léger et désherbage soigné avant la pénétration des gynophores.",
    ],
    linkedSymptoms: [],
  },
  {
    id: "arachide_taches",
    crop: "arachide",
    cropLabel: "Arachide",
    status: "malade",
    statusLabel: "Maladie foliaire ⚠️",
    title: "Arachide malade — Taches brunes à halo jaune (type cercosporiose)",
    image: "/atlas/arachide_taches.svg",
    visualSigns: [
      "Petites taches rondes brun foncé ou noires apparaissant d'abord sur les vieilles feuilles basses.",
      "Halo jaune visible autour des taches sur la face supérieure.",
      "Chute prématurée des feuilles en cas de forte humidité prolongée.",
    ],
    doNotConfuseWith: "Brûlures solaires localisées ou éclaboussures de boue séchée après un orage.",
    preventiveActions: [
      "Rotation obligatoire avec maïs, sorgho ou mil ; retirer/composter les résidus très atteints après récolte.",
      "Photographier le dessus et le dessous de la feuille pour validation agronome (pas de fongicide sans avis).",
    ],
    linkedSymptoms: ["taches_brunes", "jaunissement"],
  },
  {
    id: "arachide_rosette",
    crop: "arachide",
    cropLabel: "Arachide",
    status: "malade",
    statusLabel: "Maladie / Insectes ⚠️",
    title: "Arachide malade — Enroulement, Marbrure & Nanisme (piste rosette)",
    image: "/atlas/arachide_rosette.svg",
    visualSigns: [
      "Plant rabougri en petite touffe compacte avec folioles crispées et marbrées jaune/vert.",
      "Présence fréquente de petits pucerons sombres sous les jeunes pousses.",
      "Forte baisse de formation des gousses sur les pieds touchés.",
    ],
    doNotConfuseWith: "Manque d'eau généralisé (qui touche toute une zone uniformément sans marbrure en mosaïque).",
    preventiveActions: [
      "Semer tôt dès l'installation réelle des pluies avec une densité régulière (couverture rapide du sol).",
      "Signaler rapidement dans l'application avec photo rapprochée des pousses pour suivi agronome.",
    ],
    linkedSymptoms: ["enroulement", "retard_croissance", "insectes_visibles"],
  },

  // --- TOMATE ---
  {
    id: "tomate_saine",
    crop: "tomate",
    cropLabel: "Tomate",
    status: "sain",
    statusLabel: "Plante saine ✓",
    title: "Tomate saine — Feuillage vert & Tige ferme",
    image: "/atlas/tomate_saine.svg",
    visualSigns: [
      "Feuilles découpées vert franc, port ferme même en milieu de journée.",
      "Collet et tige sans taches sombres ni suintement.",
      "Fruits lisses sans taches brunes ni pourriture apicale.",
    ],
    doNotConfuseWith: "Une légère courbure des feuilles du bas par forte chaleur si elles redeviennent fermes le matin.",
    preventiveActions: [
      "Arroser toujours au pied (jamais sur le feuillage le soir) et pailler le sol.",
      "Tuteurer et espacer les plants pour bien aérer le feuillage.",
    ],
    linkedSymptoms: [],
  },
  {
    id: "tomate_taches",
    crop: "tomate",
    cropLabel: "Tomate",
    status: "malade",
    statusLabel: "Maladie foliaire ⚠️",
    title: "Tomate malade — Taches brunes concentriques & Flétrissement",
    image: "/atlas/tomate_taches.svg",
    visualSigns: [
      "Taches brunes/noires en cercles concentriques bordées de jaune sur les feuilles basses.",
      "Possibles lésions sombres sur les tiges ou flétrissement progressif.",
      "Propagation rapide en cas d'humidité élevée ou d'arrosage par aspersion.",
    ],
    doNotConfuseWith: "Manque d'eau simple ou brûlure due à un engrais mal dilué en contact avec la feuille.",
    preventiveActions: [
      "Supprimer délicatement les feuilles basses touchant le sol et arroser uniquement au pied le matin.",
      "Envoyer photo + courte vidéo au télé-conseil agronome (zéro traitement chimique sans confirmation).",
    ],
    linkedSymptoms: ["taches_brunes", "fletrissement"],
  },

  // --- SORGHO / MIL ---
  {
    id: "sorgho_sain",
    crop: "sorgho_mil",
    cropLabel: "Sorgho / Mil",
    status: "sain",
    statusLabel: "Plante saine ✓",
    title: "Sorgho / Mil sain — Épi dégagé & Tige robuste",
    image: "/atlas/sorgho_sain.svg",
    visualSigns: [
      "Tige droite solide, feuilles longues vert régulier sans perforation.",
      "Panicule/épi bien rempli et dégagé de la gaine.",
      "Absence de plante parasite (Striga à fleurs mauves) autour du pied.",
    ],
    doNotConfuseWith: "La couleur légèrement rougeâtre naturelle des gaines sur certaines variétés locales de sorgho.",
    preventiveActions: [
      "Associer ou alterner avec le niébé/arachide pour réduire le Striga et enrichir le sol.",
      "Conserver les meilleures panicules saines pour la sélection de semences.",
    ],
    linkedSymptoms: [],
  },
  {
    id: "stress_hydrique",
    crop: "sorgho_mil",
    cropLabel: "Sorgho / Mil",
    status: "malade",
    statusLabel: "Stress Hydrique ⚠️",
    title: "Stress hydrique & Coup de chaleur — Enroulement en gouttière",
    image: "/atlas/stress_hydrique.svg",
    visualSigns: [
      "Feuilles enroulées sur elles-mêmes en aiguille aux heures les plus chaudes.",
      "Pointes desséchées jaune-brun et sol sec/fissuré en surface.",
      "Touche souvent les zones les plus sableuses ou exposées en premier.",
    ],
    doNotConfuseWith: "Une maladie fongique ou virale : un fongicide ne guérit JAMAIS un manque d'eau !",
    preventiveActions: [
      "Vérifier l'humidité du sol à 10 cm de profondeur et noter les pauses sèches dans l'onglet Pluviométrie.",
      "Utiliser le paillage, le sarclage léger (briser la croûte) et les cuvettes zaï / demi-lunes.",
    ],
    linkedSymptoms: ["enroulement", "fletrissement", "jaunissement"],
  },

  // --- SOLS ---
  {
    id: "sol_sain",
    crop: "sol",
    cropLabel: "Santé des Sols",
    status: "sain",
    statusLabel: "Sol sain ✓",
    title: "Sol vivant, paillé & bien structuré (Référence)",
    image: "/atlas/sol_sain.svg",
    visualSigns: [
      "Surface protégée par un paillage ou des résidus végétaux (limite l'évaporation).",
      "Terre meuble de couleur plus sombre riche en compost / matière organique.",
      "Bonne infiltration de la pluie et racines profondes bien ramifiées.",
    ],
    doNotConfuseWith: "La couleur naturelle du sol (un sol sableux clair peut être productif s'il est régulièrement enrichi en compost).",
    preventiveActions: [
      "Apporter du compost ou fumier bien décomposé avant les semis.",
      "Pratiquer le test tactile et enregistrer vos vraies analyses labo dans l'onglet Sol/Eau.",
    ],
    linkedSymptoms: [],
  },
  {
    id: "sol_degrade",
    crop: "sol",
    cropLabel: "Santé des Sols",
    status: "malade",
    statusLabel: "Sol dégradé ⚠️",
    title: "Sol sec, compacté — Croûte de battance & Ruissellement",
    image: "/atlas/sol_degrade.svg",
    visualSigns: [
      "Croûte dure en surface qui empêche l'eau de pluie de pénétrer (ruissellement).",
      "Fissures profondes en saison sèche et racines bloquées près de la surface.",
      "Plants chétifs même après de petites pluies.",
    ],
    doNotConfuseWith: "Une simple sécheresse passagère : la croûte bloque même les bonnes pluies.",
    preventiveActions: [
      "Aménager des cuvettes zaï, cordons pierreux ou demi-lunes pour retenir l'eau de pluie.",
      "Réincorporer la matière organique (paillage, compost) et documenter dans l'onglet Sol/Eau.",
    ],
    linkedSymptoms: ["retard_croissance"],
  },
];

const CROP_FILTERS: Array<{ key: CropCategory; label: string }> = [
  { key: "all", label: "Tout voir (12)" },
  { key: "mais", label: "Maïs (3)" },
  { key: "arachide", label: "Arachide (3)" },
  { key: "tomate", label: "Tomate (2)" },
  { key: "sorgho_mil", label: "Sorgho / Mil (2)" },
  { key: "sol", label: "Sols (2)" },
];

const COMPARE_GROUPS: Array<{ crop: Exclude<CropCategory, "all">; heading: string; subtitle: string }> = [
  { crop: "mais", heading: "1. Maïs — Comparatif Sain vs Ravageurs / Jaunissement", subtitle: "Comparer le cornet et le feuillage avant toute action." },
  { crop: "arachide", heading: "2. Arachide — Comparatif Saine vs Taches Brunes / Rosette", subtitle: "Repérer tôt les taches foliaires à halo jaune et l'enroulement." },
  { crop: "tomate", heading: "3. Tomate — Comparatif Saine vs Taches / Flétrissement", subtitle: "Protéger les feuilles basses et éviter l'arrosage du feuillage le soir." },
  { crop: "sorgho_mil", heading: "4. Sorgho, Mil & Climat — Sain vs Stress Hydrique", subtitle: "Ne pas confondre un coup de sécheresse avec une maladie." },
  { crop: "sol", heading: "5. Santé des Sols — Sol Vivant vs Sol Dégradé / Croûte", subtitle: "Observer la structure, le paillage et l'infiltration de l'eau." },
];

/**
 * Atlas Visuel Organisé (Sain vs Malade / Ravageur / Stress / Sol) — 100 % hors-ligne.
 */
export const VisualAtlasView: React.FC<{
  lang: AppLang;
  onReportSymptoms?: (symptoms: string[], note: string) => void;
}> = ({ lang, onReportSymptoms }) => {
  const [cropFilter, setCropFilter] = useState<CropCategory>("all");
  const [healthFilter, setHealthFilter] = useState<HealthFilter>("all");
  const [viewMode, setViewMode] = useState<ViewMode>("compare");
  const [zoomCard, setZoomCard] = useState<AtlasCard | null>(null);

  const filteredCards = ATLAS_CARDS.filter((c) => {
    if (cropFilter !== "all" && c.crop !== cropFilter) return false;
    if (healthFilter !== "all" && c.status !== healthFilter) return false;
    return true;
  });

  const speakCard = (c: AtlasCard) => {
    const txt = `${c.title}. ${c.statusLabel}. Signes visuels : ${c.visualSigns.join(" ")}. À ne pas confondre avec : ${c.doNotConfuseWith}. Prévention : ${c.preventiveActions.join(" ")}.`;
    speakText(txt, lang);
  };

  const renderCard = (c: AtlasCard) => {
    const isHealthy = c.status === "sain";
    return (
      <div
        key={c.id}
        className="card"
        style={{
          marginBottom: 0,
          borderTop: `4px solid ${isHealthy ? "#16a34a" : "#dc2626"}`,
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
        }}
      >
        <div>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6, flexWrap: "wrap", marginBottom: 8 }}>
            <span className="badge badge-info">{c.cropLabel}</span>
            <span className={`badge ${isHealthy ? "badge-online" : "badge-danger"}`}>{c.statusLabel}</span>
          </div>

          <div
            onClick={() => setZoomCard(c)}
            style={{ cursor: "zoom-in", borderRadius: 10, overflow: "hidden", border: "1px solid #cbd5e1", marginBottom: 10 }}
            title="Cliquer pour agrandir l'image"
          >
            <img src={assetUrl(c.image)} alt={c.title} style={{ width: "100%", display: "block" }} loading="lazy" />
          </div>

          <h4 style={{ margin: "0 0 8px", color: isHealthy ? "#14532d" : "#991b1b" }}>{c.title}</h4>

          <div style={{ fontSize: "0.88rem" }}>
            <strong>Signes visuels à observer :</strong>
            <ul style={{ margin: "4px 0 8px", paddingLeft: 18 }}>
              {c.visualSigns.map((s, i) => <li key={i}>{s}</li>)}
            </ul>
            <div className="muted" style={{ marginBottom: 8 }}>
              <strong>À ne pas confondre avec :</strong> {c.doNotConfuseWith}
            </div>
            <strong>Prévention & conduite prudente :</strong>
            <ul style={{ margin: "4px 0 8px", paddingLeft: 18 }}>
              {c.preventiveActions.map((p, i) => <li key={i}>{p}</li>)}
            </ul>
          </div>
        </div>

        <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 8 }}>
          <button type="button" className="btn btn-secondary" style={{ minHeight: 36, padding: "5px 10px", fontSize: "0.84rem" }} onClick={() => setZoomCard(c)}>
            Agrandir
          </button>
          {canSpeak() && (
            <button type="button" className="btn btn-secondary" style={{ minHeight: 36, padding: "5px 10px", fontSize: "0.84rem" }} onClick={() => speakCard(c)}>
              Écouter
            </button>
          )}
          {!isHealthy && onReportSymptoms && (
            <button
              type="button"
              className="btn btn-primary"
              style={{ minHeight: 36, padding: "5px 10px", fontSize: "0.84rem" }}
              onClick={() => onReportSymptoms(c.linkedSymptoms, `Ressemble visuellement à la planche : ${c.title}`)}
            >
              J'ai vu ça dans mon champ →
            </button>
          )}
        </div>
      </div>
    );
  };

  return (
    <div>
      <div className="banner banner-safety">
        <strong>Atlas Visuel Pédagogique (100 % Hors-Ligne) :</strong> ces 12 planches illustrées aident à comparer une <strong>plante ou un sol sain</strong> aux principaux <strong>signes d'alerte</strong>. Elles servent à mieux observer et préparer l'avis d'un agronome (ne remplacent jamais un diagnostic confirmé).
      </div>

      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8, alignItems: "center" }}>
          <h2 style={{ marginBottom: 0 }}>Atlas Visuel — Plantes Saines vs Malades, Ravageurs, Stress & Sols</h2>
          {canSpeak() && (
            <button type="button" className="btn btn-secondary" style={{ minHeight: 34, padding: "4px 10px" }} onClick={stopSpeaking}>
              Stop audio
            </button>
          )}
        </div>

        {/* Filtres bien organisés */}
        <div style={{ marginTop: 12 }}>
          <div className="muted" style={{ marginBottom: 4 }}><strong>1. Choisir une culture / catégorie :</strong></div>
          <div className="nav-tabs" style={{ marginTop: 0 }}>
            {CROP_FILTERS.map((f) => (
              <button
                key={f.key}
                type="button"
                className={`nav-btn ${cropFilter === f.key ? "active" : ""}`}
                onClick={() => setCropFilter(f.key)}
              >
                {f.label}
              </button>
            ))}
          </div>

          <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8, alignItems: "center" }}>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              <button type="button" className={`nav-btn ${healthFilter === "all" ? "active" : ""}`} onClick={() => setHealthFilter("all")}>
                Sains + Malades
              </button>
              <button type="button" className={`nav-btn ${healthFilter === "sain" ? "active" : ""}`} onClick={() => setHealthFilter("sain")}>
                Sains / Bons ✓ ({ATLAS_CARDS.filter((x) => x.status === "sain").length})
              </button>
              <button type="button" className={`nav-btn ${healthFilter === "malade" ? "active" : ""}`} onClick={() => setHealthFilter("malade")}>
                Malades / Alertes ⚠️ ({ATLAS_CARDS.filter((x) => x.status === "malade").length})
              </button>
            </div>

            <div style={{ display: "flex", gap: 6 }}>
              <button type="button" className={`btn ${viewMode === "compare" ? "btn-accent" : "btn-secondary"}`} style={{ minHeight: 36, padding: "5px 10px" }} onClick={() => setViewMode("compare")}>
                Vue Comparative (Sain ↔ Malade)
              </button>
              <button type="button" className={`btn ${viewMode === "grid" ? "btn-accent" : "btn-secondary"}`} style={{ minHeight: 36, padding: "5px 10px" }} onClick={() => setViewMode("grid")}>
                Grille simple
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* MODE COMPARATIF CÔTE-À-CÔTE PAR CULTURE */}
      {viewMode === "compare" ? (
        COMPARE_GROUPS.filter((g) => cropFilter === "all" || g.crop === cropFilter).map((group) => {
          const groupCards = filteredCards.filter((c) => c.crop === group.crop);
          if (groupCards.length === 0) return null;
          return (
            <div key={group.crop} className="card" style={{ background: "#f8fafc" }}>
              <h3 style={{ marginBottom: 2 }}>{group.heading}</h3>
              <p className="muted" style={{ marginTop: 0 }}>{group.subtitle}</p>
              <div className="grid-2">
                {groupCards.map(renderCard)}
              </div>
            </div>
          );
        })
      ) : (
        <div className="grid-2">
          {filteredCards.map(renderCard)}
        </div>
      )}

      {/* MODALE ZOOM PLEIN ÉCRAN */}
      {zoomCard && (
        <div
          onClick={() => setZoomCard(null)}
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(15,23,42,0.86)",
            zIndex: 100,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            padding: 16,
          }}
        >
          <div
            onClick={(e) => e.stopPropagation()}
            style={{ background: "#fff", borderRadius: 14, maxWidth: 780, width: "100%", padding: 16, maxHeight: "92vh", overflowY: "auto" }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 10 }}>
              <strong style={{ fontSize: "1.05rem" }}>{zoomCard.title}</strong>
              <button type="button" className="btn btn-secondary" style={{ minHeight: 34, padding: "4px 12px" }} onClick={() => setZoomCard(null)}>
                Fermer ✕
              </button>
            </div>
            <img src={assetUrl(zoomCard.image)} alt={zoomCard.title} style={{ width: "100%", borderRadius: 10, border: "1px solid #cbd5e1" }} />
            <p className="muted" style={{ marginTop: 8 }}>
              <strong>Signes :</strong> {zoomCard.visualSigns.join(" • ")}
            </p>
          </div>
        </div>
      )}
    </div>
  );
};


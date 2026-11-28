import React, { useEffect, useState } from "react";
import { AppLang } from "../i18n/translations";
import { apiRequest, assetUrl } from "../lib/api";
import { GeoPoint, InteractiveFarmMap } from "./InteractiveFarmMap";

interface PreventionGuide {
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
}

function computePolygonAreaM2(pts: GeoPoint[]): number {
  if (pts.length < 3) return 0;
  const R = 6378137;
  let total = 0;
  for (let i = 0; i < pts.length; i++) {
    const p1 = pts[i];
    const p2 = pts[(i + 1) % pts.length];
    const lon1 = (p1.lon * Math.PI) / 180;
    const lat1 = (p1.lat * Math.PI) / 180;
    const lon2 = (p2.lon * Math.PI) / 180;
    const lat2 = (p2.lat * Math.PI) / 180;
    total += (lon2 - lon1) * (2 + Math.sin(lat1) + Math.sin(lat2));
  }
  return Math.abs((total * R * R) / 2);
}

const TAGLINES_FR = [
  "Observer vos plantes. Protéger vos récoltes.",
  "Cartographie, santé des cultures, météo et sols — réunis.",
  "Conçu pour le Tchad, accessible au champ même sans connexion.",
];

const TAGLINES_AR = [
  "راقب نباتاتك. احمِ محاصيلك.",
  "الخرائط وصحة النباتات والطقس والتربة في مكان واحد.",
  "مصمم لتشاد ويعمل في الحقل حتى دون اتصال بالإنترنت.",
];

const HERO_GALLERY: Array<{
  key: string;
  name: string;
  sub: string;
  img: string;
  target: "atlas" | "observations" | "map_visits" | "weather";
}> = [
  {
    key: "champ",
    name: "Maïs & Arachide",
    sub: "Cultures saines",
    img: assetUrl("hero/champ_mais_arachide.jpg"),
    target: "atlas",
  },
  {
    key: "scan",
    name: "Scan Mobile",
    sub: "Feuille & santé",
    img: assetUrl("hero/scan_feuille_mobile.jpg"),
    target: "observations",
  },
  {
    key: "discussion",
    name: "Conseil Terrain",
    sub: "Échange agronome",
    img: assetUrl("hero/discussion_terrain.svg"),
    target: "observations",
  },
  {
    key: "coop",
    name: "Coopérative & Carte",
    sub: "Suivi collectif",
    img: assetUrl("hero/cooperative_champ.svg"),
    target: "map_visits",
  },
];

/**
 * Page d'accueil Chic & Verte ("Welcome to AGROS IA") :
 * Accueil lumineux en vert agricole avec vraies photographies de cultures, scan mobile et scènes d'échange terrain animées.
 */
export const LandingHomeView: React.FC<{
  lang: AppLang;
  onOpenAuth: (mode: "login" | "register") => void;
  onNavigate: (tab: "atlas" | "weather" | "map_visits" | "rain_prev" | "observations" | "farms" | "soil_water") => void;
}> = ({ lang, onOpenAuth, onNavigate }) => {
  const [taglineIdx, setTaglineIdx] = useState(0);

  const taglines = lang === "ar" ? TAGLINES_AR : TAGLINES_FR;

  useEffect(() => {
    const t = window.setInterval(() => {
      setTaglineIdx((prev) => (prev + 1) % taglines.length);
    }, 3800);
    return () => window.clearInterval(t);
  }, [taglines.length]);

  return (
    <section className="chic-home anim-enter">
      <div className="chic-glow" />
      <div className="chic-glow-2" />

      {/* En-tête éditorial vert lumineux */}
      <div style={{ position: "relative", zIndex: 2, maxWidth: 680 }}>
        <div className="chic-kicker">
          <span className="hero-dot" />
          <span>AGROS IA • AGRICULTURE INTELLIGENTE • TCHAD</span>
        </div>

        <h2 className="chic-headline">
          Welcome to <span>AGROS IA</span>
        </h2>

        <p key={taglineIdx} className="chic-tagline">
          {taglines[taglineIdx]}
        </p>

        <div className="chic-cta-row">
          <button type="button" className="btn btn-hero-light btn-pill" onClick={() => onNavigate("atlas")}>
            Découvrir les plantes
          </button>
          <button type="button" className="btn btn-hero-ghost btn-pill" onClick={() => onOpenAuth("login")}>
            Se connecter
          </button>
          <button type="button" className="btn btn-hero-ghost btn-pill" onClick={() => onOpenAuth("register")}>
            S'inscrire
          </button>
        </div>
      </div>

      {/* Galerie animée chic : Cultures, Scan mobile, Discussion agronome & Coopérative */}
      <div>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14, position: "relative", zIndex: 2 }}>
          <span style={{ fontSize: "0.84rem", letterSpacing: "0.08em", textTransform: "uppercase", color: "#166534", fontWeight: 700 }}>
            Au cœur des champs & du conseil agricole
          </span>
          <button type="button" className="chic-link-btn" style={{ fontSize: "0.88rem" }} onClick={() => onNavigate("atlas")}>
            Voir l'Atlas Sain / Malade →
          </button>
        </div>

        <div className="chic-plant-grid">
          {HERO_GALLERY.map((item) => (
            <div
              key={item.key}
              className="chic-plant-card"
              onClick={() => onNavigate(item.target)}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") onNavigate(item.target);
              }}
            >
              <div className="chic-plant-img-wrap">
                <img src={item.img} alt={item.name} className="chic-plant-img" />
              </div>
              <div className="chic-plant-caption">
                <span className="chic-plant-name">{item.name}</span>
                <span className="chic-plant-meta">{item.sub}</span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Pied minimaliste discret pour explorer les autres espaces */}
      <div className="chic-footer-bar">
        <div className="chic-quick-links">
          <button type="button" className="chic-link-btn" onClick={() => onNavigate("atlas")}>Atlas Visuel</button>
          <button type="button" className="chic-link-btn" onClick={() => onNavigate("map_visits")}>Cartographie</button>
          <button type="button" className="chic-link-btn" onClick={() => onNavigate("weather")}>Météo Agricole</button>
          <button type="button" className="chic-link-btn" onClick={() => onNavigate("rain_prev")}>Prévention</button>
          <button type="button" className="chic-link-btn" onClick={() => onNavigate("observations")}>Scanner & Conseil</button>
        </div>
        <span style={{ fontSize: "0.84rem", color: "#29593d", fontWeight: 600 }}>
          Hors-ligne • Français & عربي
        </span>
      </div>
    </section>
  );
};

/**
 * Carte découverte publique (sans connexion) : permet d'explorer Satellite/OSM et de mesurer une surface en hectares.
 */
export const PublicMapSandboxView: React.FC<{
  isOnline: boolean;
  onOpenAuth: (mode: "login" | "register") => void;
}> = ({ isOnline, onOpenAuth }) => {
  const [points, setPoints] = useState<GeoPoint[]>([]);
  const [drawing, setDrawing] = useState(true);
  const areaM2 = computePolygonAreaM2(points);
  const areaHa = Math.round((areaM2 / 10000) * 1000) / 1000;

  return (
    <div className="card">
      <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8, alignItems: "center", marginBottom: 8 }}>
        <h2 style={{ marginBottom: 0 }}>Carte Satellite / OSM & Calculateur de Surface</h2>
        <button type="button" className="btn btn-primary" onClick={() => onOpenAuth("login")}>
          Se connecter pour sauvegarder
        </button>
      </div>
      <p className="muted">
        Cliquez directement sur la carte pour tracer les sommets d'un champ et mesurer sa surface exacte en hectares et m².
      </p>
      <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 8 }}>
        <button type="button" className="btn btn-secondary" disabled={points.length === 0} onClick={() => setPoints((p) => p.slice(0, -1))}>
          Annuler dernier point
        </button>
        <button type="button" className="btn btn-secondary" disabled={points.length === 0} onClick={() => setPoints([])}>
          Effacer le tracé
        </button>
      </div>
      <InteractiveFarmMap
        isOnline={isOnline}
        plots={[]}
        selectedPlotId=""
        polygonPoints={points}
        drawingEnabled={drawing}
        onToggleDrawing={() => setDrawing((d) => !d)}
        onAddPoint={(pt) => setPoints((prev) => [...prev, pt])}
        onSelectPlot={() => {}}
        areaHa={areaHa}
        areaM2={areaM2}
      />
    </div>
  );
};

/**
 * Guides de prévention publics (Maïs, Arachide, Sorgho, Mil, Tomate) consultables sans connexion.
 */
export const PublicPreventionGuidesView: React.FC<{
  isOnline: boolean;
  onOpenAuth: (mode: "login" | "register") => void;
}> = ({ isOnline, onOpenAuth }) => {
  const [crop, setCrop] = useState("mais");
  const [guides, setGuides] = useState<PreventionGuide[]>([]);
  const [loadErr, setLoadErr] = useState<string | null>(null);

  useEffect(() => {
    if (!isOnline) return;
    setLoadErr(null);
    apiRequest<{ items: PreventionGuide[] }>(`/public/prevention/guides?crop=${encodeURIComponent(crop)}`)
      .then((r) => setGuides(r.items))
      .catch((e) => {
        setGuides([]);
        setLoadErr(e instanceof Error ? e.message : "Guides en ligne indisponibles sans serveur API.");
      });
  }, [crop, isOnline]);

  const active = guides[0];

  return (
    <div className="card">
      <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8, alignItems: "center" }}>
        <h2 style={{ marginBottom: 0 }}>Guides de Prévention Cultures — Tchad</h2>
        <button type="button" className="btn btn-primary" onClick={() => onOpenAuth("register")}>
          Créer un compte pour la pluviométrie
        </button>
      </div>
      <div className="nav-tabs" style={{ marginTop: 10 }}>
        {[
          { k: "mais", lbl: "Maïs" },
          { k: "arachide", lbl: "Arachide" },
          { k: "sorgho", lbl: "Sorgho" },
          { k: "mil", lbl: "Mil" },
          { k: "tomate", lbl: "Tomate" },
        ].map((c) => (
          <button key={c.k} type="button" className={`nav-btn ${crop === c.k ? "active" : ""}`} onClick={() => setCrop(c.k)}>
            {c.lbl}
          </button>
        ))}
      </div>
      {active ? (
        <div>
          <div className="banner banner-safety">
            <strong>{active.crop_name} — {active.zones_tchad}</strong>
            <div>{active.disclaimer}</div>
          </div>
          {active.common_risks_to_watch.map((r, i) => (
            <div key={i} className="card" style={{ background: "var(--surface-alt)" }}>
              <strong>{r.title}</strong> <span className="badge badge-info">{r.category}</span>
              <p style={{ margin: "6px 0" }}><strong>Signes visuels :</strong> {r.visual_signs}</p>
              <ul style={{ margin: "4px 0", paddingLeft: 18 }}>
                {r.preventive_practices.map((p, idx) => <li key={idx}>{p}</li>)}
              </ul>
            </div>
          ))}
        </div>
      ) : loadErr ? (
        <div className="banner banner-warn">
          <strong>Mode découverte statique :</strong> {loadErr} Consultez l'<strong>Atlas Visuel</strong> (100 % hors-ligne) pour les 12 fiches illustrées Maïs, Arachide, Tomate, Sorgho/Mil et Sols.
        </div>
      ) : (
        <p className="muted">Chargement du guide préventif...</p>
      )}
    </div>
  );
};

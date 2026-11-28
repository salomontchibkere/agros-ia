import React, { useEffect, useState } from "react";
import { apiRequest } from "../lib/api";
import { computePolygonPerimeterM, GeoPoint, InteractiveFarmMap } from "./InteractiveFarmMap";

interface MapPlot {
  plot_id: string;
  plot_name: string;
  farm_name: string;
  region: string;
  area_value: string;
  area_unit: string;
  location_mode: string;
  approx_lat: number | null;
  approx_lon: number | null;
  boundary_geojson?: { points?: GeoPoint[]; area_m2?: number } | null;
  version: number;
}

interface VisitItem {
  id: string;
  farm_id: string;
  scheduled_date: string;
  visit_mode: string;
  purpose: string;
  status: string;
  report_notes?: string | null;
}

interface FarmRef {
  id: string;
  name: string;
}

function projectChad(lat: number, lon: number): { x: number; y: number } {
  const x = ((lon - 13) / (24.5 - 13)) * 280 + 20;
  const y = ((24 - lat) / (24 - 7)) * 320 + 20;
  return { x: Math.max(15, Math.min(305, x)), y: Math.max(15, Math.min(345, y)) };
}

/** Formule géodésique sphérique exacte de superficie d'un polygone GPS (en m²). */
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

const CHAD_CITIES = [
  { name: "N'Djamena", lat: 12.13, lon: 15.05 },
  { name: "Moundou", lat: 8.57, lon: 16.08 },
  { name: "Sarh", lat: 9.14, lon: 18.39 },
  { name: "Doba", lat: 8.65, lon: 16.85 },
  { name: "Abéché", lat: 13.83, lon: 20.83 },
  { name: "Bol (Lac)", lat: 13.46, lon: 14.71 },
];

/**
 * Module Cartographie Satellite / OSM / Hors-ligne + Audit de Superficie par Polygone + Visites Terrain (v4.0).
 */
export const MapVisitsView: React.FC<{ token: string; isOnline: boolean }> = ({ token, isOnline }) => {
  const [mapPlots, setMapPlots] = useState<MapPlot[]>([]);
  const [selectedPlotId, setSelectedPlotId] = useState("");
  const [polyPoints, setPolyPoints] = useState<GeoPoint[]>([]);
  const [drawingEnabled, setDrawingEnabled] = useState(true);
  const [newLat, setNewLat] = useState("12.1350");
  const [newLon, setNewLon] = useState("15.0560");
  const [privacyNotice, setPrivacyNotice] = useState("");
  const [exactVisible, setExactVisible] = useState(true);

  const [visits, setVisits] = useState<VisitItem[]>([]);
  const [farms, setFarms] = useState<FarmRef[]>([]);
  const [farmId, setFarmId] = useState("");
  const [scheduledDate, setScheduledDate] = useState(new Date().toISOString().slice(0, 10));
  const [visitMode, setVisitMode] = useState<"presentiel" | "distance">("presentiel");
  const [purpose, setPurpose] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    if (!isOnline) return;
    try {
      const [m, v, f] = await Promise.all([
        apiRequest<{ privacy_notice: string; exact_coordinates_visible?: boolean; items: MapPlot[] }>("/map/plots", {}, token),
        apiRequest<VisitItem[]>("/visits", {}, token),
        apiRequest<FarmRef[]>("/farms", {}, token),
      ]);
      setPrivacyNotice(m.privacy_notice);
      setExactVisible(m.exact_coordinates_visible !== false);
      setMapPlots(m.items);
      if (m.items.length > 0 && !selectedPlotId) {
        setSelectedPlotId(m.items[0].plot_id);
        setPolyPoints(m.items[0].boundary_geojson?.points || []);
      }
      setVisits(v);
      setFarms(f);
      if (f.length > 0 && !farmId) setFarmId(f[0].id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur chargement carte/visites.");
    }
  };

  useEffect(() => {
    void load();
  }, [isOnline]);

  const selectedPlot = mapPlots.find((p) => p.plot_id === selectedPlotId);
  const computedM2 = computePolygonAreaM2(polyPoints);
  const computedHa = Math.round((computedM2 / 10000) * 1000) / 1000;
  const perimeterM = computePolygonPerimeterM(polyPoints);

  const handleSelectPlot = (pid: string) => {
    setSelectedPlotId(pid);
    const found = mapPlots.find((p) => p.plot_id === pid);
    setPolyPoints(found?.boundary_geojson?.points || []);
  };

  const handleCaptureGpsPoint = () => {
    setError(null);
    if (!navigator.geolocation) {
      setError("Géolocalisation indisponible sur ce navigateur. Cliquez sur la carte ou saisissez un point.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const pt = {
          lat: Math.round(pos.coords.latitude * 100000) / 100000,
          lon: Math.round(pos.coords.longitude * 100000) / 100000,
        };
        setPolyPoints((prev) => [...prev, pt]);
        setFeedback(`Sommet GPS capturé (${pt.lat}, ${pt.lon}) — précision ~${Math.round(pos.coords.accuracy)} m.`);
      },
      () => setError("Impossible d'obtenir le signal GPS (autorisez la localisation ou cliquez sur la carte)."),
      { enableHighAccuracy: true, timeout: 10000 }
    );
  };

  const handleAddManualPoint = () => {
    const lat = Number(newLat);
    const lon = Number(newLon);
    if (Number.isNaN(lat) || Number.isNaN(lon)) return;
    setPolyPoints((prev) => [...prev, { lat, lon }]);
  };

  const handleSavePolygon = async () => {
    if (!selectedPlot || polyPoints.length < 3) {
      setError("Tracez au moins 3 sommets sur la carte ou au GPS pour calculer la superficie.");
      return;
    }
    setError(null);
    setFeedback(null);
    try {
      const res = await apiRequest<{ area_ha: number; area_m2: number; version: number }>(
        `/plots/${selectedPlot.plot_id}/polygon-audit`,
        {
          method: "PUT",
          body: JSON.stringify({
            base_version: selectedPlot.version,
            points: polyPoints,
            reason: "Audit contour polygone sur carte interactive",
          }),
        },
        token
      );
      setFeedback(`Superficie auditée et sauvegardée : ${res.area_ha} ha (${Math.round(res.area_m2)} m²).`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur sauvegarde polygone (vérifiez le consentement GPS dans Profil).");
    }
  };

  const handleCreateVisit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!farmId) return;
    setError(null);
    setFeedback(null);
    try {
      await apiRequest(
        "/visits",
        { method: "POST", body: JSON.stringify({ farm_id: farmId, scheduled_date: scheduledDate, visit_mode: visitMode, purpose }) },
        token
      );
      setPurpose("");
      setFeedback(`Visite (${visitMode}) planifiée.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur planification visite.");
    }
  };

  const handleMarkDone = async (id: string) => {
    const notes = window.prompt("Compte-rendu court de la visite (facultatif) :") || "";
    try {
      await apiRequest(`/visits/${id}`, { method: "PATCH", body: JSON.stringify({ status: "completed", report_notes: notes }) }, token);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur mise à jour visite.");
    }
  };

  return (
    <div>
      {feedback && <div className="banner banner-ok">{feedback}</div>}
      {error && <div className="banner banner-error">{error}</div>}

      {/* SECTION 1 : CARTOGRAPHIE SATELLITE / OSM INTERACTIVE & AREA AUDIT */}
      <div className="card">
        <h2>Cartographie Interactive Satellite / OSM & Audit de Surface (Area Audit)</h2>
        <p className="muted">
          {privacyNotice || "Carte strictement privée par rôle RBAC."} Cliquez directement sur la vue Satellite/OSM pour délimiter votre parcelle ou marchez autour du champ avec le GPS (consentement GPS requis dans Profil).
        </p>

        {!exactVisible && (
          <div className="banner banner-safety">
            Mode confidentialité coopérative actif : les coordonnées GPS précises et contours de parcelles individuelles sont masqués (région uniquement).
          </div>
        )}

        <div className="grid-2" style={{ alignItems: "end", marginBottom: 10 }}>
          <div className="field">
            <label>Parcelle sélectionnée</label>
            <select value={selectedPlotId} onChange={(e) => handleSelectPlot(e.target.value)}>
              <option value="">-- Choisir une parcelle --</option>
              {mapPlots.map((p) => (
                <option key={p.plot_id} value={p.plot_id}>
                  {p.plot_name} — {p.farm_name} ({p.area_value} {p.area_unit})
                </option>
              ))}
            </select>
          </div>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 10 }}>
            <button type="button" className="btn btn-primary" onClick={handleCaptureGpsPoint}>
              + Coin GPS actuel
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              disabled={polyPoints.length === 0}
              onClick={() => setPolyPoints((prev) => prev.slice(0, -1))}
            >
              Annuler dernier point
            </button>
            <button type="button" className="btn btn-secondary" disabled={polyPoints.length === 0} onClick={() => setPolyPoints([])}>
              Effacer tracé
            </button>
          </div>
        </div>

        <InteractiveFarmMap
          isOnline={isOnline}
          plots={mapPlots}
          selectedPlotId={selectedPlotId}
          polygonPoints={polyPoints}
          drawingEnabled={drawingEnabled}
          onToggleDrawing={() => setDrawingEnabled((prev) => !prev)}
          onAddPoint={(pt) => setPolyPoints((prev) => [...prev, pt])}
          onSelectPlot={handleSelectPlot}
          areaHa={computedHa}
          areaM2={computedM2}
        />

        <div className="kpi-grid" style={{ marginTop: 12 }}>
          <div className="kpi-box">
            <div className="muted">Superficie géodésique</div>
            <div className="kpi-val">{computedHa} ha</div>
          </div>
          <div className="kpi-box">
            <div className="muted">Surface (m²)</div>
            <div className="kpi-val">{Math.round(computedM2)} m²</div>
          </div>
          <div className="kpi-box">
            <div className="muted">Périmètre estimé</div>
            <div className="kpi-val">{perimeterM} m</div>
          </div>
          <div className="kpi-box">
            <div className="muted">Sommets tracés</div>
            <div className="kpi-val">{polyPoints.length}</div>
          </div>
        </div>

        <div className="grid-2" style={{ marginTop: 12, alignItems: "end" }}>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr auto", gap: 6, alignItems: "end" }}>
            <div className="field">
              <label>Latitude manuelle</label>
              <input type="text" value={newLat} onChange={(e) => setNewLat(e.target.value)} />
            </div>
            <div className="field">
              <label>Longitude manuelle</label>
              <input type="text" value={newLon} onChange={(e) => setNewLon(e.target.value)} />
            </div>
            <div className="field">
              <button type="button" className="btn btn-secondary" onClick={handleAddManualPoint}>+ Point</button>
            </div>
          </div>

          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", justifyContent: "flex-end", marginBottom: 10 }}>
            <button
              type="button"
              className="btn btn-accent"
              disabled={!isOnline || polyPoints.length < 3 || !selectedPlot}
              onClick={() => void handleSavePolygon()}
            >
              Sauvegarder la superficie auditée ({polyPoints.length} sommets)
            </button>
          </div>
        </div>
      </div>

      {/* SECTION 2 : ZONES AGROÉCOLOGIQUES DU TCHAD (HORS-LIGNE) & VISITES TERRAIN */}
      <div className="grid-2">
        <div className="card">
          <h3>Vue Globale — Zones Agroécologiques du Tchad</h3>
          <p className="muted">Fonctionne 100 % hors ligne pour situer vos parcelles selon le gradient pluviométrique tchadien.</p>
          <svg viewBox="0 0 320 360" style={{ width: "100%", maxWidth: 340, border: "1px solid #cbd5e1", borderRadius: 10, background: "#f8fafc" }}>
            <rect x="0" y="0" width="320" height="145" fill="#fef3c7" opacity="0.6" />
            <text x="8" y="18" fontSize="10" fill="#92400e">Zone saharienne (&lt;200 mm/an)</text>
            <rect x="0" y="145" width="320" height="125" fill="#dcfce7" opacity="0.7" />
            <text x="8" y="162" fontSize="10" fill="#166534">Zone sahélienne (200–700 mm/an)</text>
            <rect x="0" y="270" width="320" height="90" fill="#bbf7d0" opacity="0.85" />
            <text x="8" y="286" fontSize="10" fill="#14532d">Zone soudanienne (&gt;700 mm/an)</text>

            {CHAD_CITIES.map((c) => {
              const pt = projectChad(c.lat, c.lon);
              return (
                <g key={c.name}>
                  <circle cx={pt.x} cy={pt.y} r="3.5" fill="#334155" />
                  <text x={pt.x + 6} y={pt.y + 3} fontSize="9.5" fill="#0f172a">{c.name}</text>
                </g>
              );
            })}
            {mapPlots.filter((p) => p.approx_lat !== null && p.approx_lon !== null).map((p) => {
              const pt = projectChad(p.approx_lat as number, p.approx_lon as number);
              return (
                <g key={p.plot_id}>
                  <circle cx={pt.x} cy={pt.y} r="6.5" fill="#b91c1c" stroke="#fff" strokeWidth="1.5" />
                  <title>{`${p.plot_name} (${p.area_value} ${p.area_unit})`}</title>
                </g>
              );
            })}
          </svg>
        </div>

        <div className="card">
          <h3>Visites Terrain & Suivi à Distance</h3>
          <form onSubmit={handleCreateVisit}>
            <div className="field">
              <label>Exploitation</label>
              <select value={farmId} onChange={(e) => setFarmId(e.target.value)} required>
                <option value="">-- Choisir --</option>
                {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
              </select>
            </div>
            <div className="grid-2">
              <div className="field">
                <label>Date prévue</label>
                <input type="date" required value={scheduledDate} onChange={(e) => setScheduledDate(e.target.value)} />
              </div>
              <div className="field">
                <label>Mode</label>
                <select value={visitMode} onChange={(e) => setVisitMode(e.target.value as "presentiel" | "distance")}>
                  <option value="presentiel">En présentiel (au champ)</option>
                  <option value="distance">À distance (réseau)</option>
                </select>
              </div>
            </div>
            <div className="field">
              <label>Objet</label>
              <input type="text" required value={purpose} onChange={(e) => setPurpose(e.target.value)} placeholder="Suivi maïs/arachide, contrôle symptômes..." />
            </div>
            <button className="btn btn-primary" type="submit" disabled={!isOnline}>Planifier la visite</button>
          </form>

          <div style={{ marginTop: 12 }}>
            {visits.map((v) => (
              <div key={v.id} className="card" style={{ marginBottom: 8 }}>
                <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 6 }}>
                  <strong>{v.scheduled_date} — {v.visit_mode === "presentiel" ? "Présentiel" : "À distance"}</strong>
                  <span className={`badge ${v.status === "completed" ? "badge-online" : "badge-warn"}`}>{v.status}</span>
                </div>
                <p style={{ margin: "4px 0" }}>{v.purpose}</p>
                {v.report_notes && <div className="muted">Compte-rendu : {v.report_notes}</div>}
                {v.status === "planned" && (
                  <button type="button" className="btn btn-secondary" style={{ marginTop: 6 }} onClick={() => void handleMarkDone(v.id)}>
                    Marquer réalisée
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

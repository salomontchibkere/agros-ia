import React, { useEffect, useState } from "react";
import { apiRequest } from "../lib/api";
import { enqueueOperation, generateUuid, readLocalCache, saveLocalCache } from "../lib/offlineDb";

interface PlotRef {
  id: string;
  name: string;
  area_value: string;
  area_unit: string;
}

interface SoilItem {
  id: string;
  measured_at: string;
  source_type: string;
  method_note: string;
  depth_cm?: number | null;
  ph_value?: string | null;
  texture?: string | null;
  organic_matter_pct?: string | null;
  nutrients_json?: { N?: number; P?: number; K?: number } | null;
  notes?: string | null;
}

interface IrrigationItem {
  id: string;
  logged_at: string;
  water_source: string;
  method: string;
  duration_minutes?: number | null;
  soil_moisture_obs?: string | null;
  notes?: string | null;
}

/** Jauge circulaire SVG sobre (affichant uniquement une valeur réellement mesurée — zéro invention). */
const CircularGauge: React.FC<{
  label: string;
  value: number | null;
  max: number;
  unit: string;
  color: string;
}> = ({ label, value, max, unit, color }) => {
  const r = 34;
  const circ = 2 * Math.PI * r;
  const ratio = value !== null ? Math.max(0, Math.min(1, value / max)) : 0;
  return (
    <div className="kpi-box" style={{ display: "flex", flexDirection: "column", alignItems: "center", textAlign: "center" }}>
      <svg width="88" height="88" viewBox="0 0 88 88">
        <circle cx="44" cy="44" r={r} fill="none" stroke="#e2e8f0" strokeWidth="8" />
        {value !== null && (
          <circle
            cx="44"
            cy="44"
            r={r}
            fill="none"
            stroke={color}
            strokeWidth="8"
            strokeLinecap="round"
            strokeDasharray={`${ratio * circ} ${circ}`}
            transform="rotate(-90 44 44)"
          />
        )}
        <text x="44" y="47" textAnchor="middle" fontSize="14" fontWeight="800" fill="#0f172a">
          {value !== null ? `${value}` : "—"}
        </text>
        <text x="44" y="61" textAnchor="middle" fontSize="9.5" fill="#64748b">
          {value !== null ? unit : "non mesuré"}
        </text>
      </svg>
      <strong style={{ fontSize: "0.86rem", marginTop: 4 }}>{label}</strong>
    </div>
  );
};

/** Conseils agroécologiques prudents et non chimiques dérivés des seules mesures réelles. */
function buildAgroecoAdvice(soil?: SoilItem): string[] {
  if (!soil) return [];
  const tips: string[] = [];
  const ph = soil.ph_value ? Number(soil.ph_value) : null;
  const mo = soil.organic_matter_pct ? Number(soil.organic_matter_pct) : null;
  const tex = (soil.texture || "").toLowerCase();

  if (ph !== null && ph < 5.5) {
    tips.push(`pH acide mesuré (${ph}) : privilégier la matière organique bien décomposée et consulter un agronome avant tout amendement calcique.`);
  } else if (ph !== null && ph > 8.0) {
    tips.push(`pH alcalin mesuré (${ph}) : surveiller le drainage, l'accumulation de sels et demander conseil à un agronome local.`);
  } else if (ph !== null) {
    tips.push(`pH mesuré (${ph}) dans une plage globalement favorable aux cultures vivrières (maïs, arachide, sorgho).`);
  }

  if (mo !== null && mo < 1.5) {
    tips.push(`Matière organique faible (${mo} %) : renforcer le compostage, le fumier mûr, le paillage et les résidus de récolte.`);
  }
  if (tex.includes("sabl")) {
    tips.push("Texture sableuse : faible rétention d'eau — fractionner les arrosages, pailler le sol et envisager les cuvettes zaï / demi-lunes.");
  } else if (tex.includes("argil")) {
    tips.push("Texture argileuse : surveiller le ressuyage après fortes pluies et éviter de travailler le sol lorsqu'il est détrempé.");
  }
  tips.push("Rotation recommandée (non chimique) : alterner Maïs / Sorgho avec l'Arachide ou le Niébé pour favoriser la fixation naturelle d'azote.");
  return tips;
}

/**
 * Module Sols, Eau & Irrigation v4.0 (Jauges N-P-K / pH, Test Terrain Tactile inspiré LandPKS, Historique graphique SVG & Conseils agroécologiques).
 */
export const SoilWaterView: React.FC<{ token: string; isOnline: boolean }> = ({ token, isOnline }) => {
  const [plots, setPlots] = useState<PlotRef[]>([]);
  const [plotId, setPlotId] = useState("");
  const [soils, setSoils] = useState<SoilItem[]>([]);
  const [irrigations, setIrrigations] = useState<IrrigationItem[]>([]);

  const [measuredAt, setMeasuredAt] = useState(new Date().toISOString().slice(0, 10));
  const [sourceType, setSourceType] = useState("laboratoire");
  const [methodNote, setMethodNote] = useState("");
  const [depthCm, setDepthCm] = useState("20");
  const [phValue, setPhValue] = useState("");
  const [organicMatter, setOrganicMatter] = useState("");
  const [nVal, setNVal] = useState("");
  const [pVal, setPVal] = useState("");
  const [kVal, setKVal] = useState("");
  const [texture, setTexture] = useState("Sablo-limoneux");
  const [soilNotes, setSoilNotes] = useState("");

  // Assistant Test Terrain Tactile (style LandPKS — zéro faux chiffre chimique)
  const [ribbonTest, setRibbonTest] = useState<"sableux" | "sablo_limoneux" | "limoneux" | "argileux">("sablo_limoneux");
  const [drainageTest, setDrainageTest] = useState("Infiltration modérée (bon drainage)");
  const [surfaceTest, setSurfaceTest] = useState("Sol meuble sans croûte");

  const [loggedAt, setLoggedAt] = useState(new Date().toISOString().slice(0, 10));
  const [waterSource, setWaterSource] = useState("Forage");
  const [method, setMethod] = useState("gravitaire");
  const [durationMin, setDurationMin] = useState("45");
  const [moistureObs, setMoistureObs] = useState("Sol humide");
  const [irrNotes, setIrrNotes] = useState("");

  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadPlots = async () => {
      if (isOnline) {
        try {
          const res = await apiRequest<{ plots: PlotRef[] }>("/sync/pull", {}, token);
          setPlots(res.plots);
          await saveLocalCache("all_plots_ref", res.plots);
          if (res.plots.length > 0 && !plotId) setPlotId(res.plots[0].id);
        } catch {
          const c = await readLocalCache<PlotRef[]>("all_plots_ref");
          if (c) setPlots(c);
        }
      } else {
        const c = await readLocalCache<PlotRef[]>("all_plots_ref");
        if (c) {
          setPlots(c);
          if (c.length > 0 && !plotId) setPlotId(c[0].id);
        }
      }
    };
    void loadPlots();
  }, [isOnline, token]);

  const loadPlotData = async (pid: string) => {
    if (!pid || !isOnline) return;
    try {
      const [s, i] = await Promise.all([
        apiRequest<SoilItem[]>(`/plots/${pid}/soil-measurements`, {}, token),
        apiRequest<IrrigationItem[]>(`/plots/${pid}/irrigation-logs`, {}, token),
      ]);
      setSoils(s);
      setIrrigations(i);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Erreur chargement sol/eau.");
    }
  };

  useEffect(() => {
    void loadPlotData(plotId);
  }, [plotId, isOnline]);

  const applyFieldTactileTest = () => {
    const texMap: Record<string, string> = {
      sableux: "Sableux (grain grossier, ne forme pas de boule)",
      sablo_limoneux: "Sablo-limoneux (forme une boule fragile)",
      limoneux: "Limoneux (boudin court, toucher soyeux)",
      argileux: "Argileux (boudin long et collant)",
    };
    setSourceType("observation_declaree");
    setMethodNote("Protocole terrain tactile (test du boudin & infiltration, sans laboratoire)");
    setTexture(texMap[ribbonTest]);
    setSoilNotes(`Drainage : ${drainageTest}. État de surface : ${surfaceTest}.`);
    setFeedback("Formulaire sol pré-rempli avec votre test terrain tactile. Cliquez sur Enregistrer.");
  };

  const handleAddSoil = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!plotId) return;
    setError(null);
    setFeedback(null);
    const nutrients: Record<string, number> = {};
    if (nVal) nutrients.N = Number(nVal);
    if (pVal) nutrients.P = Number(pVal);
    if (kVal) nutrients.K = Number(kVal);

    const payload = {
      measured_at: measuredAt,
      source_type: sourceType,
      method_note: methodNote,
      depth_cm: depthCm ? Number(depthCm) : null,
      ph_value: phValue ? Number(phValue) : null,
      organic_matter_pct: organicMatter ? Number(organicMatter) : null,
      nutrients_json: Object.keys(nutrients).length > 0 ? nutrients : null,
      texture: texture || null,
      notes: soilNotes || null,
    };

    if (!isOnline) {
      await enqueueOperation({
        client_operation_id: generateUuid(),
        entity_type: "soil",
        action: "create",
        parent_id: plotId,
        payload,
        status: "pending",
        created_at: new Date().toISOString(),
      });
      setMethodNote("");
      setFeedback("Mesure sol enregistrée hors ligne (en attente de synchronisation).");
      return;
    }

    try {
      await apiRequest(`/plots/${plotId}/soil-measurements`, { method: "POST", body: JSON.stringify(payload) }, token);
      setMethodNote("");
      setPhValue("");
      setOrganicMatter("");
      setNVal("");
      setPVal("");
      setKVal("");
      setSoilNotes("");
      setFeedback("Analyse sol réelle enregistrée avec sa provenance.");
      await loadPlotData(plotId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur enregistrement sol.");
    }
  };

  const handleAddIrrigation = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!plotId) return;
    setError(null);
    setFeedback(null);
    const payload = {
      logged_at: loggedAt,
      water_source: waterSource,
      method,
      duration_minutes: durationMin ? Number(durationMin) : null,
      soil_moisture_obs: moistureObs || null,
      notes: irrNotes || null,
    };

    if (!isOnline) {
      await enqueueOperation({
        client_operation_id: generateUuid(),
        entity_type: "irrigation",
        action: "create",
        parent_id: plotId,
        payload,
        status: "pending",
        created_at: new Date().toISOString(),
      });
      setIrrNotes("");
      setFeedback("Tour d'irrigation enregistré hors ligne.");
      return;
    }

    try {
      await apiRequest(`/plots/${plotId}/irrigation-logs`, { method: "POST", body: JSON.stringify(payload) }, token);
      setIrrNotes("");
      setFeedback("Tour d'irrigation enregistré.");
      await loadPlotData(plotId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur enregistrement irrigation.");
    }
  };

  const latestSoil = soils[0];
  const agroecoTips = buildAgroecoAdvice(latestSoil);

  // Courbe d'évolution historique du pH sur les mesures réelles (ordre chronologique)
  const phSeries = [...soils].reverse().filter((s) => s.ph_value !== null && s.ph_value !== undefined);

  return (
    <div>
      <div className="banner banner-safety">
        <strong>Santé des Sols & Eau (Section 22) :</strong> les jauges pH, Matière Organique et N-P-K n'affichent que des valeurs réellement mesurées (laboratoire, capteur calibré ou kit). Pour le terrain sans labo, utilisez le protocole tactile guidé ci-dessous.
      </div>
      {feedback && <div className="banner banner-ok">{feedback}</div>}
      {error && <div className="banner banner-error">{error}</div>}

      <div className="card">
        <h2>Tableau de bord Santé des Sols (N-P-K / pH / Matière Organique)</h2>
        <div className="field">
          <label htmlFor="sw-plot">Parcelle concernée</label>
          <select id="sw-plot" value={plotId} onChange={(e) => setPlotId(e.target.value)}>
            <option value="">-- Choisir une parcelle --</option>
            {plots.map((p) => <option key={p.id} value={p.id}>{p.name} ({p.area_value} {p.area_unit})</option>)}
          </select>
        </div>

        {plotId && (
          <>
            <p className="muted">
              {latestSoil
                ? `Dernier prélèvement : ${latestSoil.measured_at} (${latestSoil.source_type} — ${latestSoil.method_note}) • Texture : ${latestSoil.texture || "non renseignée"}`
                : "Aucune analyse de sol enregistrée pour cette parcelle."}
            </p>
            <div className="kpi-grid">
              <CircularGauge label="pH Sol" value={latestSoil?.ph_value ? Number(latestSoil.ph_value) : null} max={14} unit="pH" color="#16a34a" />
              <CircularGauge label="Matière Organique" value={latestSoil?.organic_matter_pct ? Number(latestSoil.organic_matter_pct) : null} max={10} unit="%" color="#0f766e" />
              <CircularGauge label="Azote (N)" value={latestSoil?.nutrients_json?.N ?? null} max={100} unit="ppm" color="#0284c7" />
              <CircularGauge label="Phosphore (P)" value={latestSoil?.nutrients_json?.P ?? null} max={100} unit="ppm" color="#d97706" />
              <CircularGauge label="Potassium (K)" value={latestSoil?.nutrients_json?.K ?? null} max={250} unit="ppm" color="#7c3aed" />
            </div>

            {agroecoTips.length > 0 && (
              <div className="banner banner-ok" style={{ marginTop: 12 }}>
                <strong>Orientations agroécologiques prudentes (non chimiques) :</strong>
                <ul style={{ margin: "6px 0 0", paddingLeft: 18 }}>
                  {agroecoTips.map((tip, i) => <li key={i}>{tip}</li>)}
                </ul>
              </div>
            )}

            {phSeries.length >= 2 && (
              <div style={{ marginTop: 12 }}>
                <strong>Évolution historique du pH mesuré ({phSeries.length} relevés)</strong>
                <svg viewBox="0 0 460 120" style={{ width: "100%", maxWidth: 520, display: "block", marginTop: 6, background: "#f8fafc", border: "1px solid #cbd5e1", borderRadius: 10 }}>
                  <rect x="30" y="34" width="410" height="32" fill="#dcfce7" opacity="0.55" />
                  <text x="34" y="45" fontSize="9" fill="#166534">Zone neutre (pH 6–7,5)</text>
                  <polyline
                    fill="none"
                    stroke="#15803d"
                    strokeWidth="2.5"
                    points={phSeries
                      .map((s, idx) => {
                        const x = 40 + (idx / Math.max(1, phSeries.length - 1)) * 380;
                        const y = 100 - (Number(s.ph_value) / 14) * 85;
                        return `${x.toFixed(1)},${y.toFixed(1)}`;
                      })
                      .join(" ")}
                  />
                  {phSeries.map((s, idx) => {
                    const x = 40 + (idx / Math.max(1, phSeries.length - 1)) * 380;
                    const y = 100 - (Number(s.ph_value) / 14) * 85;
                    return (
                      <g key={s.id}>
                        <circle cx={x} cy={y} r="4.5" fill="#15803d" stroke="#fff" strokeWidth="1.5" />
                        <text x={x} y={y - 7} textAnchor="middle" fontSize="9.5" fill="#0f172a">{s.ph_value}</text>
                        <text x={x} y="114" textAnchor="middle" fontSize="8.5" fill="#475569">{s.measured_at.slice(5)}</text>
                      </g>
                    );
                  })}
                </svg>
              </div>
            )}
          </>
        )}
      </div>

      {/* TEST TERRAIN TACTILE SANS LABO (inspiré LandPKS) */}
      {plotId && (
        <div className="card">
          <h3>Test de Terrain Sans Laboratoire (Protocole Tactile inspiré LandPKS)</h3>
          <p className="muted">
            Prenez une poignée de terre humide à 15–20 cm de profondeur et roulez-la entre vos doigts pour documenter la texture et le drainage réels de la parcelle (sans inventer de chiffres chimiques N-P-K).
          </p>
          <div className="grid-2">
            <div className="field">
              <label>1. Test du boudin au toucher</label>
              <select value={ribbonTest} onChange={(e) => setRibbonTest(e.target.value as "sableux" | "sablo_limoneux" | "limoneux" | "argileux")}>
                <option value="sableux">Sableux (granuleux, ne tient pas en boule)</option>
                <option value="sablo_limoneux">Sablo-limoneux (forme une boule fragile)</option>
                <option value="limoneux">Limoneux (boudin court, doux/soyeux)</option>
                <option value="argileux">Argileux (boudin long, collant/plastique)</option>
              </select>
            </div>
            <div className="field">
              <label>2. Infiltration de l'eau & Surface</label>
              <div className="grid-2">
                <select value={drainageTest} onChange={(e) => setDrainageTest(e.target.value)}>
                  <option value="Infiltration très rapide (sol filtrant)">Infiltration rapide</option>
                  <option value="Infiltration modérée (bon drainage)">Infiltration modérée</option>
                  <option value="Stagnation d'eau après pluie">Eau stagnante</option>
                </select>
                <select value={surfaceTest} onChange={(e) => setSurfaceTest(e.target.value)}>
                  <option value="Sol meuble sans croûte">Sol meuble</option>
                  <option value="Croûte de battance / durcissement">Croûte en surface</option>
                  <option value="Signes de ruissellement / érosion">Signes d'érosion</option>
                </select>
              </div>
            </div>
          </div>
          <button type="button" className="btn btn-accent" onClick={applyFieldTactileTest}>
            Pré-remplir le formulaire Sol avec ce test terrain
          </button>
        </div>
      )}

      {plotId && (
        <div className="grid-2">
          <div className="card">
            <h3>Nouveau prélèvement / Analyse Sol</h3>
            <form onSubmit={handleAddSoil}>
              <div className="grid-2">
                <div className="field">
                  <label>Date</label>
                  <input type="date" required value={measuredAt} onChange={(e) => setMeasuredAt(e.target.value)} />
                </div>
                <div className="field">
                  <label>Source réelle</label>
                  <select value={sourceType} onChange={(e) => setSourceType(e.target.value)}>
                    <option value="laboratoire">Laboratoire</option>
                    <option value="capteur">Capteur calibré</option>
                    <option value="agent_qualifie">Agent qualifié / Kit</option>
                    <option value="observation_declaree">Observation terrain déclarée</option>
                  </select>
                </div>
              </div>
              <div className="field">
                <label>Méthode / Laboratoire *</label>
                <input type="text" required value={methodNote} onChange={(e) => setMethodNote(e.target.value)} placeholder="ex. Labo ITRAD / Kit pH-mètre eau / Test tactile" />
              </div>
              <div className="grid-2">
                <div className="field">
                  <label>pH (0–14)</label>
                  <input type="number" step="0.1" min="0" max="14" value={phValue} onChange={(e) => setPhValue(e.target.value)} />
                </div>
                <div className="field">
                  <label>Matière organique (%)</label>
                  <input type="number" step="0.1" min="0" max="100" value={organicMatter} onChange={(e) => setOrganicMatter(e.target.value)} />
                </div>
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 8 }}>
                <div className="field">
                  <label>Azote N</label>
                  <input type="number" step="1" min="0" value={nVal} onChange={(e) => setNVal(e.target.value)} placeholder="ppm" />
                </div>
                <div className="field">
                  <label>Phosphore P</label>
                  <input type="number" step="1" min="0" value={pVal} onChange={(e) => setPVal(e.target.value)} placeholder="ppm" />
                </div>
                <div className="field">
                  <label>Potassium K</label>
                  <input type="number" step="1" min="0" value={kVal} onChange={(e) => setKVal(e.target.value)} placeholder="ppm" />
                </div>
              </div>
              <div className="grid-2">
                <div className="field">
                  <label>Texture</label>
                  <input type="text" value={texture} onChange={(e) => setTexture(e.target.value)} />
                </div>
                <div className="field">
                  <label>Profondeur (cm)</label>
                  <input type="number" min="0" max="300" value={depthCm} onChange={(e) => setDepthCm(e.target.value)} />
                </div>
              </div>
              <div className="field">
                <label>Notes</label>
                <textarea rows={2} value={soilNotes} onChange={(e) => setSoilNotes(e.target.value)} />
              </div>
              <button className="btn btn-primary" type="submit">Enregistrer {isOnline ? "" : "(hors ligne)"}</button>
            </form>

            {soils.length > 0 && (
              <div style={{ marginTop: 14 }}>
                <strong>Historique des analyses ({soils.length})</strong>
                {soils.map((s) => (
                  <div key={s.id} style={{ borderTop: "1px solid #e2e8f0", padding: "7px 0" }}>
                    <strong>{s.measured_at} — {s.source_type}</strong> ({s.method_note})
                    <div className="muted">
                      pH : {s.ph_value ?? "—"} • MO : {s.organic_matter_pct ?? "—"} % • Texture : {s.texture || "—"}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="card">
            <h3>Suivi Eau & Irrigation</h3>
            <form onSubmit={handleAddIrrigation}>
              <div className="grid-2">
                <div className="field">
                  <label>Date</label>
                  <input type="date" required value={loggedAt} onChange={(e) => setLoggedAt(e.target.value)} />
                </div>
                <div className="field">
                  <label>Méthode</label>
                  <select value={method} onChange={(e) => setMethod(e.target.value)}>
                    <option value="gravitaire">Gravitaire</option>
                    <option value="arrosoir">Arrosoir</option>
                    <option value="goutte_a_goutte">Goutte-à-goutte</option>
                    <option value="motopompe">Motopompe</option>
                    <option value="pluie_observee">Pluie observée</option>
                    <option value="autre">Autre</option>
                  </select>
                </div>
              </div>
              <div className="grid-2">
                <div className="field">
                  <label>Source d'eau</label>
                  <input type="text" required value={waterSource} onChange={(e) => setWaterSource(e.target.value)} />
                </div>
                <div className="field">
                  <label>Durée (min)</label>
                  <input type="number" min="0" value={durationMin} onChange={(e) => setDurationMin(e.target.value)} />
                </div>
              </div>
              <div className="field">
                <label>Humidité observée</label>
                <input type="text" value={moistureObs} onChange={(e) => setMoistureObs(e.target.value)} />
              </div>
              <div className="field">
                <label>Notes</label>
                <textarea rows={2} value={irrNotes} onChange={(e) => setIrrNotes(e.target.value)} />
              </div>
              <button className="btn btn-accent" type="submit">Enregistrer l'arrosage {isOnline ? "" : "(hors ligne)"}</button>
            </form>

            <div style={{ marginTop: 12 }}>
              {irrigations.map((ir) => (
                <div key={ir.id} style={{ borderTop: "1px solid #e2e8f0", padding: "7px 0" }}>
                  <strong>{ir.logged_at} — {ir.method}</strong> ({ir.water_source})
                  <div className="muted">Durée : {ir.duration_minutes ?? "—"} min • {ir.soil_moisture_obs || "—"}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

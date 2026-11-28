import React, { useEffect, useState } from "react";
import { AppLang } from "../i18n/translations";
import { apiRequest } from "../lib/api";
import { enqueueOperation, generateUuid, readLocalCache, saveLocalCache } from "../lib/offlineDb";
import { canSpeak, speakText, stopSpeaking } from "../lib/voiceUtils";

interface PlotRef {
  id: string;
  name: string;
  area_value: string;
  area_unit: string;
}

interface RainfallLog {
  id: string;
  recorded_date: string;
  measurement_source: string;
  rainfall_mm: string | null;
  intensity_label: string;
  notes?: string | null;
}

interface RainfallSummary {
  records_count: number;
  cumulative_7d_mm: number;
  cumulative_30d_mm: number;
  cumulative_total_mm: number;
  last_rain_date: string | null;
  days_since_last_rain: number | null;
  vigilance_note: string;
  separation_notice: string;
}

interface PreventionGuide {
  crop_key: string;
  crop_name: string;
  zones_tchad: string;
  validation_status: string;
  disclaimer: string;
  common_risks_to_watch: Array<{
    category: string;
    title: string;
    visual_signs: string;
    field_checks: string;
    preventive_practices: string[];
  }>;
  how_to_proceed_safely: string[];
}

/**
 * Module Pluviométrie Réelle Mesurée au Champ + Guides de Prévention & Conduite Prudente (Maïs, Arachide, Sorgho, Mil, Tomate).
 */
export const RainfallPreventionView: React.FC<{
  token: string;
  isOnline: boolean;
  lang: AppLang;
  onQueueChanged?: () => void;
}> = ({ token, isOnline, lang, onQueueChanged }) => {
  const [plots, setPlots] = useState<PlotRef[]>([]);
  const [plotId, setPlotId] = useState("");
  const [logs, setLogs] = useState<RainfallLog[]>([]);
  const [summary, setSummary] = useState<RainfallSummary | null>(null);

  const [recordedDate, setRecordedDate] = useState(new Date().toISOString().slice(0, 10));
  const [source, setSource] = useState("pluviometre_parcelle");
  const [rainMm, setRainMm] = useState("");
  const [intensity, setIntensity] = useState("moderee");
  const [notes, setNotes] = useState("");

  const [selectedCrop, setSelectedCrop] = useState("mais");
  const [guides, setGuides] = useState<PreventionGuide[]>([]);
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
          const cached = await readLocalCache<PlotRef[]>("all_plots_ref");
          if (cached) setPlots(cached);
        }
      } else {
        const cached = await readLocalCache<PlotRef[]>("all_plots_ref");
        if (cached) {
          setPlots(cached);
          if (cached.length > 0 && !plotId) setPlotId(cached[0].id);
        }
      }
    };
    void loadPlots();
  }, [isOnline, token]);

  const loadRainfall = async (pid: string) => {
    if (!pid) return;
    if (isOnline) {
      try {
        const [l, s] = await Promise.all([
          apiRequest<RainfallLog[]>(`/plots/${pid}/rainfall-logs`, {}, token),
          apiRequest<RainfallSummary>(`/plots/${pid}/rainfall-summary`, {}, token),
        ]);
        setLogs(l);
        setSummary(s);
        await saveLocalCache(`rain_logs_${pid}`, l);
        await saveLocalCache(`rain_sum_${pid}`, s);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Erreur chargement pluviométrie.");
      }
    } else {
      setLogs((await readLocalCache<RainfallLog[]>(`rain_logs_${pid}`)) || []);
      setSummary(await readLocalCache<RainfallSummary>(`rain_sum_${pid}`));
    }
  };

  useEffect(() => {
    void loadRainfall(plotId);
  }, [plotId, isOnline]);

  useEffect(() => {
    const loadGuide = async () => {
      if (isOnline) {
        try {
          const res = await apiRequest<{ items: PreventionGuide[] }>(`/prevention/guides?crop=${encodeURIComponent(selectedCrop)}`, {}, token);
          setGuides(res.items);
          await saveLocalCache(`prev_guide_${selectedCrop}`, res.items);
        } catch {
          const cached = await readLocalCache<PreventionGuide[]>(`prev_guide_${selectedCrop}`);
          if (cached) setGuides(cached);
        }
      } else {
        const cached = await readLocalCache<PreventionGuide[]>(`prev_guide_${selectedCrop}`);
        if (cached) setGuides(cached);
      }
    };
    void loadGuide();
  }, [selectedCrop, isOnline, token]);

  const handleAddRain = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!plotId) return;
    setError(null);
    setFeedback(null);
    const payload = {
      recorded_date: recordedDate,
      measurement_source: source,
      rainfall_mm: rainMm ? Number(rainMm) : null,
      intensity_label: intensity,
      notes: notes || null,
    };

    if (!isOnline) {
      await enqueueOperation({
        client_operation_id: generateUuid(),
        entity_type: "rainfall",
        action: "create",
        parent_id: plotId,
        payload,
        status: "pending",
        created_at: new Date().toISOString(),
      });
      setRainMm("");
      setNotes("");
      setFeedback("Relevé pluviométrique enregistré hors ligne. Il sera synchronisé dès le retour du réseau.");
      onQueueChanged?.();
      return;
    }

    try {
      await apiRequest(`/plots/${plotId}/rainfall-logs`, { method: "POST", body: JSON.stringify(payload) }, token);
      setRainMm("");
      setNotes("");
      setFeedback("Relevé pluviométrique enregistré et cumuls recalculés.");
      await loadRainfall(plotId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur enregistrement pluie.");
    }
  };

  const activeGuide = guides[0];

  const handleListenGuide = (g: PreventionGuide) => {
    const text = [
      `Guide de prévention pour ${g.crop_name}.`,
      g.disclaimer,
      ...g.common_risks_to_watch.map(
        (r) => `${r.title}. Signes à observer : ${r.visual_signs}. Prévention : ${r.preventive_practices.join(" ")}`
      ),
      `Comment procéder en sécurité : ${g.how_to_proceed_safely.join(" ")}`,
    ].join(" ");
    speakText(text, lang);
  };

  const recentMeasured = logs.filter((l) => l.rainfall_mm !== null).slice(0, 10).reverse();
  const maxMm = Math.max(20, ...recentMeasured.map((l) => Number(l.rainfall_mm || 0)));

  return (
    <div>
      {feedback && <div className="banner banner-ok">{feedback}</div>}
      {error && <div className="banner banner-error">{error}</div>}

      {/* SECTION 1 : PLUVIOMÉTRIE RÉELLE MESURÉE AU CHAMP */}
      <div className="card">
        <h2>1. Suivi Pluviométrique Réel de la Parcelle (Pluviomètre / Champ)</h2>
        <p className="muted">
          Mesurez la quantité de pluie réellement tombée sur votre champ (en mm) pour suivre les pauses sèches et les cumuls, séparément des prévisions météo régionales.
        </p>

        <div className="field">
          <label htmlFor="rain-plot">Parcelle suivie</label>
          <select id="rain-plot" value={plotId} onChange={(e) => setPlotId(e.target.value)}>
            <option value="">-- Choisir une parcelle --</option>
            {plots.map((p) => (
              <option key={p.id} value={p.id}>{p.name} ({p.area_value} {p.area_unit})</option>
            ))}
          </select>
        </div>

        {summary && (
          <>
            <div className="kpi-grid" style={{ marginBottom: 12 }}>
              <div className="kpi-box">
                <div className="muted">Cumul 7 jours (mesuré)</div>
                <div className="kpi-val">{summary.cumulative_7d_mm} mm</div>
              </div>
              <div className="kpi-box">
                <div className="muted">Cumul 30 jours (mesuré)</div>
                <div className="kpi-val">{summary.cumulative_30d_mm} mm</div>
              </div>
              <div className="kpi-box">
                <div className="muted">Cumul total saisi</div>
                <div className="kpi-val">{summary.cumulative_total_mm} mm</div>
              </div>
              <div className="kpi-box">
                <div className="muted">Jours depuis dernière pluie</div>
                <div className="kpi-val">{summary.days_since_last_rain ?? "—"}</div>
              </div>
            </div>
            <div className="banner banner-safety">
              <strong>Vigilance pluviométrique :</strong> {summary.vigilance_note}
              <div className="muted" style={{ marginTop: 4 }}>{summary.separation_notice}</div>
            </div>
          </>
        )}

        {recentMeasured.length > 0 && (
          <div style={{ margin: "12px 0" }}>
            <strong>Graphique des dernières pluies mesurées (mm)</strong>
            <svg viewBox="0 0 360 110" style={{ width: "100%", maxWidth: 460, height: 110, background: "#f8fafc", borderRadius: 8, border: "1px solid #cbd5e1", marginTop: 6 }}>
              {recentMeasured.map((r, idx) => {
                const val = Number(r.rainfall_mm || 0);
                const barH = Math.max(4, (val / maxMm) * 70);
                const x = 14 + idx * 34;
                return (
                  <g key={r.id}>
                    <rect x={x} y={85 - barH} width="22" height={barH} rx="3" fill="#0284c7" />
                    <text x={x + 11} y={80 - barH} textAnchor="middle" fontSize="8.5" fill="#0f172a">{val}</text>
                    <text x={x + 11} y="100" textAnchor="middle" fontSize="7.5" fill="#475569">{r.recorded_date.slice(5)}</text>
                  </g>
                );
              })}
            </svg>
          </div>
        )}

        {plotId && (
          <form onSubmit={handleAddRain}>
            <div className="grid-2">
              <div className="field">
                <label>Date de la pluie</label>
                <input type="date" required value={recordedDate} onChange={(e) => setRecordedDate(e.target.value)} />
              </div>
              <div className="field">
                <label>Source de mesure</label>
                <select value={source} onChange={(e) => setSource(e.target.value)}>
                  <option value="pluviometre_parcelle">Pluviomètre à la parcelle (mm)</option>
                  <option value="station_locale">Station météo locale</option>
                  <option value="observation_sans_pluviometre">Observation sans pluviomètre</option>
                </select>
              </div>
            </div>
            <div className="grid-2">
              <div className="field">
                <label>Quantité mesurée en mm (laisser vide si non mesurée)</label>
                <input type="number" step="0.5" min="0" max="500" value={rainMm} onChange={(e) => setRainMm(e.target.value)} placeholder="ex. 24.5" />
              </div>
              <div className="field">
                <label>Intensité observée</label>
                <select value={intensity} onChange={(e) => setIntensity(e.target.value)}>
                  <option value="aucune">Aucune pluie (0 mm)</option>
                  <option value="faible">Faible</option>
                  <option value="moderee">Modérée</option>
                  <option value="forte">Forte</option>
                  <option value="tres_forte">Très forte / orage</option>
                </select>
              </div>
            </div>
            <div className="field">
              <label>Note (ex. ruissellement, début de saison, pause sèche)</label>
              <input type="text" value={notes} onChange={(e) => setNotes(e.target.value)} />
            </div>
            <button className="btn btn-primary" type="submit">Enregistrer la pluie {isOnline ? "" : "(hors ligne)"}</button>
          </form>
        )}
      </div>

      {/* SECTION 2 : GUIDES PRÉVENTION & CONDUITE PRUDENTE PAR CULTURE (MAÏS, ARACHIDE, ETC.) */}
      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8, alignItems: "center" }}>
          <h2 style={{ marginBottom: 0 }}>2. Prévention & Orientation par Culture (Maïs, Arachide, Sorgho, Mil, Tomate)</h2>
          {canSpeak() && activeGuide && (
            <div style={{ display: "flex", gap: 6 }}>
              <button type="button" className="btn btn-accent" onClick={() => handleListenGuide(activeGuide)}>
                Écouter en audio
              </button>
              <button type="button" className="btn btn-secondary" onClick={stopSpeaking}>
                Stop audio
              </button>
            </div>
          )}
        </div>

        <div className="nav-tabs" style={{ marginTop: 10 }}>
          {[
            { k: "mais", lbl: "Maïs" },
            { k: "arachide", lbl: "Arachide" },
            { k: "sorgho", lbl: "Sorgho / Berbéré" },
            { k: "mil", lbl: "Mil" },
            { k: "tomate", lbl: "Tomate" },
          ].map((c) => (
            <button
              key={c.k}
              type="button"
              className={`nav-btn ${selectedCrop === c.k ? "active" : ""}`}
              onClick={() => setSelectedCrop(c.k)}
            >
              {c.lbl}
            </button>
          ))}
        </div>

        {activeGuide && (
          <div>
            <div className="banner banner-safety">
              <strong>{activeGuide.crop_name} — {activeGuide.zones_tchad}</strong>
              <div>{activeGuide.disclaimer}</div>
              <div className="muted">Statut : {activeGuide.validation_status}</div>
            </div>

            {activeGuide.common_risks_to_watch.map((r, idx) => (
              <div key={idx} className="card" style={{ background: "#f8fafc" }}>
                <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 6 }}>
                  <strong>{r.title}</strong>
                  <span className="badge badge-info">{r.category}</span>
                </div>
                <p style={{ margin: "6px 0" }}><strong>Signes à observer :</strong> {r.visual_signs}</p>
                <p style={{ margin: "6px 0" }}><strong>Vérification au champ :</strong> {r.field_checks}</p>
                <strong>Mesures de prévention culturale :</strong>
                <ul style={{ margin: "4px 0", paddingLeft: 20 }}>
                  {r.preventive_practices.map((p, i) => <li key={i}>{p}</li>)}
                </ul>
              </div>
            ))}

            <div className="banner banner-ok">
              <strong>Comment procéder en sécurité avant tout traitement :</strong>
              <ol style={{ margin: "6px 0", paddingLeft: 20 }}>
                {activeGuide.how_to_proceed_safely.map((step, i) => <li key={i}>{step}</li>)}
              </ol>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};


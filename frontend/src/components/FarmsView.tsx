import React, { useEffect, useState } from "react";
import { API_BASE, apiRequest } from "../lib/api";
import { enqueueOperation, generateUuid, readLocalCache, saveLocalCache } from "../lib/offlineDb";

interface Farm {
  id: string;
  name: string;
  region: string;
  locality?: string | null;
  version: number;
}

interface Plot {
  id: string;
  farm_id: string;
  name: string;
  code: string;
  area_value: string;
  area_unit: string;
  location_mode: string;
  version: number;
}

interface Campaign {
  id: string;
  plot_id: string;
  crop_name: string;
  variety?: string | null;
  start_date?: string | null;
  start_date_precision: string;
  start_date_label?: string | null;
  status: string;
  version: number;
}

interface PlotEvent {
  id: string;
  event_type: string;
  event_date: string;
  quantity?: string | null;
  quantity_unit?: string | null;
  notes?: string | null;
  is_cancelled: boolean;
  version: number;
}

interface PlotReport {
  generated_at_utc: string;
  safety_disclaimer: string;
  farm: { name: string; region: string };
  plot: { name: string; code: string; area_value: string; area_unit: string; location_mode: string; has_polygon: boolean };
  campaigns: Array<{ crop_name: string; status: string; start_date?: string | null }>;
  events: Array<{ date: string; crop: string; type: string; quantity?: string | null; is_cancelled: boolean; notes?: string | null }>;
  rainfall_summary: { records_count: number; cumulative_7d_mm: number; cumulative_30d_mm: number; cumulative_total_mm: number };
  soil_measurements: Array<{ measured_at: string; source_type: string; method_note: string; ph_value?: string | null; organic_matter_pct?: string | null; texture?: string | null }>;
  observations: Array<{ observed_at: string; crop: string; plant_part: string; symptoms: string[]; description?: string | null }>;
  agronomist_reviews: Array<{ organization: string; uncertainty_level: string; prudent_guidance: string; limits_statement: string }>;
}

const REGIONS_TD = [
  "N'Djamena",
  "Chari-Baguirmi",
  "Hadjer-Lamis",
  "Lac",
  "Guéra",
  "Ouaddaï",
  "Logone Occidental",
  "Logone Oriental",
  "Moyen-Chari",
  "Mandoul",
  "Tandjilé",
  "Mayo-Kebbi Est",
  "Mayo-Kebbi Ouest",
  "Autre (Tchad)",
];

const QUICK_CROPS_TD = ["Maïs", "Arachide", "Sorgho", "Mil", "Tomate", "Niébé", "Sésame", "Riz", "Gombo"];

/**
 * SCR-03, SCR-04 & SCR-05 v5.0 : Exploitations, Parcelles, Campagnes rapides, Carnet avec annulation traçable & Dossier Imprimable / PDF.
 */
export const FarmsView: React.FC<{
  token: string;
  isOnline: boolean;
  onQueueChanged: () => void;
}> = ({ token, isOnline, onQueueChanged }) => {
  const [farms, setFarms] = useState<Farm[]>([]);
  const [selectedFarmId, setSelectedFarmId] = useState<string>("");
  const [plots, setPlots] = useState<Plot[]>([]);
  const [selectedPlotId, setSelectedPlotId] = useState<string>("");
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [selectedCampaignId, setSelectedCampaignId] = useState<string>("");
  const [events, setEvents] = useState<PlotEvent[]>([]);

  const [farmName, setFarmName] = useState("");
  const [farmRegion, setFarmRegion] = useState("Chari-Baguirmi");
  const [plotName, setPlotName] = useState("");
  const [plotArea, setPlotArea] = useState("0.5");
  const [plotUnit, setPlotUnit] = useState<"ha" | "m2" | "are">("ha");
  const [cropName, setCropName] = useState("Maïs");
  const [datePrecision, setDatePrecision] = useState<"exact" | "approximate" | "unknown">("approximate");
  const [startDate, setStartDate] = useState("");
  const [startLabel, setStartLabel] = useState("Début saison des pluies 2026");

  const [evtType, setEvtType] = useState("semis");
  const [evtDate, setEvtDate] = useState(new Date().toISOString().slice(0, 10));
  const [evtQty, setEvtQty] = useState("");
  const [evtUnit, setEvtUnit] = useState("kg");
  const [evtNotes, setEvtNotes] = useState("");

  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadFarms = async () => {
    try {
      if (isOnline) {
        const list = await apiRequest<Farm[]>("/farms", {}, token);
        setFarms(list);
        await saveLocalCache("farms_list", list);
        if (list.length > 0 && !selectedFarmId) setSelectedFarmId(list[0].id);
      } else {
        const cached = await readLocalCache<Farm[]>("farms_list");
        if (cached) {
          setFarms(cached);
          if (cached.length > 0 && !selectedFarmId) setSelectedFarmId(cached[0].id);
        }
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Erreur chargement exploitations.");
    }
  };

  useEffect(() => {
    void loadFarms();
  }, [isOnline]);

  useEffect(() => {
    if (!selectedFarmId) return;
    const loadPlots = async () => {
      if (isOnline) {
        const list = await apiRequest<Plot[]>(`/farms/${selectedFarmId}/plots`, {}, token);
        setPlots(list);
        await saveLocalCache(`plots_${selectedFarmId}`, list);
        if (list.length > 0) setSelectedPlotId(list[0].id);
        else setSelectedPlotId("");
      } else {
        setPlots((await readLocalCache<Plot[]>(`plots_${selectedFarmId}`)) || []);
      }
    };
    void loadPlots();
  }, [selectedFarmId, isOnline]);

  useEffect(() => {
    if (!selectedPlotId) return;
    const loadCampaigns = async () => {
      if (isOnline) {
        const list = await apiRequest<Campaign[]>(`/plots/${selectedPlotId}/campaigns`, {}, token);
        setCampaigns(list);
        await saveLocalCache(`campaigns_${selectedPlotId}`, list);
        if (list.length > 0) setSelectedCampaignId(list[0].id);
        else setSelectedCampaignId("");
      } else {
        setCampaigns((await readLocalCache<Campaign[]>(`campaigns_${selectedPlotId}`)) || []);
      }
    };
    void loadCampaigns();
  }, [selectedPlotId, isOnline]);

  const loadEvents = async (cid: string) => {
    if (!cid) return;
    if (isOnline) {
      const list = await apiRequest<PlotEvent[]>(`/campaigns/${cid}/events`, {}, token);
      setEvents(list);
      await saveLocalCache(`events_${cid}`, list);
    } else {
      setEvents((await readLocalCache<PlotEvent[]>(`events_${cid}`)) || []);
    }
  };

  useEffect(() => {
    void loadEvents(selectedCampaignId);
  }, [selectedCampaignId, isOnline]);

  const handleCreateFarm = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setFeedback(null);
    if (!isOnline) {
      await enqueueOperation({
        client_operation_id: generateUuid(),
        entity_type: "farm",
        action: "create",
        payload: { name: farmName, region: farmRegion },
        status: "pending",
        created_at: new Date().toISOString(),
      });
      setFarmName("");
      setFeedback("Exploitation enregistrée localement (en attente de synchronisation).");
      onQueueChanged();
      return;
    }
    try {
      const created = await apiRequest<Farm>(
        "/farms",
        { method: "POST", body: JSON.stringify({ name: farmName, region: farmRegion }) },
        token
      );
      setFarmName("");
      setFeedback(`Exploitation "${created.name}" créée.`);
      await loadFarms();
      setSelectedFarmId(created.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur création exploitation.");
    }
  };

  const handleCreatePlot = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFarmId) return;
    setError(null);
    setFeedback(null);
    const payload = {
      name: plotName,
      area_value: Number(plotArea),
      area_unit: plotUnit,
      location_mode: "none",
    };
    if (!isOnline) {
      await enqueueOperation({
        client_operation_id: generateUuid(),
        entity_type: "plot",
        action: "create",
        parent_id: selectedFarmId,
        payload,
        status: "pending",
        created_at: new Date().toISOString(),
      });
      setPlotName("");
      setFeedback("Parcelle enregistrée hors ligne (sans GPS). En attente de synchronisation.");
      onQueueChanged();
      return;
    }
    try {
      const created = await apiRequest<Plot>(
        `/farms/${selectedFarmId}/plots`,
        { method: "POST", body: JSON.stringify(payload) },
        token
      );
      setPlotName("");
      setFeedback(`Parcelle "${created.name}" créée sans GPS.`);
      const updated = await apiRequest<Plot[]>(`/farms/${selectedFarmId}/plots`, {}, token);
      setPlots(updated);
      setSelectedPlotId(created.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur création parcelle.");
    }
  };

  const handleCreateCampaign = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedPlotId) return;
    setError(null);
    setFeedback(null);
    const payload = {
      crop_name: cropName,
      start_date: datePrecision === "exact" ? startDate : null,
      start_date_precision: datePrecision,
      start_date_label: datePrecision === "approximate" ? startLabel : null,
    };
    if (!isOnline) {
      await enqueueOperation({
        client_operation_id: generateUuid(),
        entity_type: "campaign",
        action: "create",
        parent_id: selectedPlotId,
        payload,
        status: "pending",
        created_at: new Date().toISOString(),
      });
      setFeedback("Campagne enregistrée hors ligne (en attente de synchronisation).");
      onQueueChanged();
      return;
    }
    try {
      const created = await apiRequest<Campaign>(
        `/plots/${selectedPlotId}/campaigns`,
        { method: "POST", body: JSON.stringify(payload) },
        token
      );
      setFeedback(`Campagne "${created.crop_name}" ouverte.`);
      const updated = await apiRequest<Campaign[]>(`/plots/${selectedPlotId}/campaigns`, {}, token);
      setCampaigns(updated);
      setSelectedCampaignId(created.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur création campagne.");
    }
  };

  const handleCreateEvent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCampaignId) return;
    setError(null);
    setFeedback(null);
    const payload = {
      event_type: evtType,
      event_date: evtDate,
      quantity: evtQty ? Number(evtQty) : null,
      quantity_unit: evtQty ? evtUnit : null,
      notes: evtNotes || null,
    };
    if (!isOnline) {
      await enqueueOperation({
        client_operation_id: generateUuid(),
        entity_type: "event",
        action: "create",
        parent_id: selectedCampaignId,
        payload,
        status: "pending",
        created_at: new Date().toISOString(),
      });
      setEvtNotes("");
      setFeedback("Événement enregistré localement sur ce téléphone (en attente de synchronisation).");
      onQueueChanged();
      return;
    }
    try {
      await apiRequest<PlotEvent>(
        `/campaigns/${selectedCampaignId}/events`,
        { method: "POST", body: JSON.stringify(payload) },
        token
      );
      setEvtNotes("");
      setFeedback("Événement ajouté au carnet chronologique.");
      await loadEvents(selectedCampaignId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur ajout événement.");
    }
  };

  const handleCancelEvent = async (ev: PlotEvent) => {
    const reason = window.prompt("Motif de l'annulation (conservé dans l'historique) :");
    if (!reason || reason.trim().length < 3) return;
    try {
      await apiRequest(
        `/events/${ev.id}`,
        { method: "PATCH", body: JSON.stringify({ base_version: ev.version, is_cancelled: true, change_reason: reason.trim() }) },
        token
      );
      setFeedback("Événement marqué annulé (historique conservé).");
      await loadEvents(selectedCampaignId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur annulation événement.");
    }
  };

  const handleExportCsv = async () => {
    if (!selectedPlotId || !isOnline) return;
    try {
      const res = await fetch(`${API_BASE}/plots/${selectedPlotId}/export?format=csv`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error("Export refusé ou indisponible.");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `carnet_parcelle_${selectedPlotId.slice(0, 8)}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur export CSV.");
    }
  };

  const handlePrintPdfReport = async () => {
    if (!selectedPlotId || !isOnline) return;
    setError(null);
    try {
      const rep = await apiRequest<PlotReport>(`/plots/${selectedPlotId}/report`, {}, token);
      const win = window.open("", "_blank", "width=900,height=700");
      if (!win) {
        setError("Autorisez les pop-ups pour ouvrir le dossier imprimable / PDF.");
        return;
      }
      const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
      win.document.write(`<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>Dossier Parcelle ${esc(rep.plot.name)}</title>
      <style>
        body{font-family:system-ui,sans-serif;color:#0f172a;padding:24px;max-width:860px;margin:0 auto;line-height:1.45}
        h1{color:#14532d;border-bottom:2px solid #14532d;padding-bottom:6px;margin-bottom:4px}
        h2{color:#166534;margin-top:20px;font-size:1.05rem;border-bottom:1px solid #cbd5e1;padding-bottom:3px}
        .box{background:#f8fafc;border:1px solid #cbd5e1;border-radius:8px;padding:10px;margin:8px 0}
        .warn{background:#fffbeb;border-left:4px solid #d97706;padding:8px 12px;margin:10px 0;font-size:.9rem}
        table{width:100%;border-collapse:collapse;font-size:.88rem;margin-top:6px}
        th,td{border:1px solid #cbd5e1;padding:6px;text-align:left}
        th{background:#ecfdf5}
        @media print {.no-print{display:none}}
      </style></head><body>
      <div class="no-print" style="margin-bottom:12px"><button onclick="window.print()" style="padding:8px 16px;background:#166534;color:#fff;border:none;border-radius:6px;font-weight:700;cursor:pointer">Imprimer / Enregistrer en PDF</button></div>
      <h1>AGROSMART AI — Dossier Agronomique de Parcelle</h1>
      <div><strong>Exploitation :</strong> ${esc(rep.farm.name)} (${esc(rep.farm.region)}) • <strong>Parcelle :</strong> ${esc(rep.plot.name)} (${esc(rep.plot.area_value)} ${esc(rep.plot.area_unit)}) • <strong>Généré le :</strong> ${esc(rep.generated_at_utc.slice(0, 16).replace("T", " "))} UTC</div>
      <div class="warn">${esc(rep.safety_disclaimer)}</div>
      <h2>1. Pluviométrie réelle mesurée au champ</h2>
      <div class="box">Cumul 7 jours : <strong>${rep.rainfall_summary.cumulative_7d_mm} mm</strong> • Cumul 30 jours : <strong>${rep.rainfall_summary.cumulative_30d_mm} mm</strong> • Cumul total : <strong>${rep.rainfall_summary.cumulative_total_mm} mm</strong> (${rep.rainfall_summary.records_count} relevé(s))</div>
      <h2>2. Campagnes & Carnet des opérations (${rep.events.length})</h2>
      <table><thead><tr><th>Date</th><th>Culture</th><th>Opération</th><th>Quantité</th><th>Notes</th></tr></thead><tbody>
      ${rep.events.map((e) => `<tr><td>${esc(e.date)}</td><td>${esc(e.crop)}</td><td>${esc(e.type)}${e.is_cancelled ? " (annulé)" : ""}</td><td>${esc(e.quantity || "—")}</td><td>${esc(e.notes || "—")}</td></tr>`).join("") || "<tr><td colspan='5'>Aucune opération</td></tr>"}
      </tbody></table>
      <h2>3. Analyses de sol réelles (${rep.soil_measurements.length})</h2>
      <table><thead><tr><th>Date</th><th>Source</th><th>Méthode</th><th>pH</th><th>MO %</th><th>Texture</th></tr></thead><tbody>
      ${rep.soil_measurements.map((s) => `<tr><td>${esc(s.measured_at)}</td><td>${esc(s.source_type)}</td><td>${esc(s.method_note)}</td><td>${esc(s.ph_value || "—")}</td><td>${esc(s.organic_matter_pct || "—")}</td><td>${esc(s.texture || "—")}</td></tr>`).join("") || "<tr><td colspan='6'>Aucune analyse de sol</td></tr>"}
      </tbody></table>
      <h2>4. Observations & Revues Agronomes signées (${rep.agronomist_reviews.length})</h2>
      ${rep.agronomist_reviews.map((r) => `<div class="box"><strong>${esc(r.organization)}</strong> (Incertitude : ${esc(r.uncertainty_level)})<br/><strong>Conduite prudente :</strong> ${esc(r.prudent_guidance)}<br/><em>Limites : ${esc(r.limits_statement)}</em></div>`).join("") || "<p>Aucune revue agronome publiée pour cette parcelle.</p>"}
      </body></html>`);
      win.document.close();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur génération dossier imprimable.");
    }
  };

  return (
    <div>
      {feedback && <div className="banner banner-ok">{feedback}</div>}
      {error && <div className="banner banner-error">{error}</div>}

      <div className="grid-2">
        <div className="card">
          <h3>1. Exploitations (SCR-03)</h3>
          <form onSubmit={handleCreateFarm}>
            <div className="field">
              <label htmlFor="farm-name">Nom de l'exploitation</label>
              <input id="farm-name" type="text" required value={farmName} onChange={(e) => setFarmName(e.target.value)} placeholder="ex. Ferme Familiale Sud" />
            </div>
            <div className="field">
              <label htmlFor="farm-region">Région (Tchad)</label>
              <select id="farm-region" value={farmRegion} onChange={(e) => setFarmRegion(e.target.value)}>
                {REGIONS_TD.map((r) => <option key={r} value={r}>{r}</option>)}
              </select>
            </div>
            <button className="btn btn-primary" type="submit">Enregistrer l'exploitation</button>
          </form>

          {farms.length > 0 && (
            <div className="field" style={{ marginTop: 12 }}>
              <label htmlFor="select-farm">Exploitation active</label>
              <select id="select-farm" value={selectedFarmId} onChange={(e) => setSelectedFarmId(e.target.value)}>
                {farms.map((f) => <option key={f.id} value={f.id}>{f.name} ({f.region})</option>)}
              </select>
            </div>
          )}
        </div>

        <div className="card">
          <h3>2. Parcelles — GPS facultatif (SCR-03)</h3>
          {!selectedFarmId ? (
            <p className="muted">Créez ou sélectionnez d'abord une exploitation.</p>
          ) : (
            <>
              <form onSubmit={handleCreatePlot}>
                <div className="field">
                  <label htmlFor="plot-name">Nom de la parcelle</label>
                  <input id="plot-name" type="text" required value={plotName} onChange={(e) => setPlotName(e.target.value)} placeholder="ex. Parcelle Maïs Nord" />
                </div>
                <div className="grid-2">
                  <div className="field">
                    <label htmlFor="plot-area">Superficie (&gt; 0)</label>
                    <input id="plot-area" type="number" step="0.01" min="0.01" required value={plotArea} onChange={(e) => setPlotArea(e.target.value)} />
                  </div>
                  <div className="field">
                    <label htmlFor="plot-unit">Unité</label>
                    <select id="plot-unit" value={plotUnit} onChange={(e) => setPlotUnit(e.target.value as "ha" | "m2" | "are")}>
                      <option value="ha">ha</option>
                      <option value="m2">m²</option>
                      <option value="are">are</option>
                    </select>
                  </div>
                </div>
                <p className="muted">Localisation GPS désactivée par défaut pour protéger votre vie privée.</p>
                <button className="btn btn-primary" type="submit">Ajouter la parcelle</button>
              </form>

              {plots.length > 0 && (
                <div className="field" style={{ marginTop: 12 }}>
                  <label htmlFor="select-plot">Parcelle active</label>
                  <select id="select-plot" value={selectedPlotId} onChange={(e) => setSelectedPlotId(e.target.value)}>
                    {plots.map((p) => (
                      <option key={p.id} value={p.id}>{p.name} — {p.area_value} {p.area_unit} (v{p.version})</option>
                    ))}
                  </select>
                  <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 8 }}>
                    <button type="button" className="btn btn-accent" onClick={() => void handlePrintPdfReport()} disabled={!isOnline}>
                      Dossier Imprimable / PDF
                    </button>
                    <button type="button" className="btn btn-secondary" onClick={() => void handleExportCsv()} disabled={!isOnline}>
                      Exporter CSV
                    </button>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>

      {selectedPlotId && (
        <div className="grid-2">
          <div className="card">
            <h3>3. Campagnes culturales (SCR-04)</h3>
            <div style={{ display: "flex", gap: 5, flexWrap: "wrap", marginBottom: 8 }}>
              {QUICK_CROPS_TD.map((c) => (
                <button
                  key={c}
                  type="button"
                  className={`badge ${cropName === c ? "badge-online" : "badge-info"}`}
                  style={{ border: "none", cursor: "pointer" }}
                  onClick={() => setCropName(c)}
                >
                  {c}
                </button>
              ))}
            </div>
            <form onSubmit={handleCreateCampaign}>
              <div className="field">
                <label htmlFor="crop-name">Culture</label>
                <input id="crop-name" type="text" required value={cropName} onChange={(e) => setCropName(e.target.value)} placeholder="Maïs, Arachide, Sorgho, Mil, Tomate..." />
              </div>
              <div className="field">
                <label htmlFor="date-prec">Précision de la date de semis</label>
                <select id="date-prec" value={datePrecision} onChange={(e) => setDatePrecision(e.target.value as "exact" | "approximate" | "unknown")}>
                  <option value="approximate">Date approximative</option>
                  <option value="exact">Date exacte</option>
                  <option value="unknown">Date inconnue</option>
                </select>
              </div>
              {datePrecision === "exact" && (
                <div className="field">
                  <label htmlFor="start-dt">Date exacte</label>
                  <input id="start-dt" type="date" required value={startDate} onChange={(e) => setStartDate(e.target.value)} />
                </div>
              )}
              {datePrecision === "approximate" && (
                <div className="field">
                  <label htmlFor="start-lbl">Repère approximatif</label>
                  <input id="start-lbl" type="text" value={startLabel} onChange={(e) => setStartLabel(e.target.value)} />
                </div>
              )}
              <button className="btn btn-primary" type="submit">Ouvrir la campagne</button>
            </form>

            {campaigns.length > 0 && (
              <div className="field" style={{ marginTop: 12 }}>
                <label htmlFor="select-camp">Campagne consultée</label>
                <select id="select-camp" value={selectedCampaignId} onChange={(e) => setSelectedCampaignId(e.target.value)}>
                  {campaigns.map((c) => (
                    <option key={c.id} value={c.id}>{c.crop_name} [{c.status}] ({c.start_date_label || c.start_date || "date inconnue"})</option>
                  ))}
                </select>
              </div>
            )}
          </div>

          <div className="card">
            <h3>4. Carnet d'événements (SCR-05)</h3>
            {!selectedCampaignId ? (
              <p className="muted">Ouvrez ou sélectionnez une campagne.</p>
            ) : (
              <>
                <form onSubmit={handleCreateEvent}>
                  <div className="grid-2">
                    <div className="field">
                      <label htmlFor="evt-type">Type d'opération</label>
                      <select id="evt-type" value={evtType} onChange={(e) => setEvtType(e.target.value)}>
                        <option value="semis">Semis</option>
                        <option value="desherbage">Désherbage</option>
                        <option value="irrigation">Irrigation</option>
                        <option value="intrant">Apport d'intrant</option>
                        <option value="visite">Visite</option>
                        <option value="intervention">Intervention</option>
                        <option value="recolte">Récolte</option>
                        <option value="autre">Autre</option>
                      </select>
                    </div>
                    <div className="field">
                      <label htmlFor="evt-date">Date</label>
                      <input id="evt-date" type="date" required value={evtDate} onChange={(e) => setEvtDate(e.target.value)} />
                    </div>
                  </div>
                  <div className="grid-2">
                    <div className="field">
                      <label htmlFor="evt-qty">Quantité (facultatif)</label>
                      <input id="evt-qty" type="number" step="0.1" min="0" value={evtQty} onChange={(e) => setEvtQty(e.target.value)} />
                    </div>
                    <div className="field">
                      <label htmlFor="evt-unit">Unité</label>
                      <input id="evt-unit" type="text" value={evtUnit} onChange={(e) => setEvtUnit(e.target.value)} />
                    </div>
                  </div>
                  <div className="field">
                    <label htmlFor="evt-notes">Notes courtes</label>
                    <textarea id="evt-notes" rows={2} value={evtNotes} onChange={(e) => setEvtNotes(e.target.value)} />
                  </div>
                  <button className="btn btn-primary" type="submit">Ajouter au carnet</button>
                </form>

                <div style={{ marginTop: 12 }}>
                  {events.length === 0 ? (
                    <p className="muted">Aucun événement enregistré pour cette campagne.</p>
                  ) : (
                    events.map((ev) => (
                      <div key={ev.id} style={{ borderTop: "1px solid #e2e8f0", padding: "7px 0", display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 8 }}>
                        <div>
                          <strong style={{ textDecoration: ev.is_cancelled ? "line-through" : "none" }}>
                            {ev.event_date} — {ev.event_type}
                          </strong>
                          {ev.quantity ? ` (${ev.quantity} ${ev.quantity_unit || ""})` : ""}
                          {ev.is_cancelled && <span className="badge badge-danger" style={{ marginLeft: 6 }}>Annulé</span>}
                          {ev.notes && <div className="muted">{ev.notes}</div>}
                        </div>
                        {!ev.is_cancelled && isOnline && (
                          <button
                            type="button"
                            className="btn btn-secondary"
                            style={{ minHeight: 30, padding: "2px 8px", fontSize: "0.78rem" }}
                            onClick={() => void handleCancelEvent(ev)}
                          >
                            Annuler
                          </button>
                        )}
                      </div>
                    ))
                  )}
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

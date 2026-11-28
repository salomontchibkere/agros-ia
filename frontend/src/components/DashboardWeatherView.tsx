import React, { useEffect, useState } from "react";
import { AppLang } from "../i18n/translations";
import { apiRequest } from "../lib/api";
import { enqueueOperation, generateUuid, readLocalCache, saveLocalCache } from "../lib/offlineDb";
import { fetchDirectOpenMeteo } from "../lib/publicData";
import { canSpeak, speakText, stopSpeaking } from "../lib/voiceUtils";

interface DashboardData {
  role: string;
  period_note?: string;
  missing_data_note?: string;
  metrics: Record<string, number>;
}

interface NotifItem {
  id: string;
  kind: string;
  title: string;
  message: string;
  source_label: string;
  is_read: boolean;
  created_at: string;
}

interface FarmTask {
  id: string;
  farm_id: string;
  title: string;
  category: string;
  assigned_to_name?: string | null;
  due_date: string;
  priority: string;
  status: string;
}

interface FarmRef {
  id: string;
  name: string;
}

interface CampaignSummary {
  id: string;
  crop_name: string;
  status: string;
}

interface WeatherDay {
  date: string;
  temp_max_c: number | null;
  temp_min_c: number | null;
  precipitation_mm_forecast: number | null;
  precipitation_prob_pct: number | null;
  wind_max_kmh?: number | null;
  humidity_mean_pct?: number | null;
  environmental_risk?: string;
}

interface WeatherData {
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
  daily_forecast: WeatherDay[];
}

const LOCALITIES = [
  { code: "TD-NDJ", name: "N'Djamena (Chari-Baguirmi)" },
  { code: "TD-MND", name: "Moundou (Logone Occidental — Maïs/Arachide)" },
  { code: "TD-SRH", name: "Sarh (Moyen-Chari — Maïs/Arachide)" },
  { code: "TD-DOB", name: "Doba (Logone Oriental — Maïs/Arachide)" },
  { code: "TD-PAL", name: "Pala (Mayo-Kebbi Ouest)" },
  { code: "TD-BNG", name: "Bongor (Mayo-Kebbi Est)" },
  { code: "TD-KMR", name: "Koumra (Mandoul)" },
  { code: "TD-ABE", name: "Abéché (Ouaddaï)" },
  { code: "TD-BOL", name: "Bol (Lac)" },
  { code: "TD-MGO", name: "Mongo (Guéra)" },
];

const GAUGE_COLORS = ["#16a34a", "#0284c7", "#d97706", "#7c3aed", "#0d9488"];

function getFieldWindowAdvice(d: WeatherDay): { label: string; cls: string } {
  const rain = d.precipitation_mm_forecast ?? 0;
  const wind = d.wind_max_kmh ?? 0;
  const tmax = d.temp_max_c ?? 0;
  if (rain >= 20) return { label: "Pluie forte : drainage", cls: "badge-danger" };
  if (wind >= 30) return { label: "Vent fort : éviter traitement", cls: "badge-warn" };
  if (tmax >= 40) return { label: "Forte chaleur : arroser tôt/soir", cls: "badge-warn" };
  if (rain >= 5) return { label: "Pluie utile : semis/sarclage à surveiller", cls: "badge-info" };
  return { label: "Fenêtre terrain favorable", cls: "badge-online" };
}

/**
 * Dashboard Pro & Météo Agricole v4.0 (Graphique 7j, Fenêtres terrain, Bulletin SMS/WhatsApp style plateformes africaines, Audio FR/AR).
 */
export const DashboardWeatherView: React.FC<{
  token: string;
  isOnline: boolean;
  pendingSyncCount: number;
  lang?: AppLang;
  showWeatherOnly?: boolean;
  onUnreadCount?: (n: number) => void;
  onNavigateTab?: (tab: "atlas" | "observations" | "map_visits" | "rain_prev" | "soil_water" | "farms" | "governance" | "knowledge") => void;
  onQueueChanged?: () => void;
}> = ({ token, isOnline, pendingSyncCount, lang = "fr", showWeatherOnly = false, onUnreadCount, onNavigateTab, onQueueChanged }) => {
  const [dash, setDash] = useState<DashboardData | null>(null);
  const [notifs, setNotifs] = useState<NotifItem[]>([]);
  const [tasks, setTasks] = useState<FarmTask[]>([]);
  const [farms, setFarms] = useState<FarmRef[]>([]);
  const [campaigns, setCampaigns] = useState<CampaignSummary[]>([]);

  const [taskFarmId, setTaskFarmId] = useState("");
  const [taskTitle, setTaskTitle] = useState("");
  const [taskDue, setTaskDue] = useState(new Date().toISOString().slice(0, 10));
  const [taskPriority, setTaskPriority] = useState<"low" | "medium" | "high">("medium");

  const [locality, setLocality] = useState("TD-NDJ");
  const [weather, setWeather] = useState<WeatherData | null>(null);
  const [smsCopied, setSmsCopied] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = async (locCode: string) => {
    setLoading(true);
    setError(null);
    try {
      if (!showWeatherOnly) {
        if (isOnline) {
          const [d, n, t, pull] = await Promise.all([
            apiRequest<DashboardData>("/dashboard", {}, token),
            apiRequest<NotifItem[]>("/notifications", {}, token),
            apiRequest<FarmTask[]>("/tasks", {}, token).catch(() => [] as FarmTask[]),
            apiRequest<{ farms: FarmRef[]; campaigns: CampaignSummary[] }>("/sync/pull", {}, token).catch(() => ({
              farms: [],
              campaigns: [],
            })),
          ]);
          setDash(d);
          setNotifs(n);
          setTasks(t);
          setFarms(pull.farms);
          setCampaigns(pull.campaigns);
          if (pull.farms.length > 0 && !taskFarmId) setTaskFarmId(pull.farms[0].id);
          onUnreadCount?.(n.filter((x) => !x.is_read).length);
          await saveLocalCache("dashboard_last", d);
        } else {
          setDash(await readLocalCache<DashboardData>("dashboard_last"));
        }
      }
      if (isOnline) {
        const endpoint = token ? `/weather?locality_code=${encodeURIComponent(locCode)}` : `/public/weather?locality_code=${encodeURIComponent(locCode)}`;
        let w: WeatherData;
        try {
          w = await apiRequest<WeatherData>(endpoint, {}, token || undefined);
        } catch (apiErr) {
          if (!token) {
            // Repli direct vers Open-Meteo (mode GitHub Pages / statique sans serveur backend)
            w = await fetchDirectOpenMeteo(locCode);
          } else {
            throw apiErr;
          }
        }
        setWeather(w);
        await saveLocalCache(`weather_${locCode}`, w);
      } else {
        const cachedW = await readLocalCache<WeatherData>(`weather_${locCode}`);
        setWeather(
          cachedW
            ? { ...cachedW, is_stale: true, stale_warning: "Mode hors ligne : dernière météo enregistrée sur ce téléphone." }
            : null
        );
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible de charger les données.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadData(locality);
  }, [locality, isOnline]);

  const markRead = async (id: string) => {
    try {
      await apiRequest(`/notifications/${id}/read`, { method: "POST" }, token);
      const updated = notifs.map((n) => (n.id === id ? { ...n, is_read: true } : n));
      setNotifs(updated);
      onUnreadCount?.(updated.filter((x) => !x.is_read).length);
    } catch {
      // ignore
    }
  };

  const handleAddTask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!taskFarmId || !taskTitle.trim()) return;
    const payload = {
      farm_id: taskFarmId,
      title: taskTitle.trim(),
      due_date: taskDue,
      priority: taskPriority,
    };
    if (!isOnline) {
      await enqueueOperation({
        client_operation_id: generateUuid(),
        entity_type: "task",
        action: "create",
        parent_id: taskFarmId,
        payload,
        status: "pending",
        created_at: new Date().toISOString(),
      });
      setTaskTitle("");
      setSmsCopied("Tâche enregistrée hors ligne (sera synchronisée au retour du réseau).");
      onQueueChanged?.();
      return;
    }
    try {
      await apiRequest("/tasks", { method: "POST", body: JSON.stringify(payload) }, token);
      setTaskTitle("");
      await loadData(locality);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur création tâche.");
    }
  };

  const handleToggleTask = async (t: FarmTask) => {
    const nextStatus = t.status === "done" ? "todo" : "done";
    try {
      await apiRequest(`/tasks/${t.id}`, { method: "PATCH", body: JSON.stringify({ status: nextStatus }) }, token);
      setTasks((prev) => prev.map((x) => (x.id === t.id ? { ...x, status: nextStatus } : x)));
    } catch {
      // ignore
    }
  };

  const cropCounts = campaigns.reduce<Record<string, number>>((acc, c) => {
    acc[c.crop_name] = (acc[c.crop_name] || 0) + 1;
    return acc;
  }, {});
  const cropEntries = Object.entries(cropCounts);
  const totalCamps = campaigns.length || 1;
  const todayForecast = weather?.daily_forecast?.[0];

  const buildSmsBulletin = (): string => {
    if (!weather || !todayForecast) return "";
    const adv = getFieldWindowAdvice(todayForecast).label;
    const sum3d = weather.daily_forecast
      .slice(0, 3)
      .reduce((acc, d) => acc + (d.precipitation_mm_forecast ?? 0), 0);
    return (
      `AGROSMART AI (${weather.locality_name}) - Prevision ${todayForecast.date}: ` +
      `T ${todayForecast.temp_min_c ?? "?"}-${todayForecast.temp_max_c ?? "?"}C, ` +
      `Pluie ${todayForecast.precipitation_mm_forecast ?? 0}mm (${todayForecast.precipitation_prob_pct ?? "?"}%), ` +
      `Vent ${todayForecast.wind_max_kmh ?? "?"}km/h, Cumul 3j ~${Math.round(sum3d)}mm. ` +
      `Vigilance: ${adv}. Source: ${weather.source_name}.`
    );
  };

  const handleCopySms = async () => {
    const msg = buildSmsBulletin();
    if (!msg) return;
    try {
      await navigator.clipboard.writeText(msg);
      setSmsCopied("Bulletin SMS/WhatsApp copié (format léger 2G/SMS).");
      setTimeout(() => setSmsCopied(null), 4000);
    } catch {
      setSmsCopied(msg);
    }
  };

  const speakWeather = () => {
    if (!weather || !todayForecast) return;
    const adv = getFieldWindowAdvice(todayForecast).label;
    const txt = `Bulletin météo agricole AGROSMART pour ${weather.locality_name}, source ${weather.source_name}. Aujourd'hui : température entre ${
      todayForecast.temp_min_c ?? "inconnue"
    } et ${todayForecast.temp_max_c ?? "inconnue"} degrés, pluie prévue ${
      todayForecast.precipitation_mm_forecast ?? 0
    } millimètres, vent maximal ${todayForecast.wind_max_kmh ?? "inconnu"} kilomètres heure. Conseil terrain : ${adv}.`;
    speakText(txt, lang);
  };

  // Graphique combiné SVG 7 jours (Pluie mm en barres + T° max en courbe)
  const renderForecastChart = (days: WeatherDay[]) => {
    if (days.length === 0) return null;
    const maxRain = Math.max(20, ...days.map((d) => d.precipitation_mm_forecast ?? 0));
    const maxTemp = Math.max(42, ...days.map((d) => d.temp_max_c ?? 30));
    const minTemp = Math.min(15, ...days.map((d) => d.temp_min_c ?? 20));
    const W = 560;
    const H = 170;
    const colW = (W - 60) / days.length;

    const tempPts = days
      .map((d, idx) => {
        const x = 35 + idx * colW + colW / 2;
        const t = d.temp_max_c ?? 30;
        const y = 130 - ((t - minTemp) / Math.max(1, maxTemp - minTemp)) * 95;
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(" ");

    return (
      <div style={{ margin: "12px 0", overflowX: "auto" }}>
        <svg viewBox={`0 0 ${W} ${H}`} style={{ width: "100%", minWidth: 420, maxHeight: 190, background: "#f8fafc", borderRadius: 10, border: "1px solid #cbd5e1" }}>
          <line x1="30" y1="130" x2={W - 15} y2="130" stroke="#94a3b8" strokeWidth="1" />
          {days.map((d, idx) => {
            const x = 35 + idx * colW;
            const rain = d.precipitation_mm_forecast ?? 0;
            const barH = (rain / maxRain) * 90;
            return (
              <g key={d.date}>
                <rect x={x + colW * 0.22} y={130 - barH} width={colW * 0.56} height={barH} rx="4" fill="#38bdf8" opacity="0.82" />
                {rain > 0 && (
                  <text x={x + colW / 2} y={Math.max(14, 126 - barH)} textAnchor="middle" fontSize="9.5" fill="#0369a1" fontWeight="700">
                    {rain}mm
                  </text>
                )}
                <text x={x + colW / 2} y="148" textAnchor="middle" fontSize="10" fill="#334155">
                  {d.date.slice(5)}
                </text>
              </g>
            );
          })}
          <polyline fill="none" stroke="#ea580c" strokeWidth="2.5" points={tempPts} />
          {days.map((d, idx) => {
            const x = 35 + idx * colW + colW / 2;
            const t = d.temp_max_c ?? 30;
            const y = 130 - ((t - minTemp) / Math.max(1, maxTemp - minTemp)) * 95;
            return (
              <g key={`t-${d.date}`}>
                <circle cx={x} cy={y} r="4" fill="#ea580c" stroke="#fff" strokeWidth="1.5" />
                <text x={x} y={Math.max(12, y - 7)} textAnchor="middle" fontSize="9.5" fill="#9a3412" fontWeight="700">
                  {d.temp_max_c ?? "—"}°
                </text>
              </g>
            );
          })}
          <text x="10" y="164" fontSize="9.5" fill="#475569">
            Barres bleues : pluie prévue (mm) • Courbe orange : T° max (°C)
          </text>
        </svg>
      </div>
    );
  };

  return (
    <div>
      {error && <div className="banner banner-error">{error}</div>}
      {smsCopied && <div className="banner banner-ok">{smsCopied}</div>}
      {loading && <p className="muted">Chargement en cours...</p>}

      {!showWeatherOnly && (
        <>
          {onNavigateTab && (
            <div className="card">
              <h3 style={{ marginBottom: 8 }}>
                {dash?.role === "admin" ? "Console Administration & Supervision (1 clic)" : "Accès rapide terrain (1 clic)"}
              </h3>
              <div className="kpi-grid">
                {dash?.role === "admin" && (
                  <>
                    <button type="button" className="btn btn-primary" onClick={() => onNavigateTab("governance")}>
                      Gérer Utilisateurs, Rôles & Audit
                    </button>
                    <button type="button" className="btn btn-accent" onClick={() => onNavigateTab("knowledge")}>
                      Gérer Bibliothèque & Fiches
                    </button>
                  </>
                )}
                <button type="button" className="btn btn-primary" onClick={() => onNavigateTab("observations")}>
                  Scanner Photo / Vidéo
                </button>
                <button type="button" className="btn btn-secondary" onClick={() => onNavigateTab("atlas")}>
                  Atlas Sain vs Malade
                </button>
                <button type="button" className="btn btn-secondary" onClick={() => onNavigateTab("map_visits")}>
                  Carte Satellite / Polygone
                </button>
                <button type="button" className="btn btn-secondary" onClick={() => onNavigateTab("rain_prev")}>
                  Pluviométrie & Prévention
                </button>
                <button type="button" className="btn btn-secondary" onClick={() => onNavigateTab("soil_water")}>
                  Sols (N-P-K / Test tactile)
                </button>
                <button type="button" className="btn btn-secondary" onClick={() => onNavigateTab("farms")}>
                  Parcelles & Dossier PDF
                </button>
              </div>
            </div>
          )}

          <div className="card">
            <h2>Vue d'ensemble Exploitation</h2>
            <p className="muted">
              {dash?.period_note || "Vue synchronisée"} • File locale en attente : <strong>{pendingSyncCount}</strong>
            </p>
            {dash ? (
              <div className="kpi-grid">
                {Object.entries(dash.metrics).map(([k, v]) => (
                  <div key={k} className="kpi-box">
                    <div className="muted">{k.replace(/_/g, " ")}</div>
                    <div className="kpi-val">{v}</div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="muted">Aucune donnée en cache hors ligne.</p>
            )}
          </div>

          <div className="grid-2">
            <div className="card">
              <h3>Répartition des campagnes ({campaigns.length})</h3>
              {cropEntries.length === 0 ? (
                <p className="muted">Ouvrez des campagnes (Maïs, Arachide, Tomate...) pour voir la répartition réelle.</p>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
                  <svg viewBox="0 0 220 120" style={{ width: "100%", maxWidth: 250 }}>
                    <path d="M 20 105 A 90 90 0 0 1 200 105" fill="none" stroke="#e2e8f0" strokeWidth="18" strokeLinecap="round" />
                    {(() => {
                      let offset = 0;
                      const arcLen = Math.PI * 90;
                      return cropEntries.map(([name, count], idx) => {
                        const seg = (count / totalCamps) * arcLen;
                        const el = (
                          <path
                            key={name}
                            d="M 20 105 A 90 90 0 0 1 200 105"
                            fill="none"
                            stroke={GAUGE_COLORS[idx % GAUGE_COLORS.length]}
                            strokeWidth="18"
                            strokeDasharray={`${seg} ${arcLen}`}
                            strokeDashoffset={-offset}
                          />
                        );
                        offset += seg;
                        return el;
                      });
                    })()}
                    <text x="110" y="92" textAnchor="middle" fontSize="22" fontWeight="800" fill="#14532d">
                      {campaigns.length}
                    </text>
                    <text x="110" y="109" textAnchor="middle" fontSize="11" fill="#475569">
                      campagne(s)
                    </text>
                  </svg>
                  <div style={{ display: "flex", gap: 10, flexWrap: "wrap", justifyContent: "center", marginTop: 6 }}>
                    {cropEntries.map(([name, count], idx) => (
                      <span key={name} className="badge" style={{ background: "#f8fafc", border: `2px solid ${GAUGE_COLORS[idx % GAUGE_COLORS.length]}` }}>
                        {name} : {Math.round((count / totalCamps) * 100)} % ({count})
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>

            <div className="card">
              <h3>Gestionnaire de tâches agricoles</h3>
              {farms.length > 0 && (
                <form onSubmit={handleAddTask} style={{ marginBottom: 10 }}>
                  <div className="field">
                    <input
                      type="text"
                      required
                      placeholder="Ex. Désherbage maïs, contrôle arrosage..."
                      value={taskTitle}
                      onChange={(e) => setTaskTitle(e.target.value)}
                    />
                  </div>
                  <div className="grid-2">
                    <div className="field">
                      <input type="date" required value={taskDue} onChange={(e) => setTaskDue(e.target.value)} />
                    </div>
                    <div className="field">
                      <select value={taskPriority} onChange={(e) => setTaskPriority(e.target.value as "low" | "medium" | "high")}>
                        <option value="low">Priorité basse</option>
                        <option value="medium">Priorité moyenne</option>
                        <option value="high">Priorité haute</option>
                      </select>
                    </div>
                  </div>
                  <button className="btn btn-primary" type="submit">+ Ajouter la tâche {isOnline ? "" : "(hors ligne)"}</button>
                </form>
              )}

              {tasks.length === 0 ? (
                <p className="muted">Aucune tâche planifiée.</p>
              ) : (
                tasks.slice(0, 6).map((t) => (
                  <div key={t.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, borderTop: "1px solid #e2e8f0", padding: "7px 0" }}>
                    <div>
                      <strong style={{ textDecoration: t.status === "done" ? "line-through" : "none" }}>{t.title}</strong>
                      <div className="muted">Échéance : {t.due_date} • {t.assigned_to_name || "—"}</div>
                    </div>
                    <button
                      type="button"
                      className={`btn ${t.status === "done" ? "btn-secondary" : "btn-primary"}`}
                      style={{ minHeight: 34, padding: "4px 10px" }}
                      onClick={() => void handleToggleTask(t)}
                    >
                      {t.status === "done" ? "Fait ✓" : "Terminer"}
                    </button>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="card">
            <h3>Centre de notifications & Alertes</h3>
            {notifs.length === 0 ? (
              <p className="muted">Aucune notification pour le moment.</p>
            ) : (
              notifs.slice(0, 5).map((n) => (
                <div key={n.id} className="chat-msg" style={{ opacity: n.is_read ? 0.72 : 1 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 6 }}>
                    <strong>{n.title}</strong>
                    {!n.is_read && (
                      <button type="button" className="btn btn-secondary" style={{ minHeight: 32, padding: "4px 10px" }} onClick={() => void markRead(n.id)}>
                        Marquer lu
                      </button>
                    )}
                  </div>
                  <div>{n.message}</div>
                  <div className="muted">Source : {n.source_label} • {n.created_at.slice(0, 16).replace("T", " ")}</div>
                </div>
              ))
            )}
          </div>
        </>
      )}

      {/* Carte Météo Agricole & Diffusion Rurale Africaine (Graphique 7j + SMS / WhatsApp + Audio) */}
      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8, alignItems: "center" }}>
          <h2 style={{ marginBottom: 0 }}>Météo Agricole, Fenêtres Terrain & Diffusion SMS/Audio — Tchad</h2>
          {weather && todayForecast && (
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              {canSpeak() && (
                <>
                  <button type="button" className="btn btn-accent" onClick={speakWeather}>Écouter bulletin</button>
                  <button type="button" className="btn btn-secondary" onClick={stopSpeaking}>Stop</button>
                </>
              )}
              <button type="button" className="btn btn-secondary" onClick={() => void handleCopySms()}>
                Copier SMS léger
              </button>
              <a
                className="btn btn-primary"
                style={{ textDecoration: "none", display: "inline-flex", alignItems: "center" }}
                href={`https://wa.me/?text=${encodeURIComponent(buildSmsBulletin())}`}
                target="_blank"
                rel="noreferrer"
              >
                Partager WhatsApp
              </a>
            </div>
          )}
        </div>

        <div className="grid-2" style={{ alignItems: "end", marginTop: 10 }}>
          <div className="field">
            <label htmlFor="weather-loc">Chef-lieu de référence (10 bassins Tchad)</label>
            <select id="weather-loc" value={locality} onChange={(e) => setLocality(e.target.value)}>
              {LOCALITIES.map((l) => <option key={l.code} value={l.code}>{l.name}</option>)}
            </select>
          </div>
          <div className="field">
            <button type="button" className="btn btn-secondary" onClick={() => void loadData(locality)} disabled={!isOnline}>
              Actualiser la météo
            </button>
          </div>
        </div>

        {!weather ? (
          <div className="banner banner-offline">Météo indisponible hors ligne pour cette localité.</div>
        ) : weather.status === "unavailable" ? (
          <div className="banner banner-safety">{weather.message}</div>
        ) : (
          <>
            {weather.is_stale && (
              <div className="banner banner-safety"><strong>Cache / Périmé :</strong> {weather.stale_warning}</div>
            )}

            {todayForecast && (
              <div className="kpi-grid" style={{ marginBottom: 12 }}>
                <div className="kpi-box">
                  <div className="muted">Température aujourd'hui</div>
                  <div className="kpi-val">{todayForecast.temp_max_c ?? "—"}° / {todayForecast.temp_min_c ?? "—"}°C</div>
                </div>
                <div className="kpi-box">
                  <div className="muted">Pluie prévue</div>
                  <div className="kpi-val">{todayForecast.precipitation_mm_forecast ?? "—"} mm</div>
                  <div className="muted">Probabilité : {todayForecast.precipitation_prob_pct ?? "—"} %</div>
                </div>
                <div className="kpi-box">
                  <div className="muted">Vent max / Humidité</div>
                  <div className="kpi-val" style={{ fontSize: "1.25rem" }}>
                    {todayForecast.wind_max_kmh ?? "—"} km/h • {todayForecast.humidity_mean_pct ?? "—"} %
                  </div>
                </div>
                <div className="kpi-box">
                  <div className="muted">Fenêtre d'intervention</div>
                  <span className={`badge ${getFieldWindowAdvice(todayForecast).cls}`}>
                    {getFieldWindowAdvice(todayForecast).label}
                  </span>
                </div>
              </div>
            )}

            {renderForecastChart(weather.daily_forecast)}

            <p className="muted">
              <strong>Source :</strong> {weather.source_name} • <strong>Fuseau :</strong> {weather.timezone} • <strong>Collecte :</strong> {weather.fetched_at_utc || "—"}
              <br /><strong>Limite :</strong> {weather.resolution_note}
            </p>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr><th>Date</th><th>T° min / max</th><th>Pluie prévue</th><th>Probabilité</th><th>Vent max</th><th>Fenêtre terrain</th></tr>
                </thead>
                <tbody>
                  {weather.daily_forecast.map((d) => {
                    const adv = getFieldWindowAdvice(d);
                    return (
                      <tr key={d.date}>
                        <td>{d.date}</td>
                        <td>{d.temp_min_c ?? "—"} °C / {d.temp_max_c ?? "—"} °C</td>
                        <td>{d.precipitation_mm_forecast ?? "—"} mm</td>
                        <td>{d.precipitation_prob_pct ?? "—"} %</td>
                        <td>{d.wind_max_kmh ?? "—"} km/h</td>
                        <td><span className={`badge ${adv.cls}`}>{adv.label}</span></td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>
    </div>
  );
};

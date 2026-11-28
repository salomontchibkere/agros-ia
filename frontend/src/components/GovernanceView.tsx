import React, { useEffect, useState } from "react";
import { apiRequest, AuthSession } from "../lib/api";

interface ConsentItem {
  consent_type: string;
  granted: boolean;
  granted_at: string;
}

interface MediaRef {
  id: string;
  size_bytes: number;
}

interface ClipRef {
  id: string;
  media_kind: "video" | "audio";
  size_bytes: number;
}

interface ReviewQueueItem {
  id: string;
  observed_at: string;
  plant_part: string;
  symptoms: string[];
  extent?: string;
  evolution?: string;
  description?: string | null;
  media?: MediaRef[];
}

interface HypothesisDraft {
  category: string;
  label: string;
  rationale: string;
}

/**
 * SCR-10 (Profil & Consentements), SCR-11 (Poste de travail Agronome multimodal & multi-hypothèses) & SCR-12 (Audit Admin).
 */
export const GovernanceView: React.FC<{
  session: AuthSession;
  isOnline: boolean;
  onLogout: (allDevices: boolean) => void;
}> = ({ session, isOnline, onLogout }) => {
  const [consents, setConsents] = useState<Record<string, ConsentItem>>({});
  const [queue, setQueue] = useState<ReviewQueueItem[]>([]);
  const [selectedObsId, setSelectedObsId] = useState("");
  const [obsClips, setObsClips] = useState<ClipRef[]>([]);
  const [signedUrls, setSignedUrls] = useState<Record<string, string>>({});
  const [quickTeleMsg, setQuickTeleMsg] = useState("");

  const [org, setOrg] = useState(session.user.organization || "");
  const [hypotheses, setHypotheses] = useState<HypothesisDraft[]>([
    { category: "stress_hydrique", label: "", rationale: "" },
  ]);
  const [missingData, setMissingData] = useState("");
  const [uncertainty, setUncertainty] = useState("elevee");
  const [guidance, setGuidance] = useState("");
  const [limits, setLimits] = useState("Avis établi à distance sur déclaration/médias ; ne remplace pas une visite au champ.");
  const [adminUsers, setAdminUsers] = useState<Array<{ id: string; full_name: string; email?: string | null; phone?: string | null; role: string; is_active: boolean; created_at: string }>>([]);
  const [adminIncidents, setAdminIncidents] = useState<Array<{ id: string; category: string; severity: string; description: string; status: string; created_at: string }>>([]);
  const [auditLogs, setAuditLogs] = useState<Array<{ id: number; action: string; resource_type: string; justification?: string; created_at: string }>>([]);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAdminData = () => {
    if (session.user.role !== "admin" || !isOnline) return;
    apiRequest<Array<{ id: string; full_name: string; email?: string | null; phone?: string | null; role: string; is_active: boolean; created_at: string }>>("/admin/users?limit=100", {}, session.access_token)
      .then(setAdminUsers)
      .catch(() => {});
    apiRequest<Array<{ id: string; category: string; severity: string; description: string; status: string; created_at: string }>>("/incidents", {}, session.access_token)
      .then(setAdminIncidents)
      .catch(() => {});
    apiRequest<Array<{ id: number; action: string; resource_type: string; justification?: string; created_at: string }>>("/admin/audit-logs?limit=35", {}, session.access_token)
      .then(setAuditLogs)
      .catch(() => {});
  };

  const loadQueue = () => {
    if (session.user.role !== "agronome" || !isOnline) return;
    apiRequest<ReviewQueueItem[]>("/reviews/queue", {}, session.access_token)
      .then((q) => {
        setQueue(q);
        if (q.length > 0 && !selectedObsId) setSelectedObsId(q[0].id);
      })
      .catch(() => {});
  };

  useEffect(() => {
    if (!isOnline) return;
    apiRequest<{ consents: Record<string, ConsentItem> }>("/me", {}, session.access_token)
      .then((res) => setConsents(res.consents))
      .catch(() => {});

    loadQueue();
    loadAdminData();
  }, [isOnline, session.access_token, session.user.role]);

  const handleChangeUserRole = async (userId: string, newRole: string) => {
    const justification = window.prompt(`Justification auditée pour passer ce compte au rôle '${newRole}' :`, "Attribution rôle par administrateur");
    if (!justification || justification.trim().length < 5) return;
    setError(null);
    try {
      await apiRequest(
        `/admin/users/${userId}/role`,
        { method: "POST", body: JSON.stringify({ role: newRole, justification: justification.trim() }) },
        session.access_token
      );
      setFeedback(`Rôle mis à jour vers '${newRole}' et enregistré dans le journal d'audit.`);
      loadAdminData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur changement de rôle.");
    }
  };

  const handleToggleUserStatus = async (userId: string, nextActive: boolean) => {
    setError(null);
    try {
      await apiRequest(
        `/admin/users/${userId}/status?is_active=${nextActive}&justification=${encodeURIComponent(nextActive ? "Réactivation compte" : "Suspension compte")}`,
        { method: "PATCH" },
        session.access_token
      );
      setFeedback(`Statut du compte mis à jour (${nextActive ? "actif" : "suspendu"}).`);
      loadAdminData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur mise à jour statut.");
    }
  };

  const handleIncidentStatus = async (incId: string, nextStatus: string) => {
    setError(null);
    try {
      await apiRequest(`/admin/incidents/${incId}?new_status=${encodeURIComponent(nextStatus)}`, { method: "PATCH" }, session.access_token);
      setFeedback(`Incident passé en statut '${nextStatus}'.`);
      loadAdminData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur mise à jour incident.");
    }
  };

  useEffect(() => {
    if (!selectedObsId || session.user.role !== "agronome" || !isOnline) {
      setObsClips([]);
      return;
    }
    apiRequest<ClipRef[]>(`/observations/${selectedObsId}/clips`, {}, session.access_token)
      .then(setObsClips)
      .catch(() => setObsClips([]));
  }, [selectedObsId, isOnline, session.access_token, session.user.role]);

  const toggleConsent = async (consentType: string, currentGranted: boolean) => {
    setError(null);
    setFeedback(null);
    try {
      await apiRequest(
        "/me/consents",
        { method: "POST", body: JSON.stringify({ consent_type: consentType, granted: !currentGranted }) },
        session.access_token
      );
      const res = await apiRequest<{ consents: Record<string, ConsentItem> }>("/me", {}, session.access_token);
      setConsents(res.consents);
      setFeedback(`Consentement '${consentType}' mis à jour.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur mise à jour consentement.");
    }
  };

  const openSignedPhoto = async (mediaId: string) => {
    try {
      const r = await apiRequest<{ url: string }>(`/media/${mediaId}/signed-url?variant=original`, {}, session.access_token);
      setSignedUrls((prev) => ({ ...prev, [`p:${mediaId}`]: r.url }));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible de charger la photo.");
    }
  };

  const openSignedClip = async (clipId: string) => {
    try {
      const r = await apiRequest<{ url: string }>(`/clips/${clipId}/signed-url`, {}, session.access_token);
      setSignedUrls((prev) => ({ ...prev, [`c:${clipId}`]: r.url }));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible de charger le clip.");
    }
  };

  const handleQuickTeleMsg = async () => {
    if (!selectedObsId || quickTeleMsg.trim().length < 3) return;
    try {
      await apiRequest(
        `/observations/${selectedObsId}/messages`,
        { method: "POST", body: JSON.stringify({ channel_mode: "distance", message_type: "question", body: quickTeleMsg.trim() }) },
        session.access_token
      );
      setQuickTeleMsg("");
      setFeedback("Question / précision envoyée au producteur dans le fil de télé-conseil.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur envoi message.");
    }
  };

  const updateHypothesis = (idx: number, field: keyof HypothesisDraft, val: string) => {
    setHypotheses((prev) => prev.map((h, i) => (i === idx ? { ...h, [field]: val } : h)));
  };

  const handlePublishReview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedObsId) return;
    setError(null);
    setFeedback(null);
    const validHyps = hypotheses.filter((h) => h.label.trim() && h.rationale.trim());
    if (validHyps.length === 0) {
      setError("Saisissez au moins une hypothèse différentielle complète.");
      return;
    }
    try {
      await apiRequest(
        `/observations/${selectedObsId}/reviews`,
        {
          method: "POST",
          body: JSON.stringify({
            organization: org,
            differential_hypotheses: validHyps,
            missing_data: missingData,
            uncertainty_level: uncertainty,
            prudent_guidance: guidance,
            limits_statement: limits,
          }),
        },
        session.access_token
      );
      setFeedback("Revue agronomique signée, publiée et notifiée automatiquement au producteur.");
      setHypotheses([{ category: "stress_hydrique", label: "", rationale: "" }]);
      setMissingData("");
      setGuidance("");
      loadQueue();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur publication revue.");
    }
  };

  const selectedObs = queue.find((q) => q.id === selectedObsId);

  return (
    <div>
      {feedback && <div className="banner banner-ok">{feedback}</div>}
      {error && <div className="banner banner-error">{error}</div>}

      <div className="card">
        <h2>Profil, Confidentialité & Consentements (SCR-10)</h2>
        <p>
          <strong>{session.user.full_name}</strong> — Rôle : <span className="badge badge-online">{session.user.role}</span> ({session.user.country_code})
        </p>
        <div className="grid-2">
          {[
            { key: "photo_storage", label: "Stockage photos, vidéos & notes vocales (EXIF GPS retiré)" },
            { key: "gps_location", label: "Localisation GPS & Audit polygone de parcelle" },
            { key: "expert_review", label: "Soumission volontaire vers un agronome" },
            { key: "coop_sharing", label: "Partage révocable avec une coopérative" },
          ].map((item) => {
            const granted = Boolean(consents[item.key]?.granted);
            return (
              <div key={item.key} className="card" style={{ marginBottom: 0 }}>
                <strong>{item.label}</strong>
                <div className="muted" style={{ marginTop: 2 }}>Statut : {granted ? "Autorisé ✓" : "Désactivé"}</div>
                <div style={{ marginTop: 6 }}>
                  <button type="button" className="btn btn-secondary" disabled={!isOnline} onClick={() => void toggleConsent(item.key, granted)}>
                    {granted ? "Révoquer" : "Autoriser"}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
        <div style={{ display: "flex", gap: 8, marginTop: 12, flexWrap: "wrap" }}>
          <button type="button" className="btn btn-secondary" onClick={() => onLogout(false)}>
            Déconnexion (cet appareil)
          </button>
          <button type="button" className="btn btn-danger" onClick={() => onLogout(true)}>
            Révoquer toutes mes sessions
          </button>
        </div>
      </div>

      {session.user.role === "agronome" && (
        <div className="card">
          <h2>Poste de travail Agronome — File de revue multimodale (SCR-11)</h2>
          {queue.length === 0 ? (
            <p className="muted">Aucune observation soumise avec consentement pour le moment.</p>
          ) : (
            <>
              <div className="field">
                <label htmlFor="rev-obs">Dossier soumis ({queue.length} disponible(s))</label>
                <select id="rev-obs" value={selectedObsId} onChange={(e) => setSelectedObsId(e.target.value)}>
                  {queue.map((q) => (
                    <option key={q.id} value={q.id}>{q.observed_at} — {q.plant_part} ({q.symptoms.join(", ") || "sans symptôme coché"})</option>
                  ))}
                </select>
              </div>

              {/* Aperçu complet du dossier terrain + Médias signés */}
              {selectedObs && (
                <div className="card" style={{ background: "#f8fafc" }}>
                  <strong>Dossier terrain : {selectedObs.observed_at} — {selectedObs.plant_part}</strong>
                  <div className="muted" style={{ margin: "4px 0" }}>
                    Symptômes : {selectedObs.symptoms.join(", ") || "—"} • Étendue : {selectedObs.extent || "—"} • Évolution : {selectedObs.evolution || "—"}
                  </div>
                  {selectedObs.description && <p style={{ margin: "6px 0" }}>{selectedObs.description}</p>}

                  <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 8 }}>
                    {(selectedObs.media || []).map((m, i) =>
                      signedUrls[`p:${m.id}`] ? (
                        <img key={m.id} src={signedUrls[`p:${m.id}`]} alt={`Photo ${i + 1}`} style={{ maxWidth: 220, borderRadius: 8 }} />
                      ) : (
                        <button key={m.id} type="button" className="btn btn-secondary" style={{ minHeight: 36 }} onClick={() => void openSignedPhoto(m.id)}>
                          Voir photo #{i + 1} ({Math.round(m.size_bytes / 1024)} Ko)
                        </button>
                      )
                    )}
                    {obsClips.map((c, i) =>
                      signedUrls[`c:${c.id}`] ? (
                        c.media_kind === "video" ? (
                          <video key={c.id} src={signedUrls[`c:${c.id}`]} controls playsInline style={{ maxWidth: 260, borderRadius: 8 }} />
                        ) : (
                          <audio key={c.id} src={signedUrls[`c:${c.id}`]} controls />
                        )
                      ) : (
                        <button key={c.id} type="button" className="btn btn-secondary" style={{ minHeight: 36 }} onClick={() => void openSignedClip(c.id)}>
                          {c.media_kind === "video" ? `Lire vidéo #${i + 1}` : `Écouter note vocale #${i + 1}`}
                        </button>
                      )
                    )}
                  </div>

                  {/* Demander une précision rapide avant de publier */}
                  <div style={{ display: "flex", gap: 6, marginTop: 10 }}>
                    <input
                      type="text"
                      placeholder="Demander une précision ou une autre photo au producteur..."
                      value={quickTeleMsg}
                      onChange={(e) => setQuickTeleMsg(e.target.value)}
                      style={{ flex: 1, minHeight: 38, padding: "6px 10px", borderRadius: 8, border: "1px solid #94a3b8" }}
                    />
                    <button type="button" className="btn btn-accent" style={{ minHeight: 38 }} onClick={() => void handleQuickTeleMsg()}>
                      Envoyer question
                    </button>
                  </div>
                </div>
              )}

              <form onSubmit={handlePublishReview}>
                <div className="grid-2">
                  <div className="field">
                    <label htmlFor="rev-org">Organisme / Structure</label>
                    <input id="rev-org" type="text" required value={org} onChange={(e) => setOrg(e.target.value)} />
                  </div>
                  <div className="field">
                    <label htmlFor="rev-unc">Niveau d'incertitude global</label>
                    <select id="rev-unc" value={uncertainty} onChange={(e) => setUncertainty(e.target.value)}>
                      <option value="elevee">Élevée</option>
                      <option value="moderee">Modérée</option>
                      <option value="faible">Faible</option>
                    </select>
                  </div>
                </div>

                {hypotheses.map((h, idx) => (
                  <div key={idx} className="card" style={{ background: "#f8fafc", marginBottom: 10 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
                      <strong>Hypothèse différentielle #{idx + 1}</strong>
                      {hypotheses.length > 1 && (
                        <button
                          type="button"
                          className="btn btn-secondary"
                          style={{ minHeight: 30, padding: "2px 8px", fontSize: "0.8rem" }}
                          onClick={() => setHypotheses((prev) => prev.filter((_, i) => i !== idx))}
                        >
                          Retirer
                        </button>
                      )}
                    </div>
                    <div className="grid-2">
                      <div className="field">
                        <label>Catégorie</label>
                        <select value={h.category} onChange={(e) => updateHypothesis(idx, "category", e.target.value)}>
                          <option value="stress_hydrique">Stress hydrique</option>
                          <option value="chaleur">Chaleur</option>
                          <option value="ravageur">Ravageur</option>
                          <option value="maladie">Maladie</option>
                          <option value="carence">Carence</option>
                          <option value="dommage_mecanique">Dommage mécanique</option>
                        </select>
                      </div>
                      <div className="field">
                        <label>Intitulé de la piste</label>
                        <input type="text" required value={h.label} onChange={(e) => updateHypothesis(idx, "label", e.target.value)} />
                      </div>
                    </div>
                    <div className="field">
                      <label>Justification / éléments observés</label>
                      <textarea rows={2} required value={h.rationale} onChange={(e) => updateHypothesis(idx, "rationale", e.target.value)} />
                    </div>
                  </div>
                ))}

                {hypotheses.length < 4 && (
                  <button
                    type="button"
                    className="btn btn-secondary"
                    style={{ marginBottom: 12 }}
                    onClick={() => setHypotheses((prev) => [...prev, { category: "carence", label: "", rationale: "" }])}
                  >
                    + Ajouter une hypothèse différentielle
                  </button>
                )}

                <div className="field">
                  <label htmlFor="rev-miss">Données manquantes</label>
                  <textarea id="rev-miss" rows={2} required value={missingData} onChange={(e) => setMissingData(e.target.value)} />
                </div>
                <div className="field">
                  <label htmlFor="rev-guid">Conduite prudente (sans prescription chimique non validée)</label>
                  <textarea id="rev-guid" rows={2} required value={guidance} onChange={(e) => setGuidance(e.target.value)} />
                </div>
                <div className="field">
                  <label htmlFor="rev-lim">Limites d'application</label>
                  <textarea id="rev-lim" rows={2} required value={limits} onChange={(e) => setLimits(e.target.value)} />
                </div>
                <button className="btn btn-primary" type="submit">Publier la revue signée (notifie le producteur)</button>
              </form>
            </>
          )}
        </div>
      )}

      {session.user.role === "admin" && (
        <>
          <div className="card">
            <h2>Console Administration — Gestion des Utilisateurs & Rôles ({adminUsers.length})</h2>
            <p className="muted">Gérez les comptes, attribuez les rôles (Producteur, Agent, Agronome, Coopérative, Admin) avec traçabilité complète dans le journal d'audit.</p>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Nom</th>
                    <th>Email / Tél</th>
                    <th>Rôle</th>
                    <th>Statut</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {adminUsers.map((u) => (
                    <tr key={u.id}>
                      <td><strong>{u.full_name}</strong></td>
                      <td>{u.email || u.phone || "—"}</td>
                      <td>
                        <select
                          value={u.role}
                          disabled={u.id === session.user.id}
                          onChange={(e) => void handleChangeUserRole(u.id, e.target.value)}
                          style={{ minHeight: 34, padding: "4px 8px", borderRadius: 8, border: "1px solid #cbd3cc" }}
                        >
                          <option value="producteur">producteur</option>
                          <option value="agent">agent</option>
                          <option value="agronome">agronome</option>
                          <option value="coop_admin">coop_admin</option>
                          <option value="admin">admin</option>
                        </select>
                      </td>
                      <td>
                        <span className={`badge ${u.is_active ? "badge-online" : "badge-danger"}`}>
                          {u.is_active ? "Actif" : "Suspendu"}
                        </span>
                      </td>
                      <td>
                        {u.id !== session.user.id ? (
                          <button
                            type="button"
                            className="btn btn-secondary"
                            style={{ minHeight: 32, padding: "4px 10px", fontSize: "0.82rem" }}
                            onClick={() => void handleToggleUserStatus(u.id, !u.is_active)}
                          >
                            {u.is_active ? "Suspendre" : "Réactiver"}
                          </button>
                        ) : (
                          <span className="muted">Votre compte</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="card">
            <h2>Signalements & Incidents Sécurité ({adminIncidents.length})</h2>
            {adminIncidents.length === 0 ? (
              <p className="muted">Aucun signalement d'incident enregistré.</p>
            ) : (
              adminIncidents.map((inc) => (
                <div key={inc.id} className="chat-msg">
                  <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 6 }}>
                    <strong>[{inc.category}] Gravité : {inc.severity}</strong>
                    <span className={`badge ${inc.status === "resolved" || inc.status === "closed" ? "badge-online" : "badge-warn"}`}>{inc.status}</span>
                  </div>
                  <p style={{ margin: "4px 0" }}>{inc.description}</p>
                  <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                    {["triaged", "resolved", "closed"].map((st) => (
                      <button
                        key={st}
                        type="button"
                        className="btn btn-secondary"
                        style={{ minHeight: 30, padding: "2px 8px", fontSize: "0.78rem" }}
                        onClick={() => void handleIncidentStatus(inc.id, st)}
                      >
                        Marquer {st}
                      </button>
                    ))}
                  </div>
                </div>
              ))
            )}
          </div>

          <div className="card">
            <h2>Journal d'audit Administration (SCR-12)</h2>
            <p className="muted">Accès technique uniquement — traçabilité complète des actions sensibles.</p>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Action</th>
                    <th>Ressource</th>
                    <th>Justification</th>
                  </tr>
                </thead>
                <tbody>
                  {auditLogs.map((l) => (
                    <tr key={l.id}>
                      <td>{l.created_at.slice(0, 19).replace("T", " ")}</td>
                      <td>{l.action}</td>
                      <td>{l.resource_type}</td>
                      <td>{l.justification || "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

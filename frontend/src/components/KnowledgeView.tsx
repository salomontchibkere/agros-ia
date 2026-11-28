import React, { useEffect, useState } from "react";
import { apiRequest } from "../lib/api";

interface Article {
  id: string;
  zone_agroecologique: string;
  crop_name: string;
  local_names: string[];
  stage: string;
  topic: string;
  title: string;
  summary: string;
  content_markdown: string;
  alert_signs: string[];
  sources: string;
  organization: string;
  status: string;
  validated_at?: string | null;
}

/**
 * Module Bibliothèque de connaissances & Fiches culturales validées (Sections 21, 67, 69).
 */
export const KnowledgeView: React.FC<{ token: string; role: string; isOnline: boolean }> = ({
  token,
  role,
  isOnline,
}) => {
  const [articles, setArticles] = useState<Article[]>([]);
  const [q, setQ] = useState("");
  const [title, setTitle] = useState("");
  const [cropName, setCropName] = useState("Tomate");
  const [zone, setZone] = useState("Zone sahélienne (Tchad)");
  const [topic, setTopic] = useState("Bonnes pratiques");
  const [summary, setSummary] = useState("");
  const [content, setContent] = useState("");
  const [sources, setSources] = useState("");
  const [org, setOrg] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async (search: string) => {
    if (!isOnline) return;
    const includeDrafts = role === "agronome" || role === "admin" ? "&include_drafts=true" : "";
    const qs = search ? `?q=${encodeURIComponent(search)}${includeDrafts}` : `?${includeDrafts.replace(/^&/, "")}`;
    try {
      const list = await apiRequest<Article[]>(`/knowledge${qs === "?" ? "" : qs}`, {}, token);
      setArticles(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur chargement bibliothèque.");
    }
  };

  useEffect(() => {
    void load(q);
  }, [isOnline]);

  const handleCreateDraft = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setFeedback(null);
    try {
      await apiRequest(
        "/knowledge",
        {
          method: "POST",
          body: JSON.stringify({
            zone_agroecologique: zone,
            crop_name: cropName,
            topic,
            title,
            summary,
            content_markdown: content,
            sources,
            organization: org,
          }),
        },
        token
      );
      setTitle("");
      setSummary("");
      setContent("");
      setFeedback("Brouillon enregistré. Il restera invisible aux producteurs tant qu'un agronome ne le publie pas.");
      await load(q);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur création fiche.");
    }
  };

  const handlePublish = async (id: string) => {
    setError(null);
    try {
      await apiRequest(`/knowledge/${id}/publish`, { method: "POST" }, token);
      setFeedback("Fiche validée et publiée.");
      await load(q);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur publication.");
    }
  };

  const handleRetract = async (id: string) => {
    const reason = window.prompt("Motif du retrait de la fiche (min 5 caractères) :");
    if (!reason || reason.trim().length < 5) return;
    try {
      await apiRequest(`/knowledge/${id}/retract`, { method: "POST", body: JSON.stringify({ reason: reason.trim() }) }, token);
      setFeedback("Fiche retirée.");
      await load(q);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur retrait.");
    }
  };

  return (
    <div>
      {feedback && <div className="banner banner-ok">{feedback}</div>}
      {error && <div className="banner banner-error">{error}</div>}

      <div className="card">
        <h2>Bibliothèque agricole sourcée — Tchad</h2>
        <p className="muted">
          Seules les fiches sourcées, datées et validées par un agronome sont visibles aux producteurs. Aucun calendrier n'est présenté comme universel.
        </p>
        <div className="grid-2" style={{ alignItems: "end" }}>
          <div className="field">
            <label htmlFor="kb-q">Rechercher (culture, symptôme, sujet)</label>
            <input id="kb-q" type="text" value={q} onChange={(e) => setQ(e.target.value)} placeholder="ex. Tomate, Sorgho, semis..." />
          </div>
          <div className="field">
            <button type="button" className="btn btn-primary" onClick={() => void load(q)} disabled={!isOnline}>
              Rechercher
            </button>
          </div>
        </div>
      </div>

      {articles.length === 0 ? (
        <div className="card"><p className="muted">Aucune fiche publiée ne correspond à cette recherche.</p></div>
      ) : (
        articles.map((a) => (
          <div key={a.id} className="card">
            <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 6 }}>
              <h3 style={{ marginBottom: 4 }}>{a.title}</h3>
              <span className={`badge ${a.status === "published" ? "badge-online" : a.status === "retracted" ? "badge-danger" : "badge-warn"}`}>
                {a.status}
              </span>
            </div>
            <div className="muted">
              <strong>Culture :</strong> {a.crop_name} • <strong>Zone :</strong> {a.zone_agroecologique} • <strong>Organisme :</strong> {a.organization}
            </div>
            <p>{a.summary}</p>
            <pre style={{ whiteSpace: "pre-wrap", fontFamily: "inherit", background: "#f8fafc", padding: 10, borderRadius: 8 }}>
              {a.content_markdown}
            </pre>
            {a.alert_signs.length > 0 && (
              <p className="muted"><strong>Signes d'alerte :</strong> {a.alert_signs.join(" • ")}</p>
            )}
            <div className="muted"><strong>Sources :</strong> {a.sources}</div>
            {(role === "agronome" || role === "admin") && (
              <div style={{ display: "flex", gap: 8, marginTop: 10 }}>
                {role === "agronome" && a.status !== "published" && (
                  <button type="button" className="btn btn-primary" onClick={() => void handlePublish(a.id)}>
                    Valider & Publier
                  </button>
                )}
                {a.status === "published" && (
                  <button type="button" className="btn btn-danger" onClick={() => void handleRetract(a.id)}>
                    Retirer la fiche
                  </button>
                )}
              </div>
            )}
          </div>
        ))
      )}

      {(role === "agronome" || role === "admin") && (
        <div className="card">
          <h3>Rédiger une nouvelle fiche culturale (Brouillon)</h3>
          <form onSubmit={handleCreateDraft}>
            <div className="grid-2">
              <div className="field">
                <label>Culture</label>
                <input type="text" required value={cropName} onChange={(e) => setCropName(e.target.value)} />
              </div>
              <div className="field">
                <label>Zone agroécologique (Tchad)</label>
                <input type="text" required value={zone} onChange={(e) => setZone(e.target.value)} />
              </div>
            </div>
            <div className="grid-2">
              <div className="field">
                <label>Sujet</label>
                <input type="text" required value={topic} onChange={(e) => setTopic(e.target.value)} />
              </div>
              <div className="field">
                <label>Organisme validateur</label>
                <input type="text" required value={org} onChange={(e) => setOrg(e.target.value)} />
              </div>
            </div>
            <div className="field">
              <label>Titre</label>
              <input type="text" required value={title} onChange={(e) => setTitle(e.target.value)} />
            </div>
            <div className="field">
              <label>Résumé</label>
              <textarea rows={2} required value={summary} onChange={(e) => setSummary(e.target.value)} />
            </div>
            <div className="field">
              <label>Contenu détaillé</label>
              <textarea rows={4} required value={content} onChange={(e) => setContent(e.target.value)} />
            </div>
            <div className="field">
              <label>Sources documentaires obligatoires</label>
              <input type="text" required value={sources} onChange={(e) => setSources(e.target.value)} />
            </div>
            <button className="btn btn-primary" type="submit">Créer le brouillon</button>
          </form>
        </div>
      )}
    </div>
  );
};


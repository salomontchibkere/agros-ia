import React, { useEffect, useRef, useState } from "react";
import { fr } from "../i18n/fr";
import { AppLang } from "../i18n/translations";
import { apiRequest } from "../lib/api";
import { ProcessedImage, processObservationPhoto } from "../lib/imageUtils";
import { enqueueOperation, generateUuid } from "../lib/offlineDb";
import { canSpeak, speakText, stopSpeaking } from "../lib/voiceUtils";

interface CampaignRef {
  id: string;
  crop_name: string;
}

interface MediaAssetRef {
  id: string;
  mime_type: string;
  size_bytes: number;
  width_px: number;
  height_px: number;
  exif_stripped: boolean;
}

interface ClipRef {
  id: string;
  observation_id: string;
  media_kind: "video" | "audio";
  mime_type: string;
  size_bytes: number;
  duration_seconds?: number | null;
  created_at: string;
}

interface TeleMsg {
  id: string;
  author_role: string;
  channel_mode: string;
  message_type: string;
  body: string;
  created_at: string;
}

interface PreAnalysisResult {
  experimental: boolean;
  decision: string;
  abstention: boolean;
  calibrated_probability: boolean;
  model_version: string;
  crop_declared?: string;
  multimodal_inputs?: {
    has_photo: boolean;
    video_clips_count: number;
    audio_clips_count: number;
    symptoms_count: number;
  };
  quality_checks: {
    has_photo: boolean;
    passed?: boolean;
    width_px?: number;
    height_px?: number;
    mean_luminance?: number;
    contrast_stddev?: number;
    plant_tone_ratio?: number;
    issues?: string[];
  };
  differential_checklist: Array<{ category: string; hint: string }>;
  recommended_next_step: string;
  safety_warning: string;
}

interface ObservationItem {
  id: string;
  observed_at: string;
  plant_part: string;
  symptoms: string[];
  description?: string | null;
  extent: string;
  evolution: string;
  provenance: string;
  shared_for_review: boolean;
  safety_notice: string;
  agent_note?: string | null;
  media?: MediaAssetRef[];
  agronomist_reviews: Array<{
    id: string;
    organization: string;
    uncertainty_level: string;
    missing_data: string;
    prudent_guidance: string;
    limits_statement: string;
    differential_hypotheses: Array<{ category: string; label: string; rationale: string }>;
  }>;
}

const SYMPTOM_CHOICES = [
  "jaunissement",
  "taches_brunes",
  "enroulement",
  "fletrissement",
  "trous_feuilles",
  "insectes_visibles",
  "retard_croissance",
  "pourriture_collet",
  "moisissure_blanche",
];

/**
 * Module Multimodal v4.0 : Détection / Triage prudent par Photo + Caméra Live + Vidéo + Note Vocale/Dictée + Télé-conseil.
 */
export const ObservationsView: React.FC<{
  token: string;
  isOnline: boolean;
  lang?: AppLang;
  initialSymptoms?: string[];
  initialNote?: string;
  onOpenAtlas?: () => void;
  onQueueChanged: () => void;
}> = ({ token, isOnline, lang = "fr", initialSymptoms, initialNote, onOpenAtlas, onQueueChanged }) => {
  const [campaigns, setCampaigns] = useState<CampaignRef[]>([]);
  const [campaignId, setCampaignId] = useState("");
  const [observations, setObservations] = useState<ObservationItem[]>([]);
  const [clipsByObs, setClipsByObs] = useState<Record<string, ClipRef[]>>({});
  const [signedUrls, setSignedUrls] = useState<Record<string, string>>({});
  const [messagesByObs, setMessagesByObs] = useState<Record<string, TeleMsg[]>>({});
  const [draftMsgByObs, setDraftMsgByObs] = useState<Record<string, string>>({});
  const [channelByObs, setChannelByObs] = useState<Record<string, "distance" | "presentiel">>({});
  const [preAnalysisByObs, setPreAnalysisByObs] = useState<Record<string, PreAnalysisResult>>({});

  const [observedAt, setObservedAt] = useState(new Date().toISOString().slice(0, 10));
  const [plantPart, setPlantPart] = useState("feuille");
  const [symptoms, setSymptoms] = useState<string[]>(initialSymptoms || []);
  const [extent, setExtent] = useState("quelques_plants");
  const [evolution, setEvolution] = useState("inconnue");
  const [description, setDescription] = useState(initialNote || "");
  const [sharedForReview, setSharedForReview] = useState(true);

  useEffect(() => {
    if (initialSymptoms && initialSymptoms.length > 0) setSymptoms(initialSymptoms);
    if (initialNote) setDescription(initialNote);
  }, [initialSymptoms, initialNote]);

  // Photo + Vidéo + Audio
  const [photo, setPhoto] = useState<ProcessedImage | null>(null);
  const [photoPreviewUrl, setPhotoPreviewUrl] = useState<string | null>(null);
  const [videoFile, setVideoFile] = useState<File | null>(null);
  const [videoPreviewUrl, setVideoPreviewUrl] = useState<string | null>(null);
  const [videoDurationSec, setVideoDurationSec] = useState<number>(0);

  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [audioPreviewUrl, setAudioPreviewUrl] = useState<string | null>(null);
  const [audioDurationSec, setAudioDurationSec] = useState<number>(0);

  // Caméra live & Enregistreurs
  const liveVideoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const mediaRecRef = useRef<MediaRecorder | null>(null);
  const audioRecRef = useRef<MediaRecorder | null>(null);
  const recStartRef = useRef<number>(0);

  const [cameraOpen, setCameraOpen] = useState(false);
  const [recordingVideo, setRecordingVideo] = useState(false);
  const [recordingAudio, setRecordingAudio] = useState(false);
  const [dictating, setDictating] = useState(false);

  const [blurWarning, setBlurWarning] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const stopCamera = () => {
    if (mediaRecRef.current && mediaRecRef.current.state !== "inactive") {
      mediaRecRef.current.stop();
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    setRecordingVideo(false);
    setCameraOpen(false);
  };

  useEffect(() => {
    return () => {
      stopCamera();
      if (audioRecRef.current && audioRecRef.current.state !== "inactive") {
        audioRecRef.current.stop();
      }
    };
  }, []);

  useEffect(() => {
    if (!isOnline) return;
    apiRequest<{ campaigns: CampaignRef[] }>("/sync/pull", {}, token)
      .then((pull) => {
        setCampaigns(pull.campaigns);
        if (pull.campaigns.length > 0 && !campaignId) setCampaignId(pull.campaigns[0].id);
      })
      .catch(() => {});
  }, [isOnline]);

  const loadObservations = async (cid: string) => {
    if (!cid || !isOnline) return;
    try {
      const list = await apiRequest<ObservationItem[]>(`/campaigns/${cid}/observations`, {}, token);
      setObservations(list);
      const msgsMap: Record<string, TeleMsg[]> = {};
      const clipsMap: Record<string, ClipRef[]> = {};
      await Promise.all(
        list.map(async (o) => {
          const [mRes, cRes] = await Promise.all([
            apiRequest<TeleMsg[]>(`/observations/${o.id}/messages`, {}, token).catch(() => [] as TeleMsg[]),
            apiRequest<ClipRef[]>(`/observations/${o.id}/clips`, {}, token).catch(() => [] as ClipRef[]),
          ]);
          msgsMap[o.id] = mRes;
          clipsMap[o.id] = cRes;
        })
      );
      setMessagesByObs(msgsMap);
      setClipsByObs(clipsMap);
    } catch {
      // ignore offline
    }
  };

  useEffect(() => {
    void loadObservations(campaignId);
  }, [campaignId, isOnline]);

  const toggleSymptom = (s: string) => {
    setSymptoms((prev) => (prev.includes(s) ? prev.filter((x) => x !== s) : [...prev, s]));
  };

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    setError(null);
    setBlurWarning(null);
    const f = e.target.files?.[0];
    if (!f) {
      setPhoto(null);
      setPhotoPreviewUrl(null);
      return;
    }
    try {
      const processed = await processObservationPhoto(f);
      setPhoto(processed);
      setPhotoPreviewUrl(URL.createObjectURL(processed.file));
      if (processed.isLikelyBlurry) {
        setBlurWarning("Photo potentiellement floue : essayez de vous stabiliser avec le soleil dans le dos.");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Image invalide.");
    }
  };

  const handleVideoFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setError(null);
    const f = e.target.files?.[0];
    if (!f) {
      setVideoFile(null);
      setVideoPreviewUrl(null);
      return;
    }
    if (f.size > 10 * 1024 * 1024) {
      setError("Vidéo trop lourde (max 10 Mo — limitez à 10–15 secondes pour le réseau rural).");
      return;
    }
    setVideoFile(f);
    setVideoPreviewUrl(URL.createObjectURL(f));
    setVideoDurationSec(0);
  };

  const openLiveCamera = async () => {
    setError(null);
    if (!navigator.mediaDevices?.getUserMedia) {
      setError("Caméra en direct non prise en charge sur ce navigateur. Utilisez le bouton d'import photo/vidéo.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "environment" }, width: { ideal: 1280 }, height: { ideal: 720 } },
        audio: true,
      });
      streamRef.current = stream;
      setCameraOpen(true);
      setTimeout(() => {
        if (liveVideoRef.current) {
          liveVideoRef.current.srcObject = stream;
          void liveVideoRef.current.play();
        }
      }, 60);
    } catch {
      setError("Accès caméra refusé ou indisponible (HTTPS requis sur mobile distant ; utilisez l'import fichier).");
    }
  };

  const captureSnapshotFromLive = async () => {
    const vid = liveVideoRef.current;
    if (!vid || vid.videoWidth === 0) return;
    const canvas = document.createElement("canvas");
    canvas.width = vid.videoWidth;
    canvas.height = vid.videoHeight;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(vid, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob((b) => resolve(b), "image/jpeg", 0.85));
    if (!blob) return;
    const snapFile = new File([blob], "capture_camera.jpg", { type: "image/jpeg" });
    const processed = await processObservationPhoto(snapFile);
    setPhoto(processed);
    setPhotoPreviewUrl(URL.createObjectURL(processed.file));
    setFeedback("Image clé capturée depuis la caméra en direct (EXIF GPS absent).");
  };

  const startVideoRecording = () => {
    if (!streamRef.current || typeof MediaRecorder === "undefined") {
      setError("Enregistrement vidéo non supporté sur ce navigateur.");
      return;
    }
    setError(null);
    const chunks: BlobPart[] = [];
    const mime = MediaRecorder.isTypeSupported("video/webm") ? "video/webm" : "video/mp4";
    const rec = new MediaRecorder(streamRef.current, { mimeType: mime });
    mediaRecRef.current = rec;
    recStartRef.current = Date.now();
    rec.ondataavailable = (ev) => {
      if (ev.data.size > 0) chunks.push(ev.data);
    };
    rec.onstop = () => {
      const dur = Math.max(1, Math.round((Date.now() - recStartRef.current) / 1000));
      const blob = new Blob(chunks, { type: mime });
      const ext = mime === "video/mp4" ? "mp4" : "webm";
      const file = new File([blob], `video_parcelle.${ext}`, { type: mime });
      setVideoFile(file);
      setVideoPreviewUrl(URL.createObjectURL(file));
      setVideoDurationSec(dur);
      setRecordingVideo(false);
      setFeedback(`Courte vidéo enregistrée (${dur} s — ${Math.round(file.size / 1024)} Ko).`);
    };
    rec.start();
    setRecordingVideo(true);
    // Arrêt automatique à 12 s pour économiser la data rurale
    window.setTimeout(() => {
      if (rec.state === "recording") rec.stop();
    }, 12000);
  };

  const stopVideoRecording = () => {
    if (mediaRecRef.current && mediaRecRef.current.state === "recording") {
      mediaRecRef.current.stop();
    }
  };

  const toggleAudioRecording = async () => {
    setError(null);
    if (recordingAudio && audioRecRef.current) {
      audioRecRef.current.stop();
      setRecordingAudio(false);
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setError("Enregistrement audio indisponible sur ce navigateur.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const chunks: BlobPart[] = [];
      const mime = MediaRecorder.isTypeSupported("audio/webm") ? "audio/webm" : "audio/ogg";
      const rec = new MediaRecorder(stream, { mimeType: mime });
      audioRecRef.current = rec;
      recStartRef.current = Date.now();
      rec.ondataavailable = (ev) => {
        if (ev.data.size > 0) chunks.push(ev.data);
      };
      rec.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
        const dur = Math.max(1, Math.round((Date.now() - recStartRef.current) / 1000));
        const blob = new Blob(chunks, { type: mime });
        const ext = mime === "audio/ogg" ? "ogg" : "webm";
        const file = new File([blob], `note_vocale.${ext}`, { type: mime });
        setAudioFile(file);
        setAudioPreviewUrl(URL.createObjectURL(file));
        setAudioDurationSec(dur);
        setRecordingAudio(false);
        setFeedback(`Note vocale enregistrée (${dur} s) pour l'agronome.`);
      };
      rec.start();
      setRecordingAudio(true);
      window.setTimeout(() => {
        if (rec.state === "recording") rec.stop();
      }, 30000);
    } catch {
      setError("Accès microphone refusé ou indisponible.");
    }
  };

  const startVoiceDictation = () => {
    const win = window as unknown as {
      SpeechRecognition?: new () => {
        lang: string;
        interimResults: boolean;
        onresult: (ev: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
        onend: () => void;
        onerror: () => void;
        start: () => void;
      };
      webkitSpeechRecognition?: new () => {
        lang: string;
        interimResults: boolean;
        onresult: (ev: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void;
        onend: () => void;
        onerror: () => void;
        start: () => void;
      };
    };
    const SR = win.SpeechRecognition || win.webkitSpeechRecognition;
    if (!SR) {
      setError("Dictée vocale automatique non supportée par ce navigateur. Utilisez la note vocale audio ci-dessous.");
      return;
    }
    const recognition = new SR();
    recognition.lang = lang === "ar" ? "ar-TD" : "fr-FR";
    recognition.interimResults = false;
    setDictating(true);
    recognition.onresult = (ev) => {
      const txt = ev.results?.[0]?.[0]?.transcript || "";
      if (txt) setDescription((prev) => (prev ? `${prev} ${txt}` : txt));
    };
    recognition.onend = () => setDictating(false);
    recognition.onerror = () => {
      setDictating(false);
      setError("Dictée vocale interrompue.");
    };
    recognition.start();
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!campaignId) {
      setError("Créez d'abord une campagne dans l'onglet Parcelles & Carnet.");
      return;
    }
    setError(null);
    setFeedback(null);
    const payload = {
      observed_at: observedAt,
      plant_part: plantPart,
      symptoms,
      description: description || null,
      extent,
      evolution,
      shared_for_review: sharedForReview,
    };

    if (!isOnline) {
      await enqueueOperation({
        client_operation_id: generateUuid(),
        entity_type: "observation",
        action: "create",
        parent_id: campaignId,
        payload,
        status: "pending",
        created_at: new Date().toISOString(),
      });
      setDescription("");
      setSymptoms([]);
      setFeedback("Constat enregistré hors ligne. Il sera synchronisé au retour du réseau.");
      onQueueChanged();
      return;
    }

    try {
      const created = await apiRequest<ObservationItem>(
        `/campaigns/${campaignId}/observations`,
        { method: "POST", body: JSON.stringify(payload) },
        token
      );
      if (photo) {
        const fd = new FormData();
        fd.append("file", photo.file);
        await apiRequest(`/observations/${created.id}/media`, { method: "POST", body: fd }, token);
      }
      if (videoFile) {
        const fd = new FormData();
        fd.append("file", videoFile);
        if (videoDurationSec > 0) fd.append("duration_seconds", String(videoDurationSec));
        await apiRequest(`/observations/${created.id}/clips`, { method: "POST", body: fd }, token);
      }
      if (audioFile) {
        const fd = new FormData();
        fd.append("file", audioFile);
        if (audioDurationSec > 0) fd.append("duration_seconds", String(audioDurationSec));
        await apiRequest(`/observations/${created.id}/clips`, { method: "POST", body: fd }, token);
      }

      stopCamera();
      setDescription("");
      setSymptoms([]);
      setPhoto(null);
      setPhotoPreviewUrl(null);
      setVideoFile(null);
      setVideoPreviewUrl(null);
      setAudioFile(null);
      setAudioPreviewUrl(null);
      setFeedback("Constat multimodal enregistré (Photo/Vidéo/Audio — Constat ≠ Diagnostic).");
      await loadObservations(campaignId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur enregistrement observation (vérifiez le consentement photo/média dans Profil).");
    }
  };

  const loadSignedPhoto = async (mediaId: string) => {
    try {
      const res = await apiRequest<{ url: string }>(`/media/${mediaId}/signed-url?variant=original`, {}, token);
      setSignedUrls((prev) => ({ ...prev, [`photo:${mediaId}`]: res.url }));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible d'ouvrir la photo.");
    }
  };

  const loadSignedClip = async (clipId: string) => {
    try {
      const res = await apiRequest<{ url: string }>(`/clips/${clipId}/signed-url`, {}, token);
      setSignedUrls((prev) => ({ ...prev, [`clip:${clipId}`]: res.url }));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible d'ouvrir le clip.");
    }
  };

  const handleSendTeleMsg = async (obsId: string) => {
    const body = (draftMsgByObs[obsId] || "").trim();
    if (body.length < 3) return;
    const channelMode = channelByObs[obsId] || "distance";
    try {
      await apiRequest(
        `/observations/${obsId}/messages`,
        { method: "POST", body: JSON.stringify({ channel_mode: channelMode, message_type: "precision", body }) },
        token
      );
      setDraftMsgByObs((prev) => ({ ...prev, [obsId]: "" }));
      await loadObservations(campaignId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible d'envoyer le message.");
    }
  };

  const handleRunPreAnalysis = async (obsId: string) => {
    setError(null);
    try {
      const res = await apiRequest<PreAnalysisResult>(`/observations/${obsId}/preanalysis`, { method: "POST" }, token);
      setPreAnalysisByObs((prev) => ({ ...prev, [obsId]: res }));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur contrôle qualité / pré-analyse.");
    }
  };

  const handleReportIncident = async (obsId: string) => {
    const desc = window.prompt("Décrivez l'erreur ou le conseil risqué (min 10 caractères) :");
    if (!desc || desc.trim().length < 10) return;
    try {
      await apiRequest(
        "/incidents",
        {
          method: "POST",
          body: JSON.stringify({
            category: "agronomic_safety",
            severity: "high",
            target_entity_type: "observation",
            target_entity_id: obsId,
            description: desc.trim(),
          }),
        },
        token
      );
      setFeedback("Signalement sécurité transmis.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur signalement.");
    }
  };

  return (
    <div>
      <div className="banner banner-safety">
        <strong>Constat Multimodal ≠ Diagnostic :</strong> capturez une photo, une courte vidéo, une note vocale et les symptômes. L'outil de triage affiche des pistes documentaires par culture avec <strong>abstention obligatoire</strong> et escalade vers un agronome humain (zéro prescription automatique de pesticide).
      </div>
      {feedback && <div className="banner banner-ok">{feedback}</div>}
      {error && <div className="banner banner-error">{error}</div>}

      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 8, alignItems: "center", marginBottom: 8 }}>
          <h2 style={{ marginBottom: 0 }}>Scanner Plantes — Photo, Caméra/Vidéo en Direct, Audio & Symptômes</h2>
          {onOpenAtlas && (
            <button type="button" className="btn btn-accent" style={{ minHeight: 38 }} onClick={onOpenAtlas}>
              Comparer avec l'Atlas (Sain vs Malade)
            </button>
          )}
        </div>
        <form onSubmit={handleSubmit}>
          <div className="grid-2">
            <div className="field">
              <label>Campagne / Culture concernée</label>
              <select value={campaignId} onChange={(e) => setCampaignId(e.target.value)} required>
                <option value="">-- Choisir --</option>
                {campaigns.map((c) => <option key={c.id} value={c.id}>{c.crop_name}</option>)}
              </select>
            </div>
            <div className="field">
              <label>Date du constat</label>
              <input type="date" required value={observedAt} onChange={(e) => setObservedAt(e.target.value)} />
            </div>
          </div>

          <div className="grid-2">
            <div className="field">
              <label>Partie de plante touchée</label>
              <select value={plantPart} onChange={(e) => setPlantPart(e.target.value)}>
                <option value="feuille">Feuille</option>
                <option value="tige">Tige / Cornet</option>
                <option value="fruit_epi">Fruit / Épi / Gousse</option>
                <option value="racine">Racine / Collet</option>
                <option value="plante_entiere">Plante entière</option>
                <option value="sol_eau">Sol / Eau</option>
                <option value="autre">Autre</option>
              </select>
            </div>
            <div className="field">
              <label>Étendue & Évolution</label>
              <div className="grid-2">
                <select value={extent} onChange={(e) => setExtent(e.target.value)}>
                  <option value="quelques_plants">Quelques plants</option>
                  <option value="une_zone">Une zone</option>
                  <option value="majorite_parcelle">Majorité de la parcelle</option>
                  <option value="inconnue">Inconnue</option>
                </select>
                <select value={evolution} onChange={(e) => setEvolution(e.target.value)}>
                  <option value="inconnue">Évolution inconnue</option>
                  <option value="stable">Stable</option>
                  <option value="aggravation">S'aggrave</option>
                  <option value="amelioration">S'améliore</option>
                </select>
              </div>
            </div>
          </div>

          <div className="field">
            <label>Symptômes observés (multi-sélection)</label>
            <div className="nav-tabs">
              {SYMPTOM_CHOICES.map((s) => (
                <button key={s} type="button" className={`nav-btn ${symptoms.includes(s) ? "active" : ""}`} onClick={() => toggleSymptom(s)}>
                  {s.replace(/_/g, " ")}
                </button>
              ))}
            </div>
          </div>

          <div className="field">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
              <label style={{ marginBottom: 0 }}>Description libre (texte ou dictée vocale)</label>
              <button type="button" className="btn btn-secondary" style={{ minHeight: 34, padding: "4px 10px" }} onClick={startVoiceDictation}>
                {dictating ? "Écoute en cours..." : "Dicter à la voix"}
              </button>
            </div>
            <textarea
              rows={2}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Décrivez ce que vous voyez (ex. trous dans le cornet du maïs, taches sous les feuilles d'arachide)..."
            />
          </div>

          {/* MODULE CAPTURE MULTIMODALE : PHOTO + CAMÉRA LIVE + VIDÉO + AUDIO */}
          <div className="card" style={{ background: "#0f291e", color: "#fff" }}>
            <strong>Capture Multimodale Guidée — Photo, Caméra Live, Vidéo & Note Vocale</strong>
            <ul style={{ margin: "6px 0 10px", paddingLeft: 18, fontSize: "0.84rem", color: "#d1fae5" }}>
              {fr.photoGuide.map((tip) => <li key={tip}>{tip}</li>)}
            </ul>

            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 10 }}>
              {!cameraOpen ? (
                <button type="button" className="btn btn-accent" onClick={() => void openLiveCamera()}>
                  Ouvrir Caméra Live (Photo / Vidéo)
                </button>
              ) : (
                <>
                  <button type="button" className="btn btn-primary" onClick={() => void captureSnapshotFromLive()}>
                    Capturer Photo nette
                  </button>
                  {!recordingVideo ? (
                    <button type="button" className="btn btn-danger" onClick={startVideoRecording}>
                      Filmer courte vidéo (max 12 s)
                    </button>
                  ) : (
                    <button type="button" className="btn btn-secondary" onClick={stopVideoRecording}>
                      Arrêter vidéo (en cours...)
                    </button>
                  )}
                  <button type="button" className="btn btn-secondary" onClick={stopCamera}>
                    Fermer caméra
                  </button>
                </>
              )}

              <button
                type="button"
                className={`btn ${recordingAudio ? "btn-danger" : "btn-secondary"}`}
                onClick={() => void toggleAudioRecording()}
              >
                {recordingAudio ? "Arrêter note vocale..." : "Enregistrer note vocale (micro)"}
              </button>
            </div>

            {cameraOpen && (
              <div style={{ position: "relative", maxWidth: 420, marginBottom: 10, borderRadius: 10, overflow: "hidden", border: "2px solid #38bdf8" }}>
                <video ref={liveVideoRef} muted playsInline style={{ width: "100%", display: "block" }} />
                <div
                  style={{
                    position: "absolute",
                    inset: "15%",
                    border: "2px dashed #38bdf8",
                    borderRadius: 8,
                    pointerEvents: "none",
                    boxShadow: "0 0 0 9999px rgba(0,0,0,0.22)",
                  }}
                />
                <div style={{ position: "absolute", top: 8, left: 8, background: "rgba(15,23,42,0.8)", padding: "3px 8px", borderRadius: 6, fontSize: "0.75rem" }}>
                  {recordingVideo ? "REC • Filmez lentement la feuille et le plant entier" : "Cadrez la feuille dans le viseur bleu"}
                </div>
              </div>
            )}

            <div className="grid-2" style={{ marginTop: 6 }}>
              <div>
                <label style={{ display: "block", fontSize: "0.85rem", color: "#d1fae5", marginBottom: 4 }}>
                  Ou importer une photo (EXIF GPS retiré automatiquement)
                </label>
                <input type="file" accept="image/*" capture="environment" onChange={handleFileChange} />
              </div>
              <div>
                <label style={{ display: "block", fontSize: "0.85rem", color: "#d1fae5", marginBottom: 4 }}>
                  Ou importer une courte vidéo terrain (MP4/WebM, max 10 Mo)
                </label>
                <input type="file" accept="video/mp4,video/webm" capture="environment" onChange={handleVideoFileChange} />
              </div>
            </div>

            <div className="grid-2" style={{ marginTop: 10 }}>
              {photo && photoPreviewUrl && (
                <div style={{ position: "relative", borderRadius: 10, overflow: "hidden", border: "2px solid #22c55e" }}>
                  <img src={photoPreviewUrl} alt="Aperçu feuille" style={{ width: "100%", display: "block" }} />
                  <div
                    style={{
                      position: "absolute",
                      inset: "16%",
                      border: "2px dashed #38bdf8",
                      borderRadius: 8,
                      pointerEvents: "none",
                      boxShadow: "0 0 0 9999px rgba(0,0,0,0.20)",
                    }}
                  />
                  <div style={{ position: "absolute", bottom: 6, left: 6, right: 6, background: "rgba(15,23,42,0.84)", padding: "5px 8px", borderRadius: 6, fontSize: "0.76rem" }}>
                    {photo.width}×{photo.height}px • {photo.sizeKb} Ko • Netteté : {photo.sharpnessScore} ({photo.isLikelyBlurry ? "À reprendre" : "Exploitable"})
                  </div>
                </div>
              )}

              {videoFile && videoPreviewUrl && (
                <div style={{ background: "#0b1f17", padding: 8, borderRadius: 10, border: "1px solid #22c55e" }}>
                  <div style={{ fontSize: "0.82rem", marginBottom: 4 }}>
                    Vidéo prête : <strong>{videoFile.name}</strong> ({Math.round(videoFile.size / 1024)} Ko)
                  </div>
                  <video src={videoPreviewUrl} controls playsInline style={{ width: "100%", maxHeight: 220, borderRadius: 8 }} />
                </div>
              )}
            </div>

            {audioFile && audioPreviewUrl && (
              <div style={{ marginTop: 8, background: "#0b1f17", padding: 8, borderRadius: 8, border: "1px solid #38bdf8" }}>
                <div style={{ fontSize: "0.82rem", marginBottom: 4 }}>
                  Note vocale prête ({audioDurationSec} s — {Math.round(audioFile.size / 1024)} Ko) :
                </div>
                <audio src={audioPreviewUrl} controls style={{ width: "100%" }} />
              </div>
            )}

            {blurWarning && <div className="banner banner-safety" style={{ marginTop: 8 }}>{blurWarning}</div>}
          </div>

          <label className="checkbox-row">
            <input type="checkbox" checked={sharedForReview} onChange={(e) => setSharedForReview(e.target.checked)} />
            <span>Ouvrir au télé-conseil / revue agronome à distance (avec mon consentement)</span>
          </label>

          <button className="btn btn-primary" type="submit">Enregistrer le constat multimodal</button>
        </form>
      </div>

      {/* LISTE DES OBSERVATIONS, MÉDIAS SIGNÉS, PRÉ-ANALYSE & TÉLÉ-CONSEIL */}
      <div className="card">
        <h3>Dossiers d'observations, Médias, Triage prudent & Télé-conseil à distance</h3>
        {observations.length === 0 ? (
          <p className="muted">Aucune observation enregistrée sur cette campagne.</p>
        ) : (
          observations.map((o) => {
            const pre = preAnalysisByObs[o.id];
            const msgs = messagesByObs[o.id] || [];
            const clips = clipsByObs[o.id] || [];
            const photos = o.media || [];
            return (
              <div key={o.id} className="card">
                <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 6 }}>
                  <strong>{o.observed_at} — {o.plant_part} ({o.provenance})</strong>
                  <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                    <span className="badge badge-info">{o.shared_for_review ? "Ouvert au télé-conseil" : "Privé"}</span>
                    {photos.length > 0 && <span className="badge badge-online">{photos.length} photo(s)</span>}
                    {clips.filter((c) => c.media_kind === "video").length > 0 && (
                      <span className="badge badge-info">{clips.filter((c) => c.media_kind === "video").length} vidéo(s)</span>
                    )}
                    {clips.filter((c) => c.media_kind === "audio").length > 0 && (
                      <span className="badge badge-warn">{clips.filter((c) => c.media_kind === "audio").length} audio(s)</span>
                    )}
                  </div>
                </div>
                <p className="muted" style={{ margin: "4px 0" }}>
                  Symptômes : {o.symptoms.join(", ") || "Aucun"} • Étendue : {o.extent} • Évolution : {o.evolution}
                </p>
                {o.description && <p>{o.description}</p>}

                {/* Galerie privée signée (Photos + Vidéos + Notes vocales) */}
                {(photos.length > 0 || clips.length > 0) && (
                  <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 10 }}>
                    {photos.map((m, idx) => {
                      const url = signedUrls[`photo:${m.id}`];
                      return url ? (
                        <img key={m.id} src={url} alt={`Photo ${idx + 1}`} style={{ maxWidth: 220, borderRadius: 8, border: "1px solid #cbd5e1" }} />
                      ) : (
                        <button key={m.id} type="button" className="btn btn-secondary" style={{ minHeight: 36 }} onClick={() => void loadSignedPhoto(m.id)}>
                          Voir photo #{idx + 1} ({Math.round(m.size_bytes / 1024)} Ko)
                        </button>
                      );
                    })}
                    {clips.map((c, idx) => {
                      const url = signedUrls[`clip:${c.id}`];
                      if (url) {
                        return c.media_kind === "video" ? (
                          <video key={c.id} src={url} controls playsInline style={{ maxWidth: 260, borderRadius: 8 }} />
                        ) : (
                          <audio key={c.id} src={url} controls />
                        );
                      }
                      return (
                        <button key={c.id} type="button" className="btn btn-secondary" style={{ minHeight: 36 }} onClick={() => void loadSignedClip(c.id)}>
                          {c.media_kind === "video" ? `Lire vidéo #${idx + 1}` : `Écouter note vocale #${idx + 1}`} ({Math.round(c.size_bytes / 1024)} Ko)
                        </button>
                      );
                    })}
                  </div>
                )}

                <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 8 }}>
                  <button type="button" className="btn btn-accent" disabled={!isOnline} onClick={() => void handleRunPreAnalysis(o.id)}>
                    Contrôle qualité & Triage multimodal (Expérimental)
                  </button>
                  <button type="button" className="btn btn-secondary" onClick={() => void handleReportIncident(o.id)}>
                    Signaler un risque
                  </button>
                </div>

                {pre && (
                  <div className="banner banner-safety">
                    <strong>Mode Expérimental ({pre.model_version}) — Décision : {pre.decision}</strong>
                    <div>{pre.safety_warning}</div>
                    {pre.multimodal_inputs && (
                      <div className="muted" style={{ marginTop: 4 }}>
                        Entrées analysées : Photo ({pre.multimodal_inputs.has_photo ? "oui" : "non"}) • Vidéos ({pre.multimodal_inputs.video_clips_count}) • Notes audio ({pre.multimodal_inputs.audio_clips_count}) • Symptômes ({pre.multimodal_inputs.symptoms_count})
                      </div>
                    )}
                    {pre.quality_checks.has_photo && (
                      <div className="muted" style={{ marginTop: 2 }}>
                        Qualité image : {pre.quality_checks.passed ? "Exploitable" : "À reprendre"} •{" "}
                        {pre.quality_checks.width_px}×{pre.quality_checks.height_px}px • Luminosité : {pre.quality_checks.mean_luminance} • Contraste : {pre.quality_checks.contrast_stddev}
                      </div>
                    )}
                    {pre.quality_checks.issues && pre.quality_checks.issues.length > 0 && (
                      <ul>{pre.quality_checks.issues.map((iss, i) => <li key={i}>{iss}</li>)}</ul>
                    )}
                    <div style={{ marginTop: 6 }}><strong>Pistes différentielles documentaires (culture : {pre.crop_declared || "—"}) :</strong></div>
                    <ul>
                      {pre.differential_checklist.map((d, idx) => (
                        <li key={`${d.category}-${idx}`}><strong>{d.category.replace(/_/g, " ")} :</strong> {d.hint}</li>
                      ))}
                    </ul>
                    <div><strong>Prochaine étape recommandée :</strong> {pre.recommended_next_step}</div>
                  </div>
                )}

                {o.agronomist_reviews.map((rev) => (
                  <div key={rev.id} className="banner banner-ok">
                    <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 6 }}>
                      <strong>Revue Agronome signée ({rev.organization}) — Incertitude : {rev.uncertainty_level}</strong>
                      {canSpeak() && (
                        <div style={{ display: "flex", gap: 6 }}>
                          <button
                            type="button"
                            className="btn btn-secondary"
                            style={{ minHeight: 30, padding: "2px 8px", fontSize: "0.8rem" }}
                            onClick={() => speakText(`Revue agronome ${rev.organization}. Conduite prudente : ${rev.prudent_guidance}. Limites : ${rev.limits_statement}`, lang)}
                          >
                            Écouter l'avis
                          </button>
                          <button type="button" className="btn btn-secondary" style={{ minHeight: 30, padding: "2px 8px", fontSize: "0.8rem" }} onClick={stopSpeaking}>
                            Stop
                          </button>
                        </div>
                      )}
                    </div>
                    <ul>
                      {rev.differential_hypotheses.map((h, idx) => (
                        <li key={idx}><strong>[{h.category}] {h.label} :</strong> {h.rationale}</li>
                      ))}
                    </ul>
                    <div><strong>Conduite prudente :</strong> {rev.prudent_guidance}</div>
                    <div className="muted"><strong>Limites :</strong> {rev.limits_statement}</div>
                  </div>
                ))}

                {/* Fil de télé-conseil à distance */}
                <div className="chat-box">
                  <strong>Fil de télé-conseil (à distance / suivi présentiel)</strong>
                  {msgs.length === 0 ? (
                    <p className="muted" style={{ margin: "4px 0" }}>Aucun message pour le moment.</p>
                  ) : (
                    msgs.map((m) => (
                      <div key={m.id} className={`chat-msg role-${m.author_role}`}>
                        <div className="muted" style={{ display: "flex", justifyContent: "space-between", gap: 6 }}>
                          <span><strong>{m.author_role}</strong> • {m.channel_mode} • {m.created_at.slice(0, 16).replace("T", " ")}</span>
                          {canSpeak() && (
                            <button
                              type="button"
                              style={{ border: "none", background: "transparent", color: "#0f766e", cursor: "pointer", fontSize: "0.78rem", fontWeight: 600 }}
                              onClick={() => speakText(m.body, lang)}
                            >
                              Écouter
                            </button>
                          )}
                        </div>
                        <div>{m.body}</div>
                      </div>
                    ))
                  )}
                  <div style={{ display: "flex", gap: 6, marginTop: 6, flexWrap: "wrap" }}>
                    <select
                      value={channelByObs[o.id] || "distance"}
                      onChange={(e) => setChannelByObs((prev) => ({ ...prev, [o.id]: e.target.value as "distance" | "presentiel" }))}
                      style={{ minHeight: 40, padding: "4px 8px", borderRadius: 8, border: "1px solid #94a3b8" }}
                    >
                      <option value="distance">À distance</option>
                      <option value="presentiel">Présentiel</option>
                    </select>
                    <input
                      type="text"
                      placeholder="Poser une question ou apporter une précision..."
                      value={draftMsgByObs[o.id] || ""}
                      onChange={(e) => setDraftMsgByObs((prev) => ({ ...prev, [o.id]: e.target.value }))}
                      style={{ flex: 1, minWidth: 180, minHeight: 40, padding: "6px 10px", borderRadius: 8, border: "1px solid #94a3b8" }}
                    />
                    <button type="button" className="btn btn-primary" disabled={!isOnline} onClick={() => void handleSendTeleMsg(o.id)}>
                      Envoyer
                    </button>
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};

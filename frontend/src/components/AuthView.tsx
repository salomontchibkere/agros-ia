import React, { useEffect, useState } from "react";
import { apiRequest, AuthSession } from "../lib/api";

interface Props {
  isOnline: boolean;
  initialMode?: "login" | "register";
  onCancel?: () => void;
  onAuthenticated: (session: AuthSession) => void;
}

/**
 * SCR-02 : Connexion / Inscription minimale et consentements granulaires (EXG-AUTH-01, EXG-AUTH-02).
 */
export const AuthView: React.FC<Props> = ({ isOnline, initialMode = "login", onCancel, onAuthenticated }) => {
  const [mode, setMode] = useState<"login" | "register">(initialMode);
  useEffect(() => {
    setMode(initialMode);
  }, [initialMode]);
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");

  // Consentements séparés : seul terms_privacy est requis ; les options sensibles sont décochées par défaut.
  const [termsPrivacy, setTermsPrivacy] = useState(false);
  const [photoStorage, setPhotoStorage] = useState(false);
  const [gpsLocation, setGpsLocation] = useState(false);
  const [coopSharing, setCoopSharing] = useState(false);
  const [expertReview, setExpertReview] = useState(false);

  const [loading, setLoading] = useState(false);
  const [showPwd, setShowPwd] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!isOnline) {
      setError("Connexion requise pour la première connexion ou inscription. Vos champs sont conservés.");
      return;
    }
    setLoading(true);
    try {
      if (mode === "login") {
        const res = await apiRequest<AuthSession>("/auth/login", {
          method: "POST",
          body: JSON.stringify({ identifier, password, device_label: "pwa_mobile" }),
        });
        onAuthenticated(res);
      } else {
        const res = await apiRequest<AuthSession>("/auth/register", {
          method: "POST",
          body: JSON.stringify({
            full_name: fullName,
            phone: phone || null,
            email: email || null,
            password,
            country_code: "TD",
            consents: {
              terms_privacy: termsPrivacy,
              photo_storage: photoStorage,
              gps_location: gpsLocation,
              coop_sharing: coopSharing,
              expert_review: expertReview,
            },
          }),
        });
        onAuthenticated(res);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur d'authentification.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="card">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8, marginBottom: 8 }}>
        <div className="nav-tabs" style={{ margin: 0 }}>
          <button
            type="button"
            className={`nav-btn ${mode === "login" ? "active" : ""}`}
            onClick={() => {
              setMode("login");
              setError(null);
            }}
          >
            Se connecter
          </button>
          <button
            type="button"
            className={`nav-btn ${mode === "register" ? "active" : ""}`}
            onClick={() => {
              setMode("register");
              setError(null);
            }}
          >
            Créer un compte (Tchad)
          </button>
        </div>
        {onCancel && (
          <button type="button" className="btn btn-secondary" style={{ minHeight: 38 }} onClick={onCancel}>
            ← Retour à l'application
          </button>
        )}
      </div>

      {error && <div className="banner banner-error" role="alert">{error}</div>}

      <form onSubmit={handleSubmit}>
        {mode === "login" ? (
          <>
            <div className="field">
              <label htmlFor="login-id">Téléphone ou courriel</label>
              <input
                id="login-id"
                type="text"
                required
                value={identifier}
                onChange={(e) => setIdentifier(e.target.value)}
                placeholder="ex. +23560000001 ou nom@exemple.td"
              />
            </div>
            <div className="field">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <label htmlFor="login-pwd">Mot de passe</label>
                <button
                  type="button"
                  style={{ border: "none", background: "transparent", color: "#0f766e", fontWeight: 600, cursor: "pointer", fontSize: "0.84rem" }}
                  onClick={() => setShowPwd((v) => !v)}
                >
                  {showPwd ? "Masquer" : "Afficher"}
                </button>
              </div>
              <input
                id="login-pwd"
                type={showPwd ? "text" : "password"}
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>
          </>
        ) : (
          <>
            <div className="field">
              <label htmlFor="reg-name">Nom ou pseudonyme *</label>
              <input
                id="reg-name"
                type="text"
                required
                minLength={2}
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
              />
            </div>
            <div className="grid-2">
              <div className="field">
                <label htmlFor="reg-phone">Téléphone (au moins téléphone ou email)</label>
                <input
                  id="reg-phone"
                  type="text"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+235..."
                />
              </div>
              <div className="field">
                <label htmlFor="reg-email">Courriel (facultatif si téléphone)</label>
                <input
                  id="reg-email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
              </div>
            </div>
            <div className="field">
              <label htmlFor="reg-pwd">Mot de passe (8 caractères minimum) *</label>
              <input
                id="reg-pwd"
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>

            <div className="card" style={{ background: "#f8fafc" }}>
              <h3>Consentements explicites (Loi n° 007/PR/2015 — Tchad)</h3>
              <p className="muted">
                Vous gardez le contrôle de vos données. Les options sensibles restent désactivées tant que vous ne les cochez pas.
              </p>
              <label className="checkbox-row">
                <input type="checkbox" checked={termsPrivacy} onChange={(e) => setTermsPrivacy(e.target.checked)} required />
                <span><strong>Obligatoire :</strong> J'accepte les conditions d'utilisation et la politique de confidentialité.</span>
              </label>
              <label className="checkbox-row">
                <input type="checkbox" checked={photoStorage} onChange={(e) => setPhotoStorage(e.target.checked)} />
                <span>Optionnel : Autoriser le stockage privé de mes photos d'observations (sans métadonnées GPS).</span>
              </label>
              <label className="checkbox-row">
                <input type="checkbox" checked={gpsLocation} onChange={(e) => setGpsLocation(e.target.checked)} />
                <span>Optionnel : Autoriser l'enregistrement facultatif de coordonnées GPS sur mes parcelles.</span>
              </label>
              <label className="checkbox-row">
                <input type="checkbox" checked={expertReview} onChange={(e) => setExpertReview(e.target.checked)} />
                <span>Optionnel : Autoriser l'envoi d'une observation vers un agronome uniquement quand je le demande.</span>
              </label>
              <label className="checkbox-row">
                <input type="checkbox" checked={coopSharing} onChange={(e) => setCoopSharing(e.target.checked)} />
                <span>Optionnel : Autoriser le partage avec une coopérative que je rejoins (révocable immédiatement).</span>
              </label>
            </div>
          </>
        )}

        <button className="btn btn-primary" type="submit" disabled={loading}>
          {loading ? "Traitement en cours..." : mode === "login" ? "Connexion" : "Créer mon compte"}
        </button>
      </form>
    </div>
  );
};


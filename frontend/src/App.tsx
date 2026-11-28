import React, { useEffect, useState } from "react";
import { AuthView } from "./components/AuthView";
import { DashboardWeatherView } from "./components/DashboardWeatherView";
import { FarmsView } from "./components/FarmsView";
import { GovernanceView } from "./components/GovernanceView";
import { KnowledgeView } from "./components/KnowledgeView";
import { LandingHomeView, PublicMapSandboxView, PublicPreventionGuidesView } from "./components/LandingHomeView";
import { MapVisitsView } from "./components/MapVisitsView";
import { ObservationsView } from "./components/ObservationsView";
import { RainfallPreventionView } from "./components/RainfallPreventionView";
import { SoilWaterView } from "./components/SoilWaterView";
import { SyncConflictView } from "./components/SyncConflictView";
import { VisualAtlasView } from "./components/VisualAtlasView";
import { AppLang, translations } from "./i18n/translations";
import { apiRequest, AuthSession, loadStoredSession, saveStoredSession } from "./lib/api";
import { listQueuedOperations, requestPersistentStorage } from "./lib/offlineDb";
import { runSyncQueue } from "./lib/syncEngine";

type TabKey =
  | "dashboard"
  | "farms"
  | "rain_prev"
  | "soil_water"
  | "atlas"
  | "observations"
  | "knowledge"
  | "map_visits"
  | "weather"
  | "sync"
  | "governance";

const TAB_ORDER: Array<{ key: TabKey; shortFr: string; shortAr: string; publicOk?: boolean }> = [
  { key: "dashboard", shortFr: "Accueil", shortAr: "الرئيسية", publicOk: true },
  { key: "atlas", shortFr: "Atlas Visuel", shortAr: "الأطلس", publicOk: true },
  { key: "map_visits", shortFr: "Carte", shortAr: "الخريطة", publicOk: true },
  { key: "weather", shortFr: "Météo", shortAr: "الطقس", publicOk: true },
  { key: "rain_prev", shortFr: "Pluie & Prév.", shortAr: "الأمطار", publicOk: true },
  { key: "farms", shortFr: "Parcelles", shortAr: "الحقول" },
  { key: "observations", shortFr: "Scanner", shortAr: "استشارة" },
  { key: "soil_water", shortFr: "Sol/Eau", shortAr: "التربة" },
  { key: "knowledge", shortFr: "Savoir", shortAr: "المكتبة" },
  { key: "sync", shortFr: "Sync", shortAr: "مزامنة" },
  { key: "governance", shortFr: "Profil", shortAr: "الحساب" },
];

export const App: React.FC = () => {
  const [session, setSession] = useState<AuthSession | null>(() => loadStoredSession());
  const [tab, setTab] = useState<TabKey>("dashboard");
  const [authScreenMode, setAuthScreenMode] = useState<"login" | "register" | null>(null);
  const [lang, setLang] = useState<AppLang>("fr");
  const [isOnline, setIsOnline] = useState<boolean>(typeof navigator !== "undefined" ? navigator.onLine : true);
  const [pendingCount, setPendingCount] = useState<number>(0);
  const [unreadNotifs, setUnreadNotifs] = useState<number>(0);
  const [autoSyncBanner, setAutoSyncBanner] = useState<string | null>(null);
  const [atlasPrefill, setAtlasPrefill] = useState<{ symptoms: string[]; note: string } | null>(null);
  const [sunlightMode, setSunlightMode] = useState<boolean>(false);
  const [installPrompt, setInstallPrompt] = useState<{ prompt: () => Promise<void> } | null>(null);

  const t = translations[lang];

  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = t.dir;
  }, [lang, t.dir]);

  useEffect(() => {
    document.body.classList.toggle("sunlight-mode", sunlightMode);
  }, [sunlightMode]);

  useEffect(() => {
    const onBeforeInstall = (ev: Event) => {
      ev.preventDefault();
      setInstallPrompt(ev as unknown as { prompt: () => Promise<void> });
    };
    window.addEventListener("beforeinstallprompt", onBeforeInstall);
    return () => window.removeEventListener("beforeinstallprompt", onBeforeInstall);
  }, []);

  const refreshQueueCount = async () => {
    try {
      const all = await listQueuedOperations();
      setPendingCount(all.filter((o) => o.status !== "synced").length);
    } catch {
      setPendingCount(0);
    }
  };

  useEffect(() => {
    void requestPersistentStorage();
    void refreshQueueCount();

    const onOnline = async () => {
      setIsOnline(true);
      const current = loadStoredSession();
      if (current?.access_token) {
        try {
          const res = await runSyncQueue(current.access_token);
          if (res.applied > 0 || res.conflicts > 0 || res.errors > 0) {
            setAutoSyncBanner(
              `Retour réseau — Synchronisation auto : ${res.applied} envoyée(s), ${res.conflicts} conflit(s), ${res.errors} erreur(s).`
            );
          }
          await refreshQueueCount();
        } catch {
          // L'utilisateur peut relancer dans l'onglet Sync
        }
      }
    };
    const onOffline = () => setIsOnline(false);
    const onExpired = () => {
      setSession(null);
      setAutoSyncBanner("Session expirée : reconnectez-vous quand vous le souhaitez (vos saisies hors ligne sont intactes).");
    };
    const onRefreshed = (ev: Event) => {
      const next = (ev as CustomEvent<AuthSession>).detail;
      if (next) setSession(next);
    };

    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    window.addEventListener("agrosmart:session-expired", onExpired);
    window.addEventListener("agrosmart:session-refreshed", onRefreshed);
    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
      window.removeEventListener("agrosmart:session-expired", onExpired);
      window.removeEventListener("agrosmart:session-refreshed", onRefreshed);
    };
  }, []);

  const openAuth = (mode: "login" | "register") => {
    setAuthScreenMode(mode);
  };

  const selectTab = (next: TabKey) => {
    setAuthScreenMode(null);
    setTab(next);
  };

  const handleAuthenticated = (s: AuthSession) => {
    saveStoredSession(s);
    setSession(s);
    setAuthScreenMode(null);
  };

  const handleLogout = async (allDevices: boolean) => {
    if (session && isOnline) {
      try {
        await apiRequest(`/auth/logout?all=${allDevices}`, { method: "POST" }, session.access_token);
      } catch {
        // Déconnexion locale garantie
      }
    }
    saveStoredSession(null);
    setSession(null);
    setAuthScreenMode(null);
    setTab("dashboard");
  };

  const renderPrivateGate = (sectionLabel: string, reason: string) => (
    <div className="card" style={{ borderTop: "4px solid #166534" }}>
      <h2>{sectionLabel} — Espace privé protégé</h2>
      <p>{reason}</p>
      <p className="muted">
        Vos parcelles, photos, analyses de sol et échanges agronomes restent strictement privés (Loi n° 007/PR/2015 — Tchad). Vous pouvez aussi continuer à utiliser librement l'Accueil, l'Atlas Visuel, la Carte Satellite, la Météo et les Guides de Prévention sans compte.
      </p>
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 12 }}>
        <button type="button" className="btn btn-primary" onClick={() => openAuth("login")}>
          Se connecter
        </button>
        <button type="button" className="btn btn-accent" onClick={() => openAuth("register")}>
          Créer un compte gratuit
        </button>
        <button type="button" className="btn btn-secondary" onClick={() => selectTab("dashboard")}>
          ← Retour à l'accueil libre
        </button>
      </div>
    </div>
  );

  return (
    <div className="layout-root" dir={t.dir}>
      {/* Sidebar visible immédiatement (même en mode découverte sans compte) */}
      <aside className="sidebar" aria-label="Navigation latérale">
        <div className="brand-box">
          <h1>AGROSMART AI</h1>
          <div className="brand-sub">{t.countryBadge} • v5.0</div>
        </div>
        {TAB_ORDER.map((item) => (
          <button
            key={item.key}
            type="button"
            className={`side-btn ${!authScreenMode && tab === item.key ? "active" : ""}`}
            onClick={() => selectTab(item.key)}
          >
            <span>{t.tabs[item.key]}</span>
            {item.key === "sync" && pendingCount > 0 && <span className="badge badge-warn">{pendingCount}</span>}
            {item.key === "dashboard" && unreadNotifs > 0 && <span className="badge badge-info">{unreadNotifs}</span>}
          </button>
        ))}

        {!session && (
          <div style={{ marginTop: "auto", display: "flex", flexDirection: "column", gap: 6, paddingTop: 10, borderTop: "1px solid rgba(255,255,255,0.12)" }}>
            <button type="button" className="btn" style={{ background: "#ffffff", color: "#0e2418" }} onClick={() => openAuth("login")}>
              Se connecter
            </button>
            <button type="button" className="btn" style={{ background: "rgba(255,255,255,0.1)", color: "#ffffff", border: "1px solid rgba(255,255,255,0.22)" }} onClick={() => openAuth("register")}>
              Créer un compte
            </button>
          </div>
        )}
      </aside>

      <div className="main-area">
        <header className="top-header">
          <div>
            <div className="top-title">
              AGROSMART AI — {authScreenMode ? (authScreenMode === "login" ? "Connexion" : "Inscription") : t.tabs[tab]}
            </div>
            <div className="muted">
              {session
                ? `${session.user.full_name} (${session.user.role}) • ${t.countryBadge}`
                : `Mode découverte libre • ${t.countryBadge}`}
            </div>
          </div>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
            {!session && (
              <>
                <button
                  type="button"
                  className="btn btn-secondary"
                  style={{ minHeight: 34, padding: "4px 10px", fontSize: "0.82rem" }}
                  onClick={() => openAuth("login")}
                >
                  Se connecter
                </button>
                <button
                  type="button"
                  className="btn btn-primary"
                  style={{ minHeight: 34, padding: "4px 10px", fontSize: "0.82rem" }}
                  onClick={() => openAuth("register")}
                >
                  S'inscrire
                </button>
              </>
            )}
            {installPrompt && (
              <button
                type="button"
                className="btn btn-primary"
                style={{ minHeight: 34, padding: "4px 10px", fontSize: "0.82rem" }}
                onClick={() => {
                  void installPrompt.prompt();
                  setInstallPrompt(null);
                }}
              >
                Installer l'App
              </button>
            )}
            <button
              type="button"
              className={`btn ${sunlightMode ? "btn-accent" : "btn-secondary"}`}
              style={{ minHeight: 34, padding: "4px 10px", fontSize: "0.82rem" }}
              onClick={() => setSunlightMode((v) => !v)}
              title="Renforcer le contraste pour lecture en plein soleil au champ"
            >
              {sunlightMode ? "Plein soleil ✓" : "Plein soleil"}
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              style={{ minHeight: 34, padding: "4px 10px", fontSize: "0.82rem" }}
              onClick={() => setLang((prev) => (prev === "fr" ? "ar" : "fr"))}
            >
              {lang === "fr" ? "عربي (AR)" : "Français (FR)"}
            </button>
            <span className={`badge ${isOnline ? "badge-online" : "badge-offline"}`}>
              {isOnline ? t.online : t.offlineShort}
            </span>
            {pendingCount > 0 && <span className="badge badge-warn">{pendingCount} sync</span>}
          </div>
        </header>

        <main className="content-wrap">
          {!isOnline && <div className="banner banner-offline">{t.offlineLong}</div>}
          {autoSyncBanner && <div className="banner banner-ok">{autoSyncBanner}</div>}
          {t.arNotice && <div className="banner banner-offline">{t.arNotice}</div>}
          {(session || tab !== "dashboard" || authScreenMode) && (
            <div className="banner banner-safety">{t.safetyBanner}</div>
          )}

          {/* Barre d'onglets compacte (masquée sur la vitrine d'accueil pour un rendu aéré) */}
          {(session || tab !== "dashboard") && !authScreenMode && (
            <div className="nav-tabs">
              {TAB_ORDER.map((item) => (
                <button
                  key={item.key}
                  type="button"
                  className={`nav-btn ${tab === item.key ? "active" : ""}`}
                  onClick={() => selectTab(item.key)}
                >
                  {lang === "fr" ? item.shortFr : item.shortAr}
                  {item.key === "sync" && pendingCount > 0 ? ` (${pendingCount})` : ""}
                </button>
              ))}
            </div>
          )}

          {authScreenMode ? (
            <AuthView
              isOnline={isOnline}
              initialMode={authScreenMode}
              onCancel={() => setAuthScreenMode(null)}
              onAuthenticated={handleAuthenticated}
            />
          ) : (
            <>
              {/* ACCUEIL : Dashboard complet si connecté, Accueil Découverte libre sinon */}
              {tab === "dashboard" &&
                (session ? (
                  <DashboardWeatherView
                    token={session.access_token}
                    isOnline={isOnline}
                    pendingSyncCount={pendingCount}
                    lang={lang}
                    onUnreadCount={setUnreadNotifs}
                    onNavigateTab={(next) => selectTab(next)}
                    onQueueChanged={() => void refreshQueueCount()}
                  />
                ) : (
                  <LandingHomeView lang={lang} onOpenAuth={openAuth} onNavigate={(next) => selectTab(next)} />
                ))}

              {/* ATLAS VISUEL : 100 % accessible avec ou sans compte */}
              {tab === "atlas" && (
                <VisualAtlasView
                  lang={lang}
                  onReportSymptoms={(symptoms, note) => {
                    setAtlasPrefill({ symptoms, note });
                    selectTab("observations");
                  }}
                />
              )}

              {/* CARTE : Complète si connecté, Carte Satellite + Calcul Surface libre sinon */}
              {tab === "map_visits" &&
                (session ? (
                  <MapVisitsView token={session.access_token} isOnline={isOnline} />
                ) : (
                  <PublicMapSandboxView isOnline={isOnline} onOpenAuth={openAuth} />
                ))}

              {/* MÉTÉO : 100 % accessible avec ou sans compte */}
              {tab === "weather" && (
                <DashboardWeatherView
                  token={session?.access_token || ""}
                  isOnline={isOnline}
                  pendingSyncCount={pendingCount}
                  lang={lang}
                  showWeatherOnly
                />
              )}

              {/* PLUIE & PRÉVENTION : Complète si connecté, Guides Prévention publics sinon */}
              {tab === "rain_prev" &&
                (session ? (
                  <RainfallPreventionView
                    token={session.access_token}
                    isOnline={isOnline}
                    lang={lang}
                    onQueueChanged={() => void refreshQueueCount()}
                  />
                ) : (
                  <PublicPreventionGuidesView isOnline={isOnline} onOpenAuth={openAuth} />
                ))}

              {/* ESPACES PRIVÉS : Invitent gentiment à se connecter ou créer un compte */}
              {tab === "farms" &&
                (session ? (
                  <FarmsView token={session.access_token} isOnline={isOnline} onQueueChanged={() => void refreshQueueCount()} />
                ) : (
                  renderPrivateGate(
                    "Parcelles, Carnet & Dossier PDF",
                    "Connectez-vous ou créez un compte gratuit pour enregistrer vos exploitations, parcelles (sans GPS obligatoire), campagnes et exporter vos dossiers PDF."
                  )
                ))}

              {tab === "observations" &&
                (session ? (
                  <ObservationsView
                    token={session.access_token}
                    isOnline={isOnline}
                    lang={lang}
                    initialSymptoms={atlasPrefill?.symptoms}
                    initialNote={atlasPrefill?.note}
                    onOpenAtlas={() => selectTab("atlas")}
                    onQueueChanged={() => void refreshQueueCount()}
                  />
                ) : (
                  renderPrivateGate(
                    "Scanner Plantes (Photo / Vidéo / Voix) & Télé-conseil Agronome",
                    "Pour protéger vos photos, vidéos et notes vocales terrain (et permettre à un agronome de vous répondre), connectez-vous ou créez un compte gratuit."
                  )
                ))}

              {tab === "soil_water" &&
                (session ? (
                  <SoilWaterView token={session.access_token} isOnline={isOnline} />
                ) : (
                  renderPrivateGate(
                    "Sols (N-P-K / pH / Test Tactile) & Irrigation",
                    "Connectez-vous ou créez un compte pour enregistrer les analyses de sol réelles, le test tactile terrain et le suivi d'irrigation de vos parcelles."
                  )
                ))}

              {tab === "knowledge" &&
                (session ? (
                  <KnowledgeView token={session.access_token} role={session.user.role} isOnline={isOnline} />
                ) : (
                  renderPrivateGate(
                    "Bibliothèque Validée & Fiches Agronomes",
                    "Connectez-vous pour consulter les fiches validées de votre réseau (ou consultez directement l'Atlas Visuel et les Guides de Prévention en accès libre)."
                  )
                ))}

              {tab === "sync" &&
                (session ? (
                  <SyncConflictView token={session.access_token} isOnline={isOnline} onQueueChanged={() => void refreshQueueCount()} />
                ) : (
                  renderPrivateGate(
                    "Synchronisation Hors-Ligne",
                    "Connectez-vous une première fois pour activer la synchronisation automatique de vos saisies terrain entre votre téléphone et le serveur."
                  )
                ))}

              {tab === "governance" &&
                (session ? (
                  <GovernanceView session={session} isOnline={isOnline} onLogout={(all) => void handleLogout(all)} />
                ) : (
                  <AuthView
                    isOnline={isOnline}
                    initialMode="login"
                    onCancel={() => selectTab("dashboard")}
                    onAuthenticated={handleAuthenticated}
                  />
                ))}
            </>
          )}
        </main>
      </div>

      {/* Navigation mobile toujours visible */}
      <nav className="mobile-bottom-nav" aria-label="Navigation mobile">
        {(["dashboard", "atlas", "map_visits", "weather", "observations", "governance"] as TabKey[]).map((key) => {
          const item = TAB_ORDER.find((n) => n.key === key)!;
          return (
            <button
              key={key}
              type="button"
              className={`mob-nav-btn ${!authScreenMode && tab === key ? "active" : ""}`}
              onClick={() => selectTab(key)}
            >
              <span>{lang === "fr" ? item.shortFr : item.shortAr}</span>
            </button>
          );
        })}
      </nav>
    </div>
  );
};

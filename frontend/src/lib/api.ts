/**
 * Client HTTP durci AGROSMART AI :
 * - Timeout réseau explicite (15 s) pour réseaux mobiles lents/instables
 * - Auto-refresh JWT atomique (single-flight) sur 401 sans jamais casser la session au champ
 * - Notification propre en cas de session révoquée sans perte de la file IndexedDB
 */

export const API_BASE = (
  (import.meta.env.VITE_API_BASE_URL as string | undefined) || "/api/v1"
).replace(/\/+$/, "");

export function assetUrl(relativePath: string): string {
  const base = import.meta.env.BASE_URL || "/";
  return `${base}${relativePath.replace(/^\/+/, "")}`;
}

const DEFAULT_TIMEOUT_MS = 15000;

export interface AuthSession {
  access_token: string;
  refresh_token: string;
  user: {
    id: string;
    full_name: string;
    role: string;
    country_code: string;
    phone?: string | null;
    email?: string | null;
    organization?: string | null;
  };
}

const SESSION_KEY = "agrosmart_session_v1";
let refreshInFlight: Promise<AuthSession | null> | null = null;

export function loadStoredSession(): AuthSession | null {
  try {
    const raw = localStorage.getItem(SESSION_KEY);
    return raw ? (JSON.parse(raw) as AuthSession) : null;
  } catch {
    return null;
  }
}

export function saveStoredSession(session: AuthSession | null): void {
  if (!session) {
    localStorage.removeItem(SESSION_KEY);
  } else {
    localStorage.setItem(SESSION_KEY, JSON.stringify(session));
  }
}

async function fetchWithTimeout(url: string, init: RequestInit, timeoutMs = DEFAULT_TIMEOUT_MS): Promise<Response> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...init, signal: controller.signal });
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new Error("Délai réseau dépassé (connexion trop lente ou coupée). Vos saisies locales restent en sécurité.");
    }
    throw err;
  } finally {
    window.clearTimeout(timer);
  }
}

async function tryRefreshSession(): Promise<AuthSession | null> {
  if (refreshInFlight) return refreshInFlight;

  refreshInFlight = (async () => {
    const stored = loadStoredSession();
    if (!stored?.refresh_token) return null;
    try {
      const res = await fetchWithTimeout(`${API_BASE}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: stored.refresh_token }),
      });
      if (!res.ok) return null;
      const nextSession = (await res.json()) as AuthSession;
      saveStoredSession(nextSession);
      window.dispatchEvent(new CustomEvent("agrosmart:session-refreshed", { detail: nextSession }));
      return nextSession;
    } catch {
      return null;
    } finally {
      refreshInFlight = null;
    }
  })();

  return refreshInFlight;
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  token?: string,
  _retried = false
): Promise<T> {
  const headers = new Headers(options.headers || {});
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const activeToken = token || loadStoredSession()?.access_token;
  if (activeToken && !path.startsWith("/auth/login") && !path.startsWith("/auth/register")) {
    headers.set("Authorization", `Bearer ${activeToken}`);
  }

  const res = await fetchWithTimeout(`${API_BASE}${path}`, { ...options, headers });

  // Renouvellement transparent du JWT expiré sur 401
  if (res.status === 401 && !_retried && !path.startsWith("/auth/")) {
    const refreshed = await tryRefreshSession();
    if (refreshed?.access_token) {
      return apiRequest<T>(path, options, refreshed.access_token, true);
    }
    saveStoredSession(null);
    window.dispatchEvent(new Event("agrosmart:session-expired"));
    throw new Error("Votre session a expiré. Veuillez vous reconnecter (vos données hors ligne sont conservées).");
  }

  if (res.status === 204) {
    return undefined as unknown as T;
  }

  const text = await res.text();
  let data: unknown = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { message: text };
  }

  if (!res.ok) {
    const errObj = data as { error?: { message?: string }; detail?: string };
    const isHtml = (res.headers.get("content-type") || "").includes("text/html");
    const msg =
      errObj?.error?.message ||
      (typeof errObj?.detail === "string"
        ? errObj.detail
        : isHtml
          ? "Serveur API backend non connecté sur cette version statique. Les modules hors-ligne (Accueil, Atlas Visuel, Carte Satellite) restent 100 % disponibles."
          : `Erreur HTTP ${res.status}`);
    throw new Error(msg);
  }
  return data as T;
}

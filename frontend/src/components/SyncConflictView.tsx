import React, { useEffect, useState } from "react";
import { fr } from "../i18n/fr";
import {
  enqueueOperation,
  listQueuedOperations,
  QueuedOperation,
  removeQueuedOperation,
} from "../lib/offlineDb";
import { runSyncQueue } from "../lib/syncEngine";

/**
 * SCR-09 : Centre de synchronisation hors ligne & Résolution explicite des conflits 409 (EXG-SYNC-01).
 */
export const SyncConflictView: React.FC<{
  token: string;
  isOnline: boolean;
  onQueueChanged: () => void;
}> = ({ token, isOnline, onQueueChanged }) => {
  const [ops, setOps] = useState<QueuedOperation[]>([]);
  const [syncing, setSyncing] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const refresh = async () => {
    const list = await listQueuedOperations();
    setOps(list);
    onQueueChanged();
  };

  useEffect(() => {
    void refresh();
  }, []);

  const handleSyncNow = async () => {
    setError(null);
    setMessage(null);
    if (!isOnline) {
      setError("Vous êtes hors ligne. La synchronisation démarrera dès le retour du réseau.");
      return;
    }
    setSyncing(true);
    try {
      const res = await runSyncQueue(token);
      setMessage(`Synchronisation terminée : ${res.applied} appliquée(s), ${res.conflicts} conflit(s), ${res.errors} erreur(s).`);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Échec de synchronisation.");
    } finally {
      setSyncing(false);
    }
  };

  const handleKeepServer = async (opId: string) => {
    await removeQueuedOperation(opId);
    setMessage("Version serveur conservée ; opération locale retirée.");
    await refresh();
  };

  const handleRebaseAndRetry = async (op: QueuedOperation) => {
    if (!op.server_version) return;
    await enqueueOperation({
      ...op,
      base_version: op.server_version,
      status: "pending",
      error_message: undefined,
    });
    setMessage("Opération recalée sur la version serveur actuelle. Cliquez sur Synchroniser maintenant pour appliquer avec historique.");
    await refresh();
  };

  return (
    <div className="card">
      <h2>Centre de synchronisation & Conflits (SCR-09)</h2>
      <p className="muted">
        Toutes vos saisies hors ligne sont conservées dans IndexedDB avec un identifiant unique anti-doublon.
        Aucun conflit de version n'est écrasé silencieusement.
      </p>

      {message && <div className="banner banner-ok">{message}</div>}
      {error && <div className="banner banner-error">{error}</div>}

      <button className="btn btn-primary" type="button" onClick={handleSyncNow} disabled={syncing || !isOnline}>
        {syncing ? "Synchronisation..." : "Synchroniser maintenant"}
      </button>

      <div style={{ marginTop: 14 }}>
        {ops.length === 0 ? (
          <p className="muted">Tout est synchronisé : aucune opération en attente.</p>
        ) : (
          ops.map((op) => (
            <div key={op.client_operation_id} className="card">
              <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 6 }}>
                <strong>{op.entity_type} ({op.action})</strong>
                <span className={`badge ${op.status === "conflict" ? "badge-danger" : op.status === "synced" ? "badge-online" : "badge-warn"}`}>
                  {fr.syncStatus[op.status]}
                </span>
              </div>
              <div className="muted">ID : {op.client_operation_id.slice(0, 8)}… • {op.created_at}</div>
              {op.error_message && <p style={{ color: "#991b1b" }}>{op.error_message}</p>}

              {op.status === "conflict" && (
                <div className="grid-2" style={{ marginTop: 8 }}>
                  <div className="card" style={{ background: "#fffbeb" }}>
                    <strong>Votre modification locale :</strong>
                    <pre style={{ whiteSpace: "pre-wrap", fontSize: "0.82rem" }}>{JSON.stringify(op.payload, null, 2)}</pre>
                  </div>
                  <div className="card" style={{ background: "#ecfdf5" }}>
                    <strong>Version serveur actuelle (v{op.server_version}) :</strong>
                    <pre style={{ whiteSpace: "pre-wrap", fontSize: "0.82rem" }}>{JSON.stringify(op.server_state, null, 2)}</pre>
                  </div>
                  <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                    <button type="button" className="btn btn-secondary" onClick={() => void handleKeepServer(op.client_operation_id)}>
                      Garder la version serveur
                    </button>
                    <button type="button" className="btn btn-primary" onClick={() => void handleRebaseAndRetry(op)}>
                      Appliquer ma version (avec historique)
                    </button>
                  </div>
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
};


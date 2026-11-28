/**
 * Moteur de synchronisation offline-first (Section 24 & Annexe 6).
 * Envoie les opérations en attente par lot et expose clairement les conflits 409 sans écrasement.
 */

import { apiRequest } from "./api";
import { enqueueOperation, listQueuedOperations, QueuedOperation } from "./offlineDb";

interface SyncPushResult {
  client_operation_id: string;
  status: "applied" | "duplicate" | "conflict" | "error";
  http_status: number;
  entity_id?: string;
  server_version?: number;
  server_state?: Record<string, unknown>;
  error_message?: string;
}

export async function runSyncQueue(token: string): Promise<{
  applied: number;
  conflicts: number;
  errors: number;
}> {
  const all = await listQueuedOperations();
  const pending = all.filter((o) => o.status === "pending" || o.status === "error");
  if (pending.length === 0) {
    return { applied: 0, conflicts: 0, errors: 0 };
  }

  const resp = await apiRequest<{ results: SyncPushResult[] }>(
    "/sync/push",
    {
      method: "POST",
      body: JSON.stringify({
        operations: pending.map((op) => ({
          client_operation_id: op.client_operation_id,
          entity_type: op.entity_type,
          action: op.action,
          entity_id: op.entity_id,
          parent_id: op.parent_id,
          base_version: op.base_version,
          payload: op.payload,
        })),
      }),
    },
    token
  );

  let applied = 0;
  let conflicts = 0;
  let errors = 0;

  const mapById = new Map<string, QueuedOperation>(pending.map((p) => [p.client_operation_id, p]));

  for (const r of resp.results) {
    const op = mapById.get(r.client_operation_id);
    if (!op) continue;
    if (r.status === "applied" || r.status === "duplicate") {
      op.status = "synced";
      op.entity_id = r.entity_id ?? op.entity_id;
      op.server_version = r.server_version;
      op.error_message = undefined;
      applied++;
    } else if (r.status === "conflict") {
      op.status = "conflict";
      op.server_version = r.server_version;
      op.server_state = r.server_state;
      op.error_message = r.error_message || "Conflit détecté avec le serveur.";
      conflicts++;
    } else {
      op.status = "error";
      op.error_message = r.error_message || `Erreur HTTP ${r.http_status}`;
      errors++;
    }
    await enqueueOperation(op);
  }

  return { applied, conflicts, errors };
}


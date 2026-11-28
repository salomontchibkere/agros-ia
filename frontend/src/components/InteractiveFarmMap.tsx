import React, { useMemo, useRef, useState } from "react";

export interface GeoPoint {
  lat: number;
  lon: number;
}

export interface MapPlotPin {
  plot_id: string;
  plot_name: string;
  farm_name: string;
  region: string;
  area_value: string;
  area_unit: string;
  approx_lat: number | null;
  approx_lon: number | null;
  boundary_geojson?: { points?: GeoPoint[]; area_m2?: number } | null;
}

type LayerMode = "satellite" | "osm" | "offline";

const TILE_SIZE = 256;

function latLonToWorldPx(lat: number, lon: number, zoom: number): { x: number; y: number } {
  const scale = TILE_SIZE * Math.pow(2, zoom);
  const clampedLat = Math.max(-85.0511, Math.min(85.0511, lat));
  const sinLat = Math.sin((clampedLat * Math.PI) / 180);
  const x = ((lon + 180) / 360) * scale;
  const y = (0.5 - Math.log((1 + sinLat) / (1 - sinLat)) / (4 * Math.PI)) * scale;
  return { x, y };
}

function worldPxToLatLon(x: number, y: number, zoom: number): GeoPoint {
  const scale = TILE_SIZE * Math.pow(2, zoom);
  const lon = (x / scale) * 360 - 180;
  const n = Math.PI - (2 * Math.PI * y) / scale;
  const lat = (180 / Math.PI) * Math.atan(0.5 * (Math.exp(n) - Math.exp(-n)));
  return {
    lat: Math.round(lat * 100000) / 100000,
    lon: Math.round(lon * 100000) / 100000,
  };
}

export function computePolygonPerimeterM(pts: GeoPoint[]): number {
  if (pts.length < 2) return 0;
  const R = 6371000;
  let dist = 0;
  const count = pts.length >= 3 ? pts.length : pts.length - 1;
  for (let i = 0; i < count; i++) {
    const a = pts[i];
    const b = pts[(i + 1) % pts.length];
    const dLat = ((b.lat - a.lat) * Math.PI) / 180;
    const dLon = ((b.lon - a.lon) * Math.PI) / 180;
    const lat1 = (a.lat * Math.PI) / 180;
    const lat2 = (b.lat * Math.PI) / 180;
    const h = Math.sin(dLat / 2) ** 2 + Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLon / 2) ** 2;
    dist += 2 * R * Math.asin(Math.min(1, Math.sqrt(h)));
  }
  return Math.round(dist);
}

const CHAD_PRESETS: Array<{ label: string; lat: number; lon: number; zoom: number }> = [
  { label: "Tchad", lat: 12.1, lon: 17.0, zoom: 5 },
  { label: "N'Djamena", lat: 12.1348, lon: 15.0557, zoom: 14 },
  { label: "Moundou", lat: 8.5667, lon: 16.0833, zoom: 14 },
  { label: "Sarh", lat: 9.1429, lon: 18.3923, zoom: 14 },
  { label: "Doba", lat: 8.65, lon: 16.85, zoom: 14 },
  { label: "Pala", lat: 9.3642, lon: 14.9046, zoom: 14 },
  { label: "Abéché", lat: 13.8292, lon: 20.8324, zoom: 13 },
  { label: "Bol (Lac)", lat: 13.4586, lon: 14.7147, zoom: 13 },
];

/**
 * Carte interactive Web Mercator légère (Satellite Esri / OpenStreetMap / Hors-ligne) sans dépendance externe.
 * Permet le clic direct pour tracer un polygone de parcelle (Area Audit), le zoom, le glisser-déplacer et la sélection des parcelles.
 */
export const InteractiveFarmMap: React.FC<{
  isOnline: boolean;
  plots: MapPlotPin[];
  selectedPlotId: string;
  polygonPoints: GeoPoint[];
  drawingEnabled: boolean;
  onToggleDrawing: () => void;
  onAddPoint: (pt: GeoPoint) => void;
  onSelectPlot: (plotId: string) => void;
  areaHa: number;
  areaM2: number;
}> = ({
  isOnline,
  plots,
  selectedPlotId,
  polygonPoints,
  drawingEnabled,
  onToggleDrawing,
  onAddPoint,
  onSelectPlot,
  areaHa,
  areaM2,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [layer, setLayer] = useState<LayerMode>(isOnline ? "satellite" : "offline");
  const [center, setCenter] = useState<GeoPoint>({ lat: 12.1348, lon: 15.0557 });
  const [zoom, setZoom] = useState<number>(14);
  const [tileErrors, setTileErrors] = useState<number>(0);

  const dragRef = useRef<{ startX: number; startY: number; startWorldX: number; startWorldY: number; moved: boolean } | null>(null);

  const viewW = 760;
  const viewH = 380;
  const effectiveLayer: LayerMode = !isOnline ? "offline" : layer;
  const centerWorld = useMemo(() => latLonToWorldPx(center.lat, center.lon, zoom), [center.lat, center.lon, zoom]);
  const perimeterM = useMemo(() => computePolygonPerimeterM(polygonPoints), [polygonPoints]);

  const tiles = useMemo(() => {
    if (effectiveLayer === "offline") return [];
    const maxTile = Math.pow(2, zoom);
    const leftPx = centerWorld.x - viewW / 2;
    const topPx = centerWorld.y - viewH / 2;
    const minTx = Math.floor(leftPx / TILE_SIZE) - 1;
    const maxTx = Math.floor((leftPx + viewW) / TILE_SIZE) + 1;
    const minTy = Math.max(0, Math.floor(topPx / TILE_SIZE) - 1);
    const maxTy = Math.min(maxTile - 1, Math.floor((topPx + viewH) / TILE_SIZE) + 1);

    const out: Array<{ key: string; url: string; left: number; top: number }> = [];
    for (let tx = minTx; tx <= maxTx; tx++) {
      const wrappedTx = ((tx % maxTile) + maxTile) % maxTile;
      for (let ty = minTy; ty <= maxTy; ty++) {
        const url =
          effectiveLayer === "satellite"
            ? `https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/${zoom}/${ty}/${wrappedTx}`
            : `https://tile.openstreetmap.org/${zoom}/${wrappedTx}/${ty}.png`;
        out.push({
          key: `${effectiveLayer}-${zoom}-${tx}-${ty}`,
          url,
          left: tx * TILE_SIZE - leftPx,
          top: ty * TILE_SIZE - topPx,
        });
      }
    }
    return out;
  }, [effectiveLayer, zoom, centerWorld.x, centerWorld.y]);

  const projectToView = (pt: GeoPoint): { x: number; y: number } => {
    const wp = latLonToWorldPx(pt.lat, pt.lon, zoom);
    return {
      x: wp.x - centerWorld.x + viewW / 2,
      y: wp.y - centerWorld.y + viewH / 2,
    };
  };

  const handlePointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    (e.currentTarget as HTMLDivElement).setPointerCapture(e.pointerId);
    dragRef.current = {
      startX: e.clientX,
      startY: e.clientY,
      startWorldX: centerWorld.x,
      startWorldY: centerWorld.y,
      moved: false,
    };
  };

  const handlePointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    const d = dragRef.current;
    if (!d) return;
    const dx = e.clientX - d.startX;
    const dy = e.clientY - d.startY;
    if (Math.hypot(dx, dy) > 5) {
      d.moved = true;
      const rect = containerRef.current?.getBoundingClientRect();
      const scaleX = rect && rect.width > 0 ? viewW / rect.width : 1;
      const scaleY = rect && rect.height > 0 ? viewH / rect.height : 1;
      const next = worldPxToLatLon(d.startWorldX - dx * scaleX, d.startWorldY - dy * scaleY, zoom);
      setCenter(next);
    }
  };

  const handlePointerUp = (e: React.PointerEvent<HTMLDivElement>) => {
    const d = dragRef.current;
    dragRef.current = null;
    if (!d || d.moved || !drawingEnabled) return;
    const rect = containerRef.current?.getBoundingClientRect();
    if (!rect || rect.width === 0 || rect.height === 0) return;
    const clickX = ((e.clientX - rect.left) / rect.width) * viewW;
    const clickY = ((e.clientY - rect.top) / rect.height) * viewH;
    const worldX = centerWorld.x - viewW / 2 + clickX;
    const worldY = centerWorld.y - viewH / 2 + clickY;
    onAddPoint(worldPxToLatLon(worldX, worldY, zoom));
  };

  const centerOnSelectedPlot = () => {
    if (polygonPoints.length > 0) {
      const lat = polygonPoints.reduce((s, p) => s + p.lat, 0) / polygonPoints.length;
      const lon = polygonPoints.reduce((s, p) => s + p.lon, 0) / polygonPoints.length;
      setCenter({ lat, lon });
      setZoom(16);
      return;
    }
    const found = plots.find((p) => p.plot_id === selectedPlotId);
    if (found?.approx_lat && found?.approx_lon) {
      setCenter({ lat: found.approx_lat, lon: found.approx_lon });
      setZoom(15);
    }
  };

  const locateMe = () => {
    if (!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setCenter({ lat: pos.coords.latitude, lon: pos.coords.longitude });
        setZoom(16);
      },
      () => {},
      { enableHighAccuracy: true, timeout: 8000 }
    );
  };

  const polyScreenPts = polygonPoints.map(projectToView);
  const polyPointsStr = polyScreenPts.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");

  return (
    <div>
      {/* Barre d'outils carte */}
      <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center", marginBottom: 8 }}>
        <button
          type="button"
          className={`nav-btn ${effectiveLayer === "satellite" ? "active" : ""}`}
          disabled={!isOnline}
          onClick={() => {
            setTileErrors(0);
            setLayer("satellite");
          }}
        >
          Satellite
        </button>
        <button
          type="button"
          className={`nav-btn ${effectiveLayer === "osm" ? "active" : ""}`}
          disabled={!isOnline}
          onClick={() => {
            setTileErrors(0);
            setLayer("osm");
          }}
        >
          Carte OSM
        </button>
        <button
          type="button"
          className={`nav-btn ${effectiveLayer === "offline" ? "active" : ""}`}
          onClick={() => setLayer("offline")}
        >
          Grille Hors-ligne
        </button>

        <button
          type="button"
          className={`btn ${drawingEnabled ? "btn-accent" : "btn-secondary"}`}
          style={{ minHeight: 38, padding: "5px 11px" }}
          onClick={onToggleDrawing}
        >
          {drawingEnabled ? "Tracé par clic : ACTIF" : "Activer tracé par clic"}
        </button>

        <button type="button" className="btn btn-secondary" style={{ minHeight: 38, padding: "5px 10px" }} onClick={() => setZoom((z) => Math.min(18, z + 1))}>
          Zoom +
        </button>
        <button type="button" className="btn btn-secondary" style={{ minHeight: 38, padding: "5px 10px" }} onClick={() => setZoom((z) => Math.max(5, z - 1))}>
          Zoom −
        </button>
        <button type="button" className="btn btn-secondary" style={{ minHeight: 38, padding: "5px 10px" }} onClick={centerOnSelectedPlot}>
          Centrer parcelle
        </button>
        <button type="button" className="btn btn-secondary" style={{ minHeight: 38, padding: "5px 10px" }} onClick={locateMe}>
          Ma position
        </button>
      </div>

      {/* Raccourcis bassins agricoles du Tchad */}
      <div style={{ display: "flex", gap: 5, flexWrap: "wrap", marginBottom: 8 }}>
        {CHAD_PRESETS.map((p) => (
          <button
            key={p.label}
            type="button"
            className="badge badge-info"
            style={{ border: "none", cursor: "pointer" }}
            onClick={() => {
              setCenter({ lat: p.lat, lon: p.lon });
              setZoom(p.zoom);
            }}
          >
            {p.label}
          </button>
        ))}
      </div>

      {/* Zone interactive */}
      <div
        ref={containerRef}
        className="map-stage"
        style={{
          position: "relative",
          width: "100%",
          aspectRatio: "2 / 1",
          minHeight: 280,
          overflow: "hidden",
          borderRadius: 12,
          border: "2px solid #166534",
          background: "#0f291e",
          cursor: drawingEnabled ? "crosshair" : "grab",
          touchAction: "none",
          userSelect: "none",
        }}
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
      >
        {/* Tuiles Satellite / OSM */}
        <svg
          viewBox={`0 0 ${viewW} ${viewH}`}
          preserveAspectRatio="none"
          style={{ position: "absolute", inset: 0, width: "100%", height: "100%", pointerEvents: "none" }}
        >
          {effectiveLayer === "offline" && (
            <>
              <rect x="0" y="0" width={viewW} height={viewH} fill="#0f291e" />
              {Array.from({ length: 12 }).map((_, i) => (
                <line key={`v-${i}`} x1={(i + 1) * (viewW / 12)} y1={0} x2={(i + 1) * (viewW / 12)} y2={viewH} stroke="rgba(134,239,172,0.14)" strokeWidth="1" />
              ))}
              {Array.from({ length: 6 }).map((_, i) => (
                <line key={`h-${i}`} x1={0} y1={(i + 1) * (viewH / 6)} x2={viewW} y2={(i + 1) * (viewH / 6)} stroke="rgba(134,239,172,0.14)" strokeWidth="1" />
              ))}
            </>
          )}

          {tiles.map((t) => (
            <image
              key={t.key}
              href={t.url}
              x={t.left}
              y={t.top}
              width={TILE_SIZE}
              height={TILE_SIZE}
              onError={() => setTileErrors((c) => c + 1)}
            />
          ))}

          {/* Polygones sauvegardés des autres parcelles */}
          {plots
            .filter((pl) => pl.plot_id !== selectedPlotId && pl.boundary_geojson?.points && pl.boundary_geojson.points.length >= 3)
            .map((pl) => {
              const pts = (pl.boundary_geojson?.points || []).map(projectToView);
              return (
                <polygon
                  key={`saved-${pl.plot_id}`}
                  points={pts.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ")}
                  fill="rgba(250, 204, 21, 0.22)"
                  stroke="#facc15"
                  strokeWidth="2"
                />
              );
            })}

          {/* Polygone actif en cours d'audit */}
          {polyScreenPts.length >= 2 && (
            <polygon
              points={polyPointsStr}
              fill="rgba(34, 197, 94, 0.32)"
              stroke="#ffffff"
              strokeWidth="2.5"
            />
          )}

          {/* Sommets bleus numérotés (style Area Audit) */}
          {polyScreenPts.map((pt, idx) => (
            <g key={`vtx-${idx}`}>
              <circle cx={pt.x} cy={pt.y} r="7" fill="#2563eb" stroke="#ffffff" strokeWidth="2.2" />
              <text x={pt.x + 10} y={pt.y + 4} fontSize="11" fontWeight="700" fill="#ffffff" stroke="#0f172a" strokeWidth="0.4">
                P{idx + 1}
              </text>
            </g>
          ))}

          {/* Repères des parcelles enregistrées */}
          {plots
            .filter((pl) => pl.approx_lat !== null && pl.approx_lon !== null)
            .map((pl) => {
              const pos = projectToView({ lat: pl.approx_lat as number, lon: pl.approx_lon as number });
              const isSel = pl.plot_id === selectedPlotId;
              return (
                <g key={`pin-${pl.plot_id}`} style={{ pointerEvents: "auto", cursor: "pointer" }} onClick={(ev) => { ev.stopPropagation(); onSelectPlot(pl.plot_id); }}>
                  <circle cx={pos.x} cy={pos.y} r={isSel ? 9 : 7} fill={isSel ? "#16a34a" : "#dc2626"} stroke="#fff" strokeWidth="2" />
                  <rect x={pos.x + 10} y={pos.y - 11} width={Math.max(76, pl.plot_name.length * 6.5)} height="19" rx="4" fill="rgba(15,23,42,0.82)" />
                  <text x={pos.x + 15} y={pos.y + 2} fontSize="10.5" fill="#fff">
                    {pl.plot_name} ({pl.area_value} {pl.area_unit})
                  </text>
                </g>
              );
            })}
        </svg>

        {/* Overlay infos géodésiques */}
        <div
          style={{
            position: "absolute",
            top: 8,
            left: 8,
            background: "rgba(15,23,42,0.84)",
            color: "#fff",
            padding: "6px 10px",
            borderRadius: 8,
            fontSize: "0.78rem",
            pointerEvents: "none",
          }}
        >
          <strong>{areaHa} ha</strong> ({Math.round(areaM2)} m²) • Périmètre : <strong>{perimeterM} m</strong> • Zoom {zoom}
          <div style={{ opacity: 0.85 }}>
            Centre : {center.lat.toFixed(4)}, {center.lon.toFixed(4)} {drawingEnabled ? "• Cliquez pour ajouter un coin" : "• Glissez pour déplacer"}
          </div>
        </div>

        {/* Attribution obligatoire */}
        <div
          style={{
            position: "absolute",
            bottom: 6,
            right: 8,
            background: "rgba(15,23,42,0.75)",
            color: "#e2e8f0",
            padding: "2px 7px",
            borderRadius: 5,
            fontSize: "0.7rem",
            pointerEvents: "none",
          }}
        >
          {effectiveLayer === "satellite"
            ? "Imagerie © Esri / Maxar"
            : effectiveLayer === "osm"
            ? "© OpenStreetMap contributors"
            : "Mode Grille Hors-ligne (zéro data)"}
          {tileErrors > 3 && effectiveLayer !== "offline" ? " • Réseau lent : passez en Grille Hors-ligne" : ""}
        </div>
      </div>
    </div>
  );
};


import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { MapContainer, TileLayer, Marker, Popup, useMap } from "react-leaflet";
import L from "leaflet";
import MarkerClusterGroup from "react-leaflet-cluster";
import "leaflet/dist/leaflet.css";
import "react-leaflet-cluster/dist/assets/MarkerCluster.css";
import "react-leaflet-cluster/dist/assets/MarkerCluster.Default.css";
import GlassCard from "../components/GlassCard";
import StatusTerminal from "../components/StatusTerminal";
import Skeleton from "../components/Skeleton";
import { useTranslation } from 'react-i18next';
import { api } from "../lib/api";
import type { Market } from "../lib/types";

// Stadia Maps tile layers — API key loaded from VITE_STADIA_API_KEY env var.
// Falls back to free OSM tiles if the key is not configured (e.g. missing Vercel env var).
const _STADIA_KEY = import.meta.env.VITE_STADIA_API_KEY ?? "";
const TILE_DARK = _STADIA_KEY
  ? `https://tiles.stadiamaps.com/tiles/alidade_smooth_dark/{z}/{x}/{y}{r}.png?api_key=${_STADIA_KEY}`
  : "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const TILE_LIGHT = _STADIA_KEY
  ? `https://tiles.stadiamaps.com/tiles/alidade_smooth/{z}/{x}/{y}{r}.png?api_key=${_STADIA_KEY}`
  : "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const TILE_ATTRIBUTION = _STADIA_KEY
  ? '&copy; <a href="https://stadiamaps.com/">Stadia Maps</a> &copy; <a href="https://openmaptiles.org/">OpenMapTiles</a> &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
  : '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>';

function getActiveTile() {
  return document.documentElement.classList.contains("light")
    ? TILE_LIGHT
    : TILE_DARK;
}

function getScoreColor(score: number | null) {
  if (score === null) return "text-on-surface-variant";
  return score >= 85
    ? "text-secondary"
    : score >= 70
      ? "text-neon"
      : "text-error";
}

function getScoreBg(score: number | null) {
  if (score === null) return "bg-outline-variant";
  return score >= 85 ? "bg-secondary" : score >= 70 ? "bg-neon" : "bg-error";
}

interface CustomDivIcon extends L.DivIcon {
  options: L.DivIconOptions & { score?: number | null };
}

interface CustomMarkerCluster {
  getChildCount: () => number;
  getAllChildMarkers: () => L.Marker[];
}

const createCustomIcon = (score: number | null) => {
  const hex = score === null ? "#a6a6a6" : score >= 85 ? "#b5d25e" : score >= 70 ? "#c3f400" : "#ffb4ab";
  const icon = L.divIcon({
    className: "custom-leaflet-icon bg-transparent",
    html: `<div style="
      width:14px;height:14px;
      background-color:${hex};
      border:2px solid rgba(0,0,0,0.8);
      transform:rotate(45deg);
      box-shadow:0 0 15px ${hex}80;
    "></div>`,
    iconSize: [20, 20],
    iconAnchor: [10, 10],
    popupAnchor: [0, -14],
  }) as CustomDivIcon;
  icon.options.score = score;
  return icon;
};

const createClusterIcon = (cluster: CustomMarkerCluster) => {
  const count = cluster.getChildCount();
  const childMarkers = cluster.getAllChildMarkers();

  let sum = 0;
  let scoreCount = 0;
  childMarkers.forEach((marker) => {
    const icon = marker.getIcon() as CustomDivIcon;
    const score = icon?.options?.score;
    if (typeof score === "number") {
      sum += score;
      scoreCount++;
    }
  });

  const avgScore = scoreCount > 0 ? Math.round(sum / scoreCount) : 0;
  const hex = scoreCount === 0 ? "#a6a6a6" : avgScore >= 85 ? "#b5d25e" : avgScore >= 70 ? "#c3f400" : "#ffb4ab";

  let size = 36;
  if (count > 50) size = 44;
  if (count > 200) size = 52;

  return L.divIcon({
    className: "custom-leaflet-cluster bg-transparent",
    html: `<div style="
      width: ${size}px;
      height: ${size}px;
      background-color: var(--glass-bg);
      border: 2px solid ${hex};
      border-radius: 50%;
      color: ${hex};
      display: flex;
      align-items: center;
      justify-content: center;
      font-family: monospace;
      font-weight: bold;
      font-size: ${size > 44 ? "0.85rem" : "0.75rem"};
      box-shadow: 0 0 15px ${hex}60, inset 0 0 10px ${hex}30;
      backdrop-filter: blur(4px);
      transition: transform 0.25s cubic-bezier(0.4, 0, 0.2, 1);
    " onmouseenter="this.style.transform='scale(1.1)'" onmouseleave="this.style.transform='scale(1)'">
      ${count}
    </div>`,
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
  });
};

function RecenterMap({ center }: { center: [number, number] }) {
  const map = useMap();
  useEffect(() => {
    map.setView(center, map.getZoom());
  }, [center, map]);
  return null;
}

export default function MarketMapPage() {
  const { t } = useTranslation();

  const [markers, setMarkers] = useState<Market[]>([]);
  const [selected, setSelected] = useState<Market | null>(null);
  const [loading, setLoading] = useState(true);
  const [errorKey, setErrorKey] = useState("");
  const [tileUrl, setTileUrl] = useState(getActiveTile);
  const [mapCenter, setMapCenter] = useState<[number, number]>([22.5726, 88.3639]);
  const [regionName, setRegionName] = useState("KOLKATA");

  // Watch for theme class changes on <html> without depending on custom events
  useEffect(() => {
    const observer = new MutationObserver(() => setTileUrl(getActiveTile()));
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["class"],
    });
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    const nearKolkata = (lat: number, lng: number) =>
      Math.abs(lat - 22.5726) < 0.3 && Math.abs(lng - 88.3639) < 0.3;

    async function loadDefaultMarkets() {
      const res = await api.getMarkets();
      setMarkers(res.markets || []);
      setSelected(null);
      setRegionName(res.source === "sample" ? "KOLKATA SAMPLE" : "VENDOR DATA");
      const firstMarket = res.markets?.[0];
      setMapCenter(firstMarket ? [firstMarket.lat, firstMarket.lng] : [22.5726, 88.3639]);
    }

    async function fetchLiveMarkets(lat: number, lng: number) {
      setLoading(true);
      setErrorKey("");
      try {
        const res = await api.getLiveMarkets(lat, lng);
        if ((res.markets || []).length === 0 && nearKolkata(lat, lng)) {
          await loadDefaultMarkets();
        } else {
          setMarkers(res.markets || []);
          setSelected(null);
        }
      } catch (err) {
        if (nearKolkata(lat, lng)) {
          try {
            await loadDefaultMarkets();
          } catch {
            setMarkers([]);
            setErrorKey('marketMap.failedLoadMarketData');
          }
        } else {
          setMarkers([]);
          setErrorKey('marketMap.failedLoadMarketData');
        }
        console.error("Live market fetch error:", err);
      } finally {
        setLoading(false);
      }
    }

    if ("geolocation" in navigator) {
      setLoading(true);
      navigator.geolocation.getCurrentPosition(
        (position) => {
          const { latitude, longitude } = position.coords;
          setMapCenter([latitude, longitude]);
          setRegionName("LIVE GPS");
          fetchLiveMarkets(latitude, longitude);
        },
        (err) => {
          console.warn("Geolocation denied or failed; showing Kolkata locations.", err);
          loadDefaultMarkets()
            .catch(() => setErrorKey('marketMap.failedLoadMarkets'))
            .finally(() => setLoading(false));
        },
        { timeout: 10000, enableHighAccuracy: false }
      );
    } else {
      loadDefaultMarkets()
        .catch(() => setErrorKey('marketMap.failedLoadMarkets'))
        .finally(() => setLoading(false));
    }
  }, []);

  return (
    <div className="h-[calc(100vh-4rem)] flex flex-col relative z-0">
      {/* Header */}
      <div className="px-6 md:px-16 py-6 bg-surface-low z-20 shadow-md">
        <StatusTerminal
          messages={[
            t('marketMap.trustMapTerminal'),
            `${t('marketMap.regionPrefix')}${regionName}`,
            loading ? t('marketMap.syncingDb') : errorKey ? t('marketMap.loadError') : `${t('marketMap.nodesPrefix')}${markers.length}`,
          ]}
          className="mb-3"
        />
        <div className="flex items-end justify-between gap-4">
          <h1 className="text-2xl md:text-3xl font-bold tracking-tight font-display">
            {t('marketMap.marketTrustTitle')} <span className="text-neon">{t('marketMap.mapTitle')}</span>
          </h1>
          <Link
            to="/leaderboard"
            className="text-[0.65rem] sm:text-xs font-mono tracking-widest text-on-surface hover:text-neon flex items-center border border-outline-variant/30 px-2 py-1 sm:px-3 sm:py-1.5 bg-surface-lowest transition-colors no-underline whitespace-nowrap"
          >
            {t('marketMap.leaderboardLink')}
          </Link>
        </div>
      </div>

      {/* Map */}
      <div className="flex-1 relative z-10 min-h-0 bg-surface-lowest">
        <MapContainer
          center={mapCenter}
          zoom={12}
          scrollWheelZoom={true}
          className="w-full h-full z-0"
        >
          <RecenterMap center={mapCenter} />
          <TileLayer
            url={tileUrl}
            attribution={TILE_ATTRIBUTION}
          />
          <MarkerClusterGroup
            chunkedLoading
            iconCreateFunction={createClusterIcon}
            showCoverageOnHover={false}
          >
            {markers.map((m) => (
              <Marker
                key={m.id}
                position={[m.lat, m.lng]}
                icon={createCustomIcon(m.score)}
                eventHandlers={{ click: () => setSelected(m) }}
              >
                <Popup className="brutalist-popup" closeButton={false}>
                  <div className="p-2 font-mono">
                    <div className="text-[0.65rem] font-bold text-[#e2e2e2] uppercase mb-1">
                      {m.name}
                    </div>
                    <div
                      className="text-[0.55rem] tracking-widest"
                      style={{
                        color: m.score === null ? "#a6a6a6" : m.score >= 85 ? "#b5d25e" : m.score >= 70 ? "#c3f400" : "#ffb4ab",
                      }}
                    >
                      {m.score === null ? t('marketMap.unrated') : `${t('marketMap.scorePrefix')}${m.score}`}
                      {m.vendors !== null ? ` | ${t('marketMap.vendorsPrefix')}${m.vendors}` : ''}
                    </div>
                    <div className="text-[0.55rem] mt-1 text-on-surface-variant">
                      {m.source === 'sample' ? t('marketMap.sampleData') : m.source === 'openstreetmap' ? t('marketMap.osmData') : ''}
                    </div>
                  </div>
                </Popup>
              </Marker>
            ))}
          </MarkerClusterGroup>
        </MapContainer>
      </div>

      {/* Bottom panel */}
      <div className="bg-surface-low px-6 md:px-16 py-6 z-20">
        {errorKey && (
          <p className="text-error font-mono text-xs tracking-widest text-center mb-4">
            {t(errorKey)}
          </p>
        )}

        {loading ? (
          /* SKELETON LOADER STATE */
          <GlassCard className="p-5" variant="tonal">
            <div className="flex items-start justify-between mb-3">
              <div className="space-y-2">
                <Skeleton className="h-6 w-32" />
                <Skeleton className="h-2 w-16" />
              </div>
              <div className="text-right space-y-2 flex flex-col items-end">
                <Skeleton className="h-8 w-12" />
                <Skeleton className="h-2 w-20" />
              </div>
            </div>
            <div className="h-1.5 w-full bg-surface-highest">
              <Skeleton className="h-full w-full" />
            </div>
          </GlassCard>
        ) : selected ? (
          /* SELECTED NODE STATE */
          <GlassCard className="p-5 animate-in" variant="tonal">
            <div className="flex items-start justify-between mb-3">
              <div>
                <h3 className="font-display text-lg font-bold">
                  {selected.name}
                </h3>
                <span className="font-mono text-[0.5625rem] tracking-widest text-on-surface-variant">
                  {selected.source === 'sample' ? t('marketMap.sampleData') : selected.source === 'openstreetmap' ? t('marketMap.osmData') : selected.vendors === null ? t('marketMap.noVerifiedScans') : `${selected.vendors} ${t('marketMap.vendorsLabel')}`}
                </span>
              </div>
              <div className="text-right">
                <span
                  className={`font-display text-3xl font-bold ${getScoreColor(selected.score)}`}
                >
                  {selected.score === null ? t('marketMap.unrated') : selected.score}
                </span>
                {selected.score !== null && <span className="block font-mono text-[0.5rem] tracking-widest text-on-surface-variant">{t('marketMap.avgFreshness')}</span>}
              </div>
            </div>
            {selected.score !== null && <div className="h-1.5 bg-surface-highest">
              <div
                className={`h-full ${getScoreBg(selected.score)} transition-all duration-500`}
                style={{ width: `${selected.score}%` }}
              />
            </div>}
          </GlassCard>
        ) : (
          /* IDLE/EMPTY STATE */
          <div className="text-center py-4">
            <span className="font-mono text-[0.6875rem] tracking-widest text-on-surface-variant">
              {markers.length === 0 ? t('marketMap.noFishMarkets') : t('marketMap.selectMarketNode')}
            </span>
          </div>
        )}

        <div className="flex items-center justify-center gap-6 mt-4">
          {[
            { l: t('marketMap.highTrust'), c: "bg-secondary" },
            { l: t('marketMap.mediumTrust'), c: "bg-neon" },
            { l: t('marketMap.lowTrust'), c: "bg-error" },
            { l: t('marketMap.unrated'), c: "bg-outline-variant" },
          ].map((x) => (
            <div key={x.l} className="flex items-center gap-2">
              <div className={`w-6 h-3 ${x.c} rounded-sm`} />
              <div className="text-[0.7rem] tracking-widest font-mono">{x.l}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

import { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import type { DiscoveryItem, Lang } from "../types";

interface NearbyMapProps {
  centerLat: number;
  centerLng: number;
  radiusKm: number;
  items: DiscoveryItem[];
  lang: Lang;
  onSelectItem: (item: DiscoveryItem) => void;
}

export function NearbyMap({ centerLat, centerLng, radiusKm, items, lang, onSelectItem }: NearbyMapProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<L.Map | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    if (!mapRef.current) {
      mapRef.current = L.map(el, { zoomControl: true }).setView([centerLat, centerLng], 11);
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap contributors",
        maxZoom: 18,
      }).addTo(mapRef.current);
    }

    const map = mapRef.current;
    map.setView([centerLat, centerLng], radiusKm <= 10 ? 12 : 11);

    // Clear previous layers except base tile layer
    map.eachLayer((layer) => {
      if (!(layer instanceof L.TileLayer)) {
        map.removeLayer(layer);
      }
    });

    // Farmer village center & search radius ring
    L.circle([centerLat, centerLng], {
      radius: radiusKm * 1000,
      color: "#1B5E20",
      fillColor: "#2E7D32",
      fillOpacity: 0.08,
      weight: 2,
      dashArray: "6 6",
    }).addTo(map);

    L.circleMarker([centerLat, centerLng], {
      radius: 9,
      color: "#ffffff",
      weight: 2,
      fillColor: "#1B5E20",
      fillOpacity: 1,
    })
      .bindPopup(lang === "te" ? "<strong>మీ గ్రామం (రైతు స్థానం)</strong>" : "<strong>Your Farm Area</strong>")
      .addTo(map);

    // Approximate worker/team pins (privacy-safe ~1km village zone before acceptance)
    items.forEach((item) => {
      if (item.approx_lat == null || item.approx_lng == null) return;
      const color = item.entity_type === "team" ? "#D97706" : "#0284C7";
      const marker = L.circleMarker([item.approx_lat, item.approx_lng], {
        radius: item.entity_type === "team" ? 11 : 8,
        color: "#ffffff",
        weight: 2,
        fillColor: color,
        fillOpacity: 0.9,
      }).addTo(map);

      const label = `${item.name} • ₹${item.daily_wage_per_worker}/day • ${item.available_slots_on_date} avail`;
      marker.bindTooltip(label, { direction: "top" });
      marker.on("click", () => onSelectItem(item));
    });
  }, [centerLat, centerLng, radiusKm, items, lang, onSelectItem]);

  useEffect(() => {
    return () => {
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
      }
    };
  }, []);

  return (
    <div className="pm-map-card">
      <div
        ref={containerRef}
        className="pm-map-canvas"
        role="region"
        aria-label={lang === "te" ? "దగ్గరలోని కూలీల మ్యాప్" : "Nearby workers OpenStreetMap view"}
      />
      <p className="pm-map-note">
        {lang === "te"
          ? "గోప్యత కోసం బుకింగ్‌కు ముందు సుమారు గ్రామ స్థానం మాత్రమే చూపబడుతుంది. బుకింగ్ ఆమోదించిన తర్వాత ఖచ్చితమైన స్థలం షేర్ చేయబడుతుంది."
          : "Approximate village location shown for privacy. Exact meeting location is shared only after booking confirmation."}
      </p>
    </div>
  );
}

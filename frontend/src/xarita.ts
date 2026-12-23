import { kesishadi } from "./geo.ts";
import type { Nuqta } from "./turlar.ts";

const ESRI = "https://server.arcgisonline.com/ArcGIS/rest/services/";
/** Esri rasmi 17-darajagacha hamma joyda bor; undan yaqinda bori kattalashtiriladi (2026-12-23 da 6 viloyatda tekshirilgan). */
const ENG_YAQIN_RASM = 17;

/** Xarita va unda chizilgan dala. Nuqtalar o'zgarsa `ozgardi` chaqiriladi. */
export class DalaXaritasi {
  readonly xarita: L.Map;
  nuqta: Nuqta[] = [];
  chizish = true;
  private belgilar: L.Marker[] = [];
  private readonly shakl: L.Polygon;
  private readonly sokin = matchMedia("(prefers-reduced-motion: reduce)");
  private readonly ozgardi: (tugadi: boolean) => void;

  constructor(id: string, ozgardi: (tugadi: boolean) => void) {
    this.ozgardi = ozgardi;
    this.xarita = L.map(id, {
      center: [41.3775, 64.5883], zoom: 6, minZoom: 5, maxZoom: 19, maxBounds: [[36.0, 54.0], [46.5, 74.5]], zoomControl: false,
    });
    this.xarita.attributionControl.setPrefix(false);
    const olcham = { maxNativeZoom: ENG_YAQIN_RASM, maxZoom: 19 };
    L.tileLayer(`${ESRI}World_Imagery/MapServer/tile/{z}/{y}/{x}`, { ...olcham, attribution: "Rasm: Esri World Imagery. Qidiruv: &copy; OpenStreetMap" }).addTo(this.xarita);
    L.tileLayer(`${ESRI}Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}`, olcham).addTo(this.xarita);
    L.control.zoom({ position: "topright", zoomInTitle: "Yaqinlashtirish", zoomOutTitle: "Uzoqlashtirish" }).addTo(this.xarita);
    this.shakl = L.polygon([], { color: "#ffffff", weight: 3, fillColor: "#10b981", fillOpacity: 0.28, interactive: false }).addTo(this.xarita);
    this.xarita.on("click", (e) => {
      if (!this.chizish || this.nuqta.length >= 60) return;
      this.nuqta.push([e.latlng.lat, e.latlng.lng]);
      this.chiz();
      this.ozgardi(true);
    });
  }

  qoy(n: Nuqta[]): void { this.nuqta = n; this.chiz(); this.ozgardi(true); }

  private bichim(): void {
    const yomon = this.nuqta.length > 2 && kesishadi(this.nuqta);
    this.shakl.setLatLngs(this.nuqta);
    this.shakl.setStyle({ color: yomon ? "#fb7185" : "#ffffff", fillColor: yomon ? "#fb7185" : "#10b981" });
  }

  private chiz(): void {
    this.belgilar.forEach((b) => b.remove());
    this.belgilar = this.nuqta.map((p, i) => {
      const b = L.marker(p, {
        draggable: true, title: `${i + 1}-burchak`, alt: `${i + 1}-burchak`, icon: L.divIcon({ className: "burchak", iconSize: [22, 22] }),
      }).addTo(this.xarita);
      b.on("drag", () => { const q = b.getLatLng(); this.nuqta[i] = [q.lat, q.lng]; this.bichim(); this.ozgardi(false); });
      b.on("dragend", () => this.ozgardi(true));
      return b;
    });
    this.bichim();
  }

  uchib(p: Nuqta, z: number): void {
    if (this.sokin.matches) this.xarita.setView(p, z); else this.xarita.flyTo(p, z, { duration: 1.2 });
  }

  /** Dalani ko'rinadigan joyga sig'diradi. tepa va past: ustidagi oynalar yopib turgan balandlik, px. */
  dalagaMosla(tepa = 0, past = 0): void {
    this.xarita.invalidateSize({ animate: false });
    if (this.nuqta.length < 2) return;
    this.xarita.fitBounds(L.latLngBounds(this.nuqta), { paddingTopLeft: [24, 24 + tepa], paddingBottomRight: [24, 24 + past], maxZoom: 18, animate: false });
  }
}

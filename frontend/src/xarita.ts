import { kesishadi } from "./geo.ts";
import { mapboxUrl, tiniqlik, zaxira } from "./qatlam.ts";
import type { Nuqta } from "./turlar.ts";

const ESRI = "https://server.arcgisonline.com/ArcGIS/rest/services/";
/** Esri rasmi 17-darajagacha hamma joyda bor; undan yaqinda bori kattalashtiriladi (2026-12-23 da 6 viloyatda tekshirilgan). */
const ENG_YAQIN_RASM = 17;
const havola = (url: string, matn: string) => `<a href="${url}" target="_blank" rel="noopener">${matn}</a>`;
/** Mapbox talabi: shu havolalar va logotip xaritada ko'rinib turadi (docs.mapbox.com/help/dive-deeper/attribution). */
const MAPBOX_MANBA = [
  havola("https://www.mapbox.com/about/maps", "&copy; Mapbox"), havola("https://www.openstreetmap.org/copyright", "&copy; OpenStreetMap"),
  havola("https://www.maxar.com/", "&copy; Maxar"), havola("https://apps.mapbox.com/feedback/", "Improve this map"),
].join(" ");

/** Xarita va unda chizilgan dala. Nuqtalar o'zgarsa `ozgardi` chaqiriladi. */
export class DalaXaritasi {
  readonly xarita: L.Map;
  nuqta: Nuqta[] = [];
  /** Bosilganda burchak qo'yiladimi. Ikki marta bosib yaqinlashtirish shu paytda o'chadi, aks holda ortiqcha burchak qo'yilardi. */
  private _chizish = true;
  get chizish(): boolean { return this._chizish; }
  set chizish(x: boolean) {
    this._chizish = x;
    if (x) this.xarita.doubleClickZoom.disable(); else this.xarita.doubleClickZoom.enable();
  }
  private belgilar: L.Marker[] = [];
  private readonly shakl: L.Polygon;
  private readonly sokin = matchMedia("(prefers-reduced-motion: reduce)");
  private readonly ozgardi: (tugadi: boolean) => void;

  constructor(id: string, ozgardi: (tugadi: boolean) => void) {
    this.ozgardi = ozgardi;
    this.xarita = L.map(id, {
      center: [41.3775, 64.5883], zoom: 6, minZoom: 5, maxZoom: 19, maxBounds: [[36.0, 54.0], [46.5, 74.5]], zoomControl: false, doubleClickZoom: false,
    });
    this.xarita.attributionControl.setPrefix(false);
    L.control.zoom({ position: "topright", zoomInTitle: "Yaqinlashtirish", zoomOutTitle: "Uzoqlashtirish" }).addTo(this.xarita);
    this.shakl = L.polygon([], { color: "#ffffff", weight: 3, fillColor: "#10b981", fillOpacity: 0.28, interactive: false }).addTo(this.xarita);
    this.xarita.on("click", (e) => {
      if (!this.chizish || this.nuqta.length >= 60) return;
      this.nuqta.push([e.latlng.lat, e.latlng.lng]);
      this.chiz();
      this.ozgardi(true);
    });
  }

  /** Asosiy xarita Mapbox. Kalit bo'lmasa yoki plitkalar kelmasa Esri. */
  fon(kalit: string | null): void {
    if (!kalit) { this.esri(); return; }
    const logo = new L.Control({ position: "bottomleft" });
    logo.onAdd = () => {
      const a = L.DomUtil.create("a", "mapbox-logo");
      a.href = "https://www.mapbox.com/";
      a.target = "_blank";
      a.rel = "noopener";
      a.setAttribute("aria-label", "Mapbox");
      return a;
    };
    // r: manzildagi {r} o'rniga qo'yiladi (Leaflet shablon funksiyasi, turlarida yo'q)
    const olcham = { tileSize: 512, zoomOffset: -1, maxZoom: 19, attribution: MAPBOX_MANBA, r: ({ z }: { z: number }) => tiniqlik(z, L.Browser.retina) };
    const qatlam = L.tileLayer(mapboxUrl(kalit), olcham);
    const { xato, yuklandi } = zaxira(() => { qatlam.remove(); logo.remove(); this.esri(); });
    qatlam.on("tileerror", xato).on("tileload", yuklandi).addTo(this.xarita);
    logo.addTo(this.xarita);
  }

  private esri(): void {
    const olcham = { maxNativeZoom: ENG_YAQIN_RASM, maxZoom: 19 };
    L.tileLayer(`${ESRI}World_Imagery/MapServer/tile/{z}/{y}/{x}`, { ...olcham, attribution: "Rasm: Esri World Imagery. Qidiruv: &copy; OpenStreetMap" }).addTo(this.xarita);
    L.tileLayer(`${ESRI}Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}`, olcham).addTo(this.xarita);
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

  /** Dalani ko'rinadigan joyga sig'diradi. tepa, past, ong: ustidagi oyna va tugmalar yopib turgan joy, px. */
  dalagaMosla(tepa = 0, past = 0, ong = 0): void {
    this.xarita.invalidateSize({ animate: false });
    if (this.nuqta.length < 2) return;
    this.xarita.fitBounds(L.latLngBounds(this.nuqta), { paddingTopLeft: [24, 24 + tepa], paddingBottomRight: [24 + ong, 24 + past], maxZoom: 18, animate: false });
  }
}

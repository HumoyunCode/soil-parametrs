/**
 * O'zbekiston Tuproq Qatlamlari Tahlili - Client Application
 * SoilGrids GIS Portal JavaScript
 */

let map = null;
let currentMarker = null;
let uzbekistanGeojsonLayer = null;
let currentSoilData = null;
let currentSelectedDepth = "0-5cm";
let depthProfileChart = null;
let showAllCrops = false;
let currentSoilAbortController = null;

// Iqlim (ob-havo) holati: tuproq javobidan alohida, bloklamaydigan so'rovlar bilan olinadi
const SOILONLY_NOTE = "Ob-havo ma'lumotlari yuklanmadi - tavsiya faqat tuproq ma'lumotlari bo'yicha hisoblandi.";
const WEATHER_UNAVAILABLE = "Ob-havo ma'lumotlari yuklanmadi";
let currentLandType = "sugoriladigan";   // sugoriladigan | lalmi
let currentDavr = "kuzatuv";              // kuzatuv (o'tgan mavsum) | prognoz (joriy mavsum: kuzatuv + C3S prognozi)
let currentRecommendation = null;        // /api/recommend javobi (faqat joriy nuqta + yer turi uchun)
let climateState = "idle";               // idle | loading | ready | error
let currentWeather = null;               // /api/weather javobi
let recommendAbortController = null;
let weatherAbortController = null;

// Boshlang'ich koordinatalar (Toshkent / O'zbekiston markazi)
let activeLat = 41.2485;
let activeLon = 69.1723;
let lastSuccessfulLat = 41.2485;
let lastSuccessfulLon = 69.1723;
let errorBannerTimer = null;

function rollbackState() {
  activeLat = lastSuccessfulLat;
  activeLon = lastSuccessfulLon;
  createOrMoveMarker(lastSuccessfulLat, lastSuccessfulLon);
  const inputLat = document.getElementById("inputLat");
  const inputLon = document.getElementById("inputLon");
  if (inputLat) inputLat.value = lastSuccessfulLat;
  if (inputLon) inputLon.value = lastSuccessfulLon;
}

const NO_SOIL_DATA_MSG = "Bu nuqtada tuproq ma'lumoti yo'q (shahar, suv yoki toshloq yer). Yaqindagi ekin maydonini tanlang.";

// Tanlangan nuqtada tuproq ma'lumoti yo'q: marker shu nuqtada qoladi, eski nuqta natijasi tozalanadi.
// lastSuccessfulLat/Lon o'zgarmaydi.
function showNoSoilData(lat, lon) {
  activeLat = lat;
  activeLon = lon;
  createOrMoveMarker(lat, lon);
  const inputLat = document.getElementById("inputLat");
  const inputLon = document.getElementById("inputLon");
  if (inputLat) inputLat.value = lat;
  if (inputLon) inputLon.value = lon;

  if (recommendAbortController) recommendAbortController.abort();
  if (weatherAbortController) weatherAbortController.abort();
  currentSoilData = null;
  currentRecommendation = null;
  currentWeather = null;
  climateState = "idle";

  document.getElementById("dispLat").textContent = Number(lat).toFixed(4);
  document.getElementById("dispLon").textContent = Number(lon).toFixed(4);
  clearDepthCards(NO_SOIL_DATA_MSG);
  setEcCard(null, "");
  const lt = document.getElementById("layersTableBody");
  if (lt) lt.innerHTML = "";
  const cropList = document.getElementById("cropList");
  if (cropList) cropList.innerHTML = "";
  const wmsg = document.getElementById("weatherMessage");
  const wwrap = document.getElementById("weatherTableWrap");
  if (wmsg) { wmsg.textContent = ""; wmsg.style.display = "none"; }
  if (wwrap) { wwrap.innerHTML = ""; wwrap.style.display = "none"; }
  showErrorBanner(NO_SOIL_DATA_MSG);
}

function showErrorBanner(message) {
  const banner = document.getElementById("errorBanner");
  const bannerText = document.getElementById("errorBannerText");
  if (banner && bannerText) {
    bannerText.textContent = message;
    banner.style.display = "flex";
    // Oldingi bannerning timeri yangisini muddatidan oldin yopib qo'ymasligi uchun
    clearTimeout(errorBannerTimer);
    errorBannerTimer = setTimeout(() => {
      banner.style.display = "none";
    }, 8000);
  } else {
    console.error(message);
  }
}

// Server xato javobidan (FastAPI: detail satr yoki ro'yxat) o'qiladigan xabarni ajratib oladi
async function readErrorDetail(response, fallback) {
  let detail = fallback;
  try {
    const errJson = await response.json();
    if (errJson && errJson.detail) {
      if (typeof errJson.detail === "string") {
        detail = errJson.detail;
      } else if (Array.isArray(errJson.detail) && errJson.detail.length > 0) {
        detail = errJson.detail[0].msg || JSON.stringify(errJson.detail[0]);
      }
    }
  } catch (e) {}
  return detail;
}

document.addEventListener("DOMContentLoaded", () => {
  initMap();
  loadUzbekistanBoundary();
  loadRegionsList();
  loadWeights();
  setupEventListeners();
  // Ilk tahlilni boshlash
  fetchSoilData(activeLat, activeLon);
});

/* ==========================================================================
   Xarita (Leaflet.js) Sozlamalari
   ========================================================================== */
function initMap() {
  // Basemap qatlamlari
  const satelliteLayer = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    {
      attribution: "Tiles &copy; Esri &mdash; World Imagery",
      maxZoom: 18,
    }
  );

  const darkMatterLayer = L.tileLayer(
    "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",
    {
      attribution: "&copy; OpenStreetMap &copy; CARTO",
      subdomains: "abcd",
      maxZoom: 19,
    }
  );

  const osmLayer = L.tileLayer(
    "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
    {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19,
    }
  );

  const topoLayer = L.tileLayer(
    "https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png",
    {
      attribution: "&copy; OpenTopoMap contributors",
      maxZoom: 17,
    }
  );

  // Xaritani O'zbekiston markaziga yo'naltirish
  map = L.map("map", {
    center: [41.3775, 64.5883],
    zoom: 6.2,
    minZoom: 5.5,
    maxBounds: [
      [36.0, 54.0],
      [46.5, 74.5],
    ],
    layers: [satelliteLayer], // Default: Sun'iy yo'ldosh
    zoomControl: false,
  });

  // Zoom boshqaruvini pastki o'ng burchakka joylash
  L.control.zoom({ position: "bottomright" }).addTo(map);

  // Qatlamlar almashtirgichi (Layer Control)
  const baseMaps = {
    "🛰️ Sun'iy yo'ldosh (Esri)": satelliteLayer,
    "🗺️ Qorong'u rejim (Dark Matter)": darkMatterLayer,
    "🏔️ Relyef / Topografik": topoLayer,
    "🚗 Standart ko'cha (OSM)": osmLayer,
  };

  L.control.layers(baseMaps, null, { position: "topright" }).addTo(map);

  // Boshlang'ich marker
  createOrMoveMarker(activeLat, activeLon);

  // Xaritada sichqoncha bosilganda
  map.on("click", (e) => {
    const lat = parseFloat(e.latlng.lat.toFixed(5));
    const lon = parseFloat(e.latlng.lng.toFixed(5));
    updateSelectedPoint(lat, lon);
  });

  // Sichqoncha harakatlanganda HUD koordinatalarini ko'rsatish
  map.on("mousemove", (e) => {
    const hudLat = document.getElementById("hudLat");
    const hudLon = document.getElementById("hudLon");
    if (hudLat && hudLon) {
      hudLat.textContent = e.latlng.lat.toFixed(4);
      hudLon.textContent = e.latlng.lng.toFixed(4);
    }
  });
}

/* ==========================================================================
   O'zbekiston Chegarasi (GeoJSON)
   ========================================================================== */
async function loadUzbekistanBoundary() {
  try {
    const res = await fetch("/api/geojson/uzbekistan");
    if (!res.ok) return;
    const geojsonData = await res.json();

    uzbekistanGeojsonLayer = L.geoJSON(geojsonData, {
      style: {
        color: "#06b6d4",
        weight: 2.5,
        opacity: 0.9,
        fillColor: "#10b981",
        fillOpacity: 0.06,
        dashArray: "4, 6",
      },
    }).addTo(map);

    // O'zbekiston hududiga moslab xaritani sig'dirish
    map.fitBounds(uzbekistanGeojsonLayer.getBounds(), {
      padding: [30, 30],
    });
  } catch (err) {
    console.warn("Uzbekistan GeoJSON yuklanmadi:", err);
  }
}

/* ==========================================================================
   Marker Boshqaruvi
   ========================================================================== */
function createOrMoveMarker(lat, lon) {
  const customIcon = L.divIcon({
    className: "custom-marker-wrapper",
    html: `
      <div class="custom-pin-pulse"></div>
      <div class="custom-pin"></div>
    `,
    iconSize: [32, 32],
    iconAnchor: [16, 32],
  });

  if (currentMarker) {
    currentMarker.setLatLng([lat, lon]);
  } else {
    currentMarker = L.marker([lat, lon], {
      icon: customIcon,
      draggable: true,
      title: "Tanlangan tuproq nuqtasi (Suring yoki bosing)",
    }).addTo(map);

    currentMarker.on("dragend", (e) => {
      const pos = e.target.getLatLng();
      updateSelectedPoint(
        parseFloat(pos.lat.toFixed(5)),
        parseFloat(pos.lng.toFixed(5))
      );
    });
  }
}

function updateSelectedPoint(lat, lon) {
  activeLat = lat;
  activeLon = lon;

  createOrMoveMarker(lat, lon);

  // Input qiymatlarini yangilash
  const inputLat = document.getElementById("inputLat");
  const inputLon = document.getElementById("inputLon");
  if (inputLat) inputLat.value = lat;
  if (inputLon) inputLon.value = lon;

  fetchSoilData(lat, lon);
}

/* ==========================================================================
   Tezkor Hududlar (Presets)
   ========================================================================== */
async function loadRegionsList() {
  const select = document.getElementById("regionSelect");
  if (!select) return;

  try {
    const res = await fetch("/api/regions");
    const json = await res.json();
    if (json.status === "success") {
      select.innerHTML = '<option value="">-- Viloyatni tanlang --</option>';
      json.regions.forEach((r, idx) => {
        const opt = document.createElement("option");
        opt.value = `${r.lat},${r.lon}`;
        opt.textContent = `${r.name}`;
        select.appendChild(opt);
      });
    }
  } catch (err) {
    console.error("Hududlar ro'yxatini yuklashda xatolik:", err);
  }
}

/* ==========================================================================
   Vaznlar (API orqali dinamik yuklanadi)
   ========================================================================== */
async function loadWeights() {
  try {
    const res = await fetch("/api/weights");
    if (!res.ok) return;
    const json = await res.json();
    if (json.status === "success" && json.weights) {
      updateWeightsUI(json.weights);
    }
  } catch (err) {
    console.warn("Vaznlar API dan olinmadi:", err);
  }
}

function updateWeightsUI(weights) {
  const el = document.getElementById("calcWeightsVal");
  if (el && weights) {
    const show = (w) => (w === null || w === undefined ? "-" : w);
    el.textContent = `pH ${show(weights.ph)} / Gumus ${show(weights.gumus)} / Tek ${show(weights.tekstura)}`
      + (weights.ec !== undefined ? ` / EC ${show(weights.ec)}` : "")
      + (weights.bdod !== undefined ? ` / Zichlik ${show(weights.bdod)}` : "")
      + (weights.azot !== undefined ? ` / Azot ${show(weights.azot)}` : "");
  }
}

// Sho'rlanish (HWSD v2.0): EC va ESP qiymati, eng yaqin katak izohi, kuchli sho'rlanish ulushi ogohlantirishi
function renderSalinityInfo(sal) {
  const el = document.getElementById("salinityInfo");
  if (!el) return;
  if (!sal || sal.available !== true) {
    el.innerHTML = `<div class="salinity-info">Sho'rlanish ma'lumoti yo'q</div>`;
    return;
  }
  const num = (v) => (v === null || v === undefined ? "—" : escapeHtml(v));
  let html = `<div class="salinity-info">Sho'rlanish (0-30 sm): EC ${num(sal.ec_0_30)} dS/m, ESP ${num(sal.esp_0_30)} %`
    + ` <small>taxminiy (HWSD v2.0, ~1 km)</small>`;
  if (sal.masofa_km > 0) {
    html += `<br><small>eng yaqin ma'lumotli katak, ${escapeHtml(sal.masofa_km)} km</small>`;
  }
  html += `</div>`;
  if (sal.saline_share_pct > 0) {
    html += `<div class="salinity-info salinity-share-warning">Maydonning ${escapeHtml(sal.saline_share_pct)}% ida `
      + `kuchli sho'rlanish ehtimoli (EC ≥ 4 dS/m)</div>`;
  }
  el.innerHTML = html;
}

/* ==========================================================================
   Tekstura Tasnifi (USDA & O'zbekcha)
   ========================================================================== */
const TEXTURE_DICT = {
  "clay": { usda: "Clay", uz: "Gilli tuproq", category: "Og'ir mexanik tarkibli" },
  "sandy clay": { usda: "Sandy clay", uz: "Qumli gilli tuproq", category: "Og'ir" },
  "silty clay": { usda: "Silty clay", uz: "Sozli gilli tuproq", category: "Og'ir sozli" },
  "sandy clay loam": { usda: "Sandy clay loam", uz: "Qumloq og'ir qumoq", category: "O'rta-og'ir qumloq" },
  "clay loam": { usda: "Clay loam", uz: "Og'ir qumoq", category: "Og'ir qumoq" },
  "silty clay loam": { usda: "Silty clay loam", uz: "Sozloq og'ir qumoq", category: "O'rta-og'ir sozloq" },
  "sand": { usda: "Sand", uz: "Qumli tuproq", category: "O'ta engil qum" },
  "loamy sand": { usda: "Loamy sand", uz: "Qumloq tuproq", category: "Engil qumloq" },
  "sandy loam": { usda: "Sandy loam", uz: "Engil qumoq", category: "Engil mexanik tarkibli" },
  "loam": { usda: "Loam", uz: "O'rta qumoq", category: "O'rta mexanik tarkibli (Optimal)" },
  "silt loam": { usda: "Silt loam", uz: "Sozli qumoq", category: "O'rta qumoq" },
  "silt": { usda: "Silt", uz: "Changli soz", category: "Changli engil" },
};

function classifyTexture(clay, sand, silt) {
  const total = clay + sand + silt;
  let c = clay, s = sand, si = silt;
  if (total > 0) {
    c = (clay / total) * 100.0;
    s = (sand / total) * 100.0;
    si = (silt / total) * 100.0;
  }
  let key = "loam";
  if (si + 1.5 * c < 15) {
    key = "sand";
  } else if (si + 1.5 * c >= 15 && si + 2 * c < 30) {
    key = "loamy sand";
  } else if ((c >= 7 && c < 20 && s > 52 && si + 2 * c >= 30) || (c < 7 && si < 50 && si + 2 * c >= 30)) {
    key = "sandy loam";
  } else if (c >= 7 && c < 27 && si >= 28 && si < 50 && s <= 52) {
    key = "loam";
  } else if ((si >= 50 && c >= 12 && c < 27) || (si >= 50 && si < 80 && c < 12)) {
    key = "silt loam";
  } else if (si >= 80 && c < 12) {
    key = "silt";
  } else if (c >= 20 && c < 35 && si < 28 && s > 45) {
    key = "sandy clay loam";
  } else if (c >= 27 && c < 40 && s > 20 && s <= 45) {
    key = "clay loam";
  } else if (c >= 27 && c < 40 && s <= 20) {
    key = "silty clay loam";
  } else if (c >= 35 && s > 45) {
    key = "sandy clay";
  } else if (c >= 40 && si >= 40) {
    key = "silty clay";
  } else if (c >= 40 && s <= 45 && si < 40) {
    key = "clay";
  }
  return TEXTURE_DICT[key] || { usda: "Loam", uz: "O'rta qumoq", category: "O'rta mexanik tarkibli" };
}

/* ==========================================================================
   Tahlil Ma'lumotlarini Olish (API)
   ========================================================================== */
async function fetchSoilData(lat, lon) {
  if (currentSoilAbortController) {
    currentSoilAbortController.abort();
  }
  const controller = new AbortController();
  currentSoilAbortController = controller;
  const signal = controller.signal;
  const isCurrent = () => currentSoilAbortController === controller;
  const makeAbortError = () => Object.assign(new Error("aborted"), { name: "AbortError" });

  // Timerlar har bir so'rovga alohida (lokal): eski so'rov yangisining timerini o'chirib qo'ymaydi
  let clientTimedOut = false;

  const delayedMsgEl = document.getElementById("loadingDelayedMsg");
  if (delayedMsgEl) delayedMsgEl.style.display = "none";

  showLoading(true);

  // 8 soniyadan so'ng ogohlantirish ko'rsatish
  const delayedTimer = setTimeout(() => {
    if (delayedMsgEl && isCurrent()) delayedMsgEl.style.display = "block";
  }, 8000);

  // 100 soniyadan so'ng mijoz tomonida so'rovni bekor qilish
  const clientTimer = setTimeout(() => {
    clientTimedOut = true;
    controller.abort();
  }, 100000);

  try {
    const response = await fetch(`/api/soil?lat=${lat}&lon=${lon}`, { signal });
    if (signal.aborted) throw makeAbortError();

    if (!response.ok) {
      const detail = await readErrorDetail(response, "Server xatoligi yuz berdi");
      if (signal.aborted) throw makeAbortError();
      if (response.status === 404) {
        showNoSoilData(lat, lon);
        return;
      }
      rollbackState();
      showErrorBanner(detail);
      return;
    }

    const json = await response.json();
    // Eskirgan (abort qilingan) so'rov javobi yangisining holatini bosib ketmasligi kerak
    if (signal.aborted) throw makeAbortError();

    if (json.status === "success" && json.data) {
      lastSuccessfulLat = lat;
      lastSuccessfulLon = lon;
      currentSoilData = json.data;
      beginClimateLoad();
      renderSoilData(currentSoilData);
      loadClimate(lat, lon);
    } else {
      rollbackState();
      showErrorBanner("Tuproq ma'lumotlarini olishda xatolik yuz berdi.");
    }
  } catch (error) {
    if (error.name === "AbortError") {
      if (clientTimedOut) {
        rollbackState();
        showErrorBanner("Server javob bermadi. Qayta urinib ko'ring.");
      }
      return;
    }
    console.error("Server bilan aloqa xatoligi:", error);
    rollbackState();
    showErrorBanner("Serverga ulanib bo'lmadi. Iltimos qayta urining.");
  } finally {
    clearTimeout(delayedTimer);
    clearTimeout(clientTimer);
    if (isCurrent()) {
      if (delayedMsgEl) delayedMsgEl.style.display = "none";
      showLoading(false);
    }
  }
}

/* ==========================================================================
   Natijalarni UI da Ko'rsatish
   ========================================================================== */
function renderSoilData(data) {
  const coords = data.coordinates;
  const assessment = data.assessment;
  const layers = data.layers;

  // 1. Manzil va Ma'lumot Manbasi
  document.getElementById("dispLat").textContent = coords.lat.toFixed(4);
  document.getElementById("dispLon").textContent = coords.lon.toFixed(4);
  document.getElementById("zoneName").textContent = data.zone_name;

  const badge = document.getElementById("sourceBadge");
  if (badge) {
    badge.className = "source-badge live";
    badge.innerHTML = "● Jonli ISRIC SoilGrids";
  }
  document.getElementById("sourceNote").textContent = data.source_note;

  if (assessment && assessment.weights) {
    updateWeightsUI(assessment.weights);
  }
  renderSalinityInfo(data.salinity);

  // 2. Tanlangan qatlam bo'yicha kartochkalarni yangilash
  updateDepthMetrics(currentSelectedDepth);

  // 3. Grafiklarni yangilash
  try {
    renderDepthProfileChart(layers);
  } catch (err) {
    console.error("Grafiklarni chizishda xatolik:", err);
  }

  // 4. Ekinlar Mosligi Modeli
  try {
    renderCropRecommendations(assessment, currentSelectedDepth);
  } catch (err) {
    console.error("Ekinlar tavsiyasini chizishda xatolik:", err);
  }

  // 5. Barcha qatlamlar jadvali
  try {
    renderLayersTable(layers, assessment);
  } catch (err) {
    console.error("Jadvalni to'ldirishda xatolik:", err);
  }
}

// Qatlam kartochkalarini "ma'lumot yo'q" holatiga o'tkazadi (hech qanday boshqa qatlam qiymati ko'rsatilmaydi)
function clearDepthCards(message) {
  document.getElementById("valPh").textContent = "-";
  document.getElementById("badgePh").textContent = "Ma'lumot yo'q";
  document.getElementById("badgePh").className = "metric-badge badge-unknown";

  document.getElementById("valSoc").textContent = "-";
  document.getElementById("valGumus").textContent = "-";
  document.getElementById("badgeGumus").textContent = "Ma'lumot yo'q";
  document.getElementById("badgeGumus").className = "metric-badge badge-unknown";

  document.getElementById("valNitrogen").textContent = "-";
  document.getElementById("valCec").textContent = "-";
  document.getElementById("valBdod").textContent = "-";

  document.getElementById("clayVal").textContent = "-";
  document.getElementById("sandVal").textContent = "-";
  document.getElementById("siltVal").textContent = "-";
  document.getElementById("barClay").style.width = "0%";
  document.getElementById("barSand").style.width = "0%";
  document.getElementById("barSilt").style.width = "0%";

  document.getElementById("textureName").textContent = message;
  document.getElementById("textureCategory").textContent = "-";
  document.getElementById("humusStock").textContent = message;
}

/* ==========================================================================
   Sho'rlanish (EC) kartochkasi: FAO sinflari (dS/m)
   ========================================================================== */
function ecClass(ec) {
  if (typeof ec !== "number" || !Number.isFinite(ec)) return { text: "Ma'lumot yo'q", cls: "badge-unknown" };
  if (ec >= 16) return { text: "Juda kuchli", cls: "badge-danger" };
  if (ec >= 8) return { text: "Kuchli", cls: "badge-danger" };
  if (ec >= 4) return { text: "O'rtacha", cls: "badge-warning" };
  if (ec >= 2) return { text: "Kuchsiz", cls: "badge-info" };
  return { text: "Sho'rlanmagan", cls: "badge-success" };
}

function fmtEc(ec) {
  return (typeof ec === "number" && Number.isFinite(ec)) ? ec.toFixed(2) : "-";
}

// Qatlam (yoki 0-30cm) uchun EC; ma'lumot yo'q bo'lsa null (hech qachon to'qima qiymat emas)
function ecForDepth(depthKey, assessment) {
  const num = (v) => (typeof v === "number" && Number.isFinite(v) ? v : null);
  if (depthKey === "0-30cm") {
    const sal = currentSoilData ? currentSoilData.salinity : null;
    return (sal && sal.available === true) ? num(sal.ec_0_30) : null;
  }
  const rec = ((assessment || {}).recommendations_by_depth || {})[depthKey];
  return rec ? num(rec.ec) : null;
}

function setEcCard(ec, note) {
  const val = document.getElementById("valEc");
  const badge = document.getElementById("badgeEc");
  const noteEl = document.getElementById("ecNote");
  const c = ecClass(ec);
  if (val) val.textContent = fmtEc(ec);
  if (badge) {
    badge.textContent = c.text;
    badge.className = `metric-badge ${c.cls}`;
  }
  if (noteEl) noteEl.textContent = note || "";
}

function updateEcCard(depthKey) {
  const assessment = (currentSoilData && currentSoilData.assessment) || {};
  const ec = ecForDepth(depthKey, assessment);
  let note;
  if (ec !== null) {
    note = "HWSD v2.0, ~1 km, taxminiy";
  } else if (depthKey === "30-60cm" || depthKey === "60-100cm") {
    note = "HWSD faqat 0–40 sm";
  } else {
    note = "HWSD v2.0 ma'lumoti yo'q";
  }
  setEcCard(ec, note);
}

function updateDepthMetrics(depthKey) {
  if (!currentSoilData) return;
  updateEcCard(depthKey);

  const assessment = currentSoilData.assessment || {};
  const recErrors = assessment.recommendation_errors || {};
  let layer = (currentSoilData.layers && currentSoilData.layers[depthKey]) ? currentSoilData.layers[depthKey] : null;

  // Agar 0-30cm (haydalma qatlam) bo'lsa
  if (depthKey === "0-30cm") {
    const wp = assessment.weighted_profile || {};
    if (!wp || Object.keys(wp).length === 0 || wp.ph === undefined) {
      const reason = recErrors["0-30cm"] || "0-30 sm ma'lumotlari yetarli emas";
      clearDepthCards(`Bu qatlam uchun hisoblanmadi: ${reason}`);
      return;
    }

    const l0 = (currentSoilData.layers && currentSoilData.layers["0-5cm"]) || {};
    const l1 = (currentSoilData.layers && currentSoilData.layers["5-15cm"]) || {};
    const l2 = (currentSoilData.layers && currentSoilData.layers["15-30cm"]) || {};

    const phVal = wp.ph;
    const somVal = wp.gumus;
    const socVal = somVal != null ? Number((somVal / 1.724 * 10).toFixed(2)) : null;
    const nVal = (l0.nitrogen?.value != null && l1.nitrogen?.value != null && l2.nitrogen?.value != null)
      ? Number(((l0.nitrogen.value * 5 + l1.nitrogen.value * 10 + l2.nitrogen.value * 15) / 30).toFixed(2))
      : null;
    const cecVal = (l0.cec?.value != null && l1.cec?.value != null && l2.cec?.value != null)
      ? Number(((l0.cec.value * 5 + l1.cec.value * 10 + l2.cec.value * 15) / 30).toFixed(1))
      : null;
    const bdVal = (l0.bdod?.value != null && l1.bdod?.value != null && l2.bdod?.value != null)
      ? Number(((l0.bdod.value * 5 + l1.bdod.value * 10 + l2.bdod.value * 15) / 30).toFixed(2))
      : null;

    layer = {
      phh2o: { value: phVal },
      gumus: { value: somVal },
      soc: { value: socVal },
      nitrogen: { value: nVal },
      cec: { value: cecVal },
      bdod: { value: bdVal },
      clay: { value: wp.gil },
      sand: { value: wp.qum },
      silt: { value: wp.chang },
    };
  }

  // Qatlam umuman yo'q yoki bo'sh ({} - backend bu chuqurlik uchun hech narsa bermagan)
  if (!layer || Object.keys(layer).length === 0) {
    const reason = recErrors[depthKey];
    clearDepthCards(reason ? `Bu qatlam uchun hisoblanmadi: ${reason}` : "Bu qatlam uchun ma'lumot yo'q");
    return;
  }

  // pH
  const phVal = (layer.phh2o && layer.phh2o.value != null) ? layer.phh2o.value : "-";
  document.getElementById("valPh").textContent = phVal;
  let phBadgeText = "Neytral";
  let phBadgeClass = "badge-success";
  if (phVal === "-") {
    phBadgeText = "Ma'lumot yo'q";
    phBadgeClass = "badge-unknown";
  } else if (phVal < 6.5) {
    phBadgeText = "Kislotali";
    phBadgeClass = "badge-danger";
  } else if (phVal > 7.5 && phVal <= 8.2) {
    phBadgeText = "Kuchsiz ishqoriy";
    phBadgeClass = "badge-success";
  } else if (phVal > 8.2) {
    phBadgeText = "O'rtacha/Kuchli ishqoriy";
    phBadgeClass = "badge-warning";
  }
  const phBadge = document.getElementById("badgePh");
  phBadge.textContent = phBadgeText;
  phBadge.className = `metric-badge ${phBadgeClass}`;

  // SOC (Uglerod)
  const socVal = (layer.soc && layer.soc.value != null) ? layer.soc.value : "-";
  document.getElementById("valSoc").textContent = socVal;

  // Gumus (SOM %)
  const somVal = (layer.gumus && layer.gumus.value != null) ? layer.gumus.value : "-";
  document.getElementById("valGumus").textContent = somVal;
  let somBadgeText = "O'rtacha chirindi";
  let somBadgeClass = "badge-success";
  if (somVal === "-") {
    somBadgeText = "Ma'lumot yo'q";
    somBadgeClass = "badge-unknown";
  } else if (somVal < 0.8) {
    somBadgeText = "Juda kam gumus";
    somBadgeClass = "badge-danger";
  } else if (somVal < 1.2) {
    somBadgeText = "Kam gumus";
    somBadgeClass = "badge-warning";
  } else if (somVal >= 1.8) {
    somBadgeText = "Yuqori gumus";
    somBadgeClass = "badge-success";
  }
  const somBadge = document.getElementById("badgeGumus");
  somBadge.textContent = somBadgeText;
  somBadge.className = `metric-badge ${somBadgeClass}`;

  // Azot
  const nVal = (layer.nitrogen && layer.nitrogen.value != null) ? layer.nitrogen.value : "-";
  document.getElementById("valNitrogen").textContent = nVal;

  // CEC (Kation almashinuvi)
  const cecVal = (layer.cec && layer.cec.value != null) ? layer.cec.value : "-";
  document.getElementById("valCec").textContent = cecVal;

  // Zichlik (Bulk Density)
  const bdVal = (layer.bdod && layer.bdod.value != null) ? layer.bdod.value : "-";
  document.getElementById("valBdod").textContent = bdVal;

  // Tekstura foizlari va multi-bar
  const clayVal = (layer.clay && layer.clay.value != null) ? layer.clay.value : null;
  const sandVal = (layer.sand && layer.sand.value != null) ? layer.sand.value : null;
  const siltVal = (layer.silt && layer.silt.value != null) ? layer.silt.value : null;

  document.getElementById("clayVal").textContent = clayVal != null ? `${clayVal}%` : "-";
  document.getElementById("sandVal").textContent = sandVal != null ? `${sandVal}%` : "-";
  document.getElementById("siltVal").textContent = siltVal != null ? `${siltVal}%` : "-";

  document.getElementById("barClay").style.width = clayVal != null ? `${clayVal}%` : "0%";
  document.getElementById("barSand").style.width = sandVal != null ? `${sandVal}%` : "0%";
  document.getElementById("barSilt").style.width = siltVal != null ? `${siltVal}%` : "0%";

  // Tekstura sinfi backenddan olinadi (yaxlitlangan qiymatdan qayta hisoblanmaydi)
  let textureInfo = null;
  if (depthKey === "0-30cm") {
    textureInfo = assessment.texture || null;
  } else if (clayVal != null && sandVal != null && siltVal != null) {
    const bu = recommendationsUsda(assessment, depthKey);
    textureInfo = bu ? (TEXTURE_DICT[bu.toLowerCase().trim()] || { usda: bu, uz: bu, category: "-" })
                      : classifyTexture(clayVal, sandVal, siltVal);
  }
  if (textureInfo) {
    document.getElementById("textureName").textContent = `${textureInfo.uz} (${textureInfo.usda})`;
    document.getElementById("textureCategory").textContent = textureInfo.category;
  } else if (depthKey === "0-30cm") {
    document.getElementById("textureName").textContent = "Ma'lumot yo'q";
    document.getElementById("textureCategory").textContent = "Ma'lumot yo'q";
  } else {
    document.getElementById("textureName").textContent = "-";
    document.getElementById("textureCategory").textContent = "Ma'lumot yetarli emas";
  }

  // Gumus zaxirasi hisobi (t/ga)
  const depthThickness = getDepthThickness(depthKey);
  if (somVal !== "-" && bdVal !== "-") {
    const stock = (parseFloat(somVal) * parseFloat(bdVal) * depthThickness).toFixed(1);
    document.getElementById("humusStock").textContent = `~${stock} t/ga qatlam zaxirasi`;
  } else {
    document.getElementById("humusStock").textContent = "-";
  }
}

function recommendationsUsda(assessment, depthKey) {
  const r = (assessment.recommendations_by_depth || {})[depthKey];
  return (r && r.profile && r.profile.usda) ? r.profile.usda : null;
}

function getDepthThickness(depthKey) {
  if (depthKey === "0-5cm") return 5;
  if (depthKey === "5-15cm") return 10;
  if (depthKey === "15-30cm") return 15;
  if (depthKey === "30-60cm") return 30;
  if (depthKey === "60-100cm") return 40;
  if (depthKey === "0-30cm") return 30;
  return 20;
}

/* ==========================================================================
   Grafiklar (Chart.js)
   ========================================================================== */
function renderDepthProfileChart(layers) {
  const ctx = document.getElementById("depthProfileChart");
  if (!ctx) return;

  const depths = ["0-5cm", "5-15cm", "15-30cm", "30-60cm", "60-100cm"];
  const phData = [];
  const somData = [];
  const nData = [];

  depths.forEach((d) => {
    if (layers && layers[d]) {
      phData.push(layers[d].phh2o && layers[d].phh2o.value != null ? layers[d].phh2o.value : null);
      somData.push(layers[d].gumus && layers[d].gumus.value != null ? layers[d].gumus.value : null);
      nData.push(layers[d].nitrogen && layers[d].nitrogen.value != null ? layers[d].nitrogen.value : null);
    }
  });

  if (depthProfileChart) {
    depthProfileChart.destroy();
  }

  depthProfileChart = new Chart(ctx, {
    type: "line",
    data: {
      labels: depths,
      datasets: [
        {
          label: "pH darajasi",
          data: phData,
          borderColor: "#f59e0b",
          backgroundColor: "rgba(245, 158, 11, 0.15)",
          borderWidth: 2.5,
          tension: 0.35,
          pointRadius: 4,
          pointBackgroundColor: "#f59e0b",
          yAxisID: "yPh",
        },
        {
          label: "Gumus miqdori (%)",
          data: somData,
          borderColor: "#10b981",
          backgroundColor: "rgba(16, 185, 129, 0.15)",
          borderWidth: 2.5,
          tension: 0.35,
          pointRadius: 4,
          pointBackgroundColor: "#10b981",
          yAxisID: "ySom",
        },
        {
          label: "Umumiy Azot (g/kg)",
          data: nData,
          borderColor: "#06b6d4",
          backgroundColor: "rgba(6, 182, 212, 0.15)",
          borderWidth: 2,
          borderDash: [5, 5],
          tension: 0.35,
          pointRadius: 3,
          pointBackgroundColor: "#06b6d4",
          yAxisID: "ySom",
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: {
        mode: "index",
        intersect: false,
      },
      plugins: {
        legend: {
          labels: {
            color: "#9ca3af",
            font: { family: "Plus Jakarta Sans", size: 11 },
          },
        },
        tooltip: {
          backgroundColor: "rgba(17, 24, 39, 0.95)",
          titleColor: "#f9fafb",
          bodyColor: "#d1d5db",
          borderColor: "rgba(255, 255, 255, 0.1)",
          borderWidth: 1,
        },
      },
      scales: {
        x: {
          grid: { color: "rgba(255, 255, 255, 0.05)" },
          ticks: { color: "#9ca3af", font: { family: "JetBrains Mono", size: 11 } },
        },
        yPh: {
          type: "linear",
          position: "left",
          min: 6,
          max: 9.5,
          title: { display: true, text: "pH birligi", color: "#f59e0b" },
          grid: { color: "rgba(255, 255, 255, 0.05)" },
          ticks: { color: "#f59e0b" },
        },
        ySom: {
          type: "linear",
          position: "right",
          min: 0,
          title: { display: true, text: "Gumus (%) / Azot (g/kg)", color: "#10b981" },
          grid: { drawOnChartArea: false },
          ticks: { color: "#10b981" },
        },
      },
    },
  });
}

/* ==========================================================================
   Iqlim: yer turi, /api/recommend va /api/weather
   ========================================================================== */
function escapeHtml(v) {
  return String(v === null || v === undefined ? "" : v)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

function climateActiveFor(targetKey) {
  const r = currentRecommendation;
  return targetKey === "0-30cm" && !!r && !!r.iqlim && r.iqlim.used === true && Array.isArray(r.crop_suitability);
}

function landTypeName(t) {
  return t === "lalmi" ? "lalmi" : "sug'oriladigan";
}

// Yangi nuqta tanlanganda eski nuqtaning iqlim natijasi qolib ketmasligi uchun tozalaydi
function beginClimateLoad() {
  currentRecommendation = null;
  climateState = "loading";
  currentWeather = null;
  renderWeatherCard(null, "loading");
}

function loadClimate(lat, lon) {
  fetchClimateRecommendation(lat, lon);
  fetchWeatherData(lat, lon);
}

async function fetchClimateRecommendation(lat, lon) {
  if (recommendAbortController) recommendAbortController.abort();
  const controller = new AbortController();
  recommendAbortController = controller;
  const isCurrent = () => recommendAbortController === controller;
  const landType = currentLandType;
  const davr = currentDavr;

  currentRecommendation = null;
  climateState = "loading";
  refreshCropView();

  try {
    const response = await fetch(
      `/api/recommend?lat=${lat}&lon=${lon}&yer_turi=${encodeURIComponent(landType)}&davr=${encodeURIComponent(davr)}`,
      { signal: controller.signal }
    );
    if (controller.signal.aborted || !isCurrent()) return;
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const json = await response.json();
    if (controller.signal.aborted || !isCurrent()) return;
    if (!json || json.status !== "success" || !Array.isArray(json.crop_suitability)) {
      throw new Error("kutilmagan javob");
    }
    currentRecommendation = json;
    climateState = "ready";
  } catch (err) {
    if (err && err.name === "AbortError") return;
    if (!isCurrent()) return;
    console.error("Iqlim tavsiyasini olishda xatolik:", err);
    currentRecommendation = null;
    climateState = "error";
  }
  refreshCropView();
}

async function fetchWeatherData(lat, lon) {
  if (weatherAbortController) weatherAbortController.abort();
  const controller = new AbortController();
  weatherAbortController = controller;
  const isCurrent = () => weatherAbortController === controller;
  renderWeatherCard(null, "loading");

  try {
    const response = await fetch(`/api/weather?lat=${lat}&lon=${lon}`, { signal: controller.signal });
    if (controller.signal.aborted || !isCurrent()) return;
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const json = await response.json();
    if (controller.signal.aborted || !isCurrent()) return;
    // /api/weather javobi: {status, lat, lon, weather: {...}} - kartaga ichki "weather" beriladi
    const weather = json && typeof json.weather === "object" && json.weather !== null ? json.weather : null;
    if (!weather) throw new Error("kutilmagan javob");
    currentWeather = weather;
    renderWeatherCard(weather, "ready");
  } catch (err) {
    if (err && err.name === "AbortError") return;
    if (!isCurrent()) return;
    console.error("Ob-havo ma'lumotini olishda xatolik:", err);
    currentWeather = null;
    renderWeatherCard(null, "error");
  }
}

// Yer turi o'zgarganda faqat tavsiya qayta hisoblanadi (tuproq va ob-havo qayta so'ralmaydi)
function setLandType(type) {
  if (type !== "sugoriladigan" && type !== "lalmi") return;
  currentLandType = type;
  document.querySelectorAll(".land-type-btn").forEach((b) => {
    if (b.getAttribute("data-land-type") === type) b.classList.add("active");
    else b.classList.remove("active");
  });
  if (currentSoilData) {
    fetchClimateRecommendation(lastSuccessfulLat, lastSuccessfulLon);
  }
}

// Ob-havo manbai o'zgarganda faqat tavsiya qayta hisoblanadi
function setDavr(davr) {
  if (davr !== "kuzatuv" && davr !== "prognoz") return;
  currentDavr = davr;
  document.querySelectorAll(".davr-btn").forEach((b) => {
    if (b.getAttribute("data-davr") === davr) b.classList.add("active");
    else b.classList.remove("active");
  });
  if (currentSoilData) {
    fetchClimateRecommendation(lastSuccessfulLat, lastSuccessfulLon);
  }
}

// Ekinlar ro'yxatini joriy tanlangan qatlam bo'yicha qayta chizadi
function refreshCropView() {
  if (!currentSoilData || !currentSoilData.assessment) return;
  try {
    renderCropRecommendations(currentSoilData.assessment, currentSelectedDepth);
  } catch (err) {
    console.error("Ekinlar tavsiyasini chizishda xatolik:", err);
  }
}

function updateClimateNote(targetKey) {
  const el = document.getElementById("climateNote");
  if (!el) return;
  let text = "";
  let warn = false;
  if (targetKey !== "0-30cm") {
    text = "Bu qatlam faqat tuproq ma'lumotlari bo'yicha baholandi (iqlim hisobga olinmadi). Iqlim bilan hisoblangan tavsiya uchun \"0 - 30 sm (Haydalma)\" qatlamini tanlang.";
  } else if (climateState === "loading") {
    text = "Iqlim ma'lumotlari bilan hisoblanmoqda...";
  } else if (climateActiveFor("0-30cm")) {
    text = `${currentRecommendation.iqlim.message} Yer turi: ${landTypeName(currentRecommendation.yer_turi)}.`;
  } else if (climateState === "ready" && currentRecommendation && currentRecommendation.iqlim) {
    text = currentRecommendation.iqlim.message || SOILONLY_NOTE;
    warn = true;
  } else if (climateState === "error") {
    text = SOILONLY_NOTE;
    warn = true;
  }
  if (!text) {
    el.style.display = "none";
    el.textContent = "";
    return;
  }
  el.textContent = text;
  el.className = warn ? "climate-note warn" : "climate-note";
  el.style.display = "block";
}

function updateClimateWeightsUI(weights) {
  const el = document.getElementById("calcWeightsVal");
  if (!el || !weights) return;
  const show = (w) => (w === null || w === undefined ? "-" : w);
  el.textContent = `pH ${show(weights.ph)} / Gumus ${show(weights.gumus)} / Tek ${show(weights.tekstura)}`
    + (weights.ec !== undefined ? ` / EC ${show(weights.ec)}` : "")
    + (weights.bdod !== undefined ? ` / Zichlik ${show(weights.bdod)}` : "")
    + (weights.azot !== undefined ? ` / Azot ${show(weights.azot)}` : "")
    + ` / Harorat ${show(weights.harorat)} / Sovuqsiz ${show(weights.sovuqsiz)} / Suv ${show(weights.suv)}`;
}

function climateChipsHtml(c) {
  const chips = [];
  if (c.mu_ec !== undefined) {
    chips.push(`<span>EC μ: ${c.mu_ec === null ? "—" : escapeHtml(c.mu_ec)}</span>`);
  }
  if (c.mu_harorat !== null && c.mu_harorat !== undefined) {
    const t = (c.t_mavsum !== null && c.t_mavsum !== undefined) ? ` (${escapeHtml(c.t_mavsum)}°C)` : "";
    chips.push(`<span>Harorat μ: ${escapeHtml(c.mu_harorat)}${t}</span>`);
  }
  if (c.mu_sovuqsiz !== null && c.mu_sovuqsiz !== undefined) {
    chips.push(`<span>Sovuqsiz μ: ${escapeHtml(c.mu_sovuqsiz)}</span>`);
  }
  if (c.mu_suv !== null && c.mu_suv !== undefined) {
    const rainfed = currentRecommendation && currentRecommendation.yer_turi === "lalmi";
    const p = (rainfed && c.p_mavsum !== null && c.p_mavsum !== undefined) ? ` (${escapeHtml(c.p_mavsum)} mm)` : "";
    chips.push(`<span>Suv μ: ${escapeHtml(c.mu_suv)}${p}</span>`);
  }
  let ko = "";
  if (c.korsatkichlar) {
    const k = c.korsatkichlar;
    const v = (x) => (x === null || x === undefined ? "—" : escapeHtml(x));
    ko = `<div class="crop-climate-chips" title="ko'rsatkich, ballga kirmaydi"><span>GDD10: ${v(k.gdd10)}, ET0: ${v(k.et0_mm)} mm, P−ET0: ${v(k.suv_balansi_mm)} mm, issiq kunlar: ${v(k.issiq_kunlar)} (ko'rsatkich, ballga kirmaydi)</span></div>`;
  }
  if (chips.length === 0) return ko;
  return `<div class="crop-climate-chips" title="Iqlim omillari (FAO EcoCrop talablari, ERA5-Land 1991-2020 me'yori)">${chips.join("")}</div>` + ko;
}

const WEATHER_ROWS = [
  ["t_mean_c", "O'rtacha harorat", "°C", 1],
  ["precip_mm", "Yog'in", "mm", 0],
  ["et0_mm", "ET₀ (Hargreaves)", "mm", 0],
  ["water_balance_mm", "Suv balansi (yog'in − ET₀)", "mm", 0],
  ["gdd10", "Faol harorat yig'indisi (GDD, 10°C)", "°C·kun", 0],
  ["frost_free_days", "Sovuqsiz davr (o'rtacha)", "kun", 0],
  ["frost_free_days_p10", "Sovuqsiz davr (10 yilning 9 tasida kafolat)", "kun", 0],
  ["hot_days_35", "Issiq kunlar (>35°C)", "kun", 0],
];

function fmtMetric(v, digits) {
  return (typeof v === "number" && isFinite(v)) ? v.toFixed(digits) : "-";
}

const MONTH_LABELS = ["Yan", "Fev", "Mar", "Apr", "May", "Iyn", "Iyl", "Avg", "Sen", "Okt", "Noy", "Dek"];
const MONTH_ROWS = [
  ["t", "Harorat, °C", 1],
  ["p", "Yog'in, mm", 0],
  ["e", "ET₀, mm", 0],
  ["h", "Issiq kunlar (>35°C)", 0],
];

// Joriy yil oylik qatorlari (yanvardan oxirgi to'liq oygacha); qator bo'lmasa bo'sh qaytaradi
function monthlyTableHtml(recent) {
  const mon = recent && recent.monthly;
  if (!mon || !Array.isArray(mon.t) || mon.t.length === 0) return "";
  const n = Math.min(mon.t.length, 12);
  let head = "<th></th>";
  for (let i = 0; i < n; i++) head += `<th>${MONTH_LABELS[i]}</th>`;
  let body = "";
  MONTH_ROWS.forEach(([key, label, digits]) => {
    const series = Array.isArray(mon[key]) ? mon[key] : null;
    if (!series) return;                                           // eski fayllarda ET0/issiq kunlar yo'q
    let tds = "";
    for (let i = 0; i < n; i++) tds += `<td>${fmtMetric(series[i], digits)}</td>`;
    body += `<tr><td>${escapeHtml(label)}</td>${tds}</tr>`;
  });
  if (!body) return "";
  return `<div class="weather-sub">Oylar bo'yicha (joriy yil)</div>`
    + `<table class="weather-table weather-monthly"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
}

// C3S mavsumiy prognozi (6 oy); bo'lmasa bo'sh qaytaradi
function forecastTableHtml(forecast) {
  if (!forecast || !forecast.available || !Array.isArray(forecast.months) || !forecast.monthly) return "";
  const months = forecast.months;
  let head = "<th></th>";
  months.forEach((ym) => {
    const parts = String(ym).split("-");
    const mi = parseInt(parts[1], 10) - 1;
    const label = mi >= 0 && mi < 12 ? MONTH_LABELS[mi] : ym;
    head += `<th>${escapeHtml(label)} ${escapeHtml(String(parts[0]).slice(2))}</th>`;
  });
  let body = "";
  MONTH_ROWS.forEach(([key, label, digits]) => {
    const series = Array.isArray(forecast.monthly[key]) ? forecast.monthly[key] : null;
    if (!series) return;                                           // prognozda issiq kunlar yo'q
    let tds = "";
    for (let i = 0; i < months.length; i++) tds += `<td>${fmtMetric(series[i], digits)}</td>`;
    body += `<tr><td>${escapeHtml(label)}</td>${tds}</tr>`;
  });
  if (!body) return "";
  const s = forecast.source || {};
  const note = `${s.name || "C3S mavsumiy prognozi"}; ${s.type || ""}; ${s.resolution || ""}; `
    + `boshlanish: ${forecast.init || "?"}; katak: ${forecast.cell_lat}, ${forecast.cell_lon}`;
  return `<div class="weather-sub">Prognoz (keyingi ${months.length} oy)</div>`
    + `<table class="weather-table weather-monthly"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`
    + `<div class="weather-forecast-note">${escapeHtml(note)}</div>`;
}

function renderWeatherCard(data, state) {
  const msg = document.getElementById("weatherMessage");
  const wrap = document.getElementById("weatherTableWrap");
  const src = document.getElementById("weatherSource");
  if (!msg || !wrap || !src) return;

  const setMsg = (text, warn) => {
    msg.textContent = text;
    msg.className = warn ? "weather-message warn" : "weather-message";
    msg.style.display = text ? "block" : "none";
  };

  if (state === "loading") {
    setMsg("Ob-havo ma'lumotlari yuklanmoqda...", false);
    wrap.style.display = "none";
    wrap.innerHTML = "";
    src.textContent = "";
    return;
  }
  if (state === "error" || !data) {
    setMsg(WEATHER_UNAVAILABLE, true);
    wrap.style.display = "none";
    wrap.innerHTML = "";
    src.textContent = "";
    return;
  }

  const normals = data.normals || {};
  const recent = data.recent || {};
  const forecast = data.forecast || {};
  if (!normals.available && !recent.available && !forecast.available) {
    setMsg(data.message || WEATHER_UNAVAILABLE, true);
    wrap.style.display = "none";
    wrap.innerHTML = "";
    src.textContent = "";
    return;
  }

  // Asosiy bo'lim - joriy yil (kuzatilgan). Ko'p yillik me'yor ixtiyoriy: bo'lmasa shunchaki ko'rsatilmaydi.
  const showNormals = !!normals.available;
  if (!recent.available) {
    setMsg(`Joriy yil: ${WEATHER_UNAVAILABLE.toLowerCase()}`, true);
  } else {
    setMsg("", false);
  }

  const period = recent.available && recent.period
    ? `${escapeHtml(String(recent.period.start).slice(0, 4))} (${escapeHtml(recent.period.start)} — ${escapeHtml(recent.period.end)})`
    : "Joriy yil";
  const nm = normals.metrics || {};
  const rm = recent.metrics || {};
  let rows = "";
  WEATHER_ROWS.forEach(([key, label, unit, digits]) => {
    if (key === "frost_free_days_p10" && !showNormals) return;     // P10 faqat me'yor faylida bor
    rows += `<tr><td>${escapeHtml(label)}, ${escapeHtml(unit)}</td>`
      + (showNormals ? `<td>${fmtMetric(nm[key], digits)}</td>` : "")
      + `<td>${recent.available ? fmtMetric(rm[key], digits) : "-"}</td></tr>`;
  });
  let html = "";
  if (recent.available || showNormals) {
    html += `<table class="weather-table"><thead><tr><th></th>`
      + (showNormals ? `<th>1991–2020 me'yor (yillik)</th>` : "")
      + `<th>${period}</th></tr></thead><tbody>${rows}</tbody></table>`;
  }
  html += monthlyTableHtml(recent);
  html += forecastTableHtml(forecast);
  wrap.innerHTML = html;
  wrap.style.display = "block";

  const s = data.source || {};
  const loc = data.location || {};
  const parts = [];
  if (s.name) parts.push(`${s.name}; ${s.type || ""}; ${s.resolution || ""}`);
  if (loc.cell_lat !== undefined) {
    const elev = typeof loc.elevation_m === "number" ? `, balandlik ~${Math.round(loc.elevation_m)} m` : "";
    parts.push(`Katak markazi: ${loc.cell_lat}, ${loc.cell_lon}${elev}`);
  }
  if (s.et0_method) parts.push(`ET₀: ${s.et0_method}`);
  if (s.attribution) parts.push(s.attribution);
  src.textContent = parts.join(" • ");
}

/* ==========================================================================
   Ekinlar Mosligi va Tavsiyalar (PhD Faziy-Kosinus va Libix Modeli)
   ========================================================================== */
function renderCropRecommendations(assessment, depthKey) {
  if (!assessment) return;

  const activeDepth = depthKey || currentSelectedDepth || "0-5cm";
  const byDepth = assessment.recommendations_by_depth || {};
  const recErrors = assessment.recommendation_errors || {};

  const subTitle = document.getElementById("recDepthSubtitle");
  const container = document.getElementById("cropList");
  const calcPh = document.getElementById("calcPhVal");
  const calcGumus = document.getElementById("calcGumusVal");
  const calcText = document.getElementById("calcTextureVal");
  const warnBox = document.getElementById("salinityWarningBox");
  const warnText = document.getElementById("salinityWarningText");

  // Agar 'all' (jadval) tanlangan bo'lsa, '0-30cm' ni ko'rsatamiz
  const targetKey = (activeDepth === "all") ? "0-30cm" : activeDepth;

  if (subTitle) {
    subTitle.textContent = `Tanlangan qatlam: ${targetKey} bo'yicha`;
  }

  updateClimateNote(targetKey);

  // Iqlim bilan hisoblangan natija faqat 0-30 sm (haydalma) qatlam uchun; boshqa qatlamlar faqat tuproq bo'yicha
  const useClimate = climateActiveFor(targetKey);
  const methodBadge = document.getElementById("recMethodBadge");
  if (methodBadge) methodBadge.textContent = useClimate ? "Tuproq + iqlim" : "Faziy-Kosinus";

  // Rule 4: No silent substitution in UI
  if (!useClimate && !byDepth[targetKey]) {
    const reason = recErrors[targetKey] || "ushbu qatlam uchun ma'lumotlar to'liq emas";
    if (calcPh) calcPh.textContent = "-";
    if (calcGumus) calcGumus.textContent = "-";
    if (calcText) calcText.textContent = "-";
    if (warnBox) warnBox.style.display = "none";
    if (container) {
      // Server sababi HTML sifatida emas, matn sifatida qo'yiladi
      container.innerHTML = "";
      const msg = document.createElement("div");
      msg.style.cssText = "font-size: 13px; color: var(--accent-amber); text-align: center; padding: 16px;";
      msg.textContent = `Bu qatlam uchun hisoblanmadi: ${reason}`;
      container.appendChild(msg);
    }
    return;
  }

  const depthData = useClimate
    ? {
        crop_suitability: currentRecommendation.crop_suitability,
        profile: currentRecommendation.profile || (byDepth[targetKey] || {}).profile,
        warnings: currentRecommendation.warnings,
      }
    : byDepth[targetKey];
  const crops = depthData.crop_suitability || [];
  const profile = depthData.profile || {};
  const warnings = depthData.warnings || [];

  if (useClimate) {
    updateClimateWeightsUI(currentRecommendation.weights);
  } else if (assessment.weights) {
    updateWeightsUI(assessment.weights);
  }

  // 1. Tanlangan qatlam ko'rsatkichlari (pH, gumus, tekstura)
  if (calcPh) calcPh.textContent = profile.ph !== undefined ? profile.ph.toFixed(2) : "-";
  if (calcGumus) calcGumus.textContent = profile.gumus !== undefined ? `${profile.gumus.toFixed(2)} %` : "-";
  if (calcText) {
    calcText.textContent = profile.milliy_nom ? `${profile.milliy_nom} (${profile.milliy_sinf}-sinf)` : "-";
  }

  // 2. Ogohlantirishlar (sho'rlanish, pH xavfi)
  if (warnBox && warnText) {
    if (warnings && warnings.length > 0) {
      warnBox.style.display = "flex";
      warnText.innerHTML = warnings.map(w => `<div>${w}</div>`).join("");
    } else {
      warnBox.style.display = "none";
    }
  }

  // 3. Ekinlar ro'yxati
  if (!container) return;

  if (crops.length === 0) {
    container.innerHTML = `<div style="font-size: 12px; color: var(--text-muted); text-align: center; padding: 12px;">Ekinlar mosligi hisoblanmadi</div>`;
    return;
  }

  // Nechtasi ko'rsatilsin?
  const visibleCrops = showAllCrops ? crops : crops.slice(0, 4);

  let html = "";
  visibleCrops.forEach((c, idx) => {
    let badgeClass = "badge-mod";
    let fillClass = "fill-mod";
    let badgeLabel = "O'rtacha";

    if (c.status === "optimal") {
      badgeClass = "badge-opt";
      fillClass = "fill-opt";
      badgeLabel = "Optimal";
    } else if (c.status === "low") {
      badgeClass = "badge-low";
      fillClass = "fill-low";
      badgeLabel = "Past";
    } else if (c.status === "rejected" || c.s_final === 0) {
      badgeClass = "badge-rej";
      fillClass = "fill-rej";
      badgeLabel = "Yaroqsiz";
    }

    const isRej = c.k_hard === 0 || c.s_final === 0;
    const noteClass = isRej ? "crop-note rej" : "crop-note";
    const noteIcon = isRej
      ? '<i class="fa-solid fa-ban"></i>'
      : '<i class="fa-solid fa-circle-check" style="color: var(--accent-emerald);"></i>';

    const percentColor = c.s_final >= 0.8
      ? "var(--accent-emerald)"
      : (c.s_final > 0 ? "var(--accent-amber)" : "var(--text-muted)");

    const climateChips = c.iqlim_ishlatildi ? climateChipsHtml(c) : "";

    html += `
      <div class="crop-item">
        <div class="crop-item-top">
          <div class="crop-name-group">
            <span class="crop-rank">#${idx + 1}</span>
            <span class="crop-name">${c.ekin}</span>
          </div>
          <div class="crop-score-group">
            <span class="crop-percent" style="color: ${percentColor}">
              ${c.percent}%
            </span>
            <span class="crop-badge ${badgeClass}">${badgeLabel}</span>
          </div>
        </div>
        
        <div class="crop-progress-bg">
          <div class="crop-progress-fill ${fillClass}" style="width: ${c.percent}%;"></div>
        </div>
        
        <div class="crop-item-bottom">
          <span class="${noteClass}">
            ${noteIcon} ${c.izoh || ""}
          </span>
          <div class="crop-meta-chips" title="Sim_w (Kosinus): ${c.sim}, \u039B (Libix min): ${c.libix}, S_final: ${c.s_final}">
            <span>Sim: ${c.sim}</span>
            <span>&Lambda;: ${c.libix}</span>
            <span>S: ${c.s_final}</span>
          </div>
        </div>
        ${climateChips}
      </div>
    `;
  });

  container.innerHTML = html;

  // Toggle button matnini yangilash
  const btnToggleText = document.getElementById("btnToggleText");
  const btnToggleIcon = document.getElementById("btnToggleIcon");
  if (btnToggleText && btnToggleIcon) {
    if (showAllCrops) {
      btnToggleText.textContent = "Kamroq ko'rsatish (Top 4)";
      btnToggleIcon.className = "fa-solid fa-chevron-up";
    } else {
      btnToggleText.textContent = `Barcha ekinlarni ko'rish (${crops.length})`;
      btnToggleIcon.className = "fa-solid fa-chevron-down";
    }
  }
}

/* ==========================================================================
   Qatlamlar Jadvali (Barcha Qatlamlar)
   ========================================================================== */
function renderLayersTable(layers, assessment) {
  const tbody = document.getElementById("layersTableBody");
  if (!tbody) return;

  tbody.innerHTML = "";
  const depths = ["0-5cm", "5-15cm", "15-30cm", "30-60cm", "60-100cm"];

  depths.forEach((d) => {
    const l = (layers && layers[d]) || {};
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><strong>${d}</strong></td>
      <td>${l.phh2o ? l.phh2o.value : "-"}</td>
      <td>${l.soc ? l.soc.value : "-"}</td>
      <td><span style="color:var(--accent-emerald); font-weight:600;">${l.gumus ? l.gumus.value : "-"} %</span></td>
      <td>${l.nitrogen ? l.nitrogen.value : "-"}</td>
      <td>${l.clay ? l.clay.value : "-"}%</td>
      <td>${l.sand ? l.sand.value : "-"}%</td>
      <td>${l.silt ? l.silt.value : "-"}%</td>
      <td>${l.cec ? l.cec.value : "-"}</td>
      <td>${l.bdod ? l.bdod.value : "-"}</td>
      <td>${escapeHtml(fmtEc(ecForDepth(d, assessment)))}</td>
    `;
    tbody.appendChild(tr);
  });
}

/* ==========================================================================
   Hodisalar (Events)
   ========================================================================== */
function setupEventListeners() {
  // Qatlam tablari
  const tabs = document.querySelectorAll(".depth-tab");
  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      tabs.forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");

      const depth = tab.getAttribute("data-depth");
      currentSelectedDepth = depth;

      const singleView = document.getElementById("singleDepthMetrics");
      const tableView = document.getElementById("tableViewContainer");

      if (depth === "all") {
        singleView.style.display = "none";
        tableView.style.display = "block";
        if (currentSoilData && currentSoilData.assessment) {
          renderCropRecommendations(currentSoilData.assessment, "0-30cm");
        }
      } else {
        singleView.style.display = "grid";
        tableView.style.display = "none";
        updateDepthMetrics(depth);
        if (currentSoilData) {
          if (currentSoilData.assessment) {
            renderCropRecommendations(currentSoilData.assessment, depth);
          }
        }
      }
    });
  });

  // Yer turi (sug'oriladigan / lalmi)
  document.querySelectorAll(".land-type-btn").forEach((btn) => {
    btn.addEventListener("click", () => setLandType(btn.getAttribute("data-land-type")));
  });
  document.querySelectorAll(".davr-btn").forEach((btn) => {
    btn.addEventListener("click", () => setDavr(btn.getAttribute("data-davr")));
  });

  // Hudud tanlash select
  const regSelect = document.getElementById("regionSelect");
  if (regSelect) {
    regSelect.addEventListener("change", (e) => {
      if (!e.target.value) return;
      const [lat, lon] = e.target.value.split(",").map(Number);
      map.flyTo([lat, lon], 10, { duration: 1.5 });
      updateSelectedPoint(lat, lon);
    });
  }

  // Koordinatalarni qidirish tugmasi
  const btnSearch = document.getElementById("btnSearchCoord");
  if (btnSearch) {
    btnSearch.addEventListener("click", () => {
      const latVal = parseFloat(document.getElementById("inputLat").value);
      const lonVal = parseFloat(document.getElementById("inputLon").value);

      if (isNaN(latVal) || isNaN(lonVal)) {
        alert("Iltimos, to'g'ri raqamli koordinatalarni kiriting!");
        return;
      }
      map.flyTo([latVal, lonVal], 9, { duration: 1.2 });
      updateSelectedPoint(latVal, lonVal);
    });
  }

  // CSV yuklab olish
  const btnCsv = document.getElementById("btnExportCsv");
  if (btnCsv) {
    btnCsv.addEventListener("click", async () => {
      try {
        const res = await fetch(`/api/export/csv?lat=${activeLat}&lon=${activeLon}`);
        if (!res.ok) {
          const detail = await readErrorDetail(res, "CSV faylni yuklab olishda xatolik yuz berdi");
          showErrorBanner(detail);
          return;
        }
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = `tuproq_profili_${Number(activeLat).toFixed(4)}_${Number(activeLon).toFixed(4)}.csv`;
        document.body.appendChild(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      } catch (err) {
        console.error("CSV yuklashda xatolik:", err);
        showErrorBanner("Serverga ulanib bo'lmadi. Iltimos qayta urining.");
      }
    });
  }

  // JSON nusxalash
  const btnJson = document.getElementById("btnCopyJson");
  if (btnJson) {
    btnJson.addEventListener("click", () => {
      if (!currentSoilData) return;
      navigator.clipboard.writeText(JSON.stringify(currentSoilData, null, 2));
      alert("Tuproq tahlili JSON formatida buferga (clipboard) nusxalandi!");
    });
  }

  // Chop etish / PDF
  const btnPrint = document.getElementById("btnPrint");
  if (btnPrint) {
    btnPrint.addEventListener("click", () => {
      window.print();
    });
  }

  // Ekinlar to'liq ro'yxatini ochish/yopish (Toggle)
  const btnToggleAll = document.getElementById("btnToggleAllCrops");
  if (btnToggleAll) {
    btnToggleAll.addEventListener("click", () => {
      showAllCrops = !showAllCrops;
      if (currentSoilData && currentSoilData.assessment) {
        renderCropRecommendations(currentSoilData.assessment, currentSelectedDepth);
      }
    });
  }
}

function showLoading(show) {
  const overlay = document.getElementById("loadingOverlay");
  if (overlay) {
    if (show) {
      overlay.classList.add("active");
    } else {
      overlay.classList.remove("active");
    }
  }
}

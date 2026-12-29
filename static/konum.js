// =====================================================================
// konum.js  |  UZAKLIK VE HARİTA  |  Sorumlu: Ayşegül Birangan
// Uzaklık bu tarayıcıda hesaplanır. Konum sunucuya GÖNDERİLMEZ.
// =====================================================================
const Konum = (() => {
  const secim = document.querySelector("[data-konum-mahalle]");
  const durum = document.querySelector("[data-konum-durum]");
  const COK_UZAK = 50000; // 50 km

  let nokta = null; // { enlem, boylam, ad }
  try { nokta = JSON.parse(sessionStorage.getItem("konum")); } catch { /* saklama kapalı olabilir */ }

  function mahalleNoktasi() {
    if (!secim) return null;
    const [enlem, boylam] = secim.value.split(",").map(Number);
    return { enlem, boylam, ad: secim.selectedOptions[0].text };
  }

  // İki nokta arası kuş uçuşu uzaklık, metre (Haversine formülü)
  function uzaklik(a, b) {
    const r = Math.PI / 180, dE = (b.enlem - a.enlem) * r, dB = (b.boylam - a.boylam) * r;
    const h = Math.sin(dE / 2) ** 2 + Math.cos(a.enlem * r) * Math.cos(b.enlem * r) * Math.sin(dB / 2) ** 2;
    return 2 * 6371000 * Math.asin(Math.sqrt(h));
  }
  const yaz = (m) => m < 1000 ? `${Math.round(m / 10) * 10} m` : `${(m / 1000).toLocaleString("tr-TR", { maximumFractionDigits: 1 })} km`;
  const oku = (oge) => ({ enlem: +oge.dataset.enlem, boylam: +oge.dataset.boylam });

  // Şu an açık mı? (gece yarısını geçen saatleri de bilir)
  function acikMi(ac, kapa) {
    const simdi = new Date().toTimeString().slice(0, 5);
    return ac <= kapa ? simdi >= ac && simdi < kapa : simdi >= ac || simdi < kapa;
  }

  function haritaCiz(kap, satirlar) {
    const enUzak = Math.max(...satirlar.map((s) => s.m), 200);
    const adim = [100, 200, 300, 500, 750, 1000, 1500, 2000, 3000, 5000, 10000, 20000].find((a) => a * 3 >= enUzak) || enUzak / 3;
    const olcek = 330 / (adim * 3);
    let svg = `<svg viewBox="0 0 800 800" aria-hidden="true"><defs><radialGradient id="tas" cx=".42" cy=".36" r=".75"><stop offset="0" stop-color="#332e2c"/><stop offset=".6" stop-color="#1f1b1a"/><stop offset="1" stop-color="#171413"/></radialGradient></defs>
      <circle cx="400" cy="400" r="392" fill="url(#tas)" stroke="#3d3633" stroke-width="3"/>`;
    for (const k of [1, 2, 3]) svg += `<circle class="halka" cx="400" cy="400" r="${110 * k}"/>
      <text class="halka-yazi" x="400" y="${400 + 110 * k + 6}">${yaz(adim * k)}</text>`;
    svg += `<circle cx="400" cy="400" r="12" fill="#f4eee7"/><text class="halka-yazi ben" x="400" y="436">Sen</text>`;
    const konulan = [];
    satirlar.forEach((s, i) => {
      const dx = (s.yer.boylam - nokta.boylam) * Math.cos(nokta.enlem * Math.PI / 180), dy = s.yer.enlem - nokta.enlem;
      const aci = Math.atan2(-dy, dx);
      let x = 400 + s.m * olcek * Math.cos(aci), y = 400 + s.m * olcek * Math.sin(aci);
      for (let d = 0; d < 12 && [[400, 408], ...konulan].some(([a, b]) => Math.hypot(a - x, b - y) < 46); d++) { x += 14 * Math.cos(aci + .7); y += 14 * Math.sin(aci + .7); }
      konulan.push([x, y]);
      svg += `<g class="nokta" data-no="${s.oge.dataset.no}" style="transform:translate(${x.toFixed(0)}px,${y.toFixed(0)}px)"><circle r="21"/><text>${i + 1}</text></g>`;
    });
    kap.innerHTML = svg + "</svg>";
    // Haritadaki nokta ile listedeki satır birlikte parlar
    satirlar.forEach((s) => {
      const isaret = kap.querySelector(`[data-no="${s.oge.dataset.no}"]`);
      const parlat = (ac) => { isaret.classList.toggle("secili", ac); s.oge.classList.toggle("secili", ac); };
      for (const o of [isaret, s.oge]) { o.onmouseenter = () => parlat(true); o.onmouseleave = () => parlat(false); }
      s.oge.onfocusin = () => parlat(true); s.oge.onfocusout = () => parlat(false);
      isaret.onclick = () => s.oge.querySelector("a").click();
    });
  }

  function guncelle() {
    nokta = nokta || mahalleNoktasi();
    document.querySelectorAll("[data-acilis]").forEach((o) => {
      const acik = acikMi(o.dataset.acilis, o.dataset.kapanis), yazi = o.querySelector("[data-acik]");
      yazi.textContent = acik ? `Açık, ${o.dataset.kapanis} kapanır` : `Kapalı, ${o.dataset.acilis} açılır`;
      yazi.classList.toggle("kapali", !acik);
    });
    if (!nokta) return;
    document.querySelectorAll("[data-enlem]").forEach((o) => {
      const yazi = o.querySelector("[data-uzaklik]");
      if (yazi) yazi.textContent = (o.classList.contains("restoran") ? "" : "· ") + yaz(uzaklik(nokta, oku(o)));
    });
    const liste = document.querySelector("[data-sirala]");
    if (liste) {
      const satirlar = [...liste.children].map((oge) => ({ oge, yer: oku(oge), m: uzaklik(nokta, oku(oge)) })).sort((a, b) => a.m - b.m);
      satirlar.forEach((s, i) => { s.oge.querySelector(".sira").textContent = i + 1; liste.append(s.oge); });
      haritaCiz(document.querySelector("[data-harita]"), satirlar);
    }
    if (durum && !durum.dataset.sabit) durum.textContent = nokta.ad ? `Şu an ${nokta.ad} mahallesinin ortasına göre gösteriliyor.` : "Şu an bulunduğun yere göre gösteriliyor.";
    if (durum) delete durum.dataset.sabit;
    document.dispatchEvent(new CustomEvent("konum-degisti"));
  }

  function sec(yeni) {
    nokta = yeni;
    try { sessionStorage.setItem("konum", JSON.stringify(yeni)); } catch { /* önemli değil */ }
    guncelle();
  }

  function konumAl(tamam, olmadi) {
    if (!navigator.geolocation) return olmadi("Bu tarayıcı konum bilgisini desteklemiyor. Mahalleni listeden seç.");
    navigator.geolocation.getCurrentPosition(
      (p) => tamam({ enlem: p.coords.latitude, boylam: p.coords.longitude, ad: null }),
      (h) => olmadi(h.code === 1 ? "Konum izni verilmedi. Mahalleni listeden seçebilirsin." : "Konum bulunamadı. Mahalleni listeden seçebilirsin."),
      { timeout: 10000, maximumAge: 60000 });
  }

  document.querySelector("[data-konum-al]")?.addEventListener("click", () => {
    durum.textContent = "Konumun aranıyor...";
    konumAl((yeni) => {
      const yerler = [...document.querySelectorAll("[data-enlem]")].map(oku);
      if (yerler.length && Math.min(...yerler.map((y) => uzaklik(yeni, y))) > COK_UZAK) {
        durum.dataset.sabit = "1";
        sec(mahalleNoktasi());
        durum.textContent = `Bulunduğun yerin 50 km çevresinde kayıtlı işletme yok. ${nokta.ad} mahallesine göre gösteriliyor.`;
      } else sec(yeni);
    }, (mesaj) => { durum.textContent = mesaj; });
  });
  secim?.addEventListener("change", () => sec(mahalleNoktasi()));

  // İşletme ekleme sayfasındaki konum düğmesi
  const isletme = document.querySelector("[data-isletme-konum]");
  isletme?.addEventListener("click", () => {
    const yazi = document.querySelector("[data-isletme-durum]");
    yazi.textContent = "Konum aranıyor...";
    konumAl((k) => {
      document.getElementById("latitude").value = k.enlem.toFixed(6);
      document.getElementById("longitude").value = k.boylam.toFixed(6);
      yazi.textContent = "Konum eklendi.";
    }, (mesaj) => { yazi.textContent = mesaj; });
  });

  if (secim && nokta?.ad) for (const o of secim.options) if (o.text === nokta.ad) secim.value = o.value;
  guncelle();
  return { uzaklik: (yer) => nokta ? uzaklik(nokta, yer) : null, yaz };
})();

// "Bana yakın" ve "süresi az kalan" sıralaması, kartlarda kalan süre
const kartListesi = document.querySelector("#ilanlar .kartlar");
const kartSirala = document.querySelector("[data-kart-sirala]");
function kartlariSirala() {
  if (!kartListesi) return;
  const olcu = kartSirala.value === "yakin"
    ? (k) => Konum.uzaklik({ enlem: +k.dataset.enlem, boylam: +k.dataset.boylam }) : (k) => new Date(k.dataset.bitis);
  [...kartListesi.children].sort((a, b) => olcu(a) - olcu(b)).forEach((k) => { k.classList.add("gorundu"); kartListesi.append(k); });
}
kartSirala?.addEventListener("change", () => {
  if (document.startViewTransition && !matchMedia("(prefers-reduced-motion: reduce)").matches) document.startViewTransition(kartlariSirala);
  else kartlariSirala();
});
document.addEventListener("konum-degisti", () => { if (kartSirala?.value === "yakin") kartlariSirala(); });

function kartSureleri() {
  document.querySelectorAll(".kart[data-bitis]").forEach((k) => {
    const dk = Math.floor((new Date(k.dataset.bitis) - Date.now()) / 60000), yazi = k.querySelector("[data-kalan-sure]");
    yazi.textContent = dk <= 0 ? "Süresi doldu" : dk < 60 ? `${dk} dk kaldı` : dk < 2880 ? `${Math.floor(dk / 60)} saat kaldı` : `${Math.floor(dk / 1440)} gün kaldı`;
    yazi.classList.toggle("az", dk < 300);
  });
}
kartSureleri();
setInterval(kartSureleri, 30000);

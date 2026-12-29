// =====================================================================
// kutu.js  |  DİNAMİK KUTU  |  Sorumlu: Ayşegül Birangan
// Yemeğin gramını, ne zaman piştiğini, son tüketimini, geri sayımı ve
// kaç kişinin alabileceğini gösterir. Saniyede bir geri sayar.
// =====================================================================
const Kutu = (() => {
  const kap = document.getElementById("kutu");
  let ilan = null;

  const agirlik = (g) => g >= 1000 ? `${(g / 1000).toLocaleString("tr-TR", { maximumFractionDigits: 2 })} kg` : `${g} g`;
  const ikiHane = (s) => String(s).padStart(2, "0");
  function gunYaz(tarih) {
    const gun = new Date(tarih); gun.setHours(0, 0, 0, 0);
    const bugun = new Date(); bugun.setHours(0, 0, 0, 0);
    const fark = Math.round((gun - bugun) / 86400000);
    const saat = tarih.toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" });
    return `${{ "-1": "Dün", 0: "Bugün", 1: "Yarın" }[fark] || tarih.toLocaleDateString("tr-TR")} ${saat}`;
  }
  function once(tarih) {
    const dk = Math.max(0, Math.floor((Date.now() - tarih) / 60000));
    return dk < 1 ? "şimdi" : dk < 60 ? `${dk} dakika önce` : dk < 1440 ? `${Math.floor(dk / 60)} saat önce` : `${Math.floor(dk / 1440)} gün önce`;
  }

  // Yazıyı textContent ile koyarız: kullanıcı yazısı asla kod gibi çalışmaz.
  function oge(ad, ozellik = {}, ...cocuk) {
    const o = document.createElement(ad);
    for (const [k, d] of Object.entries(ozellik)) k === "sinif" ? o.className = d : o.setAttribute(k, d);
    o.append(...cocuk.filter((c) => c !== null));
    return o;
  }
  const satir = (ad, deger, alt) => oge("div", {}, oge("dt", {}, ad), oge("dd", {}, deger, alt ? oge("small", {}, alt) : null));

  function goster(yeni, { baslik = false, dugme = false, canlandir = true } = {}) {
    ilan = yeni;
    kap.classList.remove("degisti");
    const uzak = window.KonumHazir && ilan.enlem ? Konum.uzaklik(ilan) : null;
    const kisiler = oge("ul", { "aria-hidden": "true" });
    for (let i = 0; i < Math.min(ilan.kisi || 0, 40); i++) kisiler.append(oge("li", { sinif: i < ilan.kalan ? "" : "dolu" }));

    kap.replaceChildren(...[
      baslik ? oge("div", {}, oge("h3", {}, ilan.baslik || "Yemeğin adı"),
        oge("p", {}, ilan.kimden + (uzak === null ? "" : `, ${Konum.yaz(uzak)} uzakta`))) : null,
      oge("dl", {},
        satir("Ağırlık", ilan.gram ? agirlik(ilan.gram) : "?", ilan.kisiBasiGram ? `kişi başı ${agirlik(ilan.kisiBasiGram)}` : ""),
        satir("Ne zaman pişti", ilan.pisti ? gunYaz(new Date(ilan.pisti)) : "Pişmiş yemek değil", ilan.pisti ? once(new Date(ilan.pisti)) : ""),
        satir("Son tüketim", ilan.sonTuketim ? gunYaz(new Date(ilan.sonTuketim)) : "?"),
        satir("Alerjen", ilan.alerjen || "Bildirilmedi")),
      oge("div", { sinif: "sure" }, oge("p", {}, "Kalan süre", oge("span", { sinif: "sayac" }, "")), oge("div", { sinif: "cubuk" }, oge("i"))),
      oge("div", { sinif: "kisiler" }, oge("p", {}, ilan.kalan > 0 ? `${ilan.kalan} kişi alabilir${ilan.kalan < ilan.kisi ? ` (${ilan.kisi} kişilikti)` : ""}` : "Hepsi dağıtıldı"), kisiler),
      dugme ? oge("a", { sinif: "dugme", href: ilan.adres }, "İlana git ve talep gönder") : null,
    ].filter(Boolean));
    if (canlandir) { void kap.offsetWidth; kap.classList.add("degisti"); }
    say();
  }

  function say() {
    if (!ilan) return;
    const sure = kap.querySelector(".sure"), sayac = kap.querySelector(".sayac"), cubuk = kap.querySelector(".cubuk i");
    if (!ilan.sonTuketim) { sayac.textContent = "--:--:--"; cubuk.style.transform = "scaleX(0)"; return; }
    const bitis = new Date(ilan.sonTuketim), basla = new Date(ilan.pisti || ilan.yayin || Date.now());
    const kalan = Math.max(0, Math.floor((bitis - Date.now()) / 1000));
    const gun = Math.floor(kalan / 86400), oran = Math.min(1, Math.max(0, kalan * 1000 / Math.max(bitis - basla, 1)));
    sayac.textContent = kalan === 0 ? "Süre doldu"
      : (gun ? `${gun} gün ` : "") + `${ikiHane(Math.floor(kalan / 3600) % 24)}:${ikiHane(Math.floor(kalan / 60) % 60)}:${ikiHane(kalan % 60)}`;
    cubuk.style.transform = `scaleX(${oran})`;
    sure.dataset.hal = kalan === 0 ? "bitti" : oran < .25 || kalan < 7200 ? "az" : oran < .55 ? "orta" : "iyi";
  }
  setInterval(say, 1000);
  window.KonumHazir = typeof Konum !== "undefined";

  // İlan sayfası: 10 saniyede bir sunucudan yeni bilgi al
  const veri = document.getElementById("ilan-veri");
  if (veri) {
    goster(JSON.parse(veri.textContent));
    setInterval(async () => {
      if (document.hidden) return;
      try {
        const cevap = await fetch(`/api/ilan/${ilan.no}`);
        if (!cevap.ok) return;
        const yeni = await cevap.json();
        if (yeni.kalan !== ilan.kalan || yeni.durum !== ilan.durum) goster(yeni);
      } catch { /* bağlantı koptu, sonraki denemede düzelir */ }
    }, 10000);
  }
  return { goster, simdiki: () => ilan };
})();

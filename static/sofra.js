// =====================================================================
// sofra.js  |  BUGÜNÜN YEMEKLERİ  |  Sorumlu: Ayşegül Birangan
// Alttan yemek seçilince tabaktaki yemek değişir ve kutu yenilenir.
// =====================================================================
const sofraVeri = JSON.parse(document.getElementById("sofra-veri").textContent);
const masa = document.querySelector(".masa");

if (masa && sofraVeri.length) {
  let ilanlar = sofraVeri, tur = "", secili = null;
  const azHareket = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const serit = masa.querySelector("[data-serit]");
  const cerceve = masa.querySelector(".buyuk .yemek"), resim = cerceve.querySelector("img");

  function sec(ilan, hareketli = true) {
    const degisti = secili !== ilan.no;
    secili = ilan.no;
    serit.querySelectorAll("button").forEach((d) => d.setAttribute("aria-pressed", +d.dataset.no === secili));
    Kutu.goster(ilan, { baslik: true, dugme: true, canlandir: hareketli && degisti });
    const koy = () => { resim.src = ilan.gorsel; cerceve.classList.toggle("foto", ilan.fotograf); };
    if (!degisti || !hareketli || azHareket) return koy();
    cerceve.animate([{ opacity: 1, transform: "none" }, { opacity: 0, transform: "scale(.94)" }], { duration: 160, easing: "ease-in" })
      .onfinish = () => {
        koy();
        cerceve.animate([{ opacity: 0, transform: "scale(1.06) rotate(5deg)" }, { opacity: 1, transform: "none" }], { duration: 420, easing: "cubic-bezier(.2,.8,.2,1)" });
      };
  }

  function seridiDoldur() {
    const uygun = ilanlar.filter((i) => !tur || i.kategori === tur).slice(0, 12);
    serit.replaceChildren(...uygun.map((ilan) => {
      const dugme = document.createElement("button"), kucuk = document.createElement("img");
      dugme.type = "button"; dugme.dataset.no = ilan.no;
      kucuk.src = ilan.gorsel.replace("/fotograflar/", "/fotograflar/kucuk/"); kucuk.alt = ""; kucuk.classList.toggle("foto", ilan.fotograf);
      dugme.append(kucuk, ilan.baslik);
      dugme.addEventListener("click", () => sec(ilan));
      return dugme;
    }));
    return uygun;
  }

  // Şu an hiç yemek olmayan türün düğmesi seçilemez
  const cipler = document.querySelectorAll("[data-tur]");
  const cipleriAyarla = () => cipler.forEach((c) => { c.disabled = Boolean(c.dataset.tur) && !ilanlar.some((i) => i.kategori === c.dataset.tur); });
  cipler.forEach((cip) => cip.addEventListener("click", () => {
    tur = cip.dataset.tur;
    cipler.forEach((c) => c.setAttribute("aria-pressed", c === cip));
    sec(seridiDoldur()[0]);
  }));

  cipleriAyarla();
  sec(seridiDoldur()[0], false);
  document.addEventListener("konum-degisti", () => sec(ilanlar.find((i) => i.no === secili), false));

  // Başka biri yemek ekler veya alırsa sayfa yenilenmeden güncellenir
  setInterval(async () => {
    if (document.hidden) return;
    try {
      const yeni = await (await fetch("/api/ilanlar")).json();
      const ozet = (l) => l.map((i) => `${i.no}:${i.kalan}`).join();
      if (!yeni.length || ozet(yeni) === ozet(ilanlar)) return;
      ilanlar = yeni;
      cipleriAyarla();
      if (!ilanlar.some((i) => !tur || i.kategori === tur)) { tur = ""; cipler.forEach((c) => c.setAttribute("aria-pressed", !c.dataset.tur)); }
      const uygun = seridiDoldur();
      sec(uygun.find((i) => i.no === secili) || uygun[0]);
    } catch { /* bağlantı koptu, sonraki denemede düzelir */ }
  }, 15000);
}

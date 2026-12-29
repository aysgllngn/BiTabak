// =====================================================================
// hareket.js  |  MENÜ VE GEÇİŞLER  |  Sorumlu: Ayşegül Birangan
// Kaydırınca beliren kartlar, derinlik etkisi, telefon menüsü, onay sorusu.
// =====================================================================
const kok = document.documentElement;
kok.classList.add("js");
const hareketAz = matchMedia("(prefers-reduced-motion: reduce)").matches;

// Telefon menüsü
const menuDugme = document.querySelector(".menu-dugme");
const menu = document.getElementById("menu");
function menuyuAyarla(acik) {
  menu.classList.toggle("acik", acik);
  menuDugme.setAttribute("aria-expanded", acik);
  menuDugme.textContent = acik ? "Kapat" : "Menü";
}
menuDugme.addEventListener("click", () => menuyuAyarla(!menu.classList.contains("acik")));
document.addEventListener("keydown", (olay) => {
  if (olay.key === "Escape" && menu.classList.contains("acik")) { menuyuAyarla(false); menuDugme.focus(); }
});

// Geri alınamayan işlemlerden önce sor
document.querySelectorAll("form[data-onay]").forEach((form) =>
  form.addEventListener("submit", (olay) => { if (!confirm(form.dataset.onay)) olay.preventDefault(); }));

if (!hareketAz) {
  // Ekrana girince belir. Yalnızca ekranın altında kalan öğeler gizlenir.
  const gozcu = new IntersectionObserver((girisler) => girisler.forEach((g) => {
    if (g.isIntersecting) { g.target.classList.add("gorundu"); gozcu.unobserve(g.target); }
  }), { rootMargin: "0px 0px -6% 0px" });
  document.querySelectorAll(".kart, .restoran, .etki p, .orta-baslik, .tarifler li").forEach((oge) => {
    if (oge.getBoundingClientRect().top < innerHeight) return;
    const sira = [...oge.parentElement.children].indexOf(oge) % 4;
    oge.style.setProperty("--gecikme", `${sira * 0.07}s`);
    oge.classList.add("belir");
    gozcu.observe(oge);
  });

  // Açılıştaki derinlik: ekmek ve kırıntılar farklı hızda kayar
  const katmanlar = document.querySelectorAll("[data-hiz]");
  let bekliyor = false;
  addEventListener("scroll", () => {
    if (bekliyor || !katmanlar.length || scrollY > innerHeight) return;
    bekliyor = true;
    requestAnimationFrame(() => {
      katmanlar.forEach((k) => { k.style.translate = `0 ${scrollY * k.dataset.hiz}px`; });
      bekliyor = false;
    });
  }, { passive: true });
}

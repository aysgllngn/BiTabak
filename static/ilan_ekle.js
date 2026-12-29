// =====================================================================
// ilan_ekle.js  |  CANLI ÖNİZLEME VE ÖNERİ  |  Sorumlu: Ayşegül Birangan
// Form dolduruldukça yandaki kutu değişir, yapay zekâ kategori önerir.
// =====================================================================
const form = document.getElementById("ilan-formu");
const deger = (ad) => form.elements[ad]?.value.trim() ?? "";
const secici = document.getElementById("photo"), fotoUyari = document.getElementById("foto-uyari");
const onYemek = document.querySelector(".onizleme .yemek img");
const kategori = document.getElementById("category_id"), oneri = document.getElementById("oneri");

function onizle() {
  const gram = parseInt(deger("weight_g")) || 0, kisi = Math.min(parseInt(deger("portions")) || 0, 200);
  const r = form.elements.restaurant_id;
  Kutu.goster({
    baslik: deger("title"), kimden: r?.value ? r.selectedOptions[0].text : "Bir komşun", gram,
    kisiBasiGram: gram && kisi ? Math.round(gram / kisi) : 0, kisi, kalan: kisi,
    pisti: deger("cooked_at") || null, sonTuketim: deger("expiry_at") || null, yayin: new Date().toISOString(),
    alerjen: [...form.querySelectorAll("[name=allergens]:checked")].map((a) => a.value).join(", "),
  }, { baslik: true, canlandir: false });
  document.getElementById("ayni-gun").hidden = kategori.selectedOptions[0]?.dataset.ayniGun !== "1";
  // İşletme seçilince adresi zaten bellidir
  document.getElementById("ev-adresi").hidden = Boolean(r?.value);
}
form.addEventListener("input", onizle);
form.addEventListener("change", onizle);

// Kategori önerisi: yazmayı bırakınca sorulur. Karar kullanıcınındır.
let bekle;
document.getElementById("title").addEventListener("input", (olay) => {
  clearTimeout(bekle);
  const ad = olay.target.value.trim();
  if (ad.length < 3) { oneri.hidden = true; return; }
  bekle = setTimeout(async () => {
    try {
      const { kategori: ad2, gorsel } = await (await fetch(`/api/kategori-oner?ad=${encodeURIComponent(ad)}`)).json();
      if (!secici.files[0]) onYemek.src = gorsel;
      const secenek = [...kategori.options].find((o) => o.text === ad2);
      if (!secenek || kategori.value === secenek.value) { oneri.hidden = true; return; }
      const dugme = document.createElement("button");
      dugme.type = "button"; dugme.className = "duz"; dugme.textContent = "Bunu seç";
      dugme.onclick = () => { kategori.value = secenek.value; oneri.hidden = true; kategori.focus(); onizle(); };
      oneri.replaceChildren(`Yapay zekâ önerisi: ${ad2}. `, dugme);
      oneri.hidden = false;
    } catch { oneri.hidden = true; } // öneri gelmezse elle seçilir
  }, 350);
});

// Fotoğraf: türünü ve boyutunu kontrol et, tabakta göster
secici.addEventListener("change", () => {
  const dosya = secici.files[0];
  fotoUyari.hidden = true;
  if (!dosya) return;
  const sorun = !["image/jpeg", "image/png"].includes(dosya.type) ? "Yalnızca JPG veya PNG fotoğraf yükleyebilirsin."
    : dosya.size > 5 * 1024 * 1024 ? "Fotoğraf en fazla 5 MB olabilir." : "";
  if (sorun) { fotoUyari.textContent = sorun; fotoUyari.hidden = false; secici.value = ""; return; }
  onYemek.src = URL.createObjectURL(dosya);
  onYemek.parentElement.classList.add("foto");
  kucult(dosya);
});

// Telefon fotoğrafları büyük olur. Göndermeden önce en uzun kenarı 1200 piksele indir.
async function kucult(dosya) {
  try {
    const resim = await createImageBitmap(dosya, { imageOrientation: "from-image" });
    const oran = Math.min(1, 1200 / Math.max(resim.width, resim.height));
    const tuval = document.createElement("canvas");
    tuval.width = Math.round(resim.width * oran); tuval.height = Math.round(resim.height * oran);
    const cizim = tuval.getContext("2d");
    cizim.fillStyle = "#fff"; cizim.fillRect(0, 0, tuval.width, tuval.height);
    cizim.drawImage(resim, 0, 0, tuval.width, tuval.height);
    const veri = await new Promise((bitti) => tuval.toBlob(bitti, "image/jpeg", 0.85));
    if (secici.files[0] !== dosya || !veri || veri.size >= dosya.size) return;
    const liste = new DataTransfer();
    liste.items.add(new File([veri], "yemek.jpg", { type: "image/jpeg" }));
    secici.files = liste.files;
  } catch { /* küçültülemezse fotoğraf olduğu gibi gönderilir, sunucu kontrol eder */ }
}
onizle();

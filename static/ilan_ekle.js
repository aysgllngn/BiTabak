// =====================================================================
// ilan_ekle.js  |  FOTOĞRAF ÖNİZLEME  |  Sorumlu: Ayşegül (2. hafta)
// Fotoğraf seçilince türünü ve boyutunu kontrol eder, küçük halini gösterir.
// =====================================================================
const secici = document.getElementById("photo");
const onizleme = document.getElementById("onizleme");
const uyari = document.getElementById("foto-uyari");

secici.addEventListener("change", function () {
  const dosya = secici.files[0];
  onizleme.hidden = true;
  uyari.hidden = true;
  if (!dosya) return; // fotoğraf seçilmediyse dur

  let sorun = "";
  if (!["image/jpeg", "image/png"].includes(dosya.type)) {
    sorun = "Yalnızca JPG veya PNG fotoğraf yükleyebilirsin.";
  } else if (dosya.size > 5 * 1024 * 1024) {
    sorun = "Fotoğraf en fazla 5 MB olabilir.";
  }

  if (sorun) {
    uyari.textContent = sorun;
    uyari.hidden = false;
    secici.value = ""; // uygun olmayan dosyayı bırak
    return;
  }
  onizleme.src = URL.createObjectURL(dosya);
  onizleme.hidden = false;
});

# =====================================================================
# yapay_zeka.py  |  YAPAY ZEKÂ  |  Sorumlu: Hatice Sümeyra Akkaya
# ---------------------------------------------------------------------
# FR-03: Yemeğin adından kategori önerir (Naive Bayes makine öğrenmesi).
# FR-04: Eldeki malzemelerden tarif önerir (TF-IDF ve kosinüs benzerliği).
#
# İki model de sitenin kendi içinde çalışır. Ücret ve API anahtarı
# gerekmez, hiçbir veri dışarı gönderilmez. Kütüphane kullanmadan yazıldı.
# =====================================================================
import math
import re
from collections import Counter, defaultdict

from flask import Blueprint, jsonify, render_template, request

from egitim_verisi import EGITIM, TEST, orneklere_ayir
from ilanlar import temsili_adres, kucuk_harf
from tarifler import TARIFLER
from uyelik import giris_gerekli

yapay_zeka = Blueprint("yapay_zeka", __name__)


# ---------- 1) Kategori önerisi ----------
def parcala(yazi):
    """Yazıyı kelimelere ve 3-4 harflik parçalara böler.
    Harf parçaları sayesinde "ekmek" ile "ekmeği" birbirine benzer çıkar."""
    parcalar = []
    for kelime in re.findall(r"[a-zçğıöşü]+", kucuk_harf(yazi)):
        parcalar.append("kelime:" + kelime)
        cerceve = f"<{kelime}>"
        for boy in (3, 4):
            parcalar += [cerceve[i:i + boy] for i in range(len(cerceve) - boy + 1)]
    return parcalar


class KategoriModeli:
    """Naive Bayes: Her parçanın hangi kategoride ne sıklıkla geçtiğini öğrenir,
    yeni bir yazı gelince en olası kategoriyi hesaplar."""

    def __init__(self, ornekler):
        self.sayac = defaultdict(Counter)
        self.kategori_sayisi = Counter()
        for yazi, kategori in ornekler:
            self.kategori_sayisi[kategori] += 1
            self.sayac[kategori].update(parcala(yazi))
        self.sozluk = {p for sayac in self.sayac.values() for p in sayac}

    def tahmin(self, yazi):
        """Geriye (kategori, güven) döndürür. Güven 0 ile 1 arasındadır."""
        parcalar = [p for p in parcala(yazi) if p in self.sozluk]
        if not parcalar:
            return None, 0.0
        toplam_ornek = sum(self.kategori_sayisi.values())
        puan = {}
        for kategori, adet in self.kategori_sayisi.items():
            sayac = self.sayac[kategori]
            payda = sum(sayac.values()) + 0.3 * len(self.sozluk)
            puan[kategori] = math.log(adet / toplam_ornek) + sum(
                math.log((sayac[p] + 0.3) / payda) for p in parcalar)
        en_iyi = max(puan, key=puan.get)
        guven = 1 / sum(math.exp(p - puan[en_iyi]) for p in puan.values())
        return en_iyi, guven

    def dogruluk(self, ornekler):
        dogru = sum(self.tahmin(yazi)[0] == kategori for yazi, kategori in ornekler)
        return dogru, len(ornekler)


model = KategoriModeli(orneklere_ayir(EGITIM))


@yapay_zeka.route("/api/kategori-oner")
@giris_gerekli("member")
def kategori_oner():
    ad = request.args.get("ad", "")[:120]
    kategori, guven = model.tahmin(ad)
    if guven < 0.5:  # emin değilse öneri yapmaz, kullanıcı elle seçer
        kategori = None
    return jsonify(kategori=kategori, gorsel=temsili_adres(ad, kategori))


# ---------- 2) Tarif önerisi ----------
def malzemelere_ayir(yazi):
    return [m.strip() for m in re.split(r"[,;\n]| ve ", kucuk_harf(yazi)) if m.strip()]


def ayni_malzeme(istenen, tarifteki):
    """"domatesler" ile "domates" gibi ekli yazımları da eşleştirir."""
    return any(k == tarifteki or (len(tarifteki) > 3 and k.startswith(tarifteki))
               for k in istenen.split()) or istenen == tarifteki


# Az tarifte geçen malzeme daha ayırt edicidir, o yüzden ağırlığı fazladır (IDF).
_gecme = Counter(m for t in TARIFLER for m in malzemelere_ayir(t[2]))
AGIRLIK = {m: math.log(1 + len(TARIFLER) / n) for m, n in _gecme.items()}


def tarif_oner(yazi, adet=3):
    """Malzemeye en çok benzeyen tarifleri bulur (kosinüs benzerliği)."""
    istenenler = malzemelere_ayir(yazi)[:20]
    sonuc = []
    for ad, sure, malzeme, yapilis in TARIFLER:
        tarifteki = malzemelere_ayir(malzeme)
        var = [m for m in tarifteki if any(ayni_malzeme(i, m) for i in istenenler)]
        if not var:
            continue
        ortak = sum(AGIRLIK[m] ** 2 for m in var)
        boy = math.sqrt(sum(AGIRLIK[m] ** 2 for m in tarifteki))
        sonuc.append({"ad": ad, "sure": sure, "yapilis": yapilis, "var": var,
                      "eksik": [m for m in tarifteki if m not in var],
                      "puan": ortak / (boy * math.sqrt(max(ortak, 1e-9)))})
    sonuc.sort(key=lambda t: (-t["puan"], t["sure"]))
    return sonuc[:adet]


@yapay_zeka.route("/tarif")
@giris_gerekli("member", "admin")
def tarif():
    malzeme = request.args.get("malzeme", "").strip()[:300]
    return render_template("tarif.html", malzeme=malzeme,
                           tarifler=tarif_oner(malzeme) if malzeme else None)


if __name__ == "__main__":  # python yapay_zeka.py -> modelin doğruluğunu yazar
    dogru, toplam = model.dogruluk(orneklere_ayir(TEST))
    print(f"Doğruluk: {toplam} örnekte {dogru} doğru (%{100 * dogru / toplam:.0f})")
    for yazi, gercek in orneklere_ayir(TEST):
        tahmin, guven = model.tahmin(yazi)
        if tahmin != gercek:
            print(f"  yanlış: {yazi} -> {tahmin} (doğrusu {gercek})")

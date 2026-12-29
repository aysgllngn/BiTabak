# =====================================================================
# testler.py  |  BİRİM VE API TESTLERİ  |  Sorumlu: Hatice Sümeyra Akkaya
# ---------------------------------------------------------------------
# Çalıştırmak için:  python testler.py
# Testler geçici bir veritabanı kullanır, gerçek verilere dokunmaz.
# =====================================================================
import io
import os
import tempfile
import unittest
from datetime import datetime, timedelta

os.environ["BITABAK_VERI"] = tempfile.mkdtemp()
for ayar in ("DATABASE_URL", "POSTGRES_URL", "VERCEL"):  # testler gerçek veritabanına dokunmaz
    os.environ.pop(ayar, None)

from PIL import Image  # noqa: E402

from app import app  # noqa: E402
from egitim_verisi import EGITIM, TEST, orneklere_ayir  # noqa: E402
from models import Ilan, Kullanici, Talep, db  # noqa: E402
from ornek_veri import DENEME_SIFRESI, veri_ekle  # noqa: E402
from uyelik import yanlis_denemeler  # noqa: E402
from yapay_zeka import model, tarif_oner  # noqa: E402


def saat(fark):
    return (datetime.now() + timedelta(hours=fark)).strftime("%Y-%m-%dT%H:%M")


class BiTabakTestleri(unittest.TestCase):
    def setUp(self):
        self.baglam = app.app_context()
        self.baglam.push()
        db.drop_all()
        db.create_all()
        veri_ekle()
        yanlis_denemeler.clear()

    def tearDown(self):
        db.session.remove()
        self.baglam.pop()

    def gir(self, kim, sifre=DENEME_SIFRESI):
        istemci = app.test_client()
        cevap = istemci.post("/giris", data={"email": f"{kim}@example.com", "password": sifre},
                             follow_redirects=True)
        return istemci, cevap.get_data(as_text=True)

    def ilan(self, baslik="Etli türlü"):
        return Ilan.query.filter_by(title=baslik).one()

    def form(self, **degisen):
        return {"title": "Tavuklu pilav", "category_id": "3", "quantity": "4",
                "unit": "porsiyon", "weight_g": "1200", "portions": "4",
                "cooked_at": saat(-1), "expiry_at": saat(6), "neighborhood_id": "1",
                "address_detail": "Gizli Sokak 5", **degisen}

    # FR-01
    def test_kayit_ve_giris(self):
        i = app.test_client()
        bos = i.post("/kayit", data={}).get_data(as_text=True)
        for hata in ("Adını ve soyadını", "Geçerli bir e-posta", "en az 8", "Mahalleni seç", "onay ver"):
            self.assertIn(hata, bos)
        yeni = {"full_name": "Deneme Kişi", "email": "Yeni@Example.com", "password": "uzunsifre1",
                "neighborhood_id": "1", "kvkk": "evet"}
        self.assertIn("Hoş geldin", i.post("/kayit", data=yeni, follow_redirects=True).get_data(as_text=True))
        self.assertIn("daha önce", app.test_client().post("/kayit", data=yeni).get_data(as_text=True))
        self.assertTrue(Kullanici.query.filter_by(email="yeni@example.com").one()
                        .password_hash.startswith("$2b$"))
        self.assertIn("yanlış", self.gir("ogrenci", "yanlissifre")[1])

    def test_cok_fazla_yanlis_sifre(self):
        for _ in range(8):
            self.gir("ogrenci", "yanlis")
        self.assertIn("5 dakika", self.gir("ogrenci")[1])

    # FR-02, FR-05
    def test_ilan_ekleme_ve_guvenlik_kurallari(self):
        i, _ = self.gir("komsu")
        bos = i.post("/ilan-ekle", data={}).get_data(as_text=True)
        self.assertGreaterEqual(bos.count("alan-hatasi"), 8)
        for degisen, mesaj in (
                ({"expiry_at": saat(-1)}, "geçmiş gıda paylaşılamaz"),
                ({"expiry_at": saat(40)}, "en çok 24 saat"),
                ({"cooked_at": ""}, "pişme zamanını yazmak zorunlu"),
                ({"cooked_at": saat(3)}, "gelecekte olamaz"),
                ({"weight_g": "0"}, "gram olarak"), ({"portions": "abc"}, "Kaç kişi"),
                ({"quantity": "nan"}, "Sıfırdan büyük")):
            self.assertIn(mesaj, i.post("/ilan-ekle", data=self.form(**degisen)).get_data(as_text=True))
        self.assertIn("yayında", i.post("/ilan-ekle", data=self.form(), follow_redirects=True)
                      .get_data(as_text=True))

    def test_baskasinin_restorani_kullanilamaz(self):
        i, _ = self.gir("komsu")
        self.assertIn("kendi işletmen", i.post("/ilan-ekle", data=self.form(restaurant_id="1"))
                      .get_data(as_text=True))

    # NFR-05
    def test_fotograf_kontrolu(self):
        i, _ = self.gir("komsu")

        def yukle(icerik):
            return i.post("/ilan-ekle", data=self.form(photo=(io.BytesIO(icerik), "a.jpg")),
                          content_type="multipart/form-data")
        self.assertIn("Yalnızca JPG", yukle(b"<script>").get_data(as_text=True))
        self.assertIn("en fazla 5 MB", yukle(b"x" * (5 * 1024 * 1024 + 10)).get_data(as_text=True))
        self.assertEqual(yukle(b"x" * (7 * 1024 * 1024)).status_code, 413)
        resim, exif = Image.new("RGB", (40, 40), "red"), Image.Exif()
        exif[0x010E] = "gizli konum"
        dosya = io.BytesIO()
        resim.save(dosya, "JPEG", exif=exif)
        self.assertEqual(yukle(dosya.getvalue()).status_code, 302)
        ilan = Ilan.query.order_by(Ilan.listing_id.desc()).first()
        cevap = i.get(f"/foto/{ilan.fotograf.photo_id}.jpg")
        with Image.open(io.BytesIO(cevap.data)) as kayitli:
            self.assertEqual((kayitli.format, len(kayitli.getexif())), ("JPEG", 0))
        # İlan yayından kaldırılınca fotoğraf da silinir.
        i.post(f"/ilan/{ilan.listing_id}/kaldir")
        self.assertEqual(i.get(cevap.request.path).status_code, 404)

    # FR-06
    def test_listeleme_filtre_ve_arama(self):
        i = app.test_client()
        self.assertEqual(i.get("/").get_data(as_text=True).count('class="kart"'), 12)
        self.assertEqual(i.get("/?ara=KIRMIZI").get_data(as_text=True).count('class="kart"'), 1)
        self.assertEqual(i.get("/?kategori=2").get_data(as_text=True).count('class="kart"'), 1)

    # FR-07, FR-08, FR-09, FR-10
    def test_talep_yolculugu(self):
        i, _ = self.gir("komsu")
        i.post("/ilan-ekle", data=self.form())
        ilan = self.ilan("Tavuklu pilav")
        yol = f"/ilan/{ilan.listing_id}"
        self.assertNotIn("Gizli Sokak", app.test_client().get(yol).get_data(as_text=True))
        self.assertIn("Kendi ilanına", i.post(yol + "/talep", follow_redirects=True).get_data(as_text=True))

        a, _ = self.gir("ogrenci")
        self.assertIn("En fazla 4", a.post(yol + "/talep", data={"portions": 9},
                                           follow_redirects=True).get_data(as_text=True))
        a.post(yol + "/talep", data={"portions": 3})
        self.assertIn("zaten", a.post(yol + "/talep", data={"portions": 1},
                                      follow_redirects=True).get_data(as_text=True))
        self.assertNotIn("Gizli Sokak", a.get(yol).get_data(as_text=True))
        talep = Talep.query.filter_by(listing_id=ilan.listing_id).one()
        self.assertEqual(a.post(f"/talep/{talep.request_id}/onayla").status_code, 403)

        f, _ = self.gir("firin")  # ikinci alıcı
        f.post(yol + "/talep", data={"portions": 2})
        i.post(f"/talep/{talep.request_id}/onayla")
        self.assertIn("Gizli Sokak", a.get(yol).get_data(as_text=True))
        self.assertEqual(i.get(f"/api{yol}").get_json()["kalan"], 1)
        ikinci = Talep.query.filter_by(listing_id=ilan.listing_id, portions=2).one()
        self.assertIn("1 kişilik yer", i.post(f"/talep/{ikinci.request_id}/onayla",
                                              follow_redirects=True).get_data(as_text=True))

        kod = db.session.get(Talep, talep.request_id).pickup_code
        self.assertRegex(kod, r"^\d{6}$")
        yanlis = "111111" if kod != "111111" else "222222"
        teslim = f"/talep/{talep.request_id}/teslim"
        self.assertIn("Kod yanlış", i.post(teslim, data={"kod": yanlis}, follow_redirects=True)
                      .get_data(as_text=True))
        self.assertIn("Kod yanlış", i.post(teslim, data={"kod": "şşşşşş"}, follow_redirects=True)
                      .get_data(as_text=True))
        self.assertIn("çöpe gitmedi", i.post(teslim, data={"kod": kod}, follow_redirects=True)
                      .get_data(as_text=True))

    def test_iptal_edilince_yer_acilir(self):
        ilan = self.ilan("Kıtır ekmekli yeşil salata")
        a, _ = self.gir("ogrenci")
        a.post(f"/ilan/{ilan.listing_id}/talep", data={"portions": 3})
        talep = Talep.query.filter_by(listing_id=ilan.listing_id).one()
        l, _ = self.gir("lokanta")
        l.post(f"/talep/{talep.request_id}/onayla")
        self.assertEqual(self.ilan("Kıtır ekmekli yeşil salata").status, "rezerve")
        self.assertEqual(l.post(f"/talep/{talep.request_id}/iptal").status_code, 403)
        a.post(f"/talep/{talep.request_id}/iptal")
        db.session.expire_all()
        self.assertEqual(self.ilan("Kıtır ekmekli yeşil salata").status, "aktif")
        self.assertEqual(self.ilan("Kıtır ekmekli yeşil salata").kalan_kisi, 3)

    # FR-11, NFR-04
    def test_yonetici_ve_yetkiler(self):
        y, _ = self.gir("yonetici")
        self.assertEqual(y.get("/yonetim").status_code, 200)
        self.assertEqual(y.get("/ilan-ekle").status_code, 403)
        o, _ = self.gir("ogrenci")
        self.assertEqual(o.get("/yonetim").status_code, 403)
        no = self.ilan().listing_id
        self.assertEqual(o.post(f"/ilan/{no}/kaldir").status_code, 403)
        y.post(f"/ilan/{no}/kaldir")
        db.session.expire_all()
        self.assertEqual(self.ilan().status, "kaldırıldı")

    # FR-12
    def test_hesap_silme(self):
        k, _ = self.gir("komsu")
        no = Kullanici.query.filter_by(email="komsu@example.com").one().user_id
        self.assertIn("silinmedi", k.post("/hesap-sil", data={"password": "x"}, follow_redirects=True)
                      .get_data(as_text=True))
        k.post("/hesap-sil", data={"password": DENEME_SIFRESI})
        db.session.expire_all()
        kisi = db.session.get(Kullanici, no)
        self.assertEqual(kisi.full_name, "Silinen üye")
        self.assertNotIn("komsu", kisi.email)
        self.assertEqual({i.address_detail for i in Ilan.query.filter_by(donor_id=no)}, {"silindi"})
        self.assertIn("yanlış", self.gir("komsu")[1])

    # FR-13
    def test_restoranlar(self):
        i = app.test_client()
        self.assertEqual(i.get("/restoranlar").get_data(as_text=True).count('class="restoran"'), 7)
        self.assertEqual(i.get("/restoranlar?tur=fırın").get_data(as_text=True)
                         .count('class="restoran"'), 2)
        k, _ = self.gir("komsu")
        yeni = {"name": "Yeni Kafe", "kind": "kafe", "address": "Örnek Yol 1", "neighborhood_id": "2",
                "opens_at": "08:00", "closes_at": "20:00", "latitude": "41.63", "longitude": "32.34"}
        self.assertIn("eklendi", k.post("/restoran-ekle", data=yeni, follow_redirects=True)
                      .get_data(as_text=True))
        self.assertIn("saatini yaz", k.post("/restoran-ekle", data={**yeni, "opens_at": "29:00"})
                      .get_data(as_text=True))

    # FR-14: canlı bilgide tam adres bulunmaz
    def test_api_adresi_sizdirmaz(self):
        yazi = app.test_client().get("/api/ilanlar").get_data(as_text=True)
        self.assertNotIn("deneme adresi", yazi)
        self.assertNotIn("Örnek Sokak", yazi)

    # FR-03, FR-04
    def test_yapay_zeka(self):
        dogru, toplam = model.dogruluk(orneklere_ayir(TEST))
        self.assertEqual(toplam, 50)
        self.assertGreaterEqual(dogru / toplam, 0.70)
        ortak = {a for a, _ in orneklere_ayir(EGITIM)} & {a for a, _ in orneklere_ayir(TEST)}
        self.assertEqual(ortak, set())  # test örnekleri eğitimde yok
        tarifler = tarif_oner("bayat ekmek, domates, yoğurt")
        self.assertEqual(len(tarifler), 3)
        self.assertEqual(tarifler[0]["ad"], "Domatesli papara")
        self.assertEqual(tarif_oner("çikolata"), [])

    def test_butun_sayfalar_acilir(self):
        o, _ = self.gir("ogrenci")
        for yol in ("/", "/restoranlar", "/restoran/1", "/restoran-ekle", "/ilan-ekle", "/ilan/1",
                    "/hesabim", "/tarif", "/tarif?malzeme=ekmek", "/api/kategori-oner?ad=simit"):
            self.assertEqual(o.get(yol).status_code, 200, yol)
        self.assertEqual(o.get("/olmayan").status_code, 404)
        self.assertEqual(o.get("/ilan/9999").status_code, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)

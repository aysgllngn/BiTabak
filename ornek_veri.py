# =====================================================================
# ornek_veri.py  |  VERİTABANI KURULUMU  |  Sorumlu: Hatice Sümeyra Akkaya
# ---------------------------------------------------------------------
# Site ilk kez açılınca tabloları doldurur. Buradaki işletmeler, kişiler
# ve konumlar ÖRNEKTİR, gerçek işletmeleri göstermez.
#
# Her şeyi silip baştan başlamak için:  python ornek_veri.py
# =====================================================================
import os
import secrets
from datetime import datetime, timedelta

from models import Ilan, Kategori, Kullanici, Mahalle, Restoran, Rol, Talep, db
from uyelik import sifre_dogru_mu, sifre_ozetle

ILCE, IL = "Merkez", "Bartın"
# Mahalle adı ve yaklaşık orta noktası (enlem, boylam)
MAHALLELER = {
    "Gölbucağı": (41.6262, 32.3452), "Kemerköprü": (41.6332, 32.3402),
    "Köyortası": (41.6374, 32.3341), "Orduyeri": (41.6291, 32.3352),
    "Tuna": (41.6413, 32.3425),
}

DENEME_SIFRESI = "Deneme123"  # yalnızca örnek üyeler için

# e-posta, ad, rol, mahalle
UYELER = [
    ("lokanta@example.com", "Örnek Lokantacı", "member", "Kemerköprü"),
    ("firin@example.com", "Örnek Fırıncı", "member", "Gölbucağı"),
    ("komsu@example.com", "Örnek Komşu", "member", "Köyortası"),
    ("ogrenci@example.com", "Örnek Öğrenci", "member", "Orduyeri"),
    ("yonetici@example.com", "Örnek Yönetici", "admin", "Kemerköprü"),
]

# ad, tür, sahibi, mahalle, enlem, boylam, adres, açılış, kapanış
RESTORANLAR = [
    ("Mavi Kepçe Lokantası", "lokanta", "lokanta@example.com", "Kemerköprü",
     41.6341, 32.3389, "Örnek Cadde No: 12", "07:00", "21:00"),
    ("Gece Hamuru Fırını", "fırın", "firin@example.com", "Gölbucağı",
     41.6271, 32.3438, "Örnek Sokak No: 4", "05:30", "22:00"),
    ("Narlı Tatlıcı", "tatlıcı", "lokanta@example.com", "Orduyeri",
     41.6302, 32.3331, "Örnek Meydan No: 7", "09:00", "23:00"),
    ("Üç Kaşık Ev Yemekleri", "lokanta", "lokanta@example.com", "Tuna",
     41.6421, 32.3447, "Örnek Yokuş No: 21", "10:00", "20:30"),
    ("Kıtır Börek Evi", "fırın", "firin@example.com", "Köyortası",
     41.6389, 32.3319, "Örnek Çarşı No: 3", "06:00", "19:00"),
    ("İskele Kafe", "kafe", "firin@example.com", "Kemerköprü",
     41.6318, 32.3423, "Örnek Kıyı Yolu No: 9", "08:00", "23:30"),
    ("Bostan Manav", "market", "firin@example.com", "Orduyeri",
     41.6279, 32.3369, "Örnek Pazar No: 15", "08:00", "20:00"),
]

# başlık, kategori, miktar, birim, gram, kişi, kaç saat önce pişti, kaç saat sonra biter,
# alerjen, bağışçı, restoran adı (yoksa mahalle)
ILANLAR = [
    ("Menemen", "Hazır yemek", 4, "porsiyon", 1200, 4, 1, 5, "yumurta",
     "lokanta@example.com", "Mavi Kepçe Lokantası"),
    ("Tohumlu köy ekmeği", "Fırın ürünü", 4, "adet", 3200, 8, 8, 30, "gluten, susam",
     "firin@example.com", "Gece Hamuru Fırını"),
    ("Etli türlü", "Hazır yemek", 6, "porsiyon", 2100, 6, 3, 9, "",
     "lokanta@example.com", "Mavi Kepçe Lokantası"),
    ("Tarçınlı sütlaç", "Hazır yemek", 6, "porsiyon", 1500, 6, 5, 14, "süt",
     "lokanta@example.com", "Narlı Tatlıcı"),
    ("Damla çikolatalı kurabiye", "Fırın ürünü", 18, "adet", 900, 9, 20, 72,
     "gluten, süt, yumurta", "firin@example.com", "İskele Kafe"),
    ("Peynirli su böreği", "Fırın ürünü", 1, "tepsi", 1800, 6, 4, 12, "gluten, süt, yumurta",
     "firin@example.com", "Kıtır Börek Evi"),
    ("Kıtır ekmekli yeşil salata", "Hazır yemek", 3, "porsiyon", 750, 3, 1, 4,
     "gluten, süt", "lokanta@example.com", "Üç Kaşık Ev Yemekleri"),
    ("Ev köftesi", "Hazır yemek", 5, "porsiyon", 1750, 5, 2, 7, "gluten, yumurta",
     "lokanta@example.com", "Üç Kaşık Ev Yemekleri"),
    ("Fırında makarna", "Hazır yemek", 4, "porsiyon", 1400, 4, 2, 8, "gluten, süt",
     "komsu@example.com", "Köyortası"),
    ("Fıstıklı baklava", "Fırın ürünü", 20, "adet", 1000, 5, 3, 48, "gluten, süt, fındık-fıstık",
     "lokanta@example.com", "Narlı Tatlıcı"),
    ("Kırmızı elma", "Sebze-meyve", 3, "kg", 3000, 6, None, 120, "",
     "firin@example.com", "Bostan Manav"),
    ("Ev yapımı reçel", "Paketli gıda", 2, "adet", 800, 4, None, 2160, "",
     "komsu@example.com", "Köyortası"),
]


def veri_ekle():
    roller = {ad: Rol(role_name=ad) for ad in ("member", "admin")}
    mahalle = {ad: Mahalle(name=ad, district=ILCE, city=IL, latitude=e, longitude=b)
               for ad, (e, b) in MAHALLELER.items()}
    kategori = {ad: Kategori(name=ad, requires_same_day=ad == "Hazır yemek")
                for ad in ("Fırın ürünü", "Sebze-meyve", "Hazır yemek", "Paketli gıda")}
    db.session.add_all([*roller.values(), *mahalle.values(), *kategori.values()])

    ozet = sifre_ozetle(DENEME_SIFRESI)
    uye = {e: Kullanici(full_name=ad, email=e, password_hash=ozet, rol=roller[rol],
                        mahalle=mahalle[m]) for e, ad, rol, m in UYELER}
    db.session.add_all(uye.values())

    restoran = {}
    for ad, tur, sahip, m, enlem, boylam, adres, ac, kapa in RESTORANLAR:
        restoran[ad] = Restoran(name=ad, kind=tur, sahip=uye[sahip], mahalle=mahalle[m],
                                latitude=enlem, longitude=boylam, address=adres,
                                opens_at=ac, closes_at=kapa)
    db.session.add_all(restoran.values())

    simdi = datetime.now().replace(second=0, microsecond=0)
    for (baslik, kat, miktar, birim, gram, kisi, once, sonra, alerjen,
         bagisci, yer) in ILANLAR:
        r = restoran.get(yer)
        db.session.add(Ilan(
            title=baslik, kategori=kategori[kat], quantity=miktar, unit=birim,
            weight_g=gram, portions=kisi, allergens=alerjen, bagisci=uye[bagisci],
            restoran=r, mahalle=r.mahalle if r else mahalle[yer],
            cooked_at=simdi - timedelta(hours=once) if once else None,
            expiry_at=simdi + timedelta(hours=sonra),
            address_detail=r.address if r else "Örnek Sokak No: 1 (deneme adresi)"))

    # Etki sayaçları boş görünmesin diye iki tamamlanmış örnek teslim
    for baslik, gram, kisi in (("Köy ekmeği (dün)", 1000, 4), ("Tavuklu pilav (dün)", 1500, 5)):
        r = restoran["Mavi Kepçe Lokantası"]
        eski = Ilan(title=baslik, kategori=kategori["Hazır yemek"], quantity=kisi,
                    unit="porsiyon", weight_g=gram, portions=kisi, bagisci=uye[r.sahip.email],
                    restoran=r, mahalle=r.mahalle, cooked_at=simdi - timedelta(hours=30),
                    expiry_at=simdi - timedelta(hours=10), address_detail=r.address,
                    status="teslim edildi", created_at=simdi - timedelta(hours=28))
        db.session.add(Talep(ilan=eski, alici=uye["ogrenci@example.com"], portions=kisi,
                             status="teslim edildi", pickup_code="000000",
                             requested_at=simdi - timedelta(hours=27)))
    db.session.commit()


def yonetici_sifresi():
    """İnternette herkes bu dosyayı okuyabilir. Bu yüzden orada yöneticinin
    şifresi koddan değil, Vercel'deki YONETICI_SIFRESI ayarından gelir.
    Ayar yoksa deneme şifresi kapatılır ve yönetici olarak girilemez."""
    yonetici = Kullanici.query.filter_by(email="yonetici@example.com").one()
    sifre = os.environ.get("YONETICI_SIFRESI")
    if sifre and not sifre_dogru_mu(sifre, yonetici.password_hash):
        yonetici.password_hash = sifre_ozetle(sifre)
    elif not sifre and sifre_dogru_mu(DENEME_SIFRESI, yonetici.password_hash):
        yonetici.password_hash = sifre_ozetle(secrets.token_urlsafe(24))
    db.session.commit()


def ornekleri_tazele():
    """Site günler sonra açılırsa, talep almamış örnek ilanların tarihini yeniler.
    Yalnızca örnek ilanlara dokunur, üyelerin eklediği ilanları değiştirmez."""
    simdi = datetime.now().replace(second=0, microsecond=0)
    sureler = {(i[0], i[9]): (i[6], i[7]) for i in ILANLAR}
    for ilan in Ilan.query.filter(Ilan.status == "aktif", Ilan.expiry_at <= simdi):
        sure = sureler.get((ilan.title, ilan.bagisci.email))
        if sure and not ilan.talepler:
            once, sonra = sure
            ilan.cooked_at = simdi - timedelta(hours=once) if once else None
            ilan.expiry_at = simdi + timedelta(hours=sonra)
    db.session.commit()


if __name__ == "__main__":
    from app import app
    cevap = input("Bütün üyeler, ilanlar ve talepler silinecek. Emin misin? (evet/hayır): ")
    if cevap.strip().lower() == "evet":
        with app.app_context():
            db.drop_all()
            db.create_all()
            veri_ekle()
        print("Tamam, örnek veriler baştan yüklendi.")
    else:
        print("Hiçbir şey silinmedi.")

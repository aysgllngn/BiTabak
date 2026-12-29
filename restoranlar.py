# =====================================================================
# restoranlar.py  |  RESTORANLAR VE KONUM  |  Sorumlu: Hatice Sümeyra Akkaya
# ---------------------------------------------------------------------
# Rapordaki FR-13: çevredeki restoran, fırın, kafe, tatlıcı ve marketler.
# Uzaklık, kullanıcının tarayıcısında hesaplanır (static/konum.js).
# Yani kullanıcının konumu sunucuya hiç gönderilmez.
# =====================================================================
import re

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from ilanlar import acik_ilanlar
from models import Mahalle, Restoran, db
from uyelik import uye_gerekli

restoranlar = Blueprint("restoranlar", __name__)

TURLER = ["lokanta", "fırın", "kafe", "tatlıcı", "market"]


@restoranlar.route("/restoranlar")
def liste():
    tur = request.args.get("tur", "")
    sorgu = Restoran.query.filter(Restoran.address != "silindi")
    if tur in TURLER:
        sorgu = sorgu.filter_by(kind=tur)
    sayilar = {}
    for ilan in acik_ilanlar():
        if ilan.restaurant_id:
            sayilar[ilan.restaurant_id] = sayilar.get(ilan.restaurant_id, 0) + 1
    return render_template("restoranlar.html", tur=tur, turler=TURLER, sayilar=sayilar,
                           mahalleler=Mahalle.query.order_by(Mahalle.name).all(),
                           restoranlar=sorgu.order_by(Restoran.name).all())


@restoranlar.route("/restoran/<int:restoran_no>")
def detay(restoran_no):
    restoran = db.get_or_404(Restoran, restoran_no)
    ilanlari = [i for i in acik_ilanlar() if i.restaurant_id == restoran_no]
    return render_template("restoran.html", restoran=restoran, liste=ilanlari)


@restoranlar.route("/restoran-ekle", methods=["GET", "POST"])
@uye_gerekli
def ekle():
    hatalar = {}
    if request.method == "POST":
        ad = " ".join(request.form.get("name", "").split())
        adres = " ".join(request.form.get("address", "").split())
        tur = request.form.get("kind", "")
        acilis, kapanis = request.form.get("opens_at", ""), request.form.get("closes_at", "")
        mahalle = db.session.get(
            Mahalle, request.form.get("neighborhood_id", type=int) or 0)
        enlem = request.form.get("latitude", type=float)
        boylam = request.form.get("longitude", type=float)

        if not 2 <= len(ad) <= 100:
            hatalar["name"] = "İşletmenin adını yaz."
        if tur not in TURLER:
            hatalar["kind"] = "İşletmenin türünü seç."
        if mahalle is None:
            hatalar["neighborhood_id"] = "Mahalleyi seç."
        if not 5 <= len(adres) <= 255:
            hatalar["address"] = "Açık adresi yaz (5 ile 255 karakter arası)."
        saat = r"([01]\d|2[0-3]):[0-5]\d"
        if not re.fullmatch(saat, acilis) or not re.fullmatch(saat, kapanis):
            hatalar["opens_at"] = "Açılış ve kapanış saatini yaz. Örnek: 08:00 ve 21:30"

        if not hatalar:
            # Konum düğmesine basılmadıysa mahallenin ortası kullanılır.
            if enlem is None or boylam is None or not (
                    -90 <= enlem <= 90 and -180 <= boylam <= 180):
                enlem, boylam = mahalle.latitude, mahalle.longitude
            yeni = Restoran(owner_id=g.kullanici.user_id, name=ad, kind=tur, address=adres,
                            neighborhood_id=mahalle.neighborhood_id, latitude=enlem,
                            longitude=boylam, opens_at=acilis, closes_at=kapanis)
            db.session.add(yeni)
            db.session.commit()
            flash("İşletmen eklendi. Artık onun adına yemek paylaşabilirsin.", "basari")
            return redirect(url_for("restoranlar.detay", restoran_no=yeni.restaurant_id))
    return render_template("restoran_ekle.html", hatalar=hatalar, turler=TURLER,
                           mahalleler=Mahalle.query.order_by(Mahalle.name).all())

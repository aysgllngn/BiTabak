# =====================================================================
# talepler.py  |  TALEP İŞLEVLERİ  |  Sorumlu: Hatice Sümeyra Akkaya
# ---------------------------------------------------------------------
# Rapordaki FR-08 (talep gönderme), FR-09 (onaylama / reddetme) ve
# FR-10 (6 haneli kod ile teslim doğrulama) burada yapılır.
#
# Bir talebin yolculuğu:
#   beklemede -> onaylandı -> teslim edildi
#   beklemede -> reddedildi          beklemede / onaylandı -> iptal edildi
# =====================================================================
import secrets

from flask import Blueprint, abort, flash, g, redirect, request, url_for
from sqlalchemy.exc import IntegrityError

from models import Ilan, Talep, db
from uyelik import uye_gerekli

talepler = Blueprint("talepler", __name__)


def detaya_don(ilan_no):
    return redirect(url_for("ilanlar.detay", ilan_no=ilan_no))


# ---------- Alıcı: talep gönder ----------
@talepler.route("/ilan/<int:ilan_no>/talep", methods=["POST"])
@uye_gerekli
def talep_gonder(ilan_no):
    ilan = db.get_or_404(Ilan, ilan_no)
    kisi = request.form.get("portions", default=1, type=int)
    if ilan.donor_id == g.kullanici.user_id:
        flash("Kendi ilanına talep gönderemezsin.", "hata")
    elif not ilan.talep_alir:
        flash("Bu ilan artık talep almıyor.", "hata")
    elif not 1 <= kisi <= ilan.kalan_kisi:
        flash(f"En fazla {ilan.kalan_kisi} kişilik isteyebilirsin.", "hata")
    else:
        db.session.add(Talep(listing_id=ilan_no, portions=kisi,
                             requester_id=g.kullanici.user_id))
        try:
            db.session.commit()
            flash("Talebin gönderildi. Bağışçının onayını bekle.", "basari")
        except IntegrityError:  # veritabanı ikinci talebe izin vermez
            db.session.rollback()
            flash("Bu ilana zaten talep göndermişsin.", "uyari")
    return detaya_don(ilan_no)


# ---------- Alıcı: vazgeç ----------
@talepler.route("/talep/<int:talep_no>/iptal", methods=["POST"])
@uye_gerekli
def iptal(talep_no):
    talep = db.get_or_404(Talep, talep_no)
    if talep.requester_id != g.kullanici.user_id:
        abort(403)
    if talep.status not in ("beklemede", "onaylandı"):
        flash("Bu talep artık iptal edilemez.", "hata")
    else:
        talep.status = "iptal edildi"
        if talep.ilan.status == "rezerve":  # yer açıldı, ilan yeniden görünür
            talep.ilan.status = "aktif"
        db.session.commit()
        flash("Talebin iptal edildi, yerin başkasına açıldı.", "basari")
    return detaya_don(talep.listing_id)


def kendi_ilanimin_talebi(talep_no):
    """FR-09: Bağışçı yalnızca kendi ilanının taleplerini yönetebilir."""
    talep = db.get_or_404(Talep, talep_no)
    if talep.ilan.donor_id != g.kullanici.user_id:
        abort(403)
    return talep


# ---------- Bağışçı: onayla ----------
@talepler.route("/talep/<int:talep_no>/onayla", methods=["POST"])
@uye_gerekli
def onayla(talep_no):
    talep = kendi_ilanimin_talebi(talep_no)
    ilan = talep.ilan
    if talep.status != "beklemede" or ilan.status != "aktif":
        flash("Bu talep artık onaylanamaz.", "hata")
    elif ilan.tarihi_gecti:
        flash("Son tüketim tarihi geçtiği için talep onaylanamaz.", "hata")
    elif talep.portions > ilan.kalan_kisi:
        flash(f"Yalnızca {ilan.kalan_kisi} kişilik yer kaldı.", "hata")
    else:
        talep.status = "onaylandı"
        talep.pickup_code = f"{secrets.randbelow(1_000_000):06d}"  # 6 haneli kod
        if ilan.kalan_kisi == 0:  # hepsi dağıtıldı
            ilan.status = "rezerve"
            for diger in ilan.talepler:
                if diger.status == "beklemede":
                    diger.status = "reddedildi"
        db.session.commit()
        flash("Talep onaylandı. Alıcı artık adresi ve teslim kodunu görüyor.", "basari")
    return detaya_don(ilan.listing_id)


# ---------- Bağışçı: reddet ----------
@talepler.route("/talep/<int:talep_no>/reddet", methods=["POST"])
@uye_gerekli
def reddet(talep_no):
    talep = kendi_ilanimin_talebi(talep_no)
    if talep.status != "beklemede":
        flash("Bu talep artık reddedilemez.", "hata")
    else:
        talep.status = "reddedildi"
        db.session.commit()
        flash("Talep reddedildi.", "basari")
    return detaya_don(talep.listing_id)


# ---------- Bağışçı: teslim kodunu gir ----------
@talepler.route("/talep/<int:talep_no>/teslim", methods=["POST"])
@uye_gerekli
def teslim(talep_no):
    talep = kendi_ilanimin_talebi(talep_no)
    ilan = talep.ilan
    girilen = request.form.get("kod", "").strip()
    if talep.status != "onaylandı":
        flash("Bu talep teslim aşamasında değil.", "hata")
    elif not secrets.compare_digest(girilen.encode(), talep.pickup_code.encode()):
        flash("Kod yanlış. Alıcının söylediği 6 haneli kodu tekrar yaz.", "hata")
    else:
        talep.status = "teslim edildi"
        # Bütün kişilikler verildiyse ilan da biter.
        if ilan.kalan_kisi == 0 and not any(
                t.status == "onaylandı" for t in ilan.talepler):
            ilan.status = "teslim edildi"
        db.session.commit()
        flash("Teslim edildi. Bir tabak daha çöpe gitmedi!", "basari")
    return detaya_don(ilan.listing_id)

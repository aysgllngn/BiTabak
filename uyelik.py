# =====================================================================
# uyelik.py  |  KAYIT, GİRİŞ, HESAP SİLME  |  Sorumlu: Hatice Sümeyra Akkaya
# ---------------------------------------------------------------------
# Rapordaki FR-01 (kayıt ve giriş), FR-12 (hesap silme), NFR-03 (şifre
# koruması) ve NFR-04 (rol dışı işlem 403 hatası verir) burada yapılır.
# =====================================================================
import re
import secrets
import time
from functools import wraps

import bcrypt
from flask import (Blueprint, abort, flash, g, redirect, render_template,
                   request, session, url_for)
from sqlalchemy.exc import IntegrityError

from models import Ilan, Kullanici, Mahalle, Rol, Talep, db

uyelik = Blueprint("uyelik", __name__)

EN_COK_DENEME = 8        # bu kadar yanlış şifreden sonra
BEKLEME_SURESI = 5 * 60  # 5 dakika beklenir
yanlis_denemeler = {}    # e-posta -> son yanlış denemelerin zamanları


# ---------- Şifre işlemleri ----------
def sifre_ozetle(sifre):
    """Şifreyi geri çevrilemeyen bir özete dönüştürür. Şifrenin kendisi saklanmaz."""
    return bcrypt.hashpw(sifre.encode(), bcrypt.gensalt()).decode()


def sifre_dogru_mu(sifre, ozet):
    if len(sifre.encode()) > 72:  # bcrypt en fazla 72 bayt kabul eder
        return False
    return bcrypt.checkpw(sifre.encode(), ozet.encode())


# ---------- Giriş yapan kullanıcıyı tanıma ----------
@uyelik.before_app_request
def kullaniciyi_bul():
    """Her sayfa açılışında çalışır: giriş yapan varsa g.kullanici içine koyar."""
    no = session.get("user_id")
    g.kullanici = db.session.get(Kullanici, no) if no else None


def giris_gerekli(*roller):
    """Sayfayı yalnızca yazılan roller açar. Örnek: @giris_gerekli("member")"""
    def sarmala(fonksiyon):
        @wraps(fonksiyon)
        def kontrol(*args, **kwargs):
            if g.kullanici is None:
                if request.method == "GET":
                    session["sonraki_sayfa"] = request.path
                flash("Bu işlem için önce giriş yapmalısın.", "uyari")
                return redirect(url_for("uyelik.giris"))
            if g.kullanici.rol.role_name not in roller:
                abort(403)
            return fonksiyon(*args, **kwargs)
        return kontrol
    return sarmala


uye_gerekli = giris_gerekli("member")
yonetici_gerekli = giris_gerekli("admin")


# ---------- Kayıt ----------
@uyelik.route("/kayit", methods=["GET", "POST"])
def kayit():
    mahalleler = Mahalle.query.order_by(Mahalle.name).all()
    hatalar = {}

    if request.method == "POST":
        ad = " ".join(request.form.get("full_name", "").split())
        eposta = request.form.get("email", "").strip().lower()
        sifre = request.form.get("password", "")
        mahalle = db.session.get(
            Mahalle, request.form.get("neighborhood_id", type=int) or 0)

        # Her alan ayrı ayrı kontrol edilir, hata o alanın altında gösterilir.
        if not 2 <= len(ad) <= 100:
            hatalar["full_name"] = "Adını ve soyadını yaz."
        if len(eposta) > 120 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", eposta):
            hatalar["email"] = "Geçerli bir e-posta yaz. Örnek: ad@example.com"
        elif Kullanici.query.filter_by(email=eposta).first():
            hatalar["email"] = "Bu e-posta ile daha önce kayıt olunmuş."
        if len(sifre) < 8:
            hatalar["password"] = "Şifre en az 8 karakter olmalı."
        elif len(sifre.encode()) > 72:
            hatalar["password"] = "Şifre çok uzun, daha kısa bir şifre yaz."
        if mahalle is None:
            hatalar["neighborhood_id"] = "Mahalleni seç."
        if request.form.get("kvkk") != "evet":
            hatalar["kvkk"] = "Devam etmek için onay vermelisin."

        if not hatalar:
            yeni = Kullanici(
                full_name=ad, email=eposta, mahalle=mahalle,
                password_hash=sifre_ozetle(sifre),
                rol=Rol.query.filter_by(role_name="member").one())
            db.session.add(yeni)
            try:
                db.session.commit()
            except IntegrityError:  # aynı anda aynı e-posta ile kayıt olunursa
                db.session.rollback()
                hatalar["email"] = "Bu e-posta ile daha önce kayıt olunmuş."
            else:
                return oturum_ac(yeni, "Hoş geldin! Kaydın tamamlandı.")

    return render_template("kayit.html", mahalleler=mahalleler, hatalar=hatalar)


# ---------- Giriş ve çıkış ----------
@uyelik.route("/giris", methods=["GET", "POST"])
def giris():
    hata = None
    if request.method == "POST":
        eposta = request.form.get("email", "").strip().lower()
        simdi = time.time()
        yanlislar = [z for z in yanlis_denemeler.get(eposta, [])
                     if simdi - z < BEKLEME_SURESI]
        if len(yanlislar) >= EN_COK_DENEME:
            hata = "Çok fazla yanlış deneme oldu. 5 dakika sonra tekrar dene."
        else:
            kullanici = Kullanici.query.filter_by(email=eposta).first()
            if kullanici and sifre_dogru_mu(
                    request.form.get("password", ""), kullanici.password_hash):
                yanlis_denemeler.pop(eposta, None)
                return oturum_ac(kullanici, "Giriş yapıldı.")
            yanlis_denemeler[eposta] = yanlislar + [simdi]
            # Güvenlik için hangisinin yanlış olduğunu söylemiyoruz.
            hata = "E-posta veya şifre yanlış."
    return render_template("giris.html", hata=hata)


def oturum_ac(kullanici, mesaj):
    ana = "yonetim.panel" if kullanici.rol.role_name == "admin" else "ilanlar.ana_sayfa"
    sonraki = session.get("sonraki_sayfa") or url_for(ana)
    session.clear()
    session["user_id"] = kullanici.user_id
    flash(mesaj, "basari")
    return redirect(sonraki)


@uyelik.route("/cikis", methods=["POST"])
def cikis():
    session.clear()
    flash("Çıkış yapıldı.", "basari")
    return redirect(url_for("ilanlar.ana_sayfa"))


# ---------- Hesap silme (FR-12, KVKK) ----------
@uyelik.route("/hesap-sil", methods=["POST"])
@uye_gerekli
def hesap_sil():
    kisi = g.kullanici
    if not sifre_dogru_mu(request.form.get("password", ""), kisi.password_hash):
        flash("Şifre yanlış, hesabın silinmedi.", "hata")
        return redirect(url_for("ilanlar.hesabim"))

    devam_eden = Talep.query.join(Ilan).filter(
        Talep.status == "onaylandı",
        (Ilan.donor_id == kisi.user_id) | (Talep.requester_id == kisi.user_id)).count()
    if devam_eden:
        flash("Teslim bekleyen bir talebin var. Önce onu tamamla veya iptal et.", "hata")
        return redirect(url_for("ilanlar.hesabim"))

    # İstatistikler bozulmasın diye satır kalır, kişisel veriler silinir.
    for ilan in Ilan.query.filter_by(donor_id=kisi.user_id):
        ilan.address_detail = "silindi"
        ilan.fotograf = None
        if ilan.status == "aktif":
            ilan.status = "kaldırıldı"
            for talep in ilan.talepler:
                if talep.status == "beklemede":
                    talep.status = "reddedildi"
    for talep in Talep.query.filter_by(requester_id=kisi.user_id, status="beklemede"):
        talep.status = "iptal edildi"
    for restoran in kisi.restoranlar:
        restoran.name, restoran.address = "Kapanan işletme", "silindi"
    kisi.full_name = "Silinen üye"
    kisi.email = f"silindi-{kisi.user_id}-{secrets.token_hex(4)}@example.invalid"
    kisi.password_hash = sifre_ozetle(secrets.token_urlsafe(32))
    db.session.commit()
    session.clear()
    flash("Hesabın ve kişisel verilerin silindi.", "basari")
    return redirect(url_for("ilanlar.ana_sayfa"))

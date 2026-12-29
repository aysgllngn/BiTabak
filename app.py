# =====================================================================
# app.py  |  SİTEYİ BAŞLATAN DOSYA  |  Sorumlu: Hatice Sümeyra Akkaya
# ---------------------------------------------------------------------
# Diğer dosyaları bir araya getirir ve siteyi çalıştırır.
# Çalıştırmak için:  python app.py
# Adres:             http://127.0.0.1:5000
# =====================================================================
import gzip
import hashlib
import os
import secrets
import threading
import time
import webbrowser
from datetime import date, datetime, timedelta

from flask import Flask, render_template, request

from ilanlar import gorsel_adresi, ilanlar
from models import Rol, db
from ornek_veri import ornekleri_tazele, veri_ekle, yonetici_sifresi
from restoranlar import restoranlar
from talepler import talepler
from uyelik import uyelik
from yapay_zeka import yapay_zeka
from yonetim import yonetim

KLASOR = os.path.dirname(os.path.abspath(__file__))
INTERNETTE = bool(os.environ.get("VERCEL"))  # site Vercel'de mi çalışıyor?
if INTERNETTE:  # sunucunun saati Türkiye saatine göre ayarlanır (UTC+3)
    os.environ["TZ"] = "TRT-3"
    time.tzset()

# Testler ayrı bir klasör kullanır, gerçek verilere dokunmaz.
VERI_KLASORU = os.environ.get("BITABAK_VERI") or (
    "/tmp/bitabak" if INTERNETTE else os.path.join(KLASOR, "veri"))
os.makedirs(VERI_KLASORU, exist_ok=True)


def veritabani_adresi():
    """Bilgisayarda SQLite dosyası, internette DATABASE_URL ile Postgres kullanılır."""
    adres = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
    if adres:
        return "postgresql+psycopg://" + adres.split("://", 1)[1]
    return "sqlite:///" + os.path.join(VERI_KLASORU, "bitabak_v4.db")


def gizli_anahtar():
    """Giriş çerezlerini korur. İlk açılışta rastgele üretilir ve saklanır."""
    if os.environ.get("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    if veritabani_adresi().startswith("postgresql"):
        # İnternette sunucu sık sık yeniden başlar. Anahtar her seferinde aynı
        # kalsın diye, kimsenin bilmediği veritabanı adresinden türetilir.
        return hashlib.sha256(("BiTabak" + veritabani_adresi()).encode()).hexdigest()
    yol = os.path.join(VERI_KLASORU, "gizli_anahtar.txt")
    if not os.path.exists(yol):
        with open(yol, "w") as dosya:
            dosya.write(secrets.token_hex(32))
    with open(yol) as dosya:
        return dosya.read().strip()


app = Flask(__name__)
app.config["SECRET_KEY"] = gizli_anahtar()
app.config["SQLALCHEMY_DATABASE_URI"] = veritabani_adresi()
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}
app.config["SESSION_COOKIE_SECURE"] = INTERNETTE  # çerez yalnızca HTTPS ile gitsin
app.config["MAX_CONTENT_LENGTH"] = 6 * 1024 * 1024  # form + 5 MB fotoğraf
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"  # başka siteden gizli istek gelmesin

db.init_app(app)
for bolum in (uyelik, ilanlar, restoranlar, talepler, yapay_zeka, yonetim):
    app.register_blueprint(bolum)

# Tablolar yoksa oluştur, boşsa örnek verileri ekle.
with app.app_context():
    db.create_all()
    if Rol.query.count() == 0:
        veri_ekle()
    ornekleri_tazele()
    if INTERNETTE:
        yonetici_sifresi()


@app.after_request
def guvenlik_basliklari(cevap):
    cevap.headers["X-Content-Type-Options"] = "nosniff"
    cevap.headers["X-Frame-Options"] = "DENY"
    cevap.headers["Referrer-Policy"] = "same-origin"
    return cevap


@app.after_request
def sikistir(cevap):
    """Yazı dosyalarını sıkıştırarak gönderir, sayfalar daha hızlı açılır."""
    yazi_mi = cevap.mimetype.startswith("text/") or "javascript" in cevap.mimetype
    if (yazi_mi and cevap.status_code == 200 and "Content-Encoding" not in cevap.headers
            and "gzip" in request.headers.get("Accept-Encoding", "")):
        cevap.direct_passthrough = False
        cevap.set_data(gzip.compress(cevap.get_data(), 6))
        cevap.headers["Content-Encoding"] = "gzip"
        cevap.headers["Vary"] = "Accept-Encoding"
    return cevap


# ---------- Sayfalarda kullanılan küçük yardımcılar ----------
@app.template_filter("tarih")
def tarih_yaz(zaman):
    saat = zaman.strftime("%H:%M")
    for gun, ad in ((-1, "dün"), (0, "bugün"), (1, "yarın")):
        if zaman.date() == date.today() + timedelta(days=gun):
            return f"{ad} {saat}"
    return zaman.strftime("%d.%m.%Y ") + saat


@app.template_filter("miktar")
def miktar_yaz(sayi):
    return f"{sayi:.2f}".rstrip("0").rstrip(".").replace(".", ",")


@app.template_filter("agirlik")
def agirlik_yaz(gram):
    """1800 -> 1,8 kg     720 -> 720 g"""
    return f"{miktar_yaz(gram / 1000)} kg" if gram >= 1000 else f"{gram} g"


@app.context_processor
def ortak_bilgiler():
    return {"gorsel": gorsel_adresi, "simdi": datetime.now()}


# ---------- Hata sayfaları ----------
@app.errorhandler(403)
def yetki_yok(_):
    return render_template("hata.html", baslik="Bu işlem için yetkin yok",
                           mesaj="Bu sayfa başka bir kullanıcı türüne ait."), 403


@app.errorhandler(404)
def bulunamadi(_):
    return render_template("hata.html", baslik="Sayfa bulunamadı",
                           mesaj="Aradığın ilan veya sayfa yayında değil."), 404


@app.errorhandler(413)
def cok_buyuk(_):
    return render_template("hata.html", baslik="Fotoğraf çok büyük",
                           mesaj="En fazla 5 MB büyüklüğünde bir fotoğraf seç."), 413


if __name__ == "__main__":
    adres = "http://127.0.0.1:5000"
    print(f"\n  BiTabak çalışıyor: {adres}\n  Kapatmak için: Ctrl + C\n")
    threading.Timer(1.5, webbrowser.open, args=[adres]).start()
    app.run(host="127.0.0.1", port=5000)

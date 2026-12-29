# =====================================================================
# ilanlar.py  |  İLAN İŞLEVLERİ  |  Sorumlu: Hatice Sümeyra Akkaya
# ---------------------------------------------------------------------
# Rapordaki FR-02 (ilan oluşturma), FR-05 (gıda güvenliği), FR-06
# (listeleme ve filtreleme), FR-07 (adres onaydan sonra görünür),
# FR-14 (canlı bilgi kutusu) ve NFR-05 (dosya yükleme).
# =====================================================================
import io
import os
import re
from datetime import datetime, timedelta

from flask import (Blueprint, Response, abort, flash, g, jsonify,
                   redirect, render_template, request, url_for)
from PIL import Image, ImageOps

from models import Fotograf, Ilan, Kategori, Mahalle, Restoran, Talep, db
from uyelik import giris_gerekli, uye_gerekli

ilanlar = Blueprint("ilanlar", __name__)

BIRIMLER = ["adet", "porsiyon", "kg", "litre", "paket", "tepsi"]
ALERJENLER = ["gluten", "süt", "yumurta", "fındık-fıstık", "susam", "soya"]
EN_BUYUK_FOTOGRAF = 5 * 1024 * 1024  # 5 MB
AYNI_GUN_SINIRI = timedelta(hours=24)  # hazır yemek pişince en çok 24 saat

# Fotoğraf yüklenmezse yemeğin adına uygun temsili bir fotoğraf gösterilir.
TEMSILI = [
    (r"menemen", "menemen"), (r"sütlaç|sütlac", "sutlac"), (r"çorba", "corba"),
    (r"köfte", "kofte"), (r"fırın(da)? makarna", "firin"), (r"makarna|erişte", "makarna"),
    (r"pilav|pilaf", "pilav"), (r"salata", "salata"), (r"türlü|güveç|sote", "turlu"),
    (r"kurabiye", "kurabiye"), (r"kakaolu|çikolatalı kek|yaş pasta", "kakao"),
    (r"\bkek(i|ler)?\b|muffin", "kek"), (r"lokma", "lokma"), (r"böre[kğ]", "borek"), (r"baklava", "baklava"),
    (r"strudel", "strudel"),
    (r"ekme[kğ]", "koy"),
    (r"reçel|kavanoz|konserve", "recel"), (r"\belma\b", "elma"),
]
KATEGORI_FOTOGRAFI = {"Fırın ürünü": "koy", "Sebze-meyve": "elma",
                      "Hazır yemek": "turlu", "Paketli gıda": "recel"}


def kucuk_harf(yazi):
    """Türkçe'ye uygun küçük harf: I -> ı, İ -> i"""
    return yazi.replace("I", "ı").replace("İ", "i").lower()


def temsili_adres(baslik, kategori):
    """Yemeğin adına, bulunamazsa kategorisine uygun temsili fotoğrafı seçer."""
    baslik = kucuk_harf(baslik)
    dosya = next((d for desen, d in TEMSILI if re.search(desen, baslik)),
                 KATEGORI_FOTOGRAFI.get(kategori, "koy"))
    return url_for("static", filename=f"fotograflar/{dosya}.webp")


def gorsel_adresi(ilan):
    """İlanın kendi fotoğrafını, yoksa temsili fotoğrafı döndürür."""
    if ilan.fotograf:
        return url_for("ilanlar.fotograf_goster", foto_no=ilan.fotograf.photo_id)
    return temsili_adres(ilan.title, ilan.kategori.name)


def konum(ilan):
    """Restoran ilanında restoranın yeri, komşu ilanında mahallenin ortası.
    Böylece evden paylaşan kişinin tam yeri belli olmaz (KVKK)."""
    yer = ilan.restoran or ilan.mahalle
    return yer.latitude, yer.longitude


def ilan_bilgisi(ilan):
    """Canlı kutunun ihtiyaç duyduğu bilgiler. Tam adres burada YOKTUR."""
    enlem, boylam = konum(ilan)
    return {
        "no": ilan.listing_id, "baslik": ilan.title, "kategori": ilan.kategori.name,
        "gram": ilan.weight_g, "kisiBasiGram": ilan.kisi_basi_gram,
        "miktar": ilan.quantity, "birim": ilan.unit,
        "kisi": ilan.portions, "kalan": ilan.kalan_kisi,
        "pisti": ilan.cooked_at.isoformat() if ilan.cooked_at else None,
        "sonTuketim": ilan.expiry_at.isoformat(), "yayin": ilan.created_at.isoformat(),
        "alerjen": ilan.allergens, "durum": ilan.status, "talepAlir": ilan.talep_alir,
        "kimden": ilan.restoran.name if ilan.restoran else "Bir komşun",
        "restoranNo": ilan.restaurant_id, "mahalle": ilan.mahalle.name,
        "enlem": enlem, "boylam": boylam, "fotograf": ilan.fotograf is not None,
        "gorsel": gorsel_adresi(ilan),
        "adres": url_for("ilanlar.detay", ilan_no=ilan.listing_id),
    }


def acik_ilanlar():
    """Aktif, tarihi geçmemiş ve hâlâ yeri olan ilanlar. Süresi az kalan önce gelir."""
    liste = Ilan.query.filter(
        Ilan.status == "aktif", Ilan.expiry_at > datetime.now()
    ).order_by(Ilan.expiry_at).all()
    return [i for i in liste if i.kalan_kisi > 0]


def etki_sayilari():
    """Teslim edilen taleplerden hesaplanır: kaç kişilik ve kaç gram gıda kurtuldu?"""
    teslim = Talep.query.filter_by(status="teslim edildi").all()
    return {"kisi": sum(t.portions for t in teslim),
            "gram": sum(t.portions * t.ilan.kisi_basi_gram for t in teslim),
            "restoran": Restoran.query.filter(Restoran.address != "silindi").count()}


# ---------- Ana sayfa ----------
@ilanlar.route("/")
def ana_sayfa():
    mahalle_no = request.args.get("mahalle", type=int)
    kategori_no = request.args.get("kategori", type=int)
    aranan = request.args.get("ara", "").strip()

    hepsi = acik_ilanlar()
    liste = [i for i in hepsi
             if (not mahalle_no or i.neighborhood_id == mahalle_no)
             and (not kategori_no or i.category_id == kategori_no)
             and (not aranan or kucuk_harf(aranan) in kucuk_harf(i.title))]
    restoranlar = Restoran.query.filter(Restoran.address != "silindi").all()

    return render_template(
        "ana_sayfa.html", liste=liste, aranan=aranan, mahalle_no=mahalle_no,
        kategori_no=kategori_no, etki=etki_sayilari(),
        sofra=[ilan_bilgisi(i) for i in hepsi],
        restoranlar=restoranlar,
        mahalleler=Mahalle.query.order_by(Mahalle.name).all(),
        kategoriler=Kategori.query.order_by(Kategori.category_id).all())


# ---------- Canlı bilgi (sayfa yenilenmeden güncellenir) ----------
@ilanlar.route("/api/ilanlar")
def api_ilanlar():
    return jsonify([ilan_bilgisi(i) for i in acik_ilanlar()])


@ilanlar.route("/api/ilan/<int:ilan_no>")
def api_ilan(ilan_no):
    return jsonify(ilan_bilgisi(db.get_or_404(Ilan, ilan_no)))


# ---------- Yeni ilan ekle ----------
@ilanlar.route("/ilan-ekle", methods=["GET", "POST"])
@uye_gerekli
def ilan_ekle():
    hatalar = {}
    if request.method == "POST":
        ilan, hatalar = formu_oku()
        fotograf = request.files.get("photo")
        if not hatalar and fotograf and fotograf.filename:
            ilan.fotograf, hata = fotografi_hazirla(fotograf)
            if hata:
                hatalar["photo"] = hata
        if not hatalar:
            db.session.add(ilan)
            db.session.commit()
            flash("İlanın yayında. Eline sağlık!", "basari")
            return redirect(url_for("ilanlar.detay", ilan_no=ilan.listing_id))

    return render_template(
        "ilan_ekle.html", hatalar=hatalar, birimler=BIRIMLER, alerjenler=ALERJENLER,
        simdi=datetime.now(), secili_alerjen=request.form.getlist("allergens"),
        mahalleler=Mahalle.query.order_by(Mahalle.name).all(),
        kategoriler=Kategori.query.order_by(Kategori.category_id).all())


def tam_sayi(alan):
    """Formdaki sayıyı okur, sayı değilse 0 döndürür."""
    try:
        return int(request.form.get(alan, "").strip())
    except ValueError:
        return 0


def tarih_oku(alan):
    try:
        zaman = datetime.fromisoformat(request.form.get(alan, ""))
        return zaman.replace(tzinfo=None)
    except ValueError:
        return None


def formu_oku():
    """Formdaki bilgileri kontrol eder. Geriye (ilan, hatalar) döndürür."""
    hatalar = {}
    simdi = datetime.now()
    baslik = " ".join(request.form.get("title", "").split())
    adres = " ".join(request.form.get("address_detail", "").split())
    birim = request.form.get("unit", "")
    kategori = db.session.get(Kategori, request.form.get("category_id", type=int) or 0)
    mahalle_no = request.form.get("neighborhood_id", type=int) or 0
    alerjen = [a for a in ALERJENLER if a in request.form.getlist("allergens")]

    restoran = None
    restoran_no = request.form.get("restaurant_id", type=int)
    if restoran_no:
        restoran = db.session.get(Restoran, restoran_no)
        if restoran is None or restoran.owner_id != g.kullanici.user_id:
            hatalar["restaurant_id"] = "Yalnızca kendi işletmen adına paylaşabilirsin."
        else:  # restoranın adresi zaten kayıtlı
            mahalle_no, adres = restoran.neighborhood_id, restoran.address

    if not 3 <= len(baslik) <= 120:
        hatalar["title"] = "Yemeğin adını yaz (3 ile 120 karakter arası)."
    if kategori is None:
        hatalar["category_id"] = "Bir kategori seç."
    if db.session.get(Mahalle, mahalle_no) is None:
        hatalar["neighborhood_id"] = "Bir mahalle seç."
    if birim not in BIRIMLER:
        hatalar["unit"] = "Bir birim seç."
    if not 5 <= len(adres) <= 255:
        hatalar["address_detail"] = "Teslim adresini yaz (5 ile 255 karakter arası)."

    miktar = 0
    try:
        miktar = round(float(request.form.get("quantity", "").replace(",", ".")), 2)
    except (ValueError, OverflowError):
        pass
    if not 0 < miktar <= 99999:
        hatalar["quantity"] = "Sıfırdan büyük bir sayı yaz. Örnek: 10 veya 1,5"
    gram = tam_sayi("weight_g")
    if not 10 <= gram <= 500000:
        hatalar["weight_g"] = "Toplam ağırlığı gram olarak yaz. Örnek: 1200"
    kisi = tam_sayi("portions")
    if not 1 <= kisi <= 200:
        hatalar["portions"] = "Kaç kişi alabilir? 1 ile 200 arası bir sayı yaz."

    # ---- Gıda güvenliği kuralları (FR-05) ----
    pisme = tarih_oku("cooked_at")
    bitis = tarih_oku("expiry_at")
    if request.form.get("cooked_at") and pisme is None:
        hatalar["cooked_at"] = "Pişme zamanını takvimden seç."
    elif pisme and pisme > simdi + timedelta(minutes=5):
        hatalar["cooked_at"] = "Pişme zamanı gelecekte olamaz."
    elif kategori and kategori.requires_same_day and pisme is None:
        hatalar["cooked_at"] = "Hazır yemekte pişme zamanını yazmak zorunlu."
    if bitis is None:
        hatalar["expiry_at"] = "Son tüketim tarihini ve saatini seç."
    elif bitis <= simdi:
        hatalar["expiry_at"] = "Son tüketim tarihi geçmiş gıda paylaşılamaz."
    elif bitis > simdi + timedelta(days=730):
        hatalar["expiry_at"] = "Tarih çok ileri görünüyor, yılı kontrol et."
    elif pisme and kategori and kategori.requires_same_day and bitis > pisme + AYNI_GUN_SINIRI:
        hatalar["expiry_at"] = "Hazır yemek pişmesinden en çok 24 saat sonrasına kadar paylaşılır."

    if hatalar:
        return None, hatalar
    return Ilan(donor_id=g.kullanici.user_id, restaurant_id=restoran_no or None,
                title=baslik, category_id=kategori.category_id,
                neighborhood_id=mahalle_no, quantity=miktar, unit=birim,
                weight_g=gram, portions=kisi, cooked_at=pisme, expiry_at=bitis,
                allergens=", ".join(alerjen), address_detail=adres, status="aktif"), {}


def fotografi_hazirla(dosya):
    """Fotoğrafı kontrol edip küçültür. Geriye (fotoğraf, hata) döndürür."""
    dosya.seek(0, os.SEEK_END)
    boyut = dosya.tell()
    dosya.seek(0)
    if boyut > EN_BUYUK_FOTOGRAF:
        return None, "Fotoğraf en fazla 5 MB olabilir."
    try:
        # Dosyanın adına değil içine bakılır: gerçekten JPG veya PNG mi?
        with Image.open(dosya, formats=["JPEG", "PNG"]) as resim:
            resim = ImageOps.exif_transpose(resim).convert("RGB")
            resim.thumbnail((1200, 1200))
            # Yeni bir resim olarak kaydediyoruz. Böylece telefonun fotoğrafa
            # eklediği konum bilgisi silinir (adresin gizli kalması için önemli).
            temiz = Image.new("RGB", resim.size)
            temiz.paste(resim)
    except Exception:
        return None, "Yalnızca JPG veya PNG fotoğraf yükleyebilirsin."
    cikti = io.BytesIO()
    temiz.save(cikti, "JPEG", quality=85)
    return Fotograf(data=cikti.getvalue()), None


@ilanlar.route("/foto/<int:foto_no>.jpg")
def fotograf_goster(foto_no):
    cevap = Response(db.get_or_404(Fotograf, foto_no).data, mimetype="image/jpeg")
    cevap.headers["Cache-Control"] = "public, max-age=86400"
    return cevap


# ---------- İlan detayı ----------
@ilanlar.route("/ilan/<int:ilan_no>")
def detay(ilan_no):
    ilan = db.get_or_404(Ilan, ilan_no)
    benim_ilanim = g.kullanici is not None and ilan.donor_id == g.kullanici.user_id
    talebim = None
    if g.kullanici and not benim_ilanim:
        talebim = Talep.query.filter_by(
            listing_id=ilan_no, requester_id=g.kullanici.user_id).first()

    # FR-07: Tam adresi yalnızca ilan sahibi ve talebi onaylanan kişi görür.
    adres_gorunur = benim_ilanim or (
        talebim is not None and talebim.status in ("onaylandı", "teslim edildi"))
    # Restoranın adresi zaten herkese açıktır.
    adres_gorunur = adres_gorunur or ilan.restoran is not None

    return render_template(
        "detay.html", ilan=ilan, bilgi=ilan_bilgisi(ilan), talebim=talebim,
        benim_ilanim=benim_ilanim, adres_gorunur=adres_gorunur)


# ---------- İlanı yayından kaldır (kendi ilanı veya yönetici) ----------
@ilanlar.route("/ilan/<int:ilan_no>/kaldir", methods=["POST"])
@giris_gerekli("member", "admin")
def kaldir(ilan_no):
    ilan = db.get_or_404(Ilan, ilan_no)
    yonetici = g.kullanici.rol.role_name == "admin"
    if not yonetici and ilan.donor_id != g.kullanici.user_id:
        abort(403)
    if ilan.status not in ("aktif", "rezerve"):
        flash("Bu ilan zaten yayında değil.", "uyari")
    elif not yonetici and any(t.status == "onaylandı" for t in ilan.talepler):
        flash("Teslim bekleyen bir talep var, önce onu tamamla.", "hata")
    else:
        ilan.status = "kaldırıldı"
        ilan.fotograf = None  # yayından kalkan ilanın fotoğrafı silinir
        for talep in ilan.talepler:
            if talep.status in ("beklemede", "onaylandı"):
                talep.status = "reddedildi"
        db.session.commit()
        flash("İlan yayından kaldırıldı.", "basari")
    return redirect(url_for("yonetim.panel" if yonetici else "ilanlar.hesabim"))


# ---------- Hesabım ----------
@ilanlar.route("/hesabim")
@uye_gerekli
def hesabim():
    no = g.kullanici.user_id
    return render_template(
        "hesabim.html",
        ilanlarim=Ilan.query.filter_by(donor_id=no).order_by(Ilan.created_at.desc()).all(),
        taleplerim=Talep.query.filter_by(
            requester_id=no).order_by(Talep.requested_at.desc()).all())

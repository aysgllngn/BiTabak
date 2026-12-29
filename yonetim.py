# =====================================================================
# yonetim.py  |  YÖNETİCİ PANELİ  |  Sorumlu: Hatice Sümeyra Akkaya
# ---------------------------------------------------------------------
# Rapordaki FR-11: yönetici ilan kaldırabilir ve istatistikleri görür.
# =====================================================================
from flask import Blueprint, render_template

from ilanlar import etki_sayilari
from models import Ilan, Kullanici, Rol, Talep
from uyelik import yonetici_gerekli

yonetim = Blueprint("yonetim", __name__)


@yonetim.route("/yonetim")
@yonetici_gerekli
def panel():
    durumlar = ["aktif", "rezerve", "teslim edildi", "kaldırıldı"]
    return render_template(
        "yonetim.html", etki=etki_sayilari(),
        uye_sayisi=Kullanici.query.join(Rol).filter(
            Rol.role_name == "member", Kullanici.full_name != "Silinen üye").count(),
        talep_sayisi=Talep.query.count(),
        teslim_sayisi=Talep.query.filter_by(status="teslim edildi").count(),
        durumlar={d: Ilan.query.filter_by(status=d).count() for d in durumlar},
        ilanlar=Ilan.query.order_by(Ilan.created_at.desc()).limit(200).all())

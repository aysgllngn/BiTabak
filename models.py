# =====================================================================
# models.py  |  VERİTABANI TABLOLARI  |  Sorumlu: Hatice Sümeyra Akkaya
# ---------------------------------------------------------------------
# Rapordaki 11. bölümde yazan 8 tablo burada tanımlanır.
# Her "class" veritabanında bir tablodur, içindeki her satır bir sütundur.
#   primary_key=True  -> PK (birincil anahtar)
#   ForeignKey(...)   -> FK (başka tabloya bağlantı)
#   nullable=False    -> NN (boş bırakılamaz)
# =====================================================================
from datetime import datetime

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine

db = SQLAlchemy()


# SQLite, FK kontrolünü kendiliğinden yapmaz. Bu kısım kontrolü açar.
@event.listens_for(Engine, "connect")
def yabanci_anahtar_kontrolunu_ac(baglanti, _):
    if "sqlite" in type(baglanti).__module__:  # Postgres'te zaten açıktır
        baglanti.execute("PRAGMA foreign_keys=ON")


class Rol(db.Model):
    __tablename__ = "roles"
    role_id = db.Column(db.Integer, primary_key=True)
    role_name = db.Column(db.String(30), nullable=False, unique=True)  # member, admin


class Mahalle(db.Model):
    __tablename__ = "neighborhoods"
    neighborhood_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    district = db.Column(db.String(80), nullable=False)
    city = db.Column(db.String(80), nullable=False)
    latitude = db.Column(db.Float, nullable=False)   # mahallenin yaklaşık ortası
    longitude = db.Column(db.Float, nullable=False)


class Kullanici(db.Model):
    __tablename__ = "users"
    user_id = db.Column(db.Integer, primary_key=True)
    role_id = db.Column(db.Integer, db.ForeignKey("roles.role_id"), nullable=False)
    neighborhood_id = db.Column(
        db.Integer, db.ForeignKey("neighborhoods.neighborhood_id"), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)  # şifrenin özeti
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    # relationship: bağlı tabloya kolay ulaşmak için. Örnek: kullanici.rol.role_name
    rol = db.relationship("Rol")
    mahalle = db.relationship("Mahalle")
    restoranlar = db.relationship("Restoran", back_populates="sahip")


class Restoran(db.Model):
    __tablename__ = "restaurants"
    restaurant_id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    neighborhood_id = db.Column(
        db.Integer, db.ForeignKey("neighborhoods.neighborhood_id"), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    kind = db.Column(db.String(30), nullable=False)  # lokanta, fırın, kafe, tatlıcı, market
    address = db.Column(db.String(255), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    opens_at = db.Column(db.String(5), nullable=False)   # örnek: 08:00
    closes_at = db.Column(db.String(5), nullable=False)  # örnek: 21:30

    sahip = db.relationship("Kullanici", back_populates="restoranlar")
    mahalle = db.relationship("Mahalle")
    ilanlar = db.relationship("Ilan", back_populates="restoran")


class Kategori(db.Model):
    __tablename__ = "categories"
    category_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(60), nullable=False)
    requires_same_day = db.Column(db.Boolean, nullable=False, default=False)


class Ilan(db.Model):
    __tablename__ = "listings"
    listing_id = db.Column(db.Integer, primary_key=True)
    donor_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    restaurant_id = db.Column(db.Integer, db.ForeignKey("restaurants.restaurant_id"))
    category_id = db.Column(
        db.Integer, db.ForeignKey("categories.category_id"), nullable=False)
    neighborhood_id = db.Column(
        db.Integer, db.ForeignKey("neighborhoods.neighborhood_id"), nullable=False)
    title = db.Column(db.String(120), nullable=False)
    quantity = db.Column(db.Numeric(8, 2, asdecimal=False), nullable=False)
    unit = db.Column(db.String(20), nullable=False)
    weight_g = db.Column(db.Integer, nullable=False)   # toplam ağırlık (gram)
    portions = db.Column(db.Integer, nullable=False)   # kaç kişi alabilir
    cooked_at = db.Column(db.DateTime)                 # pişme zamanı (pişmediyse boş)
    expiry_at = db.Column(db.DateTime, nullable=False)  # son tüketim tarihi ve saati
    allergens = db.Column(db.String(120), nullable=False, default="")
    address_detail = db.Column(db.String(255), nullable=False)  # onaya kadar gizli
    # aktif, rezerve, teslim edildi, kaldırıldı
    status = db.Column(db.String(20), nullable=False, default="aktif")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    bagisci = db.relationship("Kullanici")
    restoran = db.relationship("Restoran", back_populates="ilanlar")
    kategori = db.relationship("Kategori")
    mahalle = db.relationship("Mahalle")
    fotograf = db.relationship("Fotograf", back_populates="ilan", uselist=False,
                               lazy="joined", cascade="all, delete-orphan")
    talepler = db.relationship(
        "Talep", back_populates="ilan", order_by="Talep.requested_at")

    @property
    def kalan_kisi(self):
        """Onaylanan taleplerden sonra kaç kişilik yer kaldı?"""
        verilen = sum(t.portions for t in self.talepler
                      if t.status in ("onaylandı", "teslim edildi"))
        return max(self.portions - verilen, 0)

    @property
    def kisi_basi_gram(self):
        return round(self.weight_g / self.portions)

    @property
    def tarihi_gecti(self):
        return self.expiry_at <= datetime.now()

    @property
    def talep_alir(self):
        return self.status == "aktif" and not self.tarihi_gecti and self.kalan_kisi > 0


class Fotograf(db.Model):
    """Üyenin yüklediği yemek fotoğrafı. Dosya olarak değil veritabanında durur,
    böylece site internette çalışırken de kaybolmaz."""
    __tablename__ = "photos"
    photo_id = db.Column(db.Integer, primary_key=True)
    listing_id = db.Column(db.Integer, db.ForeignKey("listings.listing_id"),
                           nullable=False, unique=True)  # her ilanda en çok 1 fotoğraf
    # deferred: listelerde boşuna okunmaz, yalnızca fotoğraf istenince okunur
    data = db.deferred(db.Column(db.LargeBinary, nullable=False))

    ilan = db.relationship("Ilan", back_populates="fotograf")


class Talep(db.Model):
    __tablename__ = "requests"
    # FR-08: Bir kullanıcı aynı ilana yalnızca 1 talep gönderebilir.
    __table_args__ = (db.UniqueConstraint("listing_id", "requester_id"),)

    request_id = db.Column(db.Integer, primary_key=True)
    listing_id = db.Column(
        db.Integer, db.ForeignKey("listings.listing_id"), nullable=False)
    requester_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    portions = db.Column(db.Integer, nullable=False, default=1)  # kaç kişilik istedi
    # beklemede, onaylandı, reddedildi, teslim edildi, iptal edildi
    status = db.Column(db.String(20), nullable=False, default="beklemede")
    pickup_code = db.Column(db.String(6))  # talep onaylanınca oluşur
    requested_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    ilan = db.relationship("Ilan", back_populates="talepler")
    alici = db.relationship("Kullanici")

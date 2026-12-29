# =====================================================================
# egitim_verisi.py  |  YAPAY ZEKÂ İÇİN ÖRNEKLER  |  Sorumlu: Hatice Sümeyra Akkaya
# ---------------------------------------------------------------------
# EGITIM: model bu örneklerden öğrenir.
# TEST:   modelin daha önce görmediği 50 örnek. Doğruluk bununla ölçülür.
# =====================================================================
EGITIM = {
    "Fırın ürünü": """taze simit; susamlı simit; köy ekmeği; ekşi mayalı ekmek; tam buğday
        ekmeği; çavdar ekmeği; beyaz ekmek; francala; bazlama; lavaş; yufka ekmeği; ramazan
        pidesi; peynirli poğaça; zeytinli poğaça; patatesli poğaça; sade açma; çikolatalı açma;
        su böreği; kol böreği; ıspanaklı börek; peynirli börek; sigara böreği; tepsi böreği;
        kıymalı börek; elmalı kurabiye; un kurabiyesi; tuzlu kurabiye; kakaolu kek; havuçlu
        kek; limonlu kek; muffin; kruvasan; çörek; tahinli çörek; ay çöreği; baklava; fıstıklı
        baklava; şöbiyet; revani; galeta; grissini; kandil simidi; mısır ekmeği; yaş pasta;
        kadayıf; cevizli kadayıf; paskalya çöreği; peynirli pide; tost ekmeği; sandviç
        ekmeği; elmalı strudel; pudra şekerli lokma""",
    "Sebze-meyve": """domates; çeri domates; salatalık; yeşil biber; kırmızı biber; patlıcan;
        kabak; bal kabağı; havuç; patates; taze patates; kuru soğan; yeşil soğan; sarımsak;
        ıspanak; pırasa; kereviz; lahana; karnabahar; brokoli; marul; maydanoz; dereotu; nane;
        roka; semizotu; taze fasulye; bezelye; bamya; enginar; turp; pancar; elma; amasya
        elması; armut; ayva; muz; portakal; mandalina; limon; greyfurt; üzüm; çilek; kiraz;
        vişne; kayısı; şeftali; erik; karpuz; kavun; incir; nar; kivi; trabzon hurması;
        bahçeden sebze; karışık meyve kasası""",
    "Hazır yemek": """mercimek çorbası; ezogelin çorbası; tarhana çorbası; yayla çorbası;
        domates çorbası; tavuk suyu çorba; kuru fasulye; etli nohut; pirinç pilavı; bulgur
        pilavı; tavuklu pilav; nohutlu pilav; karnıyarık; imam bayıldı; zeytinyağlı taze
        fasulye; zeytinyağlı yaprak sarma; biber dolması; kabak dolması; lahana sarması; etli
        güveç; türlü; patates yemeği; ıspanak yemeği; pırasa yemeği; bezelye yemeği; izmir
        köfte; ızgara köfte; mercimek köftesi; çiğ köfte; tavuk sote; et sote; fırında tavuk;
        haşlanmış tavuk; mantı; fırın makarna; soslu makarna; kısır; mevsim salatası; çoban
        salatası; rus salatası; patates salatası; cacık; menemen; musakka; hünkar beğendi;
        sütlaç; aşure; balık ızgara; pişmiş yemek; ev yemeği; öğle yemeği menüsü""",
    "Paketli gıda": """açılmamış makarna; paket makarna; paket pirinç; paket bulgur; kuru
        mercimek paketi; kuru nohut paketi; un paketi; şeker paketi; tuz; ayçiçek yağı;
        zeytinyağı şişesi; konserve ton balığı; konserve mısır; konserve bezelye; salça
        kavanozu; domates salçası; reçel kavanozu; bal kavanozu; zeytin kavanozu; turşu
        kavanozu; paket bisküvi; çikolata paketi; gofret; cips; kraker; kuruyemiş paketi; çay
        paketi; bitki çayı; türk kahvesi paketi; hazır çorba paketi; kutu süt; uzun ömürlü
        süt; meyve suyu kutusu; ayran kutusu; maden suyu; mısır gevreği; yulaf ezmesi paketi;
        bebek maması; ketçap; mayonez; sirke; baharat paketi; hazır puding; hazır kek karışımı;
        tahin kavanozu; pekmez; paket erişte; şehriye paketi; irmik paketi; nişasta""",
}

TEST = {
    "Fırın ürünü": """çıtır simit; kepekli ekmek; dereotlu poğaça; kaşarlı açma; ev yapımı
        börek; cevizli kek; kakaolu kurabiye; cevizli baklava; haşhaşlı çörek; dünkü ekmekler;
        patatesli börek; damla çikolatalı kurabiye; ramazan pidesi büyük boy""",
    "Sebze-meyve": """bahçeden domates; tarla salatalığı; organik havuç; kırmızı elma; taze
        ıspanak; bir kasa portakal; dolmalık biber; yerli muz; sofralık üzüm; tatlı patates;
        taze nane demeti; çekirdeksiz mandalina""",
    "Hazır yemek": """ev yapımı mercimek çorbası; tereyağlı pirinç pilavı; etli kuru fasulye;
        zeytinyağlı biber dolması; fırında köfte; tavuklu nohutlu pilav; sebzeli güveç; domates
        soslu makarna; kremalı tavuk çorbası; yaprak sarma; patates püresi yemeği; akdeniz
        salatası; etli türlü""",
    "Paketli gıda": """açılmamış pirinç paketi; konserve fasulye; vişne reçeli kavanozu; bisküvi
        kutusu; ayçiçek yağı şişesi; paket çay; kakaolu puding paketi; ton balığı konservesi;
        kutu meyve suyu; paket kahve; domates salçası kavanozu; yulaf paketi""",
}


def orneklere_ayir(veri):
    """{"kategori": "a; b; c"} -> [("a", "kategori"), ("b", "kategori"), ...]"""
    return [(" ".join(ad.split()), kategori)
            for kategori, yazi in veri.items() for ad in yazi.split(";")]

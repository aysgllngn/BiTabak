# BiTabak

Artan yemeği mahalledeki komşularla buluşturan paylaşım sitesi.

**Canlı site:** https://bitabak.vercel.app

![Ana sayfa](belgeler/ekranlar/1_Ana_Sayfa.png)

## Neler yapıyor?

- Bulunduğun yere göre çevredeki lokanta, fırın, kafe, tatlıcı ve marketleri gösterir.
- Her yemeğin gramını, ne zaman piştiğini, son tüketim zamanını ve kaç kişinin alabileceğini canlı gösterir.
- Talep gönderme, onay ve 6 haneli kodla teslim alma.
- Yapay zekâ ile kategori ve tarif önerisi. Bilgisayarda çalışır, dışarıya veri göndermez.
- Tarihi geçmiş gıdayı ve 24 saati aşan hazır yemeği yayınlamaz.
- Ev adresini yalnızca talebi onaylanan kişiye gösterir.

## Çalıştırma (Windows)

1. python.org adresinden Python kur, "Add python.exe to PATH" kutusunu işaretle.
2. `BASLAT` dosyasına çift tıkla.

Mac veya Linux:

```
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

Testler: `python testler.py`. Deneme üyeleri `OKUBENI.txt` dosyasında.

## Belgeler

| Klasör | İçinde ne var? |
|---|---|
| [belgeler/ekranlar](belgeler/ekranlar) | Sitenin son halinden ekran görüntüleri |
| [belgeler/taslaklar](belgeler/taslaklar) | Kod yazmadan önce çizilen ilk taslaklar (mockup) |
| [belgeler/raporlar](belgeler/raporlar) | Proje raporları |
| [belgeler](belgeler) | ER ve kullanım durumu diyagramları |

## Ekip ve görevler

- **Ayşegül Birangan:** gereksinimler, ekran taslakları, ön yüz (HTML, CSS, JavaScript)
- **Hatice Sümeyra Akkaya:** veritabanı, arka yüz (Python, Flask), yapay zekâ, testler

## Notlar

Sitedeki işletmeler, kişiler ve konumlar örnektir. Fotoğrafların kaynakları ve lisansları
`static/fotograflar/KAYNAKLAR.txt` dosyasındadır.

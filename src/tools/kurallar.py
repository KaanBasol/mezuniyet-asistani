"""Yönetmelik ve yönergelerden alınan sabit kurallar.

Her sabitin yanında dayandığı madde yazılıdır; araçların çıktısında bu madde bilgisi
de döndürülür, böylece dil modeli cevabını yönetmeliğe dayandırabilir.
"""

# Ölçme ve Değerlendirme Esasları Yönergesi, Tablo 2 ve Madde 10
HARF_KATSAYI = {
    "AA": 4.00, "BA": 3.50, "BB": 3.00, "CB": 2.50, "CC": 2.00,
    "DC": 1.50, "DD": 1.00, "FD": 0.50, "FF": 0.00, "F1": 0.00, "F2": 0.00,
}
BASARILI_NOTLAR = {"AA", "BA", "BB", "CB", "CC"}          # Madde 10/1-a
KOSULLU_NOTLAR = {"DC"}                                    # Madde 10/1-b
BASARISIZ_NOTLAR = {"DD", "FD", "FF", "F1", "F2"}          # Madde 10/1-c,ç,d
GECERLI_NOTLAR = set(HARF_KATSAYI)

# Ölçme ve Değerlendirme Esasları Yönergesi Madde 11, Yönetmelik Madde 29
MEZUNIYET_MIN_GNO = 2.00

# Yönetmelik Madde 21
MIN_DONEM_AKTS = 30          # 21/3
MAX_DONEM_AKTS = 40          # 21/3
MAX_DONEM_AKTS_MEZUNIYET = 50  # 21/7: birbirini izleyen iki yarıyıl sonunda mezun olabilecekler
UST_YARIYIL_MIN_GNO = 3.00   # 21/4

# Yönetmelik Madde 10
AZAMI_SURE_YIL = 7

KAYNAK = {
    "gno": "Yönetmelik Madde 26 (ağırlıklı not ortalaması) ve Madde 21/14 (tekrarda son not geçerlidir)",
    "harf": "Ölçme ve Değerlendirme Esasları Yönergesi Madde 10 ve Tablo 2",
    "mezuniyet": "Yönetmelik Madde 29 ve Ölçme ve Değerlendirme Esasları Yönergesi Madde 11",
    "ders_yuku": "Yönetmelik Madde 21/2, 21/3, 21/4 ve 21/7",
    "tekrar": "Yönetmelik Madde 21/9 ve 21/14",
    "on_kosul": "Yönetmelik Madde 20/1-c ve müfredat ön koşullar listesi",
}

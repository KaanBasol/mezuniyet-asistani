"""Duman testi: Her model basit bir araç çağrısını yapabiliyor mu?

Çalıştırma:
    .\\.venv\\Scripts\\python.exe experiments\\smoke_test.py
    .\\.venv\\Scripts\\python.exe experiments\\smoke_test.py qwen2.5:1.5b
"""
import json
import sys
import time

import ollama

# Not tablosu (örnek; gerçek değerler yönetmelikten alınacak)
HARF_KATSAYI = {"AA": 4.0, "BA": 3.5, "BB": 3.0, "CB": 2.5, "CC": 2.0,
                "DC": 1.5, "DD": 1.0, "FD": 0.5, "FF": 0.0}


def gno_hesapla(dersler: list[dict]) -> dict:
    """AKTS ağırlıklı genel not ortalaması hesaplar."""
    toplam_akts = sum(d["akts"] for d in dersler)
    toplam_puan = sum(d["akts"] * HARF_KATSAYI[d["harf"]] for d in dersler)
    return {"gno": round(toplam_puan / toplam_akts, 2), "toplam_akts": toplam_akts}


ARACLAR = {"gno_hesapla": gno_hesapla}

ARAC_TANIMLARI = [{
    "type": "function",
    "function": {
        "name": "gno_hesapla",
        "description": "Öğrencinin aldığı derslerin AKTS ve harf notlarından genel not ortalamasını (GNO) hesaplar.",
        "parameters": {
            "type": "object",
            "properties": {
                "dersler": {
                    "type": "array",
                    "description": "Ders listesi",
                    "items": {
                        "type": "object",
                        "properties": {
                            "akts": {"type": "integer", "description": "Dersin AKTS değeri"},
                            "harf": {"type": "string", "description": "Harf notu, örn. AA, BA, CC, FF"},
                        },
                        "required": ["akts", "harf"],
                    },
                }
            },
            "required": ["dersler"],
        },
    },
}]

SORU = ("Bu dönem Programlama dersinden 6 AKTS ile AA, Matematik dersinden 5 AKTS ile CC, "
        "Fizik dersinden 4 AKTS ile BB aldım. Genel not ortalamam kaç?")
BEKLENEN = gno_hesapla([{"akts": 6, "harf": "AA"}, {"akts": 5, "harf": "CC"}, {"akts": 4, "harf": "BB"}])


def test_et(model: str) -> None:
    print(f"\n{'=' * 60}\nMODEL: {model}\n{'=' * 60}")
    mesajlar = [
        {"role": "system", "content": "Sen bir üniversite akademik danışman asistanısın. "
                                      "Hesaplamaları kendin yapma, her zaman uygun aracı çağır. Türkçe cevap ver."},
        {"role": "user", "content": SORU},
    ]
    t0 = time.perf_counter()
    yanit = ollama.chat(model=model, messages=mesajlar, tools=ARAC_TANIMLARI,
                        options={"temperature": 0})
    t1 = time.perf_counter()

    cagrilar = yanit.message.tool_calls or []
    if not cagrilar:
        print(f"❌ Araç çağrılmadı ({t1 - t0:.1f} sn). Ham cevap:\n{yanit.message.content}")
        return

    mesajlar.append(yanit.message)
    for c in cagrilar:
        ad, arg = c.function.name, c.function.arguments
        print(f"🔧 Çağrılan araç: {ad}\n   Parametreler: {json.dumps(arg, ensure_ascii=False)}")
        try:
            sonuc = ARACLAR[ad](**arg)
        except Exception as e:  # hatalı parametre
            sonuc = {"hata": str(e)}
        dogru = sonuc == BEKLENEN
        print(f"   Sonuç: {sonuc}  {'✅ doğru' if dogru else '❌ beklenen: ' + str(BEKLENEN)}")
        mesajlar.append({"role": "tool", "content": json.dumps(sonuc, ensure_ascii=False), "tool_name": ad})

    son = ollama.chat(model=model, messages=mesajlar, options={"temperature": 0})
    t2 = time.perf_counter()
    print(f"💬 Model cevabı: {son.message.content.strip()}")
    print(f"⏱  Süre: araç seçimi {t1 - t0:.1f} sn, toplam {t2 - t0:.1f} sn")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    modeller = sys.argv[1:] or ["qwen2.5:1.5b", "gemma3:1b", "lfm3:1.7b"]
    for m in modeller:
        try:
            test_et(m)
        except Exception as e:
            print(f"⚠️  {m} çalıştırılamadı: {e}")

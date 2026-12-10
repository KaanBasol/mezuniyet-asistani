"""Karşılaştırmalı deneyi yürütür: 50 senaryo x 3 model x 3 tekrar = 450 çalıştırma.

* Her senaryonun yönetmelik parçaları bir kez getirilir ve üç modele AYNI parçalar verilir.
* Modeller sırayla çalıştırılır (4 GB ekran kartı belleği için; formdaki risk 2).
* Her çalıştırma bittiğinde sonuç experiments/results/deney_sonuclari.jsonl dosyasına eklenir;
  script yarıda kesilirse yeniden çalıştırıldığında kaldığı yerden devam eder.

Çalıştırma:
  .\\.venv\\Scripts\\python.exe scripts\\deney.py                 (tam deney)
  .\\.venv\\Scripts\\python.exe scripts\\deney.py --hizli          (her modelde 5 senaryo, 1 tekrar: deneme)
  .\\.venv\\Scripts\\python.exe scripts\\deney.py --model qwen2.5:1.5b
"""
import argparse
import json
import sys
import time
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))

import ollama  # noqa: E402

from src.agent.ajan import cevapla  # noqa: E402
from src.deney.puanlama import puanla  # noqa: E402
from src.rag.indeks import ara  # noqa: E402

SONUC = KOK / "experiments/results/deney_sonuclari.jsonl"
GETIRME = KOK / "experiments/results/getirme_sonuclari.json"


def getirme_sonuclari(senaryolar, k):
    """Her senaryo için RAG sonuçlarını bir kez hesaplar ve dosyada sabitler (nihai test koşulları sabit)."""
    if GETIRME.exists():
        kayit = json.loads(GETIRME.read_text(encoding="utf-8"))
        if set(kayit) >= {s["id"] for s in senaryolar}:
            return kayit
    kayit = {}
    for s in senaryolar:
        parcalar = ara(s["soru"], k)
        bulunan = [f"{p['belge']}:{p['madde']}" for p in parcalar]
        ilgili = set(s["ilgili_maddeler"])
        kayit[s["id"]] = {"parcalar": parcalar, "getirilen_maddeler": bulunan,
                          "recall@5": len(ilgili & set(bulunan)) / len(ilgili)}
    GETIRME.write_text(json.dumps(kayit, ensure_ascii=False, indent=1), encoding="utf-8")
    return kayit


def bellek_olcumu(model):
    for m in ollama.ps().models:
        if m.model == model or m.model.startswith(model.split(":")[0] + ":"):
            return {"bellek_bayt": m.size, "ekran_karti_bellek_bayt": m.size_vram}
    return {"bellek_bayt": None, "ekran_karti_bellek_bayt": None}


SICAK_ESIK, SERIN_ESIK = 78, 65   # °C: ekran kartı bu sıcaklığa ulaşınca mola, buna inince devam
ARA_BEKLEME_SN = 1.5               # her çalıştırma arasında kısa dinlenme
UZUN_MOLA_HER, UZUN_MOLA_SN = 50, 120


def gpu_sicakligi():
    import subprocess
    try:
        c = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=10)
        return int(c.stdout.strip().splitlines()[0])
    except Exception:
        return None


def serinlet(yapilan_sayisi):
    """Dizüstü bilgisayarın aşırı ısınmasını önler. Molalar ölçüm dışındadır; yanıt sürelerini etkilemez."""
    time.sleep(ARA_BEKLEME_SN)
    if yapilan_sayisi and yapilan_sayisi % UZUN_MOLA_HER == 0:
        print(f"  ~ {UZUN_MOLA_HER} çalıştırma tamamlandı, {UZUN_MOLA_SN} sn soğuma molası", flush=True)
        time.sleep(UZUN_MOLA_SN)
    s = gpu_sicakligi()
    if s is not None and s >= SICAK_ESIK:
        print(f"  ~ ekran kartı {s}°C, {SERIN_ESIK}°C altına inene kadar mola", flush=True)
        while (s := gpu_sicakligi()) is not None and s > SERIN_ESIK:
            time.sleep(15)
        print(f"  ~ {s}°C, devam", flush=True)


def modeli_bosalt(model):
    try:
        ollama.generate(model=model, prompt="", keep_alive=0)
    except Exception:
        pass


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--hizli", action="store_true")
    ap.add_argument("--model", action="append")
    a = ap.parse_args()

    ayar = json.loads((KOK / "experiments/deney_ayarlari.json").read_text(encoding="utf-8"))
    veri = json.loads((KOK / "data/scenarios/senaryolar.json").read_text(encoding="utf-8"))
    senaryolar = veri["senaryolar"]
    if a.hizli:
        senaryolar = senaryolar[::10]  # her kategoriden 1
    tohumlar = ayar["uretim_ayarlari"]["tekrar_tohumlari"][: 1 if a.hizli else ayar["tekrar_sayisi"]]
    modeller = a.model or list(ayar["modeller"].values())
    getirme = getirme_sonuclari(veri["senaryolar"], ayar["getirilen_parca_sayisi"])

    yapilan = set()
    if SONUC.exists():
        for satir in SONUC.read_text(encoding="utf-8").splitlines():
            r = json.loads(satir)
            yapilan.add((r["model"], r["senaryo_id"], r["tekrar"]))

    toplam = len(modeller) * len(senaryolar) * len(tohumlar)
    sayac = bu_oturumda = 0
    t_bas = time.perf_counter()
    for model in modeller:
        for m in modeller:
            if m != model:
                modeli_bosalt(m)
        for tekrar, tohum in enumerate(tohumlar, 1):
            secenekler = {"temperature": ayar["uretim_ayarlari"]["temperature"],
                          "num_ctx": ayar["uretim_ayarlari"]["num_ctx"], "seed": tohum}
            for s in senaryolar:
                sayac += 1
                if (model, s["id"], tekrar) in yapilan:
                    continue
                bu_oturumda += 1
                serinlet(bu_oturumda)
                k = cevapla(model, s["soru"], s["ogrenci_id"], getirme[s["id"]]["parcalar"], secenekler)
                p = puanla(k, s, veri["olumlu_deseni"], veri["olumsuz_deseni"])
                kayit = {"model": model, "senaryo_id": s["id"], "kategori": s["kategori"], "tekrar": tekrar,
                         "tohum": tohum, **{x: k[x] for x in k if x != "model"}, **p, **bellek_olcumu(model),
                         "recall@5": getirme[s["id"]]["recall@5"], "zaman": time.strftime("%Y-%m-%d %H:%M:%S")}
                with open(SONUC, "a", encoding="utf-8") as f:
                    f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
                gecen = time.perf_counter() - t_bas
                print(f"[{sayac}/{toplam}] {model:13} t{tekrar} {s['id']} araç={'✓' if p['arac_cagirma_basari'] else '✗'} "
                      f"kural={'✓' if p['kural_dogru'] else '✗'} {k['sure_toplam_sn']:.1f}sn "
                      f"{p['hata_sinifi'] or ''}  (geçen {gecen / 60:.0f} dk)", flush=True)
    print("DENEY TAMAMLANDI")


if __name__ == "__main__":
    main()

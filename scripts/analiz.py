"""Deney sonuçlarını analiz eder: tablolar (Markdown) ve grafikler (PNG).

TÜBİTAK formu 2.5: başarı oranları, ortalama/ortanca yanıt süreleri, bellek tüketimi,
üç tekrardaki değişkenlik ve hata sınıflandırması.

Çalıştırma:  .\\.venv\\Scripts\\python.exe scripts\\analiz.py
Çıktılar:    experiments/results/rapor.md, experiments/results/grafikler/*.png
"""
import json
import sys
from pathlib import Path

import pandas as pd

KOK = Path(__file__).resolve().parent.parent
SONUC = KOK / "experiments/results/deney_sonuclari.jsonl"
CIKTI = KOK / "experiments/results"
GRAFIK = CIKTI / "grafikler"
AD = {"lfm3:1.7b": "LFM3-1.7B", "qwen2.5:1.5b": "Qwen2.5-1.5B", "gemma3:1b": "Gemma3-1B"}
SIRA = ["LFM3-1.7B", "Qwen2.5-1.5B", "Gemma3-1B"]


def yukle() -> pd.DataFrame:
    df = pd.DataFrame([json.loads(s) for s in SONUC.read_text(encoding="utf-8").splitlines()])
    df["Model"] = pd.Categorical(df["model"].map(AD).fillna(df["model"]),
                                 categories=[m for m in SIRA if m in set(df["model"].map(AD))], ordered=True)
    return df


def ozet_tablosu(df):
    g = df.groupby("Model", observed=True)
    t = pd.DataFrame({
        "Çalıştırma": g.size(),
        "Kural uygulama doğruluğu (%)": g["kural_dogru"].mean() * 100,
        "Araç çağırma başarısı (%)": g["arac_cagirma_basari"].mean() * 100,
        "Doğru araç (%)": g["arac_dogru"].mean() * 100,
        "Ort. yanıt süresi (sn)": g["sure_toplam_sn"].mean(),
        "Ortanca yanıt süresi (sn)": g["sure_toplam_sn"].median(),
        "En yüksek bellek (MB)": g["bellek_bayt"].max() / 2**20,
    })
    return t.round(2)


def kategori_tablosu(df, sutun="kural_dogru"):
    return (df.pivot_table(index="kategori", columns="Model", values=sutun, aggfunc="mean", observed=True) * 100).round(1)


def hata_tablosu(df):
    h = df[df["hata_sinifi"].notna()]
    return h.pivot_table(index="hata_sinifi", columns="Model", values="senaryo_id", aggfunc="count",
                         fill_value=0, observed=True)


def degiskenlik_tablosu(df):
    """Her model için: tekrar başına doğruluk, tekrarlar arası std ve senaryo bazında tutarlılık."""
    satirlar = []
    for model, d in df.groupby("Model", observed=True):
        tekrar_dogruluk = d.groupby("tekrar")["kural_dogru"].mean() * 100
        tutarli = d.groupby("senaryo_id")["kural_dogru"].nunique().eq(1).mean() * 100
        satir = {"Model": model, **{f"Tekrar {t} (%)": v for t, v in tekrar_dogruluk.items()},
                 "Std. sapma (puan)": tekrar_dogruluk.std(ddof=0), "3 tekrarda aynı sonuç (%)": tutarli}
        satirlar.append(satir)
    return pd.DataFrame(satirlar).set_index("Model").round(2)


def grafikler(df, ozet):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    GRAFIK.mkdir(exist_ok=True)
    renk = ["#2a6f97", "#e07a5f", "#81b29a"]

    ax = ozet[["Kural uygulama doğruluğu (%)", "Araç çağırma başarısı (%)"]].plot.bar(
        rot=0, figsize=(7, 4), color=renk[:2], ylim=(0, 100))
    ax.set_ylabel("%"), ax.set_title("Modellere göre başarı oranları"), ax.legend(loc="lower right")
    plt.tight_layout(), plt.savefig(GRAFIK / "basari_oranlari.png", dpi=150), plt.close()

    kt = kategori_tablosu(df)
    ax = kt.plot.barh(figsize=(8, 4.5), color=renk[: len(kt.columns)], xlim=(0, 100))
    ax.set_xlabel("Kural uygulama doğruluğu (%)"), ax.set_ylabel(""), ax.set_title("Kategorilere göre doğruluk")
    plt.tight_layout(), plt.savefig(GRAFIK / "kategori_dogruluk.png", dpi=150), plt.close()

    fig, ax = plt.subplots(figsize=(6, 4))
    modeller = list(ozet.index)
    ax.boxplot([df[df["Model"] == m]["sure_toplam_sn"] for m in modeller], showfliers=False)
    ax.set_xticks(range(1, len(modeller) + 1), modeller)
    ax.set_ylabel("saniye"), ax.set_title("Yanıt süresi dağılımı")
    plt.tight_layout(), plt.savefig(GRAFIK / "yanit_suresi.png", dpi=150), plt.close()

    ht = hata_tablosu(df)
    if not ht.empty:
        ax = ht.T.plot.bar(stacked=True, rot=0, figsize=(7, 4))
        ax.set_ylabel("hatalı çalıştırma sayısı"), ax.set_title("Hata sınıflarının dağılımı")
        plt.tight_layout(), plt.savefig(GRAFIK / "hata_siniflari.png", dpi=150), plt.close()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    df = yukle()
    ozet = ozet_tablosu(df)
    getirme = json.loads((CIKTI / "getirme_sonuclari.json").read_text(encoding="utf-8"))
    recall = sum(v["recall@5"] for v in getirme.values()) / len(getirme)

    bolumler = [
        "# Deney Sonuçları\n",
        f"Toplam çalıştırma: **{len(df)}** · Bilgi getirme Recall@5 (50 senaryo): **{recall:.3f}**\n",
        "## Genel karşılaştırma\n", ozet.to_markdown(), "",
        "## Kategorilere göre kural uygulama doğruluğu (%)\n", kategori_tablosu(df).to_markdown(), "",
        "## Kategorilere göre araç çağırma başarısı (%)\n", kategori_tablosu(df, "arac_cagirma_basari").to_markdown(), "",
        "## Hata sınıfları (çalıştırma sayısı)\n", hata_tablosu(df).to_markdown(), "",
        "## Üç tekrar arasındaki değişkenlik\n", degiskenlik_tablosu(df).to_markdown(), "",
        "## Grafikler\n",
        "![Başarı oranları](grafikler/basari_oranlari.png)\n",
        "![Kategori doğruluğu](grafikler/kategori_dogruluk.png)\n",
        "![Yanıt süresi](grafikler/yanit_suresi.png)\n",
        "![Hata sınıfları](grafikler/hata_siniflari.png)\n",
    ]
    (CIKTI / "rapor.md").write_text("\n".join(bolumler), encoding="utf-8")
    grafikler(df, ozet)
    print("\n".join(bolumler[:12]))


if __name__ == "__main__":
    main()

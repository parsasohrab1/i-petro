"""Build the static, dashboard-readable view of the product TRL evidence backlog."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
src = json.loads((ROOT / "data/product_trl5_backlog.json").read_text(encoding="utf-8"))
seed = json.loads((ROOT / "platform/products_seed.json").read_text(encoding="utf-8"))
names = {p["id"]: p["name"] for p in seed.get("products", [])}
out = {
    "criterion": "TRL 5 فقط پس از آزمون در محیط مرتبط، داده‌ی قابل ردیابی، split بدون نشت، مقایسه با خط مبنا، گزارش تکرارپذیر و تأیید متخصص اعلام می‌شود. داده‌ی عمومی واقعی به‌تنهایی اثبات TRL 5 نیست.",
    "partners_note": "داده‌های محرمانه‌ی کارفرما، سلامت و ژنومیک فقط با مجوز و مسیر دسترسی قانونی وارد می‌شوند. داده‌های محلی در research-data/ هستند و به Git عمومی ارسال نمی‌شوند.",
    "products": {}
}
status_map = {
    "to_download": "not_downloaded",
    "to_select": "not_downloaded",
    "access_required": "unverified",
    "access_review": "unverified",
    "application_required": "unverified",
    "credentialed_access": "unverified",
    "paper_data_review": "unverified",
    "existing_surrogate": "unverified",
    "available_synthetic": "excluded",
    "benchmark_only": "unverified",
    "reference": "unverified",
    "integrated": "integrated",
    "downloaded": "downloaded",
    "1119_of_1119_real_instances_verified_and_evaluated": "integrated",
    "downloaded_verified_evaluated_locally": "integrated",
    "feature_table_integrated_raw_signals_not_downloaded": "integrated",
    "failed": "failed",
    "metadata_only_download_blocked": "failed",
    "downloaded_trained_tested": "integrated",
}
fit_map = {"simulation_benchmark": "indirect", "integration_only": "indirect", "benchmark": "indirect"}
for p in src["products"] + src.get("portfolio_extensions", []):
    sources = []
    for d in p.get("datasets", []):
        sources.append({
            "name": d["name"], "url": d.get("url", ""), "real": bool(d.get("real", False)),
            "fit": fit_map.get(d.get("fit"), d.get("fit", "indirect")),
            "license": d.get("license", "بررسی مجوز لازم است"),
            "status": status_map.get(d.get("status"), "unverified"),
            "note": d.get("note", "")
        })
    result = {}
    if p["id"] == "gas_turbine":
        result = {
            "date": "2026-12-27",
            "metric": "UCI 551، split زمانی 2011–2013 train و 2014–2015 test (14,542 ردیف): TEY HistGradientBoosting R²=0.9866, MAE=1.346, RMSE=1.733؛ CO ExtraTrees کوچک‌شده R²=0.6036, MAE=0.797, RMSE=1.378؛ NOX ExtraTrees کوچک‌شده R²=-0.3014, MAE=10.800, RMSE=12.066. UCI 994 میکروتوربین: R²=0.7864, MAE=215.96, RMSE=373.73.",
            "trl_claim": 4,
            "why_not": "مدل TEY امیدوارکننده است؛ NOX در holdout زمانی ضعیف است؛ داده‌ی run-to-failure و پایلوت مشتری برای TRL 5 وجود ندارد."
        }
    elif p["id"] == "cbm_dash":
        result = {
            "date": "2026-12-27",
            "metric": "UTK-ASL System1 واقعی، 21,099 ردیف قابل استفاده، 6 وضعیت؛ تقسیم زمانی 70/30 در هر وضعیت (6,407 آزمون): ExtraTrees accuracy=0.9671 و macro-F1=0.9710؛ HistGradientBoosting accuracy=0.9674 و macro-F1=0.9694؛ baseline پرتکرار accuracy=0.2858 و macro-F1=0.0741.",
            "trl_claim": 4,
            "why_not": "داده مربوط به یک موتور تست‌بنچ و مدت‌های کوتاه است؛ تعمیم بین دارایی‌ها، RUL و پایلوت مشتری اثبات نشده‌اند."
        }
    elif p["id"] in ("lnp", "ipind"):
        result = {
            "date": "2026-12-26",
            "metric": "LANTERN AGILE (1,100 formulations): Morgan radius-2/2048-bit, scaffold split (957 train/143 test; 356 train scaffolds/89 test scaffolds; 0 shared): ExtraTrees R²=-0.1099, RMSE=3.4571, MAE=2.9451, Pearson r=0.4228. CisTrans 200/200 exact structures overlap AGILE; not an external test.",
            "trl_claim": 4,
            "why_not": "Baseline does not generalise adequately to held-out scaffolds; upstream PyTorch inference environment is incompatible with this Windows NumPy installation; independent wet-lab data are still required."
        }
    elif p["id"] == "iems":
        result = {
            "date": "2026-12-27",
            "metric": "UCI Combined Cycle Power Plant (9,568 real observations), 80/20 random holdout (no timestamp): HistGradientBoosting R²=0.9656, RMSE=3.1587, MAE=2.2967; ExtraTrees R²=0.9632, RMSE=3.2669, MAE=2.3522.",
            "trl_claim": 4,
            "why_not": "داده مربوط به نیروگاه سیکل ترکیبی است، نه تراز انرژی پالایشگاه/پتروشیمی؛ داده‌ی زمان‌دار و اندازه‌گیری صرفه‌جویی در سایت مشتری لازم است."
        }
    if p.get("benchmark_result"):
        result = p["benchmark_result"]
    out["products"][p["id"]] = {
        "name": names.get(p["id"], p.get("name", p["id"])), "need": p.get("gate", ""),
        "declared_trl": p.get("declared_trl"),
        "verified_trl": p.get("verified_trl", "Not independently verified"),
        "blocker": p.get("gate", ""),
        "sources": sources,
        "result": result,
        **p.get("dashboard_evidence", {})
    }
( ROOT / "data/product_trl5_dashboard.json" ).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("products:", len(out["products"]), "sources:", sum(len(x["sources"]) for x in out["products"].values()))

from datetime import datetime, timezone
from typing import Optional
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

app = FastAPI(title="PetroMind 360", version="0.1.0", description="Demonstration MVP — synthetic data only")

MODULES = [
 {"id":"water","name":"PetroWater AI","group":"آب، انرژی و محیط زیست","status":"دموی شبیه‌سازی","summary":"پایش شاخص‌های آب و پساب، پیش‌بینی بار آلودگی و پیشنهاد بهینه‌سازی مصرف مواد و انرژی","kpis":[("دبی پساب","420 m³/h"),("COD ورودی","680 mg/L"),("بازیافت آب","71%")]},
 {"id":"quality","name":"PetroQuality AI","group":"دانش فنی و توسعه محصول","status":"دموی شبیه‌سازی","summary":"پیش‌بینی کیفیت محصول، تشخیص انحراف گرید و ردیابی علل تغییر مشخصات","kpis":[("انطباق گرید","96.4%"),("نمونه‌های نیازمند بررسی","7"),("پیش‌بینی MFI","8.2 g/10min")]},
 {"id":"secure","name":"PetroSecure AI","group":"امنیت و ابزار دقیق","status":"طرح معماری","summary":"پایش دارایی‌ها و رخدادهای شبکه OT، مدیریت دسترسی و یکپارچگی با سامانه نظارت تصویری","kpis":[("دارایی OT نمونه","184"),("هشدارهای بررسی‌نشده","3"),("وضعیت اتصال","آفلاین دمو")]},
 {"id":"twin","name":"PetroTwin","group":"هوشمندسازی و تحول فرآیند","status":"دموی شبیه‌سازی","summary":"مدل مجازی واحد، تحلیل what-if، شناسایی محدودیت ظرفیت و مقایسه سناریوها","kpis":[("واحدهای مدل‌شده","3 نمونه"),("سناریوهای اجراشده","12"),("کالیبراسیون سایت","در انتظار داده")]},
 {"id":"optimize","name":"PetroOptimize","group":"بهبود و تحول فرآیند","status":"دموی شبیه‌سازی","summary":"بهینه‌سازی چندهدفه نرخ تولید، انرژی و کیفیت با رعایت قیود تعریف‌شده","kpis":[("مصرف انرژی ویژه","0.94 شاخص پایه"),("ظرفیت پیشنهادی","+2.5% نمونه"),("حالت اجرا","فقط توصیه")]},
 {"id":"monitor","name":"PetroMonitor","group":"تجهیزات ثابت و دوار","status":"دموی شبیه‌سازی","summary":"پایش روند پارامترها، تشخیص ناهنجاری و اولویت‌بندی بازرسی و تعمیرات","kpis":[("تجهیزات نمونه","42"),("هشدار وضعیت","2"),("RUL","نیازمند داده تاریخی")]},
 {"id":"plan","name":"PetroPlan","group":"برنامه‌ریزی تولید و خوراک","status":"طرح MVP","summary":"برنامه‌ریزی چندمحصولی با لحاظ خوراک، ظرفیت، موجودی، محدودیت تعمیرات و حاشیه سود","kpis":[("گریدهای برنامه‌ریزی","5"),("افق برنامه","30 روز"),("قیود تأییدشده","0 سایت")]},
 {"id":"market","name":"PetroMarket","group":"توسعه بازار و صادرات","status":"طرح MVP","summary":"تحلیل تقاضا، قیمت مرجع، رقبا، هزینه حمل و جذابیت بازارهای هدف صادراتی","kpis":[("بازارهای نمونه","6"),("منابع داده متصل","0"),("اعتبار قیمت","نمایشی")]},
 {"id":"decision","name":"PetroDecision","group":"مدیریت هلدینگ و شرکت‌ها","status":"دموی شبیه‌سازی","summary":"تجمیع KPIها و سناریوهای عملیاتی و تجاری برای تصمیم‌گیری در سطح سایت و هلدینگ","kpis":[("KPIهای نمونه","18"),("سناریوهای مقایسه","4"),("ارزش اقتصادی","نیازمند داده مالی")]}
]

class Scenario(BaseModel):
 feed_cost: float = Field(100, ge=0, le=10000, description="Normalized feed cost index")
 energy_cost: float = Field(100, ge=0, le=10000)
 demand_index: float = Field(100, ge=0, le=500)
 production_rate: float = Field(100, ge=0, le=150)

@app.get("/api/health")
def health():
 return {"status":"ok","product":"PetroMind 360","version":"0.1.0","data_mode":"synthetic_demo","timestamp":datetime.now(timezone.utc).isoformat()}

@app.get("/api/modules")
def modules():
 return {"count":len(MODULES),"modules":MODULES}

@app.get("/api/overview")
def overview():
 return {"scope":"Holding + subsidiaries","mode":"read_only_advisory","data_quality":"synthetic_demo","kpis":[
  {"name":"شاخص تولید","value":"98.2","unit":"شاخص پایه=100","trend":"پایدار"},
  {"name":"شدت مصرف انرژی","value":"0.94","unit":"نسبت به خط مبنا","trend":"نمایشی"},
  {"name":"انطباق کیفیت","value":"96.4","unit":"درصد","trend":"نمایشی"},
  {"name":"بازیافت آب","value":"71","unit":"درصد","trend":"نمایشی"},
  {"name":"هشدارهای فعال","value":"5","unit":"رخداد","trend":"نیازمند بررسی"}
 ]}

@app.post("/api/scenario")
def scenario(s: Scenario):
 # Transparent illustrative index model; not a plant-grade optimizer or financial forecast.
 demand_factor = min(s.demand_index / 100, 1.25)
 production = min(s.production_rate, 100 * demand_factor)
 cost_index = 0.55*s.feed_cost + 0.30*s.energy_cost + 0.15*100
 margin_proxy = (100* demand_factor) - cost_index + (production-100)*0.2
 return {"scenario_type":"illustrative_index_only","inputs":s.model_dump(),
  "results":{"production_index":round(production,2),"cost_index":round(cost_index,2),"margin_proxy_index":round(margin_proxy,2)},
  "note":"خروجی صرفاً محاسبه نمایشی با شاخص‌های فرضی است؛ پیش‌بینی مالی یا setpoint عملیاتی نیست."}

@app.get("/", response_class=HTMLResponse)
def dashboard():
 cards = "".join(f"""
 <article class="card"><div class="top"><span class="pill">{m['group']}</span><span class="status">{m['status']}</span></div>
 <h2>{m['name']}</h2><p>{m['summary']}</p><div class="metrics">{''.join(f'<div><small>{k}</small><b>{v}</b></div>' for k,v in m['kpis'])}</div>
 </article>""" for m in MODULES)
 return HTMLResponse(f"""<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
 <title>PetroMind 360 | پتروپالاتوس</title><style>
 *{{box-sizing:border-box}}body{{margin:0;background:#f3f6fa;color:#17253b;font-family:Tahoma,Arial,sans-serif}}header{{background:linear-gradient(120deg,#102b46,#176b70);color:white;padding:28px 5vw}}header h1{{font-size:30px;margin:0 0 8px}}header p{{max-width:900px;line-height:2;color:#d9e8ef}}.wrap{{max-width:1400px;margin:24px auto;padding:0 22px}}.notice{{background:#fff4d8;border:1px solid #e8c66c;padding:13px 16px;border-radius:12px;line-height:1.9;margin-bottom:20px}}.summary{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin-bottom:22px}}.tile,.card{{background:white;border:1px solid #e1e8ef;border-radius:14px;padding:17px;box-shadow:0 3px 12px #16324b0a}}.tile small,.metrics small{{display:block;color:#6b7b8e;margin-bottom:7px}}.tile b{{font-size:23px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:14px}}.top{{display:flex;justify-content:space-between;gap:8px;align-items:center;flex-wrap:wrap}}.pill,.status{{font-size:11px;padding:5px 8px;border-radius:30px;background:#e8f1f5;color:#27536a}}.status{{background:#fff0d6;color:#80520a}}h2{{font-size:19px;margin:14px 0 8px}}.card p{{line-height:1.9;color:#526174;min-height:54px;font-size:13px}}.metrics{{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;border-top:1px solid #edf1f5;padding-top:12px}}.metrics b{{font-size:13px}}.scenario{{margin-top:24px}}label{{display:block;margin:10px 0 5px}}input{{width:100%;padding:10px;border:1px solid #ccd6e0;border-radius:8px}}button{{margin-top:14px;background:#176b70;color:white;border:0;border-radius:8px;padding:11px 20px;cursor:pointer}}pre{{white-space:pre-wrap;background:#102b46;color:#dcebf4;padding:14px;border-radius:10px;direction:ltr;text-align:left}}footer{{padding:25px;text-align:center;color:#718096;font-size:12px}}@media(max-width:600px){{header h1{{font-size:23px}}.metrics{{grid-template-columns:1fr}}}}</style></head><body>
 <header><h1>PetroMind 360</h1><b>پلتفرم یکپارچه هوشمندسازی و بهینه‌سازی عملیات پتروشیمی</b><p>پتروپالاتوس | نمای مدیریتی هلدینگ و شرکت‌های تابعه | پایش، پیش‌بینی، دوقلوی دیجیتال و تصمیم‌سازی</p></header>
 <main class="wrap"><div class="notice"><b>نسخه نمایشی MVP:</b> داده‌ها و محاسبات این محیط مصنوعی‌اند. اتصال به سامانه‌های واقعی کارخانه انجام نشده و هیچ فرمانی به PLC/DCS ارسال نمی‌شود. خروجی‌ها صرفاً برای نمایش قابلیت و جریان کار هستند.</div>
 <section class="summary"><div class="tile"><small>دامنه استقرار</small><b>هلدینگ + سایت</b></div><div class="tile"><small>زیرسامانه‌ها</small><b>۹ ماژول</b></div><div class="tile"><small>حالت عملکرد</small><b>Read-only</b></div><div class="tile"><small>نسخه</small><b>0.1.0 Demo</b></div></section>
 <h2>نمای کلی سبد هوشمندسازی</h2><section class="grid">{cards}</section>
 <section class="tile scenario"><h2>آزمایش سناریوی اقتصادی ـ عملیاتی</h2><p>شاخص‌ها را تغییر دهید تا خروجی محاسبه نمایشی را ببینید. مقادیر، قیمت واقعی یا پیش‌بینی بازار نیستند.</p>
 <label>شاخص هزینه خوراک</label><input id="feed" type="number" value="100"><label>شاخص هزینه انرژی</label><input id="energy" type="number" value="100"><label>شاخص تقاضا</label><input id="demand" type="number" value="100"><label>شاخص نرخ تولید</label><input id="rate" type="number" value="100"><button onclick="runScenario()">محاسبه سناریو</button><pre id="result">برای اجرای سناریو دکمه را انتخاب کنید.</pre></section></main>
 <footer>PetroMind 360 | پتروپالاتوس | Demonstration environment — synthetic data only</footer>
 <script>async function runScenario(){{const body={{feed_cost:+document.getElementById('feed').value,energy_cost:+document.getElementById('energy').value,demand_index:+document.getElementById('demand').value,production_rate:+document.getElementById('rate').value}};const r=await fetch('/api/scenario',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify(body)}});document.getElementById('result').textContent=JSON.stringify(await r.json(),null,2)}}</script></body></html>""")

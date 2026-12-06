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

@app.get("/legacy", response_class=HTMLResponse)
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


# --- Specialist module APIs: synthetic demonstration data, advisory only ---
from fastapi.responses import HTMLResponse as _HTMLResponse

@app.get("/api/water/summary")
def water_summary():
    return {"mode":"synthetic_demo","balance":{"intake_m3_h":520,"process_use_m3_h":310,"recycle_m3_h":365,"effluent_m3_h":155},
    "quality":{"cod_in_mg_l":680,"cod_out_mg_l":72,"tss_out_mg_l":24,"ph":7.3},
    "alerts":[{"severity":"medium","tag":"WW-COD-OUT","message":"روند افزایشی COD خروجی در بازه نمایشی"},{"severity":"low","tag":"RECYCLE-RATE","message":"فرصت بررسی افزایش بازچرخانی"}],
    "note":"اعداد نمونه‌اند؛ مبنای تصمیم بهره‌برداری یا گزارش انطباق محیط‌زیستی نیستند."}

class ProductionPlanInput(BaseModel):
    feed_available: float = Field(100, ge=0, le=1000)
    demand_a: float = Field(60, ge=0, le=1000)
    demand_b: float = Field(40, ge=0, le=1000)
    capacity_a: float = Field(70, ge=0, le=1000)
    capacity_b: float = Field(60, ge=0, le=1000)
    maintenance_loss: float = Field(5, ge=0, le=1000)

@app.post("/api/plan/recommendation")
def plan_recommendation(p: ProductionPlanInput):
    available=max(0,p.feed_available-p.maintenance_loss)
    feasible=min(available,p.capacity_a+p.capacity_b,p.demand_a+p.demand_b)
    demand_total=p.demand_a+p.demand_b
    if demand_total <= 0:
        a=b=0.0
    else:
        a=min(p.capacity_a, feasible*p.demand_a/demand_total)
        b=min(p.capacity_b, max(0,feasible-a))
        rem=max(0,feasible-a-b)
        a+=min(rem,max(0,p.capacity_a-a))
        b+=min(max(0,feasible-a-b),max(0,p.capacity_b-b))
    return {"mode":"illustrative_rule_based_plan","recommended":{"product_a":round(a,2),"product_b":round(b,2),"total":round(a+b,2)},
    "constraints":{"available_feed_after_maintenance":round(available,2),"total_capacity":round(p.capacity_a+p.capacity_b,2),"total_demand":round(demand_total,2)},
    "checks":{"feed_constraint_ok":a+b<=available+1e-6,"capacity_a_ok":a<=p.capacity_a+1e-6,"capacity_b_ok":b<=p.capacity_b+1e-6},
    "note":"تخصیص ساده نمایشی است؛ برنامه تولید قابل اجرا نیست و قیود واقعی فرایندی، کیفیت، تغییر گرید، لجستیک و قراردادها را پوشش نمی‌دهد."}

@app.get("/api/security/events")
def security_events():
    return {"mode":"synthetic_demo","connection":"isolated_no_live_ot_connection","events":[
    {"id":"OT-2401","severity":"high","asset":"ENG-WS-02","event":"تلاش ورود ناموفق متوالی","action":"ارجاع برای بررسی اپراتور امنیت"},
    {"id":"OT-2402","severity":"medium","asset":"HIST-GW-01","event":"تغییر غیرمنتظره در الگوی تبادل داده","action":"اعتبارسنجی لاگ و مسیر ارتباط"},
    {"id":"OT-2403","severity":"low","asset":"ZONE-ACCESS-04","event":"درخواست دسترسی خارج از الگوی معمول","action":"بازبینی مجوز و تأیید مسئول سایت"}],
    "note":"رخدادها ساختگی‌اند؛ این API سامانه IDS/SIEM یا کنترل تردد واقعی نیست."}

@app.get("/executive", response_class=HTMLResponse)
def executive_dashboard():
    return _HTMLResponse("""<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>PetroMind 360 | Executive</title>
<style>
:root{--navy:#102a43;--teal:#087e83;--bg:#f2f5f8;--line:#e1e8ef;--muted:#64748b}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:#182b40;font-family:Tahoma,Arial,sans-serif}header{background:linear-gradient(115deg,#102a43,#087e83);color:#fff;padding:24px 4vw}header h1{margin:0 0 8px;font-size:27px}header p{margin:0;color:#d9edf0;line-height:1.9}.wrap{max-width:1500px;margin:22px auto;padding:0 20px}.bar{display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap;margin-bottom:16px}.tabs{display:flex;gap:8px;flex-wrap:wrap}.tabs button,.action{border:1px solid #cbd5df;background:white;color:#25445a;padding:9px 14px;border-radius:9px;cursor:pointer}.tabs button.active,.action{background:var(--teal);color:white;border-color:var(--teal)}.select{padding:10px;border:1px solid #cbd5df;border-radius:9px;background:#fff}.notice{background:#fff5db;border:1px solid #e8cf88;padding:12px 15px;border-radius:11px;line-height:1.8;margin-bottom:16px}.kpis{display:grid;grid-template-columns:repeat(5,minmax(130px,1fr));gap:11px}.panel,.kpi,.module{background:white;border:1px solid var(--line);border-radius:13px;padding:15px;box-shadow:0 2px 9px #102a4308}.kpi small,.muted{color:var(--muted);font-size:12px}.kpi strong{display:block;font-size:25px;margin:8px 0}.trend{font-size:12px;color:#087e83}.layout{display:grid;grid-template-columns:1.35fr 1fr;gap:14px;margin-top:14px}.panel h2{font-size:17px;margin:0 0 13px}.chart{height:170px;display:flex;align-items:end;gap:12px;padding:15px 8px 0;border-bottom:1px solid var(--line)}.barcol{flex:1;text-align:center;font-size:11px;color:var(--muted)}.barcol i{display:block;background:linear-gradient(0deg,#087e83,#5eb8b3);border-radius:6px 6px 0 0;margin:0 auto 8px;width:65%;min-height:8px}.modules{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:11px;margin-top:14px}.module h3{margin:0 0 7px;font-size:15px}.module p{font-size:12px;line-height:1.8;color:var(--muted);min-height:42px}.pill{display:inline-block;background:#e8f4f4;color:#17656a;border-radius:20px;padding:4px 8px;font-size:10px}.module small{color:var(--muted)}table{width:100%;border-collapse:collapse;font-size:12px}td,th{text-align:right;padding:10px 7px;border-bottom:1px solid var(--line)}th{color:var(--muted)}.alert-high{color:#b42318;font-weight:bold}.alert-medium{color:#a15c00}.subgrid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:14px}.result{white-space:pre-wrap;direction:ltr;text-align:left;background:#102a43;color:#e5f3f4;padding:12px;border-radius:9px;font-size:12px;overflow:auto}label{display:block;font-size:12px;margin:9px 0 4px}input{width:100%;padding:9px;border:1px solid #ccd6e0;border-radius:8px}footer{text-align:center;padding:25px;color:var(--muted);font-size:11px}@media(max-width:900px){.kpis{grid-template-columns:repeat(2,1fr)}.layout,.subgrid{grid-template-columns:1fr}.modules{grid-template-columns:repeat(2,1fr)}}@media(max-width:560px){.modules{grid-template-columns:1fr}.kpi strong{font-size:20px}}
</style></head><body>
<header><h1>PetroMind 360</h1><b>مرکز فرماندهی هوشمند هلدینگ و مجتمع‌های پتروشیمی</b><p>پتروپالاتوس | نمای مدیریتی، پایش عملیاتی، تحلیل سناریو و تصمیم‌سازی یکپارچه</p></header>
<main class="wrap"><div class="bar"><div class="tabs"><button class="active" onclick="setScope('holding',this)">نمای هلدینگ</button><button onclick="setScope('site-a',this)">مجتمع الف</button><button onclick="setScope('site-b',this)">مجتمع ب</button></div><select class="select" id="period" onchange="refreshScope()"><option value="day">۲۴ ساعت اخیر (نمونه)</option><option value="week">۷ روز اخیر (نمونه)</option><option value="month">۳۰ روز اخیر (نمونه)</option></select></div>
<div class="notice"><b>محدودیت نسخه نمایشی:</b> تمام اعداد، روندها، هشدارها و رخدادها داده مصنوعی هستند. هیچ اتصال زنده به DCS/PLC/Historian یا سامانه امنیتی برقرار نیست. خروجی‌ها Read-only و Advisory هستند. فرمان کنترلی صادر نمی‌شود.</div>
<section class="kpis" id="kpis"></section>
<div class="layout"><section class="panel"><h2>روند شاخص تولید و انرژی</h2><div class="chart" id="chart"></div><p class="muted">شاخص نرمال‌شده نمایشی؛ خط مبنا = ۱۰۰</p></section><section class="panel"><h2>هشدارهای نیازمند بررسی</h2><table><thead><tr><th>شدت</th><th>حوزه</th><th>شرح</th></tr></thead><tbody id="alerts"></tbody></table></section></div>
<h2 style="font-size:18px;margin:22px 0 10px">سبد ۹ زیرسامانه PetroMind 360</h2><section class="modules" id="modules"></section>
<div class="subgrid"><section class="panel"><h2>PetroWater AI | تراز آب و کیفیت پساب</h2><div id="water"></div><button class="action" onclick="loadWater()">به‌روزرسانی داده نمایشی</button></section>
<section class="panel"><h2>PetroPlan | پیشنهاد تخصیص تولید</h2><div style="display:grid;grid-template-columns:1fr 1fr;gap:8px"><div><label>خوراک در دسترس</label><input id="feed" type="number" value="100"></div><div><label>افت تعمیرات</label><input id="loss" type="number" value="5"></div><div><label>تقاضای محصول A</label><input id="da" type="number" value="60"></div><div><label>تقاضای محصول B</label><input id="db" type="number" value="40"></div><div><label>ظرفیت محصول A</label><input id="ca" type="number" value="70"></div><div><label>ظرفیت محصول B</label><input id="cb" type="number" value="60"></div></div><button class="action" onclick="runPlan()">محاسبه تخصیص نمایشی</button><pre class="result" id="planresult">در انتظار اجرای سناریو</pre></section></div>
<div class="subgrid"><section class="panel"><h2>PetroSecure AI | رخدادهای امنیتی نمونه</h2><table><thead><tr><th>شناسه</th><th>شدت</th><th>دارایی</th><th>رخداد</th></tr></thead><tbody id="security"></tbody></table><p class="muted">صرفاً نمونه نمایشی؛ فاقد اتصال به SOC/IDS/سیستم کنترل تردد.</p></section><section class="panel"><h2>جریان تصمیم‌سازی</h2><ol style="font-size:13px;line-height:2.1"><li>دریافت داده از منابع مجاز و ثبت منشأ/زمان/واحد</li><li>کنترل کیفیت داده و تطبیق ترازها (DVR)</li><li>تحلیل روند، پیش‌بینی و تشخیص انحراف</li><li>ساخت سناریو با قیود فنی و اقتصادی</li><li>ارائه توصیه به مسئول مجاز و ثبت تأیید انسانی</li></ol></section></div></main><footer>PetroMind 360 | PetroPalatos | Executive demonstration — synthetic data only</footer>
<script>
let scope='holding';const sets={holding:[98.2,.94,96.4,71,5],'site-a':[97.1,.97,95.8,68,3],'site-b':[99,.91,97.2,74,2]};const names=['شاخص تولید','شدت مصرف انرژی','انطباق کیفیت','بازیافت آب','هشدار فعال'];
function setScope(s,b){scope=s;document.querySelectorAll('.tabs button').forEach(x=>x.classList.remove('active'));b.classList.add('active');refreshScope()}
function refreshScope(){let v=sets[scope];document.getElementById('kpis').innerHTML=names.map((n,i)=>'<div class="kpi"><small>'+n+'</small><strong>'+v[i]+(i===2||i===3?'%':'')+'</strong><span class="trend">'+(i===4?'نیازمند بررسی':'روند نمونه')+'</span></div>').join('');let hs=[61,72,68,82,76,88,84];document.getElementById('chart').innerHTML=hs.map((h,i)=>'<div class="barcol"><i style="height:'+h+'%"></i>'+['۱','۲','۳','۴','۵','۶','۷'][i]+'</div>').join('');let al=[['زیاد','امنیت OT','تلاش ورود ناموفق متوالی'],['متوسط','آب و پساب','افزایش روندی COD خروجی'],['متوسط','تجهیزات','افزایش ارتعاش تجهیز نمونه'],['کم','برنامه تولید','نیاز به بازبینی محدودیت خوراک']];document.getElementById('alerts').innerHTML=al.map(a=>'<tr><td class="'+(a[0]==='زیاد'?'alert-high':'alert-medium')+'">'+a[0]+'</td><td>'+a[1]+'</td><td>'+a[2]+'</td></tr>').join('')}
let mods=[['PetroWater AI','مدیریت آب، پساب، پسماند و بازچرخانی','پایش تراز آب و کیفیت خروجی'],['PetroQuality AI','پیش‌بینی کیفیت و انحراف گرید','تحلیل مشخصات و هشدار کیفیت'],['PetroSecure AI','امنیت OT/ICS و مدیریت دسترسی','رخداد، دارایی و کنترل دسترسی'],['PetroTwin','دوقلوی دیجیتال فرآیند و تجهیزات','تحلیل what-if و محدودیت ظرفیت'],['PetroOptimize','بهینه‌سازی چندهدفه تولید و انرژی','توصیه عملیاتی با قیود ایمن'],['PetroMonitor','پایش برخط و نگهداری پیش‌بینانه','ناهنجاری و اولویت بازرسی'],['PetroPlan','برنامه‌ریزی خوراک و تولید','ظرفیت، تقاضا و تعمیرات'],['PetroMarket','بازار، تقاضا و صادرات','قیمت مرجع و جذابیت بازار'],['PetroDecision','داشبورد KPI هلدینگ','سناریو و تصمیم‌سازی مدیریتی']];
document.getElementById('modules').innerHTML=mods.map(m=>'<article class="module"><span class="pill">زیرسامانه</span><h3>'+m[0]+'</h3><p>'+m[1]+'</p><small>'+m[2]+'</small></article>').join('');
async function loadWater(){let r=await fetch('/api/water/summary');let d=await r.json();document.getElementById('water').innerHTML='<p>ورودی: <b>'+d.balance.intake_m3_h+' m³/h</b> | بازچرخانی: <b>'+d.balance.recycle_m3_h+' m³/h</b></p><p>COD خروجی: <b>'+d.quality.cod_out_mg_l+' mg/L</b> | TSS: <b>'+d.quality.tss_out_mg_l+' mg/L</b> | pH: <b>'+d.quality.ph+'</b></p><p class="muted">'+d.note+'</p>'}
async function runPlan(){let body={feed_available:+document.getElementById('feed').value,demand_a:+document.getElementById('da').value,demand_b:+document.getElementById('db').value,capacity_a:+document.getElementById('ca').value,capacity_b:+document.getElementById('cb').value,maintenance_loss:+document.getElementById('loss').value};let r=await fetch('/api/plan/recommendation',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});document.getElementById('planresult').textContent=JSON.stringify(await r.json(),null,2)}
async function loadSecurity(){let r=await fetch('/api/security/events');let d=await r.json();document.getElementById('security').innerHTML=d.events.map(e=>'<tr><td>'+e.id+'</td><td class="'+(e.severity==='high'?'alert-high':'alert-medium')+'">'+e.severity+'</td><td>'+e.asset+'</td><td>'+e.event+'</td></tr>').join('')}
refreshScope();loadWater();loadSecurity();
</script></body></html>""")


@app.get("/", response_class=HTMLResponse)
def root_dashboard():
    """Serve the enhanced executive view as the default landing page."""
    return executive_dashboard()

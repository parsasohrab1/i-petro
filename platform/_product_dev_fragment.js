/* Product Development pipeline — injected into platform/index.html (and mirrored in ipetro-live). */
const PROD_DEV_STAGES = {select:"انتخاب محصول",tech:"بلوغ و تکنولوژی روز",desirability:"مطلوبیت کارفرما",optimize:"بهینه‌سازی و پایلوت‌یاران",pilot:"پایلوت / دریافت داده",sales:"مذاکره فروش",funding:"جذب سرمایه"};
const PROD_DEV_STAGE_KEYS = Object.keys(PROD_DEV_STAGES);
const PD_EMAIL_ST = {none:"پیش‌نویس نشده",draft:"پیش‌نویس آماده",sent:"ارسال شد (دستی)",replied:"پاسخ دریافت شد"};
const PD_COOP_ST = {identified:"شناسایی شد",contacted:"تماس گرفته شد",pilot_interest:"علاقه به پایلوت",expert_ok:"تأیید کارشناسی",active:"همکاری فعال",paused:"متوقف"};
const PD_DECK_ST = {none:"شروع نشده",draft:"پیش‌نویس پیچ‌دک",sent:"ارسال شد",meeting:"جلسه/ارائه"};
const PD_PILOT_ST = {none:"شروع نشده",planned:"برنامه‌ریزی",running:"در حال اجرا",data:"داده دریافت شد",done:"پایان‌یافته"};
const PD_SALES_ST = {none:"شروع نشده",talks:"مذاکره",proposal:"پیشنهاد",contract:"قرارداد"};
const PD_PRI = PRIORITY;
const emptyProdDev = pid => ({product_id:pid,stage:"select",progress:Object.fromEntries(PROD_DEV_STAGE_KEYS.map(k=>[k,0])),paper:{ref:"",doi:"",url:"",title:"",status:"none"},trl_checklist:[{id:"trl3",label:"اجزای پژوهشی / آزمایشگاهی اثبات شده (TRL 3)",done:false},{id:"trl4",label:"اعتبارسنجی جزء در محیط آزمایشگاهی (TRL 4)",done:false},{id:"trl5",label:"اعتبارسنجی در محیط مرتبط / سایه‌ای (TRL 5)",done:false},{id:"trl6",label:"نمایش در محیط مرتبط پس از پایلوت (TRL 6)",done:false},{id:"tech_update",label:"بررسی به‌روزرسانی فناوری و پشته‌ی نرم‌افزار نسبت به رقبا",done:false},{id:"data_real",label:"جایگزینی داده‌ی مصنوعی با داده‌ی واقعی عمومی یا توافق‌شده",done:false}],client_feedback:[],partners:[],email_templates:{fa:"",en:""},pilot:{status:"none",site:"",data_received:false,notes:""},sales:{status:"none",notes:"",next:""},vcs:[],customization:[],editors:[],updated:""});
function pdRec(pid){ const d=S.prodDev[pid]; return d?{...emptyProdDev(pid),...d,product_id:pid}:emptyProdDev(pid); }
function pdProduct(pid){ return S.products.find(p=>p.id===pid); }
function pdEditors(pid){
  const eds=new Set((pdProduct(pid)||{}).editors||[]);
  const a=asgOf("basket_"+pid); if(a&&a.doer) eds.add(a.doer);
  const prev=(pdRec(pid).editors||[]); prev.forEach(id=>eds.add(id));
  return [...eds];
}
function canEditProdDev(pid){
  if(!S.me.id) return false;
  if(isAdmin()||S.me.isOwner) return true;
  const p=pdProduct(pid);
  if(p&&canEditProduct(p)) return true;
  if((asgOf("basket_"+pid)||{}).doer===S.me.id) return true;
  return (pdRec(pid).editors||[]).includes(S.me.id);
}
function canViewProdDev(pid){
  if(isAdmin()||S.me.isOwner) return true;
  if(canEditProdDev(pid)) return true;
  return S.tasks.some(t=>t.kind==="product_dev"&&t.product_id===pid&&!t.archived&&(t.assignee===S.me.id||t.created_by===S.me.id));
}
function pdVisibleProducts(){
  return S.products.filter(p=>canViewProdDev(p.id));
}
function pdStagePct(rec){ const i=PROD_DEV_STAGE_KEYS.indexOf(rec.stage||"select"); return Math.round(100*(Math.max(0,i)+((rec.progress||{})[rec.stage||"select"]||0)/100)/PROD_DEV_STAGE_KEYS.length); }
function pdTasks(pid, stage){ return S.tasks.filter(t=>t.kind==="product_dev"&&t.product_id===pid&&(!stage||t.dev_stage===stage)&&!t.archived); }
function pdMyTasks(){ return S.tasks.filter(t=>t.kind==="product_dev"&&!t.archived&&t.assignee===S.me.id).sort((a,b)=>(a.due||"9").localeCompare(b.due||"9")); }
function ensureProdDevFromSeed(){
  const seed=(window.REPO_SNAPSHOT||{}).product_dev||REPO_DATA["/platform/product_dev_seed.json"]||{};
  const pipes=seed.pipelines||{};
  for(const p of S.products){ if(!S.prodDev[p.id]) S.prodDev[p.id]={...emptyProdDev(p.id),...(pipes[p.id]||{}),product_id:p.id,editors:pdEditors(p.id)}; }
  for(const [id,rec] of Object.entries(pipes)){ if(!S.prodDev[id]) S.prodDev[id]={...emptyProdDev(id),...rec,product_id:id,editors:rec.editors||pdEditors(id)}; }
}
async function saveProdDev(pid, patch, msg="پایپ‌لاین ذخیره شد"){
  if(!canEditProdDev(pid)){ toast("برای ویرایش پایپ‌لاین این محصول باید owner اجازه‌ی کار بدهد یا محصول به شما واگذار شده باشد."); return false; }
  const cur=pdRec(pid);
  // only owner/admin may refresh the editors ACL; members keep the frozen list from the stored doc
  const editors=(isAdmin()||S.me.isOwner)?pdEditors(pid):[...(cur.editors&&cur.editors.length?cur.editors:pdEditors(pid))];
  const next={...cur,...patch,product_id:pid,editors,updated:nowIso(),updated_by:S.me.id};
  S.prodDev[pid]=next;
  if(S.db){ const ok=await save(`product_dev/${pid}`, next, msg); render(); return ok; }
  try{ localStorage.setItem("ppt-prod-dev", JSON.stringify(S.prodDev)); }catch(e){}
  toast(msg+" (محلی)"); render(); return true;
}
function pdStepper(rec, editable){
  const keys=PROD_DEV_STAGE_KEYS, cur=keys.indexOf(rec.stage||"select");
  return `<div class="steps" style="margin:8px 0;gap:4px;flex-wrap:wrap">${keys.map((k,i)=>editable
    ?`<button type="button" class="btn sm ${i===cur?"sig":"ghost"}" data-act="pd-stage" data-pid="${esc(rec.product_id)}" data-stage="${esc(k)}" title="${esc(PROD_DEV_STAGES[k])}" style="${i<=cur?"opacity:1":"opacity:.55"}">${faNum(i+1)}. ${esc(PROD_DEV_STAGES[k])}</button>`
    :`<span class="btn sm ghost" style="pointer-events:none;${i<=cur?"opacity:1":"opacity:.55"}">${faNum(i+1)}. ${esc(PROD_DEV_STAGES[k])}</span>`).join("")}</div>
   <div class="row" style="gap:8px;align-items:center"><span class="meta">پیشرفت کلی</span><span style="flex:1;height:8px;background:var(--line);border-radius:4px;overflow:hidden"><i style="display:block;height:100%;width:${pdStagePct(rec)}%;background:var(--brand)"></i></span><span class="mono">${faNum(pdStagePct(rec))}٪</span></div>`;
}
function pdTaskRow(t){
  const late=t.due&&t.due<today()&&!["done","approved"].includes(t.status);
  return `<div class="row" style="gap:8px;align-items:flex-start;padding:6px 0;border-bottom:1px solid var(--line)">
    <span style="flex:1;min-width:160px"><b>${esc(t.title)}</b><br><span class="meta">${esc(PROD_DEV_STAGES[t.dev_stage]||t.dev_stage||"—")} · ${esc(memberName(t.assignee))} · ${esc(TASK_ST[t.status]||t.status)}${t.priority==="high"?' · <span class="p-bad">فوری</span>':""}${t.due?` · <span class="${late?"p-bad":""}">${esc(faDate(t.due))}</span>`:""}</span>
    ${(t.comments||[]).length?`<br><span class="meta">${faNum((t.comments||[]).length)} نظر</span>`:""}</span>
    <button class="btn sm ghost" data-act="pd-task-edit" data-id="${esc(t.id)}">ویرایش</button>
    <button class="btn sm ghost" data-act="pd-task-comment" data-id="${esc(t.id)}">نظر</button>
    ${t.status==="todo"?`<button class="btn sm ghost" data-act="task-st" data-id="${esc(t.id)}" data-st="doing">شروع</button>`:""}
    ${!["done","approved"].includes(t.status)?`<button class="btn sm" data-act="task-st" data-id="${esc(t.id)}" data-st="done">انجام شد</button>`:""}
  </div>`;
}
function pdBoard(){
  ensureProdDevFromSeed();
  const f=S.pdFilter||{};
  const products=pdVisibleProducts().filter(p=>match(p.name,p.client)&&( !f.wave || p.wave===1 || (f.wave==="all")) );
  const list=products.length?products:pdVisibleProducts();
  const cols=PROD_DEV_STAGE_KEYS.map((k,i)=>{
    const items=list.filter(p=>(pdRec(p.id).stage||"select")===k);
    return `<div class="kcol"><h4><span>${esc(PROD_DEV_STAGES[k])}</span><span class="meta">${faNum(items.length)}</span></h4>${items.map(p=>{const r=pdRec(p.id);const open=pdTasks(p.id).filter(t=>!["done","approved"].includes(t.status)).length; const ed=canEditProdDev(p.id);
      return `<div class="kcard" data-act="pd-open" data-pid="${esc(p.id)}" style="cursor:pointer"><b>${esc(p.name)}</b><br><span class="pill ${Number(p.trl)>=5?"p-ok":"p-info"} mono">TRL ${faNum(p.trl??"—")}</span>${p.wave===1?' <span class="pill p-warn">موج ۱</span>':""}<br><span class="meta">${faNum(open)} تسک باز · پیشرفت ${faNum(pdStagePct(r))}٪</span>
      <div class="row" style="margin-top:4px">${ed&&i>0?`<button class="btn sm ghost" data-act="pd-stage" data-pid="${esc(p.id)}" data-stage="${esc(PROD_DEV_STAGE_KEYS[i-1])}" title="مرحله قبل">›</button>`:""}${ed&&i<PROD_DEV_STAGE_KEYS.length-1?`<button class="btn sm ghost" data-act="pd-stage" data-pid="${esc(p.id)}" data-stage="${esc(PROD_DEV_STAGE_KEYS[i+1])}" title="مرحله بعد">‹</button>`:""}<button class="btn sm ghost" data-act="pd-open" data-pid="${esc(p.id)}">جزئیات</button></div></div>`;}).join("")||'<p class="meta">—</p>'}</div>`;
  }).join("");
  return `<p class="note">پایپ‌لاین بلوغ برای هر محصول سبد. مراحل ثابت‌اند؛ وضعیت و پیشرفت در پایگاه داده (و در حالت بدون اتصال، در حافظه‌ی محلی مرورگر) ذخیره می‌شود. ایمیل‌ها فقط به‌صورت پیش‌نویس‌اند و ارسال خودکار یا جمع‌آوری LinkedIn انجام نمی‌شود. ویرایش فقط برای owner، ویراستاران محصول، یا واگذارشده‌ی همان محصول است.</p>`+
  kpis([["محصولات",faNum(list.length)],["موج ۱",faNum(list.filter(p=>p.wave===1).length)],["تسک‌های باز من",faNum(pdMyTasks().filter(t=>!["done","approved"].includes(t.status)).length)],["پایلوت‌یاران",faNum(list.reduce((n,p)=>n+((pdRec(p.id).partners||[]).length),0))]])+
  `<div class="toolbar"><button class="btn sm ${S.pdTab==="board"?"sig":"ghost"}" data-act="pd-tab" data-k="board">تخته‌ی مراحل</button><button class="btn sm ${S.pdTab==="mine"?"sig":"ghost"}" data-act="pd-tab" data-k="mine">تسک‌های من</button><button class="btn sm ghost" data-act="pd-wave">فقط موج ۱ / همه</button><span class="meta">فیلتر موج: ${S.pdFilter&&S.pdFilter.wave===1?"موج ۱":"همه"}</span></div>`+
  (S.pdTab==="mine"?pdMineView():(list.length?`<div class="kanban">${cols}</div>`:'<p class="empty">محصولی برای نمایش ندارید. برای کار روی پایپ‌لاین باید owner اجازه‌ی کار بدهد یا محصول به شما واگذار شود.</p>'));
}
function pdMineView(){
  const f=S.pdFilter||{};
  let list=pdMyTasks();
  if(f.status) list=list.filter(t=>t.status===f.status);
  if(f.stage) list=list.filter(t=>t.dev_stage===f.stage);
  return `<div class="toolbar">
    <select data-act="pd-filter-status"><option value="">همه وضعیت‌ها</option>${Object.entries(TASK_ST).map(([k,l])=>`<option value="${esc(k)}"${f.status===k?" selected":""}>${esc(l)}</option>`).join("")}</select>
    <select data-act="pd-filter-stage"><option value="">همه مراحل</option>${Object.entries(PROD_DEV_STAGES).map(([k,l])=>`<option value="${esc(k)}"${f.stage===k?" selected":""}>${esc(l)}</option>`).join("")}</select>
    <button class="btn" data-act="pd-task-new">تسک جدید</button>
  </div>`+(list.length?list.map(pdTaskRow).join(""):'<p class="empty">تسک محصولی برای شما ثبت نشده است.</p>');
}
function pdDetail(pid){
  ensureProdDevFromSeed();
  if(!canViewProdDev(pid)){ return `<div class="toolbar"><button class="btn ghost" data-act="pd-back">← بازگشت به تخته</button></div><p class="empty">به این پایپ‌لاین دسترسی ندارید.</p>`; }
  const p=pdProduct(pid)||{id:pid,name:pid}, r=pdRec(pid), ed=canEditProdDev(pid);
  const st=r.stage||"select";
  const tasks=pdTasks(pid).filter(t=>{const f=S.pdFilter||{}; if(f.status&&t.status!==f.status) return false; if(f.assignee&&t.assignee!==f.assignee) return false; if(f.stage&&t.dev_stage!==f.stage) return false; return true;});
  const ro = !ed;
  const stageBody = ({
    select: () => `<div class="card"><h3>۱. انتخاب محصول و مقاله‌ی ثبت‌شده</h3>
      <p class="note">فقط محصولاتی که مقاله/سند پژوهشی منتشر یا ثبت‌شده دارند وارد مسیر بلوغ می‌شوند. DOI یا لینک مقاله را ثبت کنید.</p>
      <div class="grid2"><div class="field"><label>مرجع مقاله</label><input id="pdPaperRef" value="${esc(r.paper.ref||"")}"${ro?" disabled":""}></div>
      <div class="field"><label>DOI</label><input id="pdPaperDoi" dir="ltr" value="${esc(r.paper.doi||"")}"${ro?" disabled":""}></div>
      <div class="field"><label>لینک مقاله / ریپو</label><input id="pdPaperUrl" dir="ltr" value="${esc(r.paper.url||"")}"${ro?" disabled":""}></div>
      <div class="field"><label>وضعیت مقاله</label><select id="pdPaperSt"${ro?" disabled":""}>${[["none","بدون مقاله"],["draft","پیش‌نویس"],["submitted","ارسال‌شده"],["registered","ثبت/منتشرشده"]].map(([k,l])=>`<option value="${k}"${(r.paper.status||"none")===k?" selected":""}>${l}</option>`).join("")}</select></div></div>
      ${ed?`<button class="btn sig" data-act="pd-save-paper" data-pid="${esc(pid)}">ذخیره مرجع مقاله</button>`:""}</div>`,
    tech: () => `<div class="card"><h3>۲. بلوغ و تکنولوژی روز</h3>
      <p class="note">چک‌لیست TRL و کارهای به‌روزرسانی فناوری. تیک‌ها پیشرفت همین مرحله را می‌سازند.</p>
      ${(r.trl_checklist||[]).map((c,i)=>`<label class="row" style="gap:8px;padding:4px 0"><input type="checkbox" data-act="pd-trl" data-pid="${esc(pid)}" data-i="${i}"${c.done?" checked":""}${ro?" disabled":""}> ${esc(c.label)}</label>`).join("")}
      <p class="meta">پیشرفت مرحله: ${faNum((r.progress||{}).tech||0)}٪</p></div>`,
    desirability: () => `<div class="card"><h3>۳. مطلوبیت کارفرما – بازخورد داشبورد</h3>
      <div class="toolbar">${ed?`<button class="btn" data-act="pd-fb-new" data-pid="${esc(pid)}">ثبت بازخورد</button>`:""}</div>
      ${(r.client_feedback||[]).length?table(["متن","منبع","تاریخ","ثبت‌کننده"], (r.client_feedback||[]).map(x=>`<tr>${td("متن",esc(x.text),"t")}${td("منبع",esc(x.source||"—"))}${td("تاریخ",esc(faDate((x.at||"").slice(0,10))))}${td("ثبت",esc(memberName(x.by)))}</tr>`)):'<p class="empty">بازخوردی ثبت نشده است.</p>'}</div>`,
    optimize: () => `<div class="card"><h3>۴. بهینه‌سازی و ردیاب پایلوت‌یاران</h3>
      <p class="note">«کارفرما» در این مرحله یعنی افراد و مراکزی که می‌توانند محصول را رایگان به‌صورت پایلوت اجرا کنند و پس از تأیید کارشناسی به TRL 6 کمک کنند. LinkedIn را دستی پر کنید؛ ایمیل فقط پیش‌نویس است.</p>
      <div class="toolbar">${ed?`<button class="btn" data-act="pd-partner-new" data-pid="${esc(pid)}">افزودن کاندید</button>
        <button class="btn ghost" data-act="pd-email-tpl" data-pid="${esc(pid)}" data-lang="fa">پیش‌نویس فارسی</button>
        <button class="btn ghost" data-act="pd-email-tpl" data-pid="${esc(pid)}" data-lang="en">English draft</button>`:""}</div>
      ${(r.partners||[]).length?table(["نام","نقش","سازمان","LinkedIn","مسیر تماس","ایمیل","همکاری",""], (r.partners||[]).map(x=>`<tr>${td("نام",esc(x.name),"t")}${td("نقش",esc(x.role||"—"))}${td("سازمان",esc(x.org||"—"))}${td("LinkedIn",x.linkedin?link(x.linkedin,"پروفایل"):"—")}${td("مسیر",esc(x.contact_route||"—"))}${td("ایمیل",`<span class="pill p-mute">${esc(PD_EMAIL_ST[x.email_status]||x.email_status||"—")}</span>`)}${td("همکاری",esc(PD_COOP_ST[x.coop_status]||x.coop_status||"—"))}${td("",ed?`<button class="btn sm ghost" data-act="pd-partner-edit" data-pid="${esc(pid)}" data-id="${esc(x.id)}">ویرایش</button>`:"")}</tr>`)):'<p class="empty">کاندیدی ثبت نشده است.</p>'}
      </div>`,
    pilot: () => `<div class="card"><h3>۵. پایلوت / دریافت داده در فضای مشتری بالقوه</h3>
      <div class="grid2"><div class="field"><label>وضعیت پایلوت</label><select id="pdPilotSt"${ro?" disabled":""}>${Object.entries(PD_PILOT_ST).map(([k,l])=>`<option value="${k}"${(r.pilot.status||"none")===k?" selected":""}>${l}</option>`).join("")}</select></div>
      <div class="field"><label>محل / مرکز</label><input id="pdPilotSite" value="${esc(r.pilot.site||"")}"${ro?" disabled":""}></div>
      <div class="field"><label>داده دریافت شد؟</label><select id="pdPilotData"${ro?" disabled":""}><option value="no"${r.pilot.data_received?"":" selected"}>خیر</option><option value="yes"${r.pilot.data_received?" selected":""}>بله</option></select></div>
      <div class="field"><label>یادداشت</label><textarea id="pdPilotNotes"${ro?" disabled":""}>${esc(r.pilot.notes||"")}</textarea></div></div>
      ${ed?`<button class="btn sig" data-act="pd-save-pilot" data-pid="${esc(pid)}">ذخیره پایلوت</button>`:""}</div>`,
    sales: () => `<div class="card"><h3>۶. مذاکره فروش</h3>
      <div class="grid2"><div class="field"><label>وضعیت</label><select id="pdSalesSt"${ro?" disabled":""}>${Object.entries(PD_SALES_ST).map(([k,l])=>`<option value="${k}"${(r.sales.status||"none")===k?" selected":""}>${l}</option>`).join("")}</select></div>
      <div class="field"><label>اقدام بعدی</label><input id="pdSalesNext" value="${esc(r.sales.next||"")}"${ro?" disabled":""}></div>
      <div class="field" style="grid-column:1/-1"><label>یادداشت مذاکره</label><textarea id="pdSalesNotes"${ro?" disabled":""}>${esc(r.sales.notes||"")}</textarea></div></div>
      ${ed?`<button class="btn sig" data-act="pd-save-sales" data-pid="${esc(pid)}">ذخیره مذاکره</button>`:""}</div>`,
    funding: () => `<div class="card"><h3>۷. جذب سرمایه (پس از TRL 6 / پایلوت)</h3>
      <p class="note">ردیاب صندوق‌های خطرپذیر ایرانی و وضعیت پیچ‌دک. تماس دستی است.</p>
      <div class="toolbar">${ed?`<button class="btn" data-act="pd-vc-new" data-pid="${esc(pid)}">افزودن صندوق</button>`:""}</div>
      ${(r.vcs||[]).length?table(["صندوق","تمرکز","وب‌سایت","وضعیت پیچ‌دک","یادداشت",""], (r.vcs||[]).map(x=>`<tr>${td("صندوق",esc(x.name),"t")}${td("تمرکز",esc(x.focus||"—"))}${td("وب",x.website?link(x.website,"سایت"):"—")}${td("پیچ‌دک",esc(PD_DECK_ST[x.deck_status]||x.deck_status||"—"))}${td("یادداشت",esc(x.notes||"—"))}${td("",ed?`<button class="btn sm ghost" data-act="pd-vc-edit" data-pid="${esc(pid)}" data-id="${esc(x.id)}">ویرایش</button>`:"")}</tr>`)):'<p class="empty">صندوقی ثبت نشده است.</p>'}</div>`
  }[st]||(()=>""))();

  const custom = `<div class="card" style="margin-top:12px"><h3>حلقه‌ی بازخورد سفارشی‌سازی</h3>
    <p class="note">اگر مشتری برای به‌روزرسانی، بهینه‌سازی یا سفارشی‌سازی محصول یادداشت بدهد، اینجا ثبت و در صورت نیاز به تسک توسعه تبدیل می‌شود.</p>
    <div class="toolbar">${ed?`<button class="btn" data-act="pd-custom-new" data-pid="${esc(pid)}">ثبت یادداشت مشتری</button>`:""}</div>
    ${(r.customization||[]).length?table(["یادداشت","نوع","وضعیت","تسک",""], (r.customization||[]).map(x=>`<tr>${td("یادداشت",esc(x.note),"t")}${td("نوع",esc({update:"به‌روزرسانی",optimize:"بهینه‌سازی",customize:"سفارشی‌سازی"}[x.type]||x.type))}${td("وضعیت",esc({open:"باز",tasked:"تبدیل به تسک",done:"انجام"}[x.status]||x.status))}${td("تسک",x.task_id?`<span class="mono">${esc(x.task_id)}</span>`:"—")}${td("",ed&&x.status==="open"?`<button class="btn sm sig" data-act="pd-custom-task" data-pid="${esc(pid)}" data-id="${esc(x.id)}">ساخت تسک</button>`:"")}</tr>`)):'<p class="empty">یادداشتی نیست.</p>'}
  </div>`;

  const taskPane = `<div class="card" style="margin-top:12px"><h3>تسک‌های این محصول</h3>
    <div class="toolbar"><button class="btn" data-act="pd-task-new" data-pid="${esc(pid)}">تسک جدید</button>
      <select data-act="pd-filter-assignee"><option value="">همه مسئول‌ها</option>${S.members.map(m=>`<option value="${esc(m.id)}"${(S.pdFilter||{}).assignee===m.id?" selected":""}>${esc(m.full_name)}</option>`).join("")}</select>
      <select data-act="pd-filter-status"><option value="">همه وضعیت‌ها</option>${Object.entries(TASK_ST).map(([k,l])=>`<option value="${esc(k)}"${(S.pdFilter||{}).status===k?" selected":""}>${esc(l)}</option>`).join("")}</select>
      <select data-act="pd-filter-stage"><option value="">همه مراحل</option>${Object.entries(PROD_DEV_STAGES).map(([k,l])=>`<option value="${esc(k)}"${(S.pdFilter||{}).stage===k?" selected":""}>${esc(l)}</option>`).join("")}</select>
    </div>
    ${tasks.length?tasks.map(pdTaskRow).join(""):'<p class="empty">تسکی برای این محصول نیست.</p>'}
  </div>`;

  return `<div class="toolbar"><button class="btn ghost" data-act="pd-back">← بازگشت به تخته</button>
    <span class="grow"></span>${ro?'<span class="pill p-mute">فقط مشاهده</span>':""}<span class="pill p-info mono">TRL ${faNum(p.trl??"—")}</span>${p.wave===1?'<span class="pill p-warn">موج ۱</span>':""}${p.github?ghLink(p.github,"ریپو"):""}</div>
    <h2 style="margin:8px 0">${esc(p.name)}</h2>${pdStepper(r, ed)}${stageBody}${custom}${taskPane}`;
}
VIEWS["basket.dev"] = () => {
  ensureProdDevFromSeed();
  if(S.pdSel && (pdProduct(S.pdSel) || S.prodDev[S.pdSel])) return pdDetail(S.pdSel);
  return pdBoard();
};
function pdTaskForm(t={}, pid){
  if(!S.me.id){ toast("برای تعریف تسک وارد شوید."); return; }
  const productId=pid||t.product_id||S.pdSel||"";
  const mineName=((typeof myMember==="function"?myMember():null)||{}).full_name||"خودم";
  const assigneeOpts=canAssignOthers()?ccPeople():{[S.me.id]:mineName};
  openForm({title:t.id?"ویرایش تسک توسعه محصول":"تسک توسعه محصول",
    values:{priority:"normal",due:today(),status:"todo",dev_stage:(pdRec(productId).stage||"select"),product_id:productId,...t,assignee:canAssignOthers()?(t.assignee||S.me.id):S.me.id},
    fields:[
      {k:"title",label:"عنوان"},
      {k:"desc",label:"شرح",type:"textarea"},
      {k:"product_id",label:"محصول",type:"select",options:Object.fromEntries(pdVisibleProducts().map(p=>[p.id,p.name]))},
      {k:"dev_stage",label:"مرحله پایپ‌لاین",type:"select",options:PROD_DEV_STAGES},
      {k:"priority",label:"اولویت",type:"select",options:PD_PRI},
      {k:"status",label:"وضعیت",type:"select",options:TASK_ST},
      {k:"assignee",label:"مسئول",type:"select",options:assigneeOpts},
      {k:"due",label:"مهلت",type:"date"}
    ],
    onSave:v=>{ if(!v.title){toast("عنوان را بنویسید.");return false;}
      const assignee=canAssignOthers()?(v.assignee||S.me.id):S.me.id;
      if(assignee!==S.me.id&&!canAssignOthers()){ toast("واگذاری تسک به عضو دیگر فقط برای مدیران است."); return false; }
      const {id:_i,...base}=t; const now=nowIso();
      return save(`tasks/${t.id||newId()}`,{...base,...v,assignee,kind:"product_dev",created_by:t.created_by||S.me.id,created:t.created||now,updated:now,comments:t.comments||[]}, t.id?"تسک به‌روز شد":"تسک ثبت شد"); }
  });
}
function pdPartnerForm(pid, x={}){
  if(!canEditProdDev(pid)){ toast("مجوز ویرایش این پایپ‌لاین را ندارید."); return; }
  openForm({title:x.id?"ویرایش کاندید پایلوت":"کاندید پایلوت‌یار",
    values:{email_status:"none",coop_status:"identified",channels_email:"",channels_phone:"",...x, channels_email:(x.channels||{}).email||"", channels_phone:(x.channels||{}).phone||""},
    fields:[
      {k:"name",label:"نام"},{k:"role",label:"نقش"},{k:"org",label:"سازمان"},
      {k:"linkedin",label:"آدرس LinkedIn (دستی)",dir:"ltr"},
      {k:"contact_route",label:"مسیر تماس (صفحه سازمانی / ایمیل منتشرشده)",type:"textarea"},
      {k:"channels_email",label:"ایمیل",dir:"ltr"},{k:"channels_phone",label:"تلفن",dir:"ltr"},
      {k:"email_status",label:"وضعیت ایمیل (ارسال دستی)",type:"select",options:PD_EMAIL_ST},
      {k:"coop_status",label:"وضعیت همکاری در چارچوب بلوغ",type:"select",options:PD_COOP_ST},
      {k:"notes",label:"یادداشت",type:"textarea"}
    ],
    onSave:v=>{
      const r=pdRec(pid); const list=[...(r.partners||[])];
      const id=x.id||("p_"+newId());
      const row={...x,...v,id,channels:{email:v.channels_email||"",phone:v.channels_phone||""}};
      delete row.channels_email; delete row.channels_phone;
      const i=list.findIndex(z=>z.id===id); if(i>=0) list[i]=row; else list.push(row);
      return saveProdDev(pid,{partners:list},"کاندید ذخیره شد");
    }
  });
}
function pdVcForm(pid, x={}){
  if(!canEditProdDev(pid)){ toast("مجوز ویرایش این پایپ‌لاین را ندارید."); return; }
  openForm({title:x.id?"ویرایش صندوق":"صندوق سرمایه‌گذار",
    values:{deck_status:"none",...x},
    fields:[{k:"name",label:"نام صندوق"},{k:"focus",label:"تمرکز",type:"textarea"},{k:"website",label:"وب‌سایت",dir:"ltr"},{k:"deck_status",label:"وضعیت پیچ‌دک",type:"select",options:PD_DECK_ST},{k:"notes",label:"یادداشت",type:"textarea"}],
    onSave:v=>{
      const r=pdRec(pid); const list=[...(r.vcs||[])]; const id=x.id||("vc_"+newId());
      const row={...x,...v,id}; const i=list.findIndex(z=>z.id===id); if(i>=0) list[i]=row; else list.push(row);
      return saveProdDev(pid,{vcs:list},"صندوق ذخیره شد");
    }
  });
}
async function handleProdDevAct(act, b, id){
  if(act==="pd-tab"){ S.pdTab=b.dataset.k||"board"; S.pdSel=""; render(); return true; }
  if(act==="pd-back"){ S.pdSel=""; S.pdTab="board"; render(); return true; }
  if(act==="pd-open"){ S.pdSel=b.dataset.pid; render(); return true; }
  if(act==="pd-wave"){ S.pdFilter=S.pdFilter||{}; S.pdFilter.wave=S.pdFilter.wave===1?"all":1; render(); return true; }
  if(act==="pd-filter-status"){ S.pdFilter=S.pdFilter||{}; S.pdFilter.status=b.value||""; render(); return true; }
  if(act==="pd-filter-stage"){ S.pdFilter=S.pdFilter||{}; S.pdFilter.stage=b.value||""; render(); return true; }
  if(act==="pd-filter-assignee"){ S.pdFilter=S.pdFilter||{}; S.pdFilter.assignee=b.value||""; render(); return true; }
  const writeActs=new Set(["pd-stage","pd-save-paper","pd-trl","pd-fb-new","pd-partner-new","pd-partner-edit","pd-email-tpl","pd-save-pilot","pd-save-sales","pd-vc-new","pd-vc-edit","pd-custom-new","pd-custom-task"]);
  if(writeActs.has(act)){
    const pid=b.dataset.pid||S.pdSel||"";
    if(pid&&!canEditProdDev(pid)){ toast("مجوز ویرایش این پایپ‌لاین را ندارید."); return true; }
  }
  if(act==="pd-stage"){ const pid=b.dataset.pid, stage=b.dataset.stage; if(!PROD_DEV_STAGES[stage]) return true;
    await saveProdDev(pid,{stage},"مرحله به‌روز شد"); S.pdSel=pid; return true; }
  if(act==="pd-save-paper"){ const pid=b.dataset.pid; const paper={ref:$("#pdPaperRef").value.trim(),doi:$("#pdPaperDoi").value.trim(),url:$("#pdPaperUrl").value.trim(),status:$("#pdPaperSt").value,title:(pdRec(pid).paper||{}).title||""};
    const progress={...(pdRec(pid).progress||{}), select: paper.ref||paper.doi||paper.url? (paper.status==="registered"?80:50):10};
    await saveProdDev(pid,{paper,progress},"مرجع مقاله ذخیره شد"); return true; }
  if(act==="pd-trl"){ const pid=b.dataset.pid, i=Number(b.dataset.i); const r=pdRec(pid); const list=(r.trl_checklist||[]).map((c,j)=>j===i?{...c,done:b.checked}:c);
    const done=list.filter(c=>c.done).length, progress={...(r.progress||{}), tech: list.length?Math.round(100*done/list.length):0};
    await saveProdDev(pid,{trl_checklist:list,progress},"چک‌لیست TRL به‌روز شد"); return true; }
  if(act==="pd-fb-new"){ const pid=b.dataset.pid; openForm({title:"بازخورد کارفرما",fields:[{k:"text",label:"متن بازخورد",type:"textarea"},{k:"source",label:"منبع (جلسه، ایمیل، …)"}],values:{},
    onSave:v=>{ if(!v.text){toast("متن را بنویسید.");return false;} const r=pdRec(pid); const row={id:newId(),text:v.text,source:v.source||"",at:nowIso(),by:S.me.id};
      return saveProdDev(pid,{client_feedback:[...(r.client_feedback||[]),row], progress:{...(r.progress||{}), desirability:Math.min(100,((r.progress||{}).desirability||0)+15)}},"بازخورد ثبت شد"); }}); return true; }
  if(act==="pd-partner-new"){ pdPartnerForm(b.dataset.pid); return true; }
  if(act==="pd-partner-edit"){ const r=pdRec(b.dataset.pid); pdPartnerForm(b.dataset.pid,(r.partners||[]).find(x=>x.id===b.dataset.id)||{}); return true; }
  if(act==="pd-email-tpl"){ const r=pdRec(b.dataset.pid); const lang=b.dataset.lang||"fa"; const body=(r.email_templates||{})[lang]||"";
    openForm({title:lang==="fa"?"پیش‌نویس ایمیل فارسی (ارسال دستی)":"English email draft (send manually)",values:{body},fields:[{k:"body",label:"متن پیش‌نویس — کپی و دستی ارسال کنید؛ سامانه ایمیلی نمی‌فرستد",type:"textarea"}],
      onSave:v=>{ const templates={...(r.email_templates||{}),[lang]:v.body}; return saveProdDev(b.dataset.pid,{email_templates:templates},"پیش‌نویس ذخیره شد"); }}); return true; }
  if(act==="pd-save-pilot"){ const pid=b.dataset.pid; const pilot={status:$("#pdPilotSt").value,site:$("#pdPilotSite").value.trim(),data_received:$("#pdPilotData").value==="yes",notes:$("#pdPilotNotes").value.trim()};
    const progress={...(pdRec(pid).progress||{}), pilot: pilot.data_received||pilot.status==="done"?90:pilot.status==="none"?10:50};
    await saveProdDev(pid,{pilot,progress},"پایلوت ذخیره شد"); return true; }
  if(act==="pd-save-sales"){ const pid=b.dataset.pid; const sales={status:$("#pdSalesSt").value,next:$("#pdSalesNext").value.trim(),notes:$("#pdSalesNotes").value.trim()};
    await saveProdDev(pid,{sales,progress:{...(pdRec(pid).progress||{}), sales: sales.status==="none"?10:60}},"مذاکره ذخیره شد"); return true; }
  if(act==="pd-vc-new"){ pdVcForm(b.dataset.pid); return true; }
  if(act==="pd-vc-edit"){ const r=pdRec(b.dataset.pid); pdVcForm(b.dataset.pid,(r.vcs||[]).find(x=>x.id===b.dataset.id)||{}); return true; }
  if(act==="pd-custom-new"){ const pid=b.dataset.pid; openForm({title:"یادداشت سفارشی‌سازی مشتری",fields:[{k:"note",label:"یادداشت",type:"textarea"},{k:"type",label:"نوع",type:"select",options:{update:"به‌روزرسانی",optimize:"بهینه‌سازی",customize:"سفارشی‌سازی"}}],values:{type:"customize"},
    onSave:v=>{ if(!v.note){toast("یادداشت لازم است.");return false;} const r=pdRec(pid); const row={id:newId(),note:v.note,type:v.type,status:"open",task_id:"",at:nowIso(),by:S.me.id};
      return saveProdDev(pid,{customization:[...(r.customization||[]),row]},"یادداشت ثبت شد"); }}); return true; }
  if(act==="pd-custom-task"){ const pid=b.dataset.pid, cid=b.dataset.id; const r=pdRec(pid); const item=(r.customization||[]).find(x=>x.id===cid); if(!item) return true;
    const tid=newId(); const now=nowIso();
    const ok=await save(`tasks/${tid}`,{title:`سفارشی‌سازی: ${item.note.slice(0,80)}`,desc:item.note,kind:"product_dev",product_id:pid,dev_stage:r.stage||"optimize",assignee:S.me.id,created_by:S.me.id,priority:"normal",status:"todo",due:today(),created:now,updated:now,comments:[]},"تسک ساخته شد");
    if(ok){ const list=(r.customization||[]).map(x=>x.id===cid?{...x,status:"tasked",task_id:tid}:x); await saveProdDev(pid,{customization:list},"یادداشت به تسک وصل شد"); }
    return true; }
  if(act==="pd-task-new"){ pdTaskForm({}, b.dataset.pid||S.pdSel||""); return true; }
  if(act==="pd-task-edit"){ const t=S.tasks.find(x=>x.id===id); if(t) pdTaskForm(t, t.product_id); return true; }
  if(act==="pd-task-comment"){ const t=S.tasks.find(x=>x.id===id); if(!t) return true;
    openForm({title:"نظر روی تسک",fields:[{k:"text",label:"نظر",type:"textarea"}],values:{},
      onSave:v=>{ if(!v.text){toast("نظر خالی است.");return false;} const comments=[...(t.comments||[]),{by:S.me.id,at:nowIso(),text:v.text}];
        const {id:_i,...rec}=t; return save(`tasks/${t.id}`,{...rec,comments,updated:nowIso()},"نظر ثبت شد"); }}); return true; }
  return false;
}

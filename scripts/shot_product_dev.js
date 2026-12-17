/** Capture Product Development (توسعه محصول) screenshots for the PR. */
const { chromium } = require(process.env.PW_MODULE || "playwright");
const fs = require("fs");
const path = require("path");

const ROOT = path.resolve(__dirname, "..");
const OUT = path.join(ROOT, "..", "..", "cursor", "stores", "bc-b3d6da25-c8ba-42f1-bc3b-17db3c565c3d", "media");
const OUT_ALT = "/opt/cursor/artifacts";
const html = fs.readFileSync(path.join(ROOT, "platform/index.html"), "utf8");
const productsSeed = JSON.parse(fs.readFileSync(path.join(ROOT, "platform/products_seed.json"), "utf8"));
const pdSeed = JSON.parse(fs.readFileSync(path.join(ROOT, "platform/product_dev_seed.json"), "utf8"));

const products = {};
for (const p of productsSeed.products) products[p.id] = p;
const tasks = {
  t1: {
    title: "چک‌لیست TRL برای NeuroPredict",
    desc: "تیک‌های TRL 4 و 5",
    assignee: "me1",
    created_by: "me1",
    team: "ai",
    due: "2026-12-20",
    priority: "high",
    status: "todo",
    kind: "product_dev",
    product_id: "neuropredict",
    dev_stage: "tech",
    comments: [{ by: "me1", at: "2026-12-15T10:00:00Z", text: "شروع از ADNI" }],
    updated: "1"
  }
};
const members = {
  me1: { full_name: "سارا نمونه", role: "manager", team: "ai", staff_type: "product", office_days: ["sat", "mon"], start_time: "08:30", joined: "2026-10-20", nda_version: "1", nda_at: "2026-10-20T08:00:00Z" }
};
const store = { products, tasks, members, "settings/company": { name_fa: "پترو پالا توس", name_en: "Petro Pala Toos" } };
for (const [id, rec] of Object.entries(pdSeed.pipelines || {})) store["product_dev/" + id] = rec;

const mock = `(()=>{ const store=${JSON.stringify(store)};
 const docs=p=>{ const rows=[]; if(store[p] && typeof store[p]==="object" && !Array.isArray(store[p]) && store[p].id===undefined){
   /* collection map keyed by id when path is products/tasks/members */
 }
  const map={products:store.products,tasks:store.tasks,members:store.members};
  if(map[p]) return Object.entries(map[p]).map(([id,v])=>({id,data:()=>v}));
  if(p==="product_dev") return Object.entries(store).filter(([k])=>k.startsWith("product_dev/")).map(([k,v])=>({id:k.split("/")[1],data:()=>v}));
  return [];
 };
 const col=p=>({onSnapshot(cb){setTimeout(()=>cb({docs:docs(p)}),10)},get:()=>Promise.resolve({docs:docs(p)})});
 const db={collection:col,doc(p){const v=store[p];return{onSnapshot(cb){cb({exists:!!v,data:()=>v||{}})},async set(d){store[p]=d;(window.__saved=window.__saved||[]).push([p,d]);},async update(){},async get(){return{exists:!!v,data:()=>v||{}}},async delete(){},async acquire(){return{acquired:true}}}}};
 window.claude={use:async n=>n==="db"?db:n==="user"?{me:async()=>({id:"me1",isOwner:true,canEdit:true,name:"سارا نمونه"}),can:async()=>true}:n==="downloads"?{save:async()=>{}}:n==="assets"?{upload:async()=>({id:"x"})}:{}};
 localStorage.setItem("ppt-view", JSON.stringify({mod:"basket",sub:"dev"}));
})();`;

(async () => {
  const dir = fs.existsSync(path.dirname(OUT)) ? OUT : OUT_ALT;
  fs.mkdirSync(dir, { recursive: true });
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM || "/opt/pw-browsers/chromium_headless_shell-1200/chrome-headless-shell",
  }).catch(() => chromium.launch());
  const pg = await browser.newPage({ viewport: { width: 1280, height: 820 } });
  await pg.addInitScript(mock);
  await pg.route("**/*", r => {
    const u = r.request().url();
    if (u.startsWith("http://t.local/")) {
      if (u.includes("product_dev_seed")) return r.fulfill({ contentType: "application/json", body: JSON.stringify(pdSeed) });
      if (u.includes("products_seed")) return r.fulfill({ contentType: "application/json", body: JSON.stringify(productsSeed) });
      return r.fulfill({ contentType: "text/html; charset=utf-8", body: html });
    }
    if (/fonts\.(googleapis|gstatic)\.com/.test(u)) return r.continue();
    return r.abort();
  });
  await pg.goto("http://t.local/");
  await pg.waitForTimeout(1800);
  // dismiss sticky banners so the pipeline is visible
  await pg.evaluate(() => {
    document.querySelectorAll(".banner,.alert-bar,[class*=sticky]").forEach(el => { el.style.display = "none"; });
    const main = document.querySelector("#view") || document.querySelector("main") || document.body;
    main.scrollTop = 0;
  });
  // ensure basket.dev
  await pg.click('[data-act=mod][data-k=basket]');
  await pg.waitForTimeout(300);
  const sub = pg.locator('[data-act=sub][data-k=dev]');
  if (await sub.count()) await sub.click();
  await pg.waitForTimeout(600);
  await pg.evaluate(() => {
    const k = document.querySelector(".kanban") || document.querySelector(".kpis");
    if (k) k.scrollIntoView({ block: "start" });
  });
  await pg.waitForTimeout(200);
  const board = path.join(dir, "product-dev-board.png");
  await pg.screenshot({ path: board, fullPage: false });
  console.log("wrote", board);

  // open neuropredict detail
  const card = pg.locator('[data-act=pd-open][data-pid=neuropredict]').first();
  if (await card.count()) {
    await card.click();
    await pg.waitForTimeout(600);
    await pg.evaluate(() => {
      const h = document.querySelector("h2");
      if (h) h.scrollIntoView({ block: "start" });
    });
    const detail = path.join(dir, "product-dev-neuropredict.png");
    await pg.screenshot({ path: detail, fullPage: false });
    console.log("wrote", detail);
    // go to optimize stage (partner outreach)
    await pg.locator('[data-act=pd-stage][data-stage=optimize]').click();
    await pg.waitForTimeout(700);
    await pg.evaluate(() => {
      const h = [...document.querySelectorAll("h3")].find(x => x.textContent.includes("پایلوت"));
      if (h) h.scrollIntoView({ block: "start" });
    });
    const opt = path.join(dir, "product-dev-partners.png");
    await pg.screenshot({ path: opt, fullPage: false });
    console.log("wrote", opt);
  } else {
    console.log("neuropredict card not found");
  }

  // my tasks
  await pg.click('[data-act=pd-back]').catch(()=>{});
  await pg.waitForTimeout(300);
  await pg.click('[data-act=pd-tab][data-k=mine]');
  await pg.waitForTimeout(500);
  await pg.evaluate(() => {
    const k = document.querySelector(".kpis");
    if (k) k.scrollIntoView({ block: "start" });
  });
  const mine = path.join(dir, "product-dev-my-tasks.png");
  await pg.screenshot({ path: mine, fullPage: false });
  console.log("wrote", mine);

  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });

"use strict";

const translations = {
  control:["Tunnel control center","مرکز کنترل تونل"],
  signIn:["Sign in","ورود"],
  username:["Username","نام کاربری"], password:["Password","رمز ورود"], workspace:["Workspace","فضای مدیریت"], system:["System","سیستم"],
  overview:["Overview","نمای کلی"], tunnels:["Tunnels","تونل‌ها"], bench:["Benchmark","بنچمارک"], tools:["Server tools","ابزارهای سرور"],
  cores:["Core status","وضعیت هسته‌ها"], node:["Server node","گره سرور"], logout:["Sign out","خروج"],
  overviewDesc:["Live server metrics, network throughput and tunnel status.","منابع سرور، ترافیک شبکه و وضعیت زندهٔ تونل‌ها."],
  tunnelsDesc:["Provision, inspect and control tunnels on this server.","ایجاد، بررسی و مدیریت تونل‌های این سرور."],
  benchDesc:["Run Kerov transport tests and compare the measured results.","ترنسپورت‌های کروو را آزمایش و نتایج واقعی را مقایسه کنید."],
  toolsDesc:["Configure monitoring, backups and network settings.","تنظیم پایش، پشتیبان‌گیری و ابزارهای شبکه."],
  coresDesc:["Check engine binaries and their availability on this server.","هسته‌های نصب‌شده و در دسترس این سرور را بررسی کنید."],
  create:["Create tunnel","ایجاد تونل"], loading:["Connecting","در حال اتصال"], live:["Live monitoring","پایش زنده"], stale:["Connection lost","ارتباط قطع شد"],
  traffic:["Network traffic","ترافیک شبکه"], trafficHint:["Server throughput over the last 2 minutes","سرعت دریافت و ارسال سرور در دو دقیقهٔ گذشته"],
  rx:["Download","دریافت"], tx:["Upload","ارسال"], fleet:["Tunnel health","وضعیت تونل‌ها"],
  fleetHint:["Managed service status","وضعیت سرویس‌های مدیریت‌شده"], total:["Total","مجموع"], active:["Active","فعال"], other:["Other","سایر"],
  recent:["Managed tunnels","تونل‌های مدیریت‌شده"], recentHint:["Service state and interface throughput","وضعیت سرویس و سرعت رابط شبکه"], viewAll:["View all","نمایش همه"],
  cpu:["CPU usage","مصرف پردازنده"], ram:["Memory","حافظه"], disk:["Disk usage","فضای دیسک"], uptime:["Uptime","زمان روشن بودن"],
  cap:["of capacity","از ظرفیت"], since:["Since last boot","از آخرین راه‌اندازی"], days:["d","روز"], hours:["h","ساعت"], mins:["m","دقیقه"],
  name:["Name","نام"], engine:["Engine","هسته"], transport:["Transport","ترنسپورت"], direction:["Direction","جهت"],
  endpoint:["Endpoint","آدرس اتصال"], throughput:["↓ / ↑ Mbps","دریافت / ارسال Mbps"], status:["Status","وضعیت"], actions:["Actions","عملیات"],
  inspect:["Manage","مدیریت"], search:["Search tunnels","جست‌وجوی تونل"], noTunnels:["No tunnels yet. Create a tunnel or apply your sync link.","هنوز تونلی ثبت نشده است. یک تونل بسازید یا لینک همگام‌سازی را وارد کنید."],
  noMatch:["No tunnels match your search.","تونلی مطابق جست‌وجو پیدا نشد."],
  activeService:["Service active","سرویس فعال"], inactive:["Stopped","متوقف"], failed:["Failed","ناموفق"], activating:["Starting","در حال شروع"], deactivating:["Stopping","در حال توقف"],
  direct:["Direct","مستقیم"], reverse:["Reverse","معکوس"], start:["Start","شروع"], stop:["Stop","توقف"], restart:["Restart","راه‌اندازی مجدد"],
  logs:["Logs","گزارش‌ها"], link:["Sync link","لینک همگام‌سازی"], ping:["Ping peer","پینگ همتا"], config:["Config","پیکربندی"],
  delete:["Delete","حذف"], close:["Close","بستن"], cancel:["Cancel workflow","لغو عملیات"], continue:["Continue","ادامه"], copy:["Copy","کپی"],
  copied:["Copied to clipboard.","در کلیپ‌بورد کپی شد."], success:["Action completed.","عملیات انجام شد."],
  noOutput:["No output was returned.","خروجی دریافت نشد."], noLink:["There is no saved link for this tunnel.","برای این تونل لینکی ذخیره نشده است."],
  configNumeric:["The web editor supports selected numeric tuning fields. Use the CLI for other changes.","ویرایشگر پنل برای تغییر بعضی فیلدهای عددی است. تغییرات دیگر را در CLI انجام دهید."],
  configCLI:["Use the CLI to edit this native configuration.","برای ویرایش این پیکربندی از CLI استفاده کنید."],
  saveConfig:["Save & restart","ذخیره و راه‌اندازی مجدد"], localEndpoint:["Peer IP","آدرس همتا"], role:["Role","نقش"],
  server:["Server","سرور"], client:["Client","کلاینت"], iran:["Iran","ایران"], foreign:["Foreign","خارج"],
  yes:["Yes","بله"], no:["No","خیر"], back:["Back","بازگشت"], skip:["Skip","رد کردن"],
  deleteHint:["Enter the tunnel name to permanently delete it from this server.","برای حذف دائمی تونل از این سرور، نامش را وارد کنید."],
  logRefresh:["Refresh logs","به‌روزرسانی گزارش‌ها"], follow:["Follow logs","دنبال‌کردن زنده"], workflowLog:["Engine output","خروجی هسته"],
  workflowActive:["Workflow in progress","عملیات در حال اجرا"], workflowDone:["Workflow finished","عملیات پایان یافت"], workflowError:["Workflow stopped","عملیات متوقف شد"],
  openWorkflow:["Resume workflow","ادامهٔ عملیات"], references:["Connection links","لینک‌های اتصال"], options:["Options","گزینه‌ها"],
  coordinator:["Start a benchmark","شروع بنچمارک"], coordinatorDesc:["Compare transport profiles between two servers and deploy a winner.","پروفایل ترنسپورت بین دو سرور را مقایسه و گزینهٔ برتر را مستقر کنید."],
  peer:["Join as peer","اتصال به‌عنوان همتا"], peerDesc:["Join the coordinator or an existing tunnel test using a private benchmark link.","با لینک خصوصی بنچمارک به هماهنگ‌کننده یا آزمون تونل وصل شوید."],
  managed:["Test a managed tunnel","آزمون تونل موجود"], managedDesc:["Measure an active Dagger TUN, ICMP or C-Tunnel instance.","عملکرد یک تونل فعال Dagger TUN، ICMP یا C-Tunnel را بسنجید."],
  history:["Benchmark history","تاریخچهٔ بنچمارک"], historyHint:["Latest measured results and winning transports","آخرین نتایج و ترنسپورت‌های برتر"],
  noHistory:["Benchmark results will appear here after a successful test.","پس از یک آزمون موفق، نتایج اینجا نمایش داده می‌شوند."],
  when:["Date","تاریخ"], profile:["Profile","پروفایل"], rtt:["RTT","زمان رفت‌وبرگشت"], jitter:["Jitter","نوسان تأخیر"], loss:["Loss","اتلاف"],
  queue:["Queued","در صف"], complete:["Completed","انجام شده"], results:["Benchmark results","نتایج بنچمارک"], cases:["Transport tests","آزمون ترنسپورت‌ها"],
  watchdog:["Watchdog & Telegram","واچ‌داگ و تلگرام"], watchdogDesc:["Enable recovery, set check intervals and configure Telegram alerts.","بازیابی خودکار، فاصلهٔ بررسی و اعلان‌های تلگرام را تنظیم کنید."],
  mtu:["Path MTU","MTU مسیر"], mtuDesc:["Measure the path MTU to a peer IP address.","حداکثر MTU مسیر را تا آدرس همتا اندازه بگیرید."],
  tune:["Kernel tuning","تنظیمات کرنل"], tuneDesc:["Apply Kerov’s existing BBR, TCP Fast Open and firewall settings.","تنظیمات BBR، TCP Fast Open و فایروال کروو را اعمال کنید."],
  backup:["Create backup","ساخت پشتیبان"], backupDesc:["Save and download Kerov’s configuration and managed units.","پیکربندی و سرویس‌های کروو را ذخیره و دانلود کنید."],
  restore:["Restore backup","بازیابی پشتیبان"], restoreDesc:["Restore a signed panel backup stored on this server.","پشتیبان امضاشدهٔ پنل را که روی همین سرور ذخیره شده بازیابی کنید."],
  download:["Download backup","دانلود پشتیبان"], installed:["Installed","نصب شده"], missing:["Missing","نصب نشده"],
  toolOpen:["Open","باز کردن"], backupNotice:["Keep backups private. They contain tunnel secrets.","فایل پشتیبان را خصوصی نگه دارید. این فایل حاوی کلیدهای تونل است."],
  trustedLink:["Only paste links generated by your own Kerov server.","فقط لینک ساخته‌شده روی سرور کروو خودتان را وارد کنید."]
};

const persianPrompts = new Map(Object.entries({
  "kerov > Select":"انتخاب کنید", "kerov > Direction":"جهت تونل", "Select Engine":"انتخاب هسته",
  "Iran Server":"سرور ایران", "Foreign Server":"سرور خارج",
  "Iran Server Public IP":"آدرس عمومی سرور ایران", "Foreign Server Public IP":"آدرس عمومی سرور خارج",
  "Tunnel Instance Name":"نام تونل", "Tunnel Port":"پورت تونل", "Protocol":"پروتکل",
  "Tunnel Listen Port on Iran":"پورت شنود تونل در ایران", "Foreign Server Listen Port":"پورت شنود در سرور خارج",
  "Paste kerov:// link from Iran server:":"لینک همگام‌سازی kerov:// از سرور ایران",
  "Paste kerov-test:// link from the probing server:":"لینک kerov-test:// از سرور آغازکنندهٔ آزمون",
  "Select Transport [1-12]":"انتخاب ترنسپورت", "Select Transport [1-13]":"انتخاب ترنسپورت", "Select Transport [1-10]":"انتخاب ترنسپورت",
  "Port mapping (empty=done)":"فوروارد پورت با قالب 8443=443 (خالی برای پایان)",
  "Benchmark Control Port (TCP)":"پورت کنترل بنچمارک (TCP)", "Profile":"پروفایل بنچمارک",
  "Quick Mode":"آزمون سریع", "Full Mode":"آزمون کامل", "Reverse Only":"فقط معکوس", "Direct Only":"فقط مستقیم",
  "Custom Cores":"هسته‌های انتخابی", "C-Tunnel Native":"آزمون بومی C-Tunnel",
  "Select running tunnel (0 = Back)":"تونل فعال را انتخاب کنید (۰ برای بازگشت)",
  "Peer echo ready. Start the measurements?":"همتا آماده است؟ اندازه‌گیری شروع شود؟",
  "Choice [D = Deploy Winner / Enter = Back]:":"استقرار گزینهٔ برتر یا پایان",
  "Action":"عملیات", "Check interval in seconds":"فاصلهٔ بررسی بر حسب ثانیه", "Telegram Chat ID":"شناسهٔ چت تلگرام",
  "Telegram Bot Token (from @BotFather)":"توکن ربات تلگرام از BotFather", "Target Server IP (e.g. Foreign IP)":"آدرس IP سرور مقصد",
  "Backup archive":"فایل پشتیبان", "Restore this backup and reapply its services?":"این پشتیبان بازیابی و سرویس‌ها دوباره اجرا شوند؟",
  "Apply BBR, TCP Fast Open and Kerov firewall tuning?":"تنظیمات BBR، TCP Fast Open و فایروال کروو اعمال شوند؟",
  "TUN IPX profile":"پروفایل IPX برای TUN", "TUN Encapsulation":"کپسوله‌سازی TUN", "IPX Profile":"پروفایل IPX",
  "Performance Profile":"پروفایل عملکرد", "TUN MTU":"MTU رابط TUN", "MTU":"حداکثر اندازهٔ بسته (MTU)",
  "Enable standalone SOCKS5 on Iran?":"SOCKS5 مستقل روی سرور ایران فعال شود؟",
  "SOCKS5 bind address":"آدرس شنود SOCKS5", "Client Connection Pool":"تعداد اتصال‌های کلاینت",
  "WireGuard MTU":"اندازهٔ MTU وایرگارد", "FakeTCP Tunnel Port on Foreign":"پورت FakeTCP روی سرور خارج",
  "Internal WireGuard Port":"پورت داخلی وایرگارد", "Enable port forwarding on the Iran server?":"فوروارد پورت روی سرور ایران فعال شود؟",
  "C-Tunnel Subnet Index (1-250)":"شمارهٔ ساب‌نت C-Tunnel (۱ تا ۲۵۰)", "Enable TUN testing?":"آزمون TUN فعال شود؟",
  "Iran listens · Foreign connects":"ایران شنود می‌کند و سرور خارج متصل می‌شود",
  "Foreign listens · Iran connects":"سرور خارج شنود می‌کند و ایران متصل می‌شود",
  "Reverse":"معکوس", "Direct":"مستقیم", "Back":"بازگشت", "0":"۰", "yes":"بله", "no":"خیر",
  "D":"استقرار گزینهٔ برتر", "kcp":"KCP", "Enable / Start Watchdog":"فعال‌سازی واچ‌داگ", "Disable / Stop Watchdog":"توقف واچ‌داگ",
  "Set Check Interval":"تنظیم فاصلهٔ بررسی", "Configure Telegram Bot Alerts":"تنظیم هشدارهای ربات تلگرام",
  "Send Test Telegram Alert":"ارسال پیام آزمایشی تلگرام", "Back to Main Menu":"بازگشت به منوی اصلی",
  "Workflow cancelled.":"عملیات لغو شد.",
  "Create a tunnel and generate a sync link":"ساخت تونل و تولید لینک همگام‌سازی",
  "Apply a kerov:// link":"وارد کردن لینک kerov://",
  "Apply a sync link to a backup":"وارد کردن لینک همگام‌سازی برای سرور پشتیبان",
  "Invalid username or password.":"نام کاربری یا رمز اشتباه است.",
  "Too many attempts. Try again in a minute.":"تعداد تلاش‌ها زیاد است. یک دقیقهٔ دیگر امتحان کنید.",
  "A workflow is already active on this server.":"عملیات دیگری روی این سرور در حال اجراست.",
  "Finish or cancel the active workflow first.":"ابتدا عملیات در حال اجرا را تمام یا لغو کنید.",
  "Heartbeat interval (sec)":"فاصلهٔ ارسال پیام وضعیت (ثانیه)",
  "Idle timeout (sec)":"مهلت بی‌کاری اتصال (ثانیه)",
  "Foreign Server Real IPv4":"IPv4 واقعی سرور خارج",
  "Service L4 port":"پورت سرویس در لایهٔ چهار",
  "Enable DCPI (IPv4/proto58)?":"DCPI (IPv4/proto58) فعال شود؟",
  "Enable IP Spoof?":"گزینهٔ IP Spoof فعال شود؟",
  "Spoof Source IP":"آدرس مبدأ Spoof", "Spoof Dest IP":"آدرس مقصد Spoof",
  "Include BrokenNode IP-Spoofing (spoof) in benchmark?":"حالت IP Spoofing در آزمون BrokenNode بررسی شود؟",
  "Iran L2 Tunnel IP":"IP داخلی تونل لایهٔ دو در سرور ایران",
  "Foreign L2 Tunnel IP":"IP داخلی تونل لایهٔ دو در سرور خارج",
  "GRETAP MTU":"اندازهٔ MTU برای GRETAP", "KCP Mode":"حالت KCP", "Cipher":"رمزنگاری",
  "Connections":"تعداد اتصال‌ها", "Kernel Tuning Profile":"پروفایل تنظیمات کرنل", "Buffer Profile":"پروفایل بافر",
  "Enable TCP_NODELAY?":"TCP_NODELAY فعال شود؟", "Enable Proxy Protocol?":"Proxy Protocol فعال شود؟",
  "Accept UDP over TCP?":"UDP روی TCP پذیرفته شود؟", "AnyTLS SNI":"مقدار SNI برای AnyTLS",
  "Configure advanced C-Tunnel settings?":"تنظیمات پیشرفتهٔ C-Tunnel پیکربندی شود؟",
  "Iran Tunnel IPv4":"IPv4 داخلی تونل ایران", "Foreign Tunnel IPv4":"IPv4 داخلی تونل خارج",
  "Backup Transport":"ترنسپورت پشتیبان", "Transport Port (0 = native default / raw)":"پورت ترنسپورت (۰ برای پیش‌فرض)",
  "Backup Port (0 = native default)":"پورت پشتیبان (۰ برای پیش‌فرض)",
  "Tunnel MTU (0 = native default)":"MTU تونل (۰ برای پیش‌فرض)",
  "Rate Limit (Mbps, 0 = unlimited)":"سقف سرعت (Mbps، صفر برای نامحدود)",
  "Traffic Quota (GiB, 0 = unlimited)":"سقف ترافیک (GiB، صفر برای نامحدود)",
  "Unused peer echo TCP port":"پورت TCP آزاد برای پاسخ همتا",
  "Unused peer TUN echo TCP port":"پورت TCP آزاد برای پاسخ روی TUN همتا",
  "Select a mapping with an unused target port":"فورواردی انتخاب کنید که پورت مقصدش آزاد باشد", "No panel backups on this server.":"پشتیبانی در این سرور پیدا نشد."
}));

const $ = id => document.getElementById(id);
const state = {lang: localStorage.getItem("kerov-language") === "fa" ? "fa" : "en", page:"overview", samples:[], range:120,
  snapshot:{metrics:{},tunnels:[]}, tunnelSeries:new Map(), history:[], cores:{}, job:null, tunnel:null, status:"loading", tableKey:""};
const t = key => translations[key]?.[state.lang === "fa" ? 1 : 0] ?? key;
const tr = text => state.lang === "fa" ? persianPrompts.get(text) ?? text : text;
const num = (value, digits = 0) => Number.isFinite(value)
  ? new Intl.NumberFormat(state.lang, {maximumFractionDigits:digits}).format(value) : "—";
const rate = value => num(value, value < 1 ? 3 : 1);
const ltr = value => make("bdi", {dir:"ltr"}, value ?? "—");
const setText = (id, value) => { $(id).textContent = value; };

function make(tag, attributes = {}, ...children) {
  const element = document.createElement(tag);
  for (const [key, value] of Object.entries(attributes)) {
    if (key === "className") element.className = value;
    else if (key === "value") element.value = value;
    else if (key.startsWith("on")) { if (typeof value === "function") element.addEventListener(key.slice(2), value); }
    else if (value !== null && value !== undefined) element.setAttribute(key, value);
  }
  element.append(...children.flat().filter(value => value !== null && value !== undefined));
  return element;
}

function button(label, attributes = {}, tone = "ghost") {
  return make("button", {type:"button", className:"button " + tone, ...attributes}, label);
}

function tag(label, tone = "") {
  return make("span", {className:"tag " + tone}, make("i"), label);
}

function message(text, tone = "") {
  return make("p", {className:"empty " + tone}, text);
}

function table(headers, rows) {
  return make("div", {className:"table-scroll"},
    make("table", {}, make("thead", {}, make("tr", {}, headers.map(item => make("th", {scope:"col"}, item)))),
      make("tbody", {}, rows.map(row => make("tr", {}, row.map(item => make("td", {}, item)))))));
}

function toast(text, danger = false) {
  $("toast").textContent = text;
  $("toast").classList.toggle("danger", danger);
  $("toast").hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { $("toast").hidden = true; }, 4800);
}

async function api(path, data) {
  const revision = state.authRevision;
  const options = {cache:"no-store"};
  if (data !== undefined) Object.assign(options, {method:"POST",
    headers:{"Content-Type":"application/json","X-Kerov-Request":"1"}, body:JSON.stringify(data)});
  const response = await fetch(path, options);
  const body = await response.json();
  if (!response.ok) {
    if (response.status === 401 && path !== "/api/login" &&
        (path === "/api/settings/password" || (!state.rotatingPassword && revision === state.authRevision))) showLogin();
    throw new Error(body.error ?? response.statusText);
  }
  return body;
}

function updateLanguage() {
  const root = document.documentElement;
  root.lang = state.lang;
  root.dir = state.lang === "fa" ? "rtl" : "ltr";
  for (const [attribute, field] of [["text", "textContent"], ["placeholder", "placeholder"]]) {
    document.querySelectorAll("[data-" + attribute + "]").forEach(element => {
      element[field] = t(element.dataset[attribute]);
    });
  }
  document.querySelectorAll("[data-aria]").forEach(element => {element.setAttribute("aria-label",t(element.dataset.aria));});
  document.querySelectorAll(".language").forEach(element => {
    element.textContent = state.lang === "fa" ? "English" : "فارسی";
  });
  renderPageHeader();
  updateStatus();
  renderOverview();
  renderTunnels(true);
  renderActions();
  renderHistory();
  renderCores();
  if ($("modal").open && state.job && state.job.flow !== "provision") renderWorkflow(true);
  if (state.page === "tunnelDetail") renderTunnelModal();
  if (state.page === "create") renderCreation();
  updatePasswordToggle();
  if ($("jump-dialog").open) renderJumpResults();
}

function renderPageHeader() {
  setText("page-title", state.page === "tunnelDetail" && state.tunnel ? state.tunnel.name : t(state.page));
  setText("crumb", t(state.page));
  setText("page-summary", t(state.page + "Desc"));
  setText("page-emblem", pageSymbols[state.page] || "⇄");
  $("create-button").hidden = !["overview","tunnels"].includes(state.page);
  document.querySelectorAll(".page").forEach(section => { section.hidden = section.id !== state.page; });
  document.querySelectorAll(".nav-item[data-page]").forEach(item => {
    if (item.dataset.page === state.page || (item.dataset.page === "tunnels" && ["create","tunnelDetail"].includes(state.page))) item.setAttribute("aria-current", "page");
    else item.removeAttribute("aria-current");
  });
}

function updatePasswordToggle() {
  const visible = $("password").type === "text";
  $("reveal-password").textContent = t(visible ? "mask" : "reveal");
  $("reveal-password").setAttribute("aria-pressed", String(visible));
}

function updateStatus() {
  const badge = $("live-badge");
  badge.classList.toggle("offline", state.status === "stale");
  badge.querySelector("span").textContent = t(state.status);
}

function showLogin() {
  if ($("jump-dialog").open) $("jump-dialog").close();
  clearPasswordSettings();
  clearTimeout(state.poll);
  clearTimeout(state.jobTimer);
  localStorage.removeItem("kerov-job");
  state.job = null;
  state.tunnel = null;
  state.create = newCreation();
  state.loadingCatalog = false;
  state.catalog = null;
  state.page = "overview";
  state.samples = [];
  state.tunnelSeries.clear();
  state.snapshot = {metrics:{},tunnels:[]};
  $("panel").hidden = true;
  $("login").hidden = false;
  if ($("modal").open) $("modal").close();
  $("password").value = "";
  $("password").type = "password";
  updatePasswordToggle();
}

function showPanel() {
  $("panel").hidden = false;
  $("login").hidden = true;
  setText("login-error", "");
  navigate(state.page);
  poll();
  const job = localStorage.getItem("kerov-job");
  if (job && !state.job) {
    try {
      const saved = JSON.parse(job);
      if (saved.id && saved.flow) readExistingJob(saved);
    } catch {
      localStorage.removeItem("kerov-job");
    }
  }
}

async function navigate(page) {
  if (!["overview","tunnels","bench","tools","cores","settings","create","tunnelDetail"].includes(page)) return;
  if (page !== "tunnelDetail") { state.tunnel = null; clearTimeout(state.logTimer); }
  if (state.page === "settings" && page !== "settings") clearPasswordSettings();
  state.page = page;
  renderPageHeader();
  if (page === "create") openCreation();
  if (page === "tunnelDetail") renderTunnelModal();
  if (page === "overview") renderOverview();
  if (page === "tunnels") renderTunnels(true);
  if (page === "bench") await refreshHistory();
  if (page === "cores") {
    try {
      state.cores = await api("/api/cores");
      renderCores();
    } catch (error) {
      toast(tr(error.message), true);
    }
  }
}

async function poll() {
  clearTimeout(state.poll);
  try {
    const snapshot = await api("/api/snapshot");
    if (snapshot.metrics.sample && state.samples.at(-1)?.sample !== snapshot.metrics.sample) {
      state.samples.push(snapshot.metrics);
      const measured = new Map();
      for (const tunnel of snapshot.tunnels) {
        if (!tunnel.throughput) continue;
        const points = state.tunnelSeries.get(tunnel.name) || [];
        const [rx,tx] = tunnel.throughput;
        points.push({sample:snapshot.metrics.sample,rx,tx});
        measured.set(tunnel.name,points.filter(point => point.sample > snapshot.metrics.sample - 120));
      }
      state.tunnelSeries = measured;
      state.samples = state.samples.filter(sample => sample.sample >= snapshot.metrics.sample - 120);
    }
    state.snapshot = snapshot;
    state.status = snapshot.metrics.sample
      ? (Date.now() / 1000 - snapshot.metrics.sample < 20 ? "live" : "stale") : "loading";
    setText("hostname", snapshot.metrics.host || "—");
    if (state.page === "overview") renderOverview();
    if (state.page === "tunnels") renderTunnels();
    if (state.page === "tunnelDetail") refreshTunnelHeader();
  } catch {
    state.status = "stale";
  } finally {
    updateStatus();
    if (!$("panel").hidden) state.poll = setTimeout(poll, 2000);
  }
}

function uptime(seconds) {
  if (!Number.isFinite(seconds)) return "—";
  if (seconds >= 86400) return num(Math.floor(seconds / 86400)) + " " + t("days") + " " +
    num(Math.floor(seconds % 86400 / 3600)) + " " + t("hours");
  if (seconds >= 3600) return num(Math.floor(seconds / 3600)) + " " + t("hours") + " " +
    num(Math.floor(seconds % 3600 / 60)) + " " + t("mins");
  return num(Math.floor(seconds / 60)) + " " + t("mins");
}

function drawRing(canvas, ratio, color) {
  canvas.width = canvas.height = 120;
  const ctx = canvas.getContext("2d");
  const radius = 48;
  ctx.lineWidth = 10;
  ctx.lineCap = "round";
  ctx.strokeStyle = "#293656";
  ctx.beginPath();
  ctx.arc(60,60,radius,0,Math.PI * 2);
  ctx.stroke();
  if (ratio <= 0 || !Number.isFinite(ratio)) return;
  ctx.strokeStyle = color;
  ctx.beginPath();
  ctx.arc(60,60,radius,-Math.PI / 2,-Math.PI / 2 + Math.PI * 2 * Math.min(1,ratio));
  ctx.stroke();
}

function drawChart(canvas = $("traffic-chart"), samples = state.samples, span = state.range) {
  const rect = canvas.getBoundingClientRect();
  if (!rect.width || !rect.height) return;
  const dpr = Math.min(devicePixelRatio, 2);
  canvas.width = Math.round(rect.width * dpr);
  canvas.height = Math.round(rect.height * dpr);
  const ctx = canvas.getContext("2d");
  ctx.scale(dpr, dpr);
  const left = 38, top = 7, bottom = rect.height - 24, right = rect.width - 17;
  const last = samples.at(-1)?.sample;
  const visible = Number.isFinite(last) ? samples.filter(sample => sample.sample >= last - span) : [];
  const maxSeen = Math.max(0.1, ...visible.map(sample => Math.max(sample.rx || 0, sample.tx || 0)));
  const interval = 10 ** Math.floor(Math.log10(maxSeen)) / 2;
  const max = Math.ceil(maxSeen / interval) * interval;
  ctx.lineWidth = 1;
  ctx.font = "10px Kerov Sans, sans-serif";
  ctx.fillStyle = "#a8b8d8";
  ctx.strokeStyle = "#8094c238";
  for (let i = 0; i < 4; i++) {
    const y = top + (bottom - top) * i / 3;
    ctx.beginPath();
    ctx.moveTo(left,y);
    ctx.lineTo(right,y);
    ctx.stroke();
    ctx.textAlign = "right";
    ctx.fillText(num(max * (1 - i / 3), 2), left - 7, y + 4);
  }
  for (let index = 0; index <= 4; index++) {
    const seconds = Math.round(span * (4 - index) / 4);
    ctx.textAlign = index === 0 ? "left" : index === 4 ? "right" : "center";
    const x = left + (right - left) * index / 4;
    ctx.fillText(index === 4 ? t("now") : "−" + num(seconds) + t("secondsUnit"),x,rect.height - 5);
    ctx.beginPath();
    ctx.moveTo(x,top);
    ctx.lineTo(x,bottom);
    ctx.stroke();
  }
  if (!visible.length) return;
  for (const [key, color, fill] of [["tx","#ae79ff","#ae79ff48"],["rx","#5ddafd","#5ddafd37"]]) {
    const points = visible.filter(sample => Number.isFinite(sample[key])).map(sample => [
      right - (right - left) * (last - sample.sample) / span,
      bottom - (bottom - top) * sample[key] / max
    ]);
    if (!points.length) continue;
    ctx.beginPath();
    points.forEach(([x,y], i) => i ? ctx.lineTo(x,y) : ctx.moveTo(x,y));
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.shadowColor = color;
    ctx.shadowBlur = 9;
    ctx.stroke();
    ctx.shadowBlur = 0;
    ctx.lineTo(points.at(-1)[0],bottom);
    ctx.lineTo(points[0][0],bottom);
    ctx.closePath();
    const gradient = ctx.createLinearGradient(0,top,0,bottom);
    gradient.addColorStop(0,fill);
    gradient.addColorStop(1,"#10204100");
    ctx.fillStyle = gradient;
    ctx.fill();
    ctx.beginPath();
    ctx.arc(...points.at(-1),2.5,0,Math.PI * 2);
    ctx.fillStyle = color;
    ctx.fill();
  }
}

function sparkline(canvas, key, color, ceiling) {
  const points = state.samples.map(sample => sample[key]).filter(Number.isFinite).slice(-33);
  canvas.width = 168;
  canvas.height = 49;
  if (points.length < 2) return;
  const ctx = canvas.getContext("2d");
  const maximum = ceiling || Math.max(...points,1);
  const minimum = key === "uptime" ? points[0] : 0;
  ctx.strokeStyle = color;
  ctx.shadowColor = color;
  ctx.shadowBlur = 9;
  ctx.lineWidth = 2;
  ctx.beginPath();
  points.forEach((value,index) => {
    const x = 4 + index * 160 / (points.length - 1);
    const y = 43 - (value - minimum) * 35 / (Math.max(1,maximum - minimum));
    if (index) ctx.lineTo(x,y);
    else ctx.moveTo(x,y);
  });
  ctx.stroke();
}

function renderOverview() {
  const {metrics:m,tunnels:rows} = state.snapshot;
  const summaries = [
    ["cpu",m.cpu,"#b692ff",t("cap"),"▥","violet"],
    ["ram",m.ram,"#62dfd1",m.memory ? num(m.memory[0] / 2**30,1) + " / " + num(m.memory[1] / 2**30,1) + " GiB" : "—","▰","teal"],
    ["disk",m.disk,"#ffc28c",m.storage ? num(m.storage[0] / 2**30,1) + " / " + num(m.storage[1] / 2**30,1) + " GiB" : "—","⬡","amber"],
    ["uptime",m.uptime,"#68c8ff",t("since"),"◷","cyan"]
  ];
  $("gauges").replaceChildren(...summaries.map(([key,value,color,hint,symbol,tone]) => {
    const trend = make("canvas",{className:"metric-spark","aria-hidden":"true"});
    sparkline(trend,key,color,key === "uptime" ? null : 100);
    return make("article",{className:"card metric luminous-metric "+tone},
      make("div",{className:"metric-info"},make("span",{className:"metric-caption"},make("i"),t(key)),
        make("strong",{},key === "uptime" ? uptime(value) : Number.isFinite(value) ? num(value,1) + "%" : "—"),
        make("small",{},hint)),
      make("span",{className:"metric-symbol","aria-hidden":"true"},symbol),trend);
  }));
  setText("rate-rx",rate(m.rx));
  setText("rate-tx",rate(m.tx));
  setText("overview-hostname",m.host || "—");
  setText("overview-sample",Number.isFinite(m.sample)
    ? t("lastSample") + " " + new Intl.DateTimeFormat(state.lang,{hour:"numeric",minute:"2-digit",second:"2-digit"}).format(m.sample * 1000) : t("waitingSamples"));
  const active = rows.filter(row => row.status === "active").length;
  setText("fleet-total",num(rows.length));
  setText("fleet-active",num(active));
  setText("fleet-other",num(rows.length - active));
  drawRing($("fleet-canvas"),rows.length ? active / rows.length : 0,"#65e7d1");
  const fleet = [...rows].sort((first,second) => Number(second.status === "failed") - Number(first.status === "failed")).slice(0,3);
  $("fleet-tunnels").replaceChildren(...fleet.map(row =>
    button(make("span",{className:"fleet-row-inner"},make("bdi",{},row.name),serviceStatus(row.status)),
      {className:"fleet-row",onclick:() => openTunnel(row.name)})));
  $("overview-table").replaceChildren(tunnelTable(rows.slice(0,5),true));
  updateChartRange();
}

function updateChartRange() {
  const caption = t("lastWindow").replace("{seconds}",num(state.range));
  setText("traffic-range-label",caption);
  document.querySelectorAll("[data-range]").forEach(control => {
    const value = Number(control.dataset.range);
    control.textContent = num(value) + t("secondsUnit");
    control.setAttribute("aria-pressed",String(state.range === value));
  });
  drawChart();
}

function serviceStatus(status) {
  if (status === "active") return tag(t("activeService"),"good");
  return tag(t(status || "other"),status === "failed" ? "bad" : "");
}

function tunnelTable(rows, compact) {
  if (!rows.length) return message(t(state.snapshot.tunnels.length ? "noMatch" : "noTunnels"));
  const headers = ["name","engine","transport",...(compact ? [] : ["direction","endpoint"]),"throughput","status","actions"].map(t);
  return table(headers,rows.map(row => [
    make("strong",{},ltr(row.name)),ltr(row.engine),ltr(row.transport),
    ...(compact ? [] : [t(row.direction),make("code",{},ltr(row.endpoint || "—"))]),
    row.throughput ? ltr(row.throughput.map(rate).join(" / ")) : "—",serviceStatus(row.status),
    make("div",{className:"row-actions"},button(t("inspect"),{onclick:() => openTunnel(row.name)}))
  ]));
}

function renderTunnels(always = false) {
  const query = $("tunnel-search").value.trim().toLowerCase();
  const status = $("status-filter"), engine = $("engine-filter");
  const selectedStatus = status.value, selectedEngine = engine.value;
  const tunnels = state.snapshot.tunnels;
  const engines = [...new Set(tunnels.map(row => row.engine))].sort();
  const stats = [
    ["total",tunnels.length,"◫"],["runningTunnel",tunnels.filter(row => row.status === "active").length,"↗"],
    ["stoppedTunnel",tunnels.filter(row => row.status === "inactive").length,"◼"],["failedTunnel",tunnels.filter(row => row.status === "failed").length,"!"]
  ];
  $("tunnel-stats").replaceChildren(...stats.map(([label,count,icon]) =>
    make("article",{className:"card metric tally"},make("div",{className:"metric-info"},
      make("span",{},t(label)),make("strong",{},num(count))),make("span",{className:"node-icon","aria-hidden":"true"},icon))));
  const filterKey = JSON.stringify([state.lang,engines]);
  if (filterKey !== state.filterKey) {
    state.filterKey = filterKey;
    status.replaceChildren(...[["","filterStatus"],["active","activeService"],["inactive","inactive"],["failed","failed"],["activating","activating"]]
      .map(([id,label]) => make("option",{value:id},t(label))));
    engine.replaceChildren(make("option",{value:""},t("filterEngine")),...engines.map(id => make("option",{value:id},id)));
    status.value = selectedStatus;
    engine.value = engines.includes(selectedEngine) ? selectedEngine : "";
  }
  const rows = tunnels.filter(row => [row.name,row.engine,row.transport,row.endpoint].join(" ").toLowerCase().includes(query)
    && (!status.value || status.value === row.status) && (!engine.value || engine.value === row.engine));
  const key = JSON.stringify([rows,query,status.value,engine.value]);
  if (!always && key === state.tableKey) return;
  state.tableKey = key;
  $("tunnels-table").replaceChildren(tunnelTable(rows,false));
}

function renderActions() {
  const specs = [
    ["benchmark-actions",[["coordinator","◴"],["peer","⇥"],["managed","⇄"]]],
    ["tool-actions",[["watchdog","⌁"],["mtu","↔"],["tune","⌘"],["backup","↓"],["restore","↑"]]]
  ];
  for (const [target, cards] of specs) {
    $(target).replaceChildren(...cards.map(([key,icon]) => make("article",{className:"card tool-card"},
      make("span",{className:"node-icon","aria-hidden":"true"},icon), make("h2",{},t(key)),make("p",{},t(key + "Desc")),
      button(t("toolOpen"),{onclick:() => openFlow(key)}))));
  }
}

function renderCores() {
  $("core-grid").replaceChildren(...Object.entries(state.cores).map(([core,ready]) => make("article",{className:"card tool-card"},
    make("span",{className:"node-icon","aria-hidden":"true"},"⬡"),make("h2",{},ltr(core)),
    tag(t(ready ? "installed" : "missing"),ready ? "good" : "bad"))));
}

function renderHistory() {
  const rows = state.history.map(record => {
    const score = record.winner || record.measurement || {};
    return [ltr(record.ts),ltr(record.foreign_ip),t(record.mode),ltr([score.engine,score.transport].filter(Boolean).join(" / ")),
      ltr(rate(score.mbps) + " / " + rate(score.ul_mbps)),ltr(num(score.rtt,1))];
  });
  $("history-table").replaceChildren(rows.length
    ? table(["when","localEndpoint","profile","transport","throughput","rtt"].map(t),rows) : message(t("noHistory")));
}

async function refreshHistory() {
  try {
    state.history = (await api("/api/history")).history;
    renderHistory();
  } catch (error) {
    toast(tr(error.message),true);
  }
}

function showModal(title) {
  setText("modal-title", title);
  if (!$("modal").open) $("modal").showModal();
}

function closeModal() {
  if ($("modal").open) $("modal").close();
}

function openTunnel(name) {
  state.tunnel = {name, tab:"health", views:{}, filter:"", follow:false, confirm:false, errors:""};
  navigate("tunnelDetail");
}

function renderTunnelModal() {
  const view = state.tunnel;
  const tunnel = state.snapshot.tunnels.find(item => item.name === view?.name);
  if (!tunnel) { navigate("tunnels"); return; }
  const tabs = tunnel.engine === "manual-ip" ? ["health"] : ["health","logs","config","link"];
  const root = $("tunnel-detail");
  root.replaceChildren(
    make("article",{className:"card tunnel-hero"},
      make("div",{className:"hero-left"},make("div",{className:"tunnel-kite","aria-hidden":"true"},"⇄"),
        make("div",{},make("h2",{},ltr(tunnel.name)),make("p",{className:"muted"},ltr(tunnel.engine + " / " + tunnel.transport)),
          make("div",{className:"inline-actions",id:"tunnel-hero-status"}))),
      make("div",{className:"inline-actions"},
        tunnel.engine !== "manual-ip" ? ["start","stop","restart"].map(action => button(t(action),{onclick:() => tunnelRequest(action)},action === "start" ? "primary" : "ghost")) : null,
        button("‹ " + t("back"),{onclick:() => navigate("tunnels")}))),
    make("div",{className:"detail-tabs",role:"group","aria-label":t("tunnelDetail")},tabs.map(id => button(t(id),{
      "aria-pressed":String(view.tab === id), onclick:() => switchTunnelTab(id)
    }))),
    make("div",{id:"detail-contents",className:"form-main"}));
  refreshTunnelHeader();
  renderTunnelDetails();
}

function refreshTunnelHeader() {
  const tunnel = state.snapshot.tunnels.find(item => item.name === state.tunnel?.name);
  if (!tunnel) return;
  $("tunnel-hero-status")?.replaceChildren(serviceStatus(tunnel.status),tag(t(tunnel.direction)),tag(t(tunnel.role)));
  setTextIfPresent("detail-rx",rate(tunnel.throughput?.[0]));
  setTextIfPresent("detail-tx",rate(tunnel.throughput?.[1]));
  setTextIfPresent("detail-device",tunnel.device || "—");
  if ($("tunnel-chart")) drawChart($("tunnel-chart"), state.tunnelSeries.get(tunnel.name) || [],120);
}
function setTextIfPresent(id, value) {
  if ($(id)) setText(id,value);
}
function switchTunnelTab(tab) {
  const view = state.tunnel;
  view.tab = tab;
  view.errors = "";
  if (tab !== "logs") {
    view.follow = false;
    clearTimeout(state.logTimer);
  }
  renderTunnelModal();
  if (tab !== "health" && !view.views[tab]) tunnelRequest(tab);
}
function outputBlock(text, id) {
  return make("pre",{className:"tech-output",id,tabindex:"0"},text || t("noOutput"));
}
function renderTunnelDetails() {
  const root = $("detail-contents"), view = state.tunnel;
  const tunnel = state.snapshot.tunnels.find(item => item.name === view?.name);
  if (!root || !tunnel) return;
  const value = view.views[view.tab];
  const children = [];
  if (view.errors) children.push(make("p",{className:"error details-error",role:"alert"},tr(view.errors)));
  if (view.tab === "health") {
    const ping = view.views.ping;
    children.push(make("div",{className:"detail-grid"},
      formCard(t("details"),make("dl",{className:"detail-list"},[[t("endpoint"),tunnel.endpoint],
        [t("localEndpoint"),tunnel.peer],[t("routeInterface"),tunnel.device]].map(([label,content],index) =>
        make("div",{},make("dt",{},label),make("dd",{id:index === 2 ? "detail-device" : null},ltr(content || "—"))))),
        tunnel.endpoint ? button(t("endpointCopy"),{onclick:() => copyText(tunnel.endpoint)}) : null),
      formCard(t("health"),make("div",{className:"transfer-grid"},[["rx","↓"],["tx","↑"]].map(([side,icon],index) =>
        make("div",{className:"transfer-tile"},make("span",{},icon + " " + t(side)),
          make("strong",{id:"detail-" + side,dir:"ltr"},rate(tunnel.throughput?.[index])),make("small",{},"Mbps")))),
        make("canvas",{id:"tunnel-chart",role:"img","aria-label":t("traffic")}),
        tunnel.throughput ? null : make("p",{className:"muted"},t("trafficNoData")))));
    if (tunnel.engine !== "manual-ip") children.push(formCard(t("lastProbe"),
      button(t("runPing"),{disabled:view.busy || !tunnel.peer ? "" : null,onclick:() => tunnelRequest("ping")} ),
      ping ? outputBlock(ping.text) : null));
    const deletion = view.confirm ? deleteForm(view) : button(t("delete"),{onclick:() => {view.confirm = true; renderTunnelDetails();}},"danger");
    children.push(formCard(t("destruction"),make("p",{className:"muted"},t("deleteHintShort")),deletion));
  } else if (view.tab === "logs") {
    const follow = make("input",{type:"checkbox",className:"follow-check",onchange:event => {
      view.follow = event.target.checked;
      if (view.follow) followLogs();
      else clearTimeout(state.logTimer);
    }});
    follow.checked = view.follow;
    children.push(formCard(t("logs"),
      make("div",{className:"log-toolbar"},
        make("input",{type:"search",value:view.filter,placeholder:t("filterLogs"),"aria-label":t("filterLogs"),
          oninput:event => {view.filter=event.target.value; updateLogText();}}),
        button(t("logRefresh"),{onclick:() => tunnelRequest("logs")}),
        button(t("exportLogs"),{disabled:value?.text ? null : "",onclick:() => downloadText(view.name + "-logs.txt",view.views.logs.text)}),
        make("label",{className:"check-label"},follow,t("follow"))),
      outputBlock(value?.text,"detail-logs")));
  } else if (view.tab === "config") {
    const editor = value?.editable ? make("textarea",{dir:"ltr",rows:16,spellcheck:"false",value:value.text,"aria-label":t("config")}) : null;
    children.push(formCard(t("configView"),value ? make("p",{className:"muted"},t(value.editable ? "configNumeric" : "configCLI")) : null,
      editor || outputBlock(value?.text),
      editor ? button(t("saveConfig"),{onclick:() => tunnelRequest("config",{text:editor.value})},"primary") : null));
  } else if (view.tab === "link") {
    children.push(formCard(t("link"),value?.text ? copyLink(value.text,"link") :
      make("p",{className:"muted"},t(value ? "noLink" : "loading"))));
  }
  root.replaceChildren(...children);
  if (view.tab === "logs") updateLogText();
  refreshTunnelHeader();
}
function deleteForm(view) {
  const input = make("input",{name:"confirm",required:"",dir:"ltr",autocomplete:"off"});
  return make("form",{className:"workflow-prompt",onsubmit:event => {
    event.preventDefault();
    tunnelRequest("delete",{confirm:input.value});
  }},controlField(t("deleteHint"),input),make("button",{className:"button danger"},t("delete")),
    button(t("back"),{onclick:() => {view.confirm = false; renderTunnelDetails();}}));
}
function updateLogText() {
  const view = state.tunnel;
  if (!$("detail-logs") || !view) return;
  const text = view.views.logs?.text || "";
  const key = view.filter.trim().toLowerCase();
  setText("detail-logs",key ? text.split("\n").filter(line => line.toLowerCase().includes(key)).join("\n") || t("logsEmpty") : text || t("noOutput"));
}
function downloadText(filename,text) {
  const uri = URL.createObjectURL(new Blob([text],{type:"text/plain;charset=utf-8"}));
  const anchor = make("a",{href:uri,download:filename});
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(uri),1000);
}
async function copyText(value) {
  try { await navigator.clipboard.writeText(value); toast(t("copied")); }
  catch { toast(value); }
}
function followLogs() {
  clearTimeout(state.logTimer);
  if (state.tunnel?.follow) state.logTimer = setTimeout(() => tunnelRequest("logs",{},true),2400);
}
async function tunnelRequest(action, data = {}, follow = false) {
  const view = state.tunnel;
  if (!view || (view.busy && !follow)) return;
  if (!follow) {
    view.busy = true;
    view.errors = "";
  }
  try {
    const result = await api("/api/tunnel/" + encodeURIComponent(view.name) + "/" + action,data);
    if (state.tunnel !== view) return;
    if (result.ok) {
      if (action === "config") view.views.config.text = data.text;
      toast(t("success"));
      if (action === "delete") navigate("tunnels");
      poll();
    } else {
      view.views[action] = result;
      if (follow && view.tab === "logs") updateLogText();
    }
  } catch (error) {
    if (state.tunnel === view && !follow) {
      view.errors = error.message;
      toast(tr(error.message),true);
    }
  } finally {
    if (state.tunnel === view && !follow) {
      view.busy = false;
      renderTunnelDetails();
    }
    if (action === "logs") followLogs();
  }
}

function copyLink(value,label) {
  const input = make("input",{value,readonly:"",dir:"ltr","aria-label":t(label),onclick:event => event.target.select()});
  return make("div",{className:"workflow-prompt"},input,button(t("copy"),{onclick:async () => {
    try {
      await navigator.clipboard.writeText(value);
      toast(t("copied"));
    } catch {
      input.select();
      if (document.execCommand("copy")) toast(t("copied"));
    }
  }}));
}

async function openFlow(flow) {
  if (state.job && !state.job.finished) {
    if (state.job.flow === "provision") navigate("create");
    else renderWorkflow(true);
    return;
  }
  showModal(t(flow));
  $("modal-body").replaceChildren(message(t("loading")));
  try {
    const {id} = await api("/api/job",{flow});
    readExistingJob({id,flow});
    renderWorkflow(true);
  } catch (error) {
    $("modal-body").replaceChildren(message(tr(error.message),"error"));
  }
}

function readExistingJob({id,flow}) {
  state.job = {id,flow,seq:0,prompt:null,logs:[],links:[],board:null,results:null,finished:false};
  localStorage.setItem("kerov-job",JSON.stringify({id,flow}));
  pollJob();
}

async function pollJob() {
  const job = state.job;
  if (!job || job.finished) return;
  clearTimeout(state.jobTimer);
  if (job.fetching) return;
  job.fetching = true;
  try {
    const result = await api("/api/job/" + job.id + "?after=" + job.seq);
    if (state.job !== job) return;
    for (const event of result.events) {
      job.seq = event.seq;
      if (event.type === "prompt") job.prompt = event;
      if (event.type === "accepted") job.prompt = null;
      if (event.type === "options") job.options = event;
      if (event.type === "log" || event.type === "error") job.logs.push(event.text);
      if (event.type === "error") job.lastError = event.text;
      if (event.type === "deployed") job.deployed = event;
      if (event.type === "link" || event.type === "download") job.links.push(event);
      if (event.type === "board") job.board = {...event,rows:[],completed:0};
      if (event.type === "progress" && job.board) {
        job.board.rows[event.index] = event;
        job.board.completed = event.completed;
      }
      if (event.type === "results") job.results = event.rows;
      if (event.type === "done") {
        job.finished = true;
        job.code = event.code;
        job.prompt = null;
        localStorage.removeItem("kerov-job");
        if (["coordinator","peer","managed"].includes(job.flow)) refreshHistory();
        if (["create","provision"].includes(job.flow)) poll();
      }
    }
    job.logs = job.logs.slice(-100);
    updateWorkflowBadge();
    if (job.flow === "provision" && result.events.length) { renderDeployment(); renderCreationSummary(); }
    if (job.flow !== "provision" && result.events.length && $("modal").open) renderWorkflow();
  } catch (error) {
    if (state.job === job && /not found/i.test(error.message)) {
      state.job = null;
      localStorage.removeItem("kerov-job");
      if ($("modal").open) $("modal-body").replaceChildren(message(tr(error.message),"error"));
      updateWorkflowBadge();
      return;
    }
  }
  finally { job.fetching = false; }
  if (state.job === job && !job.finished) state.jobTimer = setTimeout(pollJob,950);
}

function updateWorkflowBadge() {
  let quick = $("resume-workflow");
  if (!state.job || state.job.finished) {
    quick?.remove();
    return;
  }
  if (!quick) {
    quick = button(t("openWorkflow"),{id:"resume-workflow",onclick:() => {
      if (state.job.flow === "provision") navigate("create");
      else { renderWorkflow(true); }
    }});
    $("live-badge").after(quick);
  }
  quick.textContent = t("openWorkflow");
}

function renderWorkflow(force = false) {
  const job = state.job;
  if (!job) return;
  showModal(t(job.flow));
  const modal = $("modal-body");
  let target = $("workflow");
  if (force || !target) {
    target = make("div",{id:"workflow",className:"progress-section"},
      make("div",{id:"workflow-header",className:"inline-actions"}),
      make("div",{id:"workflow-links",className:"progress-section"}),
      make("div",{id:"workflow-board",className:"progress-section"}),
      make("div",{id:"workflow-prompt-slot"}),
      make("details",{id:"workflow-console"},make("summary",{},t("workflowLog")),
        make("pre",{className:"tech-output workflow-output"})));
    modal.replaceChildren(target);
  }
  const header = [tag(t(job.finished ? (job.code ? "workflowError" : "workflowDone") : "workflowActive"),job.finished && job.code ? "bad" : "good")];
  if (!job.finished) header.push(button(t("cancel"),{onclick:async () => {
    try { await api("/api/job/" + job.id + "/cancel",{}); pollJob(); }
    catch (error) { toast(tr(error.message),true); }
  }},"danger"));
  $("workflow-header").replaceChildren(...header);
  $("workflow-links").replaceChildren(...job.links.map(item => {
    if (item.type === "download") return make("div",{className:"workflow-prompt"},make("p",{className:"muted"},t("backupNotice")),
      make("a",{href:"/api/backup/" + encodeURIComponent(item.filename),className:"button primary"},t("download")));
    return make("section",{className:"progress-section"},make("h3",{},t(item.value.startsWith("kerov-test") ? "bench" : "link")),
      copyLink(item.value,"link"));
  }));
  $("workflow-board").replaceChildren(...benchmarkBoard(job));
  const slot = $("workflow-prompt-slot");
  if (job.prompt && (force || slot.dataset.seq !== String(job.prompt.seq))) {
    slot.dataset.seq = String(job.prompt.seq);
    slot.replaceChildren(promptForm(job));
  } else if (!job.prompt) {
    slot.replaceChildren();
    delete slot.dataset.seq;
  }
  const details = $("workflow-console");
  details.hidden = !job.logs.length;
  if (job.finished && job.code && job.code !== 130) details.open = true;
  details.querySelector("pre").textContent = job.logs.map(tr).join("\n");
}

function promptForm(job) {
  const prompt = job.prompt;
  const field = {name:"value", id:"workflow-value", dir:prompt.kind === "link" ? "ltr" : "auto"};
  const translated = tr(prompt.label);
  let input;
  if (prompt.choices.length) {
    input = make("select",field,...prompt.choices.map(choice => make("option",{value:choice.id},
      (choice.id === "" ? t("back") : choice.id === "d" ? tr("D") : tr(choice.title)))));
    if (prompt.default !== null) input.value = prompt.default;
    if (!input.value && !prompt.choices.some(choice => choice.id === "")) input.selectedIndex = 0;
  } else if (prompt.kind === "link") {
    input = make("textarea",{...field,spellcheck:"false",autocomplete:"off"});
  } else {
    input = make("input",{...field,type:prompt.sensitive ? "password" : prompt.kind === "number" ? "number" : "text",
      placeholder:prompt.sensitive && prompt.has_default ? t("skip") : "",value:prompt.default ?? "",autocomplete:"off"});
  }
  const options = job.options?.options;
  const description = options?.find(option => option.id === input.value)?.description;
  const info = make("p",{className:"muted"},prompt.kind === "link" ? t("trustedLink") : (description ? tr(description) : ""));
  if (options && input.tagName === "SELECT" && options.some(option => prompt.choices.some(choice => choice.title === option.title))) input.addEventListener("change", () => {
    info.textContent = tr(options.find(option => option.id === input.value)?.description || "");
  });
  const submit = make("button",{className:"button primary"},t("continue"));
  return make("form",{className:"workflow-prompt",onsubmit:async event => {
    event.preventDefault();
    submit.disabled = true;
    try {
      await api("/api/job/" + job.id + "/answer",{value:prompt.kind === "link" ? input.value.replace(/\s+/g, "") : input.value});
      if (job.prompt?.seq === prompt.seq) job.prompt = null;
      renderWorkflow();
      pollJob();
    } catch (error) {
      toast(tr(error.message),true);
      submit.disabled = false;
    }
  }},make("label",{for:field.id},translated,input),info,submit);
}

function benchmarkBoard(job) {
  const sections = [];
  if (job.board) {
    const {cases,rows,completed} = job.board;
    sections.push(make("h3",{},t("cases") + " · " + num(completed) + " / " + num(cases.length)),
      make("progress",{max:Math.max(1,cases.length),value:completed,"aria-label":t("complete")}),
      table(["engine","transport","direction","status","throughput"].map(t),cases.map(([engine,transport,direction],index) => {
        const item = rows[index];
        return [ltr(engine),ltr(transport),t(direction),tag(item?.status || t("queue"),item?.status === "OK" ? "good" : ""),
          ltr(rate(item?.data?.mbps) + " / " + rate(item?.data?.ul_mbps))];
      })));
  }
  if (job.results?.length) {
    sections.push(make("h3",{},t("results")),table(["transport","status","throughput","rtt","jitter","loss"].map(t),job.results.map(row => [
      ltr(row.engine + " / " + row.transport),tag(row.display_status,row.display_status === "OK" ? "good" : ""),
      ltr(rate(row.mbps) + " / " + rate(row.ul_mbps)),ltr(num(row.rtt,1)),ltr(num(row.jitter,1)),ltr(num(row.loss,1) + "%")
    ])));
  }
  return sections;
}

Object.assign(translations, {
  createDesc:["Configure both ends and launch the tunnel from one form.","نقش سرور و تنظیمات تونل را یک‌جا انتخاب و اعمال کنید."],
  tunnelDetail:["Tunnel management","مدیریت تونل"], tunnelDetailDesc:["Live health, diagnostics and service controls.","وضعیت زنده، عیب‌یابی و کنترل سرویس."],
  roleSection:["Server role","نقش این سرور"], iranRole:["Iran server","سرور ایران"], foreignRole:["Foreign server","سرور خارج"], iranDesc:["Create a tunnel and generate the peer link","ساخت تونل و تولید لینک همگام‌سازی"],
  foreignDesc:["Apply a sync link from the Iran server","وارد کردن لینک همگام‌سازی سرور ایران"],
  topology:["Connection setup","تنظیمات اتصال"], selectEngine:["Engine and transport","هسته و ترنسپورت"], advanced:["Transport settings","تنظیمات ترنسپورت"],
  forward:["Port forwarding","فوروارد پورت"], addMapping:["Add port mapping","افزودن فوروارد"], removeMapping:["Remove","حذف"],
  entryPort:["Listen port","پورت ورودی"], targetPort:["Destination port","پورت مقصد"], protocol:["Protocol","پروتکل"],
  defaultForward:["With no custom mappings, Kerov forwards port 443 to 443.","در صورت خالی ماندن این بخش، کروو پورت ۴۴۳ را به ۴۴۳ فوروارد می‌کند."],
  noForward:["Port mappings are optional for this transport.","فوروارد پورت برای این ترنسپورت اختیاری است."],
  summary:["Deployment summary","خلاصهٔ پیکربندی"], launch:["Create tunnel","ساخت تونل"], applyLink:["Apply sync link","اعمال لینک"],
  deployment:["Deployment","راه‌اندازی"], deployResult:["Deployment result","نتیجهٔ راه‌اندازی"], provision:["Deploy tunnel","راه‌اندازی تونل"],
  reveal:["Show","نمایش"], mask:["Hide","پنهان کردن"],
  filterStatus:["All statuses","همهٔ وضعیت‌ها"], filterEngine:["All engines","همهٔ هسته‌ها"],
  runningTunnel:["Running services","سرویس‌های فعال"], stoppedTunnel:["Stopped services","سرویس‌های متوقف"], failedTunnel:["Failed services","سرویس‌های ناموفق"],
  configView:["Configuration","پیکربندی"], health:["Health and traffic","سلامت و ترافیک"], details:["Connection details","جزئیات اتصال"],
  controls:["Service controls","کنترل سرویس"], lastProbe:["Latest ping","آخرین پینگ"], runPing:["Run ping","اجرای پینگ"],
  resultsReceiver:["Open managed tunnels","رفتن به تونل‌ها"], waitSetup:["Loading transport settings…","در حال دریافت تنظیمات ترنسپورت…"],
  setupRetry:["Retry","تلاش دوباره"], noSetup:["This transport uses the values above.","این ترنسپورت از تنظیمات بالا استفاده می‌کند."],
  invalidSetup:["Review the required fields and port mappings.","فیلدهای لازم و فوروارد پورت‌ها را بررسی کنید."],
  logsEmpty:["No matching log entries.","گزارش منطبق پیدا نشد."], filterLogs:["Search logs","جست‌وجوی گزارش‌ها"],
  exportLogs:["Download logs","دانلود گزارش‌ها"], clearLogsFilter:["Clear search","پاک کردن جست‌وجو"],
  destruction:["Remove tunnel","حذف تونل"], deleteHintShort:["Remove the configuration and service from this server.","پیکربندی و سرویس از این سرور حذف می‌شوند."],
  routeInterface:["Traffic interface","رابط ترافیک"], ipv6Note:["Enter IPv6 addresses","آدرس‌های IPv6 را وارد کنید"], ipv4Note:["Enter IPv4 addresses","آدرس‌های IPv4 را وارد کنید"],
  endpointIr:["Iran server IP","IP سرور ایران"], endpointForeign:["Foreign server IP","IP سرور خارج"], tunnelName:["Tunnel name","نام تونل"],
  rolesFilter:["Server role","نقش سرور"], trafficNoData:["This engine has no attributable live counter here.","برای این هسته شمارندهٔ ترافیک جداگانه در دسترس نیست."],
  endpointCopy:["Copy endpoint","کپی آدرس اتصال"], errorDeployment:["Open the deployment details for the error.","جزئیات راه‌اندازی را برای دیدن خطا باز کنید."]
});

function controlField(label, input) {
  return make("label",{className:"form-field"},make("span",{},label),input);
}
function selectField(options, value, attributes) {
  const input = make("select",attributes,...options.map(([id,label]) => make("option",{value:id},label)));
  input.value = value;
  return input;
}
function formCard(title, ...body) {
  return make("article",{className:"card form-card"},make("h2",{},title),...body);
}
function formOptions(cards, selected, update, group) {
  return make("div",{className:"choice-grid",role:"group","aria-label":t(group)},cards.map(([id,title,description,icon]) =>
    make("button",{type:"button",className:"choice",title,"aria-pressed":String(selected === id),onclick:() => update(id)},
      make("span",{className:"choice-icon","aria-hidden":"true"},icon),
      make("span",{},make("strong",{},title),description ? make("small",{},description) : null))));
}
function creationData() {
  return {role:state.create.role, ...state.create.draft};
}
async function openCreation() {
  const draft = state.create;
  if (!state.catalog && !state.loadingCatalog) {
    state.loadingCatalog = true;
    renderCreation();
    try {
      const response = await api("/api/tunnel-form");
      if (state.create !== draft) return;
      state.catalog = response.directions;
      state.create.draft.iranIp ||= response.serverIp;
    } catch (error) {
      if (state.create === draft) state.create.error = error.message;
    } finally { if (state.create === draft) state.loadingCatalog = false; }
  }
  renderCreation();
  if (state.catalog && state.create.role === "iran" && !state.create.schema && !state.create.loading) loadSettings();
}
function chooseCreation(changes) {
  const c = state.create, d = c.draft;
  if (Object.hasOwn(changes,"role")) c.role = changes.role;
  else {
    Object.assign(d,changes);
    const engines = state.catalog[d.direction];
    if (!engines.some(item => item.id === d.engine)) d.engine = engines[0].id;
    const engine = engines.find(item => item.id === d.engine);
    if (!engine.transports.some(item => item.id === d.transport)) d.transport = engine.transports[0].id;
    d.values = {};
    d.ports = [];
    c.schema = null;
  }
  c.error = "";
  c.revision++;
  c.loading = false;
  renderCreation();
  if (c.role === "iran") loadSettings();
}
async function loadSettings(partial = false) {
  const c = state.create, draft = c.draft, revision = ++c.revision;
  c.loading = true;
  c.error = "";
  if (partial) renderSettings();
  else renderCreation();
  try {
    const schema = await api("/api/tunnel-form",creationData());
    if (state.create !== c || revision !== c.revision) return;
    c.schema = schema;
    const generated = ["C-Tunnel Subnet Index (1-250)","Iran L2 Tunnel IP","Foreign L2 Tunnel IP","Internal WireGuard Port"];
    for (const field of schema.fields) if (generated.includes(field.id) && !Object.hasOwn(draft.values,field.id)) draft.values[field.id] = field.value;
    if (schema.ports) {
      const allowed = schema.ports.protocols;
      draft.ports = draft.ports.map(item => allowed.includes(item.proto) ? item : {...item,proto:allowed.at(-1)});
    }
  } catch (error) {
    if (state.create === c && revision === c.revision) c.error = error.message;
  } finally {
    if (state.create === c && revision === c.revision) {
      c.loading = false;
      if (partial) renderSettings();
      else renderCreation();
    }
  }
}
function renderCreation() {
  const root = $("creation-root");
  if (!root || state.page !== "create") return;
  const c = state.create, d = c.draft;
  if (!state.catalog) {
    root.replaceChildren(formCard(t("create"),make("p",{className:c.error ? "error" : "muted"},c.error || t("waitSetup")),
      c.error ? button(t("setupRetry"),{onclick:openCreation}) : null));
    return;
  }
  const engines = state.catalog[d.direction], engine = engines.find(item => item.id === d.engine);
  const column = make("div",{className:"form-main"},
    formCard(t("roleSection"),formOptions([
      ["iran",t("iranRole"),t("iranDesc"),"↗"],
      ["foreign",t("foreignRole"),t("foreignDesc"),"⇥"]
    ],c.role,role => chooseCreation({role}),"roleSection")));
  if (c.role === "iran") {
    const needsForeign = c.schema?.requiresForeign ?? d.direction === "direct";
    const family = c.schema?.ipVersion;
    column.append(formCard(t("topology"),formOptions([
      ["reverse",t("reverse"),tr("Iran listens · Foreign connects"),"⇠"],
      ["direct",t("direct"),tr("Foreign listens · Iran connects"),"⇢"]
    ],d.direction,direction => chooseCreation({direction}),"direction"),
    make("div",{className:"field-grid"},
      controlField(t("tunnelName"),make("input",{dir:"ltr",name:"name",value:d.name,placeholder:"edge-tunnel",maxLength:32,
        required:"",pattern:"[A-Za-z0-9_\\-]{1,32}",oninput:event => {d.name = event.target.value; renderCreationSummary();}})),
      controlField(t("endpointIr"),make("input",{dir:"ltr",name:"iranIp",value:d.iranIp,placeholder:family === 6 ? "2001:db8::1" : "192.0.2.1",
        required:"",oninput:event => {d.iranIp = event.target.value;}})),
      needsForeign ? controlField(t("endpointForeign"),make("input",{dir:"ltr",name:"foreignIp",value:d.foreignIp,placeholder:family === 6 ? "2001:db8::2" : "192.0.2.2",
        required:"",oninput:event => {d.foreignIp = event.target.value;}})) : null,
      family ? make("small",{},t(family === 6 ? "ipv6Note" : "ipv4Note")) : null)),
    formCard(t("selectEngine"),make("div",{className:"field-grid"},
      controlField(t("engine"),selectField(engines.map(item => [item.id,item.title]),d.engine,{dir:"ltr",onchange:event => chooseCreation({engine:event.target.value})})),
      controlField(t("transport"),selectField(engine.transports.map(item => [item.id,item.id]),d.transport,{dir:"ltr",onchange:event => chooseCreation({transport:event.target.value})}))),
    state.lang === "en" && engine.transports.find(item => item.id === d.transport)?.description
      ? make("p",{className:"muted"},engine.transports.find(item => item.id === d.transport).description) : null),
    make("div",{id:"dynamic-settings",className:"form-main"}));
  } else {
    column.append(formCard(t("link"),controlField(t("link"),make("textarea",{dir:"ltr",required:"",rows:5,value:d.link,
      placeholder:"kerov://…",spellcheck:"false",oninput:event => {d.link = event.target.value;}})),
      make("p",{className:"muted"},t("trustedLink"))));
  }
  const form = make("form",{className:"creation-layout",onsubmit:submitCreation},column,
    make("aside",{id:"create-summary",className:"creation-sidebar"}));
  root.replaceChildren(form,make("div",{id:"deployment-result",className:"deployment-result"}));
  renderSettings();
  renderCreationSummary();
  renderDeployment();
}
function workingValue(field) {
  return state.create.draft.values[field.id] ?? field.value ?? "";
}
function renderSettings() {
  const target = $("dynamic-settings");
  if (!target) return;
  const c = state.create, d = c.draft, schema = c.schema;
  const focused = document.activeElement;
  const currentField = focused?.dataset?.field;
  if (c.error) {
    target.replaceChildren(formCard(t("advanced"),make("p",{className:"error",role:"alert"},tr(c.error)),
      button(t("setupRetry"),{onclick:() => loadSettings(true)})));
    renderCreationSummary();
    return;
  }
  if (!schema) {
    target.replaceChildren(formCard(t("advanced"),make("p",{className:"muted","aria-live":"polite"},t("waitSetup"))));
    renderCreationSummary();
    return;
  }
  if (c.loading && target.childElementCount) {
    renderCreationSummary();
    return;
  }
  const inputs = schema.fields.map(field => {
    const value = workingValue(field), label = tr(field.label);
    const attributes = {"data-field":field.id};
    if (field.type === "switch") {
      const input = make("input",{...attributes,type:"checkbox",onchange:event => {
        d.values[field.id] = event.target.checked; loadSettings(true);
      }});
      input.checked = Boolean(value);
      return make("label",{className:"switch-row"},make("span",{},label),input,make("i",{"aria-hidden":"true"}));
    }
    if (field.type === "select") {
      return controlField(label,selectField(field.options.map(option => [option.id,tr(option.title)]),value,
        {...attributes,dir:"ltr",onchange:event => {d.values[field.id] = event.target.value; loadSettings(true);}}));
    }
    return controlField(label,make("input",{...attributes,dir:"ltr",value,autocomplete:"off",
      type:field.secret ? "password" : field.type === "number" ? "number" : "text",
      required:field.required ? "" : null,placeholder:field.secret ? t("skip") : "",
      oninput:event => {d.values[field.id] = event.target.value;}}));
  });
  target.replaceChildren(formCard(t("advanced"),inputs.length ? make("div",{className:"field-grid"},inputs) : make("p",{className:"muted"},t("noSetup"))));
  if (schema.ports) target.append(portSection(schema.ports));
  if (currentField) [...target.querySelectorAll("[data-field]")].find(element => element.dataset.field === currentField)?.focus();
  renderCreationSummary();
}
function portSection(settings) {
  const rows = state.create.draft.ports;
  const nextRow = () => ({bind:"",target:"",proto:settings.protocols.at(-1)});
  return formCard(t("forward"),make("p",{className:"muted"},t(settings.default443 ? "defaultForward" : "noForward")),
    ...rows.map((row,index) => make("div",{className:"port-row"},
      controlField(t("entryPort"),make("input",{type:"number",min:1,max:65535,required:"",value:row.bind,dir:"ltr",
        oninput:event => {row.bind = event.target.value;}})),
      controlField(t("targetPort"),make("input",{type:"number",min:1,max:65535,required:"",value:row.target,dir:"ltr",
        oninput:event => {row.target = event.target.value;}})),
      controlField(t("protocol"),selectField(settings.protocols.map(proto => [proto,proto.toUpperCase()]),row.proto,
        {dir:"ltr",onchange:event => {row.proto = event.target.value;}})),
      button("×",{"aria-label":t("removeMapping"),onclick:() => {rows.splice(index,1); renderSettings();}}))),
    button("+ " + t("addMapping"),{disabled:rows.length >= 50 ? "" : null,onclick:() => {
      rows.push(nextRow()); renderSettings();
      $("dynamic-settings").querySelectorAll(".port-row input[type=number]")[2 * (rows.length - 1)]?.focus();
    }}));
}
function renderCreationSummary() {
  const root = $("create-summary");
  if (!root || !state.catalog) return;
  const {role,draft,schema,error,loading,submitting} = state.create;
  const content = [[t("roleSection"),t(role + "Role")]];
  if (role === "iran") content.push([t("name"),draft.name || "—"],[t("direction"),t(draft.direction)],
    [t("engine"),state.catalog[draft.direction].find(item => item.id === draft.engine)?.title],[t("transport"),draft.transport]);
  const locked = submitting || (state.job && !state.job.finished) || (role === "iran" && (!schema || loading || error));
  root.replaceChildren(formCard(t("summary"),make("dl",{className:"detail-list"},content.map(([key,value]) =>
    make("div",{},make("dt",{},key),make("dd",{},make("bdi",{},value))))),
    make("button",{className:"button primary launch",disabled:locked ? "" : null},t(role === "iran" ? "launch" : "applyLink")),
    button(t("back"),{onclick:() => navigate("tunnels")})));
}
async function submitCreation(event) {
  event.preventDefault();
  const c = state.create;
  if ((state.job && !state.job.finished) || c.submitting || (c.role === "iran" && (!c.schema || c.loading))) return;
  const data = creationData();
  data.link = data.link.replace(/\s+/g,"");
  if (data.role === "iran") data.values = Object.fromEntries(c.schema.fields.map(field => [field.id,workingValue(field)]));
  c.submitting = true;
  renderCreationSummary();
  try {
    const {id} = await api("/api/provision",data);
    if (state.create !== c) return;
    c.resultError = "";
    readExistingJob({id,flow:"provision"});
    renderDeployment();
    $("deployment-result")?.scrollIntoView?.({block:"nearest"});
  } catch (error) {
    c.resultError = error.message;
    renderDeployment();
  } finally {
    c.submitting = false;
    renderCreationSummary();
  }
}
function renderDeployment() {
  const root = $("deployment-result");
  if (!root) return;
  const job = state.job?.flow === "provision" ? state.job : null;
  if (!job && !state.create.resultError) { root.replaceChildren(); return; }
  const errors = state.create.resultError || job?.lastError;
  root.replaceChildren(formCard(t("deployResult"),
    job ? make("div",{className:"inline-actions"},tag(t(job.finished ? job.code ? "workflowError" : "workflowDone" : "workflowActive"),
      job.finished && job.code ? "bad" : "good"),job.deployed ? make("strong",{},ltr(job.deployed.name)) : null) : null,
    errors ? make("p",{className:"error",role:"alert"},tr(errors)) : null,
    ...(job?.links || []).filter(item => item.type === "link").map(item => copyLink(item.value,"link")),
    job?.finished ? button(t("resultsReceiver"),{onclick:() => navigate("tunnels")}) : null));
}
function newCreation() {
  return {role:"iran",schema:null,loading:false,revision:0,error:"",submitting:false,resultError:"",
    draft:{direction:"reverse",engine:"dagger",transport:"tcp",name:"",iranIp:"",foreignIp:"",link:"",values:{},ports:[]}};
}

Object.assign(translations, {
  settings:["Settings","تنظیمات"],
  settingsDesc:["Manage the administrator password for this panel.","رمز ورود مدیر پنل را تغییر دهید."],
  changePassword:["Change password","تغییر رمز ورود"],
  currentPassword:["Current password","رمز فعلی"],
  newPassword:["New password","رمز جدید"],
  confirmPassword:["Confirm new password","تکرار رمز جدید"],
  savePassword:["Save password","ذخیرهٔ رمز"],
  passwordRules:["Use 12 to 128 characters. Other sessions will be signed out.","رمز باید ۱۲ تا ۱۲۸ کاراکتر باشد. نشست‌های دیگر از حساب خارج می‌شوند."],
  passwordChanged:["Password updated.","رمز ورود به‌روز شد."],
  "Use a new password between 12 and 128 characters.":["Use a new password between 12 and 128 characters.","رمز جدید باید ۱۲ تا ۱۲۸ کاراکتر باشد."],
  "The new passwords do not match.":["The new passwords do not match.","رمز جدید و تکرار آن یکسان نیستند."],
  "The current password is incorrect.":["The current password is incorrect.","رمز فعلی اشتباه است."],
  "Choose a password different from the current one.":["Choose a password different from the current one.","رمزی متفاوت با رمز فعلی انتخاب کنید."]
});

function clearPasswordSettings() {
  $("password-settings").reset();
  setText("password-message","");
}

$("password-settings").addEventListener("submit", async event => {
  event.preventDefault();
  const form = event.currentTarget;
  const submit = $("save-password");
  const message = $("password-message");
  const {currentPassword,newPassword,confirmation} = Object.fromEntries(new FormData(form));
  const display = (text, error = false) => {
    message.textContent = t(text);
    message.classList.toggle("error",error);
  };
  if ([...newPassword].length < 12 || [...newPassword].length > 128 || !newPassword.trim()) {
    display("Use a new password between 12 and 128 characters.",true);
    return;
  }
  if (newPassword !== confirmation) {
    display("The new passwords do not match.",true);
    return;
  }
  submit.disabled = true;
  state.rotatingPassword = true;
  display("");
  try {
    await api("/api/settings/password",{currentPassword,newPassword,confirmation});
    state.authRevision++;
    clearPasswordSettings();
    display("passwordChanged");
  } catch (error) {
    display(tr(error.message),true);
  } finally {
    state.rotatingPassword = false;
    submit.disabled = false;
  }
});

Object.assign(translations,{
  jumpSearch:["Search pages or tunnels","جست‌وجوی صفحات یا تونل‌ها"],
  noSearchResults:["No matching pages or tunnels.","صفحه یا تونل منطبق پیدا نشد."],
  trafficRange:["Traffic time range","بازهٔ ترافیک"],
  lastWindow:["Last {seconds} seconds","{seconds} ثانیهٔ گذشته"],
  secondsUnit:["s"," ث"],
  now:["Now","اکنون"],
  lastSample:["Last sample","آخرین نمونه"],
  waitingSamples:["Waiting for data","در انتظار داده"]
});
const pageSymbols = {overview:"▥",tunnels:"⇄",bench:"◴",tools:"⌘",cores:"⬡",settings:"⚙",create:"＋"};
const jumpPages = ["overview","tunnels","create","bench","tools","cores","settings"];

function openJumpSearch() {
  if ($("panel").hidden || $("modal").open || $("jump-dialog").open) return;
  $("jump-query").value = "";
  renderJumpResults();
  $("jump-dialog").showModal();
  $("jump-query").focus();
}

function renderJumpResults() {
  const query = $("jump-query").value.trim().toLowerCase();
  const pages = jumpPages.filter(page => (t(page) + " " + translations[page][0]).toLowerCase().includes(query))
    .map(page => [pageSymbols[page],t(page),() => navigate(page)]);
  const tunnels = state.snapshot.tunnels.filter(row => [row.name,row.engine,row.transport].join(" ").toLowerCase().includes(query))
    .slice(0,12).map(row => ["⇄",row.name,() => openTunnel(row.name)]);
  const matches = [...pages,...tunnels];
  $("jump-results").replaceChildren(...(matches.length ? matches.map(([icon,label,select]) =>
    button(make("span",{},make("i",{"aria-hidden":"true"},icon),make("bdi",{},label)),{
      className:"jump-result",onclick:() => {$("jump-dialog").close(); select();}
    })) : [message(t("noSearchResults"))]));
}

$("jump-query").addEventListener("input",renderJumpResults);
$("jump-query").addEventListener("keydown",event => {
  if (event.key === "ArrowDown") { event.preventDefault(); $("jump-results").querySelector("button")?.focus(); }
  if (event.key === "Enter") { event.preventDefault(); $("jump-results").querySelector("button")?.click(); }
});
document.addEventListener("keydown",event => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k" && !$("panel").hidden && !$("modal").open) {
    event.preventDefault();
    openJumpSearch();
  }
});
document.querySelectorAll("[data-range]").forEach(control => control.addEventListener("click",() => {
  state.range = Number(control.dataset.range);
  updateChartRange();
}));

state.authRevision = 0;
state.create = newCreation();
$("sign-in").addEventListener("submit",async event => {
  event.preventDefault();
  const submit = $("login-submit");
  submit.disabled = true;
  try {
    await api("/api/login",{username:$("username").value,password:$("password").value});
    $("password").value = "";
    showPanel();
  } catch (error) {
    setText("login-error",tr(error.message));
  } finally {
    submit.disabled = false;
  }
});

document.addEventListener("click",async event => {
  const control = event.target.closest("[data-act],[data-page],[data-flow]");
  if (!control) return;
  if (control.dataset.page) navigate(control.dataset.page);
  if (control.dataset.flow) openFlow(control.dataset.flow);
  switch (control.dataset.act) {
    case "language":
      state.lang = state.lang === "fa" ? "en" : "fa";
      localStorage.setItem("kerov-language",state.lang);
      updateLanguage();
      updateWorkflowBadge();
      break;
    case "logout":
      try { await api("/api/logout",{}); showLogin(); }
      catch (error) { toast(tr(error.message),true); }
      break;
    case "search": openJumpSearch(); break;
    case "close-search": $("jump-dialog").close(); break;
    case "reveal": {
      $("password").type = $("password").type === "password" ? "text" : "password";
      updatePasswordToggle();
      break;
    }
    case "close": closeModal(); break;
  }
});
$("modal").addEventListener("close",() => {
  $("modal-body").replaceChildren();
});
$("tunnel-search").addEventListener("input",() => renderTunnels(true));
for (const id of ["status-filter","engine-filter"]) $(id).addEventListener("change",() => renderTunnels(true));
new ResizeObserver(() => { if (state.page === "overview") drawChart(); }).observe($("traffic-chart"));
updateLanguage();
api("/api/session").then(showPanel).catch(showLogin);

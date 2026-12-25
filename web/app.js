"use strict";
if(!Array.prototype.at)Object.defineProperty(Array.prototype,"at",{value:function(i){return this[i<0?this.length+i:i];}});
if(!String.prototype.replaceAll)Object.defineProperty(String.prototype,"replaceAll",{value:function(k,v){return this.split(k).join(v);}});
if(typeof Element!=="undefined"&&!Element.prototype.replaceChildren)Element.prototype.replaceChildren=function(...nodes){this.textContent="";this.append(...nodes);};
if(!AbortSignal.timeout)AbortSignal.timeout=ms=>{const c=new AbortController();setTimeout(()=>c.abort(),ms);return c.signal;};

const translations = {
  advConfiguration:["Configuration","پیکربندی"],advDoctorPath:["Server tools / Doctor","ابزار سرور / پزشک"],advServerDoctor:["Server Doctor","پزشک سرور"],advComparison:["Comparison metrics","شاخص‌های مقایسه"],advDiff:["Δ vs. best","اختلاف با برترین"],advRatio:["Best / worst","برترین / ضعیف‌ترین"],advArchives:["encrypted","رمزگذاری‌شده"],advBackups:["Backups","نسخه‌های پشتیبان"],advPlatform:["Installed platform","سیستم‌عامل نصب‌شده"],advHealthy:["Healthy","سالم"],advNeedsReview:["Review","نیازمند بررسی"],advChecklist:["Diagnostic checklist","چک‌لیست تشخیص"],advRecordedCheck:["Last completed check","آخرین بررسی انجام‌شده"],advLocalUsage:["Current local usage","مصرف فعلی سرور"],advAvailable:["available","آزاد"],
  advDoctorReady:["Awaiting diagnostics","در انتظار بررسی"],advDoctorReadyHint:["Run local checks to populate the hardware diagram and service checklist.","برای نمایش اطلاعات در نمودار سخت‌افزار و چک‌لیست سرویس‌ها، بررسی محلی را اجرا کنید."],
  advRoutingFabric:["Load Balancer Settings","ساختار مسیریابی"],advRoutingHint:["Configured entry and measured route state","مسیر ورودی و وضعیت اندازه‌گیری‌شدهٔ مسیرها"],advIngress:["Ingress","ورودی"],
  advRouteTable:["Route table","جدول مسیرها"],advMoreRoutes:["additional routes below","مسیر دیگر در پایین"],

  advRaceTitle:["SMART BENCHMARK","بنچمارک هوشمند"],advSamples:["Sample","نمونه"],advLastRun:["Last run","آخرین اجرا"],advRunning:["Live test","تست زنده"],advTransport:["Transport","انتقال"],advDirection:["Direction","جهت"],advObserved:["Observed samples","نمونه‌های ثبت‌شده"],advServers:["Servers","سرورها"],advRoutePolicy:["Traffic policy","سیاست ترافیک"],advReviewWarnings:["Review warnings","بازبینی هشدارها"],
  advRacePlot:["Measured throughput lanes with sample-order axis","مسیرهای سرعت اندازه‌گیری‌شده بر حسب ترتیب نمونه"],advSampleOrder:["Recorded sample order (per engine)","ترتیب نمونهٔ ثبت‌شده (هر هسته)"],
  advSessionMeasured:["REAL-TIME ENGINE THROUGHPUT RACE · OBSERVED SAMPLES","نشست جاری · فقط نمونه‌های مشاهده‌شده"],advSessionResults:["Completed session · recorded samples","نشست کامل‌شده · نمونه‌های ثبت‌شده"],
  advHistoric:["Saved measurements","اندازه‌گیری‌های ثبت‌شده"],advHistoricHint:["Historical saved winners and measurements, not live traffic","برندگان و اندازه‌گیری‌های تاریخی، نه ترافیک زنده"],
  advNoSamples:["No throughput samples yet","هنوز نمونهٔ سرعتی در دسترس نیست"],advRaceEmptyHint:["Measurements appear here when the test returns them.","پس از دریافت نتایج تست، اندازه‌گیری‌ها در اینجا ظاهر می‌شوند."],
  advActiveTest:["Active test","تست فعال"],advLatestRanking:["Results & ranking (measured)","آخرین مقادیر اندازه‌گیری‌شده"],advHistoricRanking:["Latest saved values (different runs)","آخرین مقادیر ذخیره‌شده (تست‌های متفاوت)"],
  advBestSample:["Highest sample","بیشترین نمونه"],advAverageRTT:["Mean RTT","میانگین پینگ"],advAverageLoss:["Mean loss","میانگین افت"],
  advRaceNote:["Lanes use the same Mbps scale at projected zero planes and their own recorded sample sequences. Ranking compares throughput, not Kerov’s official winner selection.","مسیرها مقیاس یکسان سرعت دارند و بر اساس ترتیب نمونه‌های ثبت‌شدهٔ خود نمایش داده می‌شوند. رتبه‌بندی فقط مقایسهٔ سرعت است و برندهٔ رسمی Kerov را تعیین نمی‌کند."],

  auditTitle:["Security audit","گزارش امنیتی"], auditHint:["Recent management events; secrets are never displayed.","رویدادهای اخیر مدیریت؛ اطلاعات محرمانه نمایش داده نمی‌شوند."],
  auditUnavailable:["Audit storage is currently unavailable.","ذخیره‌سازی گزارش امنیتی در دسترس نیست."], auditEmpty:["No recorded security events.","رویداد امنیتی ثبت نشده است."],
  auditActor:["Account","حساب"], auditAction:["Action","عملیات"], auditOutcome:["Result","نتیجه"], auditCode:["Status code","کد وضعیت"],
  otpOn:["2FA enabled","ورود دومرحله‌ای فعال"], otpOff:["2FA disabled","ورود دومرحله‌ای غیرفعال"], otpUnknown:["2FA status unavailable","وضعیت ورود دومرحله‌ای نامشخص"],
  otpAdmin:["Administrator","مدیر"], doctor:["Doctor","پزشک سیستم"], doctorHint:["Read-only checks of local platform, dependencies, cores, resources and services.","بررسی فقط‌خواندنی سیستم، وابستگی‌ها، هسته‌ها، منابع و سرویس‌های محلی."],
  doctorRun:["Run diagnostics","اجرای بررسی"], doctorLoading:["Checking this server…","در حال بررسی سرور…"], doctorSupport:["Platform","سیستم"], doctorSupported:["Supported","پشتیبانی‌شده"],
  doctorUnsupported:["Unsupported","پشتیبانی‌نشده"], doctorDeps:["Dependencies","وابستگی‌ها"], doctorServices:["Services","سرویس‌ها"], doctorReason:["Reason","علت"],
  doctorRestarts:["Restarts","راه‌اندازی‌های مجدد"], doctorCpuTime:["CPU time","زمان پردازنده"], doctorConfig:["Configuration","پیکربندی"],
  doctorOptional:["Optional","اختیاری"], doctorRequired:["Required","ضروری"], doctorMissing:["Missing","موجود نیست"], doctorPresent:["Available","موجود"],
  doctorNoIssues:["No warnings reported.","هشداری گزارش نشده است."], doctorEncBackups:["Encrypted backups","پشتیبان‌های رمزگذاری‌شده"], doctorLegacyBackups:["Legacy backups","پشتیبان‌های قدیمی"],
  fleetOther:["Other","سایر"],

  scopeTitle:["Tunnel permissions","دسترسی به تونل‌ها"],scopeEmpty:["Add accounts in CLI 09 → 6.","حساب جدید را از CLI در منوی ۰۹ و سپس ۶ بسازید."],
  future:["All current and future tunnels","همهٔ تونل‌های فعلی و آینده"],scopeSave:["Save and end sessions","ذخیره و خروج از نشست‌ها"],
  scopeAsk:["Change access and sign everyone out?","دسترسی تغییر کند و همه از حساب خارج شوند؟"],
  notifications:["Notifications","اعلان‌ها"],markRead:["Mark all as read","خواندم"],removed:["Removed","حذف شد"],
  printPDF:["Print / Save PDF","چاپ یا ذخیرهٔ PDF"],sampleCount:["Samples","نمونه‌ها"],
  checkCores:["Recheck binaries","بررسی مجدد هسته‌ها"],csvInventory:["Export CSV","خروجی CSV"],
  reportFresh:["Recent check","بررسی اخیر"],reportStale:["No recent check","بررسی اخیر موجود نیست"],
  matched:["Bundle verified","مطابق بسته"],different:["Different build","ساخت متفاوت"],unknownBuild:["Version unavailable","نسخه نامشخص"],
  severity:["Log level","سطح لاگ"],any:["All levels","همهٔ سطوح"],errors:["Errors","خطاها"],warnings:["Warnings","هشدارها"],otherLines:["Other lines","سایر خطوط"],
  saveFiltered:["Save matches","ذخیرهٔ نتایج"],logExample:["Search e.g. tcp -retry","جست‌وجو مثل tcp -retry"],
  resetZoom:["Reset zoom","اندازهٔ اصلی"],zoomIn:["Zoom in","بزرگ‌نمایی"],zoomOut:["Zoom out","کوچک‌نمایی"],
  age:["Report age","عمر گزارش"],checked:["Checked","بررسی‌شده"],records:["Saved winners","برندگان ثبت‌شده"],lastWinner:["Last winner","آخرین برنده"],
  udpReady:["UDP healthy","مسیر سالم UDP"],tcpReady:["TCP healthy","مسیر سالم TCP"],drainCount:["Draining","در حال تخلیه"],
  measurePeak:["Peak sample","اوج نمونه"],measureMean:["Mean sample","میانگین نمونه"],
  "Raw lanes (1–8)":["Raw lanes (1–8)","تعداد مسیرهای خام (۱ تا ۸)"],
  "Raw reliability":["Raw reliability","پروتکل بازیابی بسته در مسیر خام"],

  "Tunnel port between servers":["Tunnel port between servers","پورت ارتباط بین دو سرور"],
  "Parallel lanes (1–16)":["Parallel lanes (1–16)","تعداد مسیرهای موازی (۱ تا ۱۶)"],
  "Resume TCP streams after lane loss?":["Resume TCP streams after lane loss","ادامهٔ اتصال‌های TCP پس از قطع مسیر"],

  tailscale:["Tailscale","Tailscale"],
  tailscaleDesc:["Connect this server to a Tailnet and forward TCP or UDP to a peer.","اتصال سرور به Tailnet و فوروارد TCP یا UDP به سرور مقابل."],
  tsRefresh:["Refresh status","به‌روزرسانی وضعیت"],
  tsSetup:["Install or connect","نصب یا اتصال"],
  tsHelp:["Run setup on both servers and approve them in the same Tailnet. Create forwards on the entry server only. The destination service must accept connections at its Tailnet IP.",
    "روی هر دو سرور راه‌اندازی را بزن و ورودشان را به یک Tailnet تأیید کن. فوروارد فقط روی سرور ورودی ساخته می‌شود. سرویس مقصد باید روی IP تیل‌اسکیل اتصال بپذیرد."],
  tsForward:["Create entry forward","ساخت فوروارد روی سرور ورودی"],
  tsName:["Forward name","نام فوروارد"],
  tsPeer:["Destination Tailnet IPv4","IPv4 تیل‌اسکیل مقصد"],
  tsListener:["Listener exposure","دسترسی به پورت ورودی"],
  tsLocal:["Loopback for load balancing","محلی برای توزیع بار"],
  tsPublic:["Public IPv4","عمومی روی IPv4"],
  tsLogin:["Approve server in Tailscale","تأیید سرور در Tailscale"],
  tsBusy:["Tailscale is working…","عملیات Tailscale در حال اجراست…"],
  tsAdd:["Add forwarding rule","افزودن قانون فوروارد"],
  tsBind:["Local port","پورت ورودی"],
  tsTarget:["Destination port","پورت مقصد"],
  tsProto:["Protocol","پروتکل"],
  tsApply:["Create this forward on the entry server?","فوروارد روی این سرور ورودی ساخته شود؟"],
  tsPublicApply:["This port is configured to accept public IPv4 connections. Continue?","این پورت برای دریافت اتصال عمومی IPv4 تنظیم شده. ادامه می‌دهی؟"],
  tsLocalEdit:["Edit this forward on the entry server. Changes can restart the listener.","فوروارد را روی همین سرور ورودی ویرایش کن. اعمال تغییرات ممکن است ورودی را راه‌اندازی مجدد کند."],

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
  backup:["Create backup","ساخت پشتیبان"], backupDesc:["Save a signed local backup of Kerov’s configuration and managed units. Use the CLI for encrypted portable backups.","پشتیبان امضاشدهٔ محلی از پیکربندی و سرویس‌ها؛ برای پشتیبان رمزگذاری‌شده و قابل انتقال از CLI استفاده کنید."],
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
  "The operation timed out. Check the service logs and retry.":"مهلت عملیات تمام شد. گزارش‌های سرویس رو بررسی و دوباره تلاش کن.",
  "The operation ended before it could finish. Check the other server if this operation uses pairing.":"عملیات نیمه‌تمام موند. اگر عملیات به جفت‌سازی نیاز داره، وضعیت سرور مقابل رو بررسی کن.",
  "The operation could not finish.":"عملیات کامل نشد.",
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

Object.assign(translations,{
  otpLabel:["Two-factor code, if enabled for your account","کد دومرحله‌ای، در صورت فعال بودن برای حساب شما"],
  operatorLabel:["Operator · Service controls","اپراتور · کنترل سرویس‌ها"],
  arrange:["Arrange dashboard cards","چیدمان کارت‌های داشبورد"],
  restoreOrder:["Restore default order","بازگشت به چیدمان اولیه"],
  moveUp:["Move up","انتقال به بالا"],moveDown:["Move down","انتقال به پایین"],
  archiveTitle:["Daily server averages · UTC","میانگین روزانهٔ سرور · UTC"],
  csvDaily:["Daily CSV","فایل CSV روزانه"],seven:["7 days","۷ روز"],thirty:["30 days","۳۰ روز"],yearSpan:["365 days","۳۶۵ روز"],
  sampledDays:["Days with samples","روزهای دارای نمونه"],archiveError:["Unable to save history","ذخیرهٔ تاریخچه ناموفق بود"],
  missingDays:["Days without samples","روزهای بدون نمونه"],
  viewerLabel:["Read-only access","دسترسی فقط برای مشاهده"],
  sortName:["Name","نام"],sortBy:["Sort tunnels","ترتیب تونل‌ها"],sortTraffic:["Highest traffic","بیشترین ترافیک"],sortFailed:["Failures first","خرابی‌ها در ابتدا"],
  pagePrev:["Previous page","صفحهٔ قبل"],pageNext:["Next page","صفحهٔ بعد"],
  pickVisible:["Select visible","انتخاب موارد نمایش‌داده‌شده"],clearPicked:["Clear selection","لغو انتخاب"],picked:["selected","انتخاب‌شده"],
  batchAsk:["Apply this action to the listed tunnels? Active sessions may disconnect.","عملیات روی این تونل‌ها انجام شود؟ ممکن است ارتباط کاربران قطع شود."],
  batchOK:["Completed","انجام شد"],batchFail:["Failed","ناموفق"],batchSkip:["Skipped","انجام نشد"],
  windowLive:["Live · 2 min","زنده · ۲ دقیقه"],windowHour:["1 hour","۱ ساعت"],windowSix:["6 hours","۶ ساعت"],windowDay:["24 hours","۲۴ ساعت"],
  minuteHint:["Recorded minute averages","میانگین‌های دقیقه‌ای ثبت‌شده"],
  volumeReport:["Measured traffic by tunnel","مصرف ثبت‌شدهٔ هر تونل"],changes:["Service events","رویدادهای سرویس"],
  changesHint:["Up to 80 recent changes since panel startup","تا ۸۰ تغییر اخیر از زمان شروع پنل"],
  noEvents:["No recent changes","تغییری ثبت نشده است"],exportCSV:["Export CSV","دریافت CSV"],
  searchResults:["Filter by date, peer or transport","جست‌وجوی تاریخ، سرور یا ترنسپورت"],
  displayTitle:["Appearance & dashboard","ظاهر و داشبورد"],localDisplay:["Saved in this browser","تنظیمات در همین مرورگر ذخیره می‌شود."],
  engineCount:["engines","موتور"],teal:["Ember & ice blue","نارنجی و آبی یخی"],testShort:["Test","تست"],moreNav:["More","بیشتر"],commandStatus:["Tunnel status (active / stopped / failed)","وضعیت تونل‌ها (فعال / متوقف / خطا)"],accentLabel:["Color","رنگ"],copper:["Copper","مسی"],wine:["Velvet red","زرشکی مخملی"],jade:["Jade","یشمی"],sky:["Sky","آبی آسمانی"],
  fontSize:["Text size","اندازهٔ متن"],fontFace:["Typeface","فونت"],systemFont:["Device default","پیش‌فرض دستگاه"],
  pollLabel:["Refresh interval","فاصلهٔ به‌روزرسانی"],resourcesLabel:["Server resources","منابع سرور"],motionLabel:["Reduce motion","کاهش حرکت"],
  resetDisplay:["Reset appearance","بازنشانی ظاهر"],accountTitle:["Panel access","دسترسی پنل"],
  accountHint:["Manage users and per-account two-factor login via CLI Web Panel → Users & two-factor login. Tunnel names define scope. Server statistics are shared.","مدیریت کاربران و ورود دومرحله‌ای هر حساب از منوی CLI پنل وب، بخش کاربران و ورود دومرحله‌ای. دسترسی بر اساس نام تونل است؛ آمار کلی سرور مشترک است."],
  serviceAlerts:["Services needing attention","سرویس‌های نیازمند بررسی"],hold:["Resume updates","ادامهٔ به‌روزرسانی"],
  historyCount:["Saved results","نتایج ذخیره‌شده"],testRounds:["Rounds","دورها"],unknown:["Unknown","نامشخص"],
  rateHint:["Shown rates are samples. Missing counters are marked with a dash.","اعداد، نمونه‌های ثبت‌شده هستند. خط تیره یعنی داده‌ای در دسترس نیست."]
});
Object.assign(translations,{
  referenceThroughput:["Throughput","توان عملیاتی"],referenceLatency:["Latency","تأخیر"],referenceTunnel:["Tunnel","تونل"],referenceDetails:["Details","جزئیات"],referencePort:["Port","پورت"],totalDownload:["Total download","مجموع دانلود"],totalUpload:["Total upload","مجموع آپلود"],mobileOverviewHint:["Tunnels, traffic and network health at a glance","تونل‌ها، ترافیک و سلامت شبکه در یک نگاه"],bandwidth:["Bandwidth","پهنای باند"],networkCapacity:["Network","شبکه"],capacityUnavailable:["Capacity not reported","ظرفیت گزارش نشده"],navControls:["Panel controls","کنترل‌های پنل"],rosterRoute:["Route","مسیر"],rosterTraffic:["Traffic","ترافیک"],rosterTitle:["Tunnels","تونل‌ها"],rosterHint:["Create, manage, and monitor secure network tunnels.","ساخت، مدیریت و نظارت بر تونل‌های امن شبکه"],brandCaption:["Tunnel Manager","مدیریت تونل"],mobileBrandCaption:["Network Tunnel Manager","مدیریت تونل شبکه"],navTests:["Tests","تست‌ها"],navTools:["Tools","ابزارها"],
  tunnelDetailsTitle:["Tunnel Details","جزئیات تونل"],createShort:["Create","ایجاد"],reportsShort:["Reports","گزارش‌ها"],networkOverview:["Network Overview","نمای کلی شبکه"],
  liveTopology:["Live tunnel topology","توپولوژی زنده تونل‌ها"],nodesOnline:["Nodes online","گره‌های متصل"],issues:["Issues","ایرادات"],
  bandwidthFlow:["Bandwidth Flow","جریان پهنای باند"],serverCapacity:["Server Capacity","ظرفیت سرور"],
  topologySearch:["Search a tunnel or page…","جستجوی تونل یا صفحه…"],serviceRoster:["Service roster","فهرست سرویس‌ها"],
  entRXTotal:["Total RX (in)","کل دریافت"],entTXTotal:["Total TX (out)","کل ارسال"],entTrafficRTT:["Traffic & RTT","ترافیک و تأخیر"],entLatestRTT:["Latest RTT","آخرین تأخیر"],entTopology:["Topology","نقشهٔ شبکه"],
  entManageTunnel:["Manage","مدیریت"],entTestRoute:["Test route","تست مسیر"],
  entAverageRTT:["Avg. RTT","میانگین تأخیر"],entLiveBandwidth:["Bandwidth (live)","پهنای باند زنده"],entLastChange:["Last change","آخرین تغییر"],entTunnelDetails:["Tunnel details","جزئیات تونل"],entEndpointsPorts:["Endpoints & ports","مقصدها و پورت‌ها"],
  entFabric:["Network fabric","نمای شبکه"],entFabricHint:["Live tunnel topology, measured traffic and service status","نقشهٔ زندهٔ تونل‌ها، ترافیک اندازه‌گیری‌شده و وضعیت سرویس"],
  entActiveTunnels:["Active tunnels","تونل‌های فعال"],entMedianRTT:["Median RTT","میانهٔ تأخیر"],entRecentEvents:["Recent events","رویدادهای اخیر"],
  entLocal:["Local host","سرور محلی"],entEngines:["Tunnel engines","موتورهای تونل"],entEndpoints:["Endpoints","مقصدها"],entEndpoint:["Remote endpoint","آدرس مقصد"],entLinkLayer:["Transport","ترنسپورت"],
  entRouteLightHint:["Moving route lights represent active services, not measured packets. Traffic rates use actual samples.","نور متحرک نشانگر فعال بودن سرویس است، نه عبور بستهٔ واقعی. نرخ ترافیک از نمونهٔ واقعی است."],entRouteView:["Route visualization","نمای مسیر"],entSelected:["Selected","انتخاب‌شده"],entMeasured:["Measured traffic","ترافیک اندازه‌گیری‌شده"],
  entOpenDetails:["Open details","نمایش جزئیات"],entLocalPort:["Listen port","پورت شنود"],entHealth:["Service health","سلامت سرویس"],
  topologyCore:["KEROV Core","هستهٔ KEROV"],routeOnline:["Route online","مسیر متصل"],remoteSite:["Remote site","مقصد"],
  createFourSteps:["Set up a secure network tunnel for traffic forwarding, access, or service exposure.","راه‌اندازی تونل امن شبکه برای فوروارد ترافیک، دسترسی یا ارائهٔ سرویس."],
  serviceChanged:["This tunnel changed. Review the current status before using service controls.","این تونل تغییر کرده است. قبل از کنترل سرویس وضعیت فعلی را بررسی کنید."]
});
const viewerPages=["overview","statistics","settings"];
const chosen=new Set();
let visibleNames=[], working=false, timeline={samples:[],events:[]}, lastTimeline=0, fetchingTimeline=false;
const prefDefaults={accent:"teal",size:"regular",face:"vazir",poll:"2400",flow:true,recent:true,resources:true,motion:false};
const displayPrefs={...prefDefaults};
function applyDisplay(redraw=true){
  const root=document.documentElement;
  for(const key of ["accent","size","face","motion"]) root.dataset[key]=String(displayPrefs[key]);
  $("gauges").hidden=!displayPrefs.resources;
  document.querySelector(".flow-card").hidden=!displayPrefs.flow;
  document.querySelector(".overview-lead").classList.toggle("without-flow",!displayPrefs.flow);
  document.querySelector(".overview-table-card").hidden=!displayPrefs.recent;
  palette.clear();
  syncLiveMotion();
  if(redraw) drawLivePage();
}
function syncPrefs(data){
  for(const [key,fallback] of Object.entries(prefDefaults)){
    const control=$("pref-"+key);
    if(typeof fallback==="boolean"){
      control.checked=displayPrefs[key]=typeof data?.[key]==="boolean"?data[key]:fallback;
    }else{
      control.value=displayPrefs[key]=Array.from(control.options).some(opt=>opt.value===data?.[key])?data[key]:fallback;
    }
  }
}
function saveDisplay(){
  try{localStorage.setItem("kerov-display-v2",JSON.stringify(displayPrefs));}catch{}
  applyDisplay();
}
function eventClock(epoch){
  return Number.isFinite(epoch) ? new Date(epoch*1000).toLocaleString(state.lang,{month:"short",day:"numeric",hour:"2-digit",minute:"2-digit"}) : "—";
}
function renderAlerts(){
  const issues=state.snapshot.tunnels.filter(row=>["failed","unknown"].includes(row.status));
  const incident=$("incident-details");incident.hidden=!issues.length;
  setText("incident-summary",t("serviceAlerts")+" · "+num(issues.length));
  if(incident.dataset.initialized!=="true"){incident.dataset.initialized="true";incident.open=typeof matchMedia!=="function"||!matchMedia("(max-width:850px)").matches;}
  $("alerts").hidden=!issues.length;
  $("alerts").replaceChildren(make("strong",{},t("serviceAlerts")+" · "+num(issues.length)),
    ...issues.slice(0,4).map(row=>state.viewer?ltr(row.name):button(row.name,{onclick:()=>openTunnel(row.name)})));
}
let lastNotice=0;
async function readTimeline(){
  const wantsArchive=state.page==="statistics"||(state.page==="overview"&&state.range>300);
  // Archive is minute-resolution history; don't re-download up to a day of
  // samples every 12 s. Keep small service notices on the original cadence.
  const full=wantsArchive&&Date.now()-lastTimeline>=60000;
  if(fetchingTimeline || !full&&Date.now()-lastNotice<12000 || $("panel").hidden )return;
  fetchingTimeline=true;
  const revision=state.authRevision;
  try{
    const next=await api(full?"/api/timeline":"/api/notices");
    if(revision!==state.authRevision)return;
    timeline=full?next:{...timeline,events:next.events||[]};lastNotice=Date.now();if(full)lastTimeline=lastNotice;showNotices();
    if(state.page==="overview"){renderEnterpriseEvents();if(full)updateChartRange();}
    if(state.page==="statistics"&&full)renderStatistics();
  }catch(error){if(revision===state.authRevision){lastNotice=Date.now();if(full)lastTimeline=lastNotice;toast(tr(error.message),true);}}
  finally{fetchingTimeline=false;}
}
function reportRows(){
  return state.snapshot.tunnels.map(row=>[row.name,...["today","thisMonth","total"].map(key=>sumTraffic(row.traffic?.[key]))]);
}
function renderReports(){
  const items=reportRows();
  const key=JSON.stringify([state.lang,items,timeline.events]);
  if(key===state.reportKey)return;
  state.reportKey=key;
  $("volume-report").replaceChildren(items.length?table(["name","trafficToday","trafficMonth","trafficTotal"].map(t),
    items.map(([name,...values])=>[ltr(name),...values.map(v=>ltr(volume(v)))])):message(t("noTunnels")));
  $("changes").replaceChildren(...(timeline.events.length?timeline.events.map(item=>make("div",{className:"event-entry"},
    make("time",{},eventClock(item.at)),ltr(item.name),make("div",{},item.before?serviceStatus(item.before):null," → ",item.status==="removed"?t("removed"):serviceStatus(item.status)))):[message(t("noEvents"))]));
}
function csvText(rows){
  return rows.map(row=>row.map(value=>{
    let s=String(value??"");
    if(/^\s*[=+@-]/.test(s))s="'"+s;
    return '"'+s.replaceAll('"','""')+'"';
  }).join(",")).join("\r\n");
}
function exportRows(name,rows){
  const url=URL.createObjectURL(new Blob(["\uFEFF",csvText(rows)],{type:"text/csv;charset=utf-8"}));
  const link=make("a",{href:url,download:name+".csv"});
  link.click();setTimeout(()=>URL.revokeObjectURL(url),1500);
}
function historyRows(){
  const query=$("history-search").value.trim().toLowerCase();
  return state.history.map(record=>{
    const m=record.winner||record.measurement||{};
    return [record.ts,record.foreign_ip,record.mode,m.engine,m.transport,m.mbps,m.ul_mbps,m.rtt,m.p95,m.loss,m.rounds??1];
  }).filter(r=>r.slice(0,5).join(" ").toLowerCase().includes(query));
}
function updateBatch(){
  $("pick-count").textContent=chosen.size?num(chosen.size)+" "+t("picked"):"";
  $("batch-actions").hidden=!chosen.size;
  $("select-visible").disabled=working||!visibleNames.length;
  document.querySelectorAll("[data-pick]").forEach(c=>{c.checked=chosen.has(c.dataset.pick);c.disabled=working;});
  document.querySelectorAll("#batch-actions button").forEach(c=>c.disabled=working);
}
async function batchAction(action){
  if(working||!chosen.size||state.viewer||!["start","stop","restart"].includes(action))return;
  const names=[...chosen], rev=state.authRevision;
  if(!confirm([t("batchAsk"),t(action),...names].join("\n")))return;
  working=true;updateBatch();
  const target=$("batch-result");target.replaceChildren();
  try{
    for(const name of names){
      if(rev!==state.authRevision)break;
      const r=state.snapshot.tunnels.find(row=>row.name===name);
      if(!r || r.engine==="manual-ip" || (action==="restart" && r.status!=="active") ||
         (action==="start" && r.status==="active") || (action==="stop" && r.status==="inactive")){
        target.append(make("p",{},ltr(name)," · "+t("batchSkip")));chosen.delete(name);continue;
      }
      try{
        await api("/api/tunnel/"+encodeURIComponent(name)+"/"+action,{});
        if(rev!==state.authRevision)break;
        target.append(make("p",{},ltr(name)," · "+t("batchOK")));chosen.delete(name);
      }catch(error){
        if(rev!==state.authRevision)break;
        target.append(make("p",{className:"error"},ltr(name)," · "+tr(error.message)));
        if(error.status===409||error.status===401)break;
      }
    }
  }finally{working=false;updateBatch();if(rev===state.authRevision)poll();}
}
function initDisplay(){
  try{const saved=JSON.parse(localStorage.getItem("kerov-display-v2"));if(saved?.accent==="copper"&&!localStorage.getItem("kerov-palette-v3"))saved.accent="teal";syncPrefs(saved);localStorage.setItem("kerov-palette-v3","1");localStorage.setItem("kerov-display-v2",JSON.stringify(displayPrefs));}catch{syncPrefs({});}
  for(const key of Object.keys(prefDefaults)){
    const control=$("pref-"+key);
    control.addEventListener("change",()=>{displayPrefs[key]=control.type==="checkbox"?control.checked:control.value;saveDisplay();});
  }
  $("reset-display").onclick=()=>{syncPrefs({});saveDisplay();};
  $("history-search").oninput=renderHistory;
  $("download-history").onclick=()=>exportRows("kerov-results",[["time","peer","mode","engine","transport","down_Mbps","up_Mbps","RTT_ms","P95_ms","echo_loss_pct","rounds"],...historyRows()]);
  $("download-report").onclick=()=>exportRows("kerov-traffic",[["name","today_bytes","month_bytes","observed_bytes"],...reportRows()]);
  $("stats-period").onchange=renderStatistics;
  $("tunnel-prev").onclick=()=>{state.pageIndex--;renderTunnels(true);};
  $("tunnel-next").onclick=()=>{state.pageIndex++;renderTunnels(true);};
  $("sort-by").onchange=()=>renderTunnels(true);
  $("select-visible").onclick=()=>{visibleNames.forEach(name=>chosen.add(name));updateBatch();};
  $("unpick").onclick=()=>{chosen.clear();updateBatch();};
  document.querySelectorAll("[data-batch]").forEach(control=>control.onclick=()=>batchAction(control.dataset.batch));
  applyDisplay(false);
}

const $ = id => document.getElementById(id);
const state = {lang: localStorage.getItem("kerov-language") === "en" ? "en" : "fa", live:true, page:"overview", samples:[], range:300,
  snapshot:{metrics:{},tunnels:[]}, tunnelSeries:new Map(), tunnelPings:new Map(), history:[], cores:{}, job:null, tunnel:null, status:"loading", tableKey:""};
const shown = value => value == null || value === "" ? "—" : value;
const joined = (sep,...values) => values.map(shown).join(sep);
// Native DOM methods stringify null; optional view nodes must be filtered out.
const present = items => items.filter(item => item != null);
const replace = (node,...items) => node.replaceChildren(...present(items));
const t = key => translations[key]?.[state.lang === "fa" ? 1 : 0] ?? shown(key);
const tr = text => state.lang === "fa" ? persianPrompts.get(text) ?? shown(text) : shown(text);
const numberFormats=new Map();
function numberFormat(lang,digits) {
  const key=lang+":"+digits;
  if(!numberFormats.has(key))numberFormats.set(key,new Intl.NumberFormat(lang,{maximumFractionDigits:digits}));
  return numberFormats.get(key);
}
const num = (value, digits = 0) => Number.isFinite(value)
  ? numberFormat(state.lang,digits).format(value) : "—";
const rate = value => num(value, value < 1 ? 3 : 1);
const displayNumber = (value, digits = 1) => Number.isFinite(value)
  ? numberFormat("en-US",digits).format(value) : "—";
const ltr = value => make("bdi", {dir:"ltr"}, shown(value));
const setText = (id, value) => { const node = $(id); value=shown(value); if (node.textContent !== String(value)) node.textContent = value; };

function make(tag, attributes = {}, ...children) {
  const element = document.createElement(tag);
  for (const [key, value] of Object.entries(attributes)) {
    if (key === "className") element.className = value;
    else if (key === "value") element.value = value ?? "";
    else if (key.startsWith("on")) { if (typeof value === "function") element.addEventListener(key.slice(2), value); }
    else if (value !== null && value !== undefined) element.setAttribute(key, value);
  }
  element.append(...present(children.flat()));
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
  const budget = path === "/api/doctor" ? 65000 : path === "/api/direct-multitunnel" ? 270000 :
    path === "/api/tailscale" && data?.action === "setup" ? 290000 :
    path === "/api/tailscale" && data?.action === "forward" ? 65000 :
    path.endsWith("/overal-studio") && data?.mode === "certificate" ? 210000 :
    path === "/api/balance" && ["restart","rebind","edit"].includes(data?.action) ? 130000 :
    (path.endsWith("/ports") && data?.newPort || path.endsWith("/edit") && (data?.configuration || data?.link)) ? 180000 : path.startsWith("/api/balance") || path.startsWith("/api/tunnel/") ? 65000 : 15000;
  const options = {cache:"no-store",signal:AbortSignal.timeout(budget)};
  if (data !== undefined) Object.assign(options, {method:"POST",
    headers:{"Content-Type":"application/json","X-Kerov-Request":"1"}, body:JSON.stringify(data)});
  let response;
  try { response = await fetch(path, options); }
  catch (error) {
    if (error.name === "TimeoutError" || error.name === "AbortError") throw new Error(t("requestTimeout"));
    throw new Error(state.lang==="fa"?"ارتباط با پنل قطع شد. اتصال و وضعیت سرویس را بررسی کنید.":"Panel unavailable. Check the connection and service status.");
  }
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && path !== "/api/login" &&
        revision === state.authRevision && (path === "/api/settings/password" || !state.rotatingPassword)) showLogin();
    const fa={403:"این حساب مجوز این عملیات را ندارد.",409:"وضعیت تغییر کرده یا عملیات دیگری در جریان است. صفحه را تازه کنید.",429:"درخواست‌های زیاد. کمی بعد دوباره امتحان کنید.",504:t("requestTimeout")};
    const error = new Error((state.lang==="fa"&&fa[response.status]) || body?.error || response.statusText || t("requestTimeout"));
    error.status = response.status;
    throw error;
  }
  if (revision !== state.authRevision) throw new Error(t("lostProgress"));
  if (!body) throw new Error(t("lostProgress"));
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
    element.textContent = element.closest?.(".shell-header") ? (state.lang==="fa"?"FA":"EN") : state.lang === "fa" ? "English" : "فارسی";
  });
  drawOrder();paintIcons();groupControls();
  renderPanelPolicySummary();
  renderPageHeader();
  if (state.page === "statistics") renderStatistics();
  if (state.page === "settings"&&!state.viewer){if(state.auditData)renderAudit(state.auditData);if(state.otpData)renderOtpStatus(state.otpData);}
  if (state.page === "tools"&&!state.viewer&&state.doctorData)renderDoctor(state.doctorData);
  if (state.page === "speed") {
    updateSpeedChoices(true);
    if (state.job?.flow === "managed") renderWorkflow(true);
    else renderSpeedMeter();
  }
  updateStatus();
  renderActions();
  if(!$("panel").hidden){
    if(state.page==="overview")renderOverview();
    if(["tunnels","tunnelDetail"].includes(state.page))renderTunnels(true);
    if(["bench","speed"].includes(state.page))renderHistory();
    if(state.page==="cores")renderCores();
  }
  if ($("modal").open && state.job && state.job.flow !== "provision") renderWorkflow(true);
  if (state.page === "tunnelDetail") renderTunnelModal();
  if (state.page === "create") renderCreation();
  if (["bench","balance"].includes(state.page) && workflowPage(state.job?.flow) === state.page) renderWorkflow(true);
  if (state.page === "balance" && balanceView) {
    renderBalanceStatus(balanceView);
    if ($("balance-dialog").open) renderBalanceWizard();
  }
  updatePasswordToggle();
  if ($("jump-dialog").open) renderJumpResults();
}

function setDesktopUtility(open){
  $("panel").classList.toggle("utility-open",open);$("desktop-utility-toggle").setAttribute("aria-expanded",String(open));
}
$("desktop-utility-toggle").addEventListener("click",()=>setDesktopUtility($("desktop-utility-toggle").getAttribute("aria-expanded")!=="true"));
document.addEventListener("keydown",event=>{if(event.key==="Escape"&&$("desktop-utility-toggle").getAttribute("aria-expanded")==="true"){setDesktopUtility(false);$("desktop-utility-toggle").focus();}});
document.addEventListener("click",event=>{if($("desktop-utility-toggle").getAttribute("aria-expanded")==="true"&&!$("desktop-utility-toggle").contains(event.target)&&!$("header-utilities").contains(event.target))setDesktopUtility(false);});
function setMobileMenu(open,mode="all") {
  if(open)setDesktopUtility(false);
  $("panel-nav").classList.toggle("nav-open",open);
  $("panel").classList.toggle("nav-open",open);
  if(open)$("panel").dataset.mobileMenu=mode;else delete $("panel").dataset.mobileMenu;
  $("mobile-nav-toggle").setAttribute("aria-expanded",String(open&&mode==="all"));
  $("bottom-tests").setAttribute("aria-expanded",String(open&&mode==="tests"));
  $("bottom-more").setAttribute("aria-expanded",String(open&&mode==="more"));
  document.querySelectorAll(".v7-nav .nav-group").forEach(group=>{
    group.open=open&&(mode==="tests"&&group.dataset.group==="tests"||mode==="more"&&group.dataset.group==="utilities");
  });
}

function renderPageHeader() {
  const page = state.page === "create" ? state.createFrom : state.page === "tunnelDetail" ? "tunnels" : state.page;
  const displayTitle=state.lang==="en"?({speed:"Speed Test",balance:"Load-Balancing",cores:"Core Status"})[page]:null;
  setText("page-title",displayTitle||t(state.page==="tunnelDetail"?"tunnelDetailsTitle":page==="tunnels"?"rosterTitle":page));
  if(page==="settings")$("page-title").replaceChildren(make("span",{className:"ent-title-parent"},t("settings")),make("span",{className:"ent-title-divider","aria-hidden":"true"}," / "),make("span",{},t("entSecurity")));
  const mobileToggle=$("mobile-nav-toggle");mobileToggle.dataset.act=state.page==="tunnelDetail"?"back-tunnels":"mobile-navigation";mobileToggle.setAttribute("aria-label",t(state.page==="tunnelDetail"?"wizardPrevious":"panelNav"));
  mobileToggle.querySelector("span:last-child")?.replaceChildren(glyph(state.page==="tunnelDetail"?"back":"menu"));
  setText("mobile-nav-label",t(page));
  setText("page-summary",t(page==="tunnels"?"rosterHint":page+"Desc"));
  $("panel").dataset.page=state.page;
  $("tunnel-layout").hidden=state.page==="tunnelDetail";$("tunnel-stats").hidden=state.page==="tunnelDetail";document.querySelector(".tunnel-counts-details").hidden=state.page==="tunnelDetail";
  const navigationPage=state.page==="create"?"create":page;
  const testIcon=navigationPage==="bench"?"bench":"dockGauge";
  for(const entry of document.querySelectorAll('#bottom-tests,#panel-nav [data-group="tests"]>summary')){
    const prior=entry.querySelector(".k-icon");if(prior&&prior.dataset.navIcon!==testIcon){const icon=glyph(testIcon);icon.dataset.navIcon=testIcon;prior.replaceWith(icon);}
  }
  for(const group of document.querySelectorAll(".v7-nav .nav-group")){group.classList.toggle("current",!!group.querySelector(`[data-page="${navigationPage}"]`));}
  for(const [id,pages] of [["bottom-tests",["speed","bench"]],["bottom-more",["statistics","tools","balance","cores","settings"]]]){
    const item=$(id);if(pages.includes(navigationPage))item.setAttribute("aria-current","page");else item.removeAttribute("aria-current");
  }
  $("create-button").hidden = !["overview","tunnels"].includes(page);
  document.querySelectorAll(".page").forEach(section => {
    section.hidden = section.id !== page && !(section.id === "tunnelDetail" && state.page === "tunnelDetail");
  });
  document.querySelectorAll(".panel-nav [data-page],.bottom-nav [data-page]").forEach(item => {
    if (item.dataset.page === navigationPage) item.setAttribute("aria-current", "page");
    else item.removeAttribute("aria-current");
  });
}

function updatePasswordToggle() {
  const visible = $("password").type === "text";
  $("reveal-password").textContent = t(visible ? "mask" : "reveal");
  $("reveal-password").setAttribute("aria-pressed", String(visible));
}

// Motion is a view-only representation of actual measurements, never a new probe.
let snapshotClock=null, freshnessTimer=null;
function snapshotAge() {
  const sample=state.snapshot?.metrics?.sample;
  if(snapshotClock&&snapshotClock.sample===sample)
    return snapshotClock.age+(performance.now()-snapshotClock.received)/1000;
  return Date.now()/1000-sample;
}
function syncRouteTimelines(){
  const allowed=$("panel").dataset.liveMotion==="true"&&document.documentElement.dataset.motion!=="true"&&!(typeof matchMedia==="function"&&matchMedia("(prefers-reduced-motion: reduce)").matches);
  for(const svg of $("panel").querySelectorAll(".topo-links")){
    const play=allowed&&!!svg.getClientRects().length&&svg.closest(".page")?.hidden!==true;
    if(typeof svg.animationsPaused==="function"&&svg.animationsPaused()===play){
      if(play)svg.unpauseAnimations();else svg.pauseAnimations();
    }
  }
}
function syncLiveMotion() {
  const panel=$("panel");
  const age=snapshotAge();
  // Sampling may cross the freshness boundary between poll and render.
  // Don't leave a "Live" badge while the same snapshot has already expired.
  if(state.status==="live"&&Number.isFinite(age)&&(age>=20||age< -20))state.status="stale";
  const fresh=state.status==="live"&&Number.isFinite(age)&&age>=-20&&age<20;
  panel.dataset.liveMotion=String(!panel.hidden&&state.live&&fresh&&!document.hidden);
  panel.dataset.routeFresh=String(fresh);
  syncRouteTimelines();
  clearTimeout(freshnessTimer);
  if(!panel.hidden&&state.live&&fresh)freshnessTimer=setTimeout(()=>{
    if(snapshotAge()>=20&&state.status==="live"){state.status="stale";updateStatus();}
  },Math.max(30,(20-age)*1000+20));
  for(const label of panel.querySelectorAll(".topo-core-label>small"))label.textContent=t(state.live?state.status:"livePaused");
}

function updateStatus() {
  syncLiveMotion();
  const badge = $("live-badge");
  badge.classList.toggle("offline", state.status === "stale" || !state.live);
  const statusLabel=t(state.live ? state.status : "livePaused");
  badge.querySelector("span").textContent = statusLabel;
  badge.setAttribute("aria-label",statusLabel+" · "+t(state.live?"pauseLive":"resumeLive"));badge.title=t(state.live?"pauseLive":"resumeLive");badge.setAttribute("aria-pressed",String(!state.live));badge.dataset.short=state.live&&state.status==="live"?(state.lang==="fa"?"زنده":"Live"):statusLabel;
  const liveToggle = $("live-toggle");
  liveToggle.setAttribute("aria-label",t(state.live ? "pauseLive" : "resumeLive"));
  liveToggle.setAttribute("aria-pressed",String(!state.live));
  liveToggle.querySelector("path").setAttribute("d",state.live?"M8 5v14M16 5v14":"M6 4l13 8-13 8Z");
}

function showLogin() {
  for(const [kind,m] of Object.entries(topology)){m.selected=null;m.offset=0;m.closed=kind==="overview"&&mobileTopology();delete m.rows;delete m.tab;}
  state.authRevision++;
  state.auditData=state.doctorData=state.otpData=null;state.doctorCheckedAt=null;state.panelPolicy=null;renderPanelPolicySummary();
  for(const id of ["doctor-result","audit-result","otp-account-status"])$(id).replaceChildren();
  for(const id of ["enterprise-settings-accounts","enterprise-settings-roles","enterprise-settings-otp","enterprise-settings-audit","enterprise-users-count","enterprise-roles-count","enterprise-protected-count","enterprise-audit-count","enterprise-audit-last","enterprise-settings-version","enterprise-core-time","enterprise-update-summary","enterprise-users-summary","enterprise-audit-summary","enterprise-totp-summary","enterprise-doctor-time"]){const n=$(id);if(n)n.textContent="—";}

  $("scope-body").replaceChildren();state.inventory={};state.enterpriseCoreChecked=null;state.enterpriseBalanceTraffic=null;const posture=$("enterprise-otp-posture");if(posture)posture.hidden=true;groupLog.raw="";groupLog.filter="";groupLog.level="any";
  for(const id of ["notice-count","ent-mobile-notice-count","core-grid","core-info","balance-logs","group-filters","watch-report","route-counts","last-bench","print-sheet","modal-body"])$(id).replaceChildren();
  $("ent-mobile-notice-count").hidden=true;
  if($("modal").open)$("modal").close();
  document.querySelectorAll(".chart-readout").forEach(n=>n.textContent="");
  document.querySelectorAll("canvas").forEach(n=>{if(n.chart4){n.chart4.source=[];n.chart4.visible=[];}});
  document.body?.classList.remove("printing");
  state.searchKey=null;state.pageIndex=0;
  state.opsPage=0;state.operator=false;state.opsKey=null;$("ops").replaceChildren();$("ops").hidden=true;
  state.archiveKey=null;$("archive-details").replaceChildren();$("archive-info").textContent="";
  state.viewer=false;state.live=true;state.status="loading";
  state.history=[];state.cores={};state.tableKey="";state.filterKey="";state.reportKey="";
  timeline={samples:[],events:[]};lastNotice=lastTimeline=0;chosen.clear();
  $("login-code").value="";
  for(const id of ["history-search","tunnel-search","engine-filter","status-filter"])$(id).value="";
  for(const id of ["changes","history-table","volume-report","batch-result","tunnel-detail","alerts","enterprise-stat-kpis","enterprise-engine-bars","enterprise-engine-rows","enterprise-traffic-summary","enterprise-bench-live","enterprise-bench-report-grid"])$(id).replaceChildren();
  balanceRevision++;balanceView=null;balanceStatusKey="";
  for(const id of ["balance-key","balance-probe-key"])$(id).value="";
  for(const id of ["balance-status","balance-routes","overview-table","fleet-tunnels","traffic-flow","tunnels-table","tunnel-map","roster-inspector","enterprise-events-list"])$(id).replaceChildren();
  if($("balance-probe-edit").open)$("balance-probe-edit").close();
  setMobileMenu(false);
  setDesktopUtility(false);
  clearTimeout(balanceTimer);
  clearTimeout(state.logTimer);
  if ($("jump-dialog").open) $("jump-dialog").close();
  clearPasswordSettings();
  clearTimeout(state.poll);
  clearTimeout(state.jobTimer);
  localStorage.removeItem("kerov-job");
  state.job = null;
  $("workflow-conflict")?.remove();
  $("speed-workflow").replaceChildren();
  $("benchmark-workflow").replaceChildren();
  $("balance-workflow").replaceChildren();
  $("tailscale-card").hidden = true;
  $("direct-card").hidden = true;
  $("ts-form").reset();
  $("ts-form").hidden = true;
  $("ts-status").replaceChildren();
  if ($("balance-dialog").open) $("balance-dialog").close();
  renderSpeedMeter();
  state.tunnel = null;
  state.create = newCreation();
  state.catalogRequest = null;
  state.catalog = null;
  state.cachedServerIp = null;
  state.page = "overview";
  state.samples = [];
  state.tunnelSeries.clear();
  state.tunnelPings = new Map();
  enterpriseProbeHistory.clear();
  state.snapshot = {metrics:{},tunnels:[]};snapshotClock=null;state.drawKey=null;clearTimeout(freshnessTimer);
  $("panel").hidden = true;
  syncLiveMotion();
  $("login").hidden = false;
  if ($("modal").open) $("modal").close();
  if ($("creation-dialog").open) $("creation-dialog").close();
  $("password").value = "";
  $("password").type = "password";
  updatePasswordToggle();
}

function renderPanelPolicySummary(){
  const policy=state.panelPolicy||{};
  const duration=Number.isFinite(policy.session_max_age)?(policy.session_max_age%3600===0?num(policy.session_max_age/3600)+" "+t("hours"):uptime(policy.session_max_age)):"—";
  for(const [id,value] of [
    ["enterprise-session-age",duration],
    ["enterprise-audit-limit",Number.isFinite(policy.audit_recent_limit)?num(policy.audit_recent_limit):"—"],
    ["enterprise-audit-file-cap",Number.isFinite(policy.audit_bytes_per_file)?formatBalanceBytes(policy.audit_bytes_per_file):"—"]
  ]){const node=$(id);if(node)node.textContent=value;}
}
function showPanel(identity) {
  state.panelPolicy=identity.role==="admin"&&!identity.viewer?{session_max_age:identity.session_max_age,audit_recent_limit:identity.audit_recent_limit,audit_bytes_per_file:identity.audit_bytes_per_file}:null;
  renderPanelPolicySummary();
  state.account=identity.username||"admin";
  setText("current-panel-account",state.account);
  state.operator=identity.role==="operator";
  $("access-banner").dataset.text=state.operator?"operatorLabel":"viewerLabel";
  $("access-banner").textContent=t($("access-banner").dataset.text);
  state.viewer=identity.viewer===true;
  $("panel").classList.toggle("viewer",state.viewer);
  $("access-banner").hidden=!state.viewer;
  $("scope-panel").hidden=state.viewer;
  document.querySelector(".brand small").textContent=identity.version||"v6.6.4";
  state.live=true;
  updateStatus();
  $("panel").hidden = false;
  syncLiveMotion();
  $("login").hidden = true;
  setText("login-error", "");
  poll();
  navigate(state.page);
  const job = localStorage.getItem("kerov-job");
  if (job && !state.job && !state.viewer) {
    try {
      const saved = JSON.parse(job);
      if (saved.id && saved.flow) readExistingJob(saved);
    } catch {
      localStorage.removeItem("kerov-job");
    }
  }
}

async function navigate(page) {
  if (state.viewer&&!viewerPages.includes(page))return;
  if (!["overview","tunnels","statistics","speed","bench","tools","cores","settings","balance","create","tunnelDetail"].includes(page)) return;
  if (page === "create" && state.page !== "create") {
    state.createFrom = state.page === "tunnelDetail" ? "tunnels" : state.page;
  }
  if (page !== "tunnelDetail") { state.tunnel = null; clearTimeout(state.logTimer); }
  if (state.page === "settings" && page !== "settings") clearPasswordSettings();
  if (state.page === "balance" && page !== "balance") {
    clearTimeout(balanceTimer);
    $("balance-key").value = "";
    $("balance-probe-key").value = "";
  }
  if (state.page !== page) $("workflow-conflict")?.remove();
  if(page!=="tunnels"&&page!=="tunnelDetail"&&!working)chosen.clear();
  setMobileMenu(false);
  setDesktopUtility(false);
  state.page = page;state.drawKey=null;
  if (page !== "create" && $("creation-dialog").open) $("creation-dialog").close();
  renderPageHeader();syncRouteTimelines();
  if (page === "create") openCreation();
  if (page === "tunnelDetail") {renderTunnels(true);renderTunnelModal();}
  if (page === "overview") renderOverview();
  if (page === "statistics") renderStatistics();
  if (page === "speed") {
    updateSpeedChoices();
    renderSpeedMeter();
    if (speedFlow(state.job?.flow)) renderWorkflow();
    refreshHistory();
  }
  if (page === "tunnels") renderTunnels(true);
  if (page === "bench") {
    if (benchFlow(state.job?.flow)) renderWorkflow();
    await refreshHistory();
  }
  if (page === "balance") {
    if (workflowPage(state.job?.flow) === "balance") renderWorkflow();
    await loadBalance();
  }
  if(page==="tools")showWatch();
  if(page==="settings"&&!state.viewer){loadScopes();loadAudit();}
  if (page === "cores") {
    try {
      const [cores,inventory]=await Promise.all([api("/api/cores"),api("/api/inventory")]);
      state.cores=cores;state.inventory=inventory;state.enterpriseCoreChecked=Date.now();
      renderCores();
    } catch (error) {
      toast(tr(error.message), true);
    }
  }
}

async function poll() {
  clearTimeout(state.poll);
  if (!state.live || state.polling) return;
  state.polling = true;
  const revision = state.authRevision;
  try {
    const snapshot = await api("/api/snapshot");
    if (revision !== state.authRevision || $("panel").hidden || !state.live) return;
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
    if(Number.isFinite(snapshot.server_time)&&Number.isFinite(snapshot.metrics.sample)){
      snapshotClock={sample:snapshot.metrics.sample,age:snapshot.server_time-snapshot.metrics.sample,received:performance.now()};
    }else snapshotClock=null;
    if(document.visibilityState!=="hidden")readTimeline();
    state.status = snapshot.metrics.sample
      ? (snapshotAge() < 20&&snapshotAge()>=-20 ? "live" : "stale") : "loading";
    if (document.visibilityState !== "hidden" && !document.querySelector("dialog[open]")) {
      const key=JSON.stringify([state.page,snapshot.metrics,snapshot.tunnels]);
      if(state.drawKey!==key){state.drawKey=key;drawLivePage();}
    }
  } catch {
    if (revision === state.authRevision) state.status = "stale";
  } finally {
    state.polling = false;
    updateStatus();
    if (!$("panel").hidden && state.live) state.poll = setTimeout(poll, document.hidden ? 15000 : Number(displayPrefs.poll));
  }
}

function drawLivePage() {
  if (state.page === "overview") renderOverview();
  else if (state.page === "statistics") renderStatistics();
  else if (state.page === "speed") updateSpeedChoices();
  else if (state.page === "tunnels" || state.page === "tunnelDetail") {
    renderTunnels();
    if (state.page === "tunnelDetail") refreshTunnelHeader();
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

const palette = new Map();
function shade(token) {
  if (!palette.has(token)) palette.set(token,getComputedStyle(document.documentElement).getPropertyValue(token).trim());
  return palette.get(token);
}

function drawRing(canvas, ratio, color) {
  canvas.width = canvas.height = 120;
  const ctx = canvas.getContext("2d");
  const radius = 48;
  ctx.lineWidth = 10;
  ctx.lineCap = "round";
  ctx.strokeStyle = shade("--chart-grid");
  ctx.beginPath();
  ctx.arc(60,60,radius,0,Math.PI * 2);
  ctx.stroke();
  if (ratio <= 0 || !Number.isFinite(ratio)) return;
  ctx.strokeStyle = color;
  ctx.beginPath();
  ctx.arc(60,60,radius,-Math.PI / 2,-Math.PI / 2 + Math.PI * 2 * Math.min(1,ratio));
  ctx.stroke();
}

function drawChart(canvas = $("traffic-chart"), samples = overviewSamples(), span = state.range,
                   keys = ["tx","rx"], ceiling = null) {
  const rect = canvas.getBoundingClientRect();
  if (!rect.width || !rect.height) return;

  const dpr = Math.min(devicePixelRatio, 2);
  canvas.width = Math.round(rect.width * dpr);
  canvas.height = Math.round(rect.height * dpr);
  const ctx = canvas.getContext("2d");
  ctx.scale(dpr, dpr);
  const top = 12, bottom = rect.height - 24;
  const medianHistory=canvas.id==="traffic-chart"?enterpriseMedianProbeHistory():[],hasLatency=medianHistory.length>=2;
  const right=rect.width-(hasLatency?43:17);
  const plot=bindChart(canvas,samples,span,keys,ceiling);
  const base=samples.at(-1)?.sample;
  const full=span;
  span=span/(plot?.zoom||1);
  const last=base-Math.min(full-span,Math.max(0,(1-(plot?.anchor??1))*full-span/2));
  const visible=Number.isFinite(last)?samples.filter(r=>r.sample>=last-span&&r.sample<=last):[];
  if(plot)Object.assign(plot,{last,span,visible});
  const maxSeen = Math.max(0.1, ...visible.flatMap(sample => keys.map(key => sample[key] || 0)));
  const interval = 10 ** Math.floor(Math.log10(maxSeen)) / 2;
  const max = ceiling ?? Math.ceil(maxSeen / interval) * interval;
  ctx.lineWidth = 1;
  ctx.font = (canvas.id==="traffic-chart"?"11px ":"12px ")+getComputedStyle(document.documentElement).fontFamily;
  ctx.fillStyle = shade("--muted");
  ctx.strokeStyle = shade("--chart-grid");
  const precision=max>=10?0:max>=1?1:3;
  const ticks=Math.min(5,Math.max(2,Math.floor((bottom-top)/14)));
  const statsChart=canvas.id==="stats-network",chartGb=(canvas.id==="traffic-chart"||statsChart)&&max>=1000;
  const tickLabels=Array.from({length:ticks+1},(_,i)=>num(max*(1-i/ticks)/(chartGb?1000:1),chartGb?1:precision)+((canvas.id==="traffic-chart"||statsChart)?(chartGb?" Gb/s":" Mb/s"):""));
  const widest=Math.max(...tickLabels.map(label=>ctx.measureText(label).width));
  const left=Math.max(38,Math.min(widest+13,Math.max(38,rect.width*.3)));
  if(plot)Object.assign(plot,{left,right});
  for (let i = 0; i < tickLabels.length; i++) {
    const y = top + (bottom - top) * i / ticks;
    ctx.beginPath();
    ctx.moveTo(left,y);
    ctx.lineTo(right,y);
    ctx.stroke();
    ctx.textAlign = "right";
    ctx.fillText(tickLabels[i], left - 7, y + 4);
  }
  for (let index = 0; index <= 4; index++) {
    const seconds = Math.round(span * (4 - index) / 4);
    ctx.textAlign = index === 0 ? "left" : index === 4 ? "right" : "center";
    const x = left + (right - left) * index / 4;
    const tick=span>86400 && Number.isFinite(last)?new Date((last-seconds)*1000).toLocaleDateString(state.lang,{timeZone:"UTC",month:"short",day:"numeric"}):(canvas.id==="traffic-chart"||statsChart||span>=3600) && Number.isFinite(last) ? new Date((last-seconds)*1000).toLocaleTimeString(state.lang==="fa"?"fa-IR":"en-GB",{hour:"2-digit",minute:"2-digit",...(span<180?{second:"2-digit"}:{}),hourCycle:"h23"}) : "−"+num(seconds)+t("secondsUnit");
    if(rect.width>360 || index%2===0)ctx.fillText(index===4 && span<=120 && last===base?t("now"):tick,x,rect.height-5);
    ctx.beginPath();
    ctx.moveTo(x,top);
    ctx.lineTo(x,bottom);
    ctx.stroke();
  }
  if (!visible.length) return;
  for (const key of keys) {
    const color = shade(key === "tx" ? "--chart-tx" : "--chart-rx");
    const detailChart=canvas.id==="tunnel-chart"||canvas.id==="tunnel-upload-chart";
    const fill = color + (canvas.id==="traffic-chart"?"5e":statsChart?"9c":detailChart?"90":"28");
    const points = visible.filter(sample => Number.isFinite(sample[key])).map(sample => [
      right - (right - left) * (last - sample.sample) / span,
      bottom - (bottom - top) * sample[key] / max
    ]);
    if (!points.length) continue;
    ctx.beginPath();
    const gap=(right-left)*(full>86400?125000:full>120?95:15)/span;
    points.forEach(([x,y],i)=>{if(!i||x-points[i-1][0]>gap){ctx.moveTo(x,y);return;}const [px,py]=points[i-1],mid=(x-px)*.44;if(detailChart||statsChart)ctx.bezierCurveTo(px+mid,py,x-mid,y,x,y);else ctx.lineTo(x,y);});
    ctx.strokeStyle = color;
    ctx.lineWidth = statsChart?2.45:2;
    ctx.shadowColor = color;
    ctx.shadowBlur = statsChart?5:canvas.id==="traffic-chart" ? 1.8 : detailChart ? 8 : 0;
    ctx.stroke();
    ctx.shadowBlur = 0;
    if((full>120&&canvas.id!=="traffic-chart")||points.some(([x],i)=>i&&x-points[i-1][0]>gap)){
      ctx.fillStyle=color;
      for(const [x,y] of points){ctx.beginPath();ctx.arc(x,y,1.9,0,Math.PI*2);ctx.fill();}
      continue;
    }
    ctx.lineTo(points.at(-1)[0],bottom);
    ctx.lineTo(points[0][0],bottom);
    ctx.closePath();
    const gradient = ctx.createLinearGradient(0,top,0,bottom);
    gradient.addColorStop(0,fill);
    gradient.addColorStop(1,"transparent");
    ctx.fillStyle = gradient;
    ctx.fill();
    ctx.beginPath();
    ctx.arc(...points.at(-1),2.5,0,Math.PI * 2);
    ctx.fillStyle = color;
    ctx.fill();
  }
  if(hasLatency){
    const records=medianHistory.filter(p=>p.sample>=last-span&&p.sample<=last);
    if(records.length>=2){
      const peak=Math.max(10,...records.map(p=>p.latency)),step=Math.pow(10,Math.floor(Math.log10(peak)))/2,maxRtt=Math.ceil(peak/step)*step;
      ctx.fillStyle=shade("--muted");ctx.textAlign="left";
      for(let i=0;i<=ticks;i++)ctx.fillText(num(maxRtt*(1-i/ticks),0)+" ms",right+5,top+(bottom-top)*i/ticks+4);
      ctx.beginPath();records.forEach((point,i)=>{
        const x=right-(right-left)*(last-point.sample)/span,y=bottom-(bottom-top)*point.latency/maxRtt;
        if(!i||point.sample-records[i-1].sample>75)ctx.moveTo(x,y);else ctx.lineTo(x,y);
      });ctx.strokeStyle=shade("--mint");ctx.lineWidth=1.6;ctx.stroke();
    }
  }
}

function drawReferenceRibbon(canvas,samples,full,keys,ceiling){
  const rect=canvas.getBoundingClientRect(),dpr=Math.min(devicePixelRatio,2);
  canvas.width=Math.round(rect.width*dpr);canvas.height=Math.round(rect.height*dpr);
  const ctx=canvas.getContext("2d");ctx.scale(dpr,dpr);
  const plot=bindChart(canvas,samples,full,keys,ceiling),base=samples.at(-1)?.sample,span=full/(plot?.zoom||1);
  const last=base-Math.min(full-span,Math.max(0,(1-(plot?.anchor??1))*full-span/2));
  const visible=Number.isFinite(last)?samples.filter(r=>r.sample>=last-span&&r.sample<=last):[];
  const seen=Math.max(.1,...visible.flatMap(r=>keys.map(k=>Number.isFinite(r[k])?r[k]:0)));
  const interval=10**Math.floor(Math.log10(seen))/2,max=ceiling??Math.ceil(seen/interval)*interval;
  const left=49,right=Math.max(left+1,rect.width-96),top=22,bottom=rect.height-21,depthX=24,depthY=14;
  if(plot)Object.assign(plot,{left,right,last,span,visible});
  ctx.font="13px Kerov Sans, sans-serif";ctx.lineWidth=1;ctx.fillStyle=shade("--muted");ctx.strokeStyle=shade("--chart-grid");
  const line=(x,y,x2,y2)=>{ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x2,y2);ctx.stroke();};
  for(let n=0;n<=4;n++){
    const y=bottom-(bottom-top)*n/4;ctx.textAlign="right";ctx.fillText(num(max*n/4,max<1?2:0),left-9,y+3);
    line(left,y,left+depthX,y-depthY);line(left+depthX,y-depthY,right+depthX,y-depthY);
  }
  ctx.textAlign="left";ctx.fillText("Mb/s",left-42,9);
  for(let n=0;n<=10;n++){
    const x=left+(right-left)*n/10;
    line(x,bottom,x+depthX,bottom-depthY);line(x+depthX,bottom-depthY,x+depthX,top-depthY);
    if(n%2===0){ctx.textAlign=n===0?"left":n===10?"right":"center";const sec=Math.round(span*(10-n)/10);ctx.fillText(n===10?t("now"):"−"+num(sec>=60?sec/60:sec,1)+(sec>=60?" min":"s"),x,rect.height-3);}
  }
  ctx.strokeStyle=shade("--muted");line(left,top,left,bottom);line(left,bottom,right,bottom);
  const gapSec=full<=120?15:95;
  const smooth=(points,dx=0,dy=0)=>{
    ctx.moveTo(points[0][0]+dx,points[0][1]+dy);
    for(let i=1;i<points.length;i++){const [x0,y0]=points[i-1],[x1,y1]=points[i],mid=(x1-x0)*.44;
      ctx.bezierCurveTo(x0+mid+dx,y0+dy,x1-mid+dx,y1+dy,x1+dx,y1+dy);}
  };
  // Draw independent translucent bands, using only samples with finite metrics.
  for(const key of [...keys].sort((a,b)=>a==="rx"?-1:b==="rx"?1:0)){
    const color=shade(key==="tx"?"--chart-tx":"--chart-rx"),groups=[];let current=[];
    for(const row of visible){
      if(!Number.isFinite(row[key])){if(current.length)groups.push(current);current=[];continue;}
      if(current.length&&row.sample-current.at(-1)[2]>gapSec){groups.push(current);current=[];}
      current.push([right-(right-left)*(last-row.sample)/span,bottom-(bottom-top)*row[key]/max,row.sample,row[key]]);
    }
    if(current.length)groups.push(current);
    for(const points of groups){
      if(points.length===1){const [x,y]=points[0];ctx.fillStyle=color;ctx.beginPath();ctx.arc(x,y,3,0,Math.PI*2);ctx.fill();continue;}
      const gradient=ctx.createLinearGradient(0,top,0,bottom);gradient.addColorStop(0,color+"c0");gradient.addColorStop(.55,color+"45");gradient.addColorStop(1,color+"09");
      ctx.beginPath();smooth(points);ctx.lineTo(points.at(-1)[0],bottom);ctx.lineTo(points[0][0],bottom);ctx.closePath();ctx.fillStyle=gradient;ctx.fill();
      // Side planes between successive actual observations and a subtle depth grid.
      const backGradient=ctx.createLinearGradient(0,top,0,bottom);backGradient.addColorStop(0,color+"9b");backGradient.addColorStop(1,color+"38");
      ctx.beginPath();smooth(points);const reverse=[...points].reverse();ctx.lineTo(reverse[0][0]+depthX*.55,reverse[0][1]-depthY*.55);
      for(let j=1;j<reverse.length;j++){const [x0,y0]=reverse[j-1],[x1,y1]=reverse[j],mid=(x1-x0)*.44;ctx.bezierCurveTo(x0+mid+depthX*.55,y0-depthY*.55,x1-mid+depthX*.55,y1-depthY*.55,x1+depthX*.55,y1-depthY*.55);}
      ctx.closePath();ctx.fillStyle=backGradient;ctx.fill();
      ctx.strokeStyle=color+"2e";ctx.lineWidth=.55;
      for(let j=0;j<points.length;j++){const [x,y]=points[j];line(x,y,x,bottom);line(x,y,x+depthX*.55,y-depthY*.55);}
      for(let level=1;level<5;level++){
        ctx.beginPath();smooth(points.map(([x,y])=>[x,bottom-(bottom-y)*level/5]));ctx.stroke();
      }
      ctx.beginPath();smooth(points);ctx.strokeStyle=color;ctx.lineWidth=2.2;ctx.shadowColor=color;ctx.shadowBlur=15;ctx.stroke();ctx.shadowBlur=0;ctx.strokeStyle=key==="tx"?"#fff1dc":"#b9efff";ctx.lineWidth=1.1;ctx.stroke();
    }
    const p=groups.at(-1)?.at(-1);if(p){ctx.beginPath();ctx.arc(p[0],p[1],5,0,Math.PI*2);ctx.fillStyle=color;ctx.fill();ctx.strokeStyle="#f5f7f8";ctx.lineWidth=1;ctx.stroke();
      ctx.fillStyle=shade("--fg");ctx.textAlign="left";ctx.font="14px Kerov Sans, sans-serif";ctx.fillText(metricRate(p[3]),p[0]+10,p[1]-5);}
  }
}
function fleetCounts(rows) {
  const count = {active:0,stopped:0,failed:0,other:0};
  for (const row of rows) {
    if (row.status === "active") count.active++;
    else if (row.status === "inactive") count.stopped++;
    else if (row.status === "failed") count.failed++;
    else count.other++;
  }
  return count;
}

function drawFleetRing(canvas, counts) {
  const width=180, radius=73;
  canvas.width=canvas.height=width*2;
  const ctx=canvas.getContext("2d");
  ctx.scale(2,2);
  ctx.lineWidth=19;
  ctx.lineCap="round";
  ctx.strokeStyle=shade("--chart-grid");
  ctx.beginPath();
  ctx.arc(width/2,width/2,radius,0,Math.PI*2);ctx.stroke();
  const total=Object.values(counts).reduce((a,b)=>a+b,0);
  if (!total) return;
  let start=-Math.PI/2;
  for (const key of ["active","stopped","failed","other"]) {
    if (!counts[key]) continue;
    const segments=total<=12?counts[key]:1, arc=Math.PI*2*counts[key]/total/segments;
    ctx.strokeStyle=shade("--fleet-"+key);
    for(let i=0;i<segments;i++){const end=start+arc,inset=Math.min(.14,arc*.16);
      ctx.beginPath();ctx.arc(width/2,width/2,radius,start+inset,end-inset);ctx.stroke();start=end;}

  }
}

function overviewWindowChange(current,key,samples,span){
  const last=samples.at(-1)?.sample;if(!Number.isFinite(last)||!Number.isFinite(current))return null;
  const target=last-span;
  const previous=samples.find(p=>p.sample>=target-30&&p.sample<=target+30&&Number.isFinite(p[key]));
  return previous?enterprisePercentChange(current,previous[key]):null;
}
function entOverviewDelta(id,value){
  const badge=enterpriseChangeBadge(value);if(!badge)return;
  badge.title=(state.lang==="fa"?"تغییر در بازهٔ انتخابی":"Change across selected measured interval")+" · "+entRangeLabel(state.range,true);
  badge.setAttribute("aria-label",badge.title+": "+badge.textContent);$(id).append(badge);
}
function enterpriseMedianProbeHistory(){
  // Only calculate fleet medians from real, approximately simultaneous probes
  // (all currently active tunnels having endpoints must be represented).
  const active=state.snapshot.tunnels.filter(r=>r.status==="active"&&r.peer),groups=new Map();
  if(!active.length)return [];
  for(const row of active){for(const p of enterpriseProbeHistory.get(row.name)||[]){
    if(!Number.isFinite(p.sample)||!Number.isFinite(p.latency)||p.latency<0)continue;
    const key=Math.floor(p.sample/30),group=groups.get(key)||new Map();const old=group.get(row.name);
    if(!old||p.sample>old.sample)group.set(row.name,p);groups.set(key,group);
  }}
  return [...groups.values()].filter(g=>g.size===active.length).map(g=>{
    const values=[...g.values()],rtt=values.map(p=>p.latency).sort((a,b)=>a-b),mid=Math.floor(rtt.length/2);
    return {sample:Math.max(...values.map(p=>p.sample)),latency:rtt.length%2?rtt[mid]:(rtt[mid-1]+rtt[mid])/2};
  }).sort((a,b)=>a.sample-b.sample);
}
function renderOverview() {
  const {metrics:m,tunnels:rows} = state.snapshot;
  renderAlerts();
  renderEnterpriseEvents();
  renderOps(rows);
  const summaries = [
    ["cpu",m.cpu,t("cap")],
    ["ram",m.ram,pairSize(m.memory)],
    ["networkCapacity",sumTraffic([m.rx,m.tx]),t("capacityUnavailable")],
    ["disk",m.disk,pairSize(m.storage)],
    ["uptime",m.uptime,t("since")]
  ];
  const gauges = $("gauges");gauges.dataset.caption=t("serverCapacity");
  if (gauges.dataset.locale !== state.lang) {
    gauges.dataset.locale = state.lang;
    const metrics=summaries.map(([key]) =>
      make("article",{className:"card metric metric-"+key,tabindex:"0"},
        make("span",{className:"metric-symbol","aria-hidden":"true"},glyph(key)),
        make("div",{className:"metric-info"},make("span",{className:"metric-caption"},t(key)),
          make("strong",{id:"metric-" + key}),make("small",{id:"metric-hint-" + key})),
        key==="uptime"?null:make("canvas",{id:"metric-chart-" + key,className:"metric-ring","aria-hidden":"true"})));
    gauges.replaceChildren(...metrics.slice(0,3),make("details",{className:"capacity-extra"},make("summary",{},t("resourcesLabel")),make("div",{},...metrics.slice(3))));

  }
  for (const [key,value,hint] of summaries) {
    setText("metric-" + key,key === "uptime" ? uptime(value) : key==="networkCapacity"?metricRate(value):Number.isFinite(value) ? displayNumber(value) + "%" : "—");
    setText("metric-hint-" + key,hint);
    if(key!=="uptime")drawRing($("metric-chart-" + key),key==="networkCapacity"?0:Number.isFinite(value)?value/100:0,shade("--chart-rx"));
  }
  setText("rate-rx",displayNumber(m.rx));
  setText("rate-tx",displayNumber(m.tx));
  setText("overview-hostname",m.host || "—");
  setText("overview-sample",Number.isFinite(m.sample)
    ? t("lastSample") + " " + new Intl.DateTimeFormat(state.lang,{hour:"numeric",minute:"2-digit",second:"2-digit"}).format(m.sample * 1000) : t("waitingSamples"));
  const counts=fleetCounts(rows);
  setText("topo-mobile-total",num(rows.length));setText("topo-mobile-active",num(counts.active));setText("topo-mobile-issues",num(rows.filter(r=>!r.status||["failed","unknown"].includes(r.status)).length));
  setText("topo-total",num(rows.length));setText("topo-online",num(counts.active)+" / "+num(rows.length));
  setText("topo-down",headlineRate(m.rx));setText("topo-up",headlineRate(m.tx));
  const history=overviewSamples();entOverviewDelta("topo-down",overviewWindowChange(m.rx,"rx",history,state.range));entOverviewDelta("topo-up",overviewWindowChange(m.tx,"tx",history,state.range));
  if(rows.length&&counts.active===rows.length)$("topo-online").append(make("span",{className:"ent-kpi-active-badge"},t("active")));
  const measuredPings=rows.filter(r=>r.status==="active"&&r.peer).map(r=>state.tunnelPings.get(r.name)?.latency).filter(Number.isFinite).sort((a,b)=>a-b);
  const mid=Math.floor(measuredPings.length/2),median=measuredPings.length?(measuredPings.length%2?measuredPings[mid]:(measuredPings[mid-1]+measuredPings[mid])/2):null;
  setText("ent-overview-rtt",Number.isFinite(median)?displayNumber(median)+" ms":"—");
  const latencyHistory=enterpriseMedianProbeHistory();const latencyChange=overviewWindowChange(median,"latency",latencyHistory,state.range);entOverviewDelta("ent-overview-rtt",latencyChange);
  setText("ent-traffic-rtt",Number.isFinite(median)?displayNumber(median)+" ms":"—");
  setText("ent-overview-issues",num(rows.filter(r=>["failed","unknown"].includes(r.status)).length));
  document.querySelectorAll("[data-ent-icon]").forEach(node=>{if(!node.children.length)node.replaceChildren(glyph(node.dataset.entIcon));});
  setText("fleet-total",num(rows.length));
  setText("fleet-active-ring",num(counts.active));setText("fleet-mobile-active",num(counts.active));setText("fleet-mobile-total",num(rows.length));
  // SVG geometry uses no inline styles (the production panel's strict CSP permits self styles only).
  const segmentCounts=Object.entries(counts).filter(([,n])=>n>0).flatMap(([key,n])=>rows.length<=12?Array.from({length:n},()=>[key,1]):[[key,n]]);
  const segments=advancedSVG("svg",{viewBox:"0 0 1000 12",preserveAspectRatio:"none",class:"fleet-segment-svg","aria-hidden":"true"});
  let segmentX=0;for(const [key,n] of segmentCounts){const w=1000*n/Math.max(1,rows.length);segments.append(advancedSVG("rect",{x:segmentX,y:0,width:w,height:12,class:"segment "+key}));segmentX+=w;}
  $("fleet-segments").replaceChildren(segments);
  setText("overview-count",num(new Set(rows.map(r=>r.engine).filter(Boolean)).size)+" "+t("engineCount")+" · "+num(rows.length)+" "+t("tunnels"));
  for(const key of Object.keys(counts))setText("fleet-"+key,num(counts[key]));
  drawFleetRing($("fleet-canvas"),counts);
  const fleet = [...rows].sort((first,second) => Number(second.status === "failed") - Number(first.status === "failed")).slice(0,3);
  const fleetHost=$("fleet-tunnels"),fleetKey=JSON.stringify([state.lang,state.viewer,fleet.map(r=>[r.name,r.status])]);
  if(fleetHost.dataset.renderKey!==fleetKey||!fleetHost.children.length){
    fleetHost.dataset.renderKey=fleetKey;
    fleetHost.replaceChildren(...fleet.map(row =>
      button(make("span",{className:"fleet-row-inner"},make("bdi",{},row.name),serviceStatus(row.status)),
        {className:"fleet-row",onclick:() => openTunnel(row.name)})));
  }
  if(displayPrefs.recent)$("overview-table").replaceChildren(tunnelTable(rows.slice(0,5),true));
  const bbr = $("server-bbr");
  bbr.textContent = m.bbr == null ? "BBR —" : "BBR · " + t(m.bbr ? "active" : "inactive");
  bbr.classList.toggle("good",m.bbr === true);
  if(displayPrefs.flow)renderTrafficFlow(rows);
  if(state.viewer)document.querySelectorAll(".flow-path,.fleet-row").forEach(node=>node.disabled=true);
  updateChartRange();
}

function renderEnterpriseEvents(){
  const target=$("enterprise-events-list");if(!target)return;
  const events=[...(timeline.events||[])].sort((a,b)=>(b.at||0)-(a.at||0)).slice(0,4);
  target.replaceChildren(...(events.length?events.map(item=>make("div",{className:"ent-event-row"},
    make("span",{className:"ent-event-icon "+(item.status==="active"?"good":"warning")},glyph(item.status==="active"?"runningTunnel":"failedTunnel")),
    make("div",{},make("strong",{},ltr(item.name)),make("small",{},item.before?serviceStatus(item.before):null,item.before?" → ":null,item.status==="removed"?t("removed"):serviceStatus(item.status))),
    make("time",{dir:"auto",title:eventClock(item.at),"aria-label":eventClock(item.at)},entEventAgo(item.at)))):[message(t("noEvents"))]));
}
function headlineRate(v){return Number.isFinite(v)&&v>=1000?displayNumber(v/1000,2)+" Gb/s":Number.isFinite(v)?displayNumber(v,1)+" Mb/s":"—";}
function overviewSamples(){const merged=new Map();for(const point of timeline.samples||[])if(Number.isFinite(point.sample))merged.set(point.sample,point);for(const point of state.samples||[])if(Number.isFinite(point.sample))merged.set(point.sample,point);return [...merged.values()].sort((a,b)=>a.sample-b.sample);}
function entRangeLabel(value,short=false){
  const n=value>=3600?value/3600:value>=60?value/60:value,key=value>=3600?"hours":value>=60?"mins":"secondsUnit";
  if(short&&state.lang!=="fa")return num(n)+(value>=3600?"h":value>=60?"m":"s");
  return num(n)+(short?" ":" ")+t(key);
}
function updateChartRange() {
  setText("traffic-range-label",state.lang==="fa"?"جریان زنده · "+entRangeLabel(state.range):"Live flow (last "+entRangeLabel(state.range)+")");
  $("overview-range").value=String(state.range);
  for(const opt of $("overview-range").options)opt.textContent=entRangeLabel(Number(opt.value));
  document.querySelectorAll("[data-range]").forEach(control => {
    const value=Number(control.dataset.range);control.textContent=entRangeLabel(value,true);control.setAttribute("aria-pressed",String(state.range===value));
  });
  drawChart($("traffic-chart"),overviewSamples(),state.range);
}

function serviceStatus(status) {
  if (status === "unknown") return tag(state.lang==="fa" ? "نامشخص" : "Unknown","");
  if (status === "active") {const badge=tag(t("activeService"),"good");badge.classList.add("live-service");return badge;}
  return tag(t(status || "other"),status === "failed" ? "bad" : status === "inactive" ? "warning" : "");
}

function overviewRate(row,key) {
  const value=row.throughput?.[key==="rx"?0:1];
  const samples=(state.tunnelSeries.get(row.name)||[]).filter(point=>Number.isFinite(point[key])&&Number.isFinite(point.sample));
  const spark=samples.length<2?null:make("canvas",{className:"overview-spark","aria-hidden":"true",width:108,height:40});
  if(spark) {
    const ctx=spark.getContext("2d");
    const span=Math.max(1,samples.at(-1).sample-samples[0].sample);
    const max=Math.max(1,...samples.map(point=>point[key]));
    ctx.strokeStyle=shade(key==="rx"?"--chart-rx":"--chart-tx");ctx.lineWidth=2.5;
    ctx.lineJoin="round";ctx.lineCap="round";ctx.beginPath();
    samples.forEach((point,index)=>{
      const x=2+104*(point.sample-samples[0].sample)/span,y=37-34*point[key]/max;
      if(index===0||point.sample-samples[index-1].sample>20)ctx.moveTo(x,y);else ctx.lineTo(x,y);
    });
    ctx.stroke();
  }
  return make("span",{className:"overview-rate "+key},make("strong",{},ltr(rate(value))),Number.isFinite(value)?" Mbps":"",spark);
}
function tunnelTable(rows, compact) {
  if (!rows.length) return message(t(state.snapshot.tunnels.length ? "noMatch" : "noTunnels"));
  if(compact){
    return make("div",{className:"overview-rows"},rows.map(row=>{
      const chart=make("canvas",{className:"row-spark","aria-hidden":"true",width:160,height:48});
      drawMetricSpark(chart,"rx",state.tunnelSeries.get(row.name)||[],row.status==="failed"?"--fleet-failed":"--chart-rx");
      return make("article",{className:"overview-row"},
        make("span",{className:"overview-name"},glyph(engineIcon(row.engine)),make("span",{},make("strong",{},ltr(row.name)),make("small",{},t("engine")+": ",ltr(row.engine)))),
        row.status==="active"?tag(t("active"),"good"):serviceStatus(row.status),chart,
        make("div",{className:"row-rates"},...["rx","tx"].map(key=>make("span",{className:key},glyph(key==="rx"?"download":"upload"),ltr(metricRate(row.throughput?.[key==="rx"?0:1]))))),
        button("⋮",{"aria-label":t("inspect")+" "+row.name,title:t("inspect"),onclick:()=>openTunnel(row.name)}));
    }));
  }
  const headers = ["name","engine","transport","direction","endpoint","throughput","status","actions"].map(t);
  return table(headers,rows.map(row => [
    make("strong",{},ltr(row.name)),ltr(row.engine),ltr(row.transport),
    t(row.direction),make("code",{},ltr(row.endpoint || "—")),
    row.throughput ? ltr(row.throughput.map(rate).join(" / ")) : "—",serviceStatus(row.status),
    make("div",{className:"row-actions"},button(t("inspect"),{onclick:() => openTunnel(row.name)}))
  ]));
}

function actualListenPort(row){
  // Snapshot publishes a tunnel endpoint, not necessarily a local forwarding port.
  // Show explicit port when present; never guess one from a remote endpoint.
  const port=row.listenPort??row.port??row.tunnelPort;
  return Number.isInteger(port)&&port>=1&&port<=65535?String(port):"—";
}
function rosterRate(v){return Number.isFinite(v)?num(v,1):"—";}
function entLastChange(name){
  const event=(timeline.events||[]).filter(e=>e.name===name&&Number.isFinite(e.at)).sort((a,b)=>b.at-a.at)[0];
  return event?eventClock(event.at):"—";
}
function entEventAgo(at){
  if(!Number.isFinite(at))return "—";const elapsed=Math.max(0,Math.floor(Date.now()/1000-at));
  const [value,unit]=elapsed>=86400?[Math.floor(elapsed/86400),"day"]:elapsed>=3600?[Math.floor(elapsed/3600),"hour"]:elapsed>=60?[Math.floor(elapsed/60),"minute"]:[elapsed,"second"];
  return new Intl.RelativeTimeFormat(state.lang,{style:"short",numeric:"auto"}).format(-value,unit);
}
function entLastChangeAgo(name){
 const event=(timeline.events||[]).filter(e=>e.name===name&&Number.isFinite(e.at)).sort((a,b)=>b.at-a.at)[0];
 if(!event)return "—";
 const elapsed=Math.max(0,Math.floor(Date.now()/1000-event.at));
 const [value,unit]=elapsed>=86400?[Math.floor(elapsed/86400),"day"]:elapsed>=3600?[Math.floor(elapsed/3600),"hour"]:elapsed>=60?[Math.floor(elapsed/60),"minute"]:[elapsed,"second"];
 return new Intl.RelativeTimeFormat(state.lang,{style:"short",numeric:"auto"}).format(-value,unit);
}
function rosterTable(rows){
  const headers=["",t("name"),t("engine"),t("status"),t("endpoint"),t("entLiveBandwidth"),t("entLastChange"),""];
  return make("div",{className:"table-scroll v7-roster-wrap"},make("table",{className:"v7-roster"},
    make("thead",{},make("tr",{},headers.map(h=>make("th",{scope:"col"},h)))),
    make("tbody",{},rows.map(row=>make("tr",{"data-roster-row":row.name},
      make("td",{},row.engine==="manual-ip"?null:make("input",{type:"checkbox","data-pick":row.name,"aria-label":row.name,onchange:event=>{if(event.target.checked)chosen.add(row.name);else chosen.delete(row.name);updateBatch();}})),
      make("td",{},button([glyph(engineIcon(row.engine)),ltr(row.name)],{className:"button roster-name","aria-label":t("inspect")+" "+row.name,onclick:()=>selectTopology(row.name,"roster")})),
      make("td",{},ltr(enterpriseEngineName(row.engine))),make("td",{},serviceStatus(row.status)),make("td",{className:"ent-roster-endpoint",title:shown(row.endpoint)},ltr(row.endpoint)),
      make("td",{className:"ent-roster-bandwidth"},make("div",{},glyph("download"),make("span",{"data-roster-rx":""},headlineRate(row.throughput?.[0]))),make("div",{},glyph("upload"),make("span",{"data-roster-tx":""},headlineRate(row.throughput?.[1])))),
      make("td",{"data-roster-change":"",title:entLastChange(row.name)},entLastChangeAgo(row.name)),
      make("td",{},button("⋯",{className:"button roster-ellipsis","aria-label":t("inspect")+" "+row.name,onclick:()=>openTunnel(row.name)}))
    )))));
}
function renderTunnels(always = false) {
  const query = $("tunnel-search").value.trim().toLowerCase();
  const status = $("status-filter"), engine = $("engine-filter");
  const selectedStatus = status.value, selectedEngine = engine.value;
  const tunnels = state.snapshot.tunnels;
  const engines = [...new Set(tunnels.map(row => row.engine))].sort();
  const pings=tunnels.filter(row=>row.status==="active"&&row.peer).map(row=>state.tunnelPings.get(row.name)?.latency).filter(Number.isFinite);
  const average=pings.length?pings.reduce((a,b)=>a+b,0)/pings.length:null;
  const stats = [
    ["tunnels",num(tunnels.length),"tunnels"],["active",num(tunnels.filter(row => row.status === "active").length),"runningTunnel"],
    ["entTXTotal",headlineRate(state.snapshot.metrics.tx),"upload"],["entRXTotal",headlineRate(state.snapshot.metrics.rx),"download"],
    ["entAverageRTT",Number.isFinite(average)?displayNumber(average)+" ms":"—","watchdog"]
  ];
  const tally = $("tunnel-stats");
  const tallyKey = JSON.stringify([state.lang,stats]);
  if (tally.dataset.key !== tallyKey) {
    tally.dataset.key = tallyKey;
    tally.replaceChildren(...stats.map(([label,count,icon]) =>
    make("article",{className:"card metric tally"},make("div",{className:"metric-info"},
      make("span",{},t(label)),make("strong",{},count)),make("span",{className:"node-icon","aria-hidden":"true"},glyph(icon)))));
  }
  const filterKey = JSON.stringify([state.lang,engines]);
  if (filterKey !== state.filterKey) {
    state.filterKey = filterKey;
    status.replaceChildren(...[["","filterStatus"],["active","activeService"],["inactive","inactive"],["failed","failed"],["activating","activating"],["unknown","unknown"]]
      .map(([id,label]) => make("option",{value:id},t(label))));
    engine.replaceChildren(make("option",{value:""},t("filterEngine")),...engines.map(id => make("option",{value:id},id)));
    status.value = selectedStatus;
    $("ent-status-shortcut").replaceChildren(...Array.from(status.options).map(option=>option.cloneNode(true)));
    engine.value = engines.includes(selectedEngine) ? selectedEngine : "";
  }
  $("ent-status-shortcut").value=status.value;
  let rows = tunnels.filter(row => [row.name,row.engine,row.transport,row.endpoint].join(" ").toLowerCase().includes(query)
    && (!status.value || status.value === row.status) && (!engine.value || engine.value === row.engine));
  const sorting=$("sort-by").value;
  if(sorting==="rate")rows.sort((a,b)=>(flowRate(b)??-1)-(flowRate(a)??-1));
  else if(sorting==="failed")rows.sort((a,b)=>Number(b.status==="failed")-Number(a.status==="failed"));
  else rows.sort((a,b)=>a.name.localeCompare(b.name,"en",{numeric:true}));
  const selection=new Set(rows.filter(r=>r.engine!=="manual-ip").map(r=>r.name));
  if(!working)for(const name of chosen)if(!selection.has(name))chosen.delete(name);
  const searchKey=JSON.stringify([query,status.value,engine.value,sorting]);
  if(state.searchKey!==searchKey){state.searchKey=searchKey;state.pageIndex=0;}
  const size=24, pages=Math.max(1,Math.ceil(rows.length/size));
  const expandedIndex=state.tunnel?rows.findIndex(r=>r.name===state.tunnel.name):-1;
  state.pageIndex=expandedIndex>=0?Math.floor(expandedIndex/size):Math.max(0,Math.min(pages-1,state.pageIndex||0));
  $("tunnel-pages").hidden=pages===1||expandedIndex>=0;
  $("tunnel-prev").disabled=state.pageIndex===0;
  $("tunnel-next").disabled=state.pageIndex===pages-1;
  setText("tunnel-page-number",num(state.pageIndex+1)+" / "+num(pages));
  rows=rows.slice(state.pageIndex*size,(state.pageIndex+1)*size);
  topology.roster.rows=rows;
  visibleNames=rows.filter(r=>selection.has(r.name)).map(r=>r.name);
  const key = JSON.stringify([state.lang,state.tunnel?.name,mobileTopology(),rows.map(row =>
    [row.name,row.engine,row.transport,row.direction,row.role,row.status,row.endpoint,row.peer,row.speedTest])]);
  if (always || key !== state.tableKey) {
    state.tableKey = key;
    $("tunnels-table").replaceChildren(rows.length
      ? (mobileTopology()?make("div",{className:"tunnel-cards"},rows.map(tunnelCard)):rosterTable(rows))
      : message(t(tunnels.length ? "noMatch" : "noTunnels")));
  }
  updateBatch();
  $("tunnels-table").querySelectorAll("[data-tunnel-card]").forEach((card,index) => {
    const row = rows[index];
    if (!row) return;
    card.querySelector('[data-live="rx"]').textContent = headlineRate(row.throughput?.[0]);
    card.querySelector('[data-live="tx"]').textContent = headlineRate(row.throughput?.[1]);
    card.querySelector('[data-live="today"]').textContent = volume(sumTraffic(row.traffic?.today));
    card.querySelector('[data-live="ping"]').textContent = pingLabel(row);
  });
  for(const tr of $("tunnels-table").querySelectorAll("[data-roster-row]")){const row=rows.find(r=>r.name===tr.dataset.rosterRow);if(!row)continue;tr.querySelector("[data-roster-rx]").textContent=headlineRate(row.throughput?.[0]);tr.querySelector("[data-roster-tx]").textContent=headlineRate(row.throughput?.[1]);const eventCell=tr.querySelector("[data-roster-change]");eventCell.textContent=entLastChangeAgo(row.name);eventCell.title=entLastChange(row.name);}
  renderRosterTopology();
}

function renderEnterpriseBenchActions(){
  const modes=["coordinator","peer","overal-smart","speed"];
  const mode=make("select",{id:"enterprise-bench-mode","aria-label":t("enterpriseTestType")},modes.map(key=>make("option",{value:key},t(key))));
  mode.value=modes.includes(state.enterpriseBenchMode)?state.enterpriseBenchMode:"coordinator";
  const runText=make("span",{},mode.value==="coordinator"?t("enterpriseRunBenchmark"):t("toolOpen"));
  const summaryText=make("small",{id:"enterprise-bench-mode-summary"},t(mode.value)+" · "+t(enterpriseBenchMetric));
  const run=button([make("span",{className:"ent-run-icon","aria-hidden":"true"},glyph("runningTunnel")),runText],{id:"enterprise-bench-run",onclick:()=>{const key=mode.value;if(!modes.includes(key))return;if(key==="speed")navigate("speed");else openFlow(key);}},"primary");
  mode.addEventListener("change",()=>{state.enterpriseBenchMode=mode.value;runText.textContent=mode.value==="coordinator"?t("enterpriseRunBenchmark"):t("toolOpen");summaryText.textContent=t(mode.value)+" · "+t(enterpriseBenchMetric);});
  const direction=make("div",{className:"enterprise-config-direction",role:"group","aria-label":t("enterprisePlotMetric")},["rx","tx"].map(key=>button((key==="rx"?"↓ ":"↑ ")+t(key),{"data-plot-direction":key,"aria-pressed":String(enterpriseBenchMetric===key),onclick:()=>{enterpriseBenchMetric=key;recentBench();}})));
  const fields=make("div",{className:"enterprise-bench-mode-fields"},
    make("label",{className:"form-field"},make("span",{},t("enterpriseTestType")),mode),
    make("div",{className:"form-field"},make("span",{},t("engine")),make("output",{id:"enterprise-bench-active-engine",className:"enterprise-bench-readonly"},"—")),
    make("div",{className:"form-field"},make("span",{},t("enterprisePlotMetric")),direction),
    make("div",{className:"form-field"},make("span",{},t("advTransport")),make("output",{id:"enterprise-bench-active-transport",className:"enterprise-bench-readonly"},"—")));
  $("benchmark-actions").replaceChildren(make("details",{className:"enterprise-bench-config-details",open:mobileTopology()?null:""},
    make("summary",{},glyph("layers"),make("span",{},make("strong",{},t("enterpriseRunConfig")),summaryText),glyph("down")),fields,run));
}
function renderActions() {
  renderEnterpriseBenchActions();
  const cards=[["direct-multi","⇄"],["tailscale","⇄"],["watchdog","⌁"],["mtu","↔"],["tune","⌘"],["backup","↓"],["restore","↑"]];
  $("tool-actions").replaceChildren(...cards.map(([key,icon])=>make("article",{className:"card tool-card"},
    make("span",{className:"node-icon","aria-hidden":"true"},glyph(key)),make("h2",{},t(key)),make("p",{},t(key+"Desc")),
    button(t("toolOpen"),{onclick:()=>key==="tailscale"?openTailscale():key==="direct-multi"?openDirect():openFlow(key)}))));
}

async function openDirect() {
  await navigate("tools");
  $("direct-card").hidden = false;
  $("direct-card").scrollIntoView({block:"nearest"});
  await directRequest();
}

async function directRequest(data) {
  const card = $("direct-card"), view = $("direct-view");
  if (card.getAttribute("aria-busy") === "true") return;
  const revision = state.authRevision;
  card.setAttribute("aria-busy","true");
  const controls = card.querySelectorAll("button, select, input");
  controls.forEach(control => { control.disabled = true; });
  try {
    const result = await api("/api/direct-multitunnel",data);
    if (revision !== state.authRevision) return;
    if (data?.action === "logs") {
      $("direct-logs").textContent = result.logs || "—";
      return;
    }
    renderDirect(result);
    if (data) toast(t("success"));
  } catch (error) {
    if (revision === state.authRevision) {
      toast(tr(error.message),true);
      if (!data) view.replaceChildren(message(tr(error.message)));
    }
  } finally {
    card.removeAttribute("aria-busy");
    controls.forEach(control => { control.disabled = false; });
  }
}

function renderDirect(result) {
  const mode = make("select",{dir:"ltr"},result.modes.map(row =>
    make("option",{value:row.id},row.label + (row.installed ? " ✓" : ""))));
  const offline = make("input",{type:"checkbox"});
  const install = make("form",{className:"workflow-prompt",onsubmit:event=>{
    event.preventDefault();
    directRequest({action:"install",mode:mode.value,offline:offline.checked});
  }},mode,make("label",{className:"check-label"},offline,t("directOffline")),
  make("button",{type:"submit",className:"button primary"},t("directInstall")));
  const engine = make("select",{dir:"ltr"},Object.keys(result.locations).map(value=>make("option",{value},value)));
  const locations = make("div",{className:"log-toolbar"});
  const http = make("input",{type:"checkbox"});
  const httpLabel = make("label",{className:"check-label"},http,t("directHTTP"));
  function showLocations() {
    const regions = result.locations[engine.value] || [];
    const boxes = regions.map(country => {
      const box = make("input",{type:"checkbox",name:"direct-country",value:country});
      return [box,make("label",{className:"check-label",dir:"ltr"},box,country)];
    });
    const all = make("input",{type:"checkbox",onchange:event=>{
      for (const [input] of boxes) input.checked=event.target.checked;
    }});
    httpLabel.hidden = engine.value !== "psiphon";
    locations.replaceChildren(make("label",{className:"check-label"},all,t("directAll")),
      ...boxes.map(([,label])=>label));
  }
  engine.addEventListener("change",showLocations);
  showLocations();
  const add = Object.keys(result.locations).length ? make("form",{
    className:"workflow-prompt",onsubmit:event=>{
      event.preventDefault();
      const countries=[...locations.querySelectorAll("input[name=\"direct-country\"]:checked")].map(input=>input.value);
      if(countries.length) directRequest({action:"add",engine:engine.value,countries,http:engine.value==="psiphon" && http.checked});
    }},engine,locations,httpLabel,make("button",{type:"submit",className:"button primary"},t("directAdd")),
    button(t("cancel"),{onclick:()=>{ http.checked=false; showLocations(); }})) : null;
  const rows = result.entries.map(row=>[
    ltr(row.engine),ltr(row.country),
    ltr(joined(" · ",row.socks == null ? "—" : "127.0.0.1:"+row.socks,...(row.http ? ["HTTP 127.0.0.1:"+row.http] : []))),
    serviceStatus(row.status || "unknown"),
    make("div",{className:"inline-actions"},...[["start","start"],["stop","stop"],["logs","logs"],["remove","delete"]].map(([action,label])=>
      button(t(label),{onclick:()=>{
        if(action!=="remove" || window.confirm(t("directRemoveConfirm"))) directRequest({action,engine:row.engine,country:row.country});
      }}))),
  ]);
  const group = rows.length ? make("div",{className:"inline-actions"},
    button(t("directStartAll"),{onclick:()=>directRequest({action:"start_all"})}),
    button(t("directStopAll"),{onclick:()=>directRequest({action:"stop_all"})})) : null;
  replace($("direct-view"),install,add,group,rows.length ? table([t("engine"),t("name"),t("endpoint"),t("status"),t("actions")],rows) :
    make("p",{className:"muted"},t("directNoRows")),
    make("pre",{id:"direct-logs",className:"tech-output",dir:"ltr"}),
    button(t("directUninstall"),{onclick:()=>{
      if(window.confirm(t("directUninstallConfirm"))) directRequest({action:"uninstall",confirm:"uninstall"});
    }},"danger"));
}

$("direct-refresh").addEventListener("click",()=>directRequest());

async function openTailscale() {
  await navigate("tools");
  $("tailscale-card").hidden = false;
  $("tailscale-card").scrollIntoView({block:"nearest"});
  await tailscaleAction();
}

async function tailscaleAction(data) {
  const root = $("tailscale-card");
  if (root.getAttribute("aria-busy") === "true") return;
  const revision = state.authRevision;
  root.setAttribute("aria-busy", "true");
  const controls = [$("ts-setup"),$("ts-refresh"), ...$("ts-form").querySelectorAll("button")];
  controls.forEach(control => {control.disabled = true;});
  $("ts-status").replaceChildren(message(t("tsBusy")));
  try {
    const result = await api("/api/tailscale", data);
    if (revision !== state.authRevision) return;
    if (result.service) {
      $("ts-status").replaceChildren();
      toast(t("success"));
      navigate("tunnels");
      poll();
      return;
    }
    const labels = {
      "Running":["Connected","متصل"],
      "NeedsLogin":["Login required","نیاز به ورود"],
      "Stopped":["Stopped","متوقف"],
      "NeedsMachineAuth":["Device approval required","نیاز به تأیید دستگاه"],
      "Not installed":["Not installed","نصب نشده"],
      "Daemon unavailable":["Daemon unavailable","سرویس در دسترس نیست"],
      "Direct":["Direct","مستقیم"], "DERP":["DERP","رلهٔ DERP"],
      "Peer relay":["Peer relay","رلهٔ همتا"], "Idle":["Idle","بدون ترافیک جاری"],
    };
    const localized = key => labels[key]?.[state.lang === "fa" ? 1 : 0] ?? shown(key);
    const peers = result.peers ?? [];
    const selected = $("ts-peer").value;
    $("ts-peer").replaceChildren(...peers.map(peer =>
      make("option",{value:peer.ip}, [peer.name,peer.ip].filter(Boolean).join(" · "))));
    if (peers.some(peer => peer.ip === selected)) $("ts-peer").value = selected;
    $("ts-form").hidden = result.state !== "Running" || !peers.length;
    replace($("ts-status"),
      make("p",{},localized(result.state),result.addresses?.length ? ltr(" · " + result.addresses.join(" / ")) : null),
      result.login ? make("a",{className:"button primary",href:result.login,target:"_blank",rel:"noopener noreferrer"},t("tsLogin")) : null,
      peers.length ? table([t("tsPeer"),t("status")],peers.map(peer =>
        [ltr([peer.ip,peer.name].filter(Boolean).join(" · ")),localized(peer.path)])) : null);
  } catch (error) {
    if (revision === state.authRevision) $("ts-status").replaceChildren(message(error.message));
  } finally {
    root.removeAttribute("aria-busy");
    controls.forEach(control => {control.disabled = false;});
  }
}

function addTailscaleForward() {
  const rows = $("ts-forwards");
  if (rows.children.length >= 8) return;
  const field = (key, name) => make("label",{},make("span",{"data-text":key},t(key)),
    make("input",{type:"number",name,min:1,max:65535,required:"",dir:"ltr"}));
  const protocol = make("select",{name:"proto","aria-label":t("tsProto")},
    ...["tcp","udp","both"].map(value => make("option",{value},value.toUpperCase())));
  const row = make("div",{className:"tool-grid"},field("tsBind","bind"),field("tsTarget","target"),
    make("label",{},make("span",{"data-text":"tsProto"},t("tsProto")),protocol),
    rows.children.length ? button(glyph("close"),{"aria-label":t("remove"),onclick:() => row.remove()}) : null);
  rows.append(row);
}

$("ts-refresh").addEventListener("click",() => tailscaleAction());
$("ts-setup").addEventListener("click",() => tailscaleAction({action:"setup"}));
$("ts-from-create").addEventListener("click",openTailscale);
$("ts-add").addEventListener("click",addTailscaleForward);
$("ts-form").addEventListener("submit",event => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const listen = form.get("listen");
  if (!window.confirm(t(listen === "0.0.0.0" ? "tsPublicApply" : "tsApply"))) return;
  const ports = form.getAll("bind").map((bind,i) => ({bind,target:form.getAll("target")[i],proto:form.getAll("proto")[i]}));
  tailscaleAction({action:"forward",name:form.get("name"),foreign_ip:form.get("foreign_ip"),listen,ports});
});
addTailscaleForward();

Object.assign(translations,{
  entStack:["Software layers (exploded view)","نمای انفجاری لایه‌های نرم‌افزاری"],
  entStackHint:["Application stack & reported health","لایه‌های نرم‌افزار و سلامت گزارش‌شده"],
  entCoreInventory:["Installed engines","موتورهای نصب‌شده"],
  entCoreDetails:["Engine details","جزئیات موتور"],
  entSelectCore:["Select engine","انتخاب موتور"],
  entVerified:["Verified builds","نسخه‌های تأییدشده"],
  entIdentity:["Identity","هویت"],entPermissions:["Permissions","مجوزها"],
  entSecurity:["Security","امنیت"],entSecuritySubtitle:["TOTP · audit · backup","ورود دومرحله‌ای، گزارش و پشتیبان"],
  entSecurityPosture:["Security posture","وضعیت امنیت"],
  entSecurityHint:["Review account permissions and sign-in protection without changing server privileges.","مجوز حساب‌ها و امنیت ورود را بدون تغییر سطح دسترسی سرور بررسی کنید."],
  entRoot:["Root access","دسترسی روت"],entRootPreserved:["Unchanged","بدون تغییر"],
  entPerAccount:["Per-account TOTP","ورود دومرحله‌ای هر حساب"],entLocal:["Local","محلی"],
  entBackupRestore:["Backup & restore","پشتیبان و بازیابی"],
  entUpdates:["Updates","به‌روزرسانی"],entUpdateHint:["Use Update Kerov in the CLI for release updates. Existing access and tunnel configuration are preserved by the installer.","برای دریافت نسخهٔ جدید از Update Kerov در CLI استفاده کنید. نصب‌کننده سطح دسترسی و پیکربندی تونل‌ها را حفظ می‌کند."],
  entRouteEditor:["Route editor","ویرایشگر مسیر"],
  entBackends:["Backends","مسیرهای خروجی"],
  entDiagnosticWarnings:["Reported remediation issues","موارد گزارش‌شده برای رفع مشکل"],
  entFilePath:["Binary path","مسیر فایل اجرایی"],
  entVersion:["Version","نسخه"],
  entEngineBinaries:["Engine binaries","فایل‌های اجرایی موتورها"],entHost:["Host","میزبان"],entRequiredMissing:["Required missing","ضروریِ مفقود"],entOptionalMissing:["Optional missing","اختیاریِ مفقود"],
  entCheckedServices:["Checked services","سرویس‌های بررسی‌شده"],entInstalled:["Present","موجود"],entNotReady:["Not ready","آماده نیست"],entReports:["Reported","گزارش‌شده"],
  entPanelVersion:["Panel version","نسخهٔ پنل"],entCoreHealth:["Binary health","سلامت فایل‌های اجرایی"],entModified:["Last modified","آخرین تغییر"],entSize:["File size","حجم فایل"],
  entAccounts:["Accounts","حساب‌ها"],entRoles:["Roles","نقش‌ها"],entAuditEvents:["Recent events","رویدادهای اخیر"],
  entGeneral:["Account security","امنیت حساب"],entUsers:["Users & permissions","کاربران و مجوزها"],entTOTP:["Two-factor authentication (2FA)","احراز هویت دومرحله‌ای (۲FA)"],
  entGeneralHint:["Root access preserved · change password","دسترسی روت محفوظ · تغییر رمز"],entUsersHint:["Review scoped panel accounts","بررسی حساب‌های پنل و سطح دسترسی"],entTOTPDesc:["Per-account TOTP","رمز یکبارمصرف هر حساب"],entAuditDesc:["Review administrative activity","بررسی فعالیت مدیریتی"],entBackupHint:["Signed backups & recovery","پشتیبان امضاشده و بازیابی"],entUpdateShort:["Installed version & CLI updates","نسخهٔ نصب‌شده و به‌روزرسانی CLI"],
  entDoctorSubtitle:["Deep diagnostic for system health, software layers and services.","بررسی جامع سلامت سیستم، لایه‌های نرم‌افزار و سرویس‌ها."],
  entLayerSubtitle:["Application stack and runtime relationship","لایه‌های برنامه و ارتباط اجرایی"],
  entDistribution:["Current distribution","توزیع کنونی"],entCurrentVersion:["Current version","نسخهٔ فعلی"],entNotAvailable:["Not available","دردسترس نیست"],entBalanceLabel:["Load Balancer","توزیع‌کنندهٔ بار"],
  entSessionAge:["Session expiration","پایان اعتبار نشست"],entAuditLimit:["Recent-event limit","سقف رویدادهای اخیر"],entAuditFileCap:["Audit file size limit","سقف حجم فایل گزارش"],entBackendTraffic:["Traffic by backend","ترافیک مسیرهای خروجی"],entTrafficSamples:["Waiting for measured traffic samples…","در انتظار نمونه‌های ترافیک اندازه‌گیری‌شده…"],entLastChecked:["Last checked","آخرین بررسی"],entRoutingReady:["Ready paths","مسیرهای آماده"],entLatestReport:["Latest run","آخرین اجرا"],entFullReport:["Full diagnostic details","جزئیات کامل بررسی"],entUsersManage:["Manage users","مدیریت کاربران"],entViewAudit:["View logs","نمایش گزارش‌ها"],entTOTPEnabled:["TOTP configured","رمز یکبارمصرف تنظیم شده"],entReportSnapshot:["Latest diagnostic results","نتایج آخرین بررسی"],entReportCheck:["Check","بررسی"],entReportResult:["Result","نتیجه"],entReportTime:["Checked at","زمان بررسی"],entReportDetail:["Service details","جزئیات سرویس‌ها"],entAccountsProtected:["TOTP-enabled accounts","حساب‌های دارای رمز یکبارمصرف"],entLastAudit:["Latest event","آخرین رویداد"],entAuditRecorded:["Recent recorded events","رویدادهای ثبت‌شده اخیر"],entRootStatus:["Root access","دسترسی روت"],entAccountPassword:["Administrator password","رمز عبور مدیر"],entPasswordChange:["Change password","تغییر رمز"],entAllAccounts:["Total accounts","کل حساب‌ها"],entServerRole:["Account roles","نقش‌های حساب"],entAuditCurrent:["Audit events","رویدادهای گزارش"],entScopeReview:["Manage users","مدیریت کاربران"],entAuthMethod:["Authentication method","روش احراز هویت"],entCheckCount:["Checks","بررسی"],entHealthyCount:["Healthy","سالم"],entIssuesCount:["Issues","ایرادات"]
});
let enterpriseGlassSerial=0,enterpriseCoreSelection=null;
if(typeof matchMedia==="function"){
  const settingsNarrow=matchMedia("(max-width:850px)");
  const setSettingsDrawers=()=>document.querySelectorAll("#settings .enterprise-setting-details").forEach(d=>{d.open=!settingsNarrow.matches&&(d.classList.contains("enterprise-settings-backup")||d.classList.contains("enterprise-settings-update"));});
  setSettingsDrawers();settingsNarrow.addEventListener?.("change",setSettingsDrawers);
}
// The glass is drawn as four distinct curved surfaces, not a flat card or
// baked screenshot. Labels remain real HTML and carry only observed values.
function enterpriseGlassArt(tone="unknown",variant="stack") {
  const id="ent-crystal-"+(++enterpriseGlassSerial);
  const wide=variant==="doctor",base=variant==="base";
  const svg=advancedSVG("svg",{class:"enterprise-glass-art "+tone,viewBox:"0 0 640 144",preserveAspectRatio:"none","aria-hidden":"true"});
  const defs=advancedSVG("defs");
  const linear=(key,x1,y1,x2,y2,stops)=>{
    const g=advancedSVG("linearGradient",{id:id+key,x1,y1,x2,y2});
    for(const [offset,cls] of stops)g.append(advancedSVG("stop",{offset,class:cls}));
    defs.append(g);
  };
  linear("-top","0%","0%","0%","100%",[["0%","ent-crystal-mid"],["18%","ent-crystal-dark"],["55%","ent-crystal-clear"],["83%","ent-crystal-dark"],["100%","ent-crystal-mid"]]);
  linear("-front","0%","0%","0%","100%",[["0%","ent-crystal-mid"],["12%","ent-crystal-clear"],["55%","ent-crystal-dark"],["85%","ent-crystal-mid"],["100%","ent-crystal-bright"]]);
  linear("-side","0%","0%","100%","100%",[["0%","ent-crystal-bright"],["30%","ent-crystal-dark"],["80%","ent-crystal-clear"],["100%","ent-crystal-mid"]]);
  linear("-edge","0%","0%","100%","0%",[["0%","ent-crystal-white"],["25%","ent-crystal-mid"],["58%","ent-crystal-bright"],["83%","ent-crystal-mid"],["100%","ent-crystal-white"]]);
  const rim=advancedSVG("radialGradient",{id:id+"-rim",cx:"50%",cy:"47%",r:"62%"});
  for(const [offset,cl] of [["0%","ent-rim-empty"],["58%","ent-rim-empty"],["91%","ent-rim-color"],["100%","ent-rim-highlight"]])rim.append(advancedSVG("stop",{offset,class:cl}));
  defs.append(rim);
  const top=wide
    ?"M 25 55 Q 11 58 11 65 Q 11 72 26 75 L 160 96 Q 191 101 220 99 L 605 78 Q 629 76 629 66 Q 629 59 615 55 L 469 7 Q 455 2 437 5 Z"
    :"M 28 39 Q 10 43 12 51 Q 14 60 33 65 L 269 99 Q 319 109 371 99 L 608 65 Q 627 61 629 51 Q 631 43 612 39 L 351 6 Q 320 2 289 6 Z";
  const front=wide
    ?"M 11 65 Q 11 72 26 75 L 160 96 Q 191 101 220 99 L 605 78 Q 629 76 629 66 L 629 113 Q 629 123 606 126 L 221 141 Q 187 144 159 140 L 27 121 Q 11 119 11 108 Z"
    :"M 12 51 Q 14 60 33 65 L 269 99 Q 319 109 371 99 L 608 65 Q 627 61 629 51 L 629 96 Q 629 108 609 112 L 373 139 Q 320 145 267 139 L 32 112 Q 12 108 12 97 Z";
  const side=wide
    ?"M 11 65 Q 11 72 26 75 L 160 96 Q 191 101 220 99 L 221 141 Q 187 144 159 140 L 27 121 Q 11 119 11 108 Z"
    :"M 12 51 Q 14 60 33 65 L 269 99 Q 319 109 320 104 L 320 142 Q 293 142 267 139 L 32 112 Q 12 108 12 97 Z";
  const edge=wide
    ?"M 11 65 Q 11 72 26 75 L 160 96 Q 191 101 220 99 L 605 78 Q 629 76 629 66"
    :"M 12 51 Q 14 60 33 65 L 269 99 Q 319 109 371 99 L 608 65 Q 627 61 629 51";
  const bottom=wide
    ?"M 27 121 L 159 140 Q 187 144 221 141 L 606 126 Q 629 123 629 113"
    :"M 32 112 L 267 139 Q 320 145 373 139 L 609 112 Q 629 108 629 96";
  const clip=advancedSVG("clipPath",{id:id+"-clip"},[advancedSVG("path",{d:top})]);defs.append(clip);
  const streaks=advancedSVG("g",{class:"ent-crystal-reflection","clip-path":"url(#"+id+"-clip)"});
  for(let i=0;i<(base?18:0);i++)streaks.append(advancedSVG("path",{d:`M ${-160+i*(base?42:145)} 0 L ${180+i*(base?42:145)} 144`}));
  if(base)for(let i=0;i<30;i++)streaks.append(advancedSVG("path",{d:`M ${-190+i*41} 140 L ${130+i*41} 0`}));
  svg.append(defs,
    advancedSVG("path",{class:"ent-crystal-halo",d:front}),
    advancedSVG("path",{class:"ent-crystal-body",d:front,fill:"url(#"+id+"-front)"}),
    advancedSVG("path",{class:"ent-crystal-side",d:side,fill:"url(#"+id+"-side)"}),
    advancedSVG("path",{class:"ent-crystal-face",d:top,fill:"url(#"+id+"-top)"}),advancedSVG("path",{class:"ent-crystal-lens",d:top,fill:"url(#"+id+"-rim)"}),streaks,
    advancedSVG("path",{class:"ent-crystal-edge",d:edge,stroke:"url(#"+id+"-edge)"}),
    advancedSVG("path",{class:"ent-crystal-bottom",d:bottom}),
    advancedSVG("path",{class:"ent-crystal-spec",d:wide?"M 25 55 L 437 5 Q 455 2 469 7 L 615 55":"M 28 39 L 289 6 Q 320 2 351 6 L 612 39"}));
  if(base)svg.classList.add("ent-crystal-base");
  return svg;
}
function enterpriseLayer(content,tone="unknown",extra="",variant="stack") {
  return make("div",{className:"enterprise-layer "+tone+" "+extra},enterpriseGlassArt(tone,variant),
    make("div",{className:"enterprise-layer-content"},content));
}
function enterprisePlatform(kind="core"){
  const art=enterpriseGlassArt("good","base");
  art.classList.remove("enterprise-glass-art");art.classList.add("enterprise-platform-art");
  return make("div",{className:"enterprise-platform "+kind,"aria-hidden":"true"},
    art,
    kind==="doctor"?advancedSVG("svg",{class:"enterprise-platform-diamond",viewBox:"0 0 180 100","aria-hidden":"true"},[
      advancedSVG("path",{class:"enterprise-diamond-bottom",d:"M9 49 Q9 44 14 42 L85 18 Q90 16 95 18 L166 42 Q171 44 171 49 L171 58 Q171 63 166 65 L95 91 Q90 93 85 91 L14 65 Q9 63 9 58Z"}),
      advancedSVG("path",{class:"enterprise-diamond-top",d:"M14 42 L85 18 Q90 16 95 18 L166 42 Q176 47 166 52 L95 77 Q90 79 85 77 L14 52 Q4 47 14 42Z"}),
      advancedSVG("path",{class:"enterprise-diamond-mark",d:"M67 36h11v13l21-13h16L92 52l16 10H94L82 54l-4 3v5H67Z"})
    ]):null);
}
function enterprisePortraitPane(kind="middle"){
  // A rounded upright thick glass plate with inset specular reflection.
  const svg=advancedSVG("svg",{class:"enterprise-portrait-pane "+kind,viewBox:"0 0 280 245",preserveAspectRatio:"none","aria-hidden":"true"});
  const id="ent-pane-"+(++enterpriseGlassSerial),defs=advancedSVG("defs");
  const glow=advancedSVG("radialGradient",{id:id+"-fill",cx:".2",cy:".04",r:"1.25"});
  for(const [offset,cl] of [["0%","ent-pane-corner"],["22%","ent-pane-blue"],["55%","ent-pane-shadow"],["85%","ent-pane-clear"],["100%","ent-pane-blue"]])glow.append(advancedSVG("stop",{offset,class:cl}));
  const edge=advancedSVG("linearGradient",{id:id+"-edge",x1:"0%",y1:"0%",x2:"100%",y2:"100%"});
  for(const [offset,cl] of [["0%","ent-pane-rim"],["28%","ent-pane-edge"],["65%","ent-pane-dark-edge"],["100%","ent-pane-rim"]])edge.append(advancedSVG("stop",{offset,class:cl}));
  defs.append(glow,edge);
  const d=kind==="left"?"M 8 4 Q 2 4 2 12 L 2 232 Q 2 242 11 241 L 268 216 Q 276 215 276 205 L 276 36 Q 276 27 268 26 Z":
    kind==="right"?"M 12 27 Q 4 27 4 36 L 4 205 Q 4 214 12 216 L 269 241 Q 278 242 278 232 L 278 12 Q 278 3 269 4 Z":
      "M 10 8 Q 2 8 2 17 L 2 228 Q 2 237 11 237 L 268 237 Q 278 237 278 227 L 278 17 Q 278 8 268 8 Z";
  svg.append(defs,advancedSVG("path",{class:"ent-portrait-depth",d,transform:"translate(1 2)"}),advancedSVG("path",{class:"ent-portrait-face",d,fill:"url(#"+id+"-fill)",stroke:"url(#"+id+"-edge)"}));
  return svg;
}
function enterpriseResponsiveTable(headers,rows,compactLabels={}) {
  const wrapper=table(headers,rows);
  for(const row of wrapper.querySelectorAll("tbody tr"))
    Array.from(row.children).forEach((cell,index)=>{cell.dataset.label=headers[index];if(compactLabels[index])cell.dataset.compactLabel=compactLabels[index];});
  wrapper.classList.add("enterprise-responsive-table");
  return wrapper;
}
function renderCores() {
  const entries=Object.entries(state.cores||{});
  const root=$("core-grid"),summary=$("core-info"),inventory=state.inventory||{};
  if($("enterprise-core-time"))setText("enterprise-core-time",state.enterpriseCoreChecked?t("entLastChecked")+": "+new Date(state.enterpriseCoreChecked).toLocaleTimeString(state.lang==="fa"?"fa-IR":"en-GB"):"—");
  const readyCount=entries.filter(([,ready])=>ready===true).length;
  const absentCount=entries.filter(([,ready])=>ready===false).length;
  const verified=entries.filter(([core])=>inventory[core]?.match===true).length;
  if(!entries.length){summary.replaceChildren();root.replaceChildren(message(t("loading")));enterpriseCoreSelection=null;return;}
  const titleFor=name=>({backhaul:"Backhaul",rakhsh:"Rakhsh",overal:"Overal",ctunnel:"C-Tunnel",dagger:"DaggerConnect",brokennode:"BrokenNode",paqet:"paqet-plus",tailscale:"Tailscale"})[name]||name;
  const coreGlyph=name=>({backhaul:"tunnels",rakhsh:"horse",overal:"layers",ctunnel:"coreLink",tailscale:"balance"})[name]||"cores";
  summary.replaceChildren(make("div",{className:"enterprise-core-kpis"},
    [["cores",num(entries.length),"cores"],["installed",num(readyCount),"runningTunnel"],["missing",num(absentCount),"failedTunnel"],["entVerified",num(verified),"watchdog"],["entPanelVersion",document.querySelector(".brand small")?.textContent||"—","layers"],["uptime",uptime(state.snapshot?.metrics?.uptime),"uptime"]].map(([label,n,icon])=>make("div",{},glyph(icon),make("div",{},make("small",{},t(label)),make("strong",{dir:"auto"},n))))));
  const select=make("select",{"aria-label":t("entSelectCore")},entries.map(([key])=>make("option",{value:key},titleFor(key))));
  const stack=make("div",{className:"enterprise-glass-stack enterprise-core-stack"}), inspector=make("section",{className:"card enterprise-core-inspector"});
  const version=item=>item.version?String(item.version).replace(/^v?/i,"v"):t("unknownBuild");
  const isReady=ready=>ready===true?"good":ready===false?"bad":"unknown";
  const label=ready=>t(ready===true?"installed":ready===false?"missing":"unknown");
  function inspect(core,focus=false) {
    if(!entries.some(([key])=>key===core))core=(entries.find(([,ready])=>ready===false)||entries[0])[0];
    const idx=entries.findIndex(([key])=>key===core),item=inventory[core]||{},ready=entries[idx][1],start=Math.floor(idx/5)*5;
    enterpriseCoreSelection=core;select.value=core;
    for(const n of root.querySelectorAll(".enterprise-core-table [data-core-inventory]"))n.closest("tr").classList.toggle("enterprise-core-selected-row",n.dataset.coreInventory===core);
    stack.replaceChildren(...entries.slice(start,start+5).map(([name,value])=>{
      const selected=name===core,tone=isReady(value),entry=inventory[name]||{};
      return enterpriseLayer(make("button",{type:"button",className:"enterprise-core-select","data-enterprise-core":name,"aria-pressed":String(selected),onclick:()=>inspect(name,true)},
        glyph(coreGlyph(name)),make("div",{},make("strong",{dir:"auto"},titleFor(name)),make("span",{className:"enterprise-core-meta"},make("small",{},version(entry)),tag(label(value),tone)))),
        selected?"selected":tone);
    }),enterprisePlatform("core"));
    const readoutOpen=inspector.querySelector(".enterprise-core-readout")?.open??!mobileTopology();
    replace(inspector,
      make("h2",{},glyph("cores"),t("entCoreDetails")),
      make("details",{className:"enterprise-core-readout",open:readoutOpen?"":null},
        make("summary",{className:"enterprise-core-title"},glyph(coreGlyph(core)),make("div",{},make("strong",{dir:"auto"},titleFor(core)),make("small",{},t("entEngineBinaries"))),tag(label(ready),isReady(ready))),
      make("dl",{className:"enterprise-core-details"},[
        ["entVersion",version(item),"layers"],["status",label(ready),"watchdog"],["entFilePath",item.path||"—","cores"],
        ["entVerified",item.match==null?t("unknown"):t(item.match?"matched":"different"),"watchdog"],
        ["entSize",Number.isFinite(item.size)?volume(item.size):"—","disk"],
        ["entModified",Number.isFinite(item.modified)?new Date(item.modified*1000).toLocaleString(state.lang==="fa"?"fa-IR":"en-GB"):"—","uptime"]
      ].flatMap(([key,value,icon])=>[make("dt",{},glyph(icon),t(key)),make("dd",{dir:"auto"},value)])),
      item.sha256?make("details",{},make("summary",{},"SHA-256"),make("code",{dir:"ltr"},item.sha256)):null,
      item.error?message(item.error):null));
    if(focus)Array.from(stack.querySelectorAll("button")).find(node=>node.dataset.enterpriseCore===core)?.focus();
  }
  select.addEventListener("change",()=>inspect(select.value));
  inspect(enterpriseCoreSelection);
  const overview=make("div",{className:"enterprise-core-scene"},make("section",{className:"card enterprise-core-visual"},
    entries.length>5?make("div",{className:"card-heading"},make("label",{className:"enterprise-core-picker"},make("span",{},t("entSelectCore")),select)):null,stack),inspector);
  const list=make("section",{className:"card enterprise-core-table"},make("h2",{},t("entCoreInventory")),
    enterpriseResponsiveTable(["name","entVersion","status","entVerified","inspect"].map(t),entries.map(([core,ready])=>{
      const item=inventory[core]||{};
      return [make("strong",{dir:"auto","data-core-inventory":core},glyph(coreGlyph(core)),titleFor(core)),ltr(version(item)),tag(label(ready),isReady(ready)),
        item.match==null?"—":tag(t(item.match?"matched":"different"),item.match?"good":"warning"),
        button(t("referenceDetails"),{onclick:()=>{inspect(core);inspector.querySelector(".enterprise-core-readout").open=true;inspector.scrollIntoView({block:"nearest"});}})];
    })));
  root.replaceChildren(overview,list);
  for(const n of list.querySelectorAll("[data-core-inventory]"))n.closest("tr").classList.toggle("enterprise-core-selected-row",n.dataset.coreInventory===enterpriseCoreSelection);
}

function renderHistory() {
  recentBench();
  const rows=historyRows().map(([ts,peer,mode,engine,transport,dl,ul,rtt,p95,loss,rounds])=>[
    ltr(ts),ltr(peer),t(mode),ltr([engine,transport].filter(Boolean).join(" / ")),
    ltr(Number.isFinite(dl)||Number.isFinite(ul)?rate(dl)+" / "+rate(ul):"—"),ltr(num(rtt,1)),ltr(num(p95,1)),ltr(Number.isFinite(loss)?num(loss,1)+"%":"—"),num(rounds)]);
  $("history-table").replaceChildren(rows.length
    ? table(["when","localEndpoint","profile","transport","throughput","rtt","P95 (ms)","loss","testRounds"].map(t),rows)
    : message(t(state.history.length?"noMatch":"noHistory")));
}

async function refreshHistory() {
  try {
    state.history = (await api("/api/history")).history;
    renderHistory();
    if(state.page==="speed")renderSpeedMeter();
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

function managedSpeedCompatible(row) {
  return row.speedTest === true;
}

function startTunnelSpeed(name) {
  openFlow("managed", name);
}

function serviceControlKey(row){return row?JSON.stringify([row.name,row.engine,row.transport,row.endpoint,row.role,row.direction,row.status]):"";}
async function changeCardService(row, action, control) {
  const current=state.snapshot.tunnels.find(tunnel=>tunnel.name===row.name);
  if(state.viewer||!current||serviceControlKey(current)!==serviceControlKey(row)){
    toast(t("serviceChanged"),true);drawLivePage();return;
  }
  if (action === "stop" && !window.confirm(t("confirmStop"))) return;
  control.disabled = true;
  try {
    await api("/api/tunnel/" + encodeURIComponent(row.name) + "/" + action,{});
    await poll();
    if (!state.live) toast(t("controlApplied"));
  } catch (error) {
    toast(tr(error.message),true);
  } finally {
    control.disabled = false;
  }
}

function volume(value) {
  if (!Number.isFinite(value)) return "—";
  const units = ["B","KiB","MiB","GiB","TiB","PiB"];
  const index = Math.min(units.length - 1,Math.floor(Math.log(Math.max(1,value)) / Math.log(1024)));
  return displayNumber(value / 1024 ** index) + " " + units[index];
}

function pairSize(pair) {
  return Array.isArray(pair) && pair.some(Number.isFinite) ? pair.slice(0,2).map(v=>num(Number.isFinite(v)?v/2**30:null,1)).join(" / ")+" GiB" : "—";
}
function sumTraffic(pair) {
  return Array.isArray(pair) && Number.isFinite(pair[0]) && Number.isFinite(pair[1]) ? pair[0] + pair[1] : null;
}

function metricRate(value) {
  return Number.isFinite(value) ? displayNumber(value,value && value < 1 ? 3 : 1) + " Mbps" : "—";
}

function pingLabel(row) {
  const ping = state.tunnelPings.get(row.name);
  if (!ping || !row.peer || row.status !== "active") return "—";
  const label = Number.isFinite(ping.latency) ? displayNumber(ping.latency) + " ms" : t("noPeerReply");
  return Number.isFinite(ping.loss) && ping.loss > 0 ? label + " · " + displayNumber(ping.loss) + "%" : label;
}

function tunnelCard(row) {
  const expanded = state.tunnel?.name === row.name;
  const stat = (title, key, extra = "") => make("div",{className:"tunnel-stat " + extra},
    make("small",{},t(title)),make("strong",{dir:"ltr","data-live":key},"—"));
  return make("article",{className:"card tunnel-card" + (expanded ? " expanded" : "") + (row.status === "inactive" ? " stopped" : ""),
      "data-tunnel-card":row.name},
    row.engine==="manual-ip"?null:make("label",{className:"pick-box"},make("input",{type:"checkbox","data-pick":row.name,"aria-label":row.name,
      onchange:event=>{if(event.target.checked)chosen.add(row.name);else chosen.delete(row.name);updateBatch();}}),make("span",{},state.lang==="fa"?"انتخاب":"Select")),
    make("button",{type:"button",className:"tunnel-main","aria-expanded":String(expanded),"aria-controls":"tunnelDetail",
      onclick:() => {if(state.page==="tunnels")selectTopology(row.name,"roster");else openTunnel(row.name,true);}},
      make("div",{className:"card-top"},serviceStatus(row.status),
        make("span",{className:"muted",dir:"auto","data-live":"ping",title:t("lastProbe")},"—")),
      make("div",{className:"tunnel-title-row"},glyph(engineIcon(row.engine)),make("bdi",{className:"tunnel-name"},row.name),
        make("span",{className:"tunnel-subhead"},ltr(joined(" · ",row.engine,row.transport)))),
      make("div",{className:"tunnel-endpoint"},glyph("tunnels")," ",ltr(row.peer || row.endpoint || "—")),
      make("div",{className:"tunnel-metrics"},stat("rx","rx","accent-number"),stat("tx","tx"),stat("trafficToday","today")),
      make("div",{className:"tunnel-tags"},tag(t(row.direction)),tag(t(row.role)))),
    make("footer",{className:"tunnel-card-footer"},managedSpeedCompatible(row) ?
      button([glyph("speed"),t("speed")],{onclick:() => startTunnelSpeed(row.name)}) : null,
      row.engine === "manual-ip" ? null : [
        button([glyph("restart"),t("restart")],{disabled:row.status !== "active" ? "" : null,
          onclick:event => changeCardService(row,"restart",event.currentTarget)}),
        button([glyph("power"),t(row.status === "active" ? "stop" : "start")],
          {onclick:event => changeCardService(row,row.status === "active" ? "stop" : "start",event.currentTarget)},
          row.status === "active" ? "ghost" : "primary")
      ],
      button(glyph(expanded?"up":"down"),{className:"button ghost tunnel-expand","aria-label":t(expanded ? "close" : "inspect"),
        "aria-expanded":String(expanded),"aria-controls":"tunnelDetail",onclick:() => openTunnel(row.name,true)})),
    button("⋯",{className:"button ghost roster-more","aria-label":t("inspect")+" "+row.name,onclick:()=>openTunnel(row.name)}),
    state.viewer?null:button(t("delete"),{className:"button danger roster-delete-shortcut","aria-label":t("delete")+" "+row.name,onclick:()=>openTunnel(row.name,false,true)},"danger"));
}

Object.assign(translations,{
  enterpriseEngineDistribution:["Traffic Distribution","توزیع ترافیک"],
  enterpriseEngineHint:["Measured RX / TX by tunnel engine · Mbps","دریافت و ارسال اندازه‌گیری‌شده بر اساس هسته · Mbps"],
  enterprisePerEngine:["Per-Engine Traffic","ترافیک هر هسته"],
  enterpriseSpeedHistory:["Recent speed tests","تست‌های سرعت اخیر"],
  enterpriseRunConfig:["Run configuration","تنظیمات اجرای تست"],
  enterpriseRunBenchmark:["Run benchmark","اجرای بنچمارک"],
  enterpriseMeasuredThroughput:["Measured throughput","سرعت اندازه‌گیری‌شده"],
  enterpriseMeasuredSubset:["Measured tunnels only · omitted unknown counters","فقط تونل‌های اندازه‌گیری‌شده · شمارنده‌های نامشخص حذف شدند"],
  enterpriseTotalVolume:["Recorded total volume","حجم کل ثبت‌شده"],
  enterpriseTestReport:["Recorded results","نتایج ثبت‌شده"],
  enterpriseTimeline:["Totals timeline","نمودار کل ترافیک"],enterpriseTrafficSummary:["Traffic summary","خلاصهٔ ترافیک"],
  enterpriseTotalRX:["Total RX (in)","کل دریافت"],enterpriseTotalTX:["Total TX (out)","کل ارسال"],
  enterpriseMedianRTT:["Median RTT","میانهٔ پینگ"],enterpriseAverageRX:["Average RX (in)","میانگین دریافت"],
  enterpriseAverageTX:["Average TX (out)","میانگین ارسال"],enterprisePeakRX:["Peak RX","بیشترین دریافت"],enterprisePeakTX:["Peak TX","بیشترین ارسال"],
  enterpriseSpeedConfig:["Test configuration","تنظیمات تست"],enterpriseMeasurementNotes:["Measurement notes","یادداشت اندازه‌گیری"],
  enterpriseTestComplete:["Test complete","تست کامل شد"],enterpriseRunAgain:["Run again","اجرای مجدد"],enterpriseLiveProgress:["Live progress","پیشرفت زنده"],
  enterpriseRunReport:["Run report","گزارش اجرا"],enterprisePriorRuns:["Prior runs","اجراهای قبلی"],enterpriseRunHistory:["View all runs","نمایش همهٔ اجراها"],enterpriseExtraBenchModes:["More test modes","حالت‌های تست بیشتر"],enterpriseExportPDF:["Export PDF","خروجی PDF"],
  enterpriseCurrentSample:["Latest sample","آخرین نمونه"],enterpriseChange:["Change","تغییر"],enterpriseSampleChange:["Change from previous measured sample","تغییر نسبت به نمونهٔ اندازه‌گیری‌شده قبلی"],
  enterpriseTarget:["Test target","مقصد تست"],enterpriseRunTest:["Run Test","اجرای تست"],enterpriseTestType:["Benchmark mode","نوع بنچمارک"],enterprisePlotMetric:["Plot direction","جهت نمودار"],
  enterpriseActiveDetails:["Active test details","جزئیات تست فعال"],enterpriseRunSetup:["Configure benchmark","تنظیم بنچمارک"],enterpriseSampleCount:["Recorded samples","نمونه‌های ثبت‌شده"],
  enterpriseMeanJitter:["Mean jitter","میانگین جیتر"],enterpriseMeasured:["Measured result","نتیجهٔ اندازه‌گیری‌شده"],enterprisePreviousTest:["Compared with previous saved test on the same target","مقایسه با تست ذخیره‌شده قبلی همان مقصد"],enterpriseDuration:["Duration","مدت"]
});
function enterprisePercentChange(current,previous){return Number.isFinite(current)&&Number.isFinite(previous)&&previous>0?(current-previous)/previous*100:null;}
function enterpriseChangeBadge(change){
  if(!Number.isFinite(change))return null;
  const label=(change>0?"+":"")+num(change,1)+"%";
  return make("span",{className:"enterprise-change-badge"+(change>0?" rise":change<0?" fall":""),title:t("enterpriseSampleChange"),"aria-label":t("enterpriseSampleChange")+": "+label,dir:"ltr"},label);
}
function enterpriseEngineMetrics(rows) {
  const groups=new Map();
  for(const row of rows){
    const engine=typeof row.engine==="string"&&row.engine?row.engine:"—";
    const group=groups.get(engine)||{engine,rx:null,tx:null,bytes:null,partial:false,volumePartial:false,active:0,total:0,previousRate:0,compared:0};
    for(const [index,key] of ["rx","tx"].entries()){
      const value=row.throughput?.[index];
      if(Number.isFinite(value)&&value>=0)group[key]=(group[key]??0)+value;
      else group.partial=true;
    }
    const bytes=sumTraffic(row.traffic?.total);
    if(Number.isFinite(bytes)&&bytes>=0)group.bytes=(group.bytes??0)+bytes;
    else group.volumePartial=true;
    group.total++;if(row.status==="active")group.active++;
    const previous=state.tunnelSeries.get(row.name)?.at(-2),now=state.tunnelSeries.get(row.name)?.at(-1);
    if(previous&&now&&Number.isFinite(previous.sample)&&Number.isFinite(now.sample)&&now.sample>previous.sample&&now.sample-previous.sample<=30&&[previous.rx,previous.tx,now.rx,now.tx,row.throughput?.[0],row.throughput?.[1]].every(Number.isFinite)&&now.sample===state.snapshot.metrics.sample){
      group.previousRate+=previous.rx+previous.tx;group.compared++;
    }
    groups.set(engine,group);
  }
  return [...groups.values()].sort((a,b)=>(b.rx??0)+(b.tx??0)-(a.rx??0)-(a.tx??0));
}
function enterpriseStatisticsBars(rows,globalMax,groupIndex) {
  // 3-D glass columns represent actual latest tunnel counters with one scale.
  // Empty/unknown readings never become invented zero counters.
  const svg=advancedSVG("svg",{viewBox:"0 0 760 324",class:"enterprise-stats-bars",role:"img","aria-label":t("enterpriseEngineDistribution")});
  const defs=advancedSVG("defs"),id="ent-stat-"+groupIndex+"-",col=[{bright:"#b5f2ff",main:"#239cff",dark:"#063058"},{bright:"#ffe6ad",main:"#ff7b37",dark:"#6c2813"}];
  const grad=(v,stops,xy={x1:"0",y1:"0",x2:"0",y2:"1"})=>advancedSVG("linearGradient",{id:id+v,...xy},stops.map(([offset,color,opacity])=>advancedSVG("stop",{offset,"stop-color":color,"stop-opacity":opacity??1})));
  col.forEach((c,i)=>{
    defs.append(grad("front-"+i,[[0,c.bright,.58],[.045,c.main,.72],[.14,c.bright,.24],[.24,c.main,.16],[.58,c.dark,.17],[.78,c.main,.20],[.95,c.bright,.37],[1,c.main,.78]],{x1:"0",y1:"0",x2:"1",y2:".12"}),
      grad("side-"+i,[[0,c.bright,.45],[.13,c.main,.40],[.34,c.dark,.20],[.73,c.dark,.09],[.91,c.main,.42],[1,c.bright,.72]]),
      grad("top-"+i,[[0,c.bright,.76],[.25,c.main,.72],[.62,c.main,.52],[1,c.bright,.92]],{x1:"0",y1:"0",x2:"1",y2:"1"}));
  });
  defs.append(grad("platform",[[0,"#42bdff",.45],[.09,"#216893",.45],[.34,"#10394e",.56],[.75,"#0b2031",.9],[1,"#15587f",.95]]),
    grad("platform-edge",[[0,"#60c7ff",.85],[.50,"#0d365a",.8],[1,"#179cde",.7]]));
  const glow=(name,color)=>advancedSVG("filter",{id:id+name,x:"-40%",y:"-40%",width:"180%",height:"180%"},[
    advancedSVG("feGaussianBlur",{stdDeviation:2.1,in:"SourceGraphic",result:"blur"}),
    advancedSVG("feColorMatrix",{in:"blur",type:"matrix",values:color==="orange"?"1 0 0 0 0  0 .55 0 0 0  0 0 .20 0 0  0 0 0 .8 0":"0 0 .3 0 0  0 .9 0 0 0  0 0 1 0 0  0 0 0 .8 0",result:"colored"}),
    advancedSVG("feMerge",{},[advancedSVG("feMergeNode",{in:"colored"}),advancedSVG("feMergeNode",{in:"SourceGraphic"})])]);
  defs.append(glow("blue","blue"),glow("orange","orange"));svg.append(defs);
  const mobile=mobileTopology(),W=724,start=16,base=238,slot=W/Math.max(1,rows.length),ceiling=Math.max(.1,globalMax*1.10),maxHeight=205;
  const label=(x,y,text,attrs={})=>{const el=advancedSVG("text",{x,y,class:"enterprise-bar-label",...attrs});el.textContent=text;return el;};
  const line=(x1,y1,x2,y2,attrs={})=>advancedSVG("line",{x1,y1,x2,y2,class:"enterprise-bar-grid",...attrs});
  const path=(d,attrs={})=>advancedSVG("path",{d,...attrs});
  const floorTop="M42 216 Q47 212 54 212 H706 Q713 212 718 217 L752 270 Q757 277 751 283 L724 312 Q719 317 711 317 H49 Q41 317 36 311 L8 281 Q3 275 8 268Z";
  const floorBottom="M8 273 L36 313 Q42 321 52 321 H709 Q719 321 725 313 L753 280 L753 287 L729 318 Q723 324 713 324 H47 Q38 324 32 317 L8 286Z";
  svg.append(path(floorBottom,{fill:"url(#"+id+"platform-edge)",stroke:"#2092cf","stroke-opacity":".65","stroke-width":"1"}),path(floorTop,{fill:"url(#"+id+"platform)",stroke:"#55c6ff","stroke-width":"1.3",filter:"url(#"+id+"blue)",class:"enterprise-platform"}));
  svg.append(path("M9 273 L39 310 Q44 315 53 315 H708 Q716 315 723 308 L751 276",{fill:"none",stroke:"#b6f3ff","stroke-opacity":".78","stroke-width":"1.5"}));
  for(let i=0;i<rows.length;i++){
    const x=start+i*slot+slot*.5;
    svg.append(line(x,215,x,305,{stroke:"#75caff","stroke-opacity":".14"}));
    for(let n=0;n<12;n++){
      const xx=x-slot/2+n*slot/12;
      svg.append(line(xx,233,xx,280,{stroke:"#75caff","stroke-opacity":".07","stroke-width":".7"}));
    }
  }
  for(const yy of [224,233,244,257,273,290])svg.append(line(42,yy,718,yy,{stroke:"#78caff","stroke-opacity":".09","stroke-width":".8"}));
  rows.forEach((row,i)=>{
    const cx=start+slot*(i+.5),bw=Math.min(61,slot*.31),depth=Math.min(19,slot*.115);
    ["rx","tx"].forEach((key,index)=>{
      const value=row[key],x=cx+(index?7:-bw-9),color=col[index];
      if(!Number.isFinite(value)||value===0){
        svg.append(label(x+bw/2,base-6,value===0?"0":"—",{"text-anchor":"middle",class:"enterprise-bar-value"}));return;
      }
      const h=maxHeight*value/ceiling,top=base-h,rx=2.8;
      const front=advancedSVG("rect",{x,y:top,width:bw,height:h,rx,fill:"url(#"+id+"front-"+index+")",stroke:color.bright,"stroke-opacity":".87",class:"enterprise-bar-front"});
      const side=path(`M${x+bw-rx} ${top} Q${x+bw} ${top} ${x+bw} ${top+rx} L${x+bw+depth-rx} ${top-depth+rx} Q${x+bw+depth} ${top-depth} ${x+bw+depth} ${top-depth+rx*2} L${x+bw+depth} ${base-depth} Q${x+bw+depth} ${base-depth+rx} ${x+bw+depth-rx} ${base-depth+rx*2} L${x+bw} ${base} L${x+bw} ${top+rx} Z`,{fill:"url(#"+id+"side-"+index+")",stroke:color.bright,"stroke-opacity":".65",class:"enterprise-bar-side"});
      const cap=path(`M${x} ${top+rx} Q${x} ${top} ${x+rx} ${top-rx} L${x+depth} ${top-depth} Q${x+depth+rx} ${top-depth-rx} ${x+depth+2*rx} ${top-depth-rx} H${x+bw+depth-rx} Q${x+bw+depth+rx} ${top-depth-rx} ${x+bw+depth-rx} ${top-depth+rx} L${x+bw-rx} ${top+rx} Q${x+bw-2*rx} ${top+rx*2} ${x+bw-3*rx} ${top+rx*2} H${x+rx}Q${x} ${top+rx*2} ${x} ${top+rx}Z`,{fill:"url(#"+id+"top-"+index+")",stroke:color.bright,"stroke-width":"1.3",class:"enterprise-bar-cap"});
      const footprint=advancedSVG("ellipse",{cx:x+bw*.6,cy:base-1,rx:bw*.76,ry:8,fill:color.main,"fill-opacity":".30",filter:"url(#"+id+(index?"orange":"blue")+")"});
      const reflection=path(`M${x} ${base-1}h${bw}l${depth*.55} 17h-${bw}Z`,{fill:color.main,"fill-opacity":".19",stroke:color.bright,"stroke-opacity":".23"});
      const group=advancedSVG("g",{class:"enterprise-measured-bar",filter:"url(#"+id+(index?"orange":"blue")+")"});
      group.append(side,front);
      if(h>12)group.append(path(`M${x+depth+2} ${top-depth+5}V${base-depth+1} H${x+bw+depth-2}`,{fill:"none",stroke:color.bright,"stroke-opacity":".27","stroke-width":".65"}));
      if(h>0)group.append(cap,path(`M${x+3} ${top+5}V${base-4}M${x+bw-3} ${top+6}V${base-4}`,{stroke:color.bright,"stroke-opacity":".55","stroke-width":".8",fill:"none"}),path(`M${x+3} ${base-2}H${x+bw-3}`,{fill:"none",stroke:color.bright,"stroke-width":"1.6","stroke-opacity":".9"}));
      svg.append(reflection,footprint,group);
      const text=mobile?displayNumber(value,1):rate(value),tx=x+bw/2+depth/3,ty=Math.max(16,top-depth-12),tagWidth=Math.min(slot/2+5,Math.max(53,text.length*9+12));
      const badge=advancedSVG("rect",{x:tx-tagWidth/2,y:ty-17,width:tagWidth,height:24,rx:7,fill:color.dark,"fill-opacity":".84",stroke:color.main,"stroke-opacity":".9","stroke-width":"1",class:"enterprise-bar-badge"});
      const valueLabel=label(tx,ty,text,{"text-anchor":"middle",fill:mobile?color.bright:"#fff",class:"enterprise-bar-value"});
      if(mobile&&text.length>5){valueLabel.setAttribute("textLength",String(Math.max(28,slot*.42)));valueLabel.setAttribute("lengthAdjust","spacingAndGlyphs");}
      svg.append(badge,valueLabel);
    });
    const icon=glyph(engineIcon(row.engine)),iconX=mobile?cx-12:cx-58,iconY=mobile?247:260;
    for(const [key,value] of Object.entries({x:iconX,y:iconY,width:mobile?24:21,height:mobile?24:21,color:"#effaff",class:"enterprise-platform-icon"}))icon.setAttribute(key,value);
    const text=label(mobile?cx:cx+10,mobile?295:275,enterpriseEngineName(row.engine),{"text-anchor":"middle"});
    if(row.engine.length>15){text.setAttribute("textLength",String(Math.max(38,slot-7)));text.setAttribute("lengthAdjust","spacingAndGlyphs");}
    svg.append(icon,text);
    const status=row.active>0?row.active+"/"+row.total+" "+t("active"):num(row.total)+" "+t("tunnels"),statusColor=row.active>0?"#51ed83":"#b9c9d4";
    if(!mobile)svg.append(advancedSVG("circle",{cx:cx-39,cy:294,r:4.2,fill:statusColor}),label(cx+3,299,status+(row.partial?" *":""),{"text-anchor":"middle",class:"enterprise-bar-state",fill:statusColor}));
  });
  return svg;
}
function renderEnterpriseStats(){
  const rows=state.snapshot.tunnels,metrics=state.snapshot.metrics,engines=enterpriseEngineMetrics(rows);
  const volumes=rows.map(row=>sumTraffic(row.traffic?.total)).filter(Number.isFinite),totalVolume=volumes.length?volume(volumes.reduce((a,b)=>a+b,0))+(volumes.length===rows.length?"":" *"):"—";
  const delays=rows.filter(row=>row.status==="active"&&row.peer).map(row=>state.tunnelPings.get(row.name)?.latency).filter(Number.isFinite).sort((a,b)=>a-b);
  const median=delays.length?(delays[Math.floor((delays.length-1)/2)]+delays[Math.ceil((delays.length-1)/2)])/2:null;
  const previous=state.samples.findLast?state.samples.findLast(item=>item.sample<metrics.sample):[...state.samples].reverse().find(item=>item.sample<metrics.sample);
  const recentPrevious=previous&&metrics.sample-previous.sample<=30?previous:null;
  const kpi=(title,value,icon,change)=>make("div",{},glyph(icon),make("div",{},make("small",{},t(title)),make("div",{className:"enterprise-stat-kpi-value"},make("strong",{dir:"ltr"},value),enterpriseChangeBadge(change))));
  $("enterprise-stat-kpis").replaceChildren(
    kpi("enterpriseTotalRX",headlineRate(metrics.rx),"download",enterprisePercentChange(metrics.rx,recentPrevious?.rx)),kpi("enterpriseTotalTX",headlineRate(metrics.tx),"upload",enterprisePercentChange(metrics.tx,recentPrevious?.tx)),
    kpi("enterpriseTotalVolume",totalVolume,"layers"),
    kpi("enterpriseMedianRTT",Number.isFinite(median)?num(median,1)+" ms":"—","watchdog"),
    kpi("failed",num(rows.filter(r=>r.status==="failed").length),"watchdog"));
  const chart=$("enterprise-engine-bars"),groups=[];for(let i=0;i<engines.length;i+=4)groups.push(engines.slice(i,i+4));
  const globalMax=Math.max(.1,...engines.flatMap(row=>[row.rx,row.tx].filter(Number.isFinite)));
  replace(chart,make("div",{className:"enterprise-stat-legend"},
    make("span",{className:"enterprise-legend-rx"},t("rx")),make("span",{className:"enterprise-legend-tx"},t("tx"))),
    ...(groups.length?groups.map((group,index)=>enterpriseStatisticsBars(group,globalMax,index)):[message(t("noTunnels"))]),
    engines.some(row=>row.partial||row.volumePartial)?make("small",{className:"muted enterprise-stat-note"},"* "+t("enterpriseMeasuredSubset")):null);
  $("enterprise-engine-rows").replaceChildren(engines.length?make("div",{className:"enterprise-engine-list"},
    make("div",{className:"enterprise-engine-row enterprise-engine-head"},make("span",{},t("engine")),make("span",{},"RX"),make("span",{},"TX"),make("span",{},t("trafficTotal")),make("span",{className:"enterprise-engine-change"},t("enterpriseChange"))),
    engines.map(row=>make("div",{className:"enterprise-engine-row"},make("strong",{dir:"auto"},glyph(engineIcon(row.engine)),make("i",{className:"enterprise-engine-state"+(row.active>0?" good":""),"aria-label":num(row.active)+"/"+num(row.total)+" "+t("active")}),enterpriseEngineName(row.engine)),make("bdi",{dir:"ltr",className:"enterprise-engine-rx","aria-label":t("rx")},headlineRate(row.rx)),make("bdi",{dir:"ltr",className:"enterprise-engine-tx","aria-label":t("tx")},headlineRate(row.tx)),make("bdi",{dir:"ltr",className:"enterprise-engine-volume"+(Number.isFinite(row.bytes)?"":" empty-value"),"aria-label":t("trafficTotal")},volume(row.bytes)+(row.volumePartial&&Number.isFinite(row.bytes)?" *":"")),make("span",{className:"enterprise-engine-change"},enterpriseChangeBadge(row.compared===row.total&&Number.isFinite(row.rx)&&Number.isFinite(row.tx)?enterprisePercentChange(row.rx+row.tx,row.previousRate):null)||"—")))):message(t("noTunnels")));
  const span=Number($("stats-period").value)||120,data=span===120?state.samples:timeline.samples,end=data.at(-1)?.sample;
  const recent=data.filter(item=>item.sample>=end-span),rx=recent.map(item=>item.rx).filter(Number.isFinite),tx=recent.map(item=>item.tx).filter(Number.isFinite);
  const avg=arr=>arr.length?arr.reduce((a,b)=>a+b,0)/arr.length:null,peak=arr=>arr.length?Math.max(...arr):null;
  const summary=(key,value,icon)=>make("div",{className:"enterprise-traffic-summary-row"},glyph(icon),make("span",{},t(key)),make("strong",{dir:"ltr"},value));
  $("enterprise-traffic-summary").replaceChildren(
    summary("enterpriseAverageRX",headlineRate(avg(rx)),"download"),summary("enterpriseAverageTX",headlineRate(avg(tx)),"upload"),
    summary("enterprisePeakRX",headlineRate(peak(rx)),"statistics"),summary("enterprisePeakTX",headlineRate(peak(tx)),"statistics"),
    summary("enterpriseTotalVolume",totalVolume,"layers"));
}

function renderStatistics() {
  renderEnterpriseStats();
  setText("stats-rx",rate(state.snapshot.metrics.rx));
  setText("stats-tx",rate(state.snapshot.metrics.tx));
  const span=Number($("stats-period").value)||120;
  const data=span===120?state.samples:timeline.samples;
  setText("stats-description",span===120?t("statsWindow"):t("minuteHint")+" · "+num(data.filter(r=>r.sample>=(data.at(-1)?.sample||0)-span).length));
  drawChart($("stats-network"),data,span);
  drawChart($("stats-cpu"),data,span,["cpu"],100);
  drawChart($("stats-ram"),data,span,["ram"],100);
  renderReports();
  renderArchive();
  if(state.live)readTimeline();
}

const mobileTopology=()=>typeof matchMedia==="function"&&matchMedia("(max-width:850px)").matches;
const enterpriseProbeHistory=new Map();
const topology={overview:{selected:null,offset:0,closed:mobileTopology()},roster:{selected:null,offset:0,closed:false}};
function nodeTone(row){return row.status==="active"?"active":row.status==="failed"?"failed":row.status==="inactive"?"stopped":"other";}
function art(file,cls){return make("img",{src:"/kerov-"+file+".webp",className:cls,alt:"",decoding:"async",draggable:"false","aria-hidden":"true"});}
function sceneAsset(file,kind){return kind==="roster"?"roster-"+file:mobileTopology()?"mobile-"+file:file;}
// Direction is local to this host: rx travels from the remote node to Kerov,
 // tx travels from Kerov toward the remote node. Unknown/zero counters stay still.
function measuredDirections(row){
  if(row?.status!=="active")return [];
  return [["rx",row.throughput?.[0]],["tx",row.throughput?.[1]]].filter(([,value])=>Number.isFinite(value)&&value>0).map(([direction])=>direction);
}
function routeStream(d,direction,slot=0){
  // Normalized path length makes animation velocity robust across mobile/desktop geometry.
  return advancedSVG("path",{d,pathLength:"100",class:"live-route-stream "+direction+" stream-"+(slot%4),"data-flow":direction});
}
// A schematic of actual local services and configured endpoints, not inferred geography.
function enterpriseEngineName(id){
  return ({backhaul:"Backhaul",rakhsh:"Rakhsh",overal:"Overal",ctunnel:"C-Tunnel",dagger:"DaggerConnect",brokennode:"BrokenNode",paqet:"Paqet",tailscale:"Tailscale","manual-ip":"Manual IP"})[id]||shown(id);
}
/* Natural Earth 1:110m land geometry, public domain (naturalearthdata.com).
 * Source: https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_110m_land.geojson
 * https://www.naturalearthdata.com/about/terms-of-use/
 * The point mask is a decorative projected map; it is not IP geolocation. */
const enterpriseLandDots = ["M368.7 353.0h.08M373.3 353.0h.08M377.9 353.0h.08M382.5 353.0h.08M387.1 353.0h.08M391.6 353.0h.08M396.2 353.0h.08M400.8 353.0h.08M405.4 353.0h.08M410.0 353.0h.08M423.7 353.0h.08M428.3 353.0h.08M432.9 353.0h.08M437.5 353.0h.08M442.1 353.0h.08M446.6 353.0h.08M451.2 353.0h.08M455.8 353.0h.08M460.4 353.0h.08M465.0 353.0h.08M469.6 353.0h.08M474.1 353.0h.08M478.7 353.0h.08M483.3 353.0h.08M487.9 353.0h.08M492.5 353.0h.08M497.1 353.0h.08M501.6 353.0h.08M506.2 353.0h.08M579.6 353.0h.08M584.1 353.0h.08M588.7 353.0h.08M717.1 353.0h.08M721.6 353.0h.08M334.7 354.6h.08M339.3 354.6h.08M380.9 354.6h.08M385.5 354.6h.08M390.2 354.6h.08M394.8 354.6h.08M413.2 354.6h.08M417.9 354.6h.08M422.5 354.6h.08M427.1 354.6h.08M431.7 354.6h.08M436.3 354.6h.08M441.0 354.6h.08M445.6 354.6h.08M450.2 354.6h.08M454.8 354.6h.08M459.4 354.6h.08M464.0 354.6h.08M468.7 354.6h.08M473.3 354.6h.08M477.9 354.6h.08M482.5 354.6h.08M487.1 354.6h.08M491.8 354.6h.08M496.4 354.6h.08M501.0 354.6h.08M505.6 354.6h.08M570.3 354.6h.08M574.9 354.6h.08M584.1 354.6h.08M328.1 356.3h.08M332.8 356.3h.08M342.1 356.3h.08M351.4 356.3h.08M356.1 356.3h.08M370.0 356.3h.08M374.7 356.3h.08M388.6 356.3h.08M435.2 356.3h.08M439.8 356.3h.08M444.5 356.3h.08M449.1 356.3h.08M453.8 356.3h.08M458.5 356.3h.08M463.1 356.3h.08M467.8 356.3h.08M472.4 356.3h.08M477.1 356.3h.08M481.7 356.3h.08M486.4 356.3h.08M491.0 356.3h.08M495.7 356.3h.08M500.3 356.3h.08M505.0 356.3h.08M653.9 356.3h.08M658.6 356.3h.08M719.1 356.3h.08M723.7 356.3h.08M728.4 356.3h.08M733.0 356.3h.08M737.7 356.3h.08M742.3 356.3h.08M747.0 356.3h.08M751.6 356.3h.08M798.2 356.3h.08M802.8 356.3h.08M807.5 356.3h.08M312.1 357.9h.08M316.8 357.9h.08M321.5 357.9h.08M354.3 357.9h.08M359.0 357.9h.08M363.7 357.9h.08M368.4 357.9h.08M387.1 357.9h.08M391.8 357.9h.08M438.7 357.9h.08M443.4 357.9h.08M448.1 357.9h.08M452.8 357.9h.08M457.5 357.9h.08M462.1 357.9h.08M466.8 357.9h.08M471.5 357.9h.08M476.2 357.9h.08M480.9 357.9h.08M485.6 357.9h.08M490.3 357.9h.08M495.0 357.9h.08M499.7 357.9h.08M645.0 357.9h.08M696.6 357.9h.08M701.3 357.9h.08M706.0 357.9h.08M710.7 357.9h.08M715.4 357.9h.08M720.1 357.9h.08M724.7 357.9h.08M729.4 357.9h.08M734.1 357.9h.08M738.8 357.9h.08M743.5 357.9h.08M748.2 357.9h.08M752.9 357.9h.08M757.6 357.9h.08M762.3 357.9h.08M809.1 357.9h.08M310.0 359.6h.08M319.5 359.6h.08M324.2 359.6h.08M328.9 359.6h.08M333.6 359.6h.08M338.4 359.6h.08M343.1 359.6h.08M357.2 359.6h.08M362.0 359.6h.08M376.1 359.6h.08M380.9 359.6h.08M385.6 359.6h.08M390.3 359.6h.08M395.0 359.6h.08M399.8 359.6h.08M404.5 359.6h.08M437.6 359.6h.08M442.3 359.6h.08M447.0 359.6h.08M451.7 359.6h.08M456.5 359.6h.08M461.2 359.6h.08M465.9 359.6h.08M470.6 359.6h.08M475.4 359.6h.08M480.1 359.6h.08M484.8 359.6h.08M489.5 359.6h.08M494.3 359.6h.08M499.0 359.6h.08M640.7 359.6h.08M645.4 359.6h.08M673.8 359.6h.08M683.2 359.6h.08M688.0 359.6h.08M692.7 359.6h.08M697.4 359.6h.08M702.1 359.6h.08M706.9 359.6h.08M711.6 359.6h.08M716.3 359.6h.08M721.0 359.6h.08M725.7 359.6h.08M730.5 359.6h.08M735.2 359.6h.08M739.9 359.6h.08M744.6 359.6h.08M749.4 359.6h.08M754.1 359.6h.08M758.8 359.6h.08M763.5 359.6h.08M768.3 359.6h.08M773.0 359.6h.08M777.7 359.6h.08M782.4 359.6h.08M791.9 359.6h.08M796.6 359.6h.08M806.1 359.6h.08M810.8 359.6h.08M815.5 359.6h.08M820.2 359.6h.08M825.0 359.6h.08M231.7 361.3h.08M236.5 361.3h.08M241.3 361.3h.08M246.0 361.3h.08M250.8 361.3h.08M255.5 361.3h.08M260.3 361.3h.08M265.1 361.3h.08M269.8 361.3h.08M274.6 361.3h.08M284.1 361.3h.08M288.9 361.3h.08M293.6 361.3h.08M298.4 361.3h.08M303.1 361.3h.08M307.9 361.3h.08M322.2 361.3h.08M326.9 361.3h.08M331.7 361.3h.08M336.5 361.3h.08M341.2 361.3h.08M355.5 361.3h.08M365.0 361.3h.08M379.3 361.3h.08M384.1 361.3h.08M398.3 361.3h.08M403.1 361.3h.08M407.9 361.3h.08M412.6 361.3h.08M445.9 361.3h.08M450.7 361.3h.08M455.5 361.3h.08M460.2 361.3h.08M465.0 361.3h.08M469.7 361.3h.08M474.5 361.3h.08M479.2 361.3h.08M484.0 361.3h.08M488.8 361.3h.08M493.5 361.3h.08M579.2 361.3h.08M584.0 361.3h.08M588.7 361.3h.08M593.5 361.3h.08M598.2 361.3h.08M603.0 361.3h.08M660.1 361.3h.08M674.4 361.3h.08M679.2 361.3h.08M683.9 361.3h.08M688.7 361.3h.08M693.4 361.3h.08M698.2 361.3h.08M703.0 361.3h.08M707.7 361.3h.08M712.5 361.3h.08M717.2 361.3h.08M722.0 361.3h.08M726.7 361.3h.08M731.5 361.3h.08M736.3 361.3h.08M741.0 361.3h.08M745.8 361.3h.08M750.5 361.3h.08M755.3 361.3h.08M760.1 361.3h.08M764.8 361.3h.08M769.6 361.3h.08M774.3 361.3h.08M779.1 361.3h.08M783.9 361.3h.08M788.6 361.3h.08M793.4 361.3h.08M798.1 361.3h.08M802.9 361.3h.08M807.7 361.3h.08M812.4 361.3h.08M817.2 361.3h.08M821.9 361.3h.08M826.7 361.3h.08M831.5 361.3h.08M836.2 361.3h.08M841.0 361.3h.08M845.7 361.3h.08M850.5 361.3h.08M855.3 361.3h.08M860.0 361.3h.08M869.5 361.3h.08M874.3 361.3h.08M879.1 361.3h.08M195.5 363.0h.08M200.3 363.0h.08M229.1 363.0h.08M233.9 363.0h.08M238.7 363.0h.08M243.5 363.0h.08M248.3 363.0h.08M253.0 363.0h.08M257.8 363.0h.08M262.6 363.0h.08M267.4 363.0h.08M272.2 363.0h.08M277.0 363.0h.08M281.8 363.0h.08M286.6 363.0h.08M291.4 363.0h.08M296.2 363.0h.08M301.0 363.0h.08M305.8 363.0h.08M310.6 363.0h.08M315.4 363.0h.08M320.2 363.0h.08M325.0 363.0h.08M329.8 363.0h.08M334.6 363.0h.08M339.4 363.0h.08M344.1 363.0h.08M348.9 363.0h.08M353.7 363.0h.08M358.5 363.0h.08M363.3 363.0h.08M368.1 363.0h.08M372.9 363.0h.08M377.7 363.0h.08M382.5 363.0h.08M401.7 363.0h.08M406.5 363.0h.08M411.3 363.0h.08M416.1 363.0h.08M440.0 363.0h.08M444.8 363.0h.08M449.6 363.0h.08M454.4 363.0h.08M459.2 363.0h.08M464.0 363.0h.08M468.8 363.0h.08M473.6 363.0h.08M569.5 363.0h.08M574.3 363.0h.08M579.1 363.0h.08M583.9 363.0h.08M588.7 363.0h.08M593.5 363.0h.08M598.3 363.0h.08M603.1 363.0h.08M607.9 363.0h.08M612.7 363.0h.08M617.5 363.0h.08M627.0 363.0h.08M636.6 363.0h.08M641.4 363.0h.08M646.2 363.0h.08M651.0 363.0h.08M655.8 363.0h.08M660.6 363.0h.08M665.4 363.0h.08M670.2 363.0h.08M675.0 363.0h.08M679.8 363.0h.08M684.6 363.0h.08M689.4 363.0h.08M694.2 363.0h.08M699.0 363.0h.08M703.8 363.0h.08M708.6 363.0h.08M713.4 363.0h.08M718.1 363.0h.08M722.9 363.0h.08M727.7 363.0h.08M732.5 363.0h.08M737.3 363.0h.08M742.1 363.0h.08M746.9 363.0h.08M751.7 363.0h.08M756.5 363.0h.08M761.3 363.0h.08M766.1 363.0h.08M770.9 363.0h.08M775.7 363.0h.08M780.5 363.0h.08M785.3 363.0h.08M790.1 363.0h.08M794.9 363.0h.08M799.7 363.0h.08M804.5 363.0h.08M809.3 363.0h.08M814.0 363.0h.08M818.8 363.0h.08M823.6 363.0h.08M828.4 363.0h.08M833.2 363.0h.08M838.0 363.0h.08M842.8 363.0h.08M847.6 363.0h.08M852.4 363.0h.08M857.2 363.0h.08M862.0 363.0h.08M866.8 363.0h.08M871.6 363.0h.08M876.4 363.0h.08M881.2 363.0h.08M192.6 364.7h.08M202.2 364.7h.08M221.6 364.7h.08M226.4 364.7h.08M231.2 364.7h.08M236.0 364.7h.08M240.9 364.7h.08M245.7 364.7h.08M250.5 364.7h.08M255.4 364.7h.08M260.2 364.7h.08M265.0 364.7h.08M269.9 364.7h.08M274.7 364.7h.08M279.5 364.7h.08M284.3 364.7h.08M289.2 364.7h.08M294.0 364.7h.08M298.8 364.7h.08M303.7 364.7h.08M308.5 364.7h.08M313.3 364.7h.08M318.2 364.7h.08M323.0 364.7h.08M327.8 364.7h.08M332.6 364.7h.08M337.5 364.7h.08M342.3 364.7h.08M347.1 364.7h.08M352.0 364.7h.08M356.8 364.7h.08M361.6 364.7h.08M366.5 364.7h.08M371.3 364.7h.08M376.1 364.7h.08M390.6 364.7h.08M395.4 364.7h.08M400.3 364.7h.08M405.1 364.7h.08M409.9 364.7h.08M443.7 364.7h.08M448.6 364.7h.08M453.4 364.7h.08M458.2 364.7h.08M501.7 364.7h.08M506.5 364.7h.08M511.4 364.7h.08M564.5 364.7h.08M569.3 364.7h.08M574.2 364.7h.08M579.0 364.7h.08M593.5 364.7h.08M598.3 364.7h.08M603.1 364.7h.08M622.5 364.7h.08M627.3 364.7h.08M632.1 364.7h.08M636.9 364.7h.08M641.8 364.7h.08M646.6 364.7h.08M651.4 364.7h.08M656.3 364.7h.08M661.1 364.7h.08M665.9 364.7h.08M670.8 364.7h.08M675.6 364.7h.08M680.4 364.7h.08M685.2 364.7h.08M690.1 364.7h.08M694.9 364.7h.08M699.7 364.7h.08M704.6 364.7h.08M709.4 364.7h.08M714.2 364.7h.08M719.1 364.7h.08M723.9 364.7h.08M728.7 364.7h.08M733.5 364.7h.08M738.4 364.7h.08M743.2 364.7h.08M748.0 364.7h.08M752.9 364.7h.08M757.7 364.7h.08M762.5 364.7h.08M767.4 364.7h.08M772.2 364.7h.08M777.0 364.7h.08M781.8 364.7h.08M786.7 364.7h.08M791.5 364.7h.08M796.3 364.7h.08M801.2 364.7h.08M806.0 364.7h.08M810.8 364.7h.08M815.7 364.7h.08M820.5 364.7h.08M825.3 364.7h.08M830.1 364.7h.08M835.0 364.7h.08M839.8 364.7h.08M844.6 364.7h.08M849.5 364.7h.08M854.3 364.7h.08M859.1 364.7h.08M864.0 364.7h.08M868.8 364.7h.08M873.6 364.7h.08M878.5 364.7h.08M883.3 364.7h.08M223.7 366.5h.08M228.6 366.5h.08M233.4 366.5h.08M238.3 366.5h.08M243.1 366.5h.08M248.0 366.5h.08M252.9 366.5h.08M257.7 366.5h.08M262.6 366.5h.08M267.5 366.5h.08M272.3 366.5h.08M277.2 366.5h.08M282.1 366.5h.08M286.9 366.5h.08M291.8 366.5h.08M296.7 366.5h.08M301.5 366.5h.08M306.4 366.5h.08M311.3 366.5h.08M316.1 366.5h.08M321.0 366.5h.08M325.9 366.5h.08M330.7 366.5h.08M335.6 366.5h.08M340.5 366.5h.08M345.3 366.5h.08M350.2 366.5h.08M355.1 366.5h.08M359.9 366.5h.08M403.7 366.5h.08M413.4 366.5h.08M442.6 366.5h.08M447.5 366.5h.08M452.4 366.5h.08M457.2 366.5h.08M554.5 366.5h.08M559.4 366.5h.08M564.3 366.5h.08M569.1 366.5h.08M574.0 366.5h.08M583.7 366.5h.08M588.6 366.5h.08M593.5 366.5h.08M598.3 366.5h.08M603.2 366.5h.08M608.1 366.5h.08M612.9 366.5h.08M617.8 366.5h.08M622.6 366.5h.08M627.5 366.5h.08M632.4 366.5h.08M637.2 366.5h.08M642.1 366.5h.08M647.0 366.5h.08M651.8 366.5h.08M656.7 366.5h.08M661.6 366.5h.08M666.4 366.5h.08M671.3 366.5h.08M676.2 366.5h.08M681.0 366.5h.08M685.9 366.5h.08M690.8 366.5h.08M695.6 366.5h.08M700.5 366.5h.08M705.4 366.5h.08M710.2 366.5h.08M715.1 366.5h.08M720.0 366.5h.08M724.8 366.5h.08M729.7 366.5h.08M734.6 366.5h.08M739.4 366.5h.08M744.3 366.5h.08M749.1 366.5h.08M754.0 366.5h.08M758.9 366.5h.08M763.7 366.5h.08M768.6 366.5h.08M773.5 366.5h.08M778.3 366.5h.08M783.2 366.5h.08M788.1 366.5h.08M792.9 366.5h.08M797.8 366.5h.08M802.7 366.5h.08M807.5 366.5h.08M812.4 366.5h.08M817.3 366.5h.08M822.1 366.5h.08M827.0 366.5h.08M831.9 366.5h.08M836.7 366.5h.08M841.6 366.5h.08M846.5 366.5h.08M851.3 366.5h.08M856.2 366.5h.08M861.1 366.5h.08M865.9 366.5h.08M870.8 366.5h.08M875.6 366.5h.08M880.5 366.5h.08M885.4 366.5h.08M216.1 368.2h.08M221.0 368.2h.08M225.9 368.2h.08M230.8 368.2h.08M235.7 368.2h.08M240.6 368.2h.08M245.5 368.2h.08M250.4 368.2h.08M255.3 368.2h.08M260.2 368.2h.08M265.1 368.2h.08M270.0 368.2h.08M274.9 368.2h.08M279.8 368.2h.08M284.7 368.2h.08M289.6 368.2h.08M294.5 368.2h.08M299.4 368.2h.08M304.3 368.2h.08M309.2 368.2h.08M314.1 368.2h.08M319.0 368.2h.08M323.9 368.2h.08M328.8 368.2h.08M333.7 368.2h.08M338.6 368.2h.08M343.5 368.2h.08M348.4 368.2h.08M353.3 368.2h.08M387.6 368.2h.08M392.5 368.2h.08M397.4 368.2h.08M402.3 368.2h.08M446.4 368.2h.08M451.3 368.2h.08M554.2 368.2h.08M559.1 368.2h.08M564.0 368.2h.08M568.9 368.2h.08M573.8 368.2h.08M583.6 368.2h.08M588.5 368.2h.08M593.4 368.2h.08M598.3 368.2h.08M603.2 368.2h.08M608.1 368.2h.08M613.0 368.2h.08M617.9 368.2h.08M622.8 368.2h.08M627.7 368.2h.08M632.6 368.2h.08M637.5 368.2h.08M642.4 368.2h.08M647.3 368.2h.08M652.2 368.2h.08M657.1 368.2h.08M662.0 368.2h.08M666.9 368.2h.08M671.8 368.2h.08M676.7 368.2h.08M681.6 368.2h.08M686.5 368.2h.08M691.4 368.2h.08M696.3 368.2h.08M701.2 368.2h.08M706.1 368.2h.08M711.0 368.2h.08M715.9 368.2h.08M720.8 368.2h.08M725.7 368.2h.08M730.6 368.2h.08M735.5 368.2h.08M740.4 368.2h.08M745.3 368.2h.08M750.2 368.2h.08M755.1 368.2h.08M760.0 368.2h.08M764.9 368.2h.08M769.8 368.2h.08M774.7 368.2h.08M779.7 368.2h.08M784.6 368.2h.08M789.5 368.2h.08M794.4 368.2h.08M799.3 368.2h.08M804.2 368.2h.08M809.1 368.2h.08M814.0 368.2h.08M818.9 368.2h.08M823.8 368.2h.08M828.7 368.2h.08M833.6 368.2h.08M838.5 368.2h.08M843.4 368.2h.08M853.2 368.2h.08M863.0 368.2h.08M867.9 368.2h.08M872.8 368.2h.08M223.2 370.0h.08M228.1 370.0h.08M233.1 370.0h.08M267.6 370.0h.08M272.6 370.0h.08M277.5 370.0h.08M282.4 370.0h.08M287.4 370.0h.08M292.3 370.0h.08M297.2 370.0h.08M302.2 370.0h.08M307.1 370.0h.08M312.0 370.0h.08M317.0 370.0h.08M321.9 370.0h.08M326.8 370.0h.08M331.8 370.0h.08M336.7 370.0h.08M341.7 370.0h.08M346.6 370.0h.08M351.5 370.0h.08M386.1 370.0h.08M391.0 370.0h.08M396.0 370.0h.08M400.9 370.0h.08M410.8 370.0h.08M553.9 370.0h.08M563.8 370.0h.08M568.7 370.0h.08M588.5 370.0h.08M593.4 370.0h.08M598.3 370.0h.08M603.3 370.0h.08M608.2 370.0h.08M613.1 370.0h.08M618.1 370.0h.08M623.0 370.0h.08M627.9 370.0h.08M632.9 370.0h.08M637.8 370.0h.08M642.7 370.0h.08M647.7 370.0h.08M652.6 370.0h.08M657.6 370.0h.08M662.5 370.0h.08M667.4 370.0h.08M672.4 370.0h.08M677.3 370.0h.08M682.2 370.0h.08M687.2 370.0h.08M692.1 370.0h.08M697.0 370.0h.08M702.0 370.0h.08M706.9 370.0h.08M711.8 370.0h.08M716.8 370.0h.08M721.7 370.0h.08M726.7 370.0h.08M731.6 370.0h.08M736.5 370.0h.08M741.5 370.0h.08M746.4 370.0h.08M751.3 370.0h.08M756.3 370.0h.08M761.2 370.0h.08M766.1 370.0h.08M771.1 370.0h.08M776.0 370.0h.08M781.0 370.0h.08M785.9 370.0h.08M790.8 370.0h.08M795.8 370.0h.08M800.7 370.0h.08M805.6 370.0h.08M810.6 370.0h.08M815.5 370.0h.08M855.0 370.0h.08M859.9 370.0h.08M225.5 371.8h.08M275.2 371.8h.08M280.2 371.8h.08M285.1 371.8h.08M290.1 371.8h.08M295.1 371.8h.08M300.0 371.8h.08M305.0 371.8h.08M310.0 371.8h.08M315.0 371.8h.08M319.9 371.8h.08M324.9 371.8h.08M329.9 371.8h.08M334.8 371.8h.08M339.8 371.8h.08M344.8 371.8h.08M349.8 371.8h.08M354.7 371.8h.08M359.7 371.8h.08M389.5 371.8h.08M394.5 371.8h.08M399.5 371.8h.08M404.4 371.8h.08M409.4 371.8h.08M414.4 371.8h.08M528.7 371.8h.08M533.7 371.8h.08M558.5 371.8h.08M563.5 371.8h.08M568.5 371.8h.08M583.4 371.8h.08M588.4 371.8h.08M593.3 371.8h.08M598.3 371.8h.08M603.3 371.8h.08M608.3 371.8h.08M613.2 371.8h.08M618.2 371.8h.08M623.2 371.8h.08M628.1 371.8h.08M633.1 371.8h.08M638.1 371.8h.08M643.0 371.8h.08M648.0 371.8h.08M653.0 371.8h.08M658.0 371.8h.08M662.9 371.8h.08M667.9 371.8h.08M672.9 371.8h.08M677.8 371.8h.08M682.8 371.8h.08M687.8 371.8h.08M692.8 371.8h.08M697.7 371.8h.08M702.7 371.8h.08M707.7 371.8h.08M712.6 371.8h.08M717.6 371.8h.08M722.6 371.8h.08M727.6 371.8h.08M732.5 371.8h.08M737.5 371.8h.08M742.5 371.8h.08M747.4 371.8h.08M752.4 371.8h.08M757.4 371.8h.08M762.4 371.8h.08M767.3 371.8h.08M772.3 371.8h.08M777.3 371.8h.08M782.2 371.8h.08M787.2 371.8h.08M792.2 371.8h.08M797.2 371.8h.08M802.1 371.8h.08M807.1 371.8h.08M812.1 371.8h.08M851.8 371.8h.08M856.8 371.8h.08M861.8 371.8h.08M277.9 373.6h.08M282.9 373.6h.08M287.9 373.6h.08M292.9 373.6h.08M297.9 373.6h.08M302.9 373.6h.08M307.9 373.6h.08M312.9 373.6h.08M317.9 373.6h.08M322.9 373.6h.08M327.9 373.6h.08M332.9 373.6h.08M338.0 373.6h.08M343.0 373.6h.08M348.0 373.6h.08M353.0 373.6h.08M358.0 373.6h.08M363.0 373.6h.08M368.0 373.6h.08M373.0 373.6h.08M383.0 373.6h.08M388.0 373.6h.08M393.0 373.6h.08M398.0 373.6h.08M403.0 373.6h.08M408.0 373.6h.08M413.0 373.6h.08M418.1 373.6h.08M423.1 373.6h.08M523.2 373.6h.08M533.2 373.6h.08M558.2 373.6h.08M573.3 373.6h.08M578.3 373.6h.08M583.3 373.6h.08M588.3 373.6h.08M593.3 373.6h.08M598.3 373.6h.08M603.3 373.6h.08M608.3 373.6h.08M613.3 373.6h.08M618.3 373.6h.08M623.3 373.6h.08M628.3 373.6h.08M633.3 373.6h.08M638.3 373.6h.08M643.3 373.6h.08M648.3 373.6h.08M653.4 373.6h.08M658.4 373.6h.08M663.4 373.6h.08M668.4 373.6h.08M673.4 373.6h.08M678.4 373.6h.08M683.4 373.6h.08M688.4 373.6h.08M693.4 373.6h.08M698.4 373.6h.08M703.4 373.6h.08M708.4 373.6h.08M713.4 373.6h.08M718.4 373.6h.08M723.4 373.6h.08M728.5 373.6h.08M733.5 373.6h.08M738.5 373.6h.08M743.5 373.6h.08M748.5 373.6h.08M753.5 373.6h.08M758.5 373.6h.08M763.5 373.6h.08M768.5 373.6h.08M773.5 373.6h.08M778.5 373.6h.08M783.5 373.6h.08M788.5 373.6h.08M793.5 373.6h.08M798.5 373.6h.08M803.5 373.6h.08M808.6 373.6h.08M853.6 373.6h.08M858.6 373.6h.08M280.6 375.4h.08M285.7 375.4h.08M290.7 375.4h.08M295.8 375.4h.08M300.8 375.4h.08M305.8 375.4h.08M310.9 375.4h.08M315.9 375.4h.08M321.0 375.4h.08M326.0 375.4h.08M331.0 375.4h.08M336.1 375.4h.08M341.1 375.4h.08M346.2 375.4h.08M351.2 375.4h.08M356.3 375.4h.08M361.3 375.4h.08M366.3 375.4h.08M371.4 375.4h.08M381.5 375.4h.08M386.5 375.4h.08M391.5 375.4h.08M396.6 375.4h.08M401.6 375.4h.08M406.7 375.4h.08M411.7 375.4h.08M416.8 375.4h.08M421.8 375.4h.08M522.6 375.4h.08M532.7 375.4h.08M537.8 375.4h.08M547.8 375.4h.08M552.9 375.4h.08M557.9 375.4h.08M563.0 375.4h.08M568.0 375.4h.08M573.0 375.4h.08M578.1 375.4h.08M583.1 375.4h.08M588.2 375.4h.08M593.2 375.4h.08M598.3 375.4h.08M603.3 375.4h.08M608.3 375.4h.08M613.4 375.4h.08M618.4 375.4h.08M623.5 375.4h.08M628.5 375.4h.08M633.5 375.4h.08M638.6 375.4h.08M643.6 375.4h.08M648.7 375.4h.08M653.7 375.4h.08M658.8 375.4h.08M663.8 375.4h.08M668.8 375.4h.08M673.9 375.4h.08M678.9 375.4h.08M684.0 375.4h.08M689.0 375.4h.08M694.0 375.4h.08M699.1 375.4h.08M704.1 375.4h.08M709.2 375.4h.08M714.2 375.4h.08M719.3 375.4h.08M724.3 375.4h.08M729.3 375.4h.08M734.4 375.4h.08M739.4 375.4h.08M744.5 375.4h.08M749.5 375.4h.08M754.5 375.4h.08M759.6 375.4h.08M764.6 375.4h.08M769.7 375.4h.08M774.7 375.4h.08M779.8 375.4h.08M784.8 375.4h.08M789.8 375.4h.08M794.9 375.4h.08M799.9 375.4h.08M805.0 375.4h.08M810.0 375.4h.08M815.0 375.4h.08M820.1 375.4h.08M825.1 375.4h.08M855.4 375.4h.08M278.4 377.2h.08M283.4 377.2h.08M288.5 377.2h.08M293.6 377.2h.08M298.7 377.2h.08M303.7 377.2h.08M308.8 377.2h.08M313.9 377.2h.08M319.0 377.2h.08M324.1 377.2h.08M329.1 377.2h.08M334.2 377.2h.08M339.3 377.2h.08M344.4 377.2h.08M349.4 377.2h.08M354.5 377.2h.08M359.6 377.2h.08M364.7 377.2h.08M369.7 377.2h.08M374.8 377.2h.08M379.9 377.2h.08M385.0 377.2h.08M390.1 377.2h.08M395.1 377.2h.08M400.2 377.2h.08M405.3 377.2h.08M410.4 377.2h.08M415.4 377.2h.08M420.5 377.2h.08M527.1 377.2h.08M542.4 377.2h.08M547.4 377.2h.08M552.5 377.2h.08M557.6 377.2h.08M562.7 377.2h.08M567.7 377.2h.08M572.8 377.2h.08M577.9 377.2h.08M583.0 377.2h.08M588.1 377.2h.08M593.1 377.2h.08M598.2 377.2h.08M603.3 377.2h.08M608.4 377.2h.08M613.4 377.2h.08M618.5 377.2h.08M623.6 377.2h.08M628.7 377.2h.08M633.7 377.2h.08M638.8 377.2h.08M643.9 377.2h.08M649.0 377.2h.08M654.1 377.2h.08M659.1 377.2h.08M664.2 377.2h.08M669.3 377.2h.08M674.4 377.2h.08M679.4 377.2h.08M684.5 377.2h.08M689.6 377.2h.08M694.7 377.2h.08M699.7 377.2h.08M704.8 377.2h.08M709.9 377.2h.08M715.0 377.2h.08M720.1 377.2h.08M725.1 377.2h.08M730.2 377.2h.08M735.3 377.2h.08M740.4 377.2h.08M745.4 377.2h.08M750.5 377.2h.08M755.6 377.2h.08M760.7 377.2h.08M765.7 377.2h.08M770.8 377.2h.08M775.9 377.2h.08M781.0 377.2h.08M786.1 377.2h.08M791.1 377.2h.08M796.2 377.2h.08M801.3 377.2h.08M806.4 377.2h.08M811.4 377.2h.08M816.5 377.2h.08M821.6 377.2h.08M826.7 377.2h.08M286.3 379.1h.08M291.4 379.1h.08M296.5 379.1h.08M301.6 379.1h.08M306.8 379.1h.08M311.9 379.1h.08M317.0 379.1h.08M322.1 379.1h.08M327.2 379.1h.08M332.3 379.1h.08M337.4 379.1h.08M342.5 379.1h.08M347.7 379.1h.08M352.8 379.1h.08M357.9 379.1h.08M363.0 379.1h.08M368.1 379.1h.08M373.2 379.1h.08M378.3 379.1h.08M383.4 379.1h.08M388.6 379.1h.08M393.7 379.1h.08M398.8 379.1h.08M403.9 379.1h.08M419.2 379.1h.08M424.3 379.1h.08M531.7 379.1h.08M536.8 379.1h.08M541.9 379.1h.08M547.0 379.1h.08M552.1 379.1h.08M557.3 379.1h.08M562.4 379.1h.08M567.5 379.1h.08M572.6 379.1h.08M577.7 379.1h.08M582.8 379.1h.08M587.9 379.1h.08M593.0 379.1h.08M598.2 379.1h.08M603.3 379.1h.08M608.4 379.1h.08M613.5 379.1h.08M618.6 379.1h.08M623.7 379.1h.08M628.8 379.1h.08M633.9 379.1h.08M639.1 379.1h.08M644.2 379.1h.08M649.3 379.1h.08M654.4 379.1h.08M659.5 379.1h.08M664.6 379.1h.08M669.7 379.1h.08M674.8 379.1h.08M679.9 379.1h.08M685.1 379.1h.08M690.2 379.1h.08M695.3 379.1h.08M700.4 379.1h.08M705.5 379.1h.08M710.6 379.1h.08M715.7 379.1h.08M720.8 379.1h.08M726.0 379.1h.08M731.1 379.1h.08M736.2 379.1h.08M741.3 379.1h.08M746.4 379.1h.08M751.5 379.1h.08M756.6 379.1h.08M761.7 379.1h.08M766.9 379.1h.08M772.0 379.1h.08M777.1 379.1h.08M782.2 379.1h.08M787.3 379.1h.08M792.4 379.1h.08M797.5 379.1h.08M802.6 379.1h.08M807.8 379.1h.08M812.9 379.1h.08M818.0 379.1h.08M828.2 379.1h.08M284.1 381.0h.08M289.2 381.0h.08M294.4 381.0h.08M299.5 381.0h.08M304.7 381.0h.08M309.8 381.0h.08M315.0 381.0h.08M320.1 381.0h.08M325.3 381.0h.08M330.4 381.0h.08M335.6 381.0h.08M340.7 381.0h.08M345.9 381.0h.08M351.0 381.0h.08M356.2 381.0h.08M361.3 381.0h.08M366.5 381.0h.08M371.6 381.0h.08M376.7 381.0h.08M381.9 381.0h.08M387.0 381.0h.08M392.2 381.0h.08M397.3 381.0h.08M402.5 381.0h.08M407.6 381.0h.08M536.3 381.0h.08M541.5 381.0h.08M546.6 381.0h.08M551.8 381.0h.08M556.9 381.0h.08M562.1 381.0h.08M567.2 381.0h.08M572.4 381.0h.08M577.5 381.0h.08M582.6 381.0h.08M587.8 381.0h.08M592.9 381.0h.08M598.1 381.0h.08M618.7 381.0h.08M623.8 381.0h.08M629.0 381.0h.08M634.1 381.0h.08M649.6 381.0h.08M654.7 381.0h.08M659.9 381.0h.08M665.0 381.0h.08M670.2 381.0h.08M675.3 381.0h.08M680.4 381.0h.08M685.6 381.0h.08M690.7 381.0h.08M695.9 381.0h.08M701.0 381.0h.08M706.2 381.0h.08M711.3 381.0h.08M716.5 381.0h.08M721.6 381.0h.08M726.8 381.0h.08M731.9 381.0h.08M737.1 381.0h.08M742.2 381.0h.08M747.4 381.0h.08M752.5 381.0h.08M757.7 381.0h.08M762.8 381.0h.08M768.0 381.0h.08M773.1 381.0h.08M778.2 381.0h.08M783.4 381.0h.08M788.5 381.0h.08M793.7 381.0h.08M798.8 381.0h.08M804.0 381.0h.08M809.1 381.0h.08M814.3 381.0h.08M819.4 381.0h.08","M281.9 382.9h.08M287.1 382.9h.08M292.2 382.9h.08M297.4 382.9h.08M302.6 382.9h.08M307.8 382.9h.08M313.0 382.9h.08M318.1 382.9h.08M323.3 382.9h.08M328.5 382.9h.08M333.7 382.9h.08M338.9 382.9h.08M344.1 382.9h.08M349.2 382.9h.08M354.4 382.9h.08M359.6 382.9h.08M364.8 382.9h.08M370.0 382.9h.08M375.2 382.9h.08M380.3 382.9h.08M385.5 382.9h.08M390.7 382.9h.08M401.1 382.9h.08M535.8 382.9h.08M541.0 382.9h.08M546.2 382.9h.08M551.4 382.9h.08M561.7 382.9h.08M572.1 382.9h.08M577.3 382.9h.08M582.5 382.9h.08M587.6 382.9h.08M592.8 382.9h.08M618.7 382.9h.08M623.9 382.9h.08M629.1 382.9h.08M644.7 382.9h.08M649.8 382.9h.08M655.0 382.9h.08M660.2 382.9h.08M665.4 382.9h.08M670.6 382.9h.08M675.8 382.9h.08M680.9 382.9h.08M686.1 382.9h.08M691.3 382.9h.08M696.5 382.9h.08M701.7 382.9h.08M706.9 382.9h.08M712.0 382.9h.08M717.2 382.9h.08M722.4 382.9h.08M727.6 382.9h.08M732.8 382.9h.08M737.9 382.9h.08M743.1 382.9h.08M748.3 382.9h.08M753.5 382.9h.08M758.7 382.9h.08M763.9 382.9h.08M769.0 382.9h.08M774.2 382.9h.08M779.4 382.9h.08M784.6 382.9h.08M789.8 382.9h.08M795.0 382.9h.08M800.1 382.9h.08M805.3 382.9h.08M810.5 382.9h.08M815.7 382.9h.08M831.2 382.9h.08M836.4 382.9h.08M279.6 384.8h.08M284.9 384.8h.08M290.1 384.8h.08M295.3 384.8h.08M300.5 384.8h.08M305.7 384.8h.08M310.9 384.8h.08M316.2 384.8h.08M321.4 384.8h.08M326.6 384.8h.08M331.8 384.8h.08M337.0 384.8h.08M342.3 384.8h.08M347.5 384.8h.08M352.7 384.8h.08M357.9 384.8h.08M363.1 384.8h.08M368.3 384.8h.08M373.6 384.8h.08M378.8 384.8h.08M384.0 384.8h.08M389.2 384.8h.08M519.7 384.8h.08M524.9 384.8h.08M530.1 384.8h.08M535.3 384.8h.08M540.5 384.8h.08M561.4 384.8h.08M566.6 384.8h.08M577.1 384.8h.08M582.3 384.8h.08M587.5 384.8h.08M592.7 384.8h.08M608.4 384.8h.08M624.0 384.8h.08M629.2 384.8h.08M634.5 384.8h.08M644.9 384.8h.08M650.1 384.8h.08M655.3 384.8h.08M660.5 384.8h.08M665.8 384.8h.08M671.0 384.8h.08M676.2 384.8h.08M681.4 384.8h.08M686.6 384.8h.08M691.9 384.8h.08M697.1 384.8h.08M702.3 384.8h.08M707.5 384.8h.08M712.7 384.8h.08M717.9 384.8h.08M723.2 384.8h.08M728.4 384.8h.08M733.6 384.8h.08M738.8 384.8h.08M744.0 384.8h.08M749.3 384.8h.08M754.5 384.8h.08M759.7 384.8h.08M764.9 384.8h.08M770.1 384.8h.08M775.3 384.8h.08M780.6 384.8h.08M785.8 384.8h.08M791.0 384.8h.08M796.2 384.8h.08M801.4 384.8h.08M827.5 384.8h.08M277.4 386.7h.08M282.6 386.7h.08M287.9 386.7h.08M293.1 386.7h.08M298.4 386.7h.08M303.7 386.7h.08M308.9 386.7h.08M314.2 386.7h.08M319.4 386.7h.08M324.7 386.7h.08M329.9 386.7h.08M335.2 386.7h.08M340.4 386.7h.08M345.7 386.7h.08M350.9 386.7h.08M356.2 386.7h.08M361.4 386.7h.08M366.7 386.7h.08M371.9 386.7h.08M377.2 386.7h.08M519.0 386.7h.08M524.3 386.7h.08M529.5 386.7h.08M576.8 386.7h.08M582.1 386.7h.08M592.6 386.7h.08M597.8 386.7h.08M603.1 386.7h.08M608.3 386.7h.08M613.6 386.7h.08M618.8 386.7h.08M624.1 386.7h.08M629.4 386.7h.08M634.6 386.7h.08M650.4 386.7h.08M655.6 386.7h.08M660.9 386.7h.08M666.1 386.7h.08M671.4 386.7h.08M676.6 386.7h.08M681.9 386.7h.08M687.1 386.7h.08M692.4 386.7h.08M697.6 386.7h.08M702.9 386.7h.08M708.2 386.7h.08M713.4 386.7h.08M718.7 386.7h.08M723.9 386.7h.08M729.2 386.7h.08M734.4 386.7h.08M739.7 386.7h.08M744.9 386.7h.08M750.2 386.7h.08M755.4 386.7h.08M760.7 386.7h.08M765.9 386.7h.08M771.2 386.7h.08M776.4 386.7h.08M781.7 386.7h.08M792.2 386.7h.08M797.5 386.7h.08M802.7 386.7h.08M275.1 388.6h.08M280.4 388.6h.08M285.7 388.6h.08M291.0 388.6h.08M296.3 388.6h.08M301.6 388.6h.08M306.9 388.6h.08M312.2 388.6h.08M317.4 388.6h.08M322.7 388.6h.08M328.0 388.6h.08M333.3 388.6h.08M338.6 388.6h.08M343.9 388.6h.08M349.2 388.6h.08M354.5 388.6h.08M359.8 388.6h.08M365.0 388.6h.08M370.3 388.6h.08M518.4 388.6h.08M523.7 388.6h.08M529.0 388.6h.08M560.7 388.6h.08M566.0 388.6h.08M581.9 388.6h.08M592.4 388.6h.08M597.7 388.6h.08M603.0 388.6h.08M608.3 388.6h.08M613.6 388.6h.08M618.9 388.6h.08M624.2 388.6h.08M629.5 388.6h.08M634.8 388.6h.08M650.6 388.6h.08M655.9 388.6h.08M661.2 388.6h.08M666.5 388.6h.08M671.8 388.6h.08M677.1 388.6h.08M682.3 388.6h.08M687.6 388.6h.08M692.9 388.6h.08M698.2 388.6h.08M703.5 388.6h.08M708.8 388.6h.08M714.1 388.6h.08M719.4 388.6h.08M724.7 388.6h.08M729.9 388.6h.08M735.2 388.6h.08M740.5 388.6h.08M745.8 388.6h.08M751.1 388.6h.08M756.4 388.6h.08M761.7 388.6h.08M767.0 388.6h.08M772.2 388.6h.08M777.5 388.6h.08M782.8 388.6h.08M804.0 388.6h.08M830.4 388.6h.08M278.2 390.6h.08M283.5 390.6h.08M288.8 390.6h.08M294.2 390.6h.08M299.5 390.6h.08M304.8 390.6h.08M310.1 390.6h.08M315.5 390.6h.08M320.8 390.6h.08M326.1 390.6h.08M331.4 390.6h.08M336.8 390.6h.08M342.1 390.6h.08M347.4 390.6h.08M352.7 390.6h.08M358.0 390.6h.08M363.4 390.6h.08M368.7 390.6h.08M523.1 390.6h.08M533.7 390.6h.08M539.1 390.6h.08M544.4 390.6h.08M549.7 390.6h.08M555.0 390.6h.08M613.6 390.6h.08M618.9 390.6h.08M624.2 390.6h.08M629.6 390.6h.08M634.9 390.6h.08M640.2 390.6h.08M645.5 390.6h.08M650.9 390.6h.08M656.2 390.6h.08M661.5 390.6h.08M666.8 390.6h.08M672.1 390.6h.08M677.5 390.6h.08M682.8 390.6h.08M688.1 390.6h.08M693.4 390.6h.08M698.8 390.6h.08M704.1 390.6h.08M709.4 390.6h.08M714.7 390.6h.08M720.1 390.6h.08M725.4 390.6h.08M730.7 390.6h.08M736.0 390.6h.08M741.4 390.6h.08M746.7 390.6h.08M752.0 390.6h.08M757.3 390.6h.08M762.7 390.6h.08M768.0 390.6h.08M773.3 390.6h.08M778.6 390.6h.08M783.9 390.6h.08M805.2 390.6h.08M821.2 390.6h.08M826.5 390.6h.08M831.9 390.6h.08M281.3 392.5h.08M286.7 392.5h.08M292.0 392.5h.08M297.4 392.5h.08M302.7 392.5h.08M308.1 392.5h.08M313.5 392.5h.08M318.8 392.5h.08M324.2 392.5h.08M329.5 392.5h.08M334.9 392.5h.08M340.3 392.5h.08M345.6 392.5h.08M351.0 392.5h.08M356.3 392.5h.08M361.7 392.5h.08M517.1 392.5h.08M522.5 392.5h.08M527.8 392.5h.08M533.2 392.5h.08M538.5 392.5h.08M543.9 392.5h.08M549.3 392.5h.08M554.6 392.5h.08M613.6 392.5h.08M618.9 392.5h.08M624.3 392.5h.08M629.6 392.5h.08M635.0 392.5h.08M640.4 392.5h.08M645.7 392.5h.08M651.1 392.5h.08M656.4 392.5h.08M661.8 392.5h.08M667.2 392.5h.08M672.5 392.5h.08M677.9 392.5h.08M683.2 392.5h.08M688.6 392.5h.08M694.0 392.5h.08M699.3 392.5h.08M704.7 392.5h.08M710.0 392.5h.08M715.4 392.5h.08M720.7 392.5h.08M726.1 392.5h.08M731.5 392.5h.08M736.8 392.5h.08M742.2 392.5h.08M747.5 392.5h.08M752.9 392.5h.08M758.3 392.5h.08M763.6 392.5h.08M769.0 392.5h.08M774.3 392.5h.08M779.7 392.5h.08M785.1 392.5h.08M790.4 392.5h.08M811.8 392.5h.08M817.2 392.5h.08M284.5 394.5h.08M289.9 394.5h.08M295.3 394.5h.08M300.7 394.5h.08M306.1 394.5h.08M311.5 394.5h.08M316.9 394.5h.08M322.2 394.5h.08M327.6 394.5h.08M333.0 394.5h.08M338.4 394.5h.08M343.8 394.5h.08M349.2 394.5h.08M354.6 394.5h.08M516.4 394.5h.08M521.8 394.5h.08M527.2 394.5h.08M532.6 394.5h.08M538.0 394.5h.08M543.4 394.5h.08M548.8 394.5h.08M554.2 394.5h.08M559.6 394.5h.08M565.0 394.5h.08M575.8 394.5h.08M581.2 394.5h.08M586.6 394.5h.08M592.0 394.5h.08M597.4 394.5h.08M608.1 394.5h.08M613.5 394.5h.08M618.9 394.5h.08M624.3 394.5h.08M629.7 394.5h.08M635.1 394.5h.08M640.5 394.5h.08M645.9 394.5h.08M651.3 394.5h.08M656.7 394.5h.08M662.1 394.5h.08M667.5 394.5h.08M672.9 394.5h.08M678.3 394.5h.08M683.7 394.5h.08M689.1 394.5h.08M694.5 394.5h.08M699.8 394.5h.08M705.2 394.5h.08M710.6 394.5h.08M716.0 394.5h.08M721.4 394.5h.08M726.8 394.5h.08M732.2 394.5h.08M737.6 394.5h.08M743.0 394.5h.08M748.4 394.5h.08M753.8 394.5h.08M759.2 394.5h.08M764.6 394.5h.08M770.0 394.5h.08M775.4 394.5h.08M780.8 394.5h.08M786.2 394.5h.08M791.5 394.5h.08M293.2 396.5h.08M298.6 396.5h.08M304.0 396.5h.08M309.4 396.5h.08M314.9 396.5h.08M320.3 396.5h.08M352.9 396.5h.08M510.3 396.5h.08M515.8 396.5h.08M521.2 396.5h.08M526.6 396.5h.08M532.1 396.5h.08M537.5 396.5h.08M542.9 396.5h.08M548.3 396.5h.08M553.8 396.5h.08M559.2 396.5h.08M564.6 396.5h.08M570.1 396.5h.08M575.5 396.5h.08M580.9 396.5h.08M586.4 396.5h.08M591.8 396.5h.08M597.2 396.5h.08M602.6 396.5h.08M608.1 396.5h.08M613.5 396.5h.08M618.9 396.5h.08M624.4 396.5h.08M629.8 396.5h.08M635.2 396.5h.08M646.1 396.5h.08M651.5 396.5h.08M656.9 396.5h.08M662.4 396.5h.08M667.8 396.5h.08M673.2 396.5h.08M678.7 396.5h.08M684.1 396.5h.08M689.5 396.5h.08M694.9 396.5h.08M700.4 396.5h.08M705.8 396.5h.08M711.2 396.5h.08M716.7 396.5h.08M722.1 396.5h.08M727.5 396.5h.08M732.9 396.5h.08M738.4 396.5h.08M743.8 396.5h.08M749.2 396.5h.08M754.7 396.5h.08M760.1 396.5h.08M765.5 396.5h.08M771.0 396.5h.08M776.4 396.5h.08M781.8 396.5h.08M787.2 396.5h.08M792.7 396.5h.08M285.6 398.6h.08M291.0 398.6h.08M296.5 398.6h.08M302.0 398.6h.08M307.4 398.6h.08M312.9 398.6h.08M318.4 398.6h.08M504.2 398.6h.08M509.6 398.6h.08M515.1 398.6h.08M520.5 398.6h.08M526.0 398.6h.08M531.5 398.6h.08M536.9 398.6h.08M542.4 398.6h.08M547.9 398.6h.08M553.3 398.6h.08M558.8 398.6h.08M564.3 398.6h.08M569.7 398.6h.08M575.2 398.6h.08M580.7 398.6h.08M586.1 398.6h.08M591.6 398.6h.08M597.1 398.6h.08M602.5 398.6h.08M613.4 398.6h.08M618.9 398.6h.08M624.4 398.6h.08M629.8 398.6h.08M635.3 398.6h.08M651.7 398.6h.08M657.2 398.6h.08M662.6 398.6h.08M668.1 398.6h.08M673.6 398.6h.08M679.0 398.6h.08M684.5 398.6h.08M690.0 398.6h.08M695.4 398.6h.08M700.9 398.6h.08M706.3 398.6h.08M711.8 398.6h.08M717.3 398.6h.08M722.7 398.6h.08M728.2 398.6h.08M733.7 398.6h.08M739.1 398.6h.08M744.6 398.6h.08M750.1 398.6h.08M755.5 398.6h.08M761.0 398.6h.08M766.5 398.6h.08M771.9 398.6h.08M777.4 398.6h.08M782.9 398.6h.08M788.3 398.6h.08M793.8 398.6h.08M294.4 400.6h.08M299.9 400.6h.08M305.4 400.6h.08M310.9 400.6h.08M503.4 400.6h.08M508.9 400.6h.08M514.4 400.6h.08M519.9 400.6h.08M525.4 400.6h.08M530.9 400.6h.08M536.4 400.6h.08M541.9 400.6h.08M547.4 400.6h.08M552.9 400.6h.08M558.4 400.6h.08M563.9 400.6h.08M569.4 400.6h.08M574.9 400.6h.08M580.4 400.6h.08M585.9 400.6h.08M591.4 400.6h.08M596.9 400.6h.08M602.4 400.6h.08M613.4 400.6h.08M618.9 400.6h.08M624.4 400.6h.08M629.9 400.6h.08M635.4 400.6h.08M640.9 400.6h.08M651.9 400.6h.08M679.4 400.6h.08M684.9 400.6h.08M690.4 400.6h.08M695.9 400.6h.08M701.4 400.6h.08M706.9 400.6h.08M712.4 400.6h.08M717.9 400.6h.08M723.4 400.6h.08M728.9 400.6h.08M734.4 400.6h.08M739.9 400.6h.08M745.4 400.6h.08M750.9 400.6h.08M756.4 400.6h.08M761.9 400.6h.08M767.4 400.6h.08M772.9 400.6h.08M778.4 400.6h.08M783.9 400.6h.08M789.4 400.6h.08M297.8 402.7h.08M303.3 402.7h.08M308.9 402.7h.08M347.6 402.7h.08M353.2 402.7h.08M497.1 402.7h.08M502.6 402.7h.08M508.1 402.7h.08M513.7 402.7h.08M519.2 402.7h.08M524.8 402.7h.08M530.3 402.7h.08M535.8 402.7h.08M541.4 402.7h.08M546.9 402.7h.08M552.4 402.7h.08M558.0 402.7h.08M563.5 402.7h.08M569.0 402.7h.08M574.6 402.7h.08M580.1 402.7h.08M585.6 402.7h.08M591.2 402.7h.08M596.7 402.7h.08M602.2 402.7h.08M607.8 402.7h.08M618.9 402.7h.08M624.4 402.7h.08M629.9 402.7h.08M635.5 402.7h.08M641.0 402.7h.08M646.5 402.7h.08M652.1 402.7h.08M657.6 402.7h.08M685.3 402.7h.08M690.8 402.7h.08M696.3 402.7h.08M701.9 402.7h.08M707.4 402.7h.08M713.0 402.7h.08M718.5 402.7h.08M724.0 402.7h.08M729.6 402.7h.08M735.1 402.7h.08M740.6 402.7h.08M746.2 402.7h.08M751.7 402.7h.08M757.2 402.7h.08M762.8 402.7h.08M768.3 402.7h.08M773.8 402.7h.08M779.4 402.7h.08M784.9 402.7h.08M295.7 404.7h.08M301.3 404.7h.08M306.9 404.7h.08M312.4 404.7h.08M329.1 404.7h.08M334.7 404.7h.08M362.6 404.7h.08M496.3 404.7h.08M501.8 404.7h.08M507.4 404.7h.08M513.0 404.7h.08M518.5 404.7h.08M524.1 404.7h.08M529.7 404.7h.08M535.3 404.7h.08M540.8 404.7h.08M546.4 404.7h.08M552.0 404.7h.08M557.5 404.7h.08M563.1 404.7h.08M568.7 404.7h.08M574.2 404.7h.08M579.8 404.7h.08M585.4 404.7h.08M591.0 404.7h.08M596.5 404.7h.08M602.1 404.7h.08M607.7 404.7h.08M618.8 404.7h.08M624.4 404.7h.08M629.9 404.7h.08M635.5 404.7h.08M641.1 404.7h.08M646.7 404.7h.08M652.2 404.7h.08M657.8 404.7h.08M696.8 404.7h.08M702.4 404.7h.08M707.9 404.7h.08M713.5 404.7h.08M719.1 404.7h.08M735.8 404.7h.08M741.4 404.7h.08M746.9 404.7h.08M752.5 404.7h.08M758.1 404.7h.08M763.6 404.7h.08M774.8 404.7h.08M299.2 406.8h.08M304.8 406.8h.08M310.4 406.8h.08M316.0 406.8h.08M321.6 406.8h.08M327.3 406.8h.08M366.5 406.8h.08M372.1 406.8h.08M495.4 406.8h.08M501.0 406.8h.08M506.6 406.8h.08M512.2 406.8h.08M517.8 406.8h.08M523.5 406.8h.08M529.1 406.8h.08M534.7 406.8h.08M540.3 406.8h.08M545.9 406.8h.08M551.5 406.8h.08M557.1 406.8h.08M562.7 406.8h.08M568.3 406.8h.08M573.9 406.8h.08M579.5 406.8h.08M585.1 406.8h.08M590.7 406.8h.08M596.3 406.8h.08M601.9 406.8h.08M607.5 406.8h.08M613.1 406.8h.08M624.4 406.8h.08M630.0 406.8h.08M635.6 406.8h.08M641.2 406.8h.08M646.8 406.8h.08M652.4 406.8h.08M697.2 406.8h.08M702.8 406.8h.08M708.4 406.8h.08M714.1 406.8h.08M742.1 406.8h.08M747.7 406.8h.08M753.3 406.8h.08M758.9 406.8h.08M764.5 406.8h.08M775.7 406.8h.08M308.4 408.9h.08M314.1 408.9h.08M319.7 408.9h.08M325.4 408.9h.08M494.6 408.9h.08M500.2 408.9h.08M505.9 408.9h.08M511.5 408.9h.08M517.1 408.9h.08M522.8 408.9h.08M528.4 408.9h.08M534.1 408.9h.08M539.7 408.9h.08M545.4 408.9h.08M551.0 408.9h.08M556.6 408.9h.08M562.3 408.9h.08M567.9 408.9h.08M573.6 408.9h.08M579.2 408.9h.08M584.8 408.9h.08M590.5 408.9h.08M596.1 408.9h.08M601.8 408.9h.08M607.4 408.9h.08M613.0 408.9h.08M630.0 408.9h.08M635.6 408.9h.08M641.3 408.9h.08M697.7 408.9h.08M703.3 408.9h.08M708.9 408.9h.08M742.8 408.9h.08M748.4 408.9h.08M754.1 408.9h.08M759.7 408.9h.08M765.4 408.9h.08M771.0 408.9h.08M323.4 411.0h.08M329.1 411.0h.08M334.8 411.0h.08M493.7 411.0h.08M499.4 411.0h.08M505.1 411.0h.08M510.8 411.0h.08M516.4 411.0h.08M522.1 411.0h.08M527.8 411.0h.08M533.5 411.0h.08M539.1 411.0h.08M544.8 411.0h.08M550.5 411.0h.08M556.2 411.0h.08M561.8 411.0h.08M567.5 411.0h.08M573.2 411.0h.08M578.9 411.0h.08M584.6 411.0h.08M590.2 411.0h.08M595.9 411.0h.08M601.6 411.0h.08M607.3 411.0h.08M612.9 411.0h.08M618.6 411.0h.08M630.0 411.0h.08M635.6 411.0h.08M698.1 411.0h.08M703.8 411.0h.08M709.4 411.0h.08M754.8 411.0h.08M760.5 411.0h.08M766.2 411.0h.08M771.9 411.0h.08M805.9 411.0h.08M332.9 413.2h.08M492.9 413.2h.08M498.6 413.2h.08M504.3 413.2h.08M510.0 413.2h.08M515.7 413.2h.08M521.4 413.2h.08M527.1 413.2h.08M532.9 413.2h.08M538.6 413.2h.08M544.3 413.2h.08M550.0 413.2h.08M555.7 413.2h.08M561.4 413.2h.08M567.1 413.2h.08M572.8 413.2h.08M578.5 413.2h.08M584.3 413.2h.08M590.0 413.2h.08M595.7 413.2h.08M601.4 413.2h.08M607.1 413.2h.08M612.8 413.2h.08M618.5 413.2h.08M624.2 413.2h.08M704.2 413.2h.08M767.0 413.2h.08M772.7 413.2h.08M812.7 413.2h.08","M331.1 415.3h.08M354.1 415.3h.08M359.8 415.3h.08M365.6 415.3h.08M371.3 415.3h.08M377.1 415.3h.08M382.8 415.3h.08M497.7 415.3h.08M503.5 415.3h.08M509.2 415.3h.08M515.0 415.3h.08M520.7 415.3h.08M526.5 415.3h.08M532.2 415.3h.08M538.0 415.3h.08M543.7 415.3h.08M549.5 415.3h.08M555.2 415.3h.08M561.0 415.3h.08M566.7 415.3h.08M572.5 415.3h.08M578.2 415.3h.08M583.9 415.3h.08M589.7 415.3h.08M595.4 415.3h.08M601.2 415.3h.08M606.9 415.3h.08M612.7 415.3h.08M618.4 415.3h.08M624.2 415.3h.08M629.9 415.3h.08M635.7 415.3h.08M641.4 415.3h.08M704.6 415.3h.08M767.8 415.3h.08M346.6 417.5h.08M352.3 417.5h.08M358.1 417.5h.08M363.9 417.5h.08M369.7 417.5h.08M375.5 417.5h.08M381.3 417.5h.08M387.0 417.5h.08M496.9 417.5h.08M502.7 417.5h.08M508.5 417.5h.08M514.2 417.5h.08M520.0 417.5h.08M525.8 417.5h.08M531.6 417.5h.08M537.4 417.5h.08M543.2 417.5h.08M548.9 417.5h.08M554.7 417.5h.08M560.5 417.5h.08M566.3 417.5h.08M572.1 417.5h.08M577.8 417.5h.08M583.6 417.5h.08M589.4 417.5h.08M595.2 417.5h.08M601.0 417.5h.08M606.8 417.5h.08M612.5 417.5h.08M618.3 417.5h.08M624.1 417.5h.08M629.9 417.5h.08M635.7 417.5h.08M710.8 417.5h.08M757.1 417.5h.08M809.1 417.5h.08M814.9 417.5h.08M350.6 419.7h.08M356.4 419.7h.08M362.2 419.7h.08M368.1 419.7h.08M373.9 419.7h.08M379.7 419.7h.08M385.5 419.7h.08M391.3 419.7h.08M397.1 419.7h.08M501.9 419.7h.08M507.7 419.7h.08M513.5 419.7h.08M519.3 419.7h.08M525.1 419.7h.08M536.8 419.7h.08M542.6 419.7h.08M548.4 419.7h.08M554.2 419.7h.08M560.0 419.7h.08M565.9 419.7h.08M571.7 419.7h.08M577.5 419.7h.08M583.3 419.7h.08M589.1 419.7h.08M594.9 419.7h.08M600.8 419.7h.08M606.6 419.7h.08M612.4 419.7h.08M618.2 419.7h.08M624.0 419.7h.08M629.8 419.7h.08M635.7 419.7h.08M763.6 419.7h.08M798.5 419.7h.08M816.0 419.7h.08M348.9 421.9h.08M354.7 421.9h.08M360.6 421.9h.08M366.4 421.9h.08M372.3 421.9h.08M378.1 421.9h.08M384.0 421.9h.08M389.8 421.9h.08M395.7 421.9h.08M401.5 421.9h.08M547.9 421.9h.08M553.7 421.9h.08M559.6 421.9h.08M565.4 421.9h.08M571.3 421.9h.08M577.1 421.9h.08M583.0 421.9h.08M588.8 421.9h.08M594.7 421.9h.08M600.5 421.9h.08M606.4 421.9h.08M612.2 421.9h.08M618.1 421.9h.08M623.9 421.9h.08M629.8 421.9h.08M752.7 421.9h.08M764.4 421.9h.08M793.7 421.9h.08M799.5 421.9h.08M341.2 424.1h.08M347.1 424.1h.08M353.0 424.1h.08M358.9 424.1h.08M364.8 424.1h.08M370.7 424.1h.08M376.5 424.1h.08M382.4 424.1h.08M388.3 424.1h.08M394.2 424.1h.08M400.1 424.1h.08M406.0 424.1h.08M547.3 424.1h.08M553.2 424.1h.08M559.1 424.1h.08M565.0 424.1h.08M570.8 424.1h.08M576.7 424.1h.08M582.6 424.1h.08M588.5 424.1h.08M594.4 424.1h.08M600.3 424.1h.08M606.2 424.1h.08M612.1 424.1h.08M617.9 424.1h.08M623.8 424.1h.08M759.3 424.1h.08M782.8 424.1h.08M788.7 424.1h.08M794.6 424.1h.08M800.5 424.1h.08M818.1 424.1h.08M333.5 426.3h.08M339.4 426.3h.08M345.3 426.3h.08M351.3 426.3h.08M357.2 426.3h.08M363.1 426.3h.08M369.0 426.3h.08M375.0 426.3h.08M380.9 426.3h.08M386.8 426.3h.08M392.7 426.3h.08M398.6 426.3h.08M404.6 426.3h.08M546.7 426.3h.08M552.6 426.3h.08M558.6 426.3h.08M564.5 426.3h.08M570.4 426.3h.08M576.3 426.3h.08M582.3 426.3h.08M588.2 426.3h.08M594.1 426.3h.08M600.0 426.3h.08M606.0 426.3h.08M611.9 426.3h.08M617.8 426.3h.08M765.9 426.3h.08M783.6 426.3h.08M789.6 426.3h.08M795.5 426.3h.08M801.4 426.3h.08M807.3 426.3h.08M837.0 426.3h.08M337.6 428.6h.08M343.6 428.6h.08M349.5 428.6h.08M355.5 428.6h.08M361.4 428.6h.08M367.4 428.6h.08M373.3 428.6h.08M379.3 428.6h.08M385.3 428.6h.08M391.2 428.6h.08M397.2 428.6h.08M403.1 428.6h.08M409.1 428.6h.08M415.1 428.6h.08M421.0 428.6h.08M546.1 428.6h.08M552.1 428.6h.08M558.1 428.6h.08M564.0 428.6h.08M570.0 428.6h.08M575.9 428.6h.08M581.9 428.6h.08M587.8 428.6h.08M593.8 428.6h.08M599.8 428.6h.08M605.7 428.6h.08M611.7 428.6h.08M617.6 428.6h.08M766.6 428.6h.08M772.6 428.6h.08M790.4 428.6h.08M796.4 428.6h.08M808.3 428.6h.08M838.1 428.6h.08M850.0 428.6h.08M856.0 428.6h.08M329.8 430.9h.08M335.8 430.9h.08M341.8 430.9h.08M347.8 430.9h.08M353.8 430.9h.08M359.8 430.9h.08M365.7 430.9h.08M371.7 430.9h.08M377.7 430.9h.08M383.7 430.9h.08M389.7 430.9h.08M395.7 430.9h.08M401.7 430.9h.08M407.7 430.9h.08M413.7 430.9h.08M419.7 430.9h.08M425.7 430.9h.08M431.7 430.9h.08M551.5 430.9h.08M557.5 430.9h.08M563.5 430.9h.08M569.5 430.9h.08M575.5 430.9h.08M581.5 430.9h.08M587.5 430.9h.08M593.5 430.9h.08M599.5 430.9h.08M605.5 430.9h.08M611.5 430.9h.08M773.3 430.9h.08M809.3 430.9h.08M851.2 430.9h.08M857.2 430.9h.08M863.2 430.9h.08M869.2 430.9h.08M327.9 433.2h.08M333.9 433.2h.08M340.0 433.2h.08M346.0 433.2h.08M352.0 433.2h.08M358.1 433.2h.08M364.1 433.2h.08M370.1 433.2h.08M376.1 433.2h.08M382.2 433.2h.08M388.2 433.2h.08M394.2 433.2h.08M400.3 433.2h.08M406.3 433.2h.08M412.3 433.2h.08M418.3 433.2h.08M424.4 433.2h.08M430.4 433.2h.08M436.4 433.2h.08M557.0 433.2h.08M563.0 433.2h.08M569.1 433.2h.08M575.1 433.2h.08M581.1 433.2h.08M587.2 433.2h.08M593.2 433.2h.08M599.2 433.2h.08M605.2 433.2h.08M611.3 433.2h.08M780.1 433.2h.08M786.1 433.2h.08M792.1 433.2h.08M858.5 433.2h.08M864.5 433.2h.08M870.5 433.2h.08M332.1 435.5h.08M338.2 435.5h.08M344.2 435.5h.08M350.3 435.5h.08M356.4 435.5h.08M362.4 435.5h.08M368.5 435.5h.08M374.5 435.5h.08M380.6 435.5h.08M386.7 435.5h.08M392.7 435.5h.08M398.8 435.5h.08M404.9 435.5h.08M410.9 435.5h.08M417.0 435.5h.08M423.1 435.5h.08M429.1 435.5h.08M556.5 435.5h.08M562.5 435.5h.08M568.6 435.5h.08M574.7 435.5h.08M580.7 435.5h.08M586.8 435.5h.08M592.9 435.5h.08M598.9 435.5h.08M605.0 435.5h.08M611.0 435.5h.08M823.3 435.5h.08M865.7 435.5h.08M877.9 435.5h.08M330.2 437.8h.08M336.3 437.8h.08M342.4 437.8h.08M348.5 437.8h.08M354.6 437.8h.08M360.7 437.8h.08M366.8 437.8h.08M372.9 437.8h.08M379.0 437.8h.08M385.1 437.8h.08M391.2 437.8h.08M397.3 437.8h.08M403.4 437.8h.08M409.5 437.8h.08M415.6 437.8h.08M421.7 437.8h.08M427.8 437.8h.08M555.9 437.8h.08M562.0 437.8h.08M568.1 437.8h.08M574.2 437.8h.08M580.3 437.8h.08M586.4 437.8h.08M592.5 437.8h.08M598.6 437.8h.08M604.7 437.8h.08M610.8 437.8h.08M616.9 437.8h.08M867.0 437.8h.08M334.5 440.1h.08M340.6 440.1h.08M346.8 440.1h.08M352.9 440.1h.08M359.1 440.1h.08M365.2 440.1h.08M371.3 440.1h.08M377.5 440.1h.08M383.6 440.1h.08M389.7 440.1h.08M395.9 440.1h.08M402.0 440.1h.08M408.1 440.1h.08M414.3 440.1h.08M420.4 440.1h.08M555.4 440.1h.08M561.5 440.1h.08M567.6 440.1h.08M573.8 440.1h.08M579.9 440.1h.08M586.0 440.1h.08M592.2 440.1h.08M598.3 440.1h.08M604.4 440.1h.08M610.6 440.1h.08M616.7 440.1h.08M843.7 440.1h.08M849.8 440.1h.08M868.2 440.1h.08M332.7 442.5h.08M338.8 442.5h.08M345.0 442.5h.08M351.2 442.5h.08M357.4 442.5h.08M363.5 442.5h.08M369.7 442.5h.08M375.9 442.5h.08M382.0 442.5h.08M388.2 442.5h.08M394.4 442.5h.08M400.5 442.5h.08M406.7 442.5h.08M412.9 442.5h.08M419.1 442.5h.08M548.6 442.5h.08M554.8 442.5h.08M561.0 442.5h.08M567.1 442.5h.08M573.3 442.5h.08M579.5 442.5h.08M585.6 442.5h.08M591.8 442.5h.08M598.0 442.5h.08M604.1 442.5h.08M610.3 442.5h.08M616.5 442.5h.08M635.0 442.5h.08M641.2 442.5h.08M826.3 442.5h.08M832.4 442.5h.08M838.6 442.5h.08M844.8 442.5h.08M850.9 442.5h.08M869.5 442.5h.08M875.6 442.5h.08M343.2 444.8h.08M349.4 444.8h.08M355.6 444.8h.08M361.8 444.8h.08M368.1 444.8h.08M374.3 444.8h.08M380.5 444.8h.08M386.7 444.8h.08M392.9 444.8h.08M399.1 444.8h.08M405.3 444.8h.08M411.5 444.8h.08M417.7 444.8h.08M548.0 444.8h.08M554.2 444.8h.08M560.4 444.8h.08M566.6 444.8h.08M572.8 444.8h.08M579.0 444.8h.08M585.2 444.8h.08M591.4 444.8h.08M597.6 444.8h.08M603.8 444.8h.08M610.1 444.8h.08M628.7 444.8h.08M634.9 444.8h.08M821.0 444.8h.08M827.2 444.8h.08M833.4 444.8h.08M839.6 444.8h.08M845.8 444.8h.08M852.1 444.8h.08M858.3 444.8h.08M870.7 444.8h.08M876.9 444.8h.08M341.4 447.2h.08M347.7 447.2h.08M353.9 447.2h.08M360.2 447.2h.08M366.4 447.2h.08M372.6 447.2h.08M378.9 447.2h.08M385.1 447.2h.08M391.4 447.2h.08M397.6 447.2h.08M403.8 447.2h.08M410.1 447.2h.08M416.3 447.2h.08M553.6 447.2h.08M559.9 447.2h.08M566.1 447.2h.08M572.3 447.2h.08M578.6 447.2h.08M584.8 447.2h.08M591.1 447.2h.08M597.3 447.2h.08M603.5 447.2h.08M628.5 447.2h.08M634.7 447.2h.08M822.0 447.2h.08M828.2 447.2h.08M834.4 447.2h.08M840.7 447.2h.08M846.9 447.2h.08M853.2 447.2h.08M859.4 447.2h.08M865.6 447.2h.08M871.9 447.2h.08M878.1 447.2h.08M884.4 447.2h.08M339.6 449.6h.08M345.9 449.6h.08M352.2 449.6h.08M358.5 449.6h.08M364.7 449.6h.08M371.0 449.6h.08M377.3 449.6h.08M383.6 449.6h.08M389.8 449.6h.08M396.1 449.6h.08M402.4 449.6h.08M408.7 449.6h.08M553.0 449.6h.08M559.3 449.6h.08M565.6 449.6h.08M571.8 449.6h.08M578.1 449.6h.08M584.4 449.6h.08M590.7 449.6h.08M596.9 449.6h.08M603.2 449.6h.08M628.3 449.6h.08M634.6 449.6h.08M804.0 449.6h.08M810.3 449.6h.08M816.6 449.6h.08M822.9 449.6h.08M829.1 449.6h.08M835.4 449.6h.08M841.7 449.6h.08M848.0 449.6h.08M854.2 449.6h.08M860.5 449.6h.08M866.8 449.6h.08M873.1 449.6h.08M879.3 449.6h.08M885.6 449.6h.08","M337.8 452.0h.08M344.1 452.0h.08M350.5 452.0h.08M356.8 452.0h.08M363.1 452.0h.08M369.4 452.0h.08M375.7 452.0h.08M382.0 452.0h.08M388.3 452.0h.08M394.6 452.0h.08M552.4 452.0h.08M558.7 452.0h.08M565.0 452.0h.08M571.3 452.0h.08M577.6 452.0h.08M584.0 452.0h.08M590.3 452.0h.08M596.6 452.0h.08M602.9 452.0h.08M628.1 452.0h.08M634.4 452.0h.08M804.8 452.0h.08M811.2 452.0h.08M817.5 452.0h.08M823.8 452.0h.08M830.1 452.0h.08M836.4 452.0h.08M842.7 452.0h.08M849.0 452.0h.08M855.3 452.0h.08M861.6 452.0h.08M868.0 452.0h.08M874.3 452.0h.08M880.6 452.0h.08M886.9 452.0h.08M893.2 452.0h.08M336.0 454.5h.08M342.4 454.5h.08M348.7 454.5h.08M355.1 454.5h.08M361.4 454.5h.08M367.7 454.5h.08M374.1 454.5h.08M380.4 454.5h.08M386.8 454.5h.08M551.8 454.5h.08M558.1 454.5h.08M564.5 454.5h.08M570.8 454.5h.08M577.2 454.5h.08M583.5 454.5h.08M589.9 454.5h.08M596.2 454.5h.08M805.6 454.5h.08M812.0 454.5h.08M818.3 454.5h.08M824.7 454.5h.08M831.0 454.5h.08M837.4 454.5h.08M843.7 454.5h.08M850.1 454.5h.08M856.4 454.5h.08M862.7 454.5h.08M869.1 454.5h.08M875.4 454.5h.08M881.8 454.5h.08M888.1 454.5h.08M894.5 454.5h.08M900.8 454.5h.08M334.2 456.9h.08M340.6 456.9h.08M346.9 456.9h.08M353.3 456.9h.08M359.7 456.9h.08M366.1 456.9h.08M372.5 456.9h.08M378.9 456.9h.08M385.2 456.9h.08M557.5 456.9h.08M563.9 456.9h.08M570.3 456.9h.08M576.7 456.9h.08M583.1 456.9h.08M589.4 456.9h.08M806.4 456.9h.08M812.8 456.9h.08M819.2 456.9h.08M825.6 456.9h.08M831.9 456.9h.08M838.3 456.9h.08M844.7 456.9h.08M851.1 456.9h.08M857.5 456.9h.08M863.8 456.9h.08M870.2 456.9h.08M876.6 456.9h.08M883.0 456.9h.08M889.4 456.9h.08M895.7 456.9h.08M902.1 456.9h.08M332.3 459.4h.08M338.8 459.4h.08M345.2 459.4h.08M351.6 459.4h.08M358.0 459.4h.08M364.4 459.4h.08M370.8 459.4h.08M377.3 459.4h.08M556.9 459.4h.08M563.3 459.4h.08M569.8 459.4h.08M576.2 459.4h.08M582.6 459.4h.08M589.0 459.4h.08M813.6 459.4h.08M820.0 459.4h.08M826.4 459.4h.08M832.8 459.4h.08M839.3 459.4h.08M845.7 459.4h.08M852.1 459.4h.08M858.5 459.4h.08M864.9 459.4h.08M871.3 459.4h.08M877.8 459.4h.08M884.2 459.4h.08M890.6 459.4h.08M897.0 459.4h.08M903.4 459.4h.08M330.5 461.9h.08M336.9 461.9h.08M343.4 461.9h.08M349.9 461.9h.08M356.3 461.9h.08M362.8 461.9h.08M369.2 461.9h.08M375.7 461.9h.08M562.8 461.9h.08M569.2 461.9h.08M575.7 461.9h.08M582.1 461.9h.08M814.4 461.9h.08M820.8 461.9h.08M827.3 461.9h.08M833.7 461.9h.08M859.6 461.9h.08M866.0 461.9h.08M872.5 461.9h.08M878.9 461.9h.08M885.4 461.9h.08M891.8 461.9h.08M898.3 461.9h.08M904.7 461.9h.08M328.6 464.4h.08M335.1 464.4h.08M341.6 464.4h.08M348.1 464.4h.08M354.6 464.4h.08M367.6 464.4h.08M562.2 464.4h.08M815.2 464.4h.08M867.1 464.4h.08M873.6 464.4h.08M880.0 464.4h.08M886.5 464.4h.08M893.0 464.4h.08M899.5 464.4h.08M320.2 466.9h.08M326.8 466.9h.08M333.3 466.9h.08M339.8 466.9h.08M346.3 466.9h.08M352.9 466.9h.08M359.4 466.9h.08M874.6 466.9h.08M881.2 466.9h.08M887.7 466.9h.08M894.2 466.9h.08M900.7 466.9h.08M318.3 469.4h.08M324.9 469.4h.08M331.4 469.4h.08M338.0 469.4h.08M344.6 469.4h.08M351.1 469.4h.08M967.5 469.4h.08M974.1 469.4h.08M316.4 472.0h.08M323.0 472.0h.08M329.6 472.0h.08M336.2 472.0h.08M342.8 472.0h.08M890.0 472.0h.08M962.5 472.0h.08M969.1 472.0h.08M314.5 474.6h.08M321.1 474.6h.08M327.7 474.6h.08M334.3 474.6h.08M897.7 474.6h.08M964.0 474.6h.08M312.5 477.1h.08M319.2 477.1h.08M325.8 477.1h.08M952.2 477.1h.08M958.9 477.1h.08M310.6 479.7h.08M317.3 479.7h.08M324.0 479.7h.08M301.9 482.4h.08M308.6 482.4h.08M315.3 482.4h.08M692.4 482.4h.08M299.8 485.0h.08M306.6 485.0h.08M313.4 485.0h.08M340.5 485.0h.08M311.4 487.6h.08"];

function enterpriseWorldFloor(svg){
  const floor=advancedSVG("g",{class:"ent-world-floor"});
  // Perspective ground plane, not a map of configured endpoints.
  floor.append(advancedSVG("path",{class:"ent-floor-plane",d:"M180 349 H820 L1000 500 H0Z"}));
  const grid=advancedSVG("g",{class:"ent-floor-grid"});
  for(let i=0;i<17;i++){const x=i*68-44;grid.append(advancedSVG("path",{d:"M"+x+" 500 L"+(x*.58+210)+" 349"}));}
  for(const y of [349,360,374,390,409,434,465,499])grid.append(advancedSVG("path",{d:"M0 "+y+" H1000"}));
  floor.append(grid);
  floor.append(advancedSVG("ellipse",{class:"ent-floor-ambient",cx:500,cy:414,rx:365,ry:58}));
  const map=advancedSVG("g",{class:"ent-world-map"});
  enterpriseLandDots.forEach((d,i)=>map.append(advancedSVG("path",{class:"ent-world-dots ent-world-depth-"+i,d})));
  floor.append(map);svg.append(floor);
}
function enterpriseGlassGradient(kind){
  const defs=advancedSVG("defs");
  const stops=(name,vector,items)=>{
    const g=advancedSVG("linearGradient",{id:"ent-"+name+"-"+kind,...vector});
    for(const [offset,cls] of items)g.append(advancedSVG("stop",{offset,class:cls}));
    defs.append(g);
  };
  stops("glass",{x1:"0",y1:"0",x2:".2",y2:"1"},[["0%","ent-face-bright"],["18%","ent-face-blue"],["48%","ent-face-dark"],["78%","ent-face-dark"],["100%","ent-face-foot"]]);
  stops("rim",{x1:"0",y1:"0",x2:"1",y2:"1"},[["0%","ent-rim-white"],["22%","ent-rim-blue"],["50%","ent-rim-dim"],["77%","ent-rim-blue"],["100%","ent-rim-white"]]);
  stops("reflect",{x1:"0",y1:"0",x2:"1",y2:"1"},[["0%","ent-reflect-white"],["18%","ent-reflect-clear"],["65%","ent-reflect-clear"],["100%","ent-reflect-blue"]]);
  stops("tube",{x1:"0",y1:"0",x2:"0",y2:"1"},[["0%","ent-tube-rim"],["18%","ent-tube-soft"],["52%","ent-tube-dim"],["87%","ent-tube-soft"],["100%","ent-tube-rim"]]);
  stops("base",{x1:"0",y1:"0",x2:"0",y2:"1"},[["0%","ent-dock-shine"],["38%","ent-dock-side"],["100%","ent-dock-dark"]]);
  const glow=advancedSVG("radialGradient",{id:"ent-dock-glow-"+kind},[
    advancedSVG("stop",{offset:"0%","stop-color":"#ffdc81","stop-opacity":".88"}),
    advancedSVG("stop",{offset:"18%","stop-color":"#ff842f","stop-opacity":".7"}),
    advancedSVG("stop",{offset:"55%","stop-color":"#ff7829","stop-opacity":".23"}),
    advancedSVG("stop",{offset:"100%","stop-color":"#ff7829","stop-opacity":"0"})]);
  defs.append(glow);return defs;
}
function roundedQuad(points,r=10){
  const near=(a,b)=>{const d=Math.hypot(b[0]-a[0],b[1]-a[1]),w=Math.min(.46,r/Math.max(1,d));return [a[0]+(b[0]-a[0])*w,a[1]+(b[1]-a[1])*w]};
  let d="M"+near(points[0],points[3]).join(" ");
  points.forEach((q,i)=>{const next=near(q,points[(i+1)%4]),prev=near(q,points[(i+3)%4]);if(i)d+=" L"+prev.join(" ");d+=" Q"+q.join(" ")+" "+next.join(" ");});
  return d+"Z";
}
function enterpriseGlassPane(svg,kind,points,tone="blue"){
  const face=roundedQuad(points,kind==="overview"?15:11);
  const g=advancedSVG("g",{class:"ent-bevel-panel ent-bevel-"+tone});
  g.append(advancedSVG("path",{class:"ent-pane-thickness",d:face,transform:"translate(3 5)"}));
  g.append(advancedSVG("path",{class:"ent-pane-outer",d:face,fill:"url(#ent-glass-"+kind+")",stroke:"url(#ent-rim-"+kind+")"}));
  g.append(advancedSVG("path",{class:"ent-pane-reflection",d:face,fill:"url(#ent-reflect-"+kind+")"}));
  // Interior bevel follows each perspective corner.
  const cx=points.reduce((s,p)=>s+p[0],0)/4,cy=points.reduce((s,p)=>s+p[1],0)/4;
  const inner=points.map(([x,y])=>[cx+(x-cx)*.975,cy+(y-cy)*.982]);
  g.append(advancedSVG("path",{class:"ent-pane-inset",d:roundedQuad(inner,8)}));
  const [a,b,c,d]=points;
  g.append(advancedSVG("path",{class:"ent-pane-leading-edge",d:"M"+(a[0]+3)+" "+(a[1]+85)+" V"+(a[1]+13)+" Q"+a.join(" ")+" "+(a[0]+15)+" "+(a[1]+2)+" L"+(a[0]+(b[0]-a[0])*.65)+" "+(a[1]+(b[1]-a[1])*.65)}));
  g.append(advancedSVG("path",{class:"ent-pane-trailing-edge",d:"M"+(d[0]+13)+" "+(d[1]-3)+" L"+(c[0]-12)+" "+(c[1]-3)+" Q"+c.join(" ")+" "+(c[0]-2)+" "+(c[1]-15)+" L"+(c[0]-2)+" "+(c[1]-59)}));
  svg.append(g);
}
const entRouteShape=[[157,341],[208,312,252,338,326,327],[410,306,442,268,491,281],[567,300,619,299,687,254],[739,212,793,244,879,256]];
function entRouteCurve(offset=0){
  return "M"+entRouteShape[0][0]+" "+(entRouteShape[0][1]+offset)+entRouteShape.slice(1).map(s=>"C"+s.map((v,i)=>i%2?v+offset:v).join(" ")).join(" ");
}
function entTubeEnvelope(){
  let d=entRouteCurve(-45),end=entRouteShape.at(-1);
  d+=" L"+end[4]+" "+(end[5]+45);
  for(let i=entRouteShape.length-1;i>=1;i--){
    const s=entRouteShape[i],prev=entRouteShape[i-1],px=prev.length===2?prev[0]:prev[4],py=prev.at(-1);
    d+=" C"+[s[2],s[3]+45,s[0],s[1]+45,px,py+45].join(" ");
  }return d+"Z";
}
function enterpriseRouteGlassVector(svg,kind){
  const floor=advancedSVG("g",{class:"ent-route-floor"});
  floor.append(advancedSVG("path",{class:"ent-floor-plane",d:"M220 258 H780 L1000 500 H0Z"}));
  const grid=advancedSVG("g",{class:"ent-route-grid-v2"});
  for(let i=0;i<15;i++){const x=75*i-25;grid.append(advancedSVG("path",{d:"M"+x+" 500 L"+(x*.55+225)+" 258"}));}
  for(const y of [260,274,292,315,344,379,424,477,500])grid.append(advancedSVG("path",{d:"M0 "+y+" H1000"}));
  floor.append(grid);svg.append(floor);
  for(const cx of [112,888]){
    const g=advancedSVG("g",{class:"ent-dock-unit"});
    g.append(advancedSVG("ellipse",{class:"ent-dock-ground-light",cx,cy:343,rx:103,ry:45,fill:"url(#ent-dock-glow-"+kind+")"}));
    g.append(advancedSVG("path",{class:"ent-dock-cylinder",d:"M"+(cx-54)+" 310 A54 18 0 0 1 "+(cx+54)+" 310 V337 A54 19 0 0 1 "+(cx-54)+" 337Z",fill:"url(#ent-base-"+kind+")"}));
    g.append(advancedSVG("ellipse",{class:"ent-dock-top",cx,cy:309,rx:54,ry:18}));
    g.append(advancedSVG("ellipse",{class:"ent-dock-lit-rim",cx,cy:309,rx:31,ry:10}));
    g.append(advancedSVG("ellipse",{class:"ent-dock-hot-center",cx,cy:309,rx:21,ry:6}));
    svg.append(g);
  }
  enterpriseGlassPane(svg,kind,[[250,108],[382,153],[382,365],[250,320]],"cyan");
  enterpriseGlassPane(svg,kind,[[430,90],[577,132],[577,378],[430,334]],"blue");
  enterpriseGlassPane(svg,kind,[[597,80],[746,121],[746,359],[597,318]],"violet");
  svg.append(advancedSVG("path",{class:"ent-route-envelope",d:entTubeEnvelope(),fill:"url(#ent-tube-"+kind+")"}));
  // Faint transparent cross sections help convey the cutaway volume.
  for(const [x,y,w] of [[255,284,12],[315,267,15],[382,258,17],[445,252,17],[510,261,17],[577,246,16],[640,225,17],[705,223,16],[746,235,14]]){
    svg.append(advancedSVG("ellipse",{class:"ent-envelope-section",cx:x,cy:y,rx:w,ry:44}));
  }
}
function enterpriseRouteGlass(svg,kind){
  const fallback=advancedSVG("g",{class:"ent-route-vector-fallback"});
  enterpriseRouteGlassVector(fallback,kind);svg.append(fallback);
  const art=advancedSVG("image",{class:"ent-cutaway-img",href:kind==="roster"?"/kerov-tunnel-cutaway-exact.webp":"/kerov-route-draft.webp",x:0,y:kind==="roster"?95:87,width:1000,height:kind==="roster"?315:375,preserveAspectRatio:"none"});
  art.addEventListener("error",()=>{svg.classList.add("ent-art-missing");});
  svg.append(art);
}
function entFabricSegments(i,offset=0){
  // Permute actual route associations, not the physical geographic topology.
  const left=[1,0,2,3],right=[0,2,3,1],y=j=>137+j*67+offset;
  const a=y(left.indexOf(i))+6,m=y(i),z=y(right.indexOf(i))+11;
  return [[216,a,287,a+1,312,m-8,405,m],[666,m,732,m-5,755,z+16,846,z]];
}
function entFabricPath(i,offset=0){
  return entFabricSegments(i,offset).map(([x,y,a,b,c,d,e,f])=>"M"+x+" "+y+" C"+a+" "+b+" "+c+" "+d+" "+e+" "+f).join(" ");
}
// A real moving chevron follows each cubic ribbon segment. These glyphs
// are schematic status lights; only live-route-stream encodes measured RX/TX.
function entFabricArrow(index,direction,segment){
  const [x,y,a,b,c,d,e,f]=entFabricSegments(index,direction==="tx"?-4:4)[segment];
  const curve=direction==="tx"?"M"+x+" "+y+" C"+a+" "+b+" "+c+" "+d+" "+e+" "+f:
    "M"+e+" "+f+" C"+c+" "+d+" "+a+" "+b+" "+x+" "+y;
  const group=advancedSVG("g",{class:"ent-moving-chevron "+direction,"aria-hidden":"true"});
  group.append(advancedSVG("path",{class:"ent-fiber-arrow",d:"M-7 -4.5 L0 0 L-7 4.5 M-1 -4.5 L6 0 L-1 4.5"}));
  group.append(advancedSVG("animateMotion",{path:curve,dur:(2.1+index*.17)+"s",begin:-(segment*.65+index*.35)+"s",repeatCount:"indefinite",rotate:"auto",calcMode:"paced"}));
  return group;
}
// Broad moving optical highlights are an active-service/draft indication,
// never fabricated packets, direction, throughput or network verification.
function entOpticalSweep(d,cls=""){
  const group=advancedSVG("g",{class:"ent-optical-sweep "+cls,"aria-hidden":"true"});
  for(const name of ["ent-optical-halo","ent-optical-ray","ent-optical-tip"])
    group.append(advancedSVG("path",{class:name,d,pathLength:"100"}));
  return group;
}
// Decorative projection of actual logical links onto the non-geographic stage.
// Anchor coordinates are purely schematic; they are never derived from IP geography.
function enterpriseFloorArc(index,selected,measured=true){
  const anchors=[[204,458,439,418],[439,418,754,461],[174,397,439,418],[439,418,857,400]];
  const [x,y,z,w]=anchors[index%anchors.length],mid=(x+z)/2,lift=Math.min(y,w)-(selected?83:57);
  const d="M"+x+" "+y+" Q"+mid+" "+lift+" "+z+" "+w;
  const g=advancedSVG("g",{class:"ent-floor-projection "+(selected?"warm":"cool"),"data-traffic":measured?"measured":"status"});
  g.append(advancedSVG("path",{class:"ent-floor-arc-halo",d}),advancedSVG("path",{class:"ent-floor-arc-edge",d}),advancedSVG("path",{class:"ent-floor-arc-light",d}),entOpticalSweep(d,"ent-floor-sweep"));
  for(const [cx,cy] of [[x,y],[z,w]]){
    g.append(advancedSVG("ellipse",{class:"ent-floor-node-bloom",cx,cy,rx:23,ry:8}),
      advancedSVG("ellipse",{class:"ent-floor-node-rim",cx,cy,rx:12,ry:4}),
      advancedSVG("ellipse",{class:"ent-floor-node-center",cx,cy,rx:3.2,ry:2.1}));
  }
  return g;
}
function entRosterExactCurve(offset=0){
  const y=v=>v+offset;
  return "M142 "+y(338)+" C202 "+y(319)+" 239 "+y(327)+" 286 "+y(310)+" C350 "+y(279)+" 378 "+y(269)+" 435 "+y(279)+" C499 "+y(288)+" 515 "+y(312)+" 580 "+y(285)+" C642 "+y(247)+" 670 "+y(237)+" 721 "+y(260)+" C769 "+y(283)+" 799 "+y(280)+" 848 "+y(292);
}
function entPaintRibbon(row,kind,index,selected){
  const path=offset=>kind==="overview"?entFabricPath(index,offset):kind==="roster"?entRosterExactCurve(offset):entRouteCurve(offset);
  const d=path(0),tone=nodeTone(row),directions=measuredDirections(row);
  const link=advancedSVG("g",{class:"live-topology-link "+tone+(selected?" ent-selected-route":""),"data-route-name":row.name,"data-route-signature":JSON.stringify([row.name,index,kind,tone,directions,selected])});
  for(const cls of ["route-glow","route-rail","route-inner","route-core"])link.append(advancedSVG("path",{class:cls+" "+tone,d}));
  // Thin outer filaments and transparent middle volume make the ribbon read as
  // a bundle of light fibers. They are static route schematic geometry.
  for(const offset of (kind==="overview"?[-8,-4,4,8]:[-17,-10,-4,4,10,17]))
    link.append(advancedSVG("path",{class:"ent-ribbon-filament "+(Math.abs(offset)>7?"outer":"inner"),d:path(offset)}));
  if(directions.length)for(const [i,offset] of (kind==="overview"?[-4,4]:[-14,-8,0,8,14]).entries())
    link.append(advancedSVG("path",{class:"ent-ribbon-sparks sparks-"+i,d:path(offset),pathLength:"100"}));
  if(tone==="active"){
    const lighting=advancedSVG("g",{class:"ent-status-lighting","data-light-mode":directions.length?"measured":"service"});
    if(kind==="overview"){
      // Each visible strand receives its own sweep rather than a dash jump
      // between disconnected subpaths. Arrows on an idle service are symbolic.
      for(const [segment,points] of entFabricSegments(index).entries()){
        const [x,y,a,b,c,d,e,f]=points;
        lighting.append(entOpticalSweep("M"+x+" "+y+" C"+a+" "+b+" "+c+" "+d+" "+e+" "+f,"ent-optical-"+segment));
        for(const direction of (directions.length?directions:["tx","rx"]))lighting.append(entFabricArrow(index,direction,segment));
      }
      link.append(enterpriseFloorArc(index,selected,!!directions.length));
    }else{
      lighting.append(entOpticalSweep(d,"ent-cutaway-sweep"));
      // A second narrow warm glint follows the actual artwork beside the main ray.
      lighting.append(entOpticalSweep(path(7),"ent-cutaway-sweep-secondary"));
      const docks=kind==="roster"?[[142,338],[848,292]]:[[157,341],[879,256]];
      for(const [cx,cy] of docks)lighting.append(advancedSVG("ellipse",{class:"ent-active-dock-light",cx,cy,rx:25,ry:8}));
    }
    link.append(lighting);
  }
  // Exactly one measured stream per direction; no stream for unknown/zero data.
  for(const direction of directions)link.append(routeStream(path(direction==="tx"?-3:3),direction,index));
  return link;
}
function topologyLinks(items,kind,prior=null){
  if(!document.createElementNS)return null;
  const selected=topology[kind].selected;
  const svg=advancedSVG("svg",{class:"topo-links ent-"+kind+"-links",viewBox:"0 0 1000 500",preserveAspectRatio:"none","aria-hidden":"true"});
  svg.dataset.linkSignature=JSON.stringify([kind,selected,items.map(row=>[row.name,nodeTone(row),measuredDirections(row)])]);
  if(kind!=="overview")svg.dataset.routeTone=items.length?nodeTone(items[0]):"other";
  // A lightweight placeholder is enough for refreshTopologyStage when the
  // existing SVG is connected. Keep its gradients, art, map and animation phase.
  if(prior?.dataset.linkSignature===svg.dataset.linkSignature)return svg;
  if(!prior)svg.append(enterpriseGlassGradient(kind));
  if(!prior&&kind==="overview"){
    enterpriseWorldFloor(svg);
    enterpriseGlassPane(svg,kind,[[52,24],[292,64],[292,365],[52,407]],"blue");
    enterpriseGlassPane(svg,kind,[[365,15],[690,46],[690,379],[365,367]],"blue");
    enterpriseGlassPane(svg,kind,[[772,59],[982,20],[982,407],[772,365]],"cyan");
  }else if(!prior)enterpriseRouteGlass(svg,kind);
  const links=advancedSVG("g",{class:"ent-route-groups"});
  items.forEach((row,i)=>links.append(entPaintRibbon(row,kind,i,row.name===selected)));
  svg.append(links);return svg;
}
// Keep the actual SVG connected across refreshes. Updating labels/art must not
// reset the animated route phase or constantly recreate an active SVG timeline.
// Only used for topology label/indicator subtrees with identical route keys.
// Those buttons capture only the stable route name, never changing credentials.
function patchTopologyLabel(old,next){
  if(old.nodeType!==next.nodeType||old.nodeName!==next.nodeName||old.childNodes.length!==next.childNodes.length){
    old.replaceWith(next);return;
  }
  if(old.nodeType===3){if(old.data!==next.data)old.data=next.data;return;}
  if(old.nodeType!==1)return;
  for(const attr of [...old.attributes])if(!next.hasAttribute(attr.name))old.removeAttribute(attr.name);
  for(const attr of [...next.attributes])if(old.getAttribute(attr.name)!==attr.value)old.setAttribute(attr.name,attr.value);
  const a=[...old.childNodes],b=[...next.childNodes];
  for(let i=0;i<a.length;i++)patchTopologyLabel(a[i],b[i]);
}
function refreshTopologyStage(host,next){
  const current=host.querySelector(":scope > .topo-stage");
  if(!current){host.prepend(next);syncRouteTimelines();return;}
  const oldSvg=current.querySelector(":scope > .topo-links");
  const newSvg=next.querySelector(":scope > .topo-links");
  if(!oldSvg||!newSvg){current.replaceWith(next);syncRouteTimelines();return;}
  const children=[...next.children];
  const unchanged=oldSvg.dataset.linkSignature===newSvg.dataset.linkSignature;
  if(!unchanged){
    const oldLinks=oldSvg.querySelector(".ent-route-groups")||oldSvg,newLinks=newSvg.querySelector(".ent-route-groups")||newSvg;
    const paths=[...newLinks.children];
    for(const [i,group] of paths.entries()){
      const old=oldLinks.children[i];
      if(!old)oldLinks.append(group);
      else if(old.dataset.routeSignature!==group.dataset.routeSignature)old.replaceWith(group);
    }
    while(oldLinks.children.length>paths.length)oldLinks.lastElementChild.remove();
    oldSvg.dataset.linkSignature=newSvg.dataset.linkSignature;if(newSvg.dataset.routeTone)oldSvg.dataset.routeTone=newSvg.dataset.routeTone;
  }
  const existing=[...current.children].filter(node=>node!==oldSvg),incoming=children.filter(node=>node!==newSvg);
  if(unchanged&&existing.length===incoming.length){
    for(let i=0;i<existing.length;i++)patchTopologyLabel(existing[i],incoming[i]);
    return;
  }
  for(const node of existing)node.remove();
  for(const node of children){
    if(node===newSvg)continue;
    if(children.indexOf(node)<children.indexOf(newSvg))current.prepend(node);
    else current.append(node);
  }
}
function drawEnterpriseDualSpark(canvas,samples){
  const pts=samples.filter(p=>Number.isFinite(p.sample)&&[p.rx,p.tx].some(Number.isFinite));
  canvas.width=280;canvas.height=86;const ctx=canvas.getContext("2d");
  if(pts.length<2)return;
  const max=Math.max(1,...pts.flatMap(p=>[p.rx,p.tx]).filter(Number.isFinite)),span=Math.max(1,pts.at(-1).sample-pts[0].sample);
  ctx.strokeStyle=shade("--chart-grid");ctx.lineWidth=1;
  for(let i=1;i<4;i++){const y=4+i*21;ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(280,y);ctx.stroke();}
  for(const key of ["rx","tx"]){
    const color=shade(key==="rx"?"--chart-rx":"--chart-tx");let group=[];
    function drawGroup(){if(group.length<2)return;
      ctx.beginPath();group.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.lineWidth=2.2;ctx.strokeStyle=color;ctx.shadowColor=color;ctx.shadowBlur=5;ctx.stroke();ctx.shadowBlur=0;
      ctx.lineTo(group.at(-1)[0],85);ctx.lineTo(group[0][0],85);ctx.closePath();
      const grad=ctx.createLinearGradient(0,0,0,86);grad.addColorStop(0,color+"60");grad.addColorStop(1,color+"00");ctx.fillStyle=grad;ctx.fill();
    }
    let previous=null;
    for(const p of pts){if(!Number.isFinite(p[key])||(previous!==null&&p.sample-previous>30)){drawGroup();group=[];if(!Number.isFinite(p[key])){previous=null;continue;}}
      group.push([2+276*(p.sample-pts[0].sample)/span,82-74*p[key]/max]);previous=p.sample;
    }drawGroup();
  }
}
function enterpriseProbePlot(row){
  const samples=enterpriseProbeHistory.get(row.name)||[];
  const label=state.lang==="fa"?"برای نمودار تأخیر، حداقل دو پینگ واقعی بگیرید.":"Run at least two real probes to chart latency.";
  const svg=advancedSVG("svg",{class:"ent-latency-plot",viewBox:"0 0 280 42",preserveAspectRatio:"none",role:"img","aria-label":samples.length>=2?t("referenceLatency"):label});
  const grid=advancedSVG("g",{class:"ent-latency-grid"});for(const y of [6,21,36])grid.append(advancedSVG("path",{d:"M1 "+y+" H279"}));svg.append(grid);
  if(samples.length>=2&&row.status==="active"){
    const lo=Math.min(...samples.map(x=>x.latency)),hi=Math.max(...samples.map(x=>x.latency)),first=samples[0].sample,last=samples.at(-1).sample;
    const points=samples.map((p,i)=>[2+(last===first?i/(samples.length-1):(p.sample-first)/(last-first))*276,36-(p.latency-lo)/Math.max(1,hi-lo)*30]);
    const d=points.map(([x,y],i)=>(i?"L":"M")+x+" "+y).join(" ");
    svg.append(advancedSVG("path",{class:"ent-latency-fill",d:d+" L"+points.at(-1)[0]+" 42 L"+points[0][0]+" 42 Z"}));
    svg.append(advancedSVG("path",{class:"ent-latency-line",d}));
  }
  return make("div",{className:"ent-latency-history"},svg,samples.length<2?make("small",{},label):null);
}
function enterpriseOverviewInspector(row,detail,rx,tx,ping){
  const active=state.snapshot.tunnels.filter(r=>r.status==="active"),rates=active.map(flowRate),sum=rates.every(Number.isFinite)?rates.reduce((a,b)=>a+b,0):null;
  const share=row.status==="active"&&Number.isFinite(sum)&&sum>0&&Number.isFinite(flowRate(row))?displayNumber(flowRate(row)/sum*100,1)+"%":"—";
  const chart=make("canvas",{className:"ent-overview-route-chart","aria-hidden":"true"});
  drawEnterpriseDualSpark(chart,state.tunnelSeries.get(row.name)||[]);
  const metrics=make("div",{className:"ent-overview-inspector-pair"},
    make("div",{},make("small",{},t("referenceThroughput")),make("strong",{},ltr(headlineRate(flowRate(row))))),
    make("div",{},make("small",{},t("referenceLatency")+" (RTT)"),make("strong",{},ltr(pingLabel(row)))));
  return make("div",{className:"ent-inspector-body"},metrics,
    make("section",{className:"ent-overview-route-traffic"},make("header",{},make("strong",{},t("referenceThroughput")),make("span",{className:"ent-mini-legend"},make("i",{className:"tx"}),"TX",make("i",{className:"rx"}),"RX")),chart,
      make("div",{className:"ent-mini-values"},make("span",{},ltr("↑ "+tx)),make("span",{},ltr("↓ "+rx)))),
    make("div",{className:"ent-inspector-ping"},make("small",{},glyph("watchdog"),t("lastProbe")),make("strong",{},ltr(pingLabel(row)))),enterpriseProbePlot(row),
    detail([[t("endpoint"),row.endpoint],[t("direction"),t(row.direction)],[t("transport"),row.transport],[t("routeInterface"),row.device],[state.lang==="fa"?"سهم ترافیک":"Load share",share],[t("referenceTunnel"),serviceStatus(row.status)],[t("uptime"),Number.isFinite(row.uptime)?uptime(row.uptime):"—"],[t("loss"),Number.isFinite(ping?.loss)?displayNumber(ping.loss)+"%":"—"]]));
}
function topologyPanel(row,kind){
  if(!row)return make("div",{className:"topo-inspector-empty"},message(t("noTunnels")));
  const m=topology[kind],tab=m.tab||"details";
  const detail=(pairs)=>make("dl",{className:"topo-inspector-list"},pairs.map(([label,value])=>make("div",{},make("dt",{},label),make("dd",{},value?.nodeType?value:ltr(value)))));
  const rx=headlineRate(row.throughput?.[0]),tx=headlineRate(row.throughput?.[1]);
  const currentPing=row.status==="active"&&row.peer?state.tunnelPings.get(row.name):null;
  const rates=make("div",{className:"roster-rates ent-inspector-rates"},
    kind==="roster"?make("div",{className:"ent-rtt-stat"},make("small",{},glyph("watchdog"),"RTT"),make("strong",{},ltr(pingLabel(row)))):null,
    ...["rx","tx"].map(key=>{const c=make("canvas",{className:"roster-rate-chart","aria-hidden":"true"});drawMetricSpark(c,key,state.tunnelSeries.get(row.name)||[],key==="rx"?(kind==="roster"?"--fleet-active":"--chart-rx"):"--chart-tx");return make("div",{},make("small",{},glyph(key==="rx"?"download":"upload"),t(key)),make("strong",{},key==="rx"?rx:tx),c);}));
  const details=kind==="overview"?enterpriseOverviewInspector(row,detail,rx,tx,currentPing):
    make("div",{},rates,
      make("div",{className:"ent-roster-detail-cols"},
        make("section",{},make("h4",{},t("entTunnelDetails")),detail([[t("name"),row.name],[t("engine"),enterpriseEngineName(row.engine)],[t("status"),serviceStatus(row.status)],[t("uptime"),Number.isFinite(row.uptime)?uptime(row.uptime):"—"],[t("entLastChange"),entLastChange(row.name)],[t("transport"),row.transport]])),
        make("section",{},make("h4",{},t("entEndpointsPorts")),detail([[t("entLocal"),state.snapshot.metrics.host],[t("entLocalPort"),actualListenPort(row)],[t("entEndpoint"),row.endpoint],[t("localEndpoint"),row.peer],[t("routeInterface"),row.device],[t("direction"),t(row.direction)]]))));
  const content=kind==="roster"&&tab==="route"?detail([[t("direction"),t(row.direction)],[t("localEndpoint"),row.peer],[t("endpoint"),row.endpoint],[t("routeInterface"),row.device]]):
    kind==="roster"&&tab==="traffic"?detail([[t("rx"),rx],[t("tx"),tx],[t("trafficToday"),volume(sumTraffic(row.traffic?.today))],[t("trafficMonth"),volume(sumTraffic(row.traffic?.thisMonth))]]):details;
  return make("div",{className:"topo-inspector-card","data-service-key":serviceControlKey(row)},
    make("header",{},make("span",{className:"ent-inspector-icon"},glyph(engineIcon(row.engine))),make("div",{},make("h3",{},ltr(row.name),kind==="overview"?(row.status==="active"?tag(t("active"),"good"):serviceStatus(row.status)):make("i",{className:"topo-dot "+nodeTone(row)})),make("small",{},joined(" · ",enterpriseEngineName(row.engine),row.transport),kind==="overview"?make("span",{className:"ent-selected-caption"},state.lang==="fa"?" · انتخاب شده":" · Selected"):null)),
      kind==="overview"?button(glyph("close"),{"aria-label":t("close"),onclick:()=>{m.closed=true;renderTrafficFlow(state.snapshot.tunnels,true);}}):serviceStatus(row.status)),
    kind==="roster"?make("div",{className:"roster-inspector-tabs"},...(row.engine==="manual-ip"?["details","traffic","route"]:["details","traffic","route","config","logs"]).map(k=>button(t(k==="traffic"?"rosterTraffic":k==="route"?"rosterRoute":k==="details"?"overview":k),{"aria-pressed":String(tab===k),onclick:()=>{if(k==="logs"||k==="config"){openTunnel(row.name);if(state.tunnel?.name===row.name)switchTunnelTab(k);}else{m.tab=k;renderRosterTopology(true);}}}))):null,
    content,
    state.viewer?null:make("div",{className:"topo-inspector-actions"},
      row.engine==="manual-ip"?null:kind==="roster"?
        [button([glyph("runningTunnel"),t("start")],{disabled:row.status==="active"?"":null,onclick:e=>changeCardService(row,"start",e.currentTarget)}),
        button([glyph("stoppedTunnel"),t("stop")],{disabled:row.status!=="active"?"":null,onclick:e=>changeCardService(row,"stop",e.currentTarget)},"danger"),
        button([glyph("edit"),t("edit")],{onclick:()=>{openTunnel(row.name);if(state.tunnel?.name===row.name)switchTunnelTab("edit");}}),button([glyph("restart"),t("restart")],{disabled:row.status!=="active"?"":null,onclick:e=>changeCardService(row,"restart",e.currentTarget)})]:
        [button(glyph(row.status==="active"?"stoppedTunnel":"runningTunnel"),{"aria-label":t(row.status==="active"?"stop":"start"),onclick:e=>changeCardService(row,row.status==="active"?"stop":"start",e.currentTarget)}),
        button(glyph("restart"),{"aria-label":t("restart"),disabled:row.status!=="active"?"":null,onclick:e=>changeCardService(row,"restart",e.currentTarget)})],
      button([glyph("tunnels"),t(kind==="overview"?"entManageTunnel":"entOpenDetails")],{"aria-label":t("inspect")+" "+row.name,onclick:()=>openTunnel(row.name)},kind==="overview"?"primary":"ghost"),kind==="overview"&&managedSpeedCompatible(row)?button([glyph("speed"),t("entTestRoute")],{onclick:()=>startTunnelSpeed(row.name)}):null));
}
function selectTopology(name,kind){
  const m=topology[kind];m.selected=name;m.closed=false;m.tab="details";
  if(kind==="overview")renderTrafficFlow(state.snapshot.tunnels,true);else renderRosterTopology(true);
}
function entEndpointHost(value){return typeof value==="string"?value.replace(/^\[([^\]]+)\]:\d+$/, "$1").replace(/^(\d+\.\d+\.\d+\.\d+):\d+$/, "$1"):value;}
function entEndpointPort(value){const match=typeof value==="string"&&value.match(/(?:^\[[^\]]+\]|^[^:]+):(\d+)$/);const p=match?Number(match[1]):0;return Number.isInteger(p)&&p>=1&&p<=65535?String(p):"—";}
function topologyScene(items,kind,prior=null){
  const m=topology[kind],metrics=state.snapshot.metrics,selected=items.find(r=>r.name===m.selected);
  if(kind==="roster"){
    return make("div",{className:"topo-stage topo-roster-stage ent-route-stage"},
      topologyLinks(selected?[selected]:[],kind,prior),
      selected?make("div",{className:"ent-route-labels","data-status":nodeTone(selected),title:t("entRouteLightHint")},
        make("header",{className:"ent-route-header"},glyph(engineIcon(selected.engine)),make("div",{},make("strong",{},ltr(selected.name),serviceStatus(selected.status)),make("small",{},t("engine")+": "+enterpriseEngineName(selected.engine)+"  |  "+t("uptime")+": "+(Number.isFinite(selected.uptime)?uptime(selected.uptime):"—"))),button("⋯",{className:"button ghost ent-inspect-more","aria-label":t("entOpenDetails"),onclick:()=>openTunnel(selected.name)})),
        make("div",{className:"ent-route-endpoint ent-route-local"},make("strong",{},t("entLocal")),make("small",{},ltr(metrics.host)),make("small",{},t("entLocalPort")+" ",ltr(actualListenPort(selected)))),
        make("div",{className:"ent-route-endpoint ent-route-remote"},make("strong",{},t("entEndpoint")),make("small",{},ltr(entEndpointHost(selected.endpoint))),make("small",{},(state.lang==="fa"?"پورت ":"Port "),ltr(entEndpointPort(selected.endpoint)))),
        make("div",{className:"ent-route-caption ent-route-caption-local"},make("i",{"aria-hidden":"true"}),make("strong",{},t("entLocal")),make("small",{},ltr(metrics.host),":",ltr(actualListenPort(selected)))),
        make("div",{className:"ent-route-transport"},make("i",{"aria-hidden":"true"}),make("strong",{},t("entLinkLayer")),make("small",{},ltr(selected.transport))),
        make("div",{className:"ent-route-caption ent-route-caption-remote"},make("i",{"aria-hidden":"true"}),make("strong",{},t("entEndpoint")),make("small",{},ltr(selected.endpoint))),
        make("div",{className:"ent-route-footer"},make("small",{},t("entMeasured")),make("span",{},ltr("↓ "+headlineRate(selected.throughput?.[0])+" · ↑ "+headlineRate(selected.throughput?.[1]))))):message(t("noTunnels")));
  }
  const slots=[0,1,2,3].map(i=>items[i]);
  const placeholder=()=>make("span",{className:"ent-fabric-placeholder","aria-hidden":"true"});
  const node=(row,i)=>button([glyph(engineIcon(row.engine)),make("span",{className:"topo-node-label"},make("strong",{},make("span",{className:"ent-engine-desktop"},ltr(row.name)),make("span",{className:"ent-engine-mobile","aria-hidden":"true"},ltr(enterpriseEngineName(row.engine)))),make("small",{className:"ent-node-state"},serviceStatus(row.status)),make("small",{className:"topo-node-rate"},ltr(headlineRate(flowRate(row)))),make("small",{className:"ent-node-rtt"},ltr(pingLabel(row)))),make("i",{className:"topo-dot "+nodeTone(row),"aria-hidden":"true"})],
    {className:"button topo-node node-"+i+" "+nodeTone(row)+(selected?.name===row.name?" selected":""),title:shown(row.name),"aria-label":shown(row.name),"aria-pressed":String(selected?.name===row.name&&!m.closed),"data-topo-node":row.name,onclick:()=>selectTopology(row.name,kind)});
  const column=(type,label,children)=>make("div",{className:"ent-fabric-column ent-fabric-"+type},make("h3",{},t(label)),...children);
  return make("div",{className:"topo-stage ent-fabric-stage"},
    topologyLinks(items,kind,prior),
    make("div",{className:"ent-fabric-columns"},
      column("local","entLocal",[slots[1],slots[0],slots[2],slots[3]].map(row=>row?make("div",{className:"ent-fabric-endpoint",title:shown(metrics.host)+" · "+shown(row.device||row.direction)},glyph("cores"),make("span",{},make("strong",{},ltr(row.device||row.direction)),make("small",{},ltr(headlineRate(row.throughput?.[1])))),make("i",{className:"topo-dot "+nodeTone(row),"aria-hidden":"true"})):placeholder())),
      column("engine","entEngines",slots.map((row,i)=>row?node(row,i):placeholder())),
      column("remote","entEndpoints",[slots[0],slots[2],slots[3],slots[1]].map(row=>row?make("div",{className:"ent-fabric-endpoint",title:shown(row.endpoint)+" · "+shown(row.peer)},glyph("tunnels"),make("span",{},make("strong",{},ltr(entEndpointHost(row.endpoint))),make("small",{},ltr(headlineRate(row.throughput?.[0])))),make("i",{className:"topo-dot "+nodeTone(row)})):placeholder()))),
    items.length?make("small",{className:"ent-map-schematic-label",title:t("entRouteLightHint")},state.lang==="fa"?"نور مسیر: وضعیت سرویس · اعداد: ترافیک واقعی":"Route lights: service state · rates: measured"):make("p",{className:"topo-empty"},t("noTunnels")));
}
function renderTrafficFlow(rows,force=false) {
  const root=$("traffic-flow");if(!root||state.page!=="overview")return;
  const m=topology.overview;
  const pageSize=4;
  m.offset=Math.min(m.offset,Math.max(0,Math.floor((rows.length-1)/pageSize)*pageSize));
  const items=rows.slice(m.offset,m.offset+pageSize);
  if(!items.some(r=>r.name===m.selected))m.selected=items[0]?.name||null;
  setText("flow-count",num(rows.filter(r=>r.status==="active").length)+" / "+num(rows.length));
  $("topology-prev").disabled=m.offset===0;$("topology-next").disabled=m.offset+pageSize>=rows.length;
  const focus=document.activeElement,focusName=focus?.dataset?.topoNode;
  let layout=root.querySelector(":scope > .topo-layout");
  if(!layout){layout=make("div",{className:"topo-layout"});root.replaceChildren(layout);}
  layout.classList.toggle("inspector-closed",m.closed);
  const oldInspector=layout.querySelector(":scope > .topo-inspector");
  const selected=items.find(r=>r.name===m.selected);
  const keepInspector=!force&&!m.closed&&selected&&oldInspector?.contains(focus)&&oldInspector.querySelector(".topo-inspector-card")?.dataset.serviceKey===serviceControlKey(selected);
  refreshTopologyStage(layout,topologyScene(items,"overview",layout.querySelector(":scope > .topo-stage > .topo-links")));
  if(!keepInspector){
    oldInspector?.remove();layout.querySelector(".ent-quick-inspector")?.remove();
    if(!m.closed&&items.length)layout.append(make("aside",{className:"topo-inspector"},topologyPanel(selected,"overview")));
    else if(selected)layout.append(button([glyph(engineIcon(selected.engine)),make("span",{},make("strong",{},ltr(selected.name)),make("small",{},ltr(enterpriseEngineName(selected.engine)))),serviceStatus(selected.status),glyph("down")],{className:"button ent-quick-inspector",onclick:()=>selectTopology(selected.name,"overview")}));

  }
  if(focusName)Array.from(root.querySelectorAll("[data-topo-node]")).find(n=>n.dataset.topoNode===focusName)?.focus({preventScroll:true});
}
function renderRosterTopology(force=false){
  if(state.page!=="tunnels")return;
  const root=$("tunnel-map"),inspector=$("roster-inspector"),m=topology.roster;
  const source=topology.roster.rows??state.snapshot.tunnels;
  const selectedIndex=source.findIndex(r=>r.name===m.selected);
  const offset=selectedIndex<0?0:Math.floor(selectedIndex/4)*4;
  const items=source.slice(offset,offset+4);
  if(!items.some(r=>r.name===m.selected))m.selected=items[0]?.name||null;
  const focus=document.activeElement,focusName=focus?.dataset?.topoNode;
  refreshTopologyStage(root,topologyScene(items,"roster",root.querySelector(":scope > .topo-stage > .topo-links")));
  const selected=items.find(r=>r.name===m.selected);
  if(force||!inspector.contains(focus)||!selected||inspector.querySelector(".topo-inspector-card")?.dataset.serviceKey!==serviceControlKey(selected))inspector.replaceChildren(topologyPanel(selected,"roster"));
  for(const card of $("tunnels-table").querySelectorAll("[data-tunnel-card],[data-roster-row]"))card.dataset.topoSelected=String((card.dataset.tunnelCard||card.dataset.rosterRow)===m.selected);
  if(focusName)Array.from(root.querySelectorAll("[data-topo-node]")).find(n=>n.dataset.topoNode===focusName)?.focus({preventScroll:true});
}
$("topology-prev").addEventListener("click",()=>{topology.overview.offset=Math.max(0,topology.overview.offset-4);renderTrafficFlow(state.snapshot.tunnels,true);});
$("topology-next").addEventListener("click",()=>{topology.overview.offset+=4;renderTrafficFlow(state.snapshot.tunnels,true);});
$("topology-command").addEventListener("submit",event=>{event.preventDefault();openJumpSearch();$("jump-query").value=$("topology-query").value;$("topology-query").value="";renderJumpResults();$("jump-query").focus();});
function engineIcon(engine){
  return ({backhaul:"tunnels",rakhsh:"horse",overal:"layers",ctunnel:"ring"})[engine]||"layers";
}
function drawMetricSpark(canvas,key,samples=state.samples,token=key==="ram"?"--chart-tx":"--chart-rx"){
  const pts=samples.filter(p=>Number.isFinite(p[key])&&Number.isFinite(p.sample));
  const width=160,height=48;canvas.width=width;canvas.height=height;
  if(pts.length<2)return;
  const ctx=canvas.getContext("2d"),color=shade(token),span=Math.max(1,pts.at(-1).sample-pts[0].sample),max=(key==="rx"||key==="tx")?Math.max(1,...pts.map(p=>p[key])):100;
  ctx.beginPath();pts.forEach((p,i)=>{const x=2+(width-4)*(p.sample-pts[0].sample)/span,y=height-4-Math.min(1,p[key]/max)*(height-8);i?ctx.lineTo(x,y):ctx.moveTo(x,y);});
  ctx.lineWidth=2.6;ctx.strokeStyle=color;ctx.stroke();ctx.lineTo(width-2,height);ctx.lineTo(2,height);ctx.closePath();
  const fill=ctx.createLinearGradient(0,0,0,height);fill.addColorStop(0,color+"60");fill.addColorStop(1,color+"00");ctx.fillStyle=fill;ctx.fill();
}

function flowRate(row) {
  return sumTraffic(row.throughput);
}

function openTunnel(name, toggle = false, deleteIntent = false) {
  if(state.viewer)return;
  if (toggle && state.tunnel?.name === name) {navigate("tunnels");return;}
  const row=state.snapshot.tunnels.find(r=>r.name===name);
  if(!row)return;
  const tab=!deleteIntent&&mobileTopology()&&row.engine!=="manual-ip"?"config":"health";
  state.tunnel = {name, tab, views:{}, filter:"", follow:false, confirm:deleteIntent, errors:""};
  navigate("tunnelDetail");
  if(tab==="config")tunnelRequest("config");
  $("tunnelDetail").scrollIntoView({block:"start",behavior:"auto"});
  if(deleteIntent)revealTunnelDeletion();
}
// A navigation shortcut only: the existing typed-name safeguard and server
// authorization still gate permanent removal. No delete request occurs here.
function revealTunnelDeletion(){
  const view=state.tunnel;
  if(state.viewer||!view||view.busy)return;
  view.confirm=true;
  if(view.tab!=="health")switchTunnelTab("health");
  else renderTunnelDetails();
  const card=$("tunnel-delete-card"),input=$("tunnel-delete-confirm");
  if(card&&input){
    card.scrollIntoView({block:"center",behavior:"auto"});
    input.focus({preventScroll:true});
  }
}

function refreshDetailFlow(svg,tunnel){
  if(!svg)return;
  const tone=nodeTone(tunnel),directions=measuredDirections(tunnel),key=JSON.stringify([tone,directions]);
  if(svg.dataset.flowKey===key)return;
  svg.dataset.flowKey=key;svg.dataset.routeTone=tone;
  svg.querySelector(".ent-route-groups")?.replaceChildren(entPaintRibbon(tunnel,"detail",0,true));
}
function routeDetailLinks(tunnel){
  const svg=advancedSVG("svg",{class:"detail-route-links ent-detail-links",viewBox:"0 0 1000 500",preserveAspectRatio:"none","aria-hidden":"true"});
  svg.append(enterpriseGlassGradient("detail"));enterpriseRouteGlass(svg,"detail");
  svg.append(advancedSVG("g",{class:"ent-route-groups"}));refreshDetailFlow(svg,tunnel);return svg;
}
function renderTunnelModal() {
  const view = state.tunnel;
  const tunnel = state.snapshot.tunnels.find(item => item.name === view?.name);
  if (!tunnel) { navigate("tunnels"); return; }
  const tabs = tunnel.engine === "manual-ip" ? ["health"] : ["health","logs","config","link"];
  if (tunnel.engine !== "manual-ip") tabs.splice(1,0,"edit");
  if (["ctunnel","backhaul","brokennode","dagger","paqet","rakhsh","overal"].includes(tunnel.engine) &&
      (tunnel.engine !== "overal" || tunnel.role === "iran")) tabs.splice(2,0,"ports");
  if (tunnel.engine === "overal") {
    tabs.splice(2,0,"overal-studio");
    if (tunnel.role === "iran") tabs.splice(4,0,"overal-usage");
  }
  if(mobileTopology()&&tunnel.engine!=="manual-ip"){for(const k of ["health","logs","config"]){tabs.splice(tabs.indexOf(k),1);}tabs.unshift("config","logs","health");}
  const root = $("tunnel-detail");
  root.replaceChildren(make("article",{className:"card tunnel-expanded"},
    make("header",{className:"tunnel-expanded-head"},make("h2",{},make("i",{className:"topo-dot "+nodeTone(tunnel)}),ltr(tunnel.name)),
      make("p",{className:"muted"},ltr(joined(" / ",tunnel.engine,tunnel.transport,t(tunnel.direction),t(tunnel.role)))),make("div",{className:"inline-actions",id:"tunnel-hero-status"}),
      make("details",{className:"mobile-detail-menu"},make("summary",{"aria-label":t("options")},"⋯"),make("div",{},managedSpeedCompatible(tunnel)?button(t("speed"),{onclick:()=>startTunnelSpeed(tunnel.name)}):null,tunnel.peer&&tunnel.engine!=="manual-ip"?button(t("runPing"),{onclick:()=>tunnelRequest("ping")}):null,tunnel.engine!=="manual-ip"?button(t("restart"),{onclick:()=>tunnelRequest("restart")}):null,tunnel.engine!=="manual-ip"?button(t("edit"),{onclick:()=>switchTunnelTab("edit")}):null,
        button(t("delete"),{id:"tunnel-menu-delete",onclick:()=>revealTunnelDeletion()},"danger"))),
      button(glyph("close"),{className:"button ghost icon-button","aria-label":t("close"),onclick:() => navigate("tunnels")})),
    make("div",{className:"tunnel-route-scene ent-detail-stage",title:t("entRouteLightHint")},
      make("div",{className:"route-site"},make("strong",{},t("entLocal")),ltr(state.snapshot.metrics.host),make("small",{},t("entLocalPort")+" ",ltr(actualListenPort(tunnel)))),
      make("div",{className:"route-connection "+nodeTone(tunnel)},make("span",{id:"route-status"},serviceStatus(tunnel.status),make("small",{},pingLabel(tunnel))),routeDetailLinks(tunnel)),
      make("div",{className:"route-site route-remote"},make("strong",{},t("entEndpoint")),ltr(tunnel.endpoint))),
    make("div",{className:"tunnel-expanded-tools"},
      managedSpeedCompatible(tunnel) ? button([glyph("speed"),t("speed")],{onclick:() => startTunnelSpeed(tunnel.name)}) : null,
      tunnel.peer && tunnel.engine !== "manual-ip" ? button([glyph("watchdog"),t("runPing")],{onclick:() => tunnelRequest("ping")}) : null,
      tunnel.engine !== "manual-ip" ? button([glyph("restart"),t("restart")],{onclick:() => tunnelRequest("restart")}) : null,
      tunnel.engine !== "manual-ip" ? button("",{id:"tunnel-toggle-service",onclick:() => {
        const current = state.snapshot.tunnels.find(item => item.name === view.name);
        if (!current) return;
        const active = current.status === "active";
        if (!active || window.confirm(t("confirmStop"))) tunnelRequest(active ? "stop" : "start");
      }}) : null,
      tunnel.engine!=="manual-ip"?button([glyph("stoppedTunnel"),t("stop")],{id:"tunnel-mobile-stop",className:"button danger mobile-detail-action",onclick:()=>{if(window.confirm(t("confirmStop")))tunnelRequest("stop");}}):null,
      tunnel.engine!=="manual-ip"?button([glyph("runningTunnel"),t("start")],{id:"tunnel-mobile-start",className:"button ghost mobile-detail-action",onclick:()=>tunnelRequest("start")}):null,
      button(t("delete"),{id:"tunnel-mobile-delete",className:"button danger mobile-detail-action",onclick:()=>revealTunnelDeletion()},"danger")),
    make("div",{className:"detail-throughput-grid"},
      ...[["rx","tunnel-chart"],["tx","tunnel-upload-chart"]].map(([key,id])=>make("section",{className:"card detail-throughput"},
        make("header",{},make("h3",{},glyph(key==="rx"?"download":"upload"),t(key)),make("strong",{id:"detail-"+key,dir:"ltr"},"—")),
        make("canvas",{id,role:"img","aria-label":t(key)}))),
      make("p",{id:"detail-traffic-source",className:"muted"})),
    make("div",{className:"detail-tabs",role:"group","aria-label":t("tunnelDetail")},tabs.map(id => button(t(id),{
      "aria-pressed":String(view.tab === id), onclick:() => switchTunnelTab(id)
    }))),
    make("div",{id:"detail-contents",className:"form-main"})));
  refreshTunnelHeader();
  renderTunnelDetails();
}

function refreshTunnelHeader() {
  const tunnel = state.snapshot.tunnels.find(item => item.name === state.tunnel?.name);
  if (!tunnel) return;
  $("tunnel-hero-status")?.replaceChildren(serviceStatus(tunnel.status),tag(t(tunnel.direction)),tag(t(tunnel.role)));
  const heroDot=$("tunnel-detail").querySelector(".tunnel-expanded-head .topo-dot");
  if(heroDot)heroDot.className="topo-dot "+nodeTone(tunnel);
  const start=$("tunnel-mobile-start"),stop=$("tunnel-mobile-stop");if(start)start.disabled=tunnel.status==="active"||!!state.tunnel?.busy;if(stop)stop.disabled=tunnel.status!=="active"||!!state.tunnel?.busy;
  for(const id of ["tunnel-mobile-delete","tunnel-menu-delete"]){const control=$(id);if(control)control.disabled=!!state.tunnel?.busy;}
  const toggle = $("tunnel-toggle-service");
  if (toggle) {
    const running = tunnel.status === "active";
    toggle.textContent = t(running ? "stop" : "start");
    toggle.classList.toggle("ghost",running);
    toggle.classList.toggle("primary",!running);
  }
  setTextIfPresent("detail-rx",metricRate(tunnel.throughput?.[0]));
  setTextIfPresent("detail-tx",metricRate(tunnel.throughput?.[1]));
  setTextIfPresent("detail-traffic-source",tunnel.trafficSource
    ? t({interface:"trafficInterface",tcp:"trafficCarrier",service:"trafficService"}[tunnel.trafficSource]) : t("trafficNoData"));
  for (const key of ["today","thisMonth","total"]) {
    const pair = tunnel.traffic?.[key];
    setTextIfPresent("traffic-" + key,volume(sumTraffic(pair)));
    setTextIfPresent("traffic-split-" + key,pair ? "↓ " + volume(pair[0]) + "  ·  ↑ " + volume(pair[1]) : "—");
  }
  setTextIfPresent("detail-ping",pingLabel(tunnel));
  setTextIfPresent("detail-device",tunnel.device || "—");
  if ($("tunnel-chart")) drawChart($("tunnel-chart"), state.tunnelSeries.get(tunnel.name) || [],120,["rx"]);
  if ($("tunnel-upload-chart")) drawChart($("tunnel-upload-chart"), state.tunnelSeries.get(tunnel.name) || [],120,["tx"]);
  $("route-status")?.replaceChildren(serviceStatus(tunnel.status),make("small",{},pingLabel(tunnel)));
  const connection=$("tunnel-detail").querySelector(".route-connection");
  if(connection){connection.className="route-connection "+nodeTone(tunnel);refreshDetailFlow(connection.querySelector(".detail-route-links"),tunnel);}
  $("tunnel-detail").querySelector(".tunnel-expanded-head .topo-dot")?.setAttribute("class","topo-dot "+nodeTone(tunnel));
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
function editableTunnelFields(record, editor, view) {
  const labels = {transport:"transport",iran_ip:"endpointIr",foreign_ip:"endpointForeign",tunnel_port:"editCarrierPort",
    ct_port:"editCarrierPort",carrier_port:"editCarrierPort",wg_port:"editWireGuardPort",socks_port:"editSocksPort",
    api_port:"editApiPort",mtu:"editMTU",ct_mtu:"editMTU",token:"editSecret",psk:"editSecret",key:"editSecret",
    overal_domain:"overalDomain",overal_shared:"overalShared",overal_acme:"overalACME",
    overal_acme_email:"overalEmail",overal_mode:"overalProfile",overal_mux:"overalMux",overal_failover:"overalFailover",
    overal_ip_lock:"overalIPLock",overal_icmp_global_lock:"overalICMPLock",overal_decoy:"overalDecoy",
    overal_shield:"overalShieldMode",overal_shield_sni:"overalShieldHost",overal_shield_ttl:"overalShieldTTL",
    overal_shield_badsum:"overalShieldChecksum",overal_cipher:"overalRawCipher",overal_auth:"overalRawAuth"};
  let cfg;
  try { cfg = JSON.parse(editor.value); }
  catch { cfg = record.configuration; }
  if (!cfg || typeof cfg !== "object" || Array.isArray(cfg)) cfg = record.configuration;
  const set = (field,value) => {
    let draft;
    try { draft = JSON.parse(editor.value); } catch { return; }
    if (!draft || typeof draft !== "object") return;
    draft[field] = value;
    editor.value = JSON.stringify(draft,null,2);
    view.configDraft = editor.value;
  };
  const fields = Object.entries(labels).filter(([field]) => Object.hasOwn(cfg,field)).map(([field,label]) => {
    const value = cfg[field];
    let input;
    if (field === "transport") {
      input = make("select",{dir:"ltr",onchange:event => set(field,event.target.value)},
        record.transports.map(option => make("option",{value:option},option)));
      input.value = value;
    } else if (typeof value === "boolean") {
      input = make("input",{type:"checkbox",onchange:event => set(field,event.target.checked)});
      input.checked = value;
    } else {
      const selectOptions = {overal_mode:["medium","turbo","advanced"],overal_acme:["manual","standalone","webroot"],
        overal_shield:["off","combo","fake","frag"],overal_cipher:["none","xor","aes128cbc"],
        overal_auth:["crc32","md5","hmac_sha1","none"]}[field];
      if (selectOptions) {
        input = make("select",{dir:"ltr",onchange:event => set(field,event.target.value)},
          selectOptions.map(option => make("option",{value:option},option)));
        input.value = value;
        return controlField(t(label),input);
      }
      const secret = ["token","psk","key"].includes(field);
      input = make("input",{value,dir:"ltr",type:secret ? "password" : typeof value === "number" ? "number" : "text",
        min:typeof value === "number" ? 0 : null,autocomplete:"off",
        oninput:event => set(field,typeof value === "number" && event.target.value ? Number(event.target.value) : event.target.value)});
    }
    return controlField(t(label),input);
  });
  if (Array.isArray(cfg.ports)) {
    for (const [index,row] of cfg.ports.entries()) {
      const inputs = ["bind","target"].map(field => {
        const input = make("input",{type:"number",dir:"ltr",min:1,max:65535,value:row[field],
          oninput:event => {
            try {
              const ports = JSON.parse(editor.value).ports;
              ports[index][field] = event.target.valueAsNumber;
              set("ports",ports);
            } catch {}
          }});
        return controlField(t(field === "bind" ? "entryPort" : "targetPort"),input);
      });
      fields.push(make("div",{className:"port-edit-form"},inputs));
    }
  }
  return make("div",{className:"field-grid"},fields);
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
    children.push(make("div",{className:"traffic-periods"},[["today","trafficToday"],["thisMonth","trafficMonth"],["total","trafficTotal"]].map(([key,label]) =>
      make("div",{className:"tunnel-stat"},make("small",{},t(label)),make("strong",{id:"traffic-" + key,dir:"ltr"},"—"),
        make("small",{id:"traffic-split-" + key,dir:"ltr"},"—")))));
    children.push(make("div",{className:"tunnel-data-grid"},
      formCard(t("details"),make("dl",{className:"detail-list"},[[t("endpoint"),tunnel.endpoint],
        [t("localEndpoint"),tunnel.peer],[t("routeInterface"),tunnel.device]].map(([label,content],index) =>
        make("div",{},make("dt",{},label),make("dd",{id:index === 2 ? "detail-device" : null},ltr(content || "—"))))),
        tunnel.endpoint ? button(t("endpointCopy"),{onclick:() => copyText(tunnel.endpoint)}) : null),
      tunnel.engine !== "manual-ip" ? formCard(t("lastProbe"),
        make("strong",{id:"detail-ping",dir:"auto"},"—"),
        button(t("runPing"),{disabled:view.busy || !tunnel.peer ? "" : null,onclick:() => tunnelRequest("ping")}),
        ping ? outputBlock(ping.text) : null) : null));
    const deletion = view.confirm ? deleteForm(view) : button(t("delete"),{onclick:() => revealTunnelDeletion()},"danger");
    const deletionCard=formCard(t("destruction"),make("p",{className:"muted"},t("deleteHintShort")),deletion);
    deletionCard.id="tunnel-delete-card";children.push(deletionCard);
  } else if (view.tab === "logs") {
    const follow = make("input",{type:"checkbox",className:"follow-check",onchange:event => {
      view.follow = event.target.checked;
      if (view.follow) followLogs();
      else clearTimeout(state.logTimer);
    }});
    follow.checked = view.follow;
    children.push(formCard(t("logs"),
      make("div",{className:"log-toolbar"},
        ...logControls(view,updateLogText,()=>view.views.logs?.text||""),make("small",{id:"log-count"}),
        button(t("logRefresh"),{onclick:() => tunnelRequest("logs")}),
        button(t("exportLogs"),{disabled:value?.text ? null : "",onclick:() => downloadText(view.name + "-logs.txt",view.views.logs.text)}),
        make("label",{className:"check-label"},follow,t("follow"))),
      outputBlock(value?.text,"detail-logs")));
  } else if (view.tab === "edit") {
    if (value?.configuration) {
      const editor = make("textarea",{rows:15,dir:"ltr",spellcheck:"false",autocomplete:"off",
        "aria-label":t("edit"),value:view.configDraft ?? JSON.stringify(value.configuration,null,2),
        oninput:event => {view.configDraft = event.target.value;}});
      const linkInput = make("textarea",{rows:3,dir:"ltr",spellcheck:"false",autocomplete:"off",required:"",
        placeholder:"kerov://…",value:view.syncDraft ?? "",oninput:event => {view.syncDraft = event.target.value;}});
      children.push(formCard(t("edit"),make("p",{className:"muted"},t(value.configuration.engine === "tailscale" ? "tsLocalEdit" : "tunnelEditHint")),
        editableTunnelFields(value,editor,view),
        make("details",{},make("summary",{},t("editAdvancedJSON")),editor),
        button(t("saveConfig"),{disabled:view.busy ? "" : null,onclick:() => {
          try {
            const configuration = JSON.parse(editor.value);
            if (window.confirm(t("portRestartConfirm"))) tunnelRequest("edit",{configuration});
          } catch {
            view.errors = t("editInvalidJSON");
            renderTunnelDetails();
          }
        }},"primary"),
        value.link && value.configuration.engine !== "tailscale" ? make("section",{className:"progress-section"},make("h3",{},t("newSyncLink")),
          make("p",{className:"muted"},t("updatedSyncHint")),copyLink(value.link,"link")) : null));
      if (value.configuration.engine !== "tailscale") children.push(formCard(t("applyUpdatedLink"),make("p",{className:"muted"},t("updatedSyncHint")),
        make("form",{className:"workflow-prompt",onsubmit:async event => {
          event.preventDefault();
          try {
            const link = await unsealLink(linkInput.value.replace(/\s+/g,""),$("edit-pass"));
            if (window.confirm(t("portRestartConfirm"))) tunnelRequest("edit",{link});
          } catch(error) { toast(error.message); }
        }},linkInput,passwordInput("edit-pass"),make("button",{type:"submit",className:"button primary",disabled:view.busy ? "" : null},t("applyUpdatedLink")))));
    } else if (!view.errors) children.push(message(t("loading")));
  } else if (view.tab === "ports") {
    children.push(formCard(t("editInboundPort"),make("p",{className:"muted"},t("editInboundHelp")),
      value?.ports?.length ? value.ports.map((mapping,index) => {
        if (value.ports.findIndex(row => row.bind === mapping.bind) !== index) return null;
        const targets = value.ports.filter(row => row.bind === mapping.bind)
          .map(row => joined(" → ",String(shown(row.proto)).toUpperCase(),row.target)).join(" · ");
        const input = make("input",{type:"number",min:1,max:65535,dir:"ltr",required:"",value:mapping.bind});
        return make("form",{className:"port-edit-form",onsubmit:event => {
          event.preventDefault();
          const newPort = input.valueAsNumber;
          if (newPort === mapping.bind || !window.confirm(t("portRestartConfirm"))) return;
          tunnelRequest("ports",{oldPort:mapping.bind,newPort});
        }},controlField(t("editInboundPort") + " · " + targets,input),
        make("button",{type:"submit",className:"button primary",disabled:view.busy ? "" : null},t("saveInboundPort")));
      }).filter(Boolean) : view.errors ? null : message(t("loading"))));
  } else if (view.tab === "overal-usage") {
    const periods = [["today","trafficToday"],["7days","overalLast7"],["14days","overalLast14"],["all","trafficTotal"]];
    const period = view.overalPeriod || "today";
    const history = value?.history?.filter(row => row.period === period) || [];
    children.push(formCard(t("overal-usage"),
      wizardField(t("overalPeriod"),periods.map(([id,label]) => [id,t(label)]),period,"overal-period",
        selected => {view.overalPeriod = selected; renderTunnelDetails();}),
      button(t("logRefresh"),{disabled:view.busy ? "" : null,onclick:() => tunnelRequest("overal-usage")}),
      history.length ? table([t("entryPort"),t("protocol"),t("rx"),t("tx"),t("overalUnique")],
        history.map(row => [ltr(row.port),String(shown(row.protocol)).toUpperCase(),volume(row.received),volume(row.sent),
          row.protocol === "tcp" ? ltr(row.uniqueIPs) : "—"])) : message(t(value ? "overalNoUsage" : "loading")),
      value?.rows?.length ? table([t("entryPort"),t("protocol"),t("overalConnections")],
        value.rows.map(row => [ltr(row.port),String(shown(row.protocol)).toUpperCase(),ltr(row.connections)])) : null));
  } else if (view.tab === "overal-studio") {
    if (value) {
      const controls = [[null,"logRefresh"],["verify","overalVerify"],["tune","overalTune"]];
      if (value.role === "iran") {
        if (value.certificateHost && value.acmeMode !== "manual") controls.push(["certificate","overalRenew"]);
        controls.push(["auto-lock","overalAutoLock"],["unlock","overalUnlock"]);
      }
      if (value.role === "foreign" && value.shieldMode !== "off") controls.push(["probe","overalProbe"]);
      if (["faketcp","raw-icmp","raw-udp"].includes(value.transport)) controls.push(["rekey","overalRekey"]);
      children.push(formCard(t("overal-studio"),
        make("div",{className:"log-toolbar"},controls.map(([mode,label]) => button(t(label),{disabled:view.busy ? "" : null,onclick:() => {
          if (["tune","rekey","certificate","auto-lock","unlock"].includes(mode) && !window.confirm(t(label) + "?")) return;
          tunnelRequest("overal-studio",mode ? {mode} : {});
        }}))),
        make("dl",{className:"detail-list"},[
          ["transport",value.watchdog?.carrier || value.transport],["overalIPLock",value.ipLock || "—"],
          ["overalProfile",value.profile],["overalShieldMode",value.shieldMode],
          ["overalDomain",value.certificateHost || "—"]].map(([label,detail]) =>
            make("div",{},make("dt",{},t(label)),make("dd",{},ltr(detail))))),
        value.shield || value.watchdog || value.diagnostics || value.probe ? outputBlock(JSON.stringify(
          {shield:value.shield,watchdog:value.watchdog,diagnostics:value.diagnostics,probe:value.probe},null,2)) : null,
        value.message ? make("p",{},tr(value.message)) : null,
        value.link ? copyLink(value.link,"link") : null));
      const display = value.display;
      const enabled = make("input",{type:"checkbox"});
      enabled.checked = display.enabled;
      const input = (key,max) => make("input",{type:"number",required:"",step:"0.1",min:"0",max,value:display[key],dir:"ltr"});
      const multiplier = input("multiplier",20), floor = input("floor",10000), ping = input("pingMultiplier",20);
      const simulated = rateValue => Number.isFinite(rateValue) ? Math.max(display.floor,rateValue * display.multiplier) : null;
      const rtt = view.views.ping?.latency;
      children.push(formCard(t("overalSimulation"), make("form",{className:"workflow-prompt",onsubmit:event => {
        event.preventDefault();
        tunnelRequest("overal-studio",{mode:"display",enabled:enabled.checked,multiplier:multiplier.valueAsNumber,
          floor:floor.valueAsNumber,pingMultiplier:ping.valueAsNumber});
      }},controlField(t("overalSimulation"),enabled),controlField(t("overalMultiplier"),multiplier),
      controlField(t("overalFloor"),floor),controlField(t("overalPingMultiplier"),ping),
      make("button",{type:"submit",className:"button primary",disabled:view.busy ? "" : null},t("saveConfig"))),
      display.enabled ? outputBlock(t("overalSimulation") + " · ↓ " + metricRate(simulated(tunnel.throughput?.[0])) +
        " · ↑ " + metricRate(simulated(tunnel.throughput?.[1])) + " · RTT " +
        (Number.isFinite(rtt) ? (rtt * display.pingMultiplier).toFixed(1) + " ms" : "—")) : null));
    } else if (!view.errors) children.push(message(t("loading")));
  } else if (view.tab === "config") {
    const editor = value?.editable ? make("textarea",{dir:"ltr",rows:16,spellcheck:"false",value:value.text,"aria-label":t("config")}) : null;
    children.push(make("dl",{className:"detail-config-summary detail-list"},[[t("localEndpoint"),tunnel.peer,"topology"],[t("endpoint"),tunnel.endpoint,"tunnels"],[t("routeInterface"),tunnel.device,"layers"],[t("engine"),joined(" / ",tunnel.engine,tunnel.transport),"cores"]].map(([label,content,icon])=>make("div",{},make("dt",{},glyph(icon),label),make("dd",{},ltr(content||"—"))))));
    children.push(formCard(t("configView"),value ? make("p",{className:"muted"},t(value.editable ? "configNumeric" : "configCLI")) : null,
      editor || outputBlock(value?.text),
      editor ? button(t("saveConfig"),{onclick:() => tunnelRequest("config",{text:editor.value})},"primary") : null));
  } else if (view.tab === "link") {
    children.push(formCard(t("link"),value?.text ? copyLink(value.text,"link") :
      make("p",{className:"muted"},t(value ? "noLink" : "loading"))));
  }
  replace(root,...children);
  if (view.tab === "logs") updateLogText();
  refreshTunnelHeader();
}
function deleteForm(view) {
  const input=make("input",{id:"tunnel-delete-confirm",name:"confirm",required:"",dir:"ltr",autocomplete:"off",autocapitalize:"none",spellcheck:"false"});
  const submit=make("button",{id:"tunnel-delete-submit",type:"submit",className:"button danger",disabled:""},t("delete"));
  input.addEventListener("input",()=>{submit.disabled=input.value!==view.name||!!view.busy;});
  return make("form",{id:"tunnel-delete-form",className:"workflow-prompt",onsubmit:event => {
    event.preventDefault();
    if(state.tunnel!==view||state.viewer||view.busy||input.value!==view.name)return;
    submit.disabled=true;
    tunnelRequest("delete",{confirm:input.value});
  }},make("strong",{},ltr(view.name)),controlField(t("deleteHint"),input),submit,
    button(t("back"),{onclick:() => {if(view.busy)return;view.confirm=false;renderTunnelDetails();}}));
}
function updateLogText() {
  const view = state.tunnel;
  if (!$("detail-logs") || !view) return;
  const text = view.views.logs?.text || "";
  const lines=filteredLogs(text,view.filter,view.level);
  setText("log-count",num(lines.length));
  setText("detail-logs",lines.join("\n")||(text?t("logsEmpty"):t("noOutput")));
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
    for(const id of ["tunnel-mobile-delete","tunnel-menu-delete","tunnel-delete-submit"]){const control=$(id);if(control)control.disabled=true;}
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
      if (action === "edit" && result.configuration) {
        delete view.configDraft;
        delete view.syncDraft;
      }
      if ((action === "ports" || action === "edit") && result.changed) {
        delete view.views.config;
        delete view.views.link;
        toast(t("inboundPortSaved"));
        poll();
      }
      if (action === "ping") {
        state.tunnelPings.set(view.name,result);
        if(Number.isFinite(result.latency)&&result.latency>=0){
          const samples=enterpriseProbeHistory.get(view.name)||[];
          samples.push({sample:Date.now()/1000,latency:result.latency});
          enterpriseProbeHistory.set(view.name,samples.slice(-60));
        }
        renderTunnels();
      }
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

async function protectSync(value, passphrase, decrypt=false) {
  const header = "kerov-sealed://", encoder = new TextEncoder();
  if (!globalThis.crypto?.subtle || [...passphrase].length < 12 || [...passphrase].length > 256)
    throw new Error(t("passHint"));
  const data = decrypt ? Uint8Array.from(atob(value.slice(header.length).replace(/-/g,"+").replace(/_/g,"/")), c=>c.charCodeAt(0))
                       : crypto.getRandomValues(new Uint8Array(28));
  const base = await crypto.subtle.importKey("raw",encoder.encode(passphrase),"PBKDF2",false,["deriveKey"]);
  const key = await crypto.subtle.deriveKey({name:"PBKDF2",hash:"SHA-256",salt:data.slice(0,16),iterations:600000},
    base,{name:"AES-GCM",length:256},false,["encrypt","decrypt"]);
  const options = {name:"AES-GCM",iv:data.slice(16,28),additionalData:encoder.encode(header)};
  if (decrypt) {
    const plain = new TextDecoder().decode(await crypto.subtle.decrypt(options,key,data.slice(28)));
    if (!plain.startsWith("kerov://")) throw new Error(t("badLink"));
    return plain;
  }
  const encrypted = new Uint8Array(await crypto.subtle.encrypt(options,key,encoder.encode(value)));
  return header+btoa(Array.from([...data,...encrypted],byte=>String.fromCharCode(byte)).join("")).replace(/\+/g,"-").replace(/\//g,"_");
}

function passwordInput(id) {
  return make("input",{id,type:"password",placeholder:t("passHint"),"aria-label":t("passHint"),autocomplete:"off"});
}

async function unsealLink(link, field) {
  if (!link.startsWith("kerov-sealed://")) return link;
  try { return await protectSync(link,field.value,true); }
  catch { throw new Error(t("badLink")); }
}

function copyLink(value,label) {
  const input = make("input",{value,readonly:"",dir:"ltr","aria-label":t(label),onclick:event => event.target.select()});
  const secret = make("input",{type:"password",placeholder:t("passHint"),autocomplete:"off","aria-label":t("passHint")});
  const secure = value.startsWith("kerov://");
  return make("div",{className:"workflow-prompt"},input,secure ? [secret,button(t("sealLink"),{onclick:async () => {
    try {
      input.value = await protectSync(value,secret.value);
      secret.value = "";
      input.select();
      toast(t("sealedReady"));
    } catch { toast(t("passHint")); }
  }})] : null,button(t("copy"),{onclick:async () => {
    try {
      await navigator.clipboard.writeText(input.value);
      toast(t("copied"));
    } catch {
      input.select();
      if (document.execCommand("copy")) toast(t("copied"));
    }
  }}));
}

function benchFlow(flow) { return flow === "coordinator" || flow === "peer" || flow === "overal-smart"; }

function balanceFlow(flow) { return flow === "balance-auto" || flow === "balance-join"; }

function speedFlow(flow) { return flow === "managed" || flow === "speed-peer"; }

function workflowPage(flow) {
  return speedFlow(flow) ? "speed" : benchFlow(flow) ? "bench" : balanceFlow(flow) ? "balance" : null;
}

function workflowHost(flow) {
  return $(speedFlow(flow) ? "speed-workflow" : benchFlow(flow) ? "benchmark-workflow" :
    balanceFlow(flow) ? "balance-workflow" : "modal-body");
}

function updateSpeedChoices(force = false) {
  const selector = $("speed-tunnel");
  const eligible = state.snapshot.tunnels.filter(managedSpeedCompatible);
  const key = JSON.stringify([state.lang,eligible.map(row => [row.name,row.engine,row.transport])]);
  if (force || key !== state.speedChoicesKey) {
    const current = selector.value;
    state.speedChoicesKey = key;
    selector.replaceChildren(...eligible.map(row => make("option",{value:row.name},joined(" · ",row.name,joined("/",row.engine,row.transport)))));
    if (eligible.some(row => row.name === current)) selector.value = current;
    if (!eligible.length) selector.append(make("option",{value:""},t("noSpeedTunnels")));
  }
  $("speed-start").disabled = !eligible.length || Boolean(state.launchingFlow);
  if($("enterprise-speed-rerun"))$("enterprise-speed-rerun").disabled=$("speed-start").disabled;
}

function speedSettings() {
  const mode = $("measure-mode").value;
  return {mode,duration:Number($("measure-duration").value),streams:Number($("measure-streams").value)};
}

function openActiveWorkflow(job) {
  $("workflow-conflict")?.remove();
  if (job?.flow === "provision") navigate("create");
  else if (workflowPage(job?.flow)) navigate(workflowPage(job.flow));
  else if (job) renderWorkflow(true);
}

function showWorkflowConflict(flow, tunnel, job) {
  $("workflow-conflict")?.remove();
  const host = workflowHost(flow);
  const text = t("workflowConflict").replace("{active}",t(job.flow)).replace("{requested}",t(flow));
  const controls = make("div",{className:"inline-actions"},
    button(t("viewActiveWorkflow"),{onclick:() => openActiveWorkflow(state.job === job ? job : state.job)}),
    button(t("replaceActiveWorkflow"),{onclick:async event => {
      const control = event.currentTarget;
      const panel = control.closest("#workflow-conflict");
      control.disabled = true;
      try {
        if (state.job === job && !job.finished) {
          await api("/api/job/" + job.id + "/cancel",{});
          const deadline = Date.now() + 12000;
          while (state.job === job && !job.finished && Date.now() < deadline) {
            await pollJob();
            if (state.job === job && !job.finished) await new Promise(resolve => setTimeout(resolve,300));
          }
          if (state.job === job && !job.finished) throw new Error(t("workflowStillStopping"));
        }
        if (panel.isConnected && state.page === workflowPage(flow)) await openFlow(flow,tunnel);
      } catch (error) {
        toast(tr(error.message),true);
      } finally {
        control.disabled = false;
      }
    }},"danger"));
  const panel = make("aside",{id:"workflow-conflict",className:"card form-card",role:"status"},make("p",{},text),controls);
  host.before(panel);
  panel.scrollIntoView({block:"nearest"});
}

async function openFlow(flow, selectedTunnel = null) {
  if (state.launchingFlow) return;
  const page = workflowPage(flow);
  const tunnel = flow === "managed" ? selectedTunnel || $("speed-tunnel").value || null : null;
  const active = state.job;
  if (active && !active.finished) {
    if (active.flow === flow || !page) {
      if (active.flow === flow) openActiveWorkflow(active);
      else toast(t("workflowConflict").replace("{active}",t(active.flow)).replace("{requested}",t(flow)),true);
    } else {
      await navigate(page);
      if (state.page !== page || $("panel").hidden) return;
      if (state.job && !state.job.finished) showWorkflowConflict(flow,tunnel,state.job);
      else await openFlow(flow,tunnel);
    }
    return;
  }
  if (flow === "managed" && !tunnel) {
    toast(t("noSpeedTunnels"),true);
    return;
  }
  $("workflow-conflict")?.remove();
  state.launchingFlow = true;
  const host = workflowHost(flow);
  try {
    if (page) await navigate(page);
    else showModal(t(flow));
    host.replaceChildren(message(t("loading")));
    const measurement = flow === "managed" ? speedSettings() : undefined;
    const {id} = await api("/api/job",{flow,measurement,tunnel:tunnel || undefined});
    readExistingJob({id,flow,measurement});
    if (page && state.page !== page) return;
    renderWorkflow(true);
    if (page) host.scrollIntoView({block:"nearest"});
  } catch (error) {
    const current = error.status === 409 ? await api("/api/jobs/active").catch(() => null) : null;
    if (current?.job && page && state.page === page) {
      readExistingJob(current.job);
      host.replaceChildren();
      if (current.job.flow === flow) renderWorkflow(true);
      else showWorkflowConflict(flow,tunnel,state.job);
    } else host.replaceChildren(message(tr(error.message),"error"));
  } finally {
    state.launchingFlow = false;
    updateSpeedChoices();
  }
}

function readExistingJob({id,flow,measurement}) {
  if (typeof id !== "string" || !id) throw new Error(t("lostProgress"));
  state.job = {id,flow,measurement,seq:0,prompt:null,promptCount:0,logs:[],links:[],board:null,results:null,finished:false};
  localStorage.setItem("kerov-job",JSON.stringify({id,flow,measurement}));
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
      if (event.type === "prompt") { job.prompt = event; job.promptCount++; }
      if (event.type === "accepted") job.prompt = null;
      if (event.type === "options") job.options = event;
      if (event.type === "log" || event.type === "error") job.logs.push(event.text);
      if (event.type === "error") job.lastError = event.text;
      if (event.type === "speed-peer-ready") job.peerReady = event.text;
      if (event.type === "deployed") job.deployed = event;
      if (event.type === "link" || event.type === "download") job.links.push(event);
      if (event.type === "stage") job.stage = event.value;
      if (event.type === "note") job.note = event;
      if (event.type === "diagnostics") job.diagnostics = event.text;
      if (event.type === "board") { job.board = {...event,rows:[],completed:0,index:0,seq:event.seq}; job.raceSamples=[]; }
      if (event.type === "progress" && job.board) {
        collectRaceSample(job,event);
        job.board.rows[event.index] = event;
        job.board.completed = event.completed;
        job.board.index = event.index;
        job.board.seq = event.seq;
      }
      if (event.type === "results") job.results = event.rows;
      if (event.type === "speed") (job.speed || (job.speed=[])).push(event);
      if (event.type === "done") {
        job.finished = true;
        job.code = event.code;
        job.prompt = null;
        localStorage.removeItem("kerov-job");
        if (["coordinator","peer","managed"].includes(job.flow)) refreshHistory();
        if (["create","provision"].includes(job.flow)) poll();
        if (balanceFlow(job.flow) && state.page === "balance") loadBalance();
        if (state.page === "create") { renderDeployment(); renderCreationSummary(); }
      }
    }
    if (job.flow === "provision" && state.create.resultError === t("lostProgress")) {
      state.create.resultError = "";
      renderDeployment();
    }
    job.logs = job.logs.slice(-100);
    updateWorkflowBadge();
    if (job.flow === "provision" && result.events.length) { renderDeployment(); renderCreationSummary(); }
    if (workflowPage(job.flow) && result.events.length && state.page === workflowPage(job.flow)) renderWorkflow();
    else if (job.flow !== "provision" && !workflowPage(job.flow) && result.events.length && $("modal").open) renderWorkflow();
  } catch (error) {
    if (state.job === job && (error.status === 404 || /not found/i.test(error.message))) {
      state.job = null;
      localStorage.removeItem("kerov-job");
      if (workflowPage(job.flow) && state.page === workflowPage(job.flow)) {
        workflowHost(job.flow).replaceChildren(message(tr(error.message),"error"));
        if (job.flow === "managed") renderSpeedMeter();
      } else if ($("modal").open) $("modal-body").replaceChildren(message(tr(error.message),"error"));
      updateWorkflowBadge();
      if (state.page === "create") {
        state.create.resultError = t("lostWorkflow");
        renderDeployment();
        renderCreationSummary();
      }
      return;
    }
    if (state.job === job && state.page === "create" && job.flow === "provision") {
      state.create.resultError = t("lostProgress");
      renderDeployment();
    }
  }
  finally { job.fetching = false; }
  if (state.job === job && !job.finished) state.jobTimer = setTimeout(pollJob,document.hidden ? 5000 : 950);
}

function updateWorkflowBadge() {
  let quick = $("resume-workflow");
  if (!state.job || state.job.finished) {
    quick?.remove();
    return;
  }
  if (!quick) {
    quick = button(t("openWorkflow"),{id:"resume-workflow",onclick:() => openActiveWorkflow(state.job)});
    $("live-badge").after(quick);
  }
  quick.textContent = t("openWorkflow");
}

async function cancelWorkflow(job) {
  try {
    await api("/api/job/" + job.id + "/cancel",{});
    pollJob();
  } catch (error) {
    toast(tr(error.message),true);
  }
}

function renderWorkflow(force = false) {
  const job = state.job;
  if (!job) return;
  const inline = Boolean(workflowPage(job.flow));
  if (!inline) showModal(t(job.flow));
  if (job.flow === "managed") renderSpeedMeter();
  if (benchFlow(job.flow) && state.page === "bench") recentBench();
  const modal = workflowHost(job.flow);
  if ($("workflow") && !$("workflow").parentElement.isSameNode(modal)) $("workflow").remove();
  let target = $("workflow");
  if (force || !target) {
    target = make("div",{id:"workflow",className:"progress-section" + (inline ? " card form-card" : "")},
      make("div",{id:"workflow-header",className:"inline-actions"}),
      make("div",{id:"workflow-stage"}),
      make("div",{id:"workflow-links",className:"progress-section"}),
      make("div",{id:"workflow-board",className:"progress-section"}),
      make("div",{id:"workflow-prompt-slot"}),
      make("details",{id:"workflow-console"},make("summary",{},t("workflowLog")),
        make("pre",{className:"tech-output workflow-output"})));
    modal.replaceChildren(target);
  }
  const header = [make("h2",{className:"workflow-heading"},t(job.flow)),tag(t(job.finished ? (job.code ? "workflowError" : "workflowDone") : "workflowActive"),job.finished && job.code ? "bad" : "good")];
  if (!job.finished) header.push(button(t("cancel"),{onclick:() => cancelWorkflow(job)},"danger"));
  $("workflow-header").replaceChildren(...header);
  const stages = inline ? [benchStepper(job)] : [];
  if (job.peerReady && !job.finished) stages.push(message(t("speedPeerReady")));
  if (job.note) stages.push(make("section",{className:"workflow-note"},
    make("strong",{},tr(t(job.note.title))),make("ul",{},job.note.rows.map(row => make("li",{},tr(t(row)))))));
  if (job.lastError) stages.push(message(tr(job.lastError),"error"));
  $("workflow-stage").replaceChildren(...stages);
  $("workflow-links").replaceChildren(...job.links.map(item => {
    if (item.type === "download") return make("div",{className:"workflow-prompt"},make("p",{className:"muted"},t("backupNotice")),
      make("a",{href:"/api/backup/" + encodeURIComponent(item.filename),className:"button primary"},t("download")));
    return make("section",{className:"progress-section"},make("h3",{},t(item.value.startsWith("kerov-test") ? "bench" : item.value.startsWith("kerov-balance") ? "balance-join" : "link")),
      item.value.startsWith("kerov-test") ? make("p",{className:"muted"},t(job.flow === "managed" ? "speedPeerGuide" : "peerGuide")) :
        item.value.startsWith("kerov-balance") ? make("p",{className:"muted"},t("balancePairHint")) : null,
      copyLink(item.value,"link"));
  }));
  const boardHost = $("workflow-board");
  const boardKey = JSON.stringify([job.id,state.lang,job.board?.seq,job.results?.length,job.diagnostics,job.stage,job.finished]);
  if (boardHost.dataset.key !== boardKey) {
    boardHost.dataset.key = boardKey;
    const oldScroll = boardHost.querySelector(".bench-live-table");
    const oldTop = oldScroll?.scrollTop ?? 0;
    boardHost.replaceChildren(...benchmarkBoard(job));
    const newScroll = boardHost.querySelector(".bench-live-table");
    if (newScroll) {
      newScroll.scrollTop = oldTop;
      const active = newScroll.querySelector("tr[aria-current]");
      if (active && (active.offsetTop < oldTop || active.offsetTop + active.offsetHeight > oldTop + newScroll.clientHeight)) {
        newScroll.scrollTop = Math.max(0,active.offsetTop - newScroll.clientHeight / 2);
      }
    }
  }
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

function wizardChoices(options, {name,selected = [], multiple = false, change = () => {}}) {
  return make("div",{className:"choice-grid wizard-choice-grid"},options.map(({id,title,description}) => {
    const input = make("input",{type:multiple ? "checkbox" : "radio",name,value:id,onchange:change});
    input.checked = selected.includes(String(id));
    return make("label",{className:"choice wizard-choice"},input,
      make("span",{},make("strong",{},title),description ? make("small",{},description) : null));
  }));
}

function promptForm(job) {
  const prompt = job.prompt;
  const field = {name:"value", id:"workflow-value", dir:prompt.kind === "link" ? "ltr" : "auto"};
  const translated = tr(t(prompt.label));
  const options = job.options?.options || [];
  const multiple = prompt.kind === "multi";
  const submit = make("button",{className:"button primary"},t("continue"));
  const info = make("p",{className:"muted","aria-live":"polite"},prompt.kind === "link" ? t("trustedLink") : "");
  let input;
  let content;
  let read;
  if (prompt.choices.length) {
    const cards = prompt.choices.map(choice => ({id:choice.id,
      title:choice.id === "" ? t("back") : tr(t(choice.title)),
      description:tr(options.find(option => option.id === choice.id && option.title === choice.title)?.description || "")}));
    let selected = String(prompt.default ?? "").split(multiple ? "," : "\0");
    selected = selected.filter(id => cards.some(card => card.id === id));
    if (!multiple && !selected.length) selected = [cards[0].id];
    input = wizardChoices(cards,{name:"workflow-choice",selected,multiple,change:update});
    content = make("fieldset",{className:"wizard-fieldset"},make("legend",{},translated),input);
    const picked = () => [...input.querySelectorAll("input:checked")];
    read = () => picked().map(option => option.value).join(",");
    function update() {
      const count = picked().length;
      submit.disabled = multiple && (count < prompt.minimum || count > prompt.maximum);
      if (multiple) info.textContent = t("wizardPickCount").replace("{count}",num(count))
        .replace("{min}",num(prompt.minimum)).replace("{max}",num(prompt.maximum));
    }
    update();
  } else {
    input = prompt.kind === "link"
      ? make("textarea",{...field,spellcheck:"false",autocomplete:"off"})
      : make("input",{...field,type:prompt.sensitive ? "password" : prompt.kind === "number" ? "number" : "text",
          placeholder:prompt.sensitive && prompt.has_default ? t("skip") : "",value:prompt.default ?? "",autocomplete:"off"});
    content = make("label",{for:field.id},translated,input);
    read = () => prompt.kind === "link" ? input.value.replace(/\s+/g,"") : input.value;
  }
  return make("form",{className:"workflow-prompt",onsubmit:async event => {
    event.preventDefault();
    submit.disabled = true;
    try {
      await api("/api/job/" + job.id + "/answer",{value:read()});
      if (job.prompt?.seq === prompt.seq) job.prompt = null;
      renderWorkflow();
      pollJob();
    } catch (error) {
      toast(tr(error.message),true);
      submit.disabled = false;
    }
  }},content,info,submit);
}

function stepStrip(labels,active) {
  return labels.map((label,i) => make("li",{className:i < active ? "done" : i === active ? "current" : "",
    "aria-current":i === active ? "step" : null},
    make("i",{"aria-hidden":"true"},i < active ? glyph("check") : num(i + 1)),make("span",{},t(label))));
}

function benchStepper(job) {
  if (speedFlow(job.flow)) {
    const labels = job.flow === "speed-peer" ? ["speedPeerLink","speedPeerReadyStage","results"] :
      ["testConfigure","speed-peer","testMeasure","results"];
    const active = job.finished ? labels.length - 1 : job.board ? 2 : job.links.length || job.peerReady ? 1 : 0;
    return make("ol",{className:"wizard-steps workflow-steps","aria-label":t("testSteps")},stepStrip(labels,active));
  }
  if (balanceFlow(job.flow)) {
    const labels = job.flow === "balance-auto" ?
      ["balancePair","testMeasure","balanceMembers","balanceEntry","balanceInstall","balanceVerify","results"] :
      ["balancePair","testMeasure","balanceInstall","balanceVerify","results"];
    const stage = job.stage === "balanceDiagnostics" ? "testMeasure" : job.stage;
    const step = Math.max(0,labels.indexOf(stage));
    return make("ol",{className:"wizard-steps workflow-steps","aria-label":t("testSteps")},stepStrip(labels,step));
  }
  const stages = job.flow === "peer" ? ["peer","testMeasure","results"] :
    ["testConfigure","peer","testMeasure","results"];
  if (job.flow === "coordinator" && (job.customStage || job.prompt?.label.startsWith("Custom benchmark") ||
      ["Select benchmark cores","Select benchmark transports"].includes(job.prompt?.label))) {
    const customLabels = ["testConfigure","customDirection","customCores","customTransports","peer","testMeasure","results"];
    const label = job.prompt?.label || "";
    if (label === "Custom benchmark direction") job.customStage = 1;
    else if (label === "Select benchmark cores") job.customStage = 2;
    else if (label === "Custom benchmark transports" || label === "Select benchmark transports") job.customStage = 3;
    const custom = job.finished ? 6 : job.board ? 5 : job.links.length ? 4 : job.customStage;
    return make("ol",{className:"wizard-steps workflow-steps","aria-label":t("testSteps")},stepStrip(customLabels,custom));
  }
  const active = job.finished ? stages.length - 1 : job.board ? stages.length - 2 :
    job.links.length || (job.flow === "peer" && job.promptCount > 1) ? 1 : 0;
  return make("ol",{className:"wizard-steps workflow-steps","aria-label":t("testSteps")},stepStrip(stages,active));
}

/* Vehicle for measured data only: each lane spans its own recorded sample order.
 * No generated, interpolated or seeded traffic samples enter this model. */
let enterpriseBenchMetric="rx";
function advancedRaceModel(job, history, metric="rx") {
  const valueOf=row=>metric==="tx"?row?.ul_mbps:row?.mbps;
  const hasJob = job && (job.flow === "coordinator" || job.flow === "peer" || job.flow === "overal-smart");
  const records = [];
  const routeKey = row => [row.engine,row.transport,row.direction].map(v=>typeof v==="string"?v:"").join("/");
  // A zero in a failed/UDP-only result is not proof of a measured throughput.
  const isMeasured = row => row && typeof row.engine==="string" && row.engine &&
    Number.isFinite(valueOf(row)) && valueOf(row)>0;
  const finalMetrics=new Map();
  if (hasJob) {
    for (const point of (job.raceSamples || [])) if(isMeasured(point))records.push(point);
    const already=new Set(records.map(routeKey));
    const fallback=row=>{
      if(!isMeasured(row)||already.has(routeKey(row)))return;
      records.push(row);already.add(routeKey(row));
    };
    for (const [index,row] of (job.board?.rows || []).entries()) {
      if (!row?.data || !job.board.cases?.[index]) continue;
      const [engine,transport,direction] = job.board.cases[index],d=row.data;
      const measured={...d,engine,transport,direction};
      fallback(measured);finalMetrics.set(routeKey(measured),measured);
    }
    for (const row of job.results || []) {fallback(row);finalMetrics.set(routeKey(row),row);}
  } else {
    for (const entry of [...(history || [])].reverse()) {
      const row = entry?.winner || entry?.measurement;
      if (isMeasured(row)) records.push(row);
    }
  }
  const grouped = new Map();
  for (const row of records) {
    if (!isMeasured(row)) continue;
    const key = routeKey(row);
    const lane = grouped.get(key) || {label:[row.engine,row.transport,row.direction].filter(Boolean).join(" / "),engine:row.engine,points:[]};
    // Consecutive duplicates in status updates represent the same measurement.
    const point = {mbps:valueOf(row),download:Number.isFinite(row.mbps)?row.mbps:null,upload:Number.isFinite(row.ul_mbps)?row.ul_mbps:null,
      rtt:Number.isFinite(row.rtt)?row.rtt:null,loss:Number.isFinite(row.loss)?row.loss:null,jitter:Number.isFinite(row.jitter)?row.jitter:null};
    const last=lane.points.at(-1);
    if (!last || !hasJob || point.mbps!==last.mbps || point.rtt!==last.rtt || point.loss!==last.loss) lane.points.push(point);
    lane.points=lane.points.slice(-96);
    lane.latest=finalMetrics.get(key)||row;
    if(Number.isFinite(row.mbps))lane.latestDownload=row.mbps;
    if(Number.isFinite(row.ul_mbps))lane.latestUpload=row.ul_mbps;
    grouped.set(key,lane);
  }
  const ranked=[...grouped.values()].sort((a,b)=>b.points.at(-1).mbps-a.points.at(-1).mbps);
  return {lanes:ranked.slice(0,4),ranked:ranked.slice(0,12),hasJob,live:!!(hasJob&&!job.finished),
    recordCount:records.length,primary:hasJob?job.board?.cases?.[job.board.index]:null,
    latest:hasJob?job.board?.rows?.[job.board.index]:null};
}
function collectRaceSample(job,event) {
  if (!benchFlow(job.flow) || !job.board?.cases?.[event.index]) return;
  const [engine,transport,direction]=job.board.cases[event.index],data=event.data||{};
  if (![data.mbps,data.ul_mbps].some(value=>Number.isFinite(value)&&value>0)) return;
  const row={engine,transport,direction,mbps:data.mbps,ul_mbps:data.ul_mbps,rtt:data.rtt,loss:data.loss,jitter:data.jitter};
  const trace=job.raceSamples||(job.raceSamples=[]),last=trace.at(-1);
  if (!last || ["engine","transport","direction","mbps","ul_mbps","rtt","loss","jitter"].some(key=>last[key]!==row[key])) {
    trace.push(row);if(trace.length>512)trace.shift();
  }
}
function advancedSVG(tag,attrs={},children=[]) {
  const node=document.createElementNS?document.createElementNS("http://www.w3.org/2000/svg",tag):document.createElement(tag);
  for(const [key,value] of Object.entries(attrs))node.setAttribute(key,String(value));
  for(const child of children)node.append(child);
  return node;
}
function advancedRaceCanvas(model) {
  // Perspective from a single common Mbps scale. The horizontal axis remains
  // the measured record order; curves interpolate only adjacent real samples.
  const svg=advancedSVG("svg",{viewBox:"0 0 760 310",class:"adv-race-graph",role:"img","aria-label":t("advRacePlot")});
  const label=(x,y,text,attrs={})=>{const el=advancedSVG("text",{x,y,...attrs});el.textContent=text;return el;};
  const line=(x1,y1,x2,y2,attrs={})=>advancedSVG("line",{x1,y1,x2,y2,...attrs});
  const path=(d,attrs={})=>advancedSVG("path",{d,...attrs});
  const colors=["#ff7029","#39a8ff","#6380e8","#79cef9"];
  const max=Math.max(1,...model.lanes.flatMap(l=>l.points.map(p=>p.mbps))),nominal=max/6,scale=10**Math.floor(Math.log10(nominal));
  const top=([1,2,2.5,5,10].find(v=>v*scale>=nominal)||10)*scale*6;
  const defs=advancedSVG("defs");
  colors.forEach((color,index)=>{
    const stops=[[0,color,.95],[.055,color,.82],[.18,color,.60],[.42,color,.34],[.78,color,.14],[1,color,.025]];
    defs.append(advancedSVG("linearGradient",{id:"adv-race-fill-"+index,x1:"0",y1:"0",x2:"0",y2:"1"},stops.map(([offset,c,opacity])=>advancedSVG("stop",{offset,"stop-color":c,"stop-opacity":opacity}))));
    defs.append(advancedSVG("linearGradient",{id:"adv-race-edge-"+index,x1:"0",y1:"0",x2:"1",y2:"1"},[
      advancedSVG("stop",{offset:"0%","stop-color":"#fff","stop-opacity":".47"}),
      advancedSVG("stop",{offset:"30%","stop-color":color,"stop-opacity":".60"}),
      advancedSVG("stop",{offset:"100%","stop-color":color,"stop-opacity":".12"})]));
  });
  const floorGrad=advancedSVG("linearGradient",{id:"adv-race-floor",x1:"0",y1:"0",x2:"0",y2:"1"},[
    advancedSVG("stop",{offset:"0%","stop-color":"#184062","stop-opacity":".25"}),advancedSVG("stop",{offset:"100%","stop-color":"#0b1725","stop-opacity":".75"})]);
  const backGrad=advancedSVG("linearGradient",{id:"adv-race-back",x1:"0",y1:"0",x2:"0",y2:"1"},[
    advancedSVG("stop",{offset:"0%","stop-color":"#183044","stop-opacity":".06"}),advancedSVG("stop",{offset:"100%","stop-color":"#17374b","stop-opacity":".45"})]);
  defs.append(floorGrad,backGrad);svg.append(defs);
  const amplitude=192,base=260,w=573,left=55,steps=4,dx=30,dy=13,shear=-5;
  const floor=(d)=>({x:left+d*dx,y:base-d*dy});
  const plane=(d,h=0)=>{const p=floor(d);return [[p.x,p.y-h],[p.x+w,p.y+shear-h]];};
  const [FL,FR]=plane(0),[BL,BR]=plane(steps),[TL,TR]=plane(steps,amplitude),[FTL,FTR]=plane(0,amplitude);
  const polygon=(points,attrs)=>advancedSVG("polygon",{points:points.map(p=>p.join(",")).join(" "),...attrs});
  svg.append(polygon([BL,BR,TR,TL],{fill:"url(#adv-race-back)",class:"enterprise-race-back"}),
    polygon([FL,BL,TL,FTL],{fill:"url(#adv-race-back)",class:"enterprise-race-back"}),
    polygon([FL,FR,BR,BL],{fill:"url(#adv-race-floor)",class:"adv-grid-floor"}));
  for(let n=0;n<=6;n++){
    const h=n*amplitude/6,[a,b]=plane(steps,h),[c,d]=plane(0,h);
    svg.append(line(...c,...a,{class:"adv-gridline"}),line(...a,...b,{class:"adv-gridline"}));
    svg.append(label(FL[0]-8,c[1]+4,displayNumber(top*n/6,1),{"text-anchor":"end",class:"adv-axis-label"}));
  }
  for(let i=0;i<=12;i++){
    const f=i/12,front=[FL[0]+w*f,FL[1]+shear*f],back=[BL[0]+w*f,BL[1]+shear*f];
    svg.append(line(...front,...back,{class:"adv-gridline"}),line(...back,back[0],back[1]-amplitude,{class:"adv-gridline"}));
  }
  for(let d=0;d<=steps;d++){const [a,b]=plane(d);svg.append(line(...a,...b,{class:"adv-gridline"}));}
  svg.append(path(`M${FTL.join(",")}L${FL.join(",")}L${FR.join(",")}L${BR.join(",")}L${TR.join(",")}`,{class:"enterprise-race-frame",fill:"none"}),label(8,19,t("referenceThroughput")+" (Mbps)",{class:"adv-axis-label adv-axis-title"}));
  const longest=Math.max(1,...model.lanes.map(l=>l.points.length)),tickCount=Math.min(8,longest-1);
  for(let i=0;i<=tickCount;i++){
    const f=tickCount?i/tickCount:0,x=FL[0]+w*f,y=FL[1]+shear*f;
    svg.append(line(x,y,x,y+5,{class:"adv-axis"}),label(x,y+18,String(Math.round(1+f*(longest-1))),{"text-anchor":"middle",class:"adv-axis-label"}));
  }
  svg.append(label(360,303,t("advSampleOrder"),{"text-anchor":"middle",class:"adv-axis-label adv-axis-note"}));
  const smooth=pts=>{
    let d="M"+pts[0].map(x=>x.toFixed(2)).join(",");
    for(let i=1;i<pts.length;i++){
      const [x0,y0]=pts[i-1],[x1,y1]=pts[i],mid=(x0+x1)/2;
      d+=` C${mid.toFixed(2)},${y0.toFixed(2)} ${mid.toFixed(2)},${y1.toFixed(2)} ${x1.toFixed(2)},${y1.toFixed(2)}`;
    }return d;
  };
  // Each layer has the same width and projected zero plane; no fictitious
  // series, data points, or elapsed seconds are constructed.
  for(const [index,lane] of model.lanes.entries()){
    const depth=model.lanes.length-1-index,{x:bx,y:by}=floor(depth),points=lane.points,color=colors[index],colorClass=" enterprise-race-lane-"+index;
    const baseAt=x=>by+(x-bx)*shear/w;
    const coords=points.map((p,n)=>{const x=bx+(points.length===1?.5:n/(points.length-1))*w;return [x,baseAt(x)-amplitude*p.mbps/top];});
    const d=smooth(coords);
    if(coords.length>1){
      const offset=coords.map(([x,y])=>[x+7,y-4.5]),reversed=[...offset].reverse(),surface=smooth(reversed).replace(/^M/,"L");
      const a=coords[0],b=coords.at(-1),e=offset.at(-1);
      const volumePath=d+` L${b[0]},${baseAt(b[0])} L${a[0]},${baseAt(a[0])} Z`;
      svg.append(path(volumePath,{fill:"url(#adv-race-fill-"+index+")",stroke:color,class:"adv-waterfall"+colorClass}),
        polygon([b,e,[e[0],baseAt(b[0])-3],[b[0],baseAt(b[0])]],{fill:color,"fill-opacity":".09",stroke:color,"stroke-opacity":".40",class:"enterprise-race-side"}),
        path(d+" "+surface+" Z",{fill:"url(#adv-race-edge-"+index+")",stroke:color,"stroke-opacity":".5",class:"enterprise-race-top"}));
      const stride=Math.max(1,Math.floor(coords.length/52));
      for(let j=0;j<coords.length;j+=stride){const [x,y]=coords[j];svg.append(line(x,y,x,baseAt(x),{class:"adv-waterfall-line"+colorClass}));}
      for(const ratio of [.25,.5,.75])svg.append(path(smooth(coords.map(([x,y])=>[x,baseAt(x)+(y-baseAt(x))*ratio])),{fill:"none",class:"adv-waterfall-grid"+colorClass}));
      svg.append(path(d,{fill:"none",class:"adv-waterline"+colorClass}),path(d,{stroke:"#fff","stroke-opacity":".82","stroke-width":".85",fill:"none",class:"enterprise-race-specular"}));
    }else{
      const [xx,yy]=coords[0];
      svg.append(line(xx,yy,xx,baseAt(xx),{class:"adv-waterfall-line"+colorClass}),advancedSVG("circle",{cx:xx,cy:yy,r:4,class:"adv-water-dot"+colorClass}));
    }
    if(model.live&&model.primary&&lane.label===[...model.primary].filter(Boolean).join(" / ")&&["DOWNLOAD","UPLOAD"].includes(model.latest?.status)){
      const [xx,yy]=coords.at(-1);svg.append(advancedSVG("circle",{cx:xx,cy:yy,r:5,class:"adv-sample-beacon"}));
    }
  }return svg;
}
function enterpriseRaceLegend(model){
  return make("div",{className:"enterprise-race-legend"},model.lanes.map((lane,index)=>make("div",{className:"adv-lane-badge enterprise-race-lane-"+index},make("i",{"aria-hidden":"true"}),
    make("div",{},make("strong",{dir:"auto",title:lane.label},model.lanes.some(other=>other!==lane&&other.engine===lane.engine)?lane.label:enterpriseEngineName(lane.engine)),make("bdi",{},num(lane.points.at(-1).mbps,1)+" Mbps")))));
}

function advancedRace(job) {
  const model=advancedRaceModel(job,state.history.filter(entry=>entry.mode!=="managed"),enterpriseBenchMetric),live=model.live;
  const latest=model.latest?.data||{},primary=model.primary;
  const latestRows=model.ranked;
  const max=latestRows[0]?.points.at(-1).mbps||1;
  const status=live?tag(t("advRunning"),"warning"):tag(t(model.hasJob?"results":"advHistoric"));
  const value=(n,unit)=>Number.isFinite(n)?num(n,1)+" "+unit:"—";
  const stat=(key,n,unit,icon)=>make("div",{className:"adv-stat"},icon?glyph(icon):null,make("small",{},t(key)),make("strong",{dir:"ltr"},value(n,unit)));
  const measured=latestRows.map(r=>r.points.at(-1)),validRTT=measured.filter(p=>Number.isFinite(p.rtt)),validLoss=measured.filter(p=>Number.isFinite(p.loss));
  const average=rows=>rows.length?rows.reduce((s,n)=>s+n,0)/rows.length:null;
  const rankings=latestRows.length?make("div",{className:"adv-rank-list"},latestRows.map((lane,index)=>{
    const row=lane.points.at(-1);
    return make("div",{className:"adv-rank-row"},make("span",{className:"adv-rank-num enterprise-race-lane-"+Math.min(3,index)},make("i"),make("span",{className:"enterprise-rank-position"},num(index+1))),
      make("div",{className:"adv-rank-name"},make("strong",{dir:"auto",title:lane.label},latestRows.some(other=>other!==lane&&other.engine===lane.engine)?lane.label:enterpriseEngineName(lane.engine)),
        make("progress",{max:Math.max(1,max),value:row.mbps,"aria-label":lane.label+" Mbps"})),
      make("bdi",{dir:"ltr"},num(lane.latest?.mbps??lane.latestDownload,2)),
      make("bdi",{dir:"ltr"},num(lane.latest?.ul_mbps??lane.latestUpload,2)),make("small",{dir:"ltr"},value(lane.latest?.rtt??row.rtt,"ms")),make("small",{dir:"ltr",className:Number.isFinite(lane.latest?.loss??row.loss)&&(lane.latest?.loss??row.loss)<1?"enterprise-good-value":""},Number.isFinite(lane.latest?.loss??row.loss)?num(lane.latest?.loss??row.loss,2)+"%":"—"),make("small",{dir:"ltr",className:"enterprise-rank-jitter"},value(lane.latest?.jitter??row.jitter,"ms")));
  })):message(t("advNoSamples"));
  return make("article",{className:"card adv-bench-race"+(live?" bench-live":"")},
    make("header",{className:"adv-race-heading"},make("div",{},make("h2",{},t("enterpriseMeasuredThroughput")),make("p",{},t(live?"advSessionMeasured":model.hasJob?"advSessionResults":"advHistoricHint"))),
      make("div",{className:"enterprise-bench-direction",role:"group","aria-label":t("advDirection")},["rx","tx"].map(key=>button((key==="rx"?"↓ ":"↑ ")+t(key),{"aria-pressed":String(enterpriseBenchMetric===key),onclick:()=>{enterpriseBenchMetric=key;recentBench();}}))),status),
    make("div",{className:"adv-race-grid"},
      make("section",{className:"adv-race-plot"},advancedRaceCanvas(model),enterpriseRaceLegend(model),
        !model.lanes.length?make("div",{className:"adv-race-empty"},glyph("bench"),make("strong",{},t("advNoSamples")),make("small",{},t("advRaceEmptyHint"))):null),
      make("section",{className:"adv-active-test"},make("header",{className:"adv-active-head"},glyph("ring"),make("div",{},make("h3",{},t("advActiveTest")),make("strong",{className:"adv-engine",dir:"auto"},primary?primary[0]:"—")),
        model.latest?tag(t("benchState_"+model.latest.status),model.latest.status==="OK"?"good":"warning"):null),
        make("div",{className:"adv-active-metrics"},stat("rtt",latest.rtt,"ms"),stat("loss",latest.loss,"%"),stat("rx",latest.mbps,"Mbps"),stat("tx",latest.ul_mbps,"Mbps")),
        primary?make("div",{className:"adv-active-info"},make("div",{},glyph("tunnels"),make("small",{},t("advTransport")),make("bdi",{},primary[1]||"—")),make("div",{},glyph("balance"),make("small",{},t("advDirection")),make("bdi",{},primary[2]||"—")),make("div",{},glyph("statistics"),make("small",{},t("advObserved")),make("bdi",{},num(model.recordCount)))):null,
        model.hasJob&&job.board?make("div",{className:"adv-case-progress"},make("small",{},t("cases")+" · "+num(job.board.completed)+" / "+num(job.board.cases.length)),
          make("progress",{max:Math.max(1,job.board.cases.length),value:job.board.completed,"aria-label":t("complete")})):null,
        live?button(t("cancel"),{onclick:()=>cancelWorkflow(job)},"danger"):null),
      make("section",{className:"adv-rank"},make("h3",{},t(live||model.hasJob?"advLatestRanking":"advHistoricRanking")+" · Mbps"),
        make("div",{className:"adv-rank-header"},make("span",{},"#"),make("span",{},t("tunnels")),make("span",{className:"enterprise-rank-unit"},make("span",{className:"enterprise-rank-unit-long"},"↓ "+t("rx")+" (Mbps)"),make("span",{className:"enterprise-rank-unit-short"},"↓ DL")),make("span",{className:"enterprise-rank-unit"},make("span",{className:"enterprise-rank-unit-long"},"↑ "+t("tx")+" (Mbps)"),make("span",{className:"enterprise-rank-unit-short"},"↑ UL")),make("span",{},t("rtt")+" (ms)"),make("span",{},t("loss")+" (%)"),make("span",{className:"enterprise-rank-jitter"},t("jitter")+" (ms)")),rankings,
        make("h3",{className:"adv-comparison-title"},t("advComparison")),
        make("div",{className:"adv-comparison"},stat("advBestSample",measured[0]?.mbps,"Mbps","speed"),stat("advRatio",measured.length?measured[0].mbps/measured.at(-1).mbps:null,"×","layers"),
          stat("advAverageRTT",average(validRTT.map(x=>x.rtt)),"ms","tunnels"),stat("advAverageLoss",average(validLoss.map(x=>x.loss)),"%","watchdog")))),
    make("details",{className:"adv-race-note"},make("summary",{},t("enterpriseMeasurementNotes")),make("small",{},t("advRaceNote"))));
}

function benchmarkBoard(job) {
  const sections = [];
  if (job.stage === "balanceDiagnostics" && !job.diagnostics) {
    sections.push(message(t("balanceDiagnosticsRunning")));
  }
  if (job.diagnostics) {
    sections.push(make("details",{className:"workflow-note"},make("summary",{},t("balanceDiagnostics")),
      make("pre",{className:"tech-output",dir:"ltr"},job.diagnostics)));
  }
  if (job.board && !job.results?.length) {
    const {cases,rows,completed,index} = job.board;
    const route = cases[index];
    const current = rows[index];
    const live = make("div",{className:"bench-current","aria-live":"polite"},
      make("strong",{dir:"auto"},route ? joined(" / ",route[0],route[1]) : ""),
      route ? tag(t(route[2])) : null, current ? tag(t("benchState_" + current.status)) : null,
      current?.data?.carrierPort ? ltr(":" + current.data.carrierPort) : null);
    const matrix = table(["engine","transport","direction","status","throughput"].map(t),
      cases.map(([engine,transport,direction],n) => {
        const item = rows[n];
        return [ltr(engine),ltr(transport),t(direction),make("div",{},
          tag(t(item ? "benchState_" + item.status : "queue"),item?.status === "OK" ? "good" : ""),
          item?.data?.reason ? make("small",{className:"bench-reason"},tr(item.data.reason)) : null),
          ltr(rate(item?.data?.mbps) + " / " + rate(item?.data?.ul_mbps))];
      }));
    matrix.classList.add("bench-live-table");
    matrix.querySelectorAll("tbody tr")[index]?.setAttribute("aria-current","true");
    sections.push(make("h3",{},t("cases") + " · " + num(completed) + " / " + num(cases.length)),
      live, make("progress",{max:Math.max(1,cases.length),value:completed,"aria-label":t("complete")}),matrix);
  }
  if (job.results?.length) {
    if (job.flow === "coordinator" && job.results.some(r => r.partial)) sections.push(message(t("partialBench")));
    const comparison = comparisonRows(job.results,job.flow === "coordinator" || job.flow === "balance-auto",
      job.flow === "coordinator", job.flow === "balance-auto");
    if (job.flow === "balance-auto") {
      sections.push(make("details",{className:"workflow-note"},make("summary",{},t("results") + " · " + num(job.results.length)),comparison));
    } else sections.push(make("h3",{},t("results")),comparison);
  } else if (job.finished && job.board) {
    sections.push(message(t("testNoResult")));
  }
  return sections;
}

function comparisonRows(rows, comparison = false, deploy = false, ranked = false) {
  const max = Math.max(1,...rows.flatMap(row => [Number(row.mbps) || 0,Number(row.ul_mbps) || 0]));
  const bar = (value,sense) => make("div",{className:"bench-bar " + sense},
    make("progress",{max,value:Number.isFinite(value) ? Math.max(0,value) : 0,"aria-label":t(sense === "down" ? "rx" : "tx")}),
    make("strong",{dir:"ltr"},Number.isFinite(value) ? rate(value) + " Mbps" : "—"));
  const sorted = ranked || deploy ? rows : [...rows].sort((a,b) => (b.mbps || 0) - (a.mbps || 0));
  const passed = sorted.filter(row => ranked ? row.eligible === true : row.display_status === "OK" && (row.mbps > 0 || row.udp?.authenticated > 0));
  const best = deploy ? rows.find(row => row.winnerEligible === true) : passed[0];
  return make("div",{className:"compare-results"},
    comparison ? make("div",{className:"compare-summary"},
      make("div",{},make("small",{},t("testSuccess")),make("b",{},num(passed.length) + " / " + num(rows.length))),
      best ? make("div",{},make("small",{},t(ranked ? "balanceTop" : "testFastest")),make("b",{dir:"ltr"},joined(" / ",best.engine,best.transport)),
        make("span",{dir:"ltr"},best.mbps > 0 ? metricRate(best.mbps) : num(best.rtt,1) + " ms"),
        deploy ? button(t("testUseRoute"),{onclick:() => createFromBenchmark(best)},"primary") : null) : null) : null,
    make("div",{className:"compare-legend"},make("span",{},t("rx")),make("span",{},t("tx"))),
    sorted.map(row =>
      make("article",{className:"compare-row" + (comparison && row === best ? " fastest" : "")},
        make("div",{className:"compare-route"},
          make("strong",{},ltr(joined(" / ",row.engine,row.transport))),tag(row.display_status ? t("benchState_" + row.display_status) : "—",row.display_status === "OK" ? "good" : ""),
          row.direction ? tag(t(row.direction)) : null,
          ranked && row.eligible ? tag(t("balEligible"),"good") : null,
          make("small",{},[t("rtt") + " " + num(row.rtt,1) + " ms",t("jitter") + " " + num(row.jitter,1) + " ms",
             t("loss") + " " + num(row.loss,1) + "%"].join(" · ")),
          row.attempts ? make("small",{dir:"ltr"},"P95 " + num(row.p95,1) + " ms · " + joined("/",row.replies,row.attempts) + " · ×" + (row.rounds || 1)) : null,
          row.udp && row.mbps ? make("small",{dir:"ltr"},"UDP P95 " + num(row.udp.p95,1) + " ms · " + joined("/",row.udp.replies,row.udp.attempts)) : null,
          row.carrierPort ? make("small",{},t("balCarrierPort") + " " + row.carrierPort) : null,
          row.reason ? make("small",{},tr(row.reason)) : null),
        make("div",{className:"bench-bars"},bar(row.udp && !row.mbps ? null : row.mbps,"down"),
          bar(row.udp && !row.ul_mbps ? null : row.ul_mbps,"up")))));
}

function enterpriseDateLabel(raw){
  if(typeof raw!=="string")return "—";
  const parts=raw.match(/^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})(?::(\d{2}))?/);
  if(!parts)return raw;
  const [,y,m,d,h,minute,seconds]=parts;
  const date=new Date(Date.UTC(+y,+m-1,+d,+h,+minute,+(seconds||0)));
  if(!Number.isFinite(date.getTime()))return raw;
  return new Intl.DateTimeFormat(state.lang==="fa"?"fa-IR":"en-US",{timeZone:"UTC",month:"short",day:"numeric",year:"numeric",hour:"2-digit",minute:"2-digit",hour12:false}).format(date);
}
function enterpriseMeasuredIcon(data){
  const reported=data?.display_status||data?.status;
  const measured=Boolean(!data?.reason&&(reported==="OK"||[data?.mbps,data?.ul_mbps].some(x=>Number.isFinite(x)&&x>0)));
  return make("span",{className:"enterprise-history-state"+(measured?" good":""),title:t(measured?"enterpriseMeasured":"advNoSamples"),"aria-label":t(measured?"enterpriseMeasured":"advNoSamples")},glyph(measured?"check":"ring"));
}
function renderSpeedHistory() {
  const root=$("enterprise-speed-history");
  const history=state.history.filter(entry=>entry.mode==="managed").slice(0,12);
  root.replaceChildren(history.length?table(["",t("when"),t("enterpriseTarget"),t("rx"),t("tx"),t("rtt"),t("loss"),t("jitter")],
    history.map(entry=>{const m=entry.measurement||entry.winner||{};return [enterpriseMeasuredIcon(m),ltr(enterpriseDateLabel(entry.ts)),make("div",{className:"enterprise-history-target"},glyph("tunnels"),ltr(entry.foreign_ip||joined(" / ",m.engine,m.transport))),make("strong",{},ltr("↓ "+metricRate(m.mbps))),make("strong",{},ltr("↑ "+metricRate(m.ul_mbps))),ltr(Number.isFinite(m.rtt)?num(m.rtt,1)+" ms":"—"),make("span",{className:Number.isFinite(m.loss)&&m.loss<1?"enterprise-good-value":""},ltr(Number.isFinite(m.loss)?num(m.loss,2)+"%":"—")),ltr(Number.isFinite(m.jitter)?num(m.jitter,1)+" ms":"—")];})):message(t("noHistory")));
}
function enterpriseSpeedCeiling(max){
  if(!(max>0))return 10;
  const unit=Math.pow(10,Math.floor(Math.log10(max)))/10;
  return Math.max(10,Math.ceil(max/unit)*unit);
}
function renderSpeedMeter() {
  const job = state.job?.flow === "managed" ? state.job : null;
  const samples = job?.speed || [];
  const result = job?.results?.[0], row = job?.board?.rows?.[0];
  const saved=!job?state.history.find(entry=>entry.mode==="managed"):null;
  const savedResult=saved?.measurement||saved?.winner, final=result||savedResult;
  const down=samples.filter(item=>item.phase==="DOWNLOAD"&&Number.isFinite(item.mbps)&&item.mbps>=0);
  const up=samples.filter(item=>item.phase==="UPLOAD"&&Number.isFinite(item.mbps)&&item.mbps>=0);
  const values=[final?.mbps??down.at(-1)?.mbps??row?.data?.mbps,final?.ul_mbps??up.at(-1)?.mbps??row?.data?.ul_mbps];
  const maximum=Math.max(1,...values.filter(Number.isFinite),...samples.map(item=>item.mbps).filter(Number.isFinite));
  const ceiling=enterpriseSpeedCeiling(maximum);
  const comparable=state.history.filter(entry=>entry.mode==="managed").filter(entry=>{
    if(!saved||!entry||entry===saved)return false;
    const m=entry.measurement||entry.winner||{};
    return entry.foreign_ip===saved.foreign_ip&&m.engine===savedResult?.engine&&m.transport===savedResult?.transport;
  })[0];
  const previousResult=comparable?.measurement||comparable?.winner;
  const datum = (key,value,unit) => {
    const delta=enterprisePercentChange(value,previousResult?.[key]);
    return make("div",{},key==="loss"?make("span",{className:"enterprise-loss-symbol","aria-hidden":"true"},"%"):glyph("watchdog"),make("small",{},t(key)),make("div",{className:"enterprise-speed-metric-value"},make("strong",{dir:"ltr",className:key==="loss"&&Number.isFinite(value)&&value<1?"enterprise-good-value":""},Number.isFinite(value)?displayNumber(value,2)+" "+unit:"—"),Number.isFinite(delta)?make("small",{className:"enterprise-speed-delta"+(delta<=0?" good":""),title:t("enterprisePreviousTest"),dir:"ltr"},(delta>0?"+":"")+num(delta,1)+"%"):null));
  };
  const root = $("speed-meter");
  root.dataset.running=String(!!job&&!job.finished);
  const traces=[down,up], colors=["#ff7946","#56cfff"];
  const gauges=values.map((value,index)=>{
    const canvas=make("canvas",{"aria-hidden":"true",className:"speed-dial"});
    const frame=make("div",{className:"speed-display "+(index?"enterprise-speed-up":"enterprise-speed-down"),role:"img","aria-label":t(index?"tx":"rx")+": "+(Number.isFinite(value)?displayNumber(value,2)+" Mbps":"—")},canvas,
      make("div",{className:"speed-reading"},make("span",{className:"enterprise-speed-direction","aria-hidden":"true"},index?"↑":"↓"),make("span",{},t(index?"tx":"rx")),make("strong",{dir:"ltr"},displayNumber(value,2)),make("small",{},"Mbps")));
    return {canvas,frame,value,color:colors[index]};
  });
  const panels=traces.map((trace,index)=>{
    const canvas=make("canvas",{"aria-hidden":"true",className:"speed-trail"});
    const panel=make("div",{className:"card enterprise-speed-trace"},make("div",{className:"enterprise-speed-trace-header"},make("h3",{className:index?"enterprise-legend-rx":"enterprise-legend-tx"},t(index?"tx":"rx")+" (Mbps)"),make("div",{className:"enterprise-speed-trace-value"},make("strong",{dir:"ltr"},Number.isFinite(values[index])?displayNumber(values[index],2)+" Mbps":"—"),
      Number.isFinite(enterprisePercentChange(values[index],previousResult?.[index?"ul_mbps":"mbps"]))?make("span",{className:"enterprise-change-badge",title:t("enterprisePreviousTest")},num(enterprisePercentChange(values[index],previousResult?.[index?"ul_mbps":"mbps"]),1)+"%"):null)),canvas);
    canvas.addEventListener("pointermove",e=>{
      const ratio=(e.clientX-canvas.getBoundingClientRect().left)/Math.max(1,canvas.clientWidth);
      const point=trace.reduce((best,x)=>Math.abs(x.progress-ratio)<Math.abs((best?.progress??-10)-ratio)?x:best,null);
      if(point)canvas.title=rate(point.mbps)+" Mbps";
    });
    if(trace.length) {
      const measured=trace.filter(x=>!x.warming).map(x=>x.mbps);
      if(measured.length)panel.append(make("small",{className:"enterprise-speed-trace-summary"},t("measurePeak")+" "+rate(Math.max(...measured))+" Mbps · "+t("measureMean")+" "+rate(measured.reduce((a,b)=>a+b,0)/measured.length)+" Mbps"));
    } else panel.append(make("small",{},t("advNoSamples")));
    return {canvas,panel,trace,color:colors[index]};
  });
  const combined=make("canvas",{role:"img","aria-label":t("enterpriseMeasuredThroughput"),className:"enterprise-speed-combined-trail"});
  const combinedPanel=make("article",{className:"card enterprise-speed-combined"},make("div",{className:"enterprise-speed-combined-legend"},make("span",{className:"enterprise-legend-tx"},t("rx")),make("span",{className:"enterprise-legend-rx"},t("tx"))),combined,
    !samples.length?message(t("advNoSamples")):null);
  const status=job?(job.finished?(job.code===0||job.code==null&&result?t("enterpriseTestComplete"):t("results")):t("workflowActive")):saved?t("advHistoric"):t("advNoSamples");
  const date=saved?.ts,duration=job?.measurement?.mode==="timed"?job.measurement.duration:null;
  const statusGood=Boolean(saved||job?.finished&&job?.code===0||job&&!job.finished);
  const rerun=button([glyph("restart"),make("span",{},t("enterpriseRunAgain"))],{id:"enterprise-speed-rerun",disabled:$("speed-start").disabled||job&&!job.finished?"":null,onclick:()=>$("speed-start").click()});
  const exportResult=button([glyph("download"),t("exportCSV")],{disabled:final?null:"",onclick:()=>exportRows("kerov-speed-test",[[t("engine"),t("rx"),t("tx"),t("rtt"),t("loss"),t("jitter")],[final?.engine,final?.mbps,final?.ul_mbps,final?.rtt,final?.loss,final?.jitter]])});
  replace(root,make("div",{className:"card-heading enterprise-speed-result-head"},make("div",{className:"enterprise-speed-status"},make("span",{className:"enterprise-result-dot"+(statusGood?" good":"")}),make("h2",{},status),
    date?make("small",{},ltr(enterpriseDateLabel(date))):null,duration?make("small",{},t("enterpriseDuration")+": "+num(duration)+" s"):null),
    make("div",{className:"enterprise-speed-result-actions"},job&&!job.finished?button(t("cancel"),{onclick:()=>cancelWorkflow(job)},"danger"):rerun,exportResult)),
    make("div",{className:"enterprise-speed-gauges"},gauges.map(g=>g.frame)),
    samples.at(-1)?.warming&&!result?make("p",{className:"meter-warm"},t("measureWarming")):null,
    make("div",{className:"speed-metrics"},datum("rtt",final?.rtt??row?.data?.rtt,"ms"),datum("loss",final?.loss??row?.data?.loss,"%"),datum("jitter",final?.jitter??row?.data?.jitter,"ms")));
  $("enterprise-speed-traces").replaceChildren(...panels.map(p=>p.panel),combinedPanel);
  for(const g of gauges)drawSpeedDial(g.canvas,g.value,ceiling,g.color);
  for(const p of panels)drawSpeedTrail(p.canvas,p.trace,p.color,duration,ceiling);
  drawSpeedTrail(combined,down,colors[0],duration,ceiling,up,colors[1]);
  renderSpeedHistory();
}

function drawSpeedDial(canvas,speed,ceiling,color="#ff7946") {
  const mobile=mobileTopology(),W=410,H=mobile?225:280;
  canvas.width=W*3;canvas.height=H*3;
  const ctx=canvas.getContext("2d");ctx.scale(3,3);
  const cx=205,cy=mobile?177:176,r=mobile?139:151,reflectionY=mobile?208:255;
  const start=Math.PI*(mobile?.94:.85),span=Math.PI*(mobile?1.12:1.30),end=start+span;
  const known=Number.isFinite(speed)&&speed>=0,progress=known?Math.min(1,speed/ceiling):0;
  const light=document.documentElement.dataset.theme==="light",blue=color==="#56cfff";
  const bright=blue?"#c8f7ff":"#ffedb9",saturated=blue?"#00b8ed":"#ff641c",deep=blue?"#125c99":"#ae4219";
  const steel=light?"#becdd6":"#7b9fbb",black=light?"#c3d5e0":"#090f14";
  const linear=(stops,x=0,y=0,x2=0,y2=H)=>{
    const g=ctx.createLinearGradient(x,y,x2,y2);stops.forEach(([p,c])=>g.addColorStop(p,c));return g;
  };
  const radial=(stops,x=cx,y=cy,radius=r+25)=>{
    const g=ctx.createRadialGradient(x,y,0,x,y,radius)||ctx.createLinearGradient(x-radius,y,x+radius,y);
    stops.forEach(([p,c])=>g.addColorStop(p,c));return g;
  };
  const arc=(radius,width,stroke,from=start,to=end)=>{
    ctx.beginPath();ctx.arc(cx,cy,radius,from,to);ctx.lineWidth=width;ctx.strokeStyle=stroke;ctx.stroke();
  };
  const polar=(angle,radius)=>[cx+Math.cos(angle)*radius,cy+Math.sin(angle)*radius];
  const ellipse=(rx,ry,stroke,w)=>{ctx.beginPath();ctx.ellipse(cx,reflectionY,rx,ry,0,0,2*Math.PI);ctx.strokeStyle=stroke;ctx.lineWidth=w;ctx.stroke();};
  // Separate dimensional translucent plinth below the instrument; no raster art.
  if(!light){
    ctx.save();ctx.translate(cx,reflectionY);ctx.scale(1,.12);
    const pool=radial([[0,"#37d5ffb8"],[.17,"#0a92fa7d"],[.38,"#065caa65"],[.73,"#174d7930"],[1,"#16497600"]],0,0,197);
    ctx.beginPath();ctx.arc(0,0,196,0,2*Math.PI);ctx.fillStyle=pool;ctx.fill();ctx.restore();
    for(const [rx,ry,alpha] of [[200,17,.22],[191,13,.47],[178,11,.66],[155,8,.21]]){
      ctx.globalAlpha=alpha;ellipse(rx,ry,"#48cfff",.8);
    }
    ctx.globalAlpha=1;
    ctx.save();ctx.translate(cx,reflectionY+2);ctx.scale(1,.105);
    ctx.beginPath();ctx.arc(0,0,87,0,2*Math.PI);
    ctx.fillStyle=radial([[0,"#d7faffdf"],[.15,"#77d9ffbd"],[.40,"#38c8ff7a"],[1,"#31aaff00"]],0,0,87);
    ctx.fill();ctx.restore();
  }else{ellipse(178,10,"#6e9ebd66",1);}
  // Convex dark instrument face and finely chamfered metallic ring.
  ctx.beginPath();ctx.arc(cx,cy,r+18,start,end);ctx.lineTo(cx+Math.cos(end)*(r-1),cy+Math.sin(end)*(r-1));ctx.arc(cx,cy,r-1,end,start,true);ctx.closePath();
  ctx.fillStyle=radial([[0,black],[.73,black],[.84,light?"#dce8ee":"#102534"],[.95,light?"#91aebf":"#315778"],[1,steel]]);ctx.fill();
  const face=radial([[0,light?"#fafcff":"#0d161c"],[.58,light?"#e6edf2":"#090f14"],[.79,light?"#d4e4ee":"#07121a"],[.88,light?"#a4bbc8":"#152a3a"],[.97,light?"#c7d7e3":"#162938"],[1,light?"#9fb5c8":"#0a1a2a"]]);
  ctx.beginPath();ctx.arc(cx,cy,r-8,start,end);ctx.closePath();ctx.fillStyle=face;ctx.fill();
  const metal=linear([[0,"#9ebed8"],[.12,"#557a98"],[.25,"#445f77"],[.46,"#263e53"],[.70,"#142638"],[.87,"#31516b"],[1,"#111a22"]],80,0,325,H);
  const bezel=radial([[0,black],[.81,black],[.85,"#16334b"],[.87,"#5a7c9a"],[.88,"#bdd8ec"],[.89,"#557a98"],[.91,"#213a54"],[.95,"#3a6482"],[.98,"#9db9d6"],[1,"#263e53"]]);
  ctx.shadowColor=light?"#557c8b33":"#000";ctx.shadowBlur=10;
  arc(r+19,10,black);ctx.shadowBlur=0;
  arc(r+15,13,bezel);arc(r+18,5,metal);arc(r+22,.8,light?"#557f98":"#c7e2f5");arc(r+15.2,.65,light?"#557f98":"#81afd9");arc(r+12.4,1.1,light?"#a4bfce":"#071724");
  arc(r+9,3,metal);
  arc(r-10,4,light?"#9fb5c8":"#142b3b");
  arc(r-1,24,linear([[0,light?"#bacbd6":"#35536b"],[.54,light?"#bbcbd3":"#132a40"],[1,light?"#bccbd2":"#20354b"]]));
  arc(r+10.2,1.0,light?"#9fb6bf":"#7b9fbb");arc(r-12.5,1.1,light?"#8ca4b4":"#507a9a");
  if(progress>0){
    const to=start+span*progress;
    const tube=radial([[0,color],[.775,deep],[.797,saturated],[.825,color],[.855,saturated],[.877,color],[.9,bright],[.92,saturated],[.94,deep],[1,deep]]);
    ctx.shadowColor=color;ctx.shadowBlur=21;arc(r-1,24,tube,start,to);ctx.shadowBlur=0;
    arc(r+10.1,.95,bright,start,to);arc(r-12.1,.75,bright,start,to);arc(r+5.0,.6,"#fff8df65",start,to);
    // Specular upper reflection. Glows remain static when the measurement does.
    arc(r+20.4,.85,"#ffffff88",Math.max(start,Math.PI*1.12),Math.min(end,Math.PI*1.7));
  }
  ctx.lineCap="butt";
  for(let i=0;i<=60;i++){
    const a=start+span*i/60,major=i%6===0,mid=i%3===0,inside=polar(a,r-(major?18:mid?10:4)),outside=polar(a,r+8);
    ctx.beginPath();ctx.moveTo(...inside);ctx.lineTo(...outside);
    ctx.strokeStyle=i/60<=progress?(i%6===0?"#fffaf0":"#ffffffaa"):(light?"#6b8190":"#8ca8baaa");ctx.lineWidth=major?.9:mid?.65:.5;ctx.stroke();
    if(major){const [x,y]=polar(a,r-(mobile?-28:39));ctx.fillStyle=shade("--fg");ctx.font=(mobile?"600 13px":"560 13px")+" sans-serif";ctx.textAlign="center";ctx.textBaseline="middle";
      const val=displayNumber(ceiling*i/60,1);
      const tx=mobile?Math.max(20,Math.min(W-20,x)):x,ty=mobile?Math.max(9,y):y;ctx.fillText(val,tx,ty);}
  }
  // Pointer absent until a measured value exists.
  if(known){
    const a=start+span*progress,tip=polar(a,r+5),tail=polar(a,r-72),w=polar(a+.015,r-72),v=polar(a-.015,r-72);
    ctx.beginPath();ctx.moveTo(...v);ctx.lineTo(...tip);ctx.lineTo(...w);ctx.closePath();
    ctx.fillStyle=bright;ctx.shadowColor=color;ctx.shadowBlur=16;ctx.fill();ctx.shadowBlur=0;
    ctx.beginPath();ctx.moveTo(...tail);ctx.lineTo(...tip);ctx.lineWidth=2.3;ctx.strokeStyle=bright;ctx.shadowColor=color;ctx.shadowBlur=12;ctx.stroke();ctx.shadowBlur=0;
  }
}
function drawSpeedTrail(canvas,samples,color="#ff7946",duration=null,sharedMax=null,second=null,secondColor="#56cfff") {
  const mobile=Boolean(second),W=mobile?360:640,H=mobile?141:178;
  canvas.width=W*2;canvas.height=H*2;
  const ctx=canvas.getContext("2d");ctx.scale(2,2);
  const left=48,right=W-7,top=10,bottom=H-22;
  const valid=arr=>arr.filter(item=>Number.isFinite(item.progress)&&Number.isFinite(item.mbps)&&item.mbps>=0);
  const points=valid(samples),other=valid(second||[]);
  const max=sharedMax||enterpriseSpeedCeiling(Math.max(1,...points.map(item=>item.mbps),...other.map(item=>item.mbps)));
  const grid=shade("--chart-grid"),fg=shade("--fg");
  ctx.font=(mobile?"11":"12")+"px sans-serif";ctx.fillStyle=fg;ctx.strokeStyle=grid;ctx.lineWidth=.75;
  for(let i=0;i<=5;i++){
    const y=bottom-(bottom-top)*i/5;ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(right,y);ctx.stroke();ctx.textAlign="right";ctx.fillText(displayNumber(max*i/5,1),left-6,y+4);
  }
  for(let i=0;i<=5;i++){
    const x=left+(right-left)*i/5;ctx.beginPath();ctx.moveTo(x,top);ctx.lineTo(x,bottom);ctx.stroke();ctx.textAlign=i===0?"left":i===5?"right":"center";ctx.fillText(duration?displayNumber(duration*i/5,1)+"s":i*20+"%",x,H-5);
  }
  const draw=(pts,c)=>{
    if(!pts.length)return;
    const coords=pts.map(item=>[left+(right-left)*Math.min(1,Math.max(0,item.progress)),bottom-(bottom-top)*item.mbps/max]);
    const path=()=>{
      ctx.beginPath();ctx.moveTo(...coords[0]);
      for(let i=1;i<coords.length;i++){const [x0,y0]=coords[i-1],[x1,y1]=coords[i],mid=(x0+x1)/2;ctx.bezierCurveTo(mid,y0,mid,y1,x1,y1);}
    };
    if(coords.length===1){ctx.beginPath();ctx.arc(...coords[0],2.5,0,Math.PI*2);ctx.fillStyle=c;ctx.fill();return;}
    path();ctx.lineTo(coords.at(-1)[0],bottom);ctx.lineTo(coords[0][0],bottom);ctx.closePath();
    const fill=ctx.createLinearGradient(0,top,0,bottom);fill.addColorStop(0,c+"b4");fill.addColorStop(.48,c+"58");fill.addColorStop(1,c+"04");ctx.fillStyle=fill;ctx.fill();
    path();ctx.strokeStyle=c;ctx.lineWidth=2.6;ctx.shadowColor=c;ctx.shadowBlur=7;ctx.stroke();ctx.shadowBlur=0;ctx.strokeStyle="#ffffff55";ctx.lineWidth=.8;ctx.stroke();
  };
  draw(points,color);draw(other,secondColor);
}

Object.assign(translations, {
  statistics:["Statistics","آمار"], statisticsDesc:["Traffic analytics and engine performance.","تحلیل ترافیک و عملکرد هسته‌ها."],
  statsWindow:["Last two minutes of this session","دو دقیقهٔ اخیر این نشست"],
  speed:["Speed Test","تست سرعت"], speedDesc:["Measure point-to-point network performance.","اندازه‌گیری عملکرد شبکه بین دو نقطه."],
  "speed-peer":["Speed test peer","همتای تست سرعت"],
  speedPeerLink:["Pairing link","لینک تست سرعت"], speedPeerReadyStage:["Waiting for test","در انتظار تست"],
  speedPeerReady:["The speed-test peer is ready. Start the measurement on the other server.","همتای تست سرعت آماده است. تست را روی سرور مقابل شروع کن."],
  speedPeerGuide:["On the other server open Speed Test → Speed test peer, paste this link, then start the test here.","روی سرور مقابل به «تست سرعت ← همتای تست سرعت» برو، لینک را وارد کن و بعد تست را اینجا شروع کن."],
  "Paste the speed-test peer link:":["Paste the speed-test peer link","لینک همتای تست سرعت را وارد کن"],
  "Use the link generated by Speed Test for a managed tunnel.":["Use the link generated by Speed Test for a managed tunnel.","لینکی را وارد کن که در صفحهٔ تست سرعت برای یک تونل ساخته شده است."],
  "The selected tunnel is stopped or no longer supports speed testing.":["The selected tunnel is stopped or no longer supports speed testing.","تونل انتخاب‌شده متوقف است یا دیگر از تست سرعت پشتیبانی نمی‌کند."],
  workflowConflict:["{active} is running. To start {requested}, finish or stop the active operation first.","«{active}» در حال اجراست. برای شروع «{requested}»، اول عملیات فعال را تمام یا متوقف کن."],
  viewActiveWorkflow:["View active operation","نمایش عملیات فعال"],
  replaceActiveWorkflow:["Stop it and start this operation","توقف عملیات فعال و شروع همین عملیات"],
  workflowStillStopping:["The active operation is still stopping. Try again once it has stopped.","عملیات فعال هنوز در حال توقف است. بعد از توقف دوباره تلاش کن."],
  startSpeed:["Run speed test","شروع تست سرعت"], noSpeedTunnels:["No eligible running tunnels","تونل فعال سازگار پیدا نشد"],
  measureSettings:["Measurement","اندازه‌گیری"], measureDuration:["Duration per direction","مدت هر جهت"],
  measureStreams:["Concurrent TCP connections","اتصال‌های هم‌زمان TCP"], measureMode:["Test mode","حالت تست"],
  measureTimed:["Timed test","تست زمان‌دار"], measureClassic:["Classic peer-compatible test","تست کلاسیک برای همتای قدیمی"],
  measureHint:["Timed tests exclude the first quarter of each direction (up to 3 seconds). Update both peers first.","در تست زمان‌دار، یک‌چهارم اول هر جهت، حداکثر ۳ ثانیه، در نتیجه حساب نمی‌شود. ابتدا هر دو سرور را به‌روزرسانی کنید."],
  measureWarming:["TCP warm-up","گرم‌شدن TCP"], testConfigure:["Configure test","تنظیم تست"],
  testSteps:["Test stages","مراحل تست"], testMeasure:["Measure","اندازه‌گیری"],
  passHint:["Protected link passphrase (12–256 characters)","رمز لینک محافظت‌شده (۱۲ تا ۲۵۶ نویسه)"],
  badLink:["Check the protected link and passphrase.","رمز یا لینک محافظت‌شده اشتباه است."],
  sealLink:["Protect link","رمزگذاری لینک"],sealedReady:["Protected. Copy the link and send the passphrase separately.","لینک رمزگذاری شد. آن را کپی کنید و رمز را جداگانه بفرستید."],
  unsupportedBenchmark:["This result requires manual setup.","این نتیجه به تنظیم دستی نیاز دارد."],
  partialBench:["Incomplete benchmark. No winner selected.","آزمون ناتمام ماند. برنده انتخاب نشد."],
  testSuccess:["Passed paths","مسیرهای موفق"], testFastest:["Best verified result","بهترین نتیجهٔ تأییدشده"],
  testUseRoute:["Open tunnel wizard","باز کردن ویزارد ساخت"],
  peerGuide:["Copy this private link into Peer Agent on the other server, then start the test.","این لینک خصوصی را در بخش همتا روی سرور مقابل وارد کنید و سپس تست را شروع کنید."],
  testNoResult:["No complete measurements were returned.","نتیجهٔ کامل اندازه‌گیری دریافت نشد."], flow:["Command center","مرکز فرمان"],
  flowHint:["Tunnel status (active / stopped / failed)","وضعیت تونل‌ها (فعال / متوقف / خطا)"],
  visiblePaths:["Shown paths","مسیرهای نمایش‌داده‌شده"],
  panelNav:["Panel navigation","منوی پنل"], theme:["Switch light or dark theme","تغییر تم روشن و تیره"],
  pauseLive:["Pause live updates","توقف به‌روزرسانی زنده"], resumeLive:["Resume live updates","ادامهٔ به‌روزرسانی زنده"],
  livePaused:["Paused","متوقف"], confirmStop:["Stop this tunnel?","این تونل متوقف شود؟"],
  controlApplied:["Service action applied.","عملیات سرویس انجام شد."],
  createDesc:["Configure a Kerov tunnel step by step.","تونل Kerov را مرحله‌به‌مرحله تنظیم کنید."],
  wizardBasics:["Basics","تنظیمات اولیه"],wizardBasicsHint:["Define the tunnel identity, server role, and engine.","نام تونل، نقش سرور و هسته را مشخص کنید."],
  wizardPreview:["Route preview","پیش‌نمایش مسیر"],wizardDraft:["Draft","پیش‌نویس"],
  wizardPreviewHint:["Planned connection · not a live tunnel","مسیر پیشنهادی · تونل فعال نیست"],
  wizardInputSummary:["Configuration summary","خلاصهٔ تنظیمات"],wizardInputSummaryHint:["Review the entered values. Deployment verifies the connection.","مقادیر واردشده را بررسی کنید؛ اتصال هنگام راه‌اندازی تأیید می‌شود."],
  wizardProvided:["Provided","وارد شده"],wizardPending:["Pending","در انتظار"],
  wizardBasicsEntered:["Basics entered","تنظیمات اولیه وارد شده"],wizardNameHelp:["A unique name (letters, digits, _ or -; up to 32 characters).","نام یکتا (حروف، ارقام، _ یا -؛ حداکثر ۳۲ نویسه)."],
  wizardDirectionHint:["Choose which endpoint listens for the tunnel connection.","انتخاب کنید کدام سرور منتظر اتصال تونل بماند."],
  wizardEngineHint:["Transport-specific settings follow in the next steps.","تنظیمات ویژهٔ ترنسپورت در مراحل بعدی قرار دارند."],
  wizardDirectionReverse:["Iran listens · Peer connects","ایران شنونده · همتا متصل می‌شود"],wizardDirectionDirect:["Peer listens · Iran connects","همتا شنونده · ایران متصل می‌شود"],
  wizardDirectTunnel:["Direct tunnel","تونل مستقیم"],wizardReverseTunnel:["Reverse tunnel","تونل معکوس"],
  wizardDocumentation:["Documentation","راهنما"],wizardConcepts:["Tunnel concepts","مفاهیم تونل"],wizardConceptsHint:["Create a tunnel on the Iran server, then apply its pairing link on the foreign server.","تونل را در سرور ایران ایجاد و سپس لینک همگام‌سازی آن را در سرور خارج وارد کنید."],
  wizardDirectionGuide:["Direct vs. reverse tunnel","تونل مستقیم و معکوس"],wizardDirectionGuideHint:["Direct connects from Iran to the listening foreign server. Reverse connects from abroad to the listening Iran server.","در مستقیم، ایران به سرور خارج شنونده وصل می‌شود؛ در معکوس، خارج به ایران شنونده وصل می‌شود."],
  wizardEngineCompare:["Engine comparison","مقایسه هسته‌ها"],wizardEngineCompareHint:["Benchmark measures the supported engine and transport combinations before you choose a route.","بنچمارک ترکیب‌های هسته و ترنسپورت سازگار را پیش از انتخاب مسیر اندازه‌گیری می‌کند."],
  wizardSecurityHelp:["Security & pairing link","امنیت و لینک همگام‌سازی"],wizardSecurityHelpHint:["Do not share the private pairing link or access credentials. Import a link generated by your own server only.","لینک خصوصی همگام‌سازی یا اطلاعات ورود را منتشر نکنید. تنها لینک تولیدشده در سرور خود را وارد کنید."],
  wizardCancel:["Cancel","انصراف"],wizardAuth:["Access credentials","اطلاعات دسترسی"],wizardNoEngine:["No compatible engine is available for this direction.","هستهٔ سازگار با این جهت در دسترس نیست."],
  wizardRouteDirection:["Connection direction","جهت اتصال"],wizardLocalEndpoint:["Local endpoint","نقطهٔ اتصال محلی"],wizardPeerEndpoint:["Peer endpoint","نقطهٔ اتصال همتا"],wizardLocalCaption:["Local · Iran","محلی · ایران"],wizardPeerCaption:["Peer · Foreign","همتا · خارج"],wizardSelectedEngine:["Selected","انتخاب‌شده"],wizardEndpointPort:["Port","پورت"],wizardTransportDetails:["Security and forwarding settings are configured in the next steps.","تنظیمات امنیت و فوروارد در مراحل بعدی پیکربندی می‌شوند."],
  wizardSteps:["Tunnel setup steps","مراحل ساخت تونل"], wizardDestination:["Destination","مقصد"],
  wizardProtocol:["Engine & protocol","هسته و پروتکل"], wizardSecurity:["Security & ports","امنیت و پورت‌ها"],
  wizardFinish:["Review & create","بررسی و ساخت"], wizardImport:["Apply sync link","اعمال لینک همگام‌سازی"],
  wizardProtocolHelp:["Choose a Kerov transport. Open Benchmark to compare tested paths.","ترنسپورت Kerov را انتخاب کنید. برای مقایسهٔ مسیرها از بنچمارک استفاده کنید."],
  wizardNext:["Next","بعدی"], wizardPrevious:["Back","قبلی"],
  requestTimeout:["The server did not respond in time. Try again.","سرور به‌موقع پاسخ نداد. دوباره امتحان کنید."],
  lostWorkflow:["The previous workflow expired. You can try creating the tunnel again.","عملیات قبلی پایان یافته است. می‌توانید دوباره ساخت تانل را شروع کنید."],
  lostProgress:["Waiting for the server to report progress. You can cancel the job if needed.","در انتظار گزارش پیشرفت از سرور. در صورت نیاز عملیات را لغو کنید."],
  cancelActiveWork:["Cancel current operation","لغو عملیات فعال"],
  activeWorkBlocksCreate:["A benchmark or another operation is still running on this server.","بنچمارک یا عملیات دیگری هنوز روی سرور فعال است."],
  trafficToday:["Today","امروز"], trafficMonth:["This month","این ماه"], trafficTotal:["Observed total","کل ثبت‌شده"],
  noPeerReply:["No reply","بدون پاسخ"],
  "overal-smart":["Overal-Tun Smart Tunnel","تانل هوشمند Overal-Tun"],
  "overal-smartDesc":["Run the Overal-Tun advisor and build its recommended tunnel.","تحلیل مسیر با الگوریتم Overal-Tun و ساخت تونل پیشنهادی"],
  "Smart Tunnel server role":["Smart Tunnel server role","نقش سرور در تانل هوشمند"],
  "Smart Tunnel goal":["Smart Tunnel goal","هدف تانل هوشمند"],
  "Domain directed to Iran (optional)":["Domain directed to Iran (optional)","دامنهٔ متصل به ایران (اختیاری)"],
  "Create the recommended Overal-Tun tunnel?":["Create the recommended Overal-Tun tunnel?","تونل پیشنهادی Overal-Tun ساخته شود؟"],
  "direct-multi":["Direct-MultiTunnel","Direct-MultiTunnel"],
  "direct-multiDesc":["Install and manage local proxies by location.","نصب و مدیریت پراکسی محلی برای چند کشور"],
  directHint:["Proxies listen on this server at 127.0.0.1. Select a multi-location profile to start.",
              "پراکسی‌ها روی 127.0.0.1 همین سرور گوش می‌کنند. ابتدا یک حالت چندلوکیشنی نصب کنید."],
  directInstall:["Install profile","نصب حالت"],directOffline:["Use bundled dependencies only","نصب فقط از بسته‌های آفلاین"],
  directStartAll:["Start all added locations","شروع همهٔ لوکیشن‌های اضافه‌شده"],directStopAll:["Stop all added locations","توقف همهٔ لوکیشن‌های اضافه‌شده"],
  directAdd:["Start selected locations","راه‌اندازی لوکیشن‌های انتخاب‌شده"],directAll:["Select all locations","انتخاب همهٔ لوکیشن‌ها"],
  directHTTP:["Also enable HTTP for Psiphon","فعال‌سازی HTTP برای سایفون"],
  directNoRows:["No active configuration. Add a location below.","هنوز لوکیشنی تنظیم نشده است."],
  directUninstall:["Uninstall Direct-MultiTunnel","حذف کامل Direct-MultiTunnel"],
  directUninstallConfirm:["Remove Direct-MultiTunnel and purge the system Tor and GeoIP packages and Tor data?","Direct-MultiTunnel، بسته‌های سیستمی Tor و GeoIP و داده‌های Tor پاک شوند؟"],
  directRemoveConfirm:["Delete this location and its local data?","این لوکیشن و داده‌هایش پاک شوند؟"],
  directBusy:["Applying changes…","در حال اعمال تغییرات…"],
  "overal-usage":["Overal-Tun port usage","مصرف پورت‌های Overal-Tun"],
  "overal-studio":["Overal-Tun Studio","استودیوی Overal-Tun"],
  overalPeriod:["Usage period","دورهٔ مصرف"],overalLast7:["Last 7 days","۷ روز گذشته"],
  overalLast14:["Last 14 days","۱۴ روز گذشته"],overalUnique:["Unique TCP IPs","IPهای یکتای TCP"],
  overalDomain:["Certificate hostname","نام دامنهٔ گواهی"],overalShared:["Shared HTTPS port","پورت مشترک HTTPS"],
  overalACME:["Certificate setup","روش دریافت گواهی"],overalEmail:["Let's Encrypt email","ایمیل Let’s Encrypt"],
  overalProfile:["Speed profile","پروفایل سرعت"],overalMux:["TCP multiplexing","مالتی‌پلکس TCP"],
  overalFailover:["TLS/WSS watchdog","واچ‌داگ TLS/WSS"],overalIPLock:["IP Lock","قفل IP"],
  overalICMPLock:["Host-wide ICMP echo lock","قفل درخواست Echo در کل سرور"],
  overalDecoy:["Cover website","وب‌سایت پوششی"],overalShieldMode:["NFQUEUE mode","حالت NFQUEUE"],
  overalShieldHost:["NFQUEUE hostname","دامنهٔ NFQUEUE"],overalShieldTTL:["NFQUEUE TTL","TTL سپر NFQUEUE"],
  overalShieldChecksum:["Fake packet bad checksum","چک‌سام نامعتبر بستهٔ نمایشی"],
  overalRawCipher:["Raw cipher","رمز Raw"],overalRawAuth:["Raw authentication","احراز هویت Raw"],
  overalVerify:["Diagnostics","عیب‌یابی"],overalTune:["Apply server network profile","اعمال پروفایل شبکه روی سرور"],
  overalAutoLock:["Auto IP Lock","قفل خودکار IP"],overalUnlock:["Disable IP Lock","غیرفعال‌کردن قفل IP"],
  overalRenew:["Issue or renew certificate","صدور یا تمدید گواهی"],overalProbe:["Probe NFQUEUE","تست زندهٔ NFQUEUE"],
  overalRekey:["Rotate raw key","تعویض کلید Raw"],overalSimulation:["Simulated display","نمایش شبیه‌سازی‌شده"],
  overalMultiplier:["Speed multiplier","ضریب سرعت"],overalFloor:["Minimum speed in Mbps","کف سرعت برحسب Mbps"],
  overalPingMultiplier:["Ping multiplier","ضریب پینگ"],"Transports to analyze":["Transports to analyze","ترنسپورت‌های مورد آزمون"],
  overalReceived:["Received today","دریافت امروز"],overalSent:["Sent today","ارسال امروز"],
  overalConnections:["Open connections","اتصال‌های باز"],overalNoUsage:["No port counters available","هنوز آماری برای پورت‌ها ثبت نشده است"],
  "Overal-Tun speed profile":["Overal-Tun speed profile","پروفایل سرعت Overal-Tun"],
  "Enable TCP multiplexing?":["Enable TCP multiplexing?","فعال‌سازی TCP Mux"],
  "HTTPS cover website (optional)":["HTTPS cover website (optional)","وب‌سایت پوششی HTTPS (اختیاری)"],
  "Allowed peer IPv4 addresses (optional, comma-separated)":["Allowed peer IPv4 addresses (optional, comma-separated)","IPv4 همتاهای مجاز (اختیاری، جداشده با کاما)"],
  "Foreign SSH IPv4 address (optional)":["Foreign SSH IPv4 address (optional)","آدرس IPv4 سرور خارج برای SSH (اختیاری)"],
  "Foreign SSH port":["Foreign SSH port","پورت SSH سرور خارج"],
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
  rolesFilter:["Server role","نقش سرور"], trafficNoData:["Waiting for a tunnel counter. It may be unavailable on this host.","در انتظار شمارندهٔ تونل. ممکن است روی این سرور در دسترس نباشد."],
  trafficInterface:["Measured on the tunnel interface.","از روی رابط شبکهٔ تونل اندازه‌گیری می‌شود."],
  trafficCarrier:["Estimated from TCP carrier sockets.","برآورد از اتصال‌های TCP بین دو سرور."],
  trafficService:["IP traffic for the entire tunnel service, including forwarded connections.","ترافیک IP کل سرویس تونل، شامل اتصال‌های فورواردشده."],
  endpointCopy:["Copy endpoint","کپی آدرس اتصال"], errorDeployment:["Open the deployment details for the error.","جزئیات راه‌اندازی را برای دیدن خطا باز کنید."]
});

function controlField(label, input, icon=null) {
  return make("label",{className:"form-field"+(icon?" wizard-icon-field":"")},make("span",{},label),icon?make("div",{className:"wizard-input-icon"},glyph(icon),input):input);
}
function wizardField(label, options, value, name, onChange, fieldId = null) {
  const input = wizardChoices(options.map(([id,title]) => ({id,title})),{name,selected:[String(value)],
    change:event => onChange(event.target.value)});
  if (fieldId) input.dataset.field = fieldId;
  return make("fieldset",{className:"wizard-fieldset"},make("legend",{},label),input);
}
function formCard(title, ...body) {
  return make("article",{className:"card form-card"},make("h2",{},title),...body);
}
function formOptions(cards, selected, update, group) {
  return make("div",{className:"choice-grid",role:"group","aria-label":t(group)},cards.map(([id,title,description,icon]) =>
    make("button",{type:"button",className:"choice",title,"aria-pressed":String(selected === id),onclick:() => update(id)},
      make("span",{className:"choice-icon","aria-hidden":"true"},glyph(id)),
      make("span",{},make("strong",{},title),description ? make("small",{},description) : null))));
}
function creationData() {
  return {role:state.create.role, ...state.create.draft};
}
async function openCreation() {
  if (!$("creation-dialog").open) $("creation-dialog").show();
  const auth = state.authRevision;
  if (!state.catalog) {
    state.create.error = "";
    renderCreation();
    try {
      if (!state.catalogRequest) {
        const request = api("/api/tunnel-form").finally(() => {
          if (state.catalogRequest === request) state.catalogRequest = null;
        });
        state.catalogRequest = request;
      }
      const response = await state.catalogRequest;
      if (auth !== state.authRevision) return;
      state.catalog = response.directions;
      state.cachedServerIp = response.serverIp;
    } catch (error) {
      if (auth === state.authRevision && state.page === "create") state.create.error = error.message;
    }
  }
  if (auth !== state.authRevision || state.page !== "create") return;
  if (!state.create.draft.iranIp && state.cachedServerIp) state.create.draft.iranIp = state.cachedServerIp;
  if (state.catalog && state.createCandidate) {
    const row = benchmarkDraft(state.createCandidate);
    const engine = state.catalog[row.direction]?.find(item => item.id === row.engine);
    state.createCandidate = null;
    if (engine?.transports.some(item => item.id === row.transport)) {
      Object.assign(state.create.draft,{direction:row.direction,engine:row.engine,transport:row.transport,values:row.values});
      if (row.transport === "shabdiz-gre6" && Array.isArray(row.ipv6) && row.ipv6.length === 2) {
        [state.create.draft.iranIp,state.create.draft.foreignIp] = row.ipv6;
      }
    } else {
      state.create.error = t("unsupportedBenchmark");
      toast(state.create.error);
    }
  }
  renderCreation();
  if (state.catalog && state.create.step >= 2 && state.create.role === "iran" && !state.create.schema && !state.create.loading) loadSettings(true);
}
function normalizeWizardSelection(d) {
  const available=direction=>Array.isArray(state.catalog?.[direction])?state.catalog[direction].filter(item=>Array.isArray(item.transports)&&item.transports.length):[];
  const directions=["reverse","direct"].filter(direction=>available(direction).length>0);
  if(!directions.length)return null;
  if(!directions.includes(d.direction))d.direction=directions[0];
  const engines=available(d.direction);
  const engine=engines.find(item=>item.id===d.engine)||engines[0];
  d.engine=engine.id;
  if(!engine.transports.some(item=>item.id===d.transport))d.transport=engine.transports[0].id;
  return engine;
}
function chooseCreation(changes) {
  const c = state.create, d = c.draft;
  if (Object.hasOwn(changes,"role")) { if (c.role === changes.role) return; c.role = changes.role; }
  else {
    if (Object.entries(changes).every(([key,value]) => d[key] === value)) return;
    Object.assign(d,changes);
    normalizeWizardSelection(d);
    d.values = {};
    d.ports = [];
    c.schema = null;
  }
  c.error = "";
  c.revision++;
  c.loading = false;
  renderCreation();
  if (c.step >= 2 && c.role === "iran") loadSettings(true);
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
      draft.ports = draft.ports.slice(0,schema.ports.limit ?? 50).map(item => allowed.includes(item.proto) ? item : {...item,proto:allowed.at(-1)});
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
function wizardAddress(key, required = false, family, icon="topology") {
  const d = state.create.draft;
  const iran = key === "iranIp";
  const label=t(iran ? "endpointIr" : "endpointForeign");
  return controlField(required?make("span",{},label,make("b",{className:"enterprise-required","aria-hidden":"true"}," *")):label,
    make("input",{dir:"ltr",name:key,value:d[key],required:required ? "" : null,
      inputmode:"text",spellcheck:"false",placeholder:family === 6 ? (iran ? "2001:db8::1" : "2001:db8::2") : (iran ? "192.0.2.1" : "192.0.2.2"),
      oninput:event => {d[key] = event.target.value.trim();}}),icon);
}

function wizardChoiceCards(options, selected, update, group, compact=false) {
  return make("div",{className:"enterprise-choice-grid"+(compact?" compact":""),role:"group","aria-label":t(group)},options.map(([id,title,description])=>
    make("button",{type:"button",className:"choice enterprise-choice","data-wizard-choice":id,"aria-pressed":String(selected===id),title:description||title,"aria-label":description?title+" — "+description:title,onclick:()=>update(id)},
      make("span",{className:"enterprise-choice-radio","aria-hidden":"true"}),make("span",{},make("strong",{},title),description?make("small",{},description):null))));
}
function wizardSelect(id,label,options,selected,onchange,icon,selectedBadge=false) {
  const select=make("select",{id,name:id,required:"",onchange:event=>onchange(event.target.value)},options.map(([value,title])=>make("option",{value,selected:value===selected?"":null},title)));
  select.value=selected??"";
  const selectedTitle=options.find(([value])=>value===selected)?.[1];
  const face=selectedBadge?make("span",{className:"enterprise-selected-engine-face","aria-hidden":"true"},glyph(icon),
    make("bdi",{},shown(selectedTitle)),make("span",{className:"enterprise-selected-engine-badge"},t("wizardSelectedEngine")),
    advancedSVG("svg",{class:"enterprise-select-chevron",viewBox:"0 0 16 16",fill:"none",stroke:"currentColor","stroke-width":"1.8","stroke-linecap":"round","stroke-linejoin":"round"},[advancedSVG("path",{d:"m4 6 4 4 4-4"})])):null;
  return make("label",{className:"form-field enterprise-select-field"},make("span",{},label,make("b",{className:"enterprise-required","aria-hidden":"true"}," *")),
    make("span",{className:"enterprise-select-wrap"+(selectedBadge?" has-selected-engine":"")},selectedBadge?face:glyph(icon),select));
}
function wizardDestination(c) {
  const d=c.draft,engine=c.role==="iran"?normalizeWizardSelection(d):null;
  const modeChoices=[["reverse",t("wizardReverseTunnel"),t("wizardDirectionReverse")],["direct",t("wizardDirectTunnel"),t("wizardDirectionDirect")]]
    .filter(([id])=>state.catalog?.[id]?.some(item=>item.transports?.length));
  const engines=(state.catalog?.[d.direction]||[]).filter(item=>item.transports?.length);
  const nameInput=make("input",{dir:"ltr",name:"name",value:d.name,placeholder:"edge-tunnel",maxlength:32,required:"",pattern:"[A-Za-z0-9_\\-]{1,32}",oninput:event=>{d.name=event.target.value;}});
  const name=make("label",{className:"form-field enterprise-name-field"},make("span",{},t("tunnelName"),make("b",{className:"enterprise-required","aria-hidden":"true"}," *")),nameInput,
    make("small",{className:"enterprise-field-help"},t("wizardNameHelp")));
  return make("div",{className:"wizard-stack enterprise-basics"},
    make("div",{className:"enterprise-basics-heading"},make("h3",{},t("wizardBasics")),make("p",{className:"muted enterprise-basics-hint"},t("wizardBasicsHint"))),
    c.role==="iran"?name:null,
    make("div",{className:"enterprise-basics-role"},make("strong",{},t("roleSection"),make("b",{className:"enterprise-required","aria-hidden":"true"}," *")),
      wizardChoiceCards([["iran",t("iranRole"),t("iranDesc")],["foreign",t("foreignRole"),t("foreignDesc")]],c.role,role=>chooseCreation({role}),"roleSection",true)),
    c.role==="iran"?make("div",{className:"enterprise-basics-direction"},make("strong",{},t("direction"),make("b",{className:"enterprise-required","aria-hidden":"true"}," *")),
      wizardChoiceCards(modeChoices,d.direction,direction=>chooseCreation({direction}),"direction")):null,
    c.role==="iran"&&engine?make("div",{className:"enterprise-engine-fields enterprise-engine-full"},
      wizardSelect("wizard-engine-choice",t("engine"),engines.map(item=>[item.id,item.title]),d.engine,choice=>chooseCreation({engine:choice}),"topology",true),
      make("small",{className:"enterprise-field-help"},t("wizardEngineHint"))):c.role==="iran"?make("p",{className:"error",role:"alert"},t("wizardNoEngine")):null,
    c.role==="iran"?make("div",{className:"field-grid enterprise-endpoints"},wizardAddress("iranIp",true,undefined,null),wizardAddress("foreignIp",false,undefined,null)):null,
    c.role==="iran"&&engine?make("div",{className:"enterprise-engine-fields enterprise-transport-full"},
      wizardSelect("wizard-transport-choice",t("transport"),engine.transports.map(item=>[item.id,item.id.toUpperCase()]),d.transport,choice=>chooseCreation({transport:choice}),"layers"),
      make("small",{className:"enterprise-field-help"},t("wizardTransportDetails"))):null);
}

function wizardProtocols(c) {
  const d = c.draft;
  const engine=normalizeWizardSelection(d),engines=(state.catalog?.[d.direction]||[]).filter(item=>item.transports?.length);
  if(!engine)return make("p",{className:"error",role:"alert"},t("wizardNoEngine"));
  return make("div",{className:"wizard-stack"},
    make("h3",{},t("topology")),
    formOptions([["reverse",t("reverse"),t("wizardDirectionReverse"),"⇠"],
      ["direct",t("direct"),t("wizardDirectionDirect"),"⇢"]].filter(([id])=>state.catalog?.[id]?.some(item=>item.transports?.length)),
      d.direction,direction => chooseCreation({direction}),"direction"),
    make("div",{className:"wizard-guide"},
      make("div",{},make("strong",{},t("selectEngine")),make("p",{},t("wizardProtocolHelp"))),
      button(t("bench"),{onclick:() => navigate("bench")})),
    make("div",{className:"engine-pills",role:"group","aria-label":t("engine")},engines.map(item =>
      button(item.title,{"aria-pressed":String(d.engine === item.id),onclick:() => chooseCreation({engine:item.id})}))),
    make("div",{className:"protocol-grid",role:"group","aria-label":t("transport")},engine.transports.map(item =>
      make("button",{type:"button",className:"protocol-card","aria-pressed":String(d.transport === item.id),
        onclick:() => chooseCreation({transport:item.id})},
        make("strong",{dir:"ltr"},item.id),
        item.description ? make("small",{dir:"auto"},item.description) : null))));
}

// Exact decorative route artwork extracted from the approved design. No label,
// caption, data, or control is embedded. The diagram is an unconnected draft;
// all endpoint labels and direction indicators remain real DOM.
function renderWizardPreview(){
  const target=$("enterprise-wizard-preview"); if(!target||!state.create||!state.catalog)return;
  const c=state.create,d=c.draft,foreign=c.role==="foreign";
  const engine=state.catalog[d.direction]?.find(item=>item.id===d.engine);
  const presentValue=value=>typeof value==="string"&&value.trim().length>0;
  const nameOK=typeof d.name==="string"&&/^[A-Za-z0-9_-]{1,32}$/.test(d.name),iranOK=presentValue(d.iranIp),foreignOK=presentValue(d.foreignIp);
  const transportOK=!!engine?.transports.some(item=>item.id===d.transport);
  const basicsOK=!foreign&&nameOK&&iranOK&&transportOK;
  // The actual listening port is only known from a compatible selected schema.
  // Source-side ephemeral ports and yet-unconfigured peer ports are displayed as —.
  const carrierField=(c.schema?.fields||[]).find(field=>!field.secret&&/^(tunnel (?:listen )?port(?: between servers| on iran)?|faketcp tunnel port on foreign)$/i.test(field.id));
  const carrier=carrierField?Number(d.values[carrierField.id]??carrierField.value):NaN;
  const validPort=Number.isInteger(carrier)&&carrier>0&&carrier<=65535;
  const carrierSide=carrierField&&/ on iran$/i.test(carrierField.id)?"iran":carrierField&&/ on foreign$/i.test(carrierField.id)?"foreign":d.direction==="reverse"?"iran":"foreign";
  const endpointPort=side=>!foreign&&validPort&&carrierSide===side?String(carrier):"—";
  const label=(title,value,supplied,side)=>make("div",{className:"enterprise-route-end"},
    make("strong",{},make("i",{className:"enterprise-end-dot"+(supplied?" provided":""),"aria-hidden":"true"}),title),
    make("bdi",{dir:"ltr"},shown(value)),make("small",{className:"enterprise-route-port"},t("wizardEndpointPort")," ",make("bdi",{},endpointPort(side))));
  const caption=(title,value,supplied)=>make("div",{className:"enterprise-route-caption-item"},make("i",{className:supplied?"provided":"","aria-hidden":"true"}),make("strong",{},title),make("small",{},shown(value)));
  const arrowPath=d.direction==="reverse"?"M96 8H5m0 0 7-4M5 8l7 4":"M4 8H95m0 0-7-4m7 4-7 4";
  const arrow=side=>advancedSVG("svg",{class:`enterprise-route-direction-arrow ${side}`,viewBox:"0 0 100 16",preserveAspectRatio:"none",fill:"none",stroke:"currentColor","stroke-width":"1.45","stroke-linecap":"round","stroke-linejoin":"round","aria-hidden":"true"},[advancedSVG("path",{d:arrowPath})]);
  const localLabel=foreign?t("endpointIr"):t("wizardLocalEndpoint"),peerLabel=foreign?t("endpointForeign"):t("wizardPeerEndpoint");
  const diagram=make("div",{className:"enterprise-route-scene","data-draft-ready":String(!foreign&&iranOK&&foreignOK&&transportOK)},
    make("div",{className:"enterprise-route-endpoints"},label(localLabel,foreign?null:d.iranIp,!foreign&&iranOK,"iran"),label(peerLabel,foreign?null:d.foreignIp,!foreign&&foreignOK,"foreign")),
    make("div",{className:"enterprise-route-image-wrap"},
      make("img",{className:"enterprise-route-art enterprise-route-original-art",src:"/kerov-route-draft-exact.webp",width:"596",height:"193",alt:"",decoding:"async","aria-hidden":"true"}),
      advancedSVG("svg",{class:"ent-draft-optical-layer",viewBox:"0 0 596 193",preserveAspectRatio:"none","aria-hidden":"true"},[
        entOpticalSweep("M87 137 C104 112 124 120 153 123 S216 92 250 92 S309 119 342 110 S403 63 430 73 S480 102 518 102","ent-draft-sweep"),
        entOpticalSweep("M87 139 C104 117 124 125 153 128 S216 97 250 97 S309 124 342 115 S403 68 430 78 S480 106 518 105","ent-draft-sweep-secondary"),
        ...[[87,137],[518,102]].map(([cx,cy])=>advancedSVG("ellipse",{class:"ent-draft-dock-light",cx,cy,rx:14,ry:4.5}))
      ])),
    make("div",{className:"enterprise-route-caption"},caption(foreign?t("iranRole"):t("wizardLocalCaption"),foreign?null:d.iranIp,!foreign&&iranOK),
      make("div",{className:"enterprise-route-caption-item enterprise-route-transport"},make("i",{className:!foreign&&transportOK?"provided":"","aria-hidden":"true"}),
        make("strong",{"aria-label":t("transport")+" · "+t("wizardRouteDirection")+": "+(foreign?t("wizardPending"):t(d.direction))},!foreign&&transportOK?arrow("before"):null,t("transport"),!foreign&&transportOK?arrow("after"):null),
        make("small",{},foreign?t("wizardImport"):engine?.title??"—",!foreign&&transportOK?" / "+d.transport:"")),
      caption(foreign?t("foreignRole"):t("wizardPeerCaption"),foreign?null:d.foreignIp,!foreign&&foreignOK)));
  // The marks only confirm draft inputs and choices, not server-side or network validation.
  const row=(key,value,supplied)=>make("div",{className:"enterprise-validation-row"},make("span",{className:supplied?"enterprise-checked":"enterprise-pending","aria-label":t(supplied?"wizardProvided":"wizardPending")},supplied?glyph("check"):"·"),make("span",{},key),make("bdi",{},shown(value)));
  const secretFields=c.schema?.fields?.filter(field=>field.secret)||[];
  const secretProvided=secretFields.length>0&&secretFields.every(field=>presentValue(String(d.values[field.id]??field.value??"")));
  const explicitMappings=d.ports.filter(port=>Number.isInteger(Number(port.bind))&&Number(port.bind)>0&&Number(port.bind)<=65535&&Number.isInteger(Number(port.target))&&Number(port.target)>0&&Number(port.target)<=65535);
  const defaultMapping=d.ports.length===0&&c.schema?.ports?.default443===true;
  const mappingValue=explicitMappings.length===1&&d.ports.length===1?String(explicitMappings[0].bind)+" → "+String(explicitMappings[0].target):defaultMapping?"443 → 443":d.ports.length?num(explicitMappings.length)+" / "+num(d.ports.length):null;
  const rows=foreign ? [row(t("roleSection"),t("foreignRole"),true),row(t("link"),t(presentValue(d.link)?"wizardProvided":"wizardPending"),presentValue(d.link))] : [
    row(t("tunnelName"),d.name,nameOK),row(t("roleSection"),t("iranRole")+" · "+t(d.direction),transportOK),
    row(t("engine"),engine?engine.title+(transportOK?" / "+d.transport:""):null,transportOK),
    row(t("endpointIr"),d.iranIp,iranOK),row(t("endpointForeign"),d.foreignIp,foreignOK),
    row(t("forward"),mappingValue,defaultMapping||d.ports.length>0&&explicitMappings.length===d.ports.length),
    ...(secretFields.length?[row(t("wizardAuth"),t(secretProvided?"wizardProvided":"wizardPending"),secretProvided)]:[])];
  target.replaceChildren(make("header",{className:"enterprise-preview-heading"},make("div",{className:"enterprise-preview-heading-main"},glyph("topology"),make("div",{},make("h3",{},t("wizardPreview")),make("p",{className:"muted enterprise-preview-note"},t("wizardPreviewHint")))),tag(t(basicsOK?"wizardBasicsEntered":"wizardDraft"),basicsOK?"good":"")),
    diagram,make("section",{className:"enterprise-validation"},make("header",{className:"enterprise-validation-head"},make("span",{className:"enterprise-validation-icon"+(basicsOK?" good":""),"aria-hidden":"true"},glyph(basicsOK?"check":"settings")),make("div",{},make("h3",{},t("wizardInputSummary")),make("p",{className:"muted"},t("wizardInputSummaryHint")))),...rows));
}
function wizardGuideRail(){
  const help=[["wizardConcepts","wizardConceptsHint"],["wizardDirectionGuide","wizardDirectionGuideHint"],["wizardEngineCompare","wizardEngineCompareHint"],["wizardSecurityHelp","wizardSecurityHelpHint"]];
  return make("aside",{className:"enterprise-wizard-help","aria-label":t("wizardDocumentation")},
    make("h3",{},advancedSVG("svg",{viewBox:"0 0 24 24",class:"k-icon",fill:"none",stroke:"currentColor","stroke-width":"1.75","stroke-linecap":"round","stroke-linejoin":"round","aria-hidden":"true"},[advancedSVG("path",{d:"M12 5c-3-3-7-3-10-1v15c3-2 7-2 10 1 3-3 7-3 10-1V4c-3-2-7-2-10 1v15"})]),t("wizardDocumentation")),help.map(([title,hint])=>make("details",{},
      make("summary",{},t(title),advancedSVG("svg",{viewBox:"0 0 16 16",class:"enterprise-guide-arrow",fill:"none",stroke:"currentColor","stroke-width":"1.5","stroke-linecap":"round","stroke-linejoin":"round","aria-hidden":"true"},[advancedSVG("path",{d:"M3 13 13 3M5 3h8v8"})])),make("p",{},t(hint)),title==="wizardEngineCompare"?button(t("bench"),{onclick:()=>navigate("bench")}):null)));
}

function renderCreation() {
  const root = $("creation-root");
  if (state.page !== "create") return;
  const c = state.create, d = c.draft;
  if (!state.catalog) {
    root.replaceChildren(make("div",{className:"wizard-body enterprise-wizard-loading"},
      make("p",{className:c.error ? "error" : "muted"},c.error || t("waitSetup")),
      c.error ? button(t("setupRetry"),{onclick:openCreation}) : null));
    return;
  }
  const stages = c.role === "iran" ? ["wizardBasics","wizardProtocol","wizardSecurity","wizardFinish"]
                                   : ["wizardBasics","wizardImport"];
  const steps = make("ol",{className:"wizard-steps","aria-label":t("wizardSteps")},
    stages.map((label,i) => make("li",{className:i < c.step ? "done" : i === c.step ? "current" : "",
      "aria-current":i === c.step ? "step" : null},
        make("i",{"aria-hidden":"true"},i < c.step ? glyph("check") : num(i + 1)),make("span",{},t(label)))));
  const form = make("form",{id:"wizard-form",onsubmit:advanceCreation,oninput:renderWizardPreview,onchange:renderWizardPreview});
  const body = make("div",{className:"wizard-body"});
  if (c.step === 0) body.append(wizardDestination(c));
  else if (c.role === "foreign") body.append(make("div",{className:"wizard-stack"},
    make("h3",{},t("link")),controlField(t("link"),make("textarea",{dir:"ltr",required:"",rows:5,value:d.link,
      placeholder:"kerov://…",spellcheck:"false",oninput:event => {d.link = event.target.value;}})),
    passwordInput("import-pass"),make("p",{className:"muted"},t("trustedLink"))));
  else if (c.step === 1) body.append(wizardProtocols(c));
  else body.append(...present([make("div",{id:"dynamic-settings",className:"wizard-stack"}),
    c.step === 3 ? make("div",{id:"create-summary"}) : null]));
  body.append(make("div",{id:"deployment-result",className:"deployment-result"}));
  const preview=make("aside",{id:"enterprise-wizard-preview",className:"enterprise-wizard-preview","aria-label":t("wizardPreview")});
  // On narrow screens the old preview was entirely hidden. Keep the approved
  // desktop side panel, but expose a collapsible preview INSIDE the scrollable
  // form. Header/stepper/footer remain fixed even with the mobile keyboard.
  const mobilePreview=make("details",{id:"wizard-preview-mobile",className:"wizard-preview-mobile",hidden:"",open:c.previewOpen?"":null},
    make("summary",{},glyph("topology"),make("span",{},t("wizardPreview")),glyph("down")));
  mobilePreview.addEventListener("toggle",()=>{if(state.create===c)c.previewOpen=mobilePreview.open;});
  body.prepend(mobilePreview);
  form.append(body,preview,make("footer",{className:"wizard-footer"}));
  root.replaceChildren(make("div",{className:"enterprise-wizard-rail"},steps,wizardGuideRail()),form);
  syncWizardPreviewPlacement();
  renderSettings();
  renderCreationSummary();
  renderDeployment();
}

function syncWizardPreviewPlacement(){
  const form=$("wizard-form"),slot=$("wizard-preview-mobile"),preview=$("enterprise-wizard-preview");
  if(!form||!slot||!preview)return;
  const compact=typeof matchMedia==="function"&&matchMedia("(max-width:1079px)").matches;
  if(compact){
    slot.hidden=false;if(preview.parentNode!==slot)slot.append(preview);
  }else{
    if(preview.parentNode!==form)form.insertBefore(preview,form.querySelector(".wizard-footer"));
    slot.hidden=true;
  }
}
if(typeof matchMedia==="function")matchMedia("(max-width:1079px)").addEventListener?.("change",syncWizardPreviewPlacement);
function advanceCreation(event) {
  event.preventDefault();
  const c = state.create;
  const last = c.role === "iran" ? 3 : 1;
  if (c.step === last) {
    submitCreation(event);
    return;
  }
  if (c.role === "iran" && c.step === 2 && (!c.schema || c.loading || c.error)) return;
  c.step++;
  renderCreation();
  if (c.role === "iran" && c.step === 2 && !c.schema && !c.loading) loadSettings(true);
  $("wizard-form")?.querySelector("input,button,select")?.focus({preventScroll:true});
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
    target.replaceChildren(make("p",{className:"muted","aria-live":"polite"},t("waitSetup")));
    renderCreationSummary();
    return;
  }
  if (c.loading && target.childElementCount) {
    renderCreationSummary();
    return;
  }
  if (c.step === 3) {
    target.replaceChildren(schema.ports ? portSection(schema.ports) : make("p",{className:"muted"},t("noForward")));
    renderCreationSummary();
    return;
  }
  const inputs = schema.fields.map(field => {
    const value = workingValue(field), label = Object.hasOwn(translations, field.label) ? t(field.label) : tr(field.label);
    const attributes = {"data-field":field.id};
    if (field.type === "switch") {
      const input = make("input",{...attributes,type:"checkbox",onchange:event => {
        d.values[field.id] = event.target.checked; loadSettings(true);
      }});
      input.checked = Boolean(value);
      return make("label",{className:"switch-row"},make("span",{},label),input,make("i",{"aria-hidden":"true"}));
    }
    if (field.type === "select") {
      return wizardField(label,field.options.map(option => [option.id,tr(option.title)]),value,"create-" + field.id,
        choice => {d.values[field.id] = choice; loadSettings(true);},field.id);
    }
    return controlField(label,make("input",{...attributes,dir:"ltr",value,autocomplete:"off",
      type:field.secret ? "password" : field.type === "number" ? "number" : "text",
      required:field.required ? "" : null,placeholder:field.secret ? t("skip") : "",
      oninput:event => {d.values[field.id] = event.target.value;}}),/CIDR|IP|address/i.test(field.id)?"topology":/MTU/i.test(field.id)?"layers":/port/i.test(field.id)?"watchdog":field.secret?"settings":"cores");
  });
  replace(target,make("h3",{},t("wizardSecurity")),
    schema.requiresForeign || schema.ipVersion ? make("div",{className:"field-grid"},
      schema.ipVersion ? wizardAddress("iranIp",true,schema.ipVersion) : null,
      wizardAddress("foreignIp",schema.requiresForeign,schema.ipVersion)) : null,
    inputs.length ? make("div",{className:"field-grid"},inputs) : make("p",{className:"muted"},t("noSetup")));
  if (currentField) [...target.querySelectorAll("[data-field]")].find(element => element.dataset.field === currentField)?.focus();
  renderCreationSummary();
}
function portSection(settings) {
  const draft = state.create.draft;
  const rows = draft.ports;
  if (draft.balanceMember) {
    return formCard(t("balCreateMember"),make("p",{},t("balMemberPorts")));
  }
  const nextRow = () => ({bind:"",target:"",proto:settings.defaultProtocol || settings.protocols.at(-1)});
  return formCard(t("forward"),make("p",{className:"muted"},t(settings.default443 ? "defaultForward" : "noForward")),
    ...rows.map((row,index) => make("div",{className:"port-row"},
      controlField(t("entryPort"),make("input",{type:"number",min:1,max:65535,required:"",value:row.bind,dir:"ltr",
        oninput:event => {row.bind = event.target.value;}})),
      controlField(t("targetPort"),make("input",{type:"number",min:1,max:65535,required:"",value:row.target,dir:"ltr",
        oninput:event => {row.target = event.target.value;}})),
      wizardField(t("protocol"),settings.protocols.map(proto => [proto,proto.toUpperCase()]),row.proto,"port-protocol-" + index,
        protocol => {row.proto = protocol;}),
      button(glyph("close"),{"aria-label":t("removeMapping"),onclick:() => {rows.splice(index,1); renderSettings();}}))),
    ["brokennode","dagger","backhaul","ctunnel","paqet","rakhsh","overal"].includes(state.create.draft.engine) ?
      make("label",{className:"choice"},make("input",{type:"checkbox",checked:state.create.draft.remapPorts ? "" : null,
        onchange:event => {state.create.draft.remapPorts = event.target.checked;}}),t("remapLocalPorts")) : null,
    button("+ " + t("addMapping"),{disabled:rows.length >= (settings.limit ?? 50) ? "" : null,onclick:() => {
      rows.push(nextRow()); renderSettings();
      $("dynamic-settings").querySelectorAll(".port-row input[type=number]")[2 * (rows.length - 1)]?.focus();
    }}));
}
function renderCreationSummary() {
  renderWizardPreview();
  const footer = $("wizard-form")?.querySelector(".wizard-footer"), summary = $("create-summary");
  if (!footer) return;
  const c = state.create, d = c.draft;
  const finishedStep = c.step === (c.role === "iran" ? 3 : 1);
  const job = state.job;
  const complete = job?.flow === "provision" && job.finished && job.code === 0;
  const locked = c.submitting || (job && !job.finished && finishedStep) || (c.role === "iran" &&
    (!state.catalog?.[d.direction]?.some(item=>item.id===d.engine&&item.transports?.some(transport=>transport.id===d.transport)) ||
    c.step >= 2 && (!c.schema || c.loading || c.error)));
  if (summary) {
    const content = [[t("roleSection"),t(c.role + "Role")],[t("name"),d.name],
      [t("direction"),t(d.direction)],[t("engine"),state.catalog[d.direction].find(item => item.id === d.engine)?.title],
      [t("transport"),d.transport]];
    summary.replaceChildren(make("div",{className:"wizard-review"},make("h3",{},t("summary")),
      make("dl",{className:"detail-list"},content.map(([key,value]) =>
        make("div",{},make("dt",{},key),make("dd",{},make("bdi",{},value || "—")))))));
  }
  const busyJob = finishedStep && job && !job.finished;
  replace(footer,
    c.step > 0 && !complete ? button(t("wizardPrevious"),{onclick:() => {c.step--;renderCreation();}}) :
      button([make("span",{className:"enterprise-cancel-desktop"},t("wizardCancel")),make("span",{className:"enterprise-cancel-mobile"},t("wizardPrevious"))],{"aria-label":t("wizardCancel"),onclick:() => navigate(state.createFrom || "overview")}),
    busyJob ? button(t("cancelActiveWork"),{onclick:() => cancelWorkflow(job)},"danger") : null,
    complete && finishedStep ? button(t("create"),{onclick:() => {
      state.job = null;
      state.create = newCreation();
      openCreation();
    }},"primary") : make("button",{type:"submit",className:"button primary",disabled:locked ? "" : null},
      t(finishedStep ? (c.role === "iran" ? "launch" : "applyLink") : "wizardNext"),finishedStep?null:glyph("direct")));
}

async function submitCreation(event) {
  event.preventDefault();
  const c = state.create;
  if ((state.job && !state.job.finished) || c.submitting || (c.role === "iran" && (!c.schema || c.loading))) return;
  const data = creationData();
  if (data.balanceMember === true && data.role === "iran") data.ports = [];
  data.link = data.link.replace(/\s+/g,"");
  if (data.role === "iran") data.values = Object.fromEntries(c.schema.fields.map(field => [field.id,workingValue(field)]));
  c.submitting = true;
  renderCreationSummary();
  try {
    if (data.role === "foreign") data.link = await unsealLink(data.link,$("import-pass"));
    const {id} = await api("/api/provision",data);
    if (state.create !== c) return;
    c.resultError = "";
    readExistingJob({id,flow:"provision"});
    renderDeployment();
    $("deployment-result")?.scrollIntoView?.({block:"nearest"});
  } catch (error) {
    c.resultError = error.message;
    if (error.status === 409 || !error.status) {
      const current = await api("/api/jobs/active").catch(() => null);
      if (current?.job && state.create === c) readExistingJob(current.job);
    }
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
  const other = state.job && !state.job.finished && state.job.flow !== "provision";
  if (!job && !state.create.resultError && !other) { root.replaceChildren(); return; }
  const errors = state.create.resultError || job?.lastError;
  root.replaceChildren(formCard(t("deployResult"),
    job ? make("div",{className:"inline-actions"},tag(t(job.finished ? job.code ? "workflowError" : "workflowDone" : "workflowActive"),
      job.finished && job.code ? "bad" : "good"),job.deployed ? make("strong",{},ltr(job.deployed.name)) : null) : null,
    errors ? make("p",{className:"error",role:"alert"},tr(errors)) : null,
    other ? make("p",{className:"muted"},t("activeWorkBlocksCreate")) : null,
    ...(job?.links || []).filter(item => item.type === "link").map(item => copyLink(item.value,"link")),
    job?.finished ? button(t("resultsReceiver"),{onclick:() => navigate("tunnels")}) : null));
}
function benchmarkDraft(row) {
  const values = {};
  let transport = row.transport;
  if (row.engine === "paqet") {
    values["KCP Mode"] = transport;
    transport = "kcp";
  } else if (transport.startsWith("tun/")) {
    const profile = transport.slice(4);
    if (row.engine === "dagger") values["TUN IPX profile"] = profile;
    if (row.engine === "backhaul") {
      values["TUN Encapsulation"] = profile.startsWith("ipx-") ? "ipx" : "tcp";
      if (profile.startsWith("ipx-")) values["IPX Profile"] = profile.slice(4);
    }
    transport = "tun";
  }
  return {...row,transport,values};
}

function createFromBenchmark(row) {
  state.create = newCreation();
  state.createCandidate = row;
  navigate("create");
}

function newCreation() {
  return {role:"iran",step:0,schema:null,loading:false,revision:0,error:"",submitting:false,resultError:"",
    draft:{direction:"reverse",engine:"dagger",transport:"tcp",name:"",iranIp:"",foreignIp:"",link:"",values:{},ports:[]}};
}

Object.assign(translations, {
  balCreateMember:["Create member tunnel","ساخت تونل برای گروه فعال"],
  balMemberPorts:["Kerov will choose free internal ports and use the group's existing public port and destination. Apply the link on the exit and then add the member.","Kerov پورت‌های داخلی آزاد را انتخاب می‌کند و از همان پورت عمومی و مقصد گروه استفاده می‌کند. لینک را در خروجی وارد کنید و سپس عضو را اضافه کنید."],
  settings:["Settings","تنظیمات"],
  settingsDesc:["Manage access, authentication, audit, backup, and system updates.","مدیریت دسترسی، احراز هویت، گزارش، پشتیبان و به‌روزرسانی سیستم."],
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

Object.assign(translations, {
  wizardPickCount:["{count} selected · select {min}–{max}","{count} انتخاب شده · بین {min} تا {max} مورد انتخاب کن"],
  customDirection:["Direction","جهت تونل"], customCores:["Cores","هسته‌ها"], customTransports:["Transports","ترنسپورت‌ها"],
  "Custom benchmark direction":["Custom benchmark direction","جهت آزمون سفارشی"],
  "Select benchmark cores":["Select benchmark cores","انتخاب هسته‌های آزمون"],
  "Custom benchmark transports":["Custom benchmark transports","ترنسپورت‌های آزمون سفارشی"],
  "Select benchmark transports":["Select benchmark transports","انتخاب ترنسپورت‌های آزمون"],
  "Direct and Reverse":["Direct and Reverse","دایرکت و ریورس"],
  "All matching transports":["All matching transports","تمام ترنسپورت‌های مطابق انتخاب"],
  "Choose transports":["Choose transports","انتخاب ترنسپورت‌ها"],
  "Select balancing members":["Select balancing members","انتخاب مسیرهای گروه"],
  "Automatic · best five":["Automatic · best five","خودکار · پنج مسیر برتر"],
  "Manual · choose paths":["Manual · choose paths","دستی · انتخاب مسیرها"],
  "Select responding paths":["Select responding paths","انتخاب مسیرهای پاسخ‌دهنده"],
  balanceDestinationReady:["Exit destination accepting TCP","سرویس مقصد اتصال TCP می‌پذیرد"],
  balanceDestinationWaiting:["Tunnels are up. Waiting for the exit service","تونل‌ها برقرارند. در انتظار سرویس مقصد"],
  balanceDestinationChecking:["Checking the exit destination","در حال بررسی سرویس مقصد"],
  balance:["Load balancing","توزیع بار"],
  balanceDesc:["Distribute new TCP connections and UDP flows across selected tunnels.","اتصال‌های جدید TCP و جریان‌های UDP را بین تونل‌های انتخابی پخش کنید."],
  balGroup:["TCP / UDP balancing group","گروه توزیع بار TCP و UDP"],
  remapLocalPorts:["Assign a free internal port if the requested local port is occupied","اگر پورت محلی اشغال بود، خودکار پورت داخلی آزاد انتخاب شود"],
  balAutomatic:["Return to automatic selection","بازگشت به انتخاب خودکار"],
  balManualActive:["Manual path","مسیر انتخاب‌شدهٔ دستی"],
  balLogs:["Balancing logs","لاگ‌های توزیع بار"],
  balRotationSeconds:["Maximum seconds before rotation (0 = off)","حداکثر زمان تا چرخش به ثانیه (صفر = خاموش)"],
  balOptionalProbe:["A key is required only if using a dedicated probe forward.","کلید فقط برای فوروارد اختصاصی تست لازم است."],
  balNoProbe:["Local listener only","فقط بررسی پورت محلی"],
  balLastUDP:["Latest UDP flow","مسیر آخرین جریان UDP"],
  balPreferredUDP:["Preferred UDP path","مسیر ترجیحی UDP"],
  balUDPActive:["Active UDP flows","جریان‌های فعال UDP"],
  balUDPAssigned:["Total UDP flows","کل جریان‌های واگذارشدهٔ UDP"],
  balUDPDrop:["Dropped UDP requests","درخواست‌های UDP ردشده"],
  balReason_local_only:["Local listener detected; peer is unverified","پورت محلی فعال است، مسیر تا مقصد تأیید نشده"],
  balReason_udp_timeout:["No authenticated UDP reply","پاسخ معتبر UDP دریافت نشد"],
  balReason_ready:["Authenticated probe","تست معتبر تا مقصد"],
  "balance-auto":["Test and create a new group","آزمون و ساخت گروه تازه"],
  "balance-join":["Join from the exit server","پیوستن از سرور خارج"],
  "balance-autoDesc":["Tests the supported forwarding modes, including Overal-Tun. The five highest-scoring healthy paths (or up to eight chosen manually) share one public TCP and/or UDP port.","حالت‌های فوروارد سازگار از جمله Overal-Tun تست می‌شوند. تا پنج مسیر برتر خودکار انتخاب می‌شوند یا مسیرها را دستی انتخاب کن."],
  "balance-joinDesc":["On the exit server open Load Balancing → Join automatic group and paste this private link.","روی سرور خارج وارد توزیع بار ← پیوستن به گروه خودکار شوید و این لینک خصوصی را بچسبانید."],
  balanceAutoStart:["Start on entry server","شروع روی سرور ورودی"], balanceJoinStart:["Join on exit server","پیوستن روی سرور خارج"],
  balanceInstall:["Install on both servers","ساخت روی هر دو سرور"], balanceVerify:["Verify paths","بررسی تونل‌های ساخته‌شده"],
  balanceDiagnostics:["Full C-Tunnel diagnostics","آزمون کامل C-Tunnel"],
  balanceDiagnosticsRunning:["Running C-Tunnel's native raw, FRP and transport diagnostics. Route selection resumes after it completes.","آزمون خام، FRP و ترنسپورت‌های C-Tunnel در حال اجراست. بعد از پایان، انتخاب مسیر ادامه پیدا می‌کند."],
  balUsableRoutes:["Ready / configured paths","مسیر آماده / تنظیم‌شده"],
  balCollecting:["Waiting for a fresh group status sample.","در انتظار وضعیت تازهٔ گروه."],
  ports:["Edit inbound port","ویرایش پورت ورودی"],
  editInboundPort:["Public inbound port","پورت عمومی ورودی"],
  editInboundHelp:["Edit the port users connect to. The destination port stays the same.","پورت اتصال کاربران را تغییر بده. پورت سرویس مقصد ثابت می‌ماند."],
  saveInboundPort:["Save port","ذخیرهٔ پورت"],
  inboundPortSaved:["Public port updated.","پورت ورودی تغییر کرد."],
  edit:["Edit tunnel","ویرایش تونل"],
  tunnelEditHint:["Edit the current tunnel configuration, then save and apply the updated link on the other server if shared settings changed.",
    "تنظیمات تونل را ویرایش کن. اگر تنظیم مشترک عوض شد، لینک جدید را روی همین تونل در سرور مقابل اعمال کن."],
  editInvalidJSON:["Enter a valid JSON configuration.","تنظیمات را با قالب معتبر JSON وارد کن."],
  editAdvancedJSON:["All settings · JSON","همهٔ تنظیمات · JSON"],
  editCarrierPort:["Carrier port","پورت ارتباط بین دو سرور"],
  editWireGuardPort:["WireGuard port","پورت WireGuard"],
  editSocksPort:["SOCKS5 port","پورت SOCKS5"],
  editApiPort:["API port","پورت API"],
  editMTU:["MTU","MTU"],
  editSecret:["Shared credential","کلید مشترک"],
  newSyncLink:["Updated sync link","لینک همگام‌سازی جدید"],
  applyUpdatedLink:["Apply an updated sync link","اعمال لینک همگام‌سازی جدید"],
  updatedSyncHint:["On the other server, open the same tunnel → Edit tunnel → Apply an updated sync link.",
    "در سرور مقابل همین تونل را باز کن و از «ویرایش تونل ← اعمال لینک همگام‌سازی جدید» استفاده کن."],
  editBalance:["Edit group and members","ویرایش گروه و تونل‌های انتخابی"],
  editProbe:["Edit exit responder","ویرایش پاسخ‌دهندهٔ سرور خارج"],
  checkDestinationEdit:["Check exit TCP service","صحت اتصال TCP به سرویس خارج بررسی شود"],
  keepProbeKey:["Leave blank to keep the current key","برای نگه‌داشتن کلید فعلی خالی بگذار"],
  editProbeTarget:["Exit service port (optional)","پورت سرویس مقصد در خارج (اختیاری)"],
  portRestartConfirm:["Apply the new port? Active connections on this listener may disconnect.","پورت جدید اعمال شود؟ اتصال‌های فعال این ورودی ممکن است قطع شوند."],
  balStatusUnavailable:["Live status is temporarily unavailable. Retrying…","وضعیت زنده فعلاً در دسترس نیست. در حال تلاش مجدد…"],
  balRunningActions:["Routing policy and group members","سیاست توزیع و اعضای گروه"],
  balEligible:["Eligible for this group","قابل انتخاب برای این گروه"],
  balCarrierPort:["Tested carrier port","پورت ارتباطی تست‌شده"],
  "Carrier port base (0 reuses tested ports)":["Carrier port base (0 reuses tested ports)","پورت پایهٔ ارتباط بین دو سرور. صفر یعنی استفاده از پورت‌های تست‌شده"],
  "Destination service port on the exit server":["Destination service port on the exit server","پورت سرویس مقصد روی سرور خارج"],
  "Destination unavailable":["Destination unavailable","سرویس مقصد در دسترس نیست"],
  retry:["Check the destination again","بررسی دوبارهٔ مقصد"], wait:["Install and wait for the service","ساخت تونل و انتظار برای سرویس مقصد"],
  "Start with only the verified routes?":["Start with only the verified routes?","گروه فقط با مسیرهای تأییدشده شروع شود؟"],
  "Run the full C-Tunnel diagnostic suite (includes raw and FRP transports)?":["Run the full C-Tunnel diagnostic suite (includes raw and FRP transports)?","آزمون کامل C-Tunnel، شامل حالت‌های خام و FRP، اجرا شود؟"],
  "Installing selected routes on both servers.":["Installing selected routes on both servers.","مسیرهای انتخاب‌شده روی هر دو سرور در حال ساخت هستند."],
  "Checking the permanent routes.":["Checking the permanent routes.","در حال آزمون مسیرهای ساخته‌شده."],
  "Some selected routes failed.":["Some selected routes failed.","بعضی مسیرهای انتخاب‌شده در آزمون نهایی ناموفق بودند."],
  "Using saved results for this server pair.":["Using saved results for this server pair.","نتایج ذخیره‌شدهٔ این جفت‌سرور استفاده می‌شود."],
  "Each permanent route will be verified before activation.":["Each permanent route will be verified before activation.","هر تونل پیش از فعال شدن دوباره بررسی می‌شود."],
  "Exit routes and probe are running.":["Exit routes and probe are running.","مسیرها و پاسخ‌دهنده روی سرور خارج اجرا شده‌اند."],
  "Load balancing active.":["Load balancing active.","توزیع بار فعال است."],
  "Testing the running tunnel through its existing group probe.":["Testing the running tunnel through its existing group probe.","تست روی همین تونلِ فعال با پاسخ‌دهندهٔ گروه در حال اجراست."],
  "Group installed. Waiting for the exit TCP service.":["Group installed. Waiting for the exit TCP service.","گروه نصب شد و منتظر سرویس TCP روی سرور خارج است."],
  "benchState_OK":["Passed","موفق"], "benchState_UNSTABLE":["Unstable","ناپایدار"],
  "benchState_NO ECHO":["No response","بدون پاسخ"], "benchState_START FAIL":["Startup failed","خطا در اجرا"],
  "benchState_SKIPPED":["Skipped","رد شد"], "benchState_TCP ONLY":["TCP only","فقط TCP"], "benchState_UDP ONLY":["UDP only","فقط UDP"],
  "benchState_SETUP":["Starting tunnel","راه‌اندازی تونل"],
  "benchState_RETRY":["Trying another carrier port","آزمون دوباره روی پورت دیگر"],
  "benchState_WAITING ECHO":["Waiting for peer","در انتظار پاسخ سرور مقابل"],
  "benchState_ECHO":["Measuring latency","اندازه‌گیری تأخیر"], "benchState_UDP ECHO":["Checking UDP","آزمون UDP"],
  "benchState_DOWNLOAD":["Downloading","در حال دانلود"], "benchState_UPLOAD":["Uploading","در حال آپلود"],
  balancePair:["Pair servers","اتصال دو سرور"],
  balancePairHint:["Paste the link in the exit-server step. Allow the TCP pairing port on entry and TCP/UDP 49200–49263 between the servers for testing and default installation.","لینک را در مرحلهٔ پیوستن روی سرور خارج وارد کن. پورت TCP جفت‌سازی روی ورودی و بازهٔ TCP/UDP 49200 تا 49263 برای تست و نصب پیش‌فرض بین دو سرور باید در دسترس باشد."],
  balanceTop:["Highest-scoring path","مسیر با بالاترین امتیاز"],
  balanceManual:["Use existing tunnels","گروه دستی با تونل‌های موجود"],
  "Entry server public IPv4":["Entry server public IPv4","IPv4 عمومی سرور ورودی"],
  "Temporary pairing TCP port":["Temporary pairing TCP port","پورت موقت TCP برای اتصال دو سرور"],
  "First tunnel carrier port":["First tunnel carrier port","پورت اولین تانل بین دو سرور"],
  "Public inbound TCP port":["Public inbound TCP port","پورت ورودی عمومی TCP"],
  "Destination service TCP port":["Destination service TCP port","پورت TCP سرویس مقصد"],
  "Balancing strategy (balanced, best, or rotation)":["Balancing strategy","روش توزیع بار"],
  "Rotate after traffic in GB":["Rotate after traffic in GB","چرخش پس از این حجم ترافیک (GB)"],
  rotation:["Rotate by traffic","چرخش بر اساس حجم"],
  balanced:["Weighted balance","توزیع وزن‌دار"],
  best:["Best path","بهترین مسیر"],
  balCustomize:["Customize routing","شخصی‌سازی مسیرها"],
  balRotate:["Rotate by traffic","چرخش بر اساس حجم"],
  balRotationGB:["Traffic per rotation (GB)","حجم ترافیک هر نوبت (GB)"],
  balRotationProgress:["Traffic on current path","ترافیک مسیر فعلی"],
  balManageMembers:["Change live group members","تغییر اعضای گروه در حال اجرا"],
  balLiveHelp:["Add a tunnel with matching forwards. Drain the old path to keep its open connections.",
    "یک تونل با فورواردهای سازگار اضافه کن. برای حفظ اتصال‌های باز مسیر قبلی، آن مسیر را از چرخهٔ اتصال‌های جدید خارج کن."],
  balNoCompatible:["No unused tunnel has the matching forwards for this group.","تونل آزاد با فورواردهای سازگار برای این گروه پیدا نشد."],
  balAddMember:["Add to group","افزودن به گروه"],
  balActivate:["Use for new connections","انتخاب برای اتصال‌های جدید"],
  "Paste the kerov-balance:// pairing link:":["Paste the private pairing link","لینک خصوصی اتصال دو سرور را وارد کنید"],
  balanceCreate:["New balancing group","ساخت گروه توزیع بار"],
  balanceEntry:["Listener and probe","ورودی و تست مقصد"], balanceMembers:["Member tunnels","تانل‌های عضو"],
  balancePreview:["Preflight results","نتیجهٔ تست اولیه"], balanceRetest:["Test again","تست دوباره"],
  balanceSelectError:["Choose between 2 and 8 different tunnels.","بین ۲ تا ۸ تونل متفاوت انتخاب کنید."],
  balancePreviewError:["No path passed. Check the probe key, responder and TCP forwards.","هیچ مسیر سالمی پیدا نشد. کلید، پاسخ‌دهنده و فورواردهای TCP را بررسی کنید."],
  balanceStopConfirm:["Stop this group and disconnect its open connections?","گروه متوقف و اتصال‌های باز آن قطع شوند؟"],
  balPick:["Select 2–8 tunnels with local TCP or UDP forwards. The probe forward is optional.","بین ۲ تا ۸ تونل با فوروارد TCP یا UDP انتخاب کنید. فوروارد تست اختیاری است."],
  balBind:["Bind IPv4","آدرس IPv4 ورودی"],
  balPublic:["Shared public port","پورت عمومی مشترک"],
  balKey:["Shared probe key","کلید مشترک تست"],
  balStart:["Start and test","شروع و تست مسیرها"],
  balStop:["Stop balancing","توقف توزیع بار"],
  balRestart:["Restart entry group","راه‌اندازی دوبارهٔ گروه ورودی"],
  balExitRestart:["Restart exit group","راه‌اندازی دوبارهٔ گروه خروجی"],
  balRestartConfirm:["Restart the group on this server? Active connections may be interrupted.","گروه این سرور راه‌اندازی دوباره شود؟ اتصال‌های موجود ممکن است قطع شوند."],
  balRestarted:["Local balancing group restarted","گروه توزیع بار این سرور دوباره راه‌اندازی شد"],
  balRotationTCP:["TCP traffic this turn","ترافیک این نوبت TCP"],
  balRotationUDP:["UDP traffic this turn","ترافیک این نوبت UDP"],
  balRotationNext:["Next eligible path","مسیر سالم بعدی"],
  balRotationPool:["Paths in quality pool","مسیرهای برترِ حاضر در چرخه"],
  balExit:["Exit probe responder","پاسخ‌دهندهٔ تست در سرور مقصد"],
  balExitHelp:["Start the responder at the destination first. Copy the key before starting, then use it at the entry.","کلید را کپی کنید و پاسخ‌دهنده را در مقصد روشن کنید. در سرور ورودی همان کلید را بزنید."],
  balTestPort:["Destination probe port","پورت تست در مقصد"],
  balGenerate:["Generate key","ساخت کلید"],
  balStartProbe:["Start responder","روشن کردن پاسخ‌دهنده"],
  balStopProbe:["Stop responder","توقف پاسخ‌دهنده"],
  balTraffic:["Traffic forwarding port","پورت عبور ترافیک"],
  balProbe:["Test forwarding port","پورت عبور تست"],
  balNoTunnels:["No local TCP or UDP tunnel forwards found. Open this page on the server that receives user connections.","فوروارد محلی TCP یا UDP پیدا نشد. این صفحه را روی سروری باز کنید که اتصال کاربر را می‌پذیرد."],
  balSkipped:["Why some tunnels are missing","چرا بعضی تونل‌ها در فهرست نیستند؟"],
  balSkipped_remote:["This end has no user-facing listener","فوروارد کاربر روی این سمت تونل قرار ندارد"],
  balSkipped_noForward:["No local port forward configured","فوروارد محلی برای این تونل پیدا نشد"],
  balSkipped_nativeLayer3:["Native C-Tunnel L3 has no loopback listener. Use Create a new group to test the matching FRP path.","تونل لایهٔ سه شنوندهٔ محلی ندارد. برای آزمون مسیر FRP متناظر، از ساخت گروه تازه استفاده کن."],
  balProtocolPreflight:["No route passed the check for","هیچ مسیری تست این پروتکل‌ها را پاس نکرد"],
  balOn:["Running","فعال"],
  balOff:["Stopped","متوقف"],
  balHealthy:["Healthy","سالم"],
  balDown:["Unavailable","در دسترس نیست"],
  balSample:["Sample speed","سرعت نمونه"],
  balUploadSample:["Upload sample","نمونهٔ آپلود"],
  balTail:["P95 delay","تأخیر P95"],
  balUdpTail:["UDP P95","تأخیر P95 دیتاگرام"],
  balUdpWeight:["UDP weight","وزن UDP"],
  balReliability:["Successful checks","تست‌های موفق"],
  balActive:["Active connections","اتصال‌های فعال"],
  balAssigned:["Total assigned","کل اتصال‌های واگذارشده"],
  balLastAssigned:["Latest connection assigned to","مسیر آخرین اتصال"],
  balLatency:["Latency","تأخیر"],
  balState:["Status","وضعیت"],
  balTunnel:["Tunnel","تانل"],
  balWait:["Testing and starting…","در حال آزمایش و راه‌اندازی…"],
  balStrategy:["Strategy","روش انتخاب مسیر"],
  balWeighted:["Weighted Balance","توزیع وزن‌دار"],
  balBest:["Best Path","بهترین مسیر"],
  balCheckInterval:["Health check interval (s)","فاصلهٔ تست سلامت (ثانیه)"],
  balSpeedInterval:["Speed sample interval (s)","فاصلهٔ تست سرعت (ثانیه)"],
  balMargin:["Best Path improvement (%)","حداقل بهبود برای سوییچ (٪)"],
  balSwitchChecks:["Consecutive better checks","تعداد تست بهتر پیاپی"],
  balApply:["Apply policy live","اعمال زندهٔ تنظیمات"],
  balPreferred:["Preferred path","مسیر ترجیحی"],
  balNoPath:["Waiting for a healthy path","در انتظار مسیر سالم"],
  balRejected:["Rejected connections","اتصال‌های ناموفق"],
  balScore:["Score","امتیاز"],
  balWeight:["Weight","وزن"],
  balFlow:["Download / Upload","دانلود / آپلود"],
  balAction:["Action","عملیات"],
  balDrain:["Drain","خارج‌کردن از چرخه"],
  balDraining:["Draining","در حال تخلیه"],
  balResume:["Resume","بازگرداندن مسیر"],
  balMaintenance:["Applying change…","در حال اعمال تغییر…"],
  balReason_timeout:["Probe timed out","مهلت تست تمام شد"],
  balReason_refused:["Connection refused","اتصال رد شد"],
  balReason_probe_refused:["Probe forward refused connection","اتصال به فوروارد تست رد شد"],
  balReason_traffic_refused:["Traffic forward refused connection","اتصال به فوروارد ترافیک رد شد"],
  balReason_incomplete:["Invalid or incomplete probe","تست نامعتبر یا ناقص"],
  balReason_dial:["Traffic connection failed","اتصال ترافیک ناموفق بود"],
  balReason_pending:["Waiting for probe","در انتظار تست"],
  balReason_recovering:["Confirming recovery","در حال تأیید بازیابی"]
});

let balanceView, balanceTimer, balanceRevision = 0;
let balanceStatusKey = "";
const balFields = $("balance-routes");
const balancePolicyFields = $("balance-policy").querySelector(".balance-policy-grid");
let balanceStep = 0, balancePreview, balanceWizardRevision = 0, balanceWizardBusy = false;

function formatBalanceBytes(bytes) {
  if (bytes == null) return "—";
  if (bytes < 1024) return bytes + " B";
  if (bytes < 1024 ** 2) return (bytes / 1024).toFixed(1) + " KiB";
  return (bytes / 1024 ** 2).toFixed(1) + " MiB";
}

function advancedBalanceMap(view) {
  const routes=Array.isArray(view.routes)?view.routes:[],configured=Array.isArray(view.configured)?view.configured:[];
  const list=(view.active?routes:configured).slice(0,8);
  const status=row=>!view.active?["balOff",""]:row.draining?["balDraining","warning"]:
    row.udpHealthy||row.healthy&&row.routingBlock!=="destination"?["balHealthy","good"]:
      row.reason==="pending"||row.udpReason==="pending"?["balReason_pending",""]:["balDown","bad"];
  const activeConnections=row=>view.active&&!row.draining&&((row.healthy&&row.routingBlock!=="destination"&&Number.isFinite(row.active)&&row.active>0)||(row.udpHealthy&&Number.isFinite(row.udpActive)&&row.udpActive>0));
  const activeTotal=(field)=>routes.length&&routes.every(r=>Number.isFinite(r[field]))?routes.reduce((n,r)=>n+r[field],0):null;
  const routeCards=list.map((row,index)=>{
    const [label,tone]=status(row),preferred=!!(view.active&&(row.preferred||row.name===view.preferred||row.name===view.manualPath));
    return make("div",{className:"adv-backend "+(tone||"unknown")+(preferred?" selected":"")+(activeConnections(row)?" carrying":"")},
      glyph("coreHost"),
      make("div",{},make("strong",{dir:"auto",title:row.name||"—"},row.name||"—"),make("small",{dir:"auto"},[row.engine,row.transport].filter(Boolean).join(" / ")||"—")),
      make("div",{className:"enterprise-route-state"},Number.isFinite(row.weight)?make("strong",{dir:"ltr"},num(row.weight,1)):null,tag(t(label),tone),
        Number.isFinite(row.speed)?make("small",{className:"enterprise-route-sample",dir:"ltr"},num(row.speed,1)+" Mbps · "+t("balSample")):null));
  });
  const fabric=advancedSVG("svg",{class:"adv-routing-lines",viewBox:"0 0 1000 500",preserveAspectRatio:"none","aria-hidden":"true"});
  fabric.dataset.linkSignature=JSON.stringify([!!view.active,(view.protocols||[]).map(p=>[p,routes.some(row=>!row.draining&&Number.isFinite(row[p==="udp"?"udpActive":"active"])&&row[p==="udp"?"udpActive":"active"]>0&&(p==="udp"?row.udpHealthy:row.healthy&&row.routingBlock!=="destination"))]),list.map(row=>[row.name,status(row)[1],!!(row.preferred||row.name===view.preferred||row.name===view.manualPath),activeConnections(row)])]);
  const appendWire=(d,tone)=>{
    fabric.append(advancedSVG("path",{d,class:"enterprise-wire-bed "+tone}),
      advancedSVG("path",{d,class:"adv-route-wire "+tone}),
      advancedSVG("path",{d,class:"enterprise-wire-highlight "+tone}));
  };
  const protocols=(view.protocols||[]).filter(p=>p==="tcp"||p==="udp");
  for(const [index,protocol] of (protocols.length?protocols:[""]).entries()){
    const y=protocols.length>1?160+index*118:210;
    const field=protocol==="udp"?"udpActive":"active";
    const carrying=view.active&&routes.some(row=>!row.draining&&Number.isFinite(row[field])&&row[field]>0&&(protocol==="udp"?row.udpHealthy:row.healthy&&row.routingBlock!=="destination"));
    const d=`M 184 ${y} C 282 ${y} 270 ${300-index*120} 343 ${300-index*120} S 414 195 505 189`;
    appendWire(d,view.active?(carrying&&index===0?"selected":"ready"):"unknown");
    if(carrying)fabric.append(routeStream(d,"routing",index));
  }
  for(const [index,row] of list.entries()){
    const y=82+336*(index+.5)/Math.max(1,list.length),[,tone]=status(row);
    const chosen=!!(view.active&&(row.preferred||row.name===view.preferred||row.name===view.manualPath));
    const wireTone=chosen&&tone==="good"?"selected":tone==="good"?"ready":tone||"unknown";
    const d=`M 505 189 C 622 166 613 ${y+18} 675 ${y+8} S 728 ${y} 820 ${y}`;
    appendWire(d,wireTone);
    if(activeConnections(row))fabric.append(routeStream(d,"routing",index));
  }
  const col=(k,value)=>make("div",{className:"adv-stat "+k},make("small",{},t(k)),make("strong",{dir:"auto"},value));
  const floor=advancedSVG("svg",{class:"enterprise-balance-world",viewBox:"75 344 930 165",preserveAspectRatio:"xMidYMid meet","aria-hidden":"true"});
  if(typeof enterpriseWorldFloor==="function")enterpriseWorldFloor(floor);
  list.slice(0,4).forEach((row,index)=>{
    if(activeConnections(row))floor.append(enterpriseFloorArc(index,!!(row.preferred||row.name===view.preferred||row.name===view.manualPath)));
  });
  const ingressChips=(protocols.length?protocols:[""]).map(protocol=>make("div",{className:"enterprise-routing-chip"},
    glyph("tunnels"),make("div",{},make("strong",{dir:"auto"},view.listenPort?joined(":",view.listenAddress,view.listenPort):"—"),
      make("small",{},[protocol.toUpperCase(),Number.isFinite(activeTotal(protocol==="udp"?"udpActive":"active"))?num(activeTotal(protocol==="udp"?"udpActive":"active"))+" "+t("active"):""].filter(Boolean).join(" · ")||"—"))));
  return make("section",{className:"adv-balance-scene"},
    make("div",{className:"adv-balance-title"},make("div",{},make("h3",{},t("advRoutingFabric")),make("p",{},t("advRoutingHint"))),
      tag(t(view.active?"balOn":"balOff"),view.active?"good":"")),
    make("div",{className:"adv-router-topology enterprise-routing-scene"},floor,fabric,make("small",{className:"ent-map-schematic-label"},state.lang==="fa"?"مسیرهای منطقی؛ نه موقعیت جغرافیایی":"Logical routes · not geographic"),
      make("div",{className:"adv-ingress enterprise-routing-plane"},enterprisePortraitPane("left"),
        make("h3",{},t("advIngress")),ingressChips),
      make("div",{className:"adv-router-body enterprise-routing-plane"},enterprisePortraitPane("middle"),
        make("h3",{},glyph("balance"),t("entBalanceLabel")),make("div",{className:"enterprise-routing-chip enterprise-routing-selected"},glyph("layers"),
          make("div",{},make("strong",{},"KEROV"),tag(t(view.active?"balOn":"balOff"),view.active?"good":"")),
          Number.isFinite(activeTotal("active"))?make("strong",{className:"enterprise-active-route-total",dir:"ltr"},num(activeTotal("active"))):null),
        make("div",{className:"enterprise-routing-facts"},
          make("small",{},t("balStrategy")),make("strong",{},view.appliedStrategy?balanceStrategyLabel(view.appliedStrategy):"—"),
          make("small",{},t("balPreferred")),make("strong",{dir:"auto"},view.preferred||view.manualPath||"—"),
          make("small",{},t("balCheckInterval")),make("strong",{dir:"ltr"},Number.isFinite(view.policy?.checkInterval)?num(view.policy.checkInterval)+" s":"—"))),
      make("div",{className:"adv-route-endpoints enterprise-routing-plane"},enterprisePortraitPane("right"),make("h3",{},t("entBackends")),routeCards.length?routeCards:message(t("balNoTunnels")),
        (view.active?routes:configured).length>list.length?make("small",{},num((view.active?routes:configured).length-list.length)+" "+t("advMoreRoutes")):null)),
    make("div",{className:"adv-balance-policy-strip"},col("advRoutePolicy",view.appliedStrategy?balanceStrategyLabel(view.appliedStrategy):"—"),
      col("balPreferred",view.active?(view.preferred||view.manualPath||"—"):"—"),
      col("balUsableRoutes",view.active?num(routes.filter(row=>!row.draining&&(row.udpHealthy||row.healthy&&row.routingBlock!=="destination")).length)+" / "+num(configured.length):num(configured.length))),
    view.active&&routes.length?make("section",{className:"adv-route-table"},make("h3",{},t("entBackends")+" ("+num(routes.length)+")"),
      enterpriseResponsiveTable(["name","status","balWeight","balActive","balLatency","balAssigned"].map(t),routes.map(row=>{
        const [label,tone]=status(row);return [make("strong",{dir:"auto",className:(row.preferred||row.name===view.preferred||row.name===view.manualPath)?"adv-route-preferred":""},row.name),tag(t(label),tone),num(row.weight,1),
          num(row.active),Number.isFinite(row.latency)?num(row.latency,1)+" ms":"—",num(row.total)];
      }),{3:t("active")})):null);
}

function sampleEnterpriseBalanceTraffic(view) {
  const routes=Array.isArray(view.routes)?view.routes:[];
  const usable=routes.slice(0,8).filter(row=>Number.isFinite(row.uploaded)&&Number.isFinite(row.downloaded)&&row.uploaded>=0&&row.downloaded>=0);
  if(!view.active||!usable.length){state.enterpriseBalanceTraffic=null;return;}
  const hasUDP=row=>Number.isFinite(row.udpUploaded)&&Number.isFinite(row.udpDownloaded)&&row.udpUploaded>=0&&row.udpDownloaded>=0;
  const now=Date.now(),key=JSON.stringify([view.listenAddress,view.listenPort,usable.map(row=>[row.name,hasUDP(row)])]);
  let history=state.enterpriseBalanceTraffic;
  if(!history||history.key!==key||now-history.time>22000)history={key,time:0,stamp:0,counters:Object.create(null),series:Object.create(null)};
  const elapsed=(now-history.time)/1000;
  if(elapsed<1)return;
  for(const row of usable){
    const value=row.uploaded+row.downloaded+(hasUDP(row)?row.udpUploaded+row.udpDownloaded:0),prev=history.counters[row.name];
    let points=history.series[row.name]||[];
    if(Number.isFinite(prev)&&value>=prev&&elapsed<=22)points.push({time:now,mbps:(value-prev)*8/(elapsed*1e6)});
    else points=[];
    history.series[row.name]=points.filter(point=>now-point.time<=60000).slice(-32);
    history.counters[row.name]=value;
  }
  history.time=now;history.stamp=now;state.enterpriseBalanceTraffic=history;
}
function enterpriseBackendTrafficChart(){
  const history=state.enterpriseBalanceTraffic;
  if(!history)return null;
  const colors=["#ff9855","#43b9ef","#38d77a","#a7a5ef","#f5b64a","#60d0c6","#f390ba","#cad7e1"];
  const series=Object.entries(history.series),samples=series.flatMap(([,points])=>points.map(point=>point.mbps));
  const box=make("section",{className:"enterprise-backend-traffic"},make("div",{className:"card-heading"},make("h3",{},t("entBackendTraffic")),make("small",{},"Mb/s")));
  if(!samples.length){box.append(message(t("entTrafficSamples")));return box;}
  const top=Math.max(1,...samples)*1.12,last=history.time,nowLabel=new Date(last).toLocaleTimeString(state.lang==="fa"?"fa-IR":"en-GB",{hour:"2-digit",minute:"2-digit"});
  const svg=advancedSVG("svg",{viewBox:"0 0 420 146",role:"img","aria-label":t("entBackendTraffic")+" · Mb/s"});
  for(let i=0;i<5;i++){
    const y=12+i*25;svg.append(advancedSVG("path",{class:"enterprise-traffic-grid",d:`M44 ${y}H414`}),advancedSVG("text",{x:40,y:y+4,"text-anchor":"end",class:"enterprise-traffic-tick"},[document.createTextNode(num(top*(1-i/4),1))]));
  }
  for(const [index,[name,points]] of series.entries()){
    if(!points.length)continue;
    const c=colors[index%colors.length],coords=points.map(point=>[44+370*Math.max(0,Math.min(1,1-(last-point.time)/60000)),112-100*point.mbps/top]);
    const d=coords.map(([x,y],j)=>(j?"L":"M")+x.toFixed(2)+" "+y.toFixed(2)).join(" ");
    svg.append(advancedSVG("path",{d:d+` L ${coords.at(-1)[0]} 112 L ${coords[0][0]} 112 Z`,fill:c,opacity:.10}),advancedSVG("path",{d,fill:"none",stroke:c,"stroke-width":1.8,"stroke-linejoin":"round"}),advancedSVG("circle",{cx:coords.at(-1)[0],cy:coords.at(-1)[1],r:2.5,fill:c}));
  }
  svg.append(advancedSVG("text",{x:44,y:130,class:"enterprise-traffic-tick"},[document.createTextNode("−60s")]),advancedSVG("text",{x:414,y:130,"text-anchor":"end",class:"enterprise-traffic-tick"},[document.createTextNode(nowLabel)]));
  box.append(svg,make("div",{className:"enterprise-traffic-legend"},series.map(([name,points],index)=>make("span",{},make("i",{"data-lane-color":String(index%colors.length)}),name,points.length?num(points.at(-1).mbps,1)+" Mb/s":"—"))));
  return box;
}

function renderBalanceStatus(view, force = false) {
  const status = $("balance-status");
  if (!force && (balanceMutation || status.contains(document.activeElement))) return;
  const key = JSON.stringify([state.lang,view.active,view.probeActive,view.destinationPort,view.configured,
    view.routes,view.protocols,view.manualPath,view.lastAssigned,view.lastUDP,view.udpPreferred,view.udpRejected,
    view.preferred,view.rejected,view.rotationBytes,view.rotationNext,view.udpRotationBytes,view.udpRotationNext,
    view.rotationPool,view.udpRotationPool,view.policy,view.appliedStrategy,view.listenPort,view.listenAddress,view.collecting,state.enterpriseBalanceTraffic?.stamp]);
  if (key === balanceStatusKey) return;
  balanceStatusKey = key;
  $("balance-add").hidden = view.active;
  $("balance-running-actions").hidden = !view.active;
  $("balance-auto-start").disabled = view.active;
  $("balance-stop").hidden = !view.active;
  $("balance-restart").hidden = !view.listenPort;
  $("balance-rebind").hidden = !view.listenPort;
  $("balance-edit").hidden = !view.listenPort;
  $("balance-edit-probe").hidden = !view.probePort;
  if (document.activeElement !== $("balance-new-inbound") && !$("balance-rebind").matches("[open]")) {
    $("balance-new-inbound").value = view.listenPort || "";
  }
  $("balance-probe-restart").hidden = !view.probePort;
  $("balance-automatic").hidden = !view.active || !view.manualPath;
  $("balance-policy").hidden = !view.active;
  $("balance-policy-save").hidden = !view.active;
  $("balance-custom-title").hidden = !view.active;
  $("balance-live-members").hidden = !view.active;
  $("balance-probe").hidden = view.probeActive;
  $("balance-probe-stop").hidden = !view.probeActive;
  $("balance-probe-status").textContent = t(view.probeActive ? "balOn" : "balOff");
  // Preserve the topology's connected wire SVG when only counters/labels changed.
  const scene=advancedBalanceMap(view),oldScene=status.querySelector(":scope > .adv-balance-scene");
  const routeTable=scene.querySelector(".adv-route-table");
  routeTable?.remove();
  const nextTopology=scene.querySelector(".adv-router-topology"),oldTopology=oldScene?.querySelector(".adv-router-topology");
  const nextWire=nextTopology?.querySelector(".adv-routing-lines"),oldWire=oldTopology?.querySelector(".adv-routing-lines");
  const keepWire=oldWire&&nextWire&&oldWire.dataset.linkSignature===nextWire.dataset.linkSignature;
  if(keepWire){
    for(const child of [...oldTopology.children])if(child!==oldWire)child.remove();
    for(const child of [...nextTopology.children])if(child!==nextWire)oldTopology.append(child);
    for(const child of [...oldScene.children])if(child!==oldTopology)child.remove();
    for(const child of [...scene.children])if(child!==nextTopology){
      if(child.classList.contains("adv-balance-title"))oldScene.prepend(child);else oldScene.append(child);
    }
    for(const child of [...status.children])if(child!==oldScene)child.remove();
  }else status.replaceChildren(scene);
  status.prepend(make("p", {}, t(view.active ? "balOn" : "balOff") +
    (view.active ? " · " + (view.protocols || ["tcp"]).join(" / ").toUpperCase() + " " + joined(":",view.listenAddress,view.listenPort) : "")));
  const routeOverview=routeTable?make("section",{className:"enterprise-route-overview"},routeTable):null;
  if(routeOverview){status.append(routeOverview);const chart=enterpriseBackendTrafficChart();if(chart)routeOverview.append(chart);}
  const routes=view.routes||[];
  $("route-counts").replaceChildren(...(view.active?pulse([["tcpReady",num(routes.filter(r=>r.healthy).length)+" / "+num(routes.length)],["udpReady",num(routes.filter(r=>r.udpHealthy).length)+" / "+num(routes.length)],["drainCount",num(routes.filter(r=>r.draining).length)]]):[]));
  if (!view.active) return;
  if (view.collecting) status.append(message(t("balCollecting")));
  if (view.destinationPort) {
    const healthy = view.routes.filter(row => row.healthy);
    const ready = healthy.some(row => row.destinationReady === true);
    const label = ready ? "balanceDestinationReady" :
      healthy.some(row => row.destinationReady === false) ? "balanceDestinationWaiting" : "balanceDestinationChecking";
    status.append(make("p",{role:"status"},tag(t(label),ready ? "good" : ""), " ",
      ltr("127.0.0.1:" + view.destinationPort)));
  }
  status.append(make("div",{className:"balance-summary"},
    balanceMetric("balStrategy",balanceStrategyLabel(view.appliedStrategy)),
    balanceMetric("balUsableRoutes",num(view.routes.filter(route => !route.draining &&
      (route.udpHealthy || route.healthy && route.routingBlock !== "destination")).length) + " / " + num(view.configured.length)),
    balanceMetric("balPreferred",view.preferred || t("balNoPath")),
    view.manualPath ? balanceMetric("balManualActive",view.manualPath) : null,
    balanceMetric("balLastAssigned",view.lastAssigned || "—"),
    view.protocols?.includes("udp") ? balanceMetric("balPreferredUDP",view.udpPreferred || "—") : null,
    view.protocols?.includes("udp") ? balanceMetric("balLastUDP",view.lastUDP || "—") : null,
    view.protocols?.includes("udp") ? balanceMetric("balUDPDrop",num(view.udpRejected)) : null,
    balanceMetric("balActive",num(view.routes.every(row=>Number.isFinite(row.active))?view.routes.reduce((sum,row)=>sum+row.active,0):null)),
    balanceMetric("balRejected",num(view.rejected))));
  if (view.appliedStrategy === "rotation") {
    for (const [protocol,bytes,next,pool] of [
      ["TCP",view.rotationBytes,view.rotationNext,view.rotationPool],
      ["UDP",view.udpRotationBytes,view.udpRotationNext,view.udpRotationPool]
    ]) {
      if (!(view.protocols || ["tcp"]).includes(protocol.toLowerCase()) || !Number.isFinite(bytes)) continue;
      status.append(make("div",{className:"balance-summary"},
        balanceMetric("balRotation" + protocol,num(bytes / 1e9,2) + " / " + num(view.policy.rotationGB) + " GB"),
        balanceMetric("balRotationNext",next || "—"),balanceMetric("balRotationPool",pool?.join(" · ") || "—")));
    }
  }
  if (view.routes.length) {
    const lanes=make("section",{className:"route-bars enterprise-distribution-card"});
    for(const protocol of ["tcp","udp"]){
      const field=protocol==="tcp"?"active":"udpActive";
      const total=view.routes.every(row=>Number.isFinite(row[field]))?view.routes.reduce((n,row)=>n+row[field],0):0;
      if(!total)continue;
      lanes.append(make("h3",{},protocol.toUpperCase()+" · "+t("balActive")+" · "+num(total)));
      for(const row of view.routes){
        const value=row[field];
        lanes.append(make("div",{className:"route-share"},ltr(row.name),
          make("strong",{className:"enterprise-current-share",dir:"ltr"},num(value/total*100,1)+"%"),make("progress",{max:total,value,"aria-label":row.name+" "+protocol}),make("small",{dir:"ltr"},num(value)+" "+t("active"))));
      }
    }
    if(lanes.childElementCount){lanes.prepend(make("h3",{className:"enterprise-distribution-title"},t("entDistribution")));(routeOverview||status).append(lanes);}
  }
  if (view.routes.length) status.append(make("div",{className:"balance-route-grid"},view.routes.map(route =>
    balanceRouteCard(route,view.configured.find(row => row.name === route.name)))));
}

function balanceStrategyLabel(strategy) {
  return t({best:"balBest",rotation:"balRotate"}[strategy] || "balWeighted");
}

function balanceMetric(label,value) {
  return make("div",{className:"tunnel-stat"},make("small",{},t(label)),make("strong",{dir:"auto"},value));
}

function balanceRouteCard(route,current,preview = false) {
  const draining = Boolean(current?.draining);
  const healthy = route.healthy || route.udpHealthy;
  const includesUDP = route.protocols?.includes("udp");
  const waiting = route.routingBlock === "destination" && !route.udpHealthy;
  const pending = !healthy && [route.reason,route.udpReason].includes("pending") &&
    route.protocols?.every(protocol => (protocol === "tcp" ? route.reason : route.udpReason) === "pending");
  const stateLabel = draining ? "balDraining" : waiting ? "balanceDestinationWaiting" :
    healthy ? "balHealthy" : pending ? "balReason_pending" : "balDown";
  const reason = route.reason && route.reason !== "ready" && (!route.protocols || route.protocols.includes("tcp")) ?
    "TCP · " + t("balReason_" + route.reason) : null;
  const udpReason = includesUDP && route.udpReason ? "UDP · " + t("balReason_" + route.udpReason) : null;
  const unit = (value,suffix) => Number.isFinite(value) ? displayNumber(value) + suffix : "—";
  const engine = ({dagger:"DaggerConnect",backhaul:"Backhaul",brokennode:"BrokenNode",ctunnel:"C-Tunnel",
    paqet:"paqet-plus","gretap-ipsec":"GRE/IPsec"})[route.engine] || route.engine;
  return make("article",{className:"card balance-route" + (route.preferred ? " preferred" : "")},
    make("header",{},make("h3",{dir:"auto"},route.name),tag(t(stateLabel),pending || waiting ? "" : healthy && !draining ? "good" : "bad"),
      route.preferred ? tag(t("balPreferred"),"good") : null),
    engine ? make("div",{className:"balance-route-profile"},ltr(engine + (route.transport ? " / " + route.transport : "")),
      route.direction ? make("span",{className:"muted"},t(route.direction)) : null) : null,
    route.protocols ? make("div",{className:"inline-actions"},route.protocols.map(protocol => {
      const tcp = protocol === "tcp";
      const ok = tcp ? route.healthy && route.routingBlock !== "destination" : route.udpHealthy;
      const reasonKey = tcp ? route.reason : route.udpReason;
      const status = tcp && route.routingBlock === "destination" ? "balanceDestinationWaiting" :
        ok ? "balHealthy" : reasonKey ? "balReason_" + reasonKey : "unknown";
      return tag(protocol.toUpperCase() + " · " + t(status),ok ? "good" : "");
    })) : null,
    !preview ? make("div",{className:"balance-route-metrics balance-route-pair"},
      balanceMetric("balActive",num(route.active)),balanceMetric("balAssigned",num(route.total))) : null,
    make("div",{className:"balance-route-metrics"},balanceMetric("balSample",unit(route.speed," Mbps")),
      balanceMetric("balLatency",unit(route.latency," ms")),balanceMetric("balReliability",unit(route.success,"%"))),
    !preview ? make("div",{className:"balance-route-metrics balance-route-pair"},
      balanceMetric("balScore",unit(route.score,route.weight ? " · " + t("balWeight") + " " + route.weight : "")),
      balanceMetric("balFlow",volume(route.downloaded) + " / " + volume(route.uploaded))) : null,
    route.samples ? make("div",{className:"balance-route-metrics"},
      balanceMetric("balUploadSample",unit(route.uploadSpeed," Mbps")),balanceMetric("balTail",unit(route.p95," ms")),
      balanceMetric("jitter",unit(route.jitter," ms"))) : null,
    includesUDP && route.udpSamples ? make("div",{className:"balance-route-metrics"},
      balanceMetric("balUdpTail",unit(route.udpP95," ms")),balanceMetric("balReliability",unit(route.udpSuccess,"%")),
      balanceMetric("balUdpWeight",unit(route.udpWeight,""))) : null,
    includesUDP && !preview ? make("div",{className:"balance-route-metrics balance-route-pair"},
      balanceMetric("balUDPActive",num(route.udpActive)),balanceMetric("balUDPAssigned",num(route.udpTotal))) : null,
    reason ? make("small",{className:"balance-reason"},reason) : null,
    udpReason ? make("small",{className:"balance-reason"},udpReason + (route.udpLatency == null ? "" : " · " + unit(route.udpLatency," ms"))) : null,
    !preview ? make("div",{className:"inline-actions"},
      healthy && !draining && (route.udpHealthy || route.destinationReady !== false) ?
        button(t("balActivate"),{onclick:event => changeBalance(
          {mode:"entry",action:"activate",route:route.name},event.currentTarget)}) : null,
      button(t(draining ? "balResume" : "balDrain"),{onclick:event => changeBalance(
        {mode:"entry",action:"drain",route:route.name,drain:!draining},event.currentTarget)})) : null);
}

function balancePolicy() {
  return Object.fromEntries([...balancePolicyFields.querySelectorAll("input:not([type=radio]),input[type=radio]:checked")].map(field =>
    [field.name,field.name === "strategy" ? field.value : Number(field.value)]));
}

function renderBalanceRoutes(view) {
  const members = view.compatibleMembers || [];
  $("balance-compatible-members").replaceChildren(...(members.length ? members.map(route =>
    make("div",{className:"inline-actions"},ltr(joined(" · ",route.name,joined("/",route.engine,route.transport))),
      button(t("balAddMember"),{onclick:event => changeBalance(
        {mode:"entry",action:"add-member",route:route.name},event.currentTarget)}))) :
    [message(t("balNoCompatible"))]));
  if (view.memberTargets?.traffic && view.memberTargets?.probe) {
    $("balance-compatible-members").prepend(make("p",{className:"muted"},
      t("balTraffic") + " ",ltr(view.memberTargets.traffic)," · ",t("balProbe") + " ",ltr(view.memberTargets.probe)));
  }
  balFields.replaceChildren();
  if (!view.catalog.length) balFields.append(message(t("balNoTunnels")));
  if (view.catalogSkipped?.length) {
    balFields.append(make("details",{},make("summary",{},t("balSkipped")),
      make("ul",{},view.catalogSkipped.map(row => make("li",{},ltr(row.name)," · ",t(row.reason ? "balSkipped_" + row.reason : "unknown"))))));
  }
  for (const tunnel of view.catalog) {
    const saved = view.configured.find(route => route.name === tunnel.name);
    const enabled = make("input", {type:"checkbox"});
    enabled.checked = !!saved;
    const selector = (kind, choices, value) => {
      const input = make("select",{dir:"ltr","data-port":kind},choices.map(([id,title])=>make("option",{value:id},title)));
      if (choices.some(([id])=>id === value)) input.value = value;
      return controlField(t(kind === "traffic" ? "balTraffic" : "balProbe"),input);
    };
    const traffic = tunnel.ports.map(row => [row.bind + ":" + (row.proto || "tcp"),
      (row.proto || "tcp").toUpperCase() + " " + row.bind + " → " + row.target]);
    const probes = [["0",t("balNoProbe")],...tunnel.ports.map(row=>[String(row.bind),
      (row.proto || "tcp").toUpperCase() + " " + row.bind + " → " + row.target])];
    const selectors = [selector("traffic",traffic,saved ? saved.traffic + ":" + (saved.protocol || "tcp") : traffic[0]?.[0]),
                       selector("probe",probes,String(saved?.probe || 0))];
    balFields.append(make("fieldset", {"data-tunnel":tunnel.name},
      make("legend", {}, make("label", {}, enabled, " " + joined(" · ",tunnel.name,joined("/",tunnel.engine,tunnel.transport)))),
      selectors));
  }
  $("balance-address").value = view.listenAddress ?? "0.0.0.0";
  $("balance-port").value = view.listenPort ?? 2053;
  $("balance-probe-port").value = view.probePort ?? 29500;
  $("balance-protocol").value = view.protocol || "auto";
  for (const [key,value] of Object.entries(view.policy||{})) {
    for (const input of balancePolicyFields.querySelectorAll("input")) {
      if (input.name !== key) continue;
      if (input.type === "radio") input.checked = input.value === value;
      else input.value = value;
    }
  }
}

async function loadBalance() {
  const request = ++balanceRevision;
  clearTimeout(balanceTimer);
  $("balance-status").dataset.fresh="false";
  try {
    const view = await api("/api/balance");
    if (state.page !== "balance" || request !== balanceRevision) return;
    balanceView = view;sampleEnterpriseBalanceTraffic(view);
    $("balance-status").dataset.fresh="true";
    renderBalanceRoutes(view);
    renderBalanceStatus(view);
    $("balance-read-error").textContent = "";
    if(state.live)balanceTimer = setTimeout(refreshBalance, document.hidden?10000:2000);
  } catch (error) {
    if (state.page !== "balance" || request !== balanceRevision) return;
    $("balance-status").dataset.fresh="false";
    $("balance-read-error").textContent = tr(error.message);
    if (error.status !== 401 && state.live) balanceTimer = setTimeout(loadBalance, document.hidden?15000:5000);
  }
}

async function refreshBalance() {
  const request = balanceRevision;
  if (state.page !== "balance" || !state.live) return;
  try {
    const view = await api("/api/balance/status");
    if (state.page !== "balance" || request !== balanceRevision || !state.live) return;
    balanceView = view;sampleEnterpriseBalanceTraffic(view);
    $("balance-status").dataset.fresh="true";
    renderBalanceStatus(view);
    $("balance-read-error").textContent = "";
  } catch (error) {
    if (state.page !== "balance" || request !== balanceRevision || error.status === 401) return;
    $("balance-status").dataset.fresh="false";
    $("balance-read-error").textContent = t("balStatusUnavailable");
  }
  if (state.page === "balance" && request === balanceRevision) {
    balanceTimer = setTimeout(refreshBalance, document.hidden ? 10000 : 2000);
  }
}

let balanceMutation = false;

async function changeBalance(data, control) {
  if (balanceMutation) return;
  balanceMutation = true;
  control.disabled = true;
  try {
    if (data.mode === "entry" && data.action === "stop" && !window.confirm(t("balanceStopConfirm"))) return;
    if (data.action === "restart" && !window.confirm(t("balRestartConfirm"))) return;
    if (["rebind","edit"].includes(data.action) && !window.confirm(t("portRestartConfirm"))) return;
    if (data.mode === "entry" && data.action === "start") setText("balance-wizard-error","");
    toast(t(data.action === "start" ? "balWait" : "balMaintenance"));
    const view = await api("/api/balance",data);
    if (data.action === "restart") toast(t("balRestarted"));
    if (data.action === "edit") {
      $("balance-dialog").close();
      $("balance-probe-edit").close();
      toast(t("success"));
    }
    if (data.action === "rebind") {
      $("balance-rebind").open = false;
      $("balance-new-inbound").value = view.listenPort;
      toast(t("inboundPortSaved"));
    }
    if (data.action === "start") {
      if (data.mode === "entry") $("balance-dialog").close();
      $("balance-key").value = "";
      $("balance-probe-key").value = "";
    }
    if (state.page === "balance") {
      if (["drain","policy","activate","automatic"].includes(data.action)) {
        balanceView = view;
        balanceRevision++;
        clearTimeout(balanceTimer);
        renderBalanceStatus(view);
        balanceTimer = setTimeout(refreshBalance,2000);
      } else {
        await loadBalance();
      }
    }
  } catch (error) {
    if ($("balance-dialog").open) setText("balance-wizard-error",tr(error.message));
    else if ($("balance-probe-edit").open) setText("balance-probe-edit-error",tr(error.message));
    else toast(tr(error.message),true);
  } finally {
    control.disabled = false;
    balanceMutation = false;
    if (state.page === "balance" && balanceView) renderBalanceStatus(balanceView, true);
  }
}

function balanceRequest(action) {
  const routes = [...balFields.querySelectorAll("[data-tunnel]")].filter(row => row.querySelector("legend input").checked)
    .map(row => {
      const [traffic,protocol] = row.querySelector('[data-port="traffic"]').value.split(":");
      return {name:row.dataset.tunnel,traffic:Number(traffic),protocol,
              probe:Number(row.querySelector('[data-port="probe"]').value)};
    });
  return {mode:"entry",action,routes,policy:balancePolicy(),address:$("balance-address").value.trim(),
          protocol:$("balance-protocol").value,port:Number($("balance-port").value),key:$("balance-key").value.trim(),
          checkDestination:$("balance-check-destination").checked};
}

function unreadyBalanceProtocols(view) {
  return view?.protocols?.filter(protocol => !view.readyProtocols?.includes(protocol)) || [];
}

function canStartBalance(view) {
  return view?.protocols ? view.protocols.length > 0 && !unreadyBalanceProtocols(view).length :
    Boolean(view?.routes.some(row => row.healthy || row.udpHealthy));
}

let balanceEditing = false;

function renderBalanceWizard() {
  $("balance-steps").replaceChildren(...stepStrip(["balanceEntry","balanceMembers","balStrategy","balancePreview"],balanceStep));
  $("balance-entry").querySelectorAll(".balance-stage").forEach(stage => {
    stage.hidden = Number(stage.dataset.step) !== balanceStep;
  });
  setText("balance-back",t(balanceStep ? "wizardPrevious" : "close"));
  setText("balance-next",t(balanceStep === 3 ? (balanceEditing ? "saveConfig" : "balStart") : "wizardNext"));
  $("balance-next").disabled = balanceWizardBusy || (balanceStep === 3 && !canStartBalance(balancePreview));
  $("balance-retest").disabled = balanceWizardBusy;
  if (balanceStep === 3) {
    const data = balanceRequest("preview");
    $("balance-review").replaceChildren(make("div",{className:"balance-summary"},
      balanceMetric("balPublic",data.address + ":" + data.port),
      balanceMetric("balanceMembers",num(data.routes.length)),
      balanceMetric("balStrategy",balanceStrategyLabel(data.policy.strategy))));
    $("balance-preview").replaceChildren(balanceWizardBusy ? message(t("balWait")) :
      balancePreview ? make("div",{className:"balance-route-grid"},balancePreview.routes.map(row => balanceRouteCard(row,null,true))) : "");
  }
}

async function testBalanceWizard() {
  const serial = ++balanceWizardRevision;
  balanceWizardBusy = true;
  balancePreview = null;
  setText("balance-wizard-error","");
  renderBalanceWizard();
  try {
    const result = await api("/api/balance",balanceRequest(balanceEditing ? "preview-edit" : "preview"));
    if (serial !== balanceWizardRevision || balanceStep !== 3 || !$("balance-dialog").open) return;
    balancePreview = result;
    if (!canStartBalance(result)) {
      const protocols = unreadyBalanceProtocols(result).join(", ").toUpperCase();
      setText("balance-wizard-error",protocols ? t("balProtocolPreflight") + " " + protocols : t("balancePreviewError"));
    }
  } catch (error) {
    if (serial === balanceWizardRevision && $("balance-dialog").open) setText("balance-wizard-error",tr(error.message));
  } finally {
    if (serial === balanceWizardRevision && $("balance-dialog").open) {
      balanceWizardBusy = false;
      renderBalanceWizard();
    }
  }
}

function openBalanceEditor(edit) {
  balanceEditing = edit;
  $("balance-check-destination").checked = edit && Boolean(balanceView?.checkDestination);
  balanceStep = 0;
  balancePreview = null;
  balanceWizardBusy = false;
  $("balance-wizard-policy").append(balancePolicyFields);
  setText("balance-wizard-error","");
  renderBalanceWizard();
  $("balance-dialog").showModal();
}
$("balance-add").addEventListener("click",() => openBalanceEditor(false));
$("balance-edit").addEventListener("click",() => openBalanceEditor(true));
$("balance-edit-probe").addEventListener("click",() => {
  $("edit-probe-port").value = balanceView.probePort;
  $("edit-probe-target").value = balanceView.probeTarget ?? "";
  $("edit-probe-key").value = "";
  setText("balance-probe-edit-error","");
  $("balance-probe-edit").showModal();
});
$("close-probe-edit").addEventListener("click",() => $("balance-probe-edit").close());
$("balance-probe-edit-form").addEventListener("submit",event => {
  event.preventDefault();
  changeBalance({mode:"probe",action:"edit",port:$("edit-probe-port").valueAsNumber,
    target:$("edit-probe-target").value ? $("edit-probe-target").valueAsNumber : null,
    key:$("edit-probe-key").value.trim()},event.submitter);
});
$("balance-back").addEventListener("click",() => {
  if (!balanceStep) { $("balance-dialog").close(); return; }
  balanceStep--;
  balanceWizardRevision++;
  balanceWizardBusy = false;
  setText("balance-wizard-error","");
  renderBalanceWizard();
});
$("balance-create-member").addEventListener("click",() => {
  state.create = newCreation();
  state.create.draft.balanceMember = true;
  navigate("create");
});
$("balance-automatic").addEventListener("click",event =>
  changeBalance({mode:"entry",action:"automatic"},event.currentTarget));
$("balance-logs").parentElement.addEventListener("toggle",async event => {
  if (!event.currentTarget.open) return;
  await readGroupLog();
});
$("balance-retest").addEventListener("click",testBalanceWizard);
$("balance-dialog").addEventListener("close",() => {
  balanceWizardRevision++;
  balanceWizardBusy = false;
  $("balance-key").value = "";
  $("balance-policy").prepend(balancePolicyFields);
});
$("balance-entry").addEventListener("submit",event => {
  event.preventDefault();
  if (balanceWizardBusy) return;
  setText("balance-wizard-error","");
  const stage = $("balance-entry").querySelector('.balance-stage[data-step="' + balanceStep + '"]');
  for (const field of stage.querySelectorAll("input,select")) if (!field.reportValidity()) return;
  if (balanceStep === 1) {
    const count = balanceRequest("preview").routes.length;
    if (count < 2 || count > 8) { setText("balance-wizard-error",t("balanceSelectError")); return; }
  }
  if (balanceStep === 3) {
    if (canStartBalance(balancePreview)) {
      changeBalance(balanceRequest(balanceEditing ? "edit" : "start"),event.submitter);
    }
    return;
  }
  balanceStep++;
  if (balanceStep === 3) testBalanceWizard();
  else renderBalanceWizard();
});
$("balance-policy").addEventListener("submit",event => {
  event.preventDefault();
  if (balanceView?.active) changeBalance({mode:"entry",action:"policy",policy:balancePolicy()},event.submitter);
});
$("balance-probe").addEventListener("submit",event => {
  event.preventDefault();
  changeBalance({mode:"probe",action:"start",port:Number($("balance-probe-port").value),
                 key:$("balance-probe-key").value.trim()}, event.submitter);
});
$("balance-rebind-form").addEventListener("submit",event => {
  event.preventDefault();
  const port = $("balance-new-inbound").valueAsNumber;
  const control = event.currentTarget.querySelector("button");
  if (port !== balanceView?.listenPort) changeBalance({mode:"entry",action:"rebind",port},control);
});
$("balance-keygen").addEventListener("click",() => {
  $("balance-probe-key").value = [...crypto.getRandomValues(new Uint8Array(32))]
    .map(byte => byte.toString(16).padStart(2,"0")).join("");
  $("balance-probe-key").select();
});
for (const [id,mode,action] of [["balance-stop","entry","stop"],["balance-probe-stop","probe","stop"],
  ["balance-restart","entry","restart"],["balance-probe-restart","probe","restart"]]) {
  $(id).addEventListener("click",event => changeBalance({mode,action},event.currentTarget));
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

const jumpPages = ["overview","tunnels","create","statistics","speed","bench","balance","tools","cores","settings"];

function openJumpSearch() {
  if ($("panel").hidden || $("modal").open || $("balance-dialog").open || $("jump-dialog").open) return;
  $("jump-query").value = "";
  renderJumpResults();
  $("jump-dialog").showModal();
  $("jump-query").focus();
}

function renderJumpResults() {
  const query = $("jump-query").value.trim().toLowerCase();
  const pages = (state.viewer?viewerPages:jumpPages).filter(page => (t(page) + " " + translations[page][0]).toLowerCase().includes(query))
    .map(page => [page,t(page),() => navigate(page)]);
  const tunnels = state.snapshot.tunnels.filter(row => [row.name,row.engine,row.transport].join(" ").toLowerCase().includes(query))
    .slice(0,12).map(row => ["tunnels",row.name,() => openTunnel(row.name)]);
  const matches = state.viewer?pages:[...pages,...tunnels];
  $("jump-results").replaceChildren(...(matches.length ? matches.map(([icon,label,select]) =>
    button(make("span",{},make("i",{"aria-hidden":"true"},glyph(icon)),make("bdi",{},label)),{
      className:"jump-result",onclick:() => {$("jump-dialog").close(); select();}
    })) : [message(t("noSearchResults"))]));
}

$("jump-query").addEventListener("input",renderJumpResults);
$("jump-query").addEventListener("keydown",event => {
  if (event.key === "ArrowDown") { event.preventDefault(); $("jump-results").querySelector("button")?.focus(); }
  if (event.key === "Enter") { event.preventDefault(); $("jump-results").querySelector("button")?.click(); }
});
document.addEventListener("keydown",event => {
  if (event.key === "Escape" && $("panel").classList.contains("nav-open")) {
    const control=$("panel").dataset.mobileMenu==="tests"?$("bottom-tests"):$("panel").dataset.mobileMenu==="more"?$("bottom-more"):$("mobile-nav-toggle");
    setMobileMenu(false);
    control.focus();
    return;
  }
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k" && !$("panel").hidden && !$("modal").open) {
    event.preventDefault();
    openJumpSearch();
  }
});
$("overview-range").addEventListener("change",()=>{state.range=Number($("overview-range").value);updateChartRange();if(state.range>300)readTimeline();});
document.querySelectorAll("[data-range]").forEach(control => control.addEventListener("click",() => {
  state.range = Number(control.dataset.range);
  updateChartRange();if(state.range>300)readTimeline();
}));

state.authRevision = 0;
state.create = newCreation();
$("sign-in").addEventListener("submit",async event => {
  event.preventDefault();
  const submit = $("login-submit");
  submit.disabled = true;
  try {
    const otp=$("login-code").value.replace(/[۰-۹]/g,c=>String("۰۱۲۳۴۵۶۷۸۹".indexOf(c)));
    const identity=await api("/api/login",{username:$("username").value.trim(),password:$("password").value,otp});
    $("password").value = "";
    $("login-code").value="";
    showPanel(identity);
  } catch (error) {
    setText("login-error",error.status===401&&state.lang==="fa"?"نام کاربری، رمز یا کد ورود درست نیست.":tr(error.message));
  } finally {
    submit.disabled = false;
  }
});

document.addEventListener("click",async event => {
  // The panel container also has data-page for CSS. Only interactive
  // navigation controls may trigger a page transition; otherwise clicking
  // a chart option or field needlessly destroys its current DOM/state.
  const control = event.target.closest("button[data-act],button[data-page],button[data-flow],a[data-act],a[data-page],a[data-flow]");
  if (!control) return;
  if (control.dataset.page) { if (control.tagName === "A") event.preventDefault(); navigate(control.dataset.page); }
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
    case "theme":
      document.documentElement.dataset.theme = document.documentElement.dataset.theme === "light" ? "dark" : "light";
      localStorage.setItem("kerov-display-theme",document.documentElement.dataset.theme);
      palette.clear();
      if (state.page === "overview") renderOverview();
      if (state.page === "statistics") renderStatistics();
      if (state.page === "speed") renderSpeedMeter();
      if (state.page === "tunnelDetail") refreshTunnelHeader();
      break;
    case "pause":
      state.live = !state.live;
      if(state.live){poll();if(state.page==="balance"){clearTimeout(balanceTimer);refreshBalance();}}
      else {clearTimeout(state.poll);clearTimeout(balanceTimer);}
      updateStatus();
      break;
    case "back-tunnels": navigate("tunnels");break;
    case "more-navigation": setMobileMenu(control.getAttribute("aria-expanded")!=="true","more"); break;
    case "tests-navigation": setMobileMenu(control.getAttribute("aria-expanded")!=="true","tests"); break;
    case "mobile-navigation": setMobileMenu(control.getAttribute("aria-expanded") !== "true"); break;
    case "search": openJumpSearch(); break;
    case "close-search": $("jump-dialog").close(); break;
    case "close-create": navigate(state.createFrom || "overview"); break;
    case "balance-close": $("balance-dialog").close(); break;
    case "reveal": {
      $("password").type = $("password").type === "password" ? "text" : "password";
      updatePasswordToggle();
      break;
    }
    case "close": closeModal(); break;
  }
});
document.addEventListener("keydown",event=>{
  if(event.key==="Escape"&&state.page==="create"&&$("creation-dialog").open&&!$("modal").open&&!$("jump-dialog").open&&!$("panel").classList.contains("nav-open")&&$("desktop-utility-toggle").getAttribute("aria-expanded")!=="true"){event.preventDefault();navigate(state.createFrom||"overview");}
},true);
$("creation-dialog").addEventListener("close",() => {
  if (state.page === "create" && !$("creation-dialog").open) navigate(state.createFrom || "overview");
});
$("modal").addEventListener("close",() => {
  $("modal-body").replaceChildren();
});
$("measure-mode").addEventListener("change",() => {
  const classic = $("measure-mode").value === "classic";
  $("measure-duration").disabled = classic;
  $("measure-streams").disabled = classic;
});
$("tunnel-search").addEventListener("input",() => renderTunnels(true));
for (const id of ["status-filter","engine-filter"]) $(id).addEventListener("change",() => renderTunnels(true));
const chartObserver = new ResizeObserver(() => {
  if (state.page === "overview") drawChart();
  if (state.page === "statistics") renderStatistics();
});
for (const id of ["traffic-chart","stats-network"]) chartObserver.observe($(id));
if(typeof matchMedia==="function")matchMedia("(prefers-reduced-motion: reduce)").addEventListener?.("change",syncRouteTimelines);
document.addEventListener("visibilitychange",() => {
  syncLiveMotion();
  if (document.hidden || $("panel").hidden) return;
  poll();
  if (state.job) pollJob();
});
document.documentElement.dataset.theme = localStorage.getItem("kerov-display-theme") === "light" ? "light" : "dark";
async function loadScopes(){
  const root=$("scope-body");
  try{
    const data=await api("/api/scopes");
    state.otpData=data;renderOtpStatus(data);
    if($("enterprise-settings-version"))setText("enterprise-settings-version",document.querySelector(".brand small")?.textContent||"—");
    if($("enterprise-update-summary"))setText("enterprise-update-summary",(document.querySelector(".brand small")?.textContent||"—")+" · "+t("entUpdateShort"));
    if(!data.users.length){root.replaceChildren(message(t("scopeEmpty")));return;}
    const select=make("select",{"aria-label":t("scopeTitle")},data.users.map(u=>make("option",{value:u.name},u.name+" · "+u.role)));
    const box=make("div",{className:"scope-list"});
    function display(){
      const user=data.users.find(u=>u.name===select.value)||data.users[0];
      const all=make("input",{type:"checkbox"});all.checked=user.scope==="*";
      const names=[...new Set([...data.names,...(all.checked?[]:user.scope)])].sort();
      const checks=names.map(name=>{
        const c=make("input",{type:"checkbox",value:name});
        c.checked=!all.checked&&user.scope.includes(name);c.disabled=all.checked;return c;
      });
      all.onchange=()=>checks.forEach(c=>c.disabled=all.checked);
      box.replaceChildren(make("label",{},all,t("future")),
        make("div",{className:"scope-names"},checks.map(c=>make("label",{},c,ltr(c.value)))),
        button(t("scopeSave"),{onclick:async e=>{
          const scope=all.checked?"*":checks.filter(c=>c.checked).map(c=>c.value);
          if(!confirm(t("scopeAsk")+"\n"+user.name+" · "+(all.checked?t("future"):scope.join(", ")||"∅")))return;
          const b=e.currentTarget;b.disabled=true;
          try{await api("/api/scopes",{revision:data.revision,name:user.name,scope});showLogin();}
          catch(err){toast(tr(err.message),true);}finally{b.disabled=false;}
        }}));
    }
    select.onchange=display;root.replaceChildren(select,box);display();
  }catch(e){root.replaceChildren(message(tr(e.message)));}
}
function otpBadge(enabled) {
  return typeof enabled==="boolean" ? tag(t(enabled?"otpOn":"otpOff"),enabled?"good":"warning") : tag(t("otpUnknown"));
}
function renderOtpStatus(data) {
  const box=$("otp-account-status");
  const users=Array.isArray(data?.users)?data.users:[];
  const roles=new Set(["admin",...users.map(u=>u.role).filter(Boolean)]);
  const n=users.length+1;
  if($("enterprise-settings-accounts"))setText("enterprise-settings-accounts",num(n));
  if($("enterprise-users-count"))setText("enterprise-users-count",num(n));
  if($("enterprise-roles-count"))setText("enterprise-roles-count",num(roles.size));
  if($("enterprise-settings-roles"))setText("enterprise-settings-roles",num(roles.size));
  const totpCount=typeof data?.adminOtpEnabled==="boolean"?num(users.filter(u=>u.otpEnabled===true).length+(data.adminOtpEnabled?1:0))+" / "+num(n):"—";
  if($("enterprise-settings-otp"))setText("enterprise-settings-otp",totpCount);
  if($("enterprise-protected-count"))setText("enterprise-protected-count",totpCount);
  const posture=$("enterprise-otp-posture");
  if(posture){posture.hidden=!(data?.adminOtpEnabled===true&&users.every(user=>user.otpEnabled===true));if(!posture.hidden)posture.textContent=t("entTOTPEnabled");}
  if($("enterprise-totp-summary"))setText("enterprise-totp-summary",totpCount+" · "+t("entTOTPDesc"));
  if($("enterprise-users-summary"))setText("enterprise-users-summary",num(n)+" "+t("entAccounts")+" · "+num(roles.size)+" "+t("entRoles"));
  box.replaceChildren(make("div",{className:"diagnostic-summary"},
    make("ul",{className:"diagnostic-list"},[
      make("li",{},t("otpAdmin")," · ",otpBadge(data?.adminOtpEnabled)),
      ...users.map(u=>make("li",{},ltr(u.name)," · ",otpBadge(u.otpEnabled)))
    ])));
}
function renderAudit(report) {
  const root=$("audit-result");
  const rows=Array.isArray(report.events)?report.events:[];
  if($("enterprise-settings-audit"))setText("enterprise-settings-audit",report.available===false?"—":num(rows.length));
  if($("enterprise-audit-count"))setText("enterprise-audit-count",report.available===false?"—":num(rows.length));
  const recent=Math.max(...rows.map(event=>new Date(event.time??NaN).getTime()).filter(Number.isFinite));
  if($("enterprise-audit-last"))setText("enterprise-audit-last",report.available!==false&&Number.isFinite(recent)?new Date(recent).toLocaleString(state.lang==="fa"?"fa-IR":"en-GB"):"—");
  if($("enterprise-audit-summary"))setText("enterprise-audit-summary",report.available===false?t("auditUnavailable"):num(rows.length)+" "+t("entAuditEvents"));
  if(report.available===false){root.replaceChildren(message(t("auditUnavailable")));return;}
  if(!rows.length){root.replaceChildren(message(t("auditEmpty")));return;}
  root.replaceChildren(table(["when","auditActor","auditAction","auditOutcome","auditCode"].map(t),rows.map(event=>{
    const time=new Date(event.time ?? NaN);
    const success=Number.isInteger(event.status)&&event.status<400&&event.status>=200;
    const failure=Number.isInteger(event.status)&&event.status>=400;
    return [
      Number.isFinite(time.getTime())?time.toLocaleString(state.lang):"—",
      ltr(event.actor||"—"),ltr(event.action||"—"),
      tag(String(event.outcome||"—"),failure?"bad":success?"good":""),
      Number.isInteger(event.status)?num(event.status):"—"
    ];
  })));
}
function renderDoctor(report) {
  const root=$("doctor-result"),platform=report.platform||{},resources=report.resources||{},backups=report.backups||{};
  const dependencies=Array.isArray(report.dependencies)?report.dependencies:[],cores=Array.isArray(report.cores)?report.cores:[],
    services=Array.isArray(report.services)?report.services:[],warnings=Array.isArray(report.warnings)?report.warnings.filter(v=>v!=null):[];
  const val=(n,suffix)=>Number.isFinite(n)?num(n,1)+" "+suffix:"—";
  const labelFor=tone=>t(tone==="good"?"advHealthy":tone==="warning"?"warnings":tone==="bad"?"advNeedsReview":"unknown");
  const toneFor=(n,limit)=>Number.isFinite(n)?n>=limit?"warning":"good":"";
  const countIf=(items,pred)=>items.length?num(items.filter(pred).length):"—";
  const absent=items=>items.filter(x=>x.present===false&&!x.optional).length;
  const serviceFailures=services.filter(row=>row.status==="failed").length;
  const serviceUnknown=services.filter(row=>!row.status||row.status==="unknown").length;
  const configBad=services.filter(row=>["missing","empty","invalid","unverified"].includes(row.config)).length;
  const backupKnown=Number.isFinite(backups.encrypted_count)&&Number.isFinite(backups.legacy_count);
  const serviceTone=services.length?serviceFailures?"bad":serviceUnknown?"warning":"good":"";
  const coreTone=cores.length?absent(cores)?"bad":cores.some(x=>x.present!==true)?"warning":"good":"";
  const depsTone=dependencies.length?absent(dependencies)?"bad":dependencies.some(x=>x.present!==true)?"warning":"good":"";
  const hostTone=platform.supported===false||[[resources.cpu_percent,85],[resources.memory_percent,85],[resources.disk_percent,90]].some(([value,threshold])=>Number.isFinite(value)&&value>=threshold)?"warning":platform.supported===true&&[resources.cpu_percent,resources.memory_percent,resources.disk_percent].every(Number.isFinite)?"good":"";
  // Every status has a reason based on the same bounded, read-only snapshot.
  // Optional absence, unavailable readings, and confirmed failure are distinct.
  const say=(en,fa)=>state.lang==="fa"?fa:en;
  const noReport=subject=>say("No "+subject+" entries were returned; this check could not be assessed.","داده‌ای برای این بررسی گزارش نشده؛ وضعیت قابل ارزیابی نیست.");
  const pct=n=>Number.isFinite(n)?num(n,1)+"%":"—";
  const usageReason=(key,reading,limit,extra=[])=>{
    if(!Number.isFinite(reading))return [say("The server did not return a usable "+t(key)+" reading. The cause cannot be established from this report.","سرور مقدار معتبر «"+t(key)+"» گزارش نکرده است. علت از این گزارش قابل تعیین نیست."),...extra];
    return [reading>=limit?say(t(key)+" is "+pct(reading)+", at or above the warning threshold of "+pct(limit)+".",t(key)+" برابر "+pct(reading)+" و در حد یا بالاتر از آستانه هشدار "+pct(limit)+" است."):say(t(key)+" is "+pct(reading)+", below the warning threshold of "+pct(limit)+".",t(key)+" برابر "+pct(reading)+" و پایین‌تر از آستانه هشدار "+pct(limit)+" است."),...extra];
  };
  const componentReasons=(items,label)=>{
    if(!items.length)return [noReport(t(label))];
    const missingRequired=items.filter(x=>x.present===false&&x.optional!==true);
    const missingOptional=items.filter(x=>x.present===false&&x.optional===true);
    const unknown=items.filter(x=>x.present!==true&&x.present!==false);
    const lines=[];
    if(missingRequired.length)lines.push(say("Required components missing: ","اجزای ضروری موجود نیستند: ")+missingRequired.map(x=>x.name).join("، ")+say(". Features that depend on them may not work.",". قابلیت‌های وابسته ممکن است کار نکنند."));
    if(missingOptional.length)lines.push(say("Optional components missing: ","اجزای اختیاری موجود نیستند: ")+missingOptional.map(x=>x.name).join("، ")+say(". This warning does not by itself mean that existing tunnels have failed.",". این هشدار به‌تنهایی به معنای خرابی تونل‌های فعال نیست."));
    if(unknown.length)lines.push(say("Availability could not be verified for: ","دسترسی به این اجزا قابل تأیید نیست: ")+unknown.map(x=>x.name).join("، ")+".");
    if(!lines.length)lines.push(say("All reported required and optional components are available.","همه اجزای ضروری و اختیاری گزارش‌شده موجود هستند."));
    return lines;
  };
  const reasonFa={
    "Configuration missing":"فایل پیکربندی موجود نیست","Configuration empty":"فایل پیکربندی خالی است","Configuration invalid":"پیکربندی نامعتبر است","Configuration unverified":"پیکربندی قابل تأیید نیست",
    "Service unit not found":"فایل واحد سرویس پیدا نشد","Invalid service unit settings":"تنظیمات واحد سرویس نامعتبر است","Unable to load service unit":"بارگذاری واحد سرویس ممکن نشد","Service is masked":"سرویس غیرفعال (masked) شده است",
    "Service ran out of resources":"منابع سرویس تمام شده است","Service startup protocol failed":"پروتکل راه‌اندازی سرویس ناموفق بود",
    "Service timed out":"مهلت اجرای سرویس تمام شد","Process timed out":"مهلت اجرای فرایند تمام شد","Process exited unsuccessfully":"فرایند با خطا پایان یافت","Process terminated by signal":"فرایند با سیگنال خاتمه یافت","Process crashed":"فرایند دچار توقف غیرمنتظره شد",
    "Service watchdog expired":"مهلت نگهبان سرویس تمام شد","Restart rate limit reached":"سقف دفعات راه‌اندازی مجدد پر شد","Process killed due to memory pressure":"فرایند به دلیل فشار حافظه متوقف شد",
    "Start condition not met":"شرط شروع سرویس برقرار نیست","Start condition command failed":"دستور بررسی شرط شروع شکست خورد","Start assertion failed":"شرط الزامی شروع برقرار نیست","Required service or dependency failed":"سرویس یا وابستگی ضروری ناموفق بود","Service was skipped":"اجرای سرویس رد شد",
    "Running or active":"سرویس فعال است","Stopped or not started":"سرویس متوقف است یا هنوز اجرا نشده","Failure reason unavailable":"علت دقیق شکست در گزارش موجود نیست","Service status unavailable":"وضعیت سرویس از systemd دریافت نشد","Starting":"در حال شروع","Stopping":"در حال توقف","Reloading":"در حال بارگذاری مجدد"
  };
  const serviceReason=row=>{
    const reason=typeof row.reason==="string"&&row.reason.trim()?row.reason:say("No specific reason was reported.","علت مشخصی گزارش نشده است.");
    if(state.lang!=="fa")return reason;
    const match=reason.match(/^(.+?)( \(\d+\))?$/);
    return match&&reasonFa[match[1]]?reasonFa[match[1]]+(match[2]||""):reason;
  };
  const configReason=config=>({
    missing:say("Configuration file missing.","فایل پیکربندی پیدا نشده است."),
    empty:say("Configuration file exists but is empty.","فایل پیکربندی وجود دارد اما خالی است."),
    invalid:say("Recorded configuration is invalid.","پیکربندی ثبت‌شده نامعتبر است."),
    unverified:say("The recorded configuration could not be verified safely.","پیکربندی ثبت‌شده به‌صورت ایمن قابل تأیید نبود."),
    "not recorded":say("No configuration was recorded for this unit; some management services do not use a per-tunnel file.","پیکربندی برای این واحد ثبت نشده است؛ بعضی سرویس‌های مدیریتی فایل مخصوص تونل ندارند."),
    present:say("Configuration file is present.","فایل پیکربندی موجود است.")
  })[config]||say("Configuration status was not returned.","وضعیت پیکربندی گزارش نشده است.");
  const serviceReasons=services.length?services.filter(row=>row.status==="failed"||!row.status||row.status==="unknown").map(row=>
    (row.name||"—")+": "+serviceReason(row)+(row.result&&row.result!=="unknown"?" · "+say("systemd result: ","نتیجه systemd: ")+row.result:"")
  ):[noReport(t("doctorServices"))];
  if(services.length&&!serviceReasons.length)serviceReasons.push(say("No reported services are failed or of unknown status. Stopped services may be intentional.","سرویس ناموفق یا با وضعیت نامشخص گزارش نشده است. توقف بعضی سرویس‌ها ممکن است عمدی باشد."));
  const configReasons=services.length?services.filter(row=>["missing","empty","invalid","unverified"].includes(row.config)).map(row=>(row.name||"—")+": "+configReason(row.config)):[noReport(t("doctorConfig"))];
  if(services.length&&!configReasons.length)configReasons.push(say("No missing, empty, invalid or unverified configuration was reported.","پیکربندی مفقود، خالی، نامعتبر یا تأییدنشده گزارش نشده است."));
  const configUnknown=services.filter(row=>!["present","not recorded","missing","empty","invalid","unverified"].includes(row.config));
  if(configUnknown.length)configReasons.push(say("Configuration status unavailable for: ","وضعیت پیکربندی این واحدها در دسترس نیست: ")+configUnknown.map(row=>row.name||"—").join("، ")+".");
  const notRecorded=services.filter(row=>row.config==="not recorded"||!row.config);
  if(notRecorded.length)configReasons.push(say("No per-unit configuration recorded for: ","پیکربندی جداگانه برای این واحدها ثبت نشده: ")+notRecorded.map(row=>row.name||"—").join("، ")+say(". This is expected for some management units.",". در بعضی واحدهای مدیریتی طبیعی است."));
  const backupReasons=!backupKnown?[say("The encrypted/legacy archive counts were not available, so backup presence cannot be verified.","تعداد آرشیوهای رمزگذاری‌شده یا قدیمی در دسترس نبود؛ وجود پشتیبان قابل تأیید نیست.")]:
    backups.encrypted_count? [say("Encrypted archives found: ","آرشیوهای رمزگذاری‌شده موجود: ")+num(backups.encrypted_count)+say(". Legacy archives: ",". آرشیوهای قدیمی: ")+num(backups.legacy_count)+"."]:
    [backups.legacy_count?say("No encrypted archive was found in the default local backup directories; legacy archives found: ","در مسیرهای پیش‌فرض پشتیبان محلی آرشیو رمزگذاری‌شده پیدا نشد؛ آرشیوهای قدیمی موجود: ")+num(backups.legacy_count)+".":say("No encrypted or legacy backup archive was found in the default local backup directories.","در مسیرهای پیش‌فرض پشتیبان محلی هیچ آرشیو رمزگذاری‌شده یا قدیمی پیدا نشد.")];
  if(backupKnown)backupReasons.push(say("This checks local file presence only, not whether an archive can be restored or exists elsewhere.","این بررسی فقط وجود فایل محلی را می‌سنجد؛ امکان بازیابی یا وجود پشتیبان در مسیرهای دیگر را تأیید نمی‌کند."));
  const platformText=[platform.os,platform.version,platform.architecture].filter(Boolean).join(" / ")||"—";
  const hostReasons=[say("Reported platform: ","پلتفرم گزارش‌شده: ")+platformText+".",
    platform.supported===false?say("Outside Kerov’s tested platform matrix: Ubuntu 22.04, 24.04 or 26.04 on AMD64/x86_64.","خارج از پلتفرم‌های آزمایش‌شده Kerov: اوبونتو ۲۲.۰۴، ۲۴.۰۴ یا ۲۶.۰۴ روی AMD64/x86_64."):
    platform.supported===true?say("Platform is in the tested Ubuntu AMD64 matrix.","پلتفرم در فهرست اوبونتو AMD64 آزمایش‌شده است."):
      say("The report did not determine whether this platform is supported.","گزارش مشخص نکرد که این پلتفرم پشتیبانی می‌شود یا خیر.")];
  const memoryFacts=Number.isFinite(resources.memory_available_mib)?[say("Available memory: ","حافظه آزاد: ")+val(resources.memory_available_mib,"MiB")+(Number.isFinite(resources.memory_total_mib)?" / "+val(resources.memory_total_mib,"MiB"):"")]:[];
  const diskFacts=Number.isFinite(resources.disk_free_gib)?[say("Free root filesystem space: ","فضای آزاد فایل‌سیستم ریشه: ")+val(resources.disk_free_gib,"GiB")+(Number.isFinite(resources.disk_total_gib)?" / "+val(resources.disk_total_gib,"GiB"):"")]:[];
  const configTone=services.length?configBad?"warning":services.every(row=>["present","not recorded"].includes(row.config))?"good":"":"";
  const rows=[
    ["cpu",val(resources.cpu_percent,"%"),toneFor(resources.cpu_percent,85),usageReason("cpu",resources.cpu_percent,85)],
    ["ram",val(resources.memory_percent,"%"),toneFor(resources.memory_percent,85),usageReason("ram",resources.memory_percent,85,memoryFacts)],
    ["disk",val(resources.disk_percent,"%"),toneFor(resources.disk_percent,90),usageReason("disk",resources.disk_percent,90,diskFacts)],
    ["doctorDeps",dependencies.length?num(absent(dependencies))+" / "+num(dependencies.filter(d=>!d.optional).length)+" "+t("doctorMissing"):"—",depsTone,componentReasons(dependencies,"doctorDeps")],
    ["cores",cores.length?num(absent(cores))+" / "+num(cores.filter(d=>!d.optional).length)+" "+t("doctorMissing"):"—",coreTone,componentReasons(cores,"cores")],
    ["doctorServices",services.length?num(serviceFailures)+" / "+num(services.length)+" "+t("failed"):"—",serviceTone,serviceReasons],
    ["doctorConfig",services.length?num(configBad)+" / "+num(services.length)+" "+t("advNeedsReview"):"—",configTone,configReasons],
    ["advBackups",backupKnown?num(backups.encrypted_count)+" "+t("advArchives"):"—",backupKnown?backups.encrypted_count?"good":"warning":"",backupReasons]
  ];
  hostReasons.push(...rows.slice(0,3).flatMap(row=>row[3]));
  const detailsBody=reasons=>make("div",{className:"enterprise-doctor-reasons",dir:"auto"},make("strong",{},t("doctorReason")),make("ul",{},reasons.map(reason=>make("li",{dir:"auto"},reason))));
  function expandReason(key){
    const detail=root.querySelector('[data-doctor-reason="'+key+'"]');
    if(!detail)return;
    detail.open=true;detail.querySelector("summary")?.focus({preventScroll:true});detail.scrollIntoView({block:"nearest"});
  }
  const warningEntry=value=>{
    const raw=String(value),lower=raw.toLowerCase();
    let related=[],label=raw;
    if(/cpu/.test(lower)&&/usage/.test(lower))related=rows.filter(r=>r[0]==="cpu");
    else if(/(ram|memory)/.test(lower)&&/usage/.test(lower))related=rows.filter(r=>r[0]==="ram");
    else if(/disk/.test(lower)&&/usage/.test(lower))related=rows.filter(r=>r[0]==="disk");
    else if(/runtime component/.test(lower))related=rows.filter(r=>["doctorDeps","cores"].includes(r[0])&&r[2]!=="good");
    else if(/service configurations?/.test(lower))related=rows.filter(r=>r[0]==="doctorConfig");
    else if(/service(s)? (have )?failed|service status unavailable/.test(lower))related=rows.filter(r=>r[0]==="doctorServices");
    else if(/backup archive/.test(lower))related=rows.filter(r=>r[0]==="advBackups");
    const platformWarning=/platform is not in the tested/.test(lower);
    if(state.lang==="fa"){
      if(related.length)label=related.map(r=>t(r[0])+" · "+labelFor(r[2])).join(" / ");
      else if(platformWarning)label=say(raw,"پلتفرم خارج از فهرست پشتیبانی آزمایش‌شده است.");
      else if(raw==="Tunnel metadata scan reached its local safety limit.")label="بررسی فراداده تونل‌ها به سقف ایمنی محلی رسید.";
      else if(raw==="Service directory scan reached its local safety limit.")label="بررسی فهرست سرویس‌ها به سقف ایمنی محلی رسید.";
      else if(raw==="Service report limited to the first 256 discovered units.")label="گزارش سرویس به ۲۵۶ واحد نخست محدود شده است.";
      else if(/^\d+ invalid or unrecognized tunnel metadata record/.test(raw))label=raw.match(/^\d+/)[0]+" رکورد فراداده تونل نامعتبر یا ناشناخته است.";
    }
    const reasons=platformWarning?hostReasons:related.flatMap(r=>r[3]);
    return make("li",{},glyph("tools"),reasons.length?make("details",{className:"enterprise-doctor-warning-detail"},make("summary",{},label),detailsBody(reasons)):make("span",{dir:"auto"},label));
  };
  const facts=(k,n)=>[k,n];
  const module=(label,icon,tone,metrics,key=label)=>enterpriseLayer(make("div",{className:"adv-doctor-module "+(tone||"unknown"),role:"button",tabindex:"0","aria-label":t(label)+" "+labelFor(tone)+" · "+t("doctorReason"),"aria-controls":"doctor-reason-"+key,
    onclick:()=>expandReason(key),onkeydown:event=>{if(event.key==="Enter"||event.key===" "){event.preventDefault();expandReason(key);}}},
    make("header",{className:"enterprise-module-heading"},glyph(icon),make("strong",{},t(label)),tag(labelFor(tone),tone)),
    make("div",{className:"enterprise-module-facts"},metrics.map(([key,value])=>make("div",{},make("small",{},t(key)),make("strong",{dir:"auto"},value)))),
    ),tone||"unknown","enterprise-doctor-layer","doctor");
  const list=(items,label)=>make("details",{className:"adv-diagnostic-detail"},make("summary",{},t(label)+" · "+num(items.length)),
    items.length?make("ul",{className:"diagnostic-list"},items.map(item=>
      make("li",{},tag(t(item.present===true?"doctorPresent":item.present===false?"doctorMissing":"unknown"),item.present===true?"good":item.present===false?(item.optional?"warning":"bad"):""),
        ltr(item.name)," · ",t(item.optional?"doctorOptional":"doctorRequired")))):message("—"));
  const checklist=([label,summary,tone,reasons])=>make("details",{className:"adv-diag-row "+(tone||"unknown"),"data-doctor-reason":label,id:"doctor-reason-"+label},
    make("summary",{},make("span",{className:"adv-diag-dot","aria-hidden":"true"},tone==="good"?"✓":tone==="warning"||tone==="bad"?"!":"?"),
      make("strong",{},t(label)),make("span",{className:"enterprise-check-value",dir:"auto"},summary),tag(labelFor(tone),tone),glyph("down")),detailsBody(reasons));
  const checkedAt=state.doctorCheckedAt;
  const last=$("enterprise-doctor-time");
  if(last){last.textContent=checkedAt?t("advLastRun")+": "+new Date(checkedAt).toLocaleTimeString(state.lang==="fa"?"fa-IR":"en-GB",{hour:"2-digit",minute:"2-digit"}):t("advRecordedCheck");}
  root.replaceChildren(make("div",{className:"adv-doctor-layout"},
    make("section",{className:"adv-exploded-scene"},
      make("div",{className:"enterprise-layer-title"},make("h3",{},t("entStack")),make("p",{},t("entLayerSubtitle"))),
      make("div",{className:"enterprise-glass-stack adv-machine"},
        module("doctorServices","tools",serviceTone,[facts("entCheckedServices",services.length?num(services.length):"—"),facts("active",countIf(services,x=>x.status==="active")),facts("failed",services.length?num(serviceFailures):"—")]),
        module("entEngineBinaries","cores",coreTone,[facts("entInstalled",countIf(cores,x=>x.present===true)),facts("entRequiredMissing",cores.length?num(absent(cores)):"—"),facts("entOptionalMissing",countIf(cores,x=>x.present===false&&x.optional))],"cores"),
        module("doctorDeps","tunnels",depsTone,[facts("entInstalled",countIf(dependencies,x=>x.present===true)),facts("entRequiredMissing",dependencies.length?num(absent(dependencies)):"—"),facts("entOptionalMissing",countIf(dependencies,x=>x.present===false&&x.optional))]),
        module("entHost","cpu",hostTone,[facts("advPlatform",[platform.os,platform.version].filter(Boolean).join(" ")||"—"),facts("cpu",val(resources.cpu_percent,"%")),facts("ram",val(resources.memory_percent,"%"))],"host"),
        enterprisePlatform("doctor"))),
    make("section",{className:"adv-doctor-checks"},
      make("div",{className:"enterprise-doctor-checklist"},
        make("div",{className:"card-heading"},make("h3",{},t("advChecklist")),make("div",{className:"enterprise-check-totals"},make("small",{},t("total")+" "+num(rows.length)),make("small",{className:"healthy"},t("entHealthyCount")+" "+num(rows.filter(r=>r[2]==="good").length)),make("small",{className:"issues"},t("entIssuesCount")+" "+num(rows.filter(r=>["bad","warning"].includes(r[2])).length)))),
        rows.map(checklist)),
      make("section",{className:"enterprise-doctor-warnings"},make("div",{className:"card-heading"},make("h3",{},t("entDiagnosticWarnings")),make("small",{},num(warnings.length))),
        warnings.length?make("ul",{},warnings.map(w=>warningEntry(w))):rows.some(r=>r[2]==="bad"||r[2]==="warning")?make("ul",{},rows.filter(r=>r[2]==="bad"||r[2]==="warning").map(r=>make("li",{},glyph("tools"),make("button",{type:"button",className:"enterprise-doctor-warning-link",onclick:()=>expandReason(r[0])},t(r[0])+" · "+labelFor(r[2]))))):message(t("doctorNoIssues"))))),
    make("section",{className:"enterprise-diagnostic-snapshot"},make("div",{className:"card-heading"},make("h3",{},t("entReportSnapshot")),make("small",{},checkedAt?new Date(checkedAt).toLocaleString(state.lang==="fa"?"fa-IR":"en-GB"):"—")),
      make("div",{className:"enterprise-report-lines"},rows.map(([label,summary,tone])=>make("div",{},make("time",{},checkedAt?new Date(checkedAt).toLocaleTimeString(state.lang==="fa"?"fa-IR":"en-GB"):"—"),make("span",{className:"enterprise-report-level "+(tone||"unknown")},labelFor(tone)),make("strong",{},t(label)),make("span", {dir:"auto"},summary))))),
    make("section",{className:"adv-doctor-service-list"},make("h3",{},t("entReportDetail")),services.length?
      enterpriseResponsiveTable(["name","status","auditOutcome","doctorReason","ram","doctorCpuTime","doctorRestarts","doctorConfig"].map(t),
        services.map(row=>[ltr(row.name),serviceStatus(row.status),ltr(row.result||"—"),make("span",{dir:"auto"},serviceReason(row)),
          val(row.memory_mib,"MiB"),val(row.cpu_seconds,"s"),num(row.restarts),ltr(row.config||"—")])):message("—")),
    make("div",{className:"adv-doctor-detail-grid"},make("details",{className:"adv-diagnostic-detail","data-doctor-reason":"host",id:"doctor-reason-host"},make("summary",{},t("entHost")+" · "+labelFor(hostTone)),detailsBody(hostReasons)),list(dependencies,"doctorDeps"),list(cores,"cores"),
      make("details",{className:"adv-diagnostic-detail"},make("summary",{},t("advBackups")),make("div",{className:"pulse"},pulse([
        ["doctorEncBackups",num(backups.encrypted_count)],["doctorLegacyBackups",num(backups.legacy_count)]]))))
  );
}

async function runDoctor() {
  if(state.viewer||$("panel").hidden)return;
  const root=$("doctor-result"), control=$("doctor-run"), revision=state.authRevision;
  control.disabled=true;root.replaceChildren(message(t("doctorLoading")));
  try {
    const data=await api("/api/doctor");
    if(state.authRevision!==revision||state.viewer||$("panel").hidden)return;
    state.doctorData=data;state.doctorCheckedAt=Date.now();renderDoctor(data);
  }catch(error){if(state.authRevision===revision)root.replaceChildren(message(tr(error.message)));}
  finally{control.disabled=false;}
}
async function loadAudit() {
  if(state.viewer||$("panel").hidden)return;
  const root=$("audit-result"),control=$("audit-refresh"),revision=state.authRevision;
  control.disabled=true;
  try {
    const data=await api("/api/audit");
    if(state.authRevision!==revision||state.viewer||$("panel").hidden)return;
    state.auditData=data;renderAudit(data);
  }catch(error){if(state.authRevision===revision)root.replaceChildren(message(tr(error.message)));}
  finally{control.disabled=false;}
}
$("doctor-run").addEventListener("click",runDoctor);
$("audit-refresh").addEventListener("click",loadAudit);

const paths4={
  coreHost:"M3 4h18v7H3zM3 13h18v7H3zM7 7h.2M7 16h.2",coreLink:"M10 14l4-4M9 17l-2 2a4 4 0 0 1-6-6l5-5a4 4 0 0 1 6 0M15 7l2-2a4 4 0 0 1 6 6l-5 5a4 4 0 0 1-6 0",
  dockMore:"M4 12h.2M12 12h.2M20 12h.2",navCreate:"M3 5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2zM12 7v10M7 12h10",navStatistics:"M2 19 8 12l5 4 8-11M18 5h3v3",dockGauge:"M3 17a9 9 0 1 1 18 0M12 16l5-6M12 16h.1M6.5 9.5l1 1M12 6v2M17.5 9.5l-1 1",
  search:"M10 3a7 7 0 1 1 0 14 7 7 0 1 1 0-14M15 15l6 6",
  restart:"M4 11a8 8 0 1 1 2 7M4 4v7h7",power:"M12 2v10M6 5a9 9 0 1 0 12 0",
  check:"M4 12l5 5L20 6",reverse:"M21 12H3l7-7M3 12l7 7",direct:"M3 12h18l-7-7M21 12l-7 7",
 topology:"M12 2a3 3 0 1 1 0 6 3 3 0 0 1 0-6M5 16a3 3 0 1 1 0 6 3 3 0 0 1 0-6M19 16a3 3 0 1 1 0 6 3 3 0 0 1 0-6M11 8l-5 8M13 8l5 8",gear:"M10 2h4l1 3 3 1 3-1 2 4-2 2v3l2 2-2 4-3-1-3 1-1 3h-4l-1-3-3-1-3 1-2-4 2-2v-3L1 9l2-4 3 1 3-1zM12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8",overview:"M3 10l9-7 9 7v11h-6v-8H9v8H3z",
 tunnels:"M3 8h18l-5-5M21 16H3l5 5",layers:"M12 2 2 7l10 5 10-5zM2 12l10 5 10-5M2 17l10 5 10-5",horse:"M5 21c-3-7 0-13 6-15l1-4 7 5 2 6-5 2-4-4M7 21h11",ring:"M20 6a9 9 0 1 0 0 12M18 9a5 5 0 1 0 0 6",menu:"M3 6h18M3 12h18M3 18h18",back:"M20 12H4m7-7-7 7 7 7",more:"M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z",download:"M12 3v18m-6-6 6 6 6-6",upload:"M12 21V3m-6 6 6-6 6 6",statistics:"M3 3v18h18M6 15l4-6 4 3 6-8",
 bench:"M4 20V9h4v11zM10 20V4h4v16zM16 20v-7h4v7z",speed:"M13 2 3 14h8l-1 8 11-13h-9z",
 balance:"M3 12h4c6 0 4-7 10-7h4m-3-3 3 3-3 3M7 12c6 0 4 7 10 7h4m-3-3 3 3-3 3",
 tools:"M14 4a6 6 0 0 0-5 8L3 18l3 3 6-6a6 6 0 0 0 8-6l-4 3-4-4 2-4z",
 cores:"M12 2 3 7v10l9 5 9-5V7zM3 7l9 5 9-5M12 12v10",
 settings:"M3 6h4m4 0h10M3 18h10m4 0h4M7 4h4v4H7zM13 16h4v4h-4z",
 cpu:"M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3",
 ram:"M2 6h20v11H2zM6 10v3m4-3v3m4-3v3m4-3v3M5 17v3m5-3v3m5-3v3m4-3v3",
 disk:"M5 4h14l3 10v6H2v-6zM2 14h20M6 17h2",uptime:"M12 3a9 9 0 1 1-.1 0M12 7v5l4 2",
 watchdog:"M2 12h5l3-8 4 16 3-8h5",backup:"M3 15v5h18v-5M12 3v12m-5-5 5 5 5-5",
 restore:"M3 15v5h18v-5M12 15V3m-5 5 5-5 5 5",close:"M5 5l14 14M19 5 5 19",
 notifications:"M4 17h16l-2-4V9a6 6 0 1 0-12 0v4zM10 21h4M12 1v2",
 create:"M12 4v16M4 12h16",runningTunnel:"M6 4v16l14-8z",stoppedTunnel:"M5 5h14v14H5z",
 failedTunnel:"M12 2 2 21h20zM12 9v5m0 3v.4",down:"M5 9l7 7 7-7",up:"M5 15l7-7 7 7",
 mark:"M4 3v18M20 3 6 13l9 8M9 15l4-3c3-2 4 3 8 1M9 18c4-3 7 3 12 0",grip:"M7 5h1m8 0h1M7 12h1m8 0h1M7 19h1m8 0h1"
};
function glyph(key){
  const alias={total:"cores",tune:"settings",coordinator:"bench",peer:"tunnels",mtu:"tunnels",tailscale:"balance",iran:"restore",foreign:"backup",rx:"backup",tx:"restore"};
  if(!document.createElementNS)return make("i",{"aria-hidden":"true"});
  const svg=document.createElementNS("http://www.w3.org/2000/svg","svg"),p=document.createElementNS(svg.namespaceURI,"path");
  for(const [k,v] of Object.entries({viewBox:"0 0 24 24",class:"k-icon","aria-hidden":"true",fill:"none",stroke:"currentColor","stroke-width":"1.8","stroke-linecap":"round","stroke-linejoin":"round"}))svg.setAttribute(k,v);
  if(key==="mark"){
    p.setAttribute("d","M4 3h4v8L18 3h6L13 12l11 9h-6L8 13v8H4z");p.setAttribute("fill","currentColor");p.setAttribute("stroke","none");svg.append(p);
  }else{p.setAttribute("d",paths4[key]||paths4[alias[key]]||paths4.cores);svg.append(p);}return svg;
}
function paintAdvancedIcons(){
  const nodes=[...document.querySelectorAll(".adv-section-nav strong,.adv-section-nav a,.adv-section-nav button,#doctor-run,.adv-balance-actions > button,.adv-balance-actions > details > summary")];
  const icons={tools:"cores",doctor:"watchdog",watchdog:"notifications",cores:"cores",settings:"gear",balance:"balance",advRouteTable:"topology",balStrategy:"settings",balExit:"tunnels",balLogs:"layers",doctorRun:"watchdog",editBalance:"tools",balAutomatic:"restart",balanceManual:"create",ports:"tunnels",balRestart:"restart",balStop:"stoppedTunnel",balRunningActions:"settings"};
  for(const n of nodes){if(!n.querySelector("svg"))n.prepend(glyph(icons[n.dataset.text]||"tools"));}
}
function paintIcons(){
  paintAdvancedIcons();
  for(const n of document.querySelectorAll(".nav-item[data-page],#bottom-tests,#bottom-more")){
    const key=n.id==="bottom-tests"?"dockGauge":n.id==="bottom-more"?"dockMore":n.dataset.page==="tunnels"?"layers":n.dataset.page==="create"?"navCreate":n.dataset.page==="statistics"?"navStatistics":n.dataset.page==="settings"?"gear":n.dataset.page;
    if(!n.querySelector("svg"))n.prepend(glyph(key));
  }
  for(const group of document.querySelectorAll(".nav-group")){const summary=group.querySelector("summary");if(!summary.querySelector("svg"))summary.prepend(glyph(group.dataset.group==="tests"?"dockGauge":"tools"));}
  for(const n of document.querySelectorAll(".brand-mark,.login-glyph"))n.replaceChildren(glyph("mark"));
  for(const [selector,key] of [[".settings-heading .node-icon","settings"],[".fleet .node-icon","tunnels"],["#mobile-nav-toggle>span:last-child","menu"]]){
    for(const n of document.querySelectorAll(selector))n.replaceChildren(glyph(key));
  }
  for(const n of document.querySelectorAll("button.close"))n.replaceChildren(glyph("close"));
  document.querySelector("#create-button>span").replaceChildren(glyph("create"));
  for (const [selector,key] of [["#tile-traffic h2","statistics"],["#tile-fleet h2","layers"],["#tile-recent h2","layers"],["#tile-flow h2","balance"],["#tile-node h2","cores"]]) {
    const heading=document.querySelector(selector);
    if(heading&&!heading.querySelector("svg"))heading.prepend?.(glyph(key));
  }
  if(!$("notice-button").querySelector("svg"))$("notice-button").prepend(glyph("notifications"));
}
function pulse(items){
  return items.map(([label,value])=>make("div",{},make("small",{},t(label)),make("strong",{},ltr(value))));
}
function enterpriseBenchRecords(job){
  if(!job)return state.history.filter(entry=>entry.mode!=="managed").map(entry=>entry.winner||entry.measurement).filter(Boolean);
  if(job.results?.length)return job.results;
  return (job.board?.rows||[]).map((row,index)=>{
    const tuple=job.board.cases?.[index]||[];
    return row?.data?{...row.data,engine:tuple[0],transport:tuple[1],direction:tuple[2],status:row.status}:null;
  }).filter(Boolean);
}
function enterpriseRunMetrics(job){
  const final=enterpriseBenchRecords(job);
  const pts=job?[...(job.raceSamples||[]),...final]:final;
  const observed=(records,key)=>records.map(row=>row[key]).filter(Number.isFinite);
  const peak=arr=>arr.length?Math.max(...arr):null;
  const avg=arr=>arr.length?arr.reduce((a,b)=>a+b,0)/arr.length:null;
  const stat=(key,value,unit,icon)=>make("div",{className:"enterprise-run-stat"},make("span",{},glyph(icon),t(key)),make("strong",{dir:"ltr"},Number.isFinite(value)?num(value,unit==="%"?2:1)+" "+unit:"—"));
  return make("div",{className:"enterprise-run-metrics"},stat("enterprisePeakRX",peak(observed(pts,"mbps")),"Mbps","download"),stat("enterprisePeakTX",peak(observed(pts,"ul_mbps")),"Mbps","upload"),
    stat("advAverageRTT",avg(observed(final,"rtt")),"ms","watchdog"),stat("advAverageLoss",avg(observed(final,"loss")),"%","watchdog"),stat("enterpriseMeanJitter",avg(observed(final,"jitter")),"ms","statistics"));
}
function enterpriseBenchChecklist(job){
  const board=job?.board;
  if(!board)return null;
  const progress=(board.cases||[]).slice(0,8).map(([engine,transport],index)=>{
    const status=board.rows?.[index]?.status,passed=status==="OK",active=!job.finished&&board.index===index;
    const label=status?t("benchState_"+status):t("queue");
    return make("div",{className:"enterprise-case-check"+(passed?" passed":active?" active":""),title:label},make("span",{},enterpriseEngineName(engine)," / ",transport),make("small",{},label),glyph(passed?"check":active?"ring":"ring"));
  });
  return make("div",{className:"enterprise-case-checklist"},progress);
}
function recentBench(){
  const job=benchFlow(state.job?.flow)?state.job:null,scene=advancedRace(job);
  $("last-bench").replaceChildren(scene);
  const board=job?.board,tuple=board?.cases?.[board.index]||[];
  if($("enterprise-bench-active-engine"))setText("enterprise-bench-active-engine",tuple[0]?enterpriseEngineName(tuple[0]):"—");
  if($("enterprise-bench-active-transport"))setText("enterprise-bench-active-transport",tuple[1]||"—");
  document.querySelectorAll("#benchmark-actions [data-plot-direction]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.plotDirection===enterpriseBenchMetric)));
  if($("enterprise-bench-mode-summary"))setText("enterprise-bench-mode-summary",t($("enterprise-bench-mode")?.value||"coordinator")+" · "+t(enterpriseBenchMetric));
  const live=scene.querySelector(".adv-active-test"),host=$("enterprise-bench-live");
  if(live){
    const progress=live.querySelector(".adv-case-progress"),cancel=live.querySelector(":scope > .button");
    host.replaceChildren(make("div",{className:"enterprise-bench-progress-head"},make("h3",{},t("enterpriseLiveProgress")),board?make("strong",{dir:"ltr"},Math.round(100*board.completed/Math.max(1,board.cases.length))+"%"):null),
      progress||message(job?t("workflowActive"):t("advNoSamples")),enterpriseBenchChecklist(job)||make("div",{}),
      cancel||make("div",{}),make("details",{className:"enterprise-bench-active-details"},make("summary",{},t("enterpriseActiveDetails")),live));
  }
  else host.replaceChildren();
  const report=scene.querySelector(".adv-comparison"),title=scene.querySelector(".adv-comparison-title");
  const note=scene.querySelector(".adv-race-note");
  const grid=$("enterprise-bench-report-grid");
  const prior=state.history.filter(entry=>entry.mode!=="managed").slice(0,4);
  const runRows=enterpriseBenchRecords(job),status=job?job.finished?job.code===0?tag(t("enterpriseTestComplete"),"good"):tag(t("results")):tag(t("advRunning"),"warning"):prior.length?tag(t("advHistoric")):null;
  if(report&&title){
    title.remove();
    grid.replaceChildren(make("article",{className:"card enterprise-bench-report"},make("div",{className:"card-heading"},make("h2",{},t("enterpriseRunReport"),status),button([glyph("download"),t("exportCSV")],{disabled:runRows.length?null:"",onclick:()=>exportRows("kerov-benchmark",[[t("engine"),t("advTransport"),"Download (Mbps)","Upload (Mbps)","RTT (ms)","Loss (%)","Jitter (ms)"],...runRows.map(r=>[r.engine,r.transport,r.mbps,r.ul_mbps,r.rtt,r.loss,r.jitter])])})),
      enterpriseRunMetrics(job),make("details",{className:"enterprise-bench-report-extra"},make("summary",{},t("advComparison")),report),note),
      make("article",{className:"card enterprise-bench-prior"},make("div",{className:"card-heading"},make("h2",{},t("enterprisePriorRuns")),button(t("enterpriseRunHistory")+" →",{onclick:()=>$("history-table").scrollIntoView({block:"start"})})),
        prior.length?make("div",{},prior.map(entry=>{const m=entry.winner||entry.measurement||{};return make("div",{className:"enterprise-prior-row"},enterpriseMeasuredIcon(m),make("div",{},make("strong",{},ltr(joined(" / ",m.engine,m.transport))),make("small",{},ltr(enterpriseDateLabel(entry.ts)))),make("bdi",{},Number.isFinite(m.mbps)?"↓ "+metricRate(m.mbps):"—"));})):message(t("noHistory"))));
  }
}
const groupLog={filter:"",level:"any",raw:""};
function filteredLogs(text,filter="",level="any"){
  const terms=filter.toLowerCase().trim().split(/\s+/).filter(Boolean).slice(0,20);
  return text.split(/\r?\n/).filter(line=>{
    const s=line.toLowerCase();
    const kind=/error|fail|fatal|panic|denied|refused|exception|timeout|timed out/.test(s)?"errors":/warn|retry|degrad|slow/.test(s)?"warnings":"otherLines";
    return s.trim()&&(level==="any"||level===kind)&&terms.every(v=>v.length>1&&v[0]==="-"?!s.includes(v.slice(1)):s.includes(v));
  });
}
function logControls(view,refresh,raw){
  const level=make("select",{"aria-label":t("severity"),onchange:e=>{view.level=e.target.value;refresh();}},
    ["any","errors","warnings","otherLines"].map(k=>make("option",{value:k},t(k))));
  level.value=view.level||"any";
  return [make("input",{type:"search",value:view.filter,placeholder:t("logExample"),"aria-label":t("filterLogs"),
      oninput:e=>{view.filter=e.target.value;refresh();}}),level,
    button(t("saveFiltered"),{onclick:()=>downloadText("filtered-logs.txt",filteredLogs(raw(),view.filter,view.level).join("\n"))})];
}
function refreshGroupText(){
  const matches=filteredLogs(groupLog.raw,groupLog.filter,groupLog.level);
  setText("balance-logs",matches.join("\n")||t("logsEmpty"));
  setText("group-total",num(matches.length));
}
async function readGroupLog(){
  try{groupLog.raw=(await api("/api/balance/logs")).logs||"";refreshGroupText();}
  catch(error){setText("balance-logs",tr(error.message));}
}
function groupControls(){
  $("group-filters").replaceChildren(...logControls(groupLog,refreshGroupText,()=>groupLog.raw),
    button(t("logRefresh"),{onclick:readGroupLog}),make("small",{id:"group-total"}));
}
function showNotices(){
  if(!$("panel").hidden){
    const events=timeline.events||[];
    const key="kerov-read-"+state.account;
    let seen=0;try{seen=Number(localStorage.getItem(key))||0;}catch{}
    const unread=events.filter(e=>e.at>seen).length;
    $("notice-count").textContent=num(unread);
    $("ent-mobile-notice-count").textContent=num(unread);$("ent-mobile-notice-count").hidden=unread===0;
    if($("modal").open&&$("event-feed")){
      $("event-feed").replaceChildren(...events.map(e=>make("div",{className:"event-entry"},make("time",{},eventClock(e.at)),ltr(e.name),e.status==="removed"?t("removed"):serviceStatus(e.status))));
    }
  }
}
async function openNotices(){
  showModal(t("notifications"));
  $("modal-body").replaceChildren(button(t("markRead"),{onclick:()=>{
    try{localStorage.setItem("kerov-read-"+state.account,String(timeline.events[0]?.at||0));}catch{}
    showNotices();
  }}),make("div",{id:"event-feed"}));
  showNotices();lastNotice=lastTimeline=0;await readTimeline();
  if($("event-feed")&&!timeline.events.length)setText("event-feed",t("noEvents"));
}
async function showWatch(){
  if(state.viewer)return;
  try{
    const report=await api("/api/watch-report");
    $("watch-report").replaceChildren(tag(report.stale?t("reportStale"):t("reportFresh"),report.stale?"bad":"good"),
      ...pulse([["age",report.age==null?"—":num(report.age)+" s"],["checked",num(report.checks.length)]]),
      ...report.checks.filter(c=>c.problem).map(c=>make("p",{},ltr(c.service+" · "+c.problem+" "+(c.action||"")))),
      ...report.errors.map(e=>message(e)));
  }catch(e){setText("watch-report",tr(e.message));}
}
function printReport(){
  const records=reportPeriod(),rows=reportRows();
  const sheet=$("print-sheet");
  const grid=(heads,values)=>make("table",{},make("thead",{},make("tr",{},heads.map(h=>make("th",{},h)))),
      make("tbody",{},values.map(row=>make("tr",{},row.map(v=>make("td",{},v??"—"))))));
  sheet.replaceChildren(make("h1",{},"Kerov · "+t("statistics")),make("p",{},new Date().toLocaleString(state.lang)),
    make("h2",{},t("volumeReport")),grid(["name","trafficToday","trafficMonth","trafficTotal"].map(t),rows.map(([n,...r])=>[n,...r.map(volume)])),
    make("h2",{},t("archiveTitle")),make("p",{},$("archive-info").textContent),
    grid(["UTC",t("sampleCount"),"↓ Mbps","↑ Mbps","CPU %","RAM %"],records.map(r=>[new Date(r.sample*1000).toISOString().slice(0,10),r.count,r.rx,r.tx,r.cpu,r.ram])));
  document.body.classList.add("printing");
  window.print();
}
window.addEventListener("afterprint",()=>{document.body.classList.remove("printing");$("print-sheet").replaceChildren();});
function bindChart(canvas,source,interval,keys,ceiling){
  if(!canvas.id||!canvas.insertAdjacentElement)return;
  if(!canvas.chart4){
    const out=make("output",{className:"chart-readout",dir:"auto"});
    const cfg=canvas.chart4={zoom:1,out,index:-1,anchor:1};
    const adjust=factor=>{
      cfg.zoom=Math.max(1,Math.min(16,cfg.zoom*factor));
      if(cfg.zoom===1)cfg.anchor=1;
      drawChart(canvas,cfg.source,cfg.interval,cfg.keys,cfg.ceiling);
    };
    const controls=make("div",{className:"plot-controls"},button("−",{"aria-label":t("zoomOut"),onclick:()=>adjust(.5)}),
      button("1×",{"aria-label":t("resetZoom"),onclick:()=>adjust(0)}),button("+",{"aria-label":t("zoomIn"),onclick:()=>adjust(2)}),out);
    if(mobileTopology()&&(canvas.id==="tunnel-chart"||canvas.id==="tunnel-upload-chart")){
      controls.hidden=true;
      const trigger=button(glyph("search"),{className:"button ghost detail-chart-trigger","aria-label":t("zoomIn")+" / "+t("zoomOut"),"aria-expanded":"false",onclick:()=>{controls.hidden=!controls.hidden;trigger.setAttribute("aria-expanded",String(!controls.hidden));}});
      const menu=make("div",{className:"detail-chart-menu"},trigger,controls);
      const header=canvas.parentElement.querySelector("header");header.append(menu);
      // Readout remains visible even when the zoom options are closed.
      canvas.insertAdjacentElement("afterend",out);
    }else canvas.insertAdjacentElement("afterend",controls);
    canvas.tabIndex=0;
    const inspect=ratio=>{
      const rows=cfg.visible;
      if(!rows?.length)return;
      const target=cfg.last-(1-ratio)*cfg.span;
      cfg.index=rows.reduce((a,r,i)=>Math.abs(r.sample-target)<Math.abs(rows[a].sample-target)?i:a,0);
      const row=rows[cfg.index];
      cfg.anchor=Math.min(1,Math.max(0,1-(cfg.source.at(-1).sample-row.sample)/cfg.interval));
      out.textContent=eventClock(row.sample)+" · "+cfg.keys.map(k=>t(k)+" "+num(row[k],2)+(k==="tx"||k==="rx"?" Mbps":"%")).join(" · ");
    };
    const pointerPosition=e=>(e.clientX-canvas.getBoundingClientRect().left-(cfg.left??38))/Math.max(1,(cfg.right??canvas.clientWidth-17)-(cfg.left??38));
    canvas.addEventListener("pointermove",e=>inspect(pointerPosition(e)));
    canvas.addEventListener("pointerdown",e=>inspect(pointerPosition(e)));
    canvas.addEventListener("keydown",e=>{
      if(["+","-","ArrowLeft","ArrowRight"].includes(e.key)){
        e.preventDefault();
        if(e.key.length===1)adjust(e.key==="+"?2:.5);
        else if(cfg.visible.length){
          const i=Math.max(0,Math.min(cfg.visible.length-1,cfg.index+(e.key==="ArrowLeft"?-1:1)));
          inspect(1-(cfg.last-cfg.visible[i].sample)/cfg.span);
        }
      }
    });
    cfg.reset=controls.children[1];
  }
  const cfg=canvas.chart4;
  if(cfg.interval!==interval){cfg.zoom=1;cfg.anchor=1;cfg.out.textContent="";}
  Object.assign(cfg,{source,interval,keys,ceiling});
  cfg.reset.textContent=cfg.zoom+"×";
  return cfg;
}
$("ent-mobile-notices").addEventListener("click",openNotices);
$("ent-status-shortcut").addEventListener("change",()=>{$("status-filter").value=$("ent-status-shortcut").value;renderTunnels(true);});
$("notice-button").addEventListener("click",openNotices);
$("watch-refresh").addEventListener("click",showWatch);
$("report-pdf").addEventListener("click",printReport);
$("verify-cores").addEventListener("click",()=>navigate("cores"));
$("core-export").addEventListener("click",()=>exportRows("kerov-cores",[["core","installed","version","sha256","bundle_match"],
  ...Object.entries(state.inventory||{}).map(([k,r])=>[k,r.installed,r.version,r.sha256,r.match])]));

const tileNames=["resourcesLabel","traffic","fleet","recent","flow","node"];
const tiles=new Map(tileNames.map(k=>[k,k==="resourcesLabel"?$("gauges"):$("tile-"+k)]));
let order=tileNames.slice(),dragKey=null;
function validOrder(keys){
  return Array.isArray(keys)&&keys.length===tileNames.length&&new Set(keys).size===keys.length&&keys.every(k=>tiles.has(k));
}
function applyOrder(keys,save=true){
  if(!validOrder(keys))return;
  order=keys.slice();
  const custom=order.some((v,i)=>v!==tileNames[i]);
  $("overview").classList.toggle("custom-grid",custom);
  const lead=document.querySelector(".overview-lead"),grid=document.querySelector(".dashboard-grid");
  lead.hidden=grid.hidden=custom;
  if(custom){
    for(const k of order)$("overview").append(tiles.get(k));
  }else if(save){
    lead.append(tiles.get("flow"),tiles.get("node"));
    grid.before($("gauges"));
    grid.append(tiles.get("traffic"),tiles.get("fleet"),tiles.get("recent"));
  }
  if(save)try{localStorage.setItem("kerov-layout-3",JSON.stringify(order));}catch{}
  drawOrder();
  if(save)requestAnimationFrame(drawLivePage);
}
function moveTile(key,index){
  if(!tiles.has(key)||index<0||index>=order.length)return;
  const next=order.filter(k=>k!==key);
  next.splice(index,0,key);applyOrder(next);
  $("order-"+key)?.focus();
}
function drawOrder(){
  $("order-list").replaceChildren(...order.map((key,i)=>{
    const up=button(glyph("up"),{"aria-label":t("moveUp")+" "+t(key),onclick:()=>moveTile(key,i-1)});
    const down=button(glyph("down"),{"aria-label":t("moveDown")+" "+t(key),onclick:()=>moveTile(key,i+1)});
    up.disabled=i===0;down.disabled=i===order.length-1;
    return make("div",{className:"order-row",id:"order-"+key,tabindex:"-1",draggable:"true",
      ondragstart:e=>{dragKey=key;e.dataTransfer.setData("text/plain",key);},
      ondragover:e=>{if(dragKey)e.preventDefault();},ondragend:()=>{dragKey=null;},
      ondrop:e=>{e.preventDefault();moveTile(dragKey,i);dragKey=null;}},
      make("span",{},glyph("grip"),t(key)),up,down);
  }));
}
function archiveRows(data,days,now){
  const end=Math.floor(now/86400)*86400;
  const byDate=new Map(data.map(r=>[r.sample,r]));
  return Array.from({length:days},(_,i)=>{
    const sample=end-(days-1-i)*86400;
    return byDate.get(sample)||{sample,count:0};
  });
}
function reportPeriod(){
  return archiveRows(timeline.daily||[],Number($("archive-span").value)||7,state.snapshot.metrics.sample||Date.now()/1000);
}
function renderArchive(){
  const rows=reportPeriod(),real=rows.filter(r=>r.count);
  const chart=$("archive-chart");
  const key=JSON.stringify([state.lang,rows,timeline.persistent,chart.getBoundingClientRect().width,document.documentElement.dataset.theme,displayPrefs.accent]);
  if(state.archiveKey===key)return;
  state.archiveKey=key;
  drawChart(chart,rows,(rows.length-1)*86400);
  $("archive-info").textContent=(timeline.persistent===false?t("archiveError")+" · ":"")+t("sampledDays")+" "+num(real.length)+" · "+t("missingDays")+" "+num(rows.length-real.length);
  $("archive-details").replaceChildren(...["rx","tx","cpu","ram"].map(k=>{
    const known=real.filter(r=>Number.isFinite(r[k])), n=known.reduce((a,r)=>a+r.count,0);
    const avg=n?known.reduce((a,r)=>a+r[k]*r.count,0)/n:null;
    return make("div",{},make("small",{},t(k)),make("strong",{},ltr(n?num(avg,2)+(["rx","tx"].includes(k)?" Mbps":" %"):"—")));
  }));
}
function renderOps(rows){
  $("ops").hidden=!state.operator;
  if(!state.operator)return;
  const filtered=rows.filter(r=>r.engine!=="manual-ip");
  const pages=Math.max(1,Math.ceil(filtered.length/24));
  const page=state.opsPage=Math.max(0,Math.min(pages-1,state.opsPage||0));
  const portion=filtered.slice(page*24,page*24+24);
  const key=JSON.stringify([state.lang,page,pages,portion.map(r=>[r.name,r.status])]);
  if(state.opsKey===key)return;
  state.opsKey=key;
  const controls=[];
  if(pages>1){
    const turn=delta=>{state.opsPage+=delta;renderOps(state.snapshot.tunnels);};
    const back=button(t("pagePrev"),{onclick:()=>turn(-1)}),next=button(t("pageNext"),{onclick:()=>turn(1)});
    back.disabled=!page;next.disabled=page===pages-1;
    controls.push(make("div",{className:"op-row"},back,ltr(num(page+1)+" / "+num(pages)),next));
  }
  $("ops").replaceChildren(...controls,...portion.map(r=>
    make("div",{className:"op-row"},ltr(joined(" · ",r.name,r.status)),...(r.status==="active"?["restart","stop"]:["start"]).map(action=>
      button(t(action),{onclick:async e=>{
        if(!confirm(t(action)+" · "+r.name+"?"))return;
        const b=e.currentTarget;b.disabled=true;
        try{await api("/api/tunnel/"+encodeURIComponent(r.name)+"/"+action,{});toast(t("batchOK"));poll();}
        catch(err){toast(tr(err.message),true);}finally{b.disabled=false;}
      }})))));
}
$("archive-span").addEventListener("change",renderArchive);
$("archive-csv").addEventListener("click",()=>exportRows("kerov-daily",[["UTC","samples","RX Mbps","TX Mbps","CPU %","RAM %"],
  ...reportPeriod().map(r=>[new Date(r.sample*1000).toISOString().slice(0,10),r.count,r.rx,r.tx,r.cpu,r.ram])]));
$("order-reset").addEventListener("click",()=>applyOrder(tileNames));
initDisplay();
try{applyOrder(JSON.parse(localStorage.getItem("kerov-layout-3")),false);}catch{}
updateLanguage();
api("/api/session").then(showPanel).catch(showLogin);

if(typeof matchMedia==="function")matchMedia("(max-width:850px)").addEventListener?.("change",()=>{if(state.page==="tunnels")renderTunnels(true);if(state.page==="overview"){topology.overview.closed=mobileTopology();topology.overview.offset=0;renderOverview();}});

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
  referenceThroughput:["Throughput","توان عملیاتی"],referenceLatency:["Latency","تأخیر"],referenceTunnel:["Tunnel","تونل"],referenceDetails:["Details","جزئیات"],referencePort:["Port","پورت"],totalDownload:["Total download","مجموع دانلود"],totalUpload:["Total upload","مجموع آپلود"],mobileOverviewHint:["Tunnels, traffic and network health at a glance","تونل‌ها، ترافیک و سلامت شبکه در یک نگاه"],bandwidth:["Bandwidth","پهنای باند"],networkCapacity:["Network","شبکه"],capacityUnavailable:["Capacity not reported","ظرفیت گزارش نشده"],navControls:["Panel controls","کنترل‌های پنل"],rosterRoute:["Route","مسیر"],rosterTraffic:["Traffic","ترافیک"],rosterTitle:["Tunnel Management","مدیریت تونل"],rosterHint:["Connected services & routing fabric","سرویس‌های متصل و مسیرهای شبکه"],brandCaption:["Tunnel Manager","مدیریت تونل"],mobileBrandCaption:["Network Tunnel Manager","مدیریت تونل شبکه"],navTests:["Tests","تست‌ها"],navTools:["Tools","ابزارها"],
  tunnelDetailsTitle:["Tunnel Details","جزئیات تونل"],createShort:["Create","ایجاد"],reportsShort:["Reports","گزارش‌ها"],networkOverview:["Network Overview","نمای کلی شبکه"],
  liveTopology:["Live tunnel topology","توپولوژی زنده تونل‌ها"],nodesOnline:["Nodes online","گره‌های متصل"],issues:["Issues","ایرادات"],
  bandwidthFlow:["Bandwidth Flow","جریان پهنای باند"],serverCapacity:["Server Capacity","ظرفیت سرور"],
  topologySearch:["Search a tunnel or page…","جستجوی تونل یا صفحه…"],serviceRoster:["Service roster","فهرست سرویس‌ها"],
  entFabric:["Network fabric","نمای شبکه"],entFabricHint:["Live tunnel topology, measured traffic and service status","نقشهٔ زندهٔ تونل‌ها، ترافیک اندازه‌گیری‌شده و وضعیت سرویس"],
  entActiveTunnels:["Active tunnels","تونل‌های فعال"],entMedianRTT:["Median RTT","میانهٔ تأخیر"],entRecentEvents:["Recent events","رویدادهای اخیر"],
  entLocal:["Local host","سرور محلی"],entEngines:["Tunnel engines","موتورهای تونل"],entEndpoints:["Endpoints","مقصدها"],entEndpoint:["Remote endpoint","آدرس مقصد"],entLinkLayer:["Transport","ترنسپورت"],
  entRouteView:["Route visualization","نمای مسیر"],entSelected:["Selected","انتخاب‌شده"],entMeasured:["Measured traffic","ترافیک اندازه‌گیری‌شده"],
  entOpenDetails:["Open details","نمایش جزئیات"],entLocalPort:["Listen port","پورت شنود"],entHealth:["Service health","سلامت سرویس"],
  topologyCore:["KEROV Core","هستهٔ KEROV"],routeOnline:["Route online","مسیر متصل"],remoteSite:["Remote site","مقصد"],
  createFourSteps:["Set up a network tunnel in four steps","راه‌اندازی تونل در چهار مرحله"],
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
  const full=state.page==="statistics";
  if(fetchingTimeline || Date.now()-(full?lastTimeline:lastNotice)<12000 || $("panel").hidden )return;
  fetchingTimeline=true;
  const revision=state.authRevision;
  try{
    const next=await api(full?"/api/timeline":"/api/notices");
    if(revision!==state.authRevision)return;
    timeline=full?next:{...timeline,events:next.events||[]};lastNotice=Date.now();if(full)lastTimeline=lastNotice;showNotices();
    if(state.page==="overview")renderEnterpriseEvents();
    if(state.page==="statistics")renderStatistics();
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
const num = (value, digits = 0) => Number.isFinite(value)
  ? new Intl.NumberFormat(state.lang, {maximumFractionDigits:digits}).format(value) : "—";
const rate = value => num(value, value < 1 ? 3 : 1);
const displayNumber = (value, digits = 1) => Number.isFinite(value)
  ? new Intl.NumberFormat("en-US",{maximumFractionDigits:digits}).format(value) : "—";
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
  renderOverview();
  renderTunnels(true);
  renderActions();
  renderHistory();
  renderCores();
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
  setText("page-title",t(state.page==="tunnelDetail"?"tunnelDetailsTitle":page==="tunnels"?"rosterTitle":page));
  const mobileToggle=$("mobile-nav-toggle");mobileToggle.dataset.act=state.page==="tunnelDetail"?"back-tunnels":"mobile-navigation";mobileToggle.setAttribute("aria-label",t(state.page==="tunnelDetail"?"wizardPrevious":"panelNav"));
  mobileToggle.querySelector("span:last-child")?.replaceChildren(glyph(state.page==="tunnelDetail"?"back":"menu"));
  setText("mobile-nav-label",t(page));
  setText("page-summary",t(page==="tunnels"?"rosterHint":page+"Desc"));
  $("panel").dataset.page=state.page;
  $("tunnel-layout").hidden=state.page==="tunnelDetail";$("tunnel-stats").hidden=state.page==="tunnelDetail";document.querySelector(".tunnel-counts-details").hidden=state.page==="tunnelDetail";
  const navigationPage=state.page==="create"?"create":page;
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
function syncLiveMotion() {
  const panel=$("panel");
  const age=Date.now()/1000-state.snapshot?.metrics?.sample;
  panel.dataset.liveMotion=String(!panel.hidden&&state.live&&state.status==="live"&&Number.isFinite(age)&&age>=-20&&age<20&&!document.hidden);
  for(const label of panel.querySelectorAll(".topo-core-label>small"))label.textContent=t(state.live?state.status:"livePaused");
}

function updateStatus() {
  syncLiveMotion();
  const badge = $("live-badge");
  badge.classList.toggle("offline", state.status === "stale" || !state.live);
  const statusLabel=t(state.live ? state.status : "livePaused");
  badge.querySelector("span").textContent = statusLabel;
  badge.setAttribute("aria-label",statusLabel);badge.dataset.short=state.live&&state.status==="live"?(state.lang==="fa"?"زنده":"Live"):statusLabel;
  const liveToggle = $("live-toggle");
  liveToggle.setAttribute("aria-label",t(state.live ? "pauseLive" : "resumeLive"));
  liveToggle.setAttribute("aria-pressed",String(!state.live));
  liveToggle.querySelector("path").setAttribute("d",state.live?"M8 5v14M16 5v14":"M6 4l13 8-13 8Z");
}

function showLogin() {
  for(const [kind,m] of Object.entries(topology)){m.selected=null;m.offset=0;m.closed=kind==="overview"&&mobileTopology();delete m.rows;delete m.tab;}
  state.authRevision++;
  state.auditData=state.doctorData=state.otpData=null;state.doctorCheckedAt=null;
  for(const id of ["doctor-result","audit-result","otp-account-status"])$(id).replaceChildren();

  $("scope-body").replaceChildren();state.inventory={};groupLog.raw="";groupLog.filter="";groupLog.level="any";
  for(const id of ["notice-count","core-grid","core-info","balance-logs","group-filters","watch-report","route-counts","last-bench","print-sheet","modal-body"])$(id).replaceChildren();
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
  for(const id of ["changes","history-table","volume-report","batch-result","tunnel-detail","alerts","enterprise-stat-kpis","enterprise-engine-bars","enterprise-engine-rows"])$(id).replaceChildren();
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
  state.snapshot = {metrics:{},tunnels:[]};
  $("panel").hidden = true;
  syncLiveMotion();
  $("login").hidden = false;
  if ($("modal").open) $("modal").close();
  if ($("creation-dialog").open) $("creation-dialog").close();
  $("password").value = "";
  $("password").type = "password";
  updatePasswordToggle();
}

function showPanel(identity) {
  state.account=identity.username||"admin";
  setText("current-panel-account",state.account);
  state.operator=identity.role==="operator";
  $("access-banner").dataset.text=state.operator?"operatorLabel":"viewerLabel";
  $("access-banner").textContent=t($("access-banner").dataset.text);
  state.viewer=identity.viewer===true;
  $("panel").classList.toggle("viewer",state.viewer);
  $("access-banner").hidden=!state.viewer;
  $("scope-panel").hidden=state.viewer;
  document.querySelector(".brand small").textContent=identity.version||"v6.6.0";
  state.live=true;
  updateStatus();
  $("panel").hidden = false;
  syncLiveMotion();
  $("login").hidden = true;
  setText("login-error", "");
  navigate(state.page);
  poll();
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
  state.page = page;
  if (page !== "create" && $("creation-dialog").open) $("creation-dialog").close();
  renderPageHeader();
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
      state.cores=cores;state.inventory=inventory;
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
    if(document.visibilityState!=="hidden")readTimeline();
    state.status = snapshot.metrics.sample
      ? (Date.now() / 1000 - snapshot.metrics.sample < 20 ? "live" : "stale") : "loading";
    if (document.visibilityState !== "hidden" && !document.querySelector("dialog[open]")) drawLivePage();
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
  const top = 12, bottom = rect.height - 24, right = rect.width - 17;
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
  ctx.font = "12px Vazirmatn, sans-serif";
  ctx.fillStyle = shade("--muted");
  ctx.strokeStyle = shade("--chart-grid");
  const precision=max>=10?0:max>=1?1:3;
  const ticks=Math.min(5,Math.max(2,Math.floor((bottom-top)/14)));
  const tickLabels=Array.from({length:ticks+1},(_,i)=>num(max*(1-i/ticks),precision)+(canvas.id==="traffic-chart"?" Mbps":""));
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
    const tick=span>86400 && Number.isFinite(last)?new Date((last-seconds)*1000).toLocaleDateString(state.lang,{timeZone:"UTC",month:"short",day:"numeric"}):(canvas.id==="traffic-chart"||span>=3600) && Number.isFinite(last) ? new Date((last-seconds)*1000).toLocaleTimeString(state.lang,{hour:"2-digit",minute:"2-digit"}) : "−"+num(seconds)+t("secondsUnit");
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
    const fill = color + (canvas.id==="traffic-chart"||detailChart?"90":"28");
    const points = visible.filter(sample => Number.isFinite(sample[key])).map(sample => [
      right - (right - left) * (last - sample.sample) / span,
      bottom - (bottom - top) * sample[key] / max
    ]);
    if (!points.length) continue;
    ctx.beginPath();
    const gap=(right-left)*(full>86400?125000:full>120?95:15)/span;
    points.forEach(([x,y],i)=>{if(!i||x-points[i-1][0]>gap){ctx.moveTo(x,y);return;}const [px,py]=points[i-1],mid=(x-px)*.44;if(canvas.id==="traffic-chart"||detailChart)ctx.bezierCurveTo(px+mid,py,x-mid,y,x,y);else ctx.lineTo(x,y);});
    if(canvas.id==="traffic-chart"&&rect.width>=480){
      // Low depth, perspective-style ribbon from each pair of actual measurements.
      // Break at missing readings rather than joining unrelated samples.
      const depthX=8,depthY=9;
      const mesh=ctx.createLinearGradient(0,top,0,bottom);
      mesh.addColorStop(0,color+"75");mesh.addColorStop(1,color+"08");
      for(let i=1;i<points.length;i++){
        const [x0,y0]=points[i-1],[x1,y1]=points[i];if(x1-x0>gap)continue;
        ctx.beginPath();ctx.moveTo(x0,y0);ctx.lineTo(x1,y1);ctx.lineTo(x1+depthX,y1-depthY);ctx.lineTo(x0+depthX,y0-depthY);ctx.closePath();
        ctx.fillStyle=mesh;ctx.fill();
        ctx.strokeStyle=color+"55";ctx.lineWidth=.6;ctx.stroke();
        ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x1,bottom);ctx.strokeStyle=color+"20";ctx.stroke();
      }
      ctx.beginPath();points.forEach(([x,y],i)=>i&&x-points[i-1][0]<=gap?ctx.lineTo(x,y):ctx.moveTo(x,y));
    }
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.shadowColor = color;
    ctx.shadowBlur = canvas.id==="traffic-chart"||detailChart ? 8 : 0;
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
  const measuredPings=rows.filter(r=>r.status==="active"&&r.peer).map(r=>state.tunnelPings.get(r.name)?.latency).filter(Number.isFinite).sort((a,b)=>a-b);
  const mid=Math.floor(measuredPings.length/2),median=measuredPings.length?(measuredPings.length%2?measuredPings[mid]:(measuredPings[mid-1]+measuredPings[mid])/2):null;
  setText("ent-overview-rtt",Number.isFinite(median)?displayNumber(median)+" ms":"—");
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
  $("fleet-tunnels").replaceChildren(...fleet.map(row =>
    button(make("span",{className:"fleet-row-inner"},make("bdi",{},row.name),serviceStatus(row.status)),
      {className:"fleet-row",onclick:() => openTunnel(row.name)})));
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
    make("time",{dir:"auto"},eventClock(item.at)))):[message(t("noEvents"))]));
}
function headlineRate(v){return Number.isFinite(v)&&v>=1000?displayNumber(v/1000,2)+" Gb/s":Number.isFinite(v)?displayNumber(v,1)+" Mb/s":"—";}
function overviewSamples(){const merged=new Map();for(const point of timeline.samples||[])if(Number.isFinite(point.sample))merged.set(point.sample,point);for(const point of state.samples||[])if(Number.isFinite(point.sample))merged.set(point.sample,point);return [...merged.values()].sort((a,b)=>a.sample-b.sample);}
function updateChartRange() {
  const caption = state.lang==="fa"?"جریان زنده · "+num(state.range>=60?state.range/60:state.range)+" "+t(state.range>=60?"mins":"secondsUnit"):"Live flow (last "+(state.range>=60?num(state.range/60)+" min":num(state.range)+" s")+")";
  setText("traffic-range-label",caption);
  $("overview-range").value=String(state.range);
  for(const opt of $("overview-range").options){const v=Number(opt.value);opt.textContent=v>=60?num(v/60)+" "+t("mins"):num(v)+t("secondsUnit");}
  document.querySelectorAll("[data-range]").forEach(control => {
    const value = Number(control.dataset.range);
    control.textContent = num(value) + t("secondsUnit");
    control.setAttribute("aria-pressed",String(state.range === value));
  });
  drawChart($("traffic-chart"),overviewSamples(),state.range);
}

function serviceStatus(status) {
  if (status === "unknown") return tag(state.lang==="fa" ? "نامشخص" : "Unknown","");
  if (status === "active") return tag(t("activeService"),"good");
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
function rosterTable(rows){
  const headers=["",t("name"),t("engine"),t("status"),t("endpoint"),"RX (Mbps)","TX (Mbps)",t("referencePort"),""];
  return make("div",{className:"table-scroll v7-roster-wrap"},make("table",{className:"v7-roster"},
    make("thead",{},make("tr",{},headers.map(h=>make("th",{scope:"col"},h)))),
    make("tbody",{},rows.map(row=>make("tr",{"data-roster-row":row.name},
      make("td",{},row.engine==="manual-ip"?null:make("input",{type:"checkbox","data-pick":row.name,"aria-label":row.name,onchange:event=>{if(event.target.checked)chosen.add(row.name);else chosen.delete(row.name);updateBatch();}})),
      make("td",{},button(ltr(row.name),{className:"button roster-name","aria-label":t("inspect")+" "+row.name,onclick:()=>selectTopology(row.name,"roster")})),
      make("td",{},ltr(enterpriseEngineName(row.engine))),make("td",{},serviceStatus(row.status)),make("td",{className:"ent-roster-endpoint"},ltr(row.endpoint)),
      make("td",{"data-roster-rx":""},rosterRate(row.throughput?.[0])),
      make("td",{"data-roster-tx":""},rosterRate(row.throughput?.[1])),
      make("td",{},ltr(actualListenPort(row))),
      make("td",{},button("⋯",{className:"button roster-ellipsis","aria-label":t("inspect")+" "+row.name,onclick:()=>openTunnel(row.name)}))
    )))));
}
function renderTunnels(always = false) {
  const query = $("tunnel-search").value.trim().toLowerCase();
  const status = $("status-filter"), engine = $("engine-filter");
  const selectedStatus = status.value, selectedEngine = engine.value;
  const tunnels = state.snapshot.tunnels;
  const engines = [...new Set(tunnels.map(row => row.engine))].sort();
  const stats = [
    ["total",num(tunnels.length),"◫"],["runningTunnel",num(tunnels.filter(row => row.status === "active").length),"↗"],
    ["totalDownload",headlineRate(state.snapshot.metrics.rx),"↓"],["totalUpload",headlineRate(state.snapshot.metrics.tx),"↑"],
    ["failedTunnel",num(tunnels.filter(row => row.status === "failed").length),"!"]
  ];
  const tally = $("tunnel-stats");
  const tallyKey = JSON.stringify([state.lang,stats]);
  if (tally.dataset.key !== tallyKey) {
    tally.dataset.key = tallyKey;
    tally.replaceChildren(...stats.map(([label,count,icon]) =>
    make("article",{className:"card metric tally"},make("div",{className:"metric-info"},
      make("span",{},t(label)),make("strong",{},count)),make("span",{className:"node-icon","aria-hidden":"true"},glyph(label==="totalDownload"?"download":label==="totalUpload"?"upload":label)))));
  }
  const filterKey = JSON.stringify([state.lang,engines]);
  if (filterKey !== state.filterKey) {
    state.filterKey = filterKey;
    status.replaceChildren(...[["","filterStatus"],["active","activeService"],["inactive","inactive"],["failed","failed"],["activating","activating"],["unknown","unknown"]]
      .map(([id,label]) => make("option",{value:id},t(label))));
    engine.replaceChildren(make("option",{value:""},t("filterEngine")),...engines.map(id => make("option",{value:id},id)));
    status.value = selectedStatus;
    engine.value = engines.includes(selectedEngine) ? selectedEngine : "";
  }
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
    card.querySelector('[data-live="rx"]').textContent = metricRate(row.throughput?.[0]);
    card.querySelector('[data-live="tx"]').textContent = metricRate(row.throughput?.[1]);
    card.querySelector('[data-live="today"]').textContent = volume(sumTraffic(row.traffic?.today));
    card.querySelector('[data-live="ping"]').textContent = pingLabel(row);
  });
  for(const tr of $("tunnels-table").querySelectorAll("[data-roster-row]")){const row=rows.find(r=>r.name===tr.dataset.rosterRow);if(!row)continue;tr.querySelector("[data-roster-rx]").textContent=rosterRate(row.throughput?.[0]);tr.querySelector("[data-roster-tx]").textContent=rosterRate(row.throughput?.[1]);}
  renderRosterTopology();
}

function renderActions() {
  const specs = [
    ["benchmark-actions",[["coordinator","◴"],["peer","⇥"],["overal-smart","✓"],["speed","◉"]]],
    ["tool-actions",[["direct-multi","⇄"],["tailscale","⇄"],["watchdog","⌁"],["mtu","↔"],["tune","⌘"],["backup","↓"],["restore","↑"]]]
  ];
  for (const [target, cards] of specs) {
    $(target).replaceChildren(...cards.map(([key,icon]) => make("article",{className:"card tool-card"},
      make("span",{className:"node-icon","aria-hidden":"true"},glyph(key)), make("h2",{},t(key)),make("p",{},t(key + "Desc")),
      button(t(key==="coordinator"?"enterpriseRunBenchmark":"toolOpen"),{onclick:() => key === "speed" ? navigate("speed") : key === "tailscale" ? openTailscale() : key === "direct-multi" ? openDirect() : openFlow(key)},key==="coordinator"?"primary":"ghost"))));
  }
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
  entStack:["Software layers","لایه‌های نرم‌افزاری"],
  entStackHint:["Application stack & reported health","لایه‌های نرم‌افزار و سلامت گزارش‌شده"],
  entCoreInventory:["Installed engines","موتورهای نصب‌شده"],
  entCoreDetails:["Engine details","جزئیات موتور"],
  entSelectCore:["Select engine","انتخاب موتور"],
  entVerified:["Verified builds","نسخه‌های تأییدشده"],
  entIdentity:["Identity","هویت"],entPermissions:["Permissions","مجوزها"],
  entSecurity:["Security","امنیت"],entSecuritySubtitle:["TOTP · audit · backup","ورود دومرحله‌ای، گزارش و پشتیبان"],
  entSecurityPosture:["Security & access","امنیت و دسترسی"],
  entSecurityHint:["Review account permissions and sign-in protection without changing server privileges.","مجوز حساب‌ها و امنیت ورود را بدون تغییر سطح دسترسی سرور بررسی کنید."],
  entRoot:["Root access","دسترسی روت"],entRootPreserved:["Unchanged","بدون تغییر"],
  entPerAccount:["Per-account TOTP","ورود دومرحله‌ای هر حساب"],entLocal:["Local","محلی"],
  entBackupRestore:["Backup & restore","پشتیبان و بازیابی"],
  entUpdates:["Updates","به‌روزرسانی"],entUpdateHint:["Use Update Kerov in the CLI for release updates. Existing access and tunnel configuration are preserved by the installer.","برای دریافت نسخهٔ جدید از Update Kerov در CLI استفاده کنید. نصب‌کننده سطح دسترسی و پیکربندی تونل‌ها را حفظ می‌کند."],
  entRouteEditor:["Route editor","ویرایشگر مسیر"],
  entBackends:["Backends","مسیرهای خروجی"],
  entDiagnosticWarnings:["Reported warnings","هشدارهای گزارش‌شده"],
  entFilePath:["Binary path","مسیر فایل اجرایی"],
  entVersion:["Version","نسخه"]
});
let enterpriseGlassSerial=0,enterpriseCoreSelection=null;
if(typeof matchMedia==="function"){
  const settingsNarrow=matchMedia("(max-width:850px)");
  const setSettingsDrawers=()=>document.querySelectorAll("#settings .enterprise-setting-details").forEach(d=>{d.open=!settingsNarrow.matches;});
  setSettingsDrawers();settingsNarrow.addEventListener?.("change",setSettingsDrawers);
}
function enterpriseGlassArt(tone="unknown") {
  const id="ent-glass-"+(++enterpriseGlassSerial);
  const svg=advancedSVG("svg",{class:"enterprise-glass-art "+tone,viewBox:"0 0 640 100",preserveAspectRatio:"none","aria-hidden":"true"});
  const defs=advancedSVG("defs"),gradient=(suffix,stops)=>{
    const g=advancedSVG("linearGradient",{id:id+suffix,x1:"0",y1:"0",x2:"0.12",y2:"1"});
    for(const [offset,cls] of stops)g.append(advancedSVG("stop",{offset,class:cls}));
    defs.append(g);
  };
  gradient("-top",[["0%","ent-glass-tip"],["50%","ent-glass-clear"],["100%","ent-glass-middle"]]);
  gradient("-front",[["0%","ent-glass-middle"],["65%","ent-glass-clear"],["100%","ent-glass-tip"]]);
  svg.append(defs,
    advancedSVG("path",{class:"enterprise-glass-bottom",d:"M 9 60 L 313 98 Q 320 99 327 98 L 631 60 L 631 89 L 327 100 L 313 100 L 9 89 Z"}),
    advancedSVG("path",{class:"enterprise-glass-face",d:"M 9 45 L 314 5 Q 320 4 326 5 L 631 45 Q 637 46 637 52 L 637 72 Q 637 79 631 80 L 326 99 Q 320 100 314 99 L 9 80 Q 3 79 3 72 L 3 52 Q 3 46 9 45 Z",fill:"url(#"+id+"-front)"}),
    advancedSVG("path",{class:"enterprise-glass-surface",d:"M 9 45 L 314 5 Q 320 4 326 5 L 631 45 Q 642 50 631 54 L 326 79 Q 320 80 314 79 L 9 54 Q -2 50 9 45 Z",fill:"url(#"+id+"-top)"}),
    advancedSVG("path",{class:"enterprise-glass-highlight",d:"M 9 45 L 314 5 Q 320 4 326 5 L 631 45 M 9 80 L 314 99 Q 320 100 326 99 L 631 80"}));
  return svg;
}
function enterpriseLayer(content,tone="unknown",extra="") {
  return make("div",{className:"enterprise-layer "+tone+" "+extra},enterpriseGlassArt(tone),
    make("div",{className:"enterprise-layer-content"},content));
}
function enterpriseResponsiveTable(headers,rows) {
  const wrapper=table(headers,rows);
  for(const row of wrapper.querySelectorAll("tbody tr"))
    Array.from(row.children).forEach((cell,index)=>cell.dataset.label=headers[index]);
  wrapper.classList.add("enterprise-responsive-table");
  return wrapper;
}
function renderCores() {
  const entries=Object.entries(state.cores||{});
  const root=$("core-grid"),summary=$("core-info"),inventory=state.inventory||{};
  const readyCount=entries.filter(([,ready])=>ready===true).length;
  const absentCount=entries.filter(([,ready])=>ready===false).length;
  const verified=entries.filter(([core])=>inventory[core]?.match===true).length;
  if(!entries.length){summary.replaceChildren();root.replaceChildren(message(t("loading")));enterpriseCoreSelection=null;return;}
  summary.replaceChildren(make("div",{className:"enterprise-core-kpis"},
    [["cores",entries.length,"cores"],["installed",readyCount,"runningTunnel"],["missing",absentCount,"failedTunnel"],["entVerified",verified,"watchdog"]].map(([label,n,icon])=>make("div",{},glyph(icon),make("div",{},make("small",{},t(label)),make("strong",{},num(n)))))));
  const select=make("select",{"aria-label":t("entSelectCore")},entries.map(([key])=>make("option",{value:key},key)));
  const stack=make("div",{className:"enterprise-glass-stack enterprise-core-stack"}), inspector=make("section",{className:"card enterprise-core-inspector"});
  const version=item=>item.version?String(item.version).replace(/^v?/i,"v"):t("unknownBuild");
  const isReady=ready=>ready===true?"good":ready===false?"bad":"unknown";
  const label=ready=>t(ready===true?"installed":ready===false?"missing":"unknown");
  function inspect(core,focus=false) {
    if(!entries.some(([key])=>key===core))core=(entries.find(([,ready])=>ready===false)||entries[0])[0];
    const idx=entries.findIndex(([key])=>key===core),item=inventory[core]||{},ready=entries[idx][1],start=Math.floor(idx/5)*5;
    enterpriseCoreSelection=core;select.value=core;
    stack.replaceChildren(...entries.slice(start,start+5).map(([name,value])=>{
      const selected=name===core,tone=isReady(value),entry=inventory[name]||{};
      return enterpriseLayer(make("button",{type:"button",className:"enterprise-core-select","data-enterprise-core":name,"aria-pressed":String(selected),onclick:()=>inspect(name,true)},
        glyph("cores"),make("div",{},make("strong",{dir:"auto"},name),make("small",{},version(entry))),tag(label(value),tone)),
        selected?"selected":tone);
    }));
    replace(inspector,
      make("h2",{},glyph("cores"),t("entCoreDetails")),
      make("div",{className:"enterprise-core-title"},make("strong",{dir:"auto"},core),tag(label(ready),isReady(ready))),
      make("dl",{className:"enterprise-core-details"},[
        ["entVersion",version(item)],["status",label(ready)],["entFilePath",item.path||"—"],
        ["entVerified",item.match==null?t("unknown"):t(item.match?"matched":"different")]
      ].flatMap(([key,value])=>[make("dt",{},t(key)),make("dd",{dir:"auto"},value)])),
      item.sha256?make("details",{},make("summary",{},"SHA-256"),make("code",{dir:"ltr"},item.sha256)):null,
      item.error?message(item.error):null);
    if(focus)Array.from(stack.querySelectorAll("button")).find(node=>node.dataset.enterpriseCore===core)?.focus();
  }
  select.addEventListener("change",()=>inspect(select.value));
  inspect(enterpriseCoreSelection);
  const overview=make("div",{className:"enterprise-core-scene"},make("section",{className:"card enterprise-core-visual"},
    make("div",{className:"card-heading"},make("h2",{},t("entStack")),select),stack),inspector);
  const list=make("section",{className:"card enterprise-core-table"},make("h2",{},t("entCoreInventory")),
    enterpriseResponsiveTable(["name","entVersion","status","entVerified","inspect"].map(t),entries.map(([core,ready])=>{
      const item=inventory[core]||{};
      return [make("strong",{dir:"auto"},core),ltr(version(item)),tag(label(ready),isReady(ready)),
        item.match==null?"—":tag(t(item.match?"matched":"different"),item.match?"good":"warning"),
        button(t("referenceDetails"),{onclick:()=>{inspect(core);inspector.scrollIntoView({block:"nearest"});}})];
    })));
  root.replaceChildren(overview,list);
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
      onclick:() => {if(!mobileTopology()&&state.page==="tunnels")selectTopology(row.name,"roster");else openTunnel(row.name,true);}},
      make("div",{className:"card-top"},serviceStatus(row.status),
        make("span",{className:"muted",dir:"auto","data-live":"ping",title:t("lastProbe")},"—")),
      make("div",{className:"tunnel-title-row"},make("bdi",{className:"tunnel-name"},row.name),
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
    button("⋯",{className:"button ghost roster-more","aria-label":t("inspect")+" "+row.name,onclick:()=>openTunnel(row.name)}));
}

Object.assign(translations,{
  enterpriseEngineDistribution:["Throughput by engine","توزیع سرعت بر اساس هسته"],
  enterpriseEngineHint:["Latest measured tunnel traffic · Mbps","آخرین ترافیک اندازه‌گیری‌شدهٔ تونل‌ها · Mbps"],
  enterprisePerEngine:["Per-engine traffic","ترافیک هر هسته"],
  enterpriseSpeedHistory:["Recent speed tests","تست‌های سرعت اخیر"],
  enterpriseRunConfig:["Run configuration","تنظیمات اجرای تست"],
  enterpriseRunBenchmark:["Run benchmark","اجرای بنچمارک"],
  enterpriseMeasuredThroughput:["Measured throughput","سرعت اندازه‌گیری‌شده"],
  enterpriseMeasuredSubset:["Measured tunnels only · omitted unknown counters","فقط تونل‌های اندازه‌گیری‌شده · شمارنده‌های نامشخص حذف شدند"],
  enterpriseTotalVolume:["Recorded total volume","حجم کل ثبت‌شده"],
  enterpriseTestReport:["Recorded results","نتایج ثبت‌شده"]
});
function enterpriseEngineMetrics(rows) {
  const groups=new Map();
  for(const row of rows){
    const engine=typeof row.engine==="string"&&row.engine?row.engine:"—";
    const group=groups.get(engine)||{engine,rx:null,tx:null,bytes:null,partial:false,volumePartial:false};
    for(const [index,key] of ["rx","tx"].entries()){
      const value=row.throughput?.[index];
      if(Number.isFinite(value)&&value>=0)group[key]=(group[key]??0)+value;
      else group.partial=true;
    }
    const bytes=sumTraffic(row.traffic?.total);
    if(Number.isFinite(bytes)&&bytes>=0)group.bytes=(group.bytes??0)+bytes;
    else group.volumePartial=true;
    groups.set(engine,group);
  }
  return [...groups.values()].sort((a,b)=>(b.rx??0)+(b.tx??0)-(a.rx??0)-(a.tx??0));
}
function enterpriseStatisticsBars(rows,globalMax,groupIndex) {
  // A genuine bar graph. Unknown readings do not get a zero-height bar.
  // Show groups in batches of four on small screens so labels remain legible.
  const svg=advancedSVG("svg",{viewBox:"0 0 760 280",class:"enterprise-stats-bars",role:"img","aria-label":t("enterpriseEngineDistribution")});
  const defs=advancedSVG("defs");
  const colors=["#54bbff","#ff7946"];
  colors.forEach((color,index)=>{
    defs.append(advancedSVG("linearGradient",{id:"enterprise-bar-"+groupIndex+"-"+index,x1:"0",y1:"1",x2:"1",y2:"0"},[
      advancedSVG("stop",{offset:"0%","stop-color":color,"stop-opacity":".12"}),advancedSVG("stop",{offset:"65%","stop-color":color,"stop-opacity":".54"}),
      advancedSVG("stop",{offset:"100%","stop-color":color,"stop-opacity":".92"})]));
  });svg.append(defs);
  const W=716,start=22,base=218,slot=W/Math.max(1,rows.length),max=globalMax;
  const nominal=max/4,scale=10**Math.floor(Math.log10(nominal)),ceiling=([1,2,2.5,5,10].find(v=>v*scale>=nominal)||10)*scale*4;
  const label=(x,y,text,attrs={})=>{const el=advancedSVG("text",{x,y,class:"enterprise-bar-label",...attrs});el.textContent=text;return el;};
  const line=(x1,y1,x2,y2,attrs={})=>advancedSVG("line",{x1,y1,x2,y2,class:"enterprise-bar-grid",...attrs});
  svg.append(advancedSVG("polygon",{points:"10,218 727,218 751,245 34,245",class:"enterprise-bar-floor"}));
  for(let i=0;i<rows.length;i++){const x=start+i*slot;svg.append(line(x,base,x+24,base+27));}
  for(let i=0;i<=4;i++)svg.append(line(10,base-i*43,727,base-i*43));
  rows.forEach((row,i)=>{
    const cx=start+slot*(i+.5),bw=Math.min(45,slot*.27),depth=Math.min(11,slot*.06);
    ["rx","tx"].forEach((key,index)=>{
      const value=row[key],x=cx+(index?3:-bw-3);
      if(!Number.isFinite(value)){
        svg.append(label(x+bw/2,base-6,"—",{"text-anchor":"middle"}));return;
      }
      const h=172*value/ceiling,top=base-h,color=colors[index];
      const rect=advancedSVG("rect",{x,y:top,width:bw,height:h,fill:"url(#enterprise-bar-"+groupIndex+"-"+index+")",stroke:color,class:"enterprise-bar-front"});
      const side=advancedSVG("polygon",{points:`${x+bw},${top} ${x+bw+depth},${top-depth} ${x+bw+depth},${base-depth} ${x+bw},${base}`,fill:color,"fill-opacity":".14",stroke:color,class:"enterprise-bar-side"});
      const cap=advancedSVG("polygon",{points:`${x},${top} ${x+depth},${top-depth} ${x+bw+depth},${top-depth} ${x+bw},${top}`,fill:color,"fill-opacity":".58",stroke:color,class:"enterprise-bar-cap"});
      svg.append(side,rect,cap,label(x+bw/2,top-depth-7,rate(value),{"text-anchor":"middle",fill:color,class:"enterprise-bar-value"}));
    });
    const text=label(cx,257,enterpriseEngineName(row.engine),{"text-anchor":"middle"});
    if(row.engine.length>15){text.setAttribute("textLength",String(Math.max(38,slot-7)));text.setAttribute("lengthAdjust","spacingAndGlyphs");}
    svg.append(text);
    if(row.partial)svg.append(label(cx,274,"*",{"text-anchor":"middle"}));
  });
  return svg;
}
function renderEnterpriseStats(){
  const rows=state.snapshot.tunnels,metrics=state.snapshot.metrics,engines=enterpriseEngineMetrics(rows);
  const volumes=rows.map(row=>sumTraffic(row.traffic?.total)).filter(Number.isFinite);
  const kpi=(title,value,icon)=>make("div",{},glyph(icon),make("div",{},make("small",{},t(title)),make("strong",{dir:"ltr"},value)));
  $("enterprise-stat-kpis").replaceChildren(
    kpi("rx",metricRate(metrics.rx),"statistics"),kpi("tx",metricRate(metrics.tx),"statistics"),
    kpi("enterpriseTotalVolume",volumes.length?volume(volumes.reduce((a,b)=>a+b,0))+(volumes.length===rows.length?"":" *"):"—","layers"),
    kpi("active",num(rows.filter(r=>r.status==="active").length)+" / "+num(rows.length),"tunnels"),
    kpi("failed",num(rows.filter(r=>r.status==="failed").length),"watchdog"));
  const chart=$("enterprise-engine-bars");
  const groups=[];for(let i=0;i<engines.length;i+=4)groups.push(engines.slice(i,i+4));
  const globalMax=Math.max(.1,...engines.flatMap(row=>[row.rx,row.tx].filter(Number.isFinite)));
  replace(chart,make("div",{className:"enterprise-stat-legend"},
    make("span",{className:"enterprise-legend-rx"},t("rx")),make("span",{className:"enterprise-legend-tx"},t("tx"))),
    ...(groups.length?groups.map((group,index)=>enterpriseStatisticsBars(group,globalMax,index)):[message(t("noTunnels"))]),
    engines.some(row=>row.partial||row.volumePartial)?make("small",{className:"muted"},"* "+t("enterpriseMeasuredSubset")):null);
  $("enterprise-engine-rows").replaceChildren(engines.length?make("div",{className:"enterprise-engine-list"},
    make("div",{className:"enterprise-engine-row enterprise-engine-head"},make("span",{},t("engine")),make("span",{},"RX (Mbps)"),make("span",{},"TX (Mbps)"),make("span",{},t("trafficTotal"))),
    engines.map(row=>make("div",{className:"enterprise-engine-row"},make("strong",{dir:"auto"},enterpriseEngineName(row.engine)),ltr(rate(row.rx)),ltr(rate(row.tx)),ltr(volume(row.bytes)+(row.volumePartial&&Number.isFinite(row.bytes)?" *":""))))):message(t("noTunnels")));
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
const topology={overview:{selected:null,offset:0,closed:mobileTopology()},roster:{selected:null,offset:0,closed:false}};
function nodeTone(row){return row.status==="active"?"active":row.status==="failed"?"failed":row.status==="inactive"?"stopped":"other";}
function art(file,cls){return make("img",{src:"/kerov-"+file+".webp",className:cls,alt:"",draggable:"false","aria-hidden":"true"});}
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
function enterpriseGlassGradient(kind){
  return advancedSVG("defs",{},[advancedSVG("linearGradient",{id:"ent-glass-"+kind,x1:0,y1:0,x2:0,y2:1},[
    advancedSVG("stop",{offset:"0%",class:"ent-glass-stop-bright"}),
    advancedSVG("stop",{offset:"46%",class:"ent-glass-stop-dim"}),
    advancedSVG("stop",{offset:"100%",class:"ent-glass-stop-bottom"})
  ])]);
}
function enterpriseGlassPane(svg,x1,x2,top,bottom,skew=0){
  svg.append(advancedSVG("polygon",{points:[x1,top,x2,top+skew,x2,bottom+skew,x1,bottom].join(" "),class:"ent-glass-pane"}));
}
function enterpriseFloor(svg){
  const grid=advancedSVG("g",{class:"ent-stage-grid"});
  for(let i=0;i<15;i++){const x=i*100-200;grid.append(advancedSVG("path",{d:"M"+x+" 500 L"+(x*.48+260)+" 360"}));}
  for(let i=0;i<8;i++){const y=365+i*i*2.7;grid.append(advancedSVG("path",{d:"M0 "+y+" H1000"}));}
  svg.append(grid);
  // A dotted terrestrial silhouette is purely illustrative, without assigning endpoints to locations.
  const defs=advancedSVG("defs",{},[advancedSVG("pattern",{id:"ent-map-dots",width:7,height:7,patternUnits:"userSpaceOnUse"},[advancedSVG("circle",{cx:2.5,cy:2.5,r:1.55,class:"ent-map-dot"})])]);
  svg.append(defs);
  const map=advancedSVG("g",{class:"ent-map-shape",transform:"translate(115 384) scale(.8 .36)",fill:"url(#ent-map-dots)"});
  const shapes=["M5 38 38 13 95 5 148 18 174 32 211 29 234 43 198 55 194 83 165 101 153 126 134 129 114 110 75 110 43 84 19 75Z","M156 126 191 119 229 138 243 166 221 221 193 259 169 213 161 173 139 142Z","M261 26 281 6 323 10 332 39 301 62 274 49Z","M399 49 439 24 478 27 502 48 529 36 576 16 620 17 664 4 720 26 778 26 825 48 913 36 964 60 932 86 886 82 862 103 814 112 800 144 765 142 725 110 697 145 671 147 652 112 624 105 603 81 553 91 522 79 494 94 470 78 432 85 405 67Z","M441 91 489 84 540 107 554 151 521 207 490 245 465 216 446 165 420 125Z","M783 190 823 158 876 166 911 198 903 236 864 249 816 234 788 217Z"];
  for(const d of shapes)map.append(advancedSVG("path",{d}));svg.append(map);
}
function enterpriseRouteGlass(svg){
  const floor=advancedSVG("g",{class:"ent-route-grid"});for(let i=0;i<14;i++){const x=75*i;floor.append(advancedSVG("path",{d:"M"+x+" 500 L"+(x*.55+225)+" 285"}));}for(let i=0;i<7;i++){const y=290+i*i*5.5;floor.append(advancedSVG("path",{d:"M0 "+y+" H1000"}));}svg.append(floor);
  for(const [x,w,y] of [[255,126,126],[425,132,88],[590,140,110]]){
    svg.append(advancedSVG("polygon",{class:"ent-route-plane",points:[x,y,x+w,y+35,x+w,365,x,335].join(" ")}));
  }
  for(const cx of [112,888]){
    svg.append(advancedSVG("ellipse",{class:"ent-route-base",cx,cy:326,rx:75,ry:27}));
    svg.append(advancedSVG("ellipse",{class:"ent-route-dock",cx,cy:313,rx:54,ry:17}));
    svg.append(advancedSVG("ellipse",{class:"ent-route-ring",cx,cy:310,rx:31,ry:9}));
  }
}
function topologyLinks(items,kind){
  if(!document.createElementNS)return null;
  const selected=topology[kind].selected;
  const svg=advancedSVG("svg",{class:"topo-links ent-"+kind+"-links",viewBox:"0 0 1000 500",preserveAspectRatio:"none","aria-hidden":"true"});
  svg.append(enterpriseGlassGradient(kind));
  if(kind==="overview"){
    enterpriseFloor(svg);enterpriseGlassPane(svg,35,265,24,370,23);enterpriseGlassPane(svg,340,660,16,372,0);enterpriseGlassPane(svg,735,965,47,393,-23);
  }else enterpriseRouteGlass(svg);
  // The decoration is kept outside the per-link groups so polling never replaces it.
  const routes=items.map((row,i)=>{
    const y=131+i*72;
    if(kind==="overview"){
      const dy=i%2===0?-14:14;
      return "M248 "+y+" C300 "+y+" 296 "+(y+dy)+" 357 "+y+" M643 "+y+" C703 "+y+" 700 "+(y-dy)+" 752 "+y;
    }
    const selectedLane=row.name===selected,offset=selectedLane?0:(i-1.5)*12;
    return "M112 "+(310+offset)+" C229 "+(310+offset)+" 266 "+(231+offset)+" 365 "+(250+offset)+" S520 "+(315+offset)+" 620 "+(254+offset)+" S782 "+(250+offset)+" 888 "+(310+offset);
  });
  const links=advancedSVG("g",{class:"ent-route-groups"});
  svg.dataset.linkSignature=JSON.stringify([routes,selected,items.map(row=>[row.name,nodeTone(row),measuredDirections(row)])]);
  items.forEach((row,i)=>{
    const d=routes[i],em=row.name===selected?" ent-selected-route":"";
    const link=advancedSVG("g",{class:"live-topology-link "+nodeTone(row)+em,"data-route-name":row.name,"data-route-signature":JSON.stringify([row.name,d,nodeTone(row),measuredDirections(row),em])});
    for(const style of ["route-glow","route-rail","route-inner","route-core"])link.append(advancedSVG("path",{d,class:style+" "+nodeTone(row)}));
    for(const direction of measuredDirections(row))link.append(routeStream(d,direction,i));
    links.append(link);
  });
  svg.append(links);return svg;
}
// Keep the actual SVG connected across refreshes. Updating labels/art must not
// reset the animated route phase or constantly recreate an active SVG timeline.
function refreshTopologyStage(host,next){
  const current=host.querySelector(":scope > .topo-stage");
  if(!current){host.prepend(next);return;}
  const oldSvg=current.querySelector(":scope > .topo-links");
  const newSvg=next.querySelector(":scope > .topo-links");
  if(!oldSvg||!newSvg){current.replaceWith(next);return;}
  const children=[...next.children];
  if(oldSvg.dataset.linkSignature!==newSvg.dataset.linkSignature){
    const oldLinks=oldSvg.querySelector(".ent-route-groups")||oldSvg,newLinks=newSvg.querySelector(".ent-route-groups")||newSvg;
    const paths=[...newLinks.children];
    for(const [i,group] of paths.entries()){
      const old=oldLinks.children[i];
      if(!old)oldLinks.append(group);
      else if(old.dataset.routeSignature!==group.dataset.routeSignature)old.replaceWith(group);
    }
    while(oldLinks.children.length>paths.length)oldLinks.lastElementChild.remove();
    oldSvg.dataset.linkSignature=newSvg.dataset.linkSignature;
  }
  for(const node of [...current.children])if(node!==oldSvg)node.remove();
  for(const node of children){
    if(node===newSvg)continue;
    if(children.indexOf(node)<children.indexOf(newSvg))current.prepend(node);
    else current.append(node);
  }
}
function topologyPanel(row,kind){
  if(!row)return make("div",{className:"topo-inspector-empty"},message(t("noTunnels")));
  const m=topology[kind],tab=m.tab||"details";
  const detail=(pairs)=>make("dl",{className:"topo-inspector-list"},pairs.map(([label,value])=>make("div",{},make("dt",{},label),make("dd",{},value?.nodeType?value:ltr(value)))));
  const rx=metricRate(row.throughput?.[0]),tx=metricRate(row.throughput?.[1]);
  const currentPing=row.status==="active"&&row.peer?state.tunnelPings.get(row.name):null;
  const rates=make("div",{className:"roster-rates ent-inspector-rates"},
    ...["rx","tx"].map(key=>{const c=make("canvas",{className:"roster-rate-chart","aria-hidden":"true"});drawMetricSpark(c,key,state.tunnelSeries.get(row.name)||[],key==="rx"?"--chart-rx":"--chart-tx");return make("div",{},make("small",{},t(key)),make("strong",{},key==="rx"?rx:tx),c);}));
  const details=kind==="overview"?make("div",{className:"ent-inspector-body"},rates,
      make("div",{className:"ent-inspector-ping"},make("small",{},t("referenceLatency")),make("strong",{},ltr(pingLabel(row)))),
      detail([[t("endpoint"),row.endpoint],[t("direction"),t(row.direction)],[t("transport"),row.transport],
      [t("routeInterface"),row.device],[t("referenceTunnel"),serviceStatus(row.status)],[t("uptime"),Number.isFinite(row.uptime)?uptime(row.uptime):"—"],[t("loss"),Number.isFinite(currentPing?.loss)?displayNumber(currentPing.loss)+"%":"—"]])):
    make("div",{},rates,
      detail([[t("engine"),joined(" / ",enterpriseEngineName(row.engine),row.transport)],[t("endpoint"),row.endpoint],[t("ports"),actualListenPort(row)],[t("lastProbe"),pingLabel(row)],[t("routeInterface"),row.device],[t("uptime"),Number.isFinite(row.uptime)?uptime(row.uptime):"—"]]));
  const content=kind==="roster"&&tab==="route"?detail([[t("direction"),t(row.direction)],[t("localEndpoint"),row.peer],[t("endpoint"),row.endpoint],[t("routeInterface"),row.device]]):
    kind==="roster"&&tab==="traffic"?detail([[t("rx"),rx],[t("tx"),tx],[t("trafficToday"),volume(sumTraffic(row.traffic?.today))],[t("trafficMonth"),volume(sumTraffic(row.traffic?.thisMonth))]]):details;
  return make("div",{className:"topo-inspector-card","data-service-key":serviceControlKey(row)},
    make("header",{},make("span",{className:"ent-inspector-icon"},glyph(engineIcon(row.engine))),make("div",{},make("h3",{},make("i",{className:"topo-dot "+nodeTone(row)}),ltr(row.name)),make("small",{},joined(" · ",enterpriseEngineName(row.engine),row.transport))),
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
      button([glyph("tunnels"),t("entOpenDetails")],{"aria-label":t("inspect")+" "+row.name,onclick:()=>openTunnel(row.name)},kind==="overview"?"primary":"ghost"),kind==="overview"&&managedSpeedCompatible(row)?button([glyph("speed"),t("speed")],{onclick:()=>startTunnelSpeed(row.name)}):null));
}
function selectTopology(name,kind){
  const m=topology[kind];m.selected=name;m.closed=false;m.tab="details";
  if(kind==="overview")renderTrafficFlow(state.snapshot.tunnels,true);else renderRosterTopology(true);
}
function topologyScene(items,kind){
  const m=topology[kind],metrics=state.snapshot.metrics,selected=items.find(r=>r.name===m.selected);
  if(kind==="roster"){
    return make("div",{className:"topo-stage topo-roster-stage ent-route-stage"},
      topologyLinks(selected?[selected]:[],kind),
      selected?make("div",{className:"ent-route-labels"},
        make("header",{className:"ent-route-header"},glyph(engineIcon(selected.engine)),make("div",{},make("strong",{},ltr(selected.name)),make("small",{},joined(" · ",enterpriseEngineName(selected.engine),selected.transport))),serviceStatus(selected.status)),
        make("div",{className:"ent-route-endpoint ent-route-local"},make("strong",{},t("entLocal")),make("small",{},ltr(metrics.host)),make("small",{},t("entLocalPort")+" ",ltr(actualListenPort(selected)))),
        make("div",{className:"ent-route-endpoint ent-route-remote"},make("strong",{},t("entEndpoint")),make("small",{},ltr(selected.endpoint))),
        make("div",{className:"ent-route-transport"},make("strong",{},t("entLinkLayer")),make("small",{},ltr(selected.transport))),
        make("div",{className:"ent-route-footer"},make("small",{},t("entMeasured")),make("span",{},ltr("↓ "+headlineRate(selected.throughput?.[0])+" · ↑ "+headlineRate(selected.throughput?.[1]))))):message(t("noTunnels")));
  }
  const slots=[0,1,2,3].map(i=>items[i]);
  const placeholder=()=>make("span",{className:"ent-fabric-placeholder","aria-hidden":"true"});
  const node=(row,i)=>button([glyph(engineIcon(row.engine)),make("span",{className:"topo-node-label"},make("strong",{},ltr(row.name)),make("small",{},ltr(enterpriseEngineName(row.engine))),make("small",{className:"topo-node-rate"},ltr(headlineRate(flowRate(row)))),make("small",{className:"ent-node-rtt"},ltr(pingLabel(row)))),make("i",{className:"topo-dot "+nodeTone(row),"aria-hidden":"true"})],
    {className:"button topo-node node-"+i+" "+nodeTone(row)+(selected?.name===row.name&&!m.closed?" selected":""),"aria-pressed":String(selected?.name===row.name&&!m.closed),"data-topo-node":row.name,onclick:()=>selectTopology(row.name,kind)});
  const column=(type,label,children)=>make("div",{className:"ent-fabric-column ent-fabric-"+type},make("h3",{},t(label)),...children);
  return make("div",{className:"topo-stage ent-fabric-stage"},
    topologyLinks(items,kind),
    make("div",{className:"ent-fabric-columns"},
      column("local","entLocal",slots.map(row=>row?make("div",{className:"ent-fabric-endpoint"},glyph("cores"),make("span",{},make("strong",{},ltr(metrics.host)),make("small",{},ltr(row.device||row.direction))),make("small",{className:"ent-edge-traffic"},ltr(headlineRate(row.throughput?.[1])))):placeholder())),
      column("engine","entEngines",slots.map((row,i)=>row?node(row,i):placeholder())),
      column("remote","entEndpoints",slots.map(row=>row?make("div",{className:"ent-fabric-endpoint"},glyph("tunnels"),make("span",{},make("strong",{},ltr(row.endpoint)),make("small",{},ltr(row.peer))),make("i",{className:"topo-dot "+nodeTone(row)})):placeholder()))),
    items.length?null:make("p",{className:"topo-empty"},t("noTunnels")));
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
  refreshTopologyStage(layout,topologyScene(items,"overview"));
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
  refreshTopologyStage(root,topologyScene(items,"roster"));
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

function openTunnel(name, toggle = false) {
  if(state.viewer)return;
  if (toggle && state.tunnel?.name === name) {navigate("tunnels");return;}
  const row=state.snapshot.tunnels.find(r=>r.name===name);
  const tab=mobileTopology()&&row?.engine!=="manual-ip"?"config":"health";
  state.tunnel = {name, tab, views:{}, filter:"", follow:false, confirm:false, errors:""};
  navigate("tunnelDetail");
  if(tab==="config")tunnelRequest("config");
  $("tunnelDetail").scrollIntoView({block:"start",behavior:"auto"});
}

function refreshDetailFlow(svg,tunnel){
  if(!svg)return;
  const directions=measuredDirections(tunnel),key=directions.join(",");
  if(svg.dataset.flowKey===key)return;
  svg.dataset.flowKey=key;
  svg.querySelectorAll(".live-route-stream").forEach(node=>node.remove());
  for(const direction of directions)svg.append(routeStream("M0 11H62Q79 11 89 26T115 35H185Q202 35 212 24T238 11H300",direction));
}
function routeDetailLinks(tunnel){
  const svg=advancedSVG("svg",{class:"detail-route-links",viewBox:"0 0 300 48",preserveAspectRatio:"none","aria-hidden":"true"});
  const d="M0 11H62Q79 11 89 26T115 35H185Q202 35 212 24T238 11H300";
  for(const cls of ["detail-route-glow","detail-route-rail","detail-route-inner","detail-route-core"])
    svg.append(advancedSVG("path",{class:cls,d}));
  refreshDetailFlow(svg,tunnel);
  return svg;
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
      make("details",{className:"mobile-detail-menu"},make("summary",{"aria-label":t("options")},"⋯"),make("div",{},managedSpeedCompatible(tunnel)?button(t("speed"),{onclick:()=>startTunnelSpeed(tunnel.name)}):null,tunnel.peer&&tunnel.engine!=="manual-ip"?button(t("runPing"),{onclick:()=>tunnelRequest("ping")}):null,tunnel.engine!=="manual-ip"?button(t("restart"),{onclick:()=>tunnelRequest("restart")}):null,tunnel.engine!=="manual-ip"?button(t("edit"),{onclick:()=>switchTunnelTab("edit")}):null)),
      button(glyph("close"),{className:"button ghost icon-button","aria-label":t("close"),onclick:() => navigate("tunnels")})),
    make("div",{className:"tunnel-route-scene ent-detail-stage"},
      make("div",{className:"route-site"},make("span",{className:"ent-detail-endpoint-icon"},glyph("cores")),make("strong",{},t("localEndpoint")),ltr(tunnel.peer)),
      make("div",{className:"route-connection "+nodeTone(tunnel)},make("span",{id:"route-status"},serviceStatus(tunnel.status),make("small",{},pingLabel(tunnel))),routeDetailLinks(tunnel)),
      make("div",{className:"route-site route-remote"},make("span",{className:"ent-detail-endpoint-icon"},glyph("tunnels")),make("strong",{},t("remoteSite")),ltr(tunnel.endpoint))),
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
      tunnel.engine!=="manual-ip"?button([glyph("runningTunnel"),t("start")],{id:"tunnel-mobile-start",className:"button ghost mobile-detail-action",onclick:()=>tunnelRequest("start")}):null),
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
  const start=$("tunnel-mobile-start"),stop=$("tunnel-mobile-stop");if(start)start.disabled=tunnel.status==="active"||!!state.tunnel?.busy;if(stop)stop.disabled=tunnel.status!=="active"||!!state.tunnel?.busy;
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
  // Perspective is an orthographic projection of independent lanes. Vertical
  // exaggeration uses a common throughput scale and the axis states that scale.
  const svg=advancedSVG("svg",{viewBox:"0 0 800 312",class:"adv-race-graph",role:"img","aria-label":t("advRacePlot")});
  const label=(x,y,text,attrs={})=>{const el=advancedSVG("text",{x,y,...attrs});el.textContent=text;return el;};
  const line=(x1,y1,x2,y2,attrs={})=>advancedSVG("line",{x1,y1,x2,y2,...attrs});
  const max=Math.max(1,...model.lanes.flatMap(l=>l.points.map(p=>p.mbps)));
  const nominal=max/6,scale=10 ** Math.floor(Math.log10(nominal));
  const tick=([1,2,2.5,5,10].find(v=>v*scale>=nominal)||10)*scale;
  const top=tick*6;
  const defs=advancedSVG("defs");
  const laneColors=["#ff7946","#56bdff","#7189ed","#9adcf9"];
  laneColors.forEach((color,index)=>defs.append(advancedSVG("linearGradient",{id:"adv-race-fill-"+index,x1:"0",y1:"0",x2:"0",y2:"1"},[
    advancedSVG("stop",{offset:"0%","stop-color":color,"stop-opacity":".82"}),
    advancedSVG("stop",{offset:"20%","stop-color":color,"stop-opacity":".55"}),
    advancedSVG("stop",{offset:"70%","stop-color":color,"stop-opacity":".22"}),
    advancedSVG("stop",{offset:"100%","stop-color":color,"stop-opacity":".055"})])));
  const floorGrad=advancedSVG("linearGradient",{id:"adv-race-floor",x1:"0",y1:"0",x2:"0",y2:"1"},[
    advancedSVG("stop",{offset:"0%","stop-color":"var(--adv-surface)"}),advancedSVG("stop",{offset:"100%","stop-color":"var(--adv-deep)"})]);
  defs.append(floorGrad);svg.append(defs);
  const laneCount=model.lanes.length||4,laneGap=23,amplitude=166,base=279,w=573,shear=35;
  const floor=(depth)=>({x:135-depth*24,y:base-depth*laneGap});
  const first=floor(0),last=floor(laneCount-1);
  svg.append(advancedSVG("polygon",{points:`${first.x},${first.y} ${first.x+w},${first.y-shear} ${last.x+w},${last.y-shear} ${last.x},${last.y}`,fill:"url(#adv-race-floor)",stroke:"currentColor",class:"adv-grid-floor"}));
  for(let i=0;i<=24;i++)svg.append(line(first.x+i*w/24,first.y-i*shear/24,last.x+i*w/24,last.y-i*shear/24,{class:"adv-gridline"}));
  for(let d=0;d<laneCount;d++){const p=floor(d);svg.append(line(p.x,p.y,p.x+w,p.y-shear,{class:"adv-gridline"}));}
  for(let n=0;n<=6;n++){
    const yy=last.y-amplitude*n/6;
    svg.append(line(54,yy,54,yy+1,{class:"adv-axis"}),line(54,yy,last.x+w,yy-shear,{class:"adv-gridline adv-grid-dash"}));
    svg.append(label(48,yy+4,displayNumber(top*n/6,1),{"text-anchor":"end",class:"adv-axis-label"}));
  }
  svg.append(line(54,last.y-amplitude,54,last.y,{class:"adv-axis"}),label(8,15,"Mbps",{class:"adv-axis-label"}));
  // Samples arrive irregularly and per-engine. Label the projected axis
  // with record positions, not invented seconds or pause durations.
  const longest=Math.max(1,...model.lanes.map(l=>l.points.length));
  const tickCount=Math.min(5,longest-1);
  svg.append(line(first.x,first.y,first.x+w,first.y-shear,{class:"adv-axis adv-axis-floor"}));
  for(let i=0;i<=tickCount;i++){
    const frac=tickCount?i/tickCount:0,x=first.x+frac*w,y=first.y-frac*shear;
    svg.append(line(x,y,x,y+7,{class:"adv-axis"}),label(x,y+21,String(Math.round(1+frac*(longest-1))),{"text-anchor":"middle",class:"adv-axis-label"}));
  }
  svg.append(label(415,308,t("advSampleOrder"),{"text-anchor":"middle",class:"adv-axis-label adv-axis-note"}));
  // Back-to-front: strongest measured lane at the farthest projection; each
  // curve preserves the same real Mbps scale and only connects observed samples.
  for(const [index,lane] of model.lanes.entries()) {
    const depth=model.lanes.length-1-index,{x:bx,y:by}=floor(depth),points=lane.points;
    const colorClass=" enterprise-race-lane-"+index;
    const baseAt=x=>by-(x-bx)*shear/w;
    const coords=points.map((p,n)=>{const x=bx+(points.length===1?.50:n/(points.length-1))*w;return [x,baseAt(x)-amplitude*p.mbps/top]});
    const d=coords.map(([x,yy],n)=>(n?"L":"M")+x.toFixed(2)+","+yy.toFixed(2)).join(" ");
    if(coords.length>1){
      svg.append(advancedSVG("path",{d:d+" L"+coords.at(-1)[0]+","+baseAt(coords.at(-1)[0])+" L"+coords[0][0]+","+baseAt(coords[0][0])+" Z",fill:"url(#adv-race-fill-"+index+")",class:"adv-waterfall"+colorClass}));
      // Draw a transparent mesh interpolating only between observed points.
      for(let j=1;j<coords.length;j++){
        const [x0,y0]=coords[j-1],[x1,y1]=coords[j];
        const meshSteps=Math.max(1,Math.min(6,Math.ceil(144/(coords.length-1))));
        for(let k=0;k<meshSteps;k++){
          const frac=k/meshSteps,x=x0+(x1-x0)*frac,y=y0+(y1-y0)*frac;
          svg.append(line(x,y,x,baseAt(x),{class:"adv-waterfall-line"+colorClass}));
        }
      }
      for(let level=1;level<5;level++){
        const grid=coords.map(([x,y],n)=>(n?"L":"M")+x.toFixed(2)+","+(baseAt(x)+(y-baseAt(x))*level/5).toFixed(2)).join(" ");
        svg.append(advancedSVG("path",{d:grid,fill:"none",class:"adv-waterfall-grid"+colorClass}));
      }
      svg.append(advancedSVG("path",{d,fill:"none",class:"adv-waterline"+colorClass}));
    }
    for(const [xx,yy] of coords)svg.append(advancedSVG("circle",{cx:xx,cy:yy,r:coords.length===1?4:1.2,class:"adv-water-dot"+colorClass}));
    if(model.live&&model.primary&&lane.label===[...model.primary].filter(Boolean).join(" / ")&&["DOWNLOAD","UPLOAD"].includes(model.latest?.status)){
      const [x,y]=coords.at(-1);
      svg.append(advancedSVG("circle",{cx:x,cy:y,r:5,class:"adv-sample-beacon"}));
    }
    const ly=coords[0][1]+14;
    const duplicate=model.lanes.some(other=>other!==lane&&other.engine===lane.engine);
    const laneName=duplicate?lane.label:enterpriseEngineName(lane.engine);
    const badgeWidth=duplicate?Math.min(186,Math.max(92,laneName.length*7.2)):92;
    const badge=advancedSVG("path",{d:`M ${bx-13} ${ly-20} h ${badgeWidth} l 7 28 h -${badgeWidth+14} z`,class:"adv-lane-badge"+colorClass});
    const name=label(bx-13+badgeWidth/2,ly-2,laneName,{"text-anchor":"middle",class:"adv-lane-label"});
    if(duplicate){name.setAttribute("textLength",String(badgeWidth-14));name.setAttribute("lengthAdjust","spacingAndGlyphs");}
    svg.append(badge,name);
  }
  return svg;
}
function advancedRace(job) {
  const model=advancedRaceModel(job,state.history,enterpriseBenchMetric),live=model.live;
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
    return make("div",{className:"adv-rank-row"},make("span",{className:"adv-rank-num"},num(index+1)),
      make("div",{className:"adv-rank-name"},make("strong",{dir:"auto",title:lane.label},latestRows.some(other=>other!==lane&&other.engine===lane.engine)?lane.label:enterpriseEngineName(lane.engine)),
        make("progress",{max:Math.max(1,max),value:row.mbps,"aria-label":lane.label+" Mbps"})),
      make("bdi",{dir:"ltr"},num(lane.latest?.mbps??lane.latestDownload,1)),
      make("bdi",{dir:"ltr"},num(lane.latest?.ul_mbps??lane.latestUpload,1)),make("small",{dir:"ltr"},value(lane.latest?.rtt??row.rtt,"ms")),make("small",{dir:"ltr"},value(lane.latest?.loss??row.loss,"%")));
  })):message(t("advNoSamples"));
  return make("article",{className:"card adv-bench-race"+(live?" bench-live":"")},
    make("header",{className:"adv-race-heading"},make("div",{},make("h2",{},t("enterpriseMeasuredThroughput")),make("p",{},t(live?"advSessionMeasured":model.hasJob?"advSessionResults":"advHistoricHint"))),
      make("div",{className:"enterprise-bench-direction",role:"group","aria-label":t("advDirection")},["rx","tx"].map(key=>button((key==="rx"?"↓ ":"↑ ")+t(key),{"aria-pressed":String(enterpriseBenchMetric===key),onclick:()=>{enterpriseBenchMetric=key;recentBench();}}))),status),
    make("div",{className:"adv-race-grid"},
      make("section",{className:"adv-race-plot"},advancedRaceCanvas(model),
        !model.lanes.length?make("div",{className:"adv-race-empty"},glyph("bench"),make("strong",{},t("advNoSamples")),make("small",{},t("advRaceEmptyHint"))):null),
      make("section",{className:"adv-active-test"},make("header",{className:"adv-active-head"},glyph("ring"),make("div",{},make("h3",{},t("advActiveTest")),make("strong",{className:"adv-engine",dir:"auto"},primary?primary[0]:"—")),
        model.latest?tag(t("benchState_"+model.latest.status),model.latest.status==="OK"?"good":"warning"):null),
        make("div",{className:"adv-active-metrics"},stat("rtt",latest.rtt,"ms"),stat("loss",latest.loss,"%"),stat("rx",latest.mbps,"Mbps"),stat("tx",latest.ul_mbps,"Mbps")),
        primary?make("div",{className:"adv-active-info"},make("div",{},glyph("tunnels"),make("small",{},t("advTransport")),make("bdi",{},primary[1]||"—")),make("div",{},glyph("balance"),make("small",{},t("advDirection")),make("bdi",{},primary[2]||"—")),make("div",{},glyph("statistics"),make("small",{},t("advObserved")),make("bdi",{},num(model.recordCount)))):null,
        model.hasJob&&job.board?make("div",{className:"adv-case-progress"},make("small",{},t("cases")+" · "+num(job.board.completed)+" / "+num(job.board.cases.length)),
          make("progress",{max:Math.max(1,job.board.cases.length),value:job.board.completed,"aria-label":t("complete")})):null,
        live?button(t("cancel"),{onclick:()=>cancelWorkflow(job)},"danger"):null),
      make("section",{className:"adv-rank"},make("h3",{},t(live||model.hasJob?"advLatestRanking":"advHistoricRanking")+" · Mbps"),
        make("div",{className:"adv-rank-header"},make("span",{},"#"),make("span",{},t("engine")),make("span",{},t("rx")+" ↓"),make("span",{},t("tx")+" ↑"),make("span",{},t("rtt")),make("span",{},t("loss"))),rankings,
        make("h3",{className:"adv-comparison-title"},t("advComparison")),
        make("div",{className:"adv-comparison"},stat("advBestSample",measured[0]?.mbps,"Mbps","speed"),stat("advRatio",measured.length?measured[0].mbps/measured.at(-1).mbps:null,"×","layers"),
          stat("advAverageRTT",average(validRTT.map(x=>x.rtt)),"ms","tunnels"),stat("advAverageLoss",average(validLoss.map(x=>x.loss)),"%","watchdog")))),
    make("small",{className:"adv-race-note"},t("advRaceNote")));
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

function renderSpeedHistory() {
  const root=$("enterprise-speed-history");
  const history=state.history.filter(entry=>entry.mode==="managed").slice(0,12);
  root.replaceChildren(history.length?table([t("when"),t("engine"),t("rx")+" (Mbps)",t("tx")+" (Mbps)",t("rtt"),t("loss"),t("jitter")],
    history.map(entry=>{const m=entry.measurement||entry.winner||{};return [ltr(entry.ts),ltr(joined(" / ",m.engine,m.transport)),ltr(rate(m.mbps)),ltr(rate(m.ul_mbps)),ltr(Number.isFinite(m.rtt)?num(m.rtt,1)+" ms":"—"),ltr(Number.isFinite(m.loss)?num(m.loss,2)+"%":"—"),ltr(Number.isFinite(m.jitter)?num(m.jitter,1)+" ms":"—")];})):message(t("noHistory")));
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
  const unit=Math.max(1,10**(Math.floor(Math.log10(maximum))-1));
  const ceiling=Math.max(10,Math.ceil(maximum/unit)*unit);
  const datum = (key,value,unit) => make("div",{},glyph(key==="rtt"?"tunnels":key==="loss"?"watchdog":"statistics"),make("small",{},t(key)),make("strong",{dir:"ltr"},Number.isFinite(value)?displayNumber(value,2)+" "+unit:"—"));
  const root = $("speed-meter");
  const traces=[down,up], colors=["#ff7946","#56cfff"];
  const gauges=values.map((value,index)=>{
    const canvas=make("canvas",{"aria-hidden":"true",className:"speed-dial"});
    const frame=make("div",{className:"speed-display "+(index?"enterprise-speed-up":"enterprise-speed-down"),role:"img","aria-label":t(index?"tx":"rx")+": "+(Number.isFinite(value)?displayNumber(value,2)+" Mbps":"—")},canvas,
      make("div",{className:"speed-reading"},make("span",{className:"enterprise-speed-direction","aria-hidden":"true"},index?"↑":"↓"),make("span",{},t(index?"tx":"rx")),make("strong",{dir:"ltr"},displayNumber(value,2)),make("small",{},"Mbps")));
    return {canvas,frame,value,color:colors[index]};
  });
  const panels=traces.map((trace,index)=>{
    const canvas=make("canvas",{"aria-hidden":"true",className:"speed-trail"});
    const panel=make("div",{className:"enterprise-speed-trace"},make("div",{className:"enterprise-speed-trace-header"},make("h3",{},t(index?"tx":"rx")+" (Mbps)"),make("strong",{dir:"ltr"},Number.isFinite(values[index])?displayNumber(values[index],2)+" Mbps":"—")),canvas);
    canvas.addEventListener("pointermove",e=>{
      const ratio=(e.clientX-canvas.getBoundingClientRect().left)/Math.max(1,canvas.clientWidth);
      const point=trace.reduce((best,x)=>Math.abs(x.progress-ratio)<Math.abs((best?.progress??-10)-ratio)?x:best,null);
      if(point)canvas.title=rate(point.mbps)+" Mbps";
    });
    if(trace.length) {
      const measured=trace.filter(x=>!x.warming).map(x=>x.mbps);
      if(measured.length)panel.append(make("small",{},t("measurePeak")+" "+rate(Math.max(...measured))+" Mbps · "+t("measureMean")+" "+rate(measured.reduce((a,b)=>a+b,0)/measured.length)+" Mbps"));
    } else panel.append(make("small",{},t("advNoSamples")));
    return {canvas,panel,trace,color:colors[index]};
  });
  replace(root,make("div",{className:"card-heading"},make("div",{className:"enterprise-speed-status"},glyph("speed"),make("h2",{},t("speed")),
    job?tag(t(job.finished?"results":"workflowActive"),job.finished?"":"good"):saved?tag(t("advHistoric")):null,
    saved?make("small",{},ltr(saved.ts)):null),
    job&&!job.finished?button(t("cancel"),{onclick:()=>cancelWorkflow(job)},"danger"):null),
    make("div",{className:"enterprise-speed-gauges"},gauges.map(g=>g.frame)),
    samples.at(-1)?.warming&&!result?make("p",{className:"meter-warm"},t("measureWarming")):null,
    make("div",{className:"speed-metrics"},datum("rtt",final?.rtt??row?.data?.rtt,"ms"),datum("loss",final?.loss??row?.data?.loss,"%"),datum("jitter",final?.jitter??row?.data?.jitter,"ms")),
    make("div",{className:"enterprise-speed-traces"},panels.map(p=>p.panel)));
  for(const g of gauges)drawSpeedDial(g.canvas,g.value,ceiling,g.color);
  for(const p of panels)drawSpeedTrail(p.canvas,p.trace,p.color,job?.measurement?.mode==="timed"?job.measurement.duration:null);
  renderSpeedHistory();
}

function drawSpeedDial(canvas,speed,ceiling,color="#ff7946") {
  canvas.width=760;canvas.height=496;
  const ctx=canvas.getContext("2d");ctx.scale(2,2);
  const cx=190,cy=178,r=140,start=Math.PI*.93,span=Math.PI*1.14,known=Number.isFinite(speed)&&speed>=0;
  const light=document.documentElement.dataset.theme==="light";
  const progress=known?Math.min(1,speed/ceiling):0;
  const arc=(radius,width,stroke,from=start,to=start+span)=>{
    ctx.beginPath();ctx.arc(cx,cy,radius,from,to);ctx.lineWidth=width;ctx.strokeStyle=stroke;ctx.stroke();
  };
  const polar=(angle,radius)=>[cx+Math.cos(angle)*radius,cy+Math.sin(angle)*radius];
  const metallic=ctx.createLinearGradient(0,30,0,235);
  metallic.addColorStop(0,light?"#8da5b6":"#90b8d5");metallic.addColorStop(.26,"#344b60");metallic.addColorStop(.63,"#142b3b");metallic.addColorStop(1,"#5b839c");
  arc(r+19,3,metallic);arc(r+15,6,metallic);
  arc(r+8,1,light?"#c0d0da":"#5e8ea9");arc(r,13,light?"#dce4ec":"#263b4b");
  if(progress>0){
    const glow=ctx.createLinearGradient(0,55,0,260);
    glow.addColorStop(0,"#ffffff");glow.addColorStop(.14,color);glow.addColorStop(1,color);
    ctx.shadowColor=color;ctx.shadowBlur=15;arc(r,14,color,start,start+span*progress);ctx.shadowBlur=0;
    arc(r+4,2,glow,start,start+span*progress);
  }
  arc(r-9,1,light?"#aabdc8":"#436779");
  for(let i=0;i<=50;i++){
    const a=start+span*i/50,major=i%5===0,inside=polar(a,r-(major?18:11)),outside=polar(a,r-5);
    ctx.beginPath();ctx.moveTo(...inside);ctx.lineTo(...outside);ctx.strokeStyle=i/50<=progress?(light?"#63351d":"#fff7ef"):(light?"#6b8190":"#8ca8ba");ctx.lineWidth=major?1.5:.75;ctx.stroke();
    if(major){const [x,y]=polar(a,r-33);ctx.fillStyle=shade("--fg");ctx.font="11px sans-serif";ctx.textAlign="center";ctx.textBaseline="middle";ctx.fillText(displayNumber(ceiling*i/50,1),x,y);}
  }
  // Pointer is absent until an actual measurement exists; no invented needle at zero.
  if(known){
    const a=start+span*progress,tip=polar(a,r-5),tail=polar(a,r-45);ctx.beginPath();ctx.moveTo(...tail);ctx.lineTo(...tip);ctx.lineWidth=3.5;ctx.strokeStyle=color;ctx.shadowColor=color;ctx.shadowBlur=12;ctx.stroke();ctx.shadowBlur=0;
    ctx.beginPath();ctx.moveTo(...tail);ctx.lineTo(...tip);ctx.lineWidth=1;ctx.strokeStyle="#fff";ctx.stroke();
  }
  ctx.beginPath();ctx.ellipse(cx,230,136,8,0,0,Math.PI*2);ctx.strokeStyle=color;ctx.globalAlpha=.22;ctx.lineWidth=1.2;ctx.stroke();ctx.globalAlpha=1;
}
function drawSpeedTrail(canvas,samples,color="#ff7946",duration=null) {
  canvas.width=680;canvas.height=240;
  const ctx=canvas.getContext("2d");ctx.scale(2,2);
  const left=42,right=327,top=10,bottom=96;
  const points=samples.filter(item=>Number.isFinite(item.progress)&&Number.isFinite(item.mbps));
  const max=Math.max(1,...points.map(item=>item.mbps));
  const grid=shade("--chart-grid"),fg=shade("--muted");
  ctx.font="10px sans-serif";ctx.fillStyle=fg;ctx.strokeStyle=grid;ctx.lineWidth=.75;
  for(let i=0;i<=4;i++){
    const y=bottom-(bottom-top)*i/4;ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(right,y);ctx.stroke();ctx.textAlign="right";ctx.fillText(displayNumber(max*i/4,1),left-5,y+3);
  }
  for(let i=0;i<=4;i++){
    const x=left+(right-left)*i/4;ctx.beginPath();ctx.moveTo(x,top);ctx.lineTo(x,bottom);ctx.stroke();ctx.textAlign=i===0?"left":i===4?"right":"center";ctx.fillText(duration?displayNumber(duration*i/4,1)+"s":i*25+"%",x,113);
  }
  if(!points.length)return;
  const coords=points.map(item=>[left+(right-left)*Math.min(1,Math.max(0,item.progress)),bottom-(bottom-top)*item.mbps/max]);
  ctx.beginPath();ctx.moveTo(...coords[0]);for(const point of coords.slice(1))ctx.lineTo(...point);
  ctx.strokeStyle=color;ctx.lineWidth=2;ctx.shadowColor=color;ctx.shadowBlur=6;ctx.stroke();ctx.shadowBlur=0;
  if(coords.length===1){ctx.beginPath();ctx.arc(...coords[0],2.5,0,Math.PI*2);ctx.fillStyle=color;ctx.fill();return;}
  ctx.lineTo(coords.at(-1)[0],bottom);ctx.lineTo(coords[0][0],bottom);ctx.closePath();
  const fill=ctx.createLinearGradient(0,top,0,bottom);fill.addColorStop(0,color+"60");fill.addColorStop(1,color+"08");ctx.fillStyle=fill;ctx.fill();
}

Object.assign(translations, {
  statistics:["Statistics","آمار"], statisticsDesc:["Network and server resources in this session.","ترافیک و منابع سرور در این نشست."],
  statsWindow:["Last two minutes of this session","دو دقیقهٔ اخیر این نشست"],
  speed:["Speed test","تست سرعت"], speedDesc:["Throughput, latency, jitter and loss over a managed tunnel.","سرعت، پینگ، جیتر و افت در خود تونل."],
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
  wizardBasics:["Basics","تنظیمات اولیه"],wizardBasicsHint:["Define this server role, tunnel identity and endpoints.","نقش سرور، نام تونل و آدرس‌های اتصال را تعیین کنید."],
  wizardPreview:["Route preview","پیش‌نمایش مسیر"],wizardDraft:["Draft","پیش‌نویس"],
  wizardPreviewHint:["Planned connection · not a live tunnel","مسیر پیشنهادی · تونل فعال نیست"],
  wizardInputSummary:["Configuration summary","خلاصهٔ تنظیمات"],wizardInputSummaryHint:["Entered values only. Validation and connection occur when deployed.","فقط مقادیر واردشده؛ اعتبارسنجی و اتصال پس از راه‌اندازی انجام می‌شود."],
  wizardProvided:["Provided","وارد شده"],wizardPending:["Pending","در انتظار"],
  wizardSteps:["Tunnel setup steps","مراحل ساخت تونل"], wizardDestination:["Destination","مقصد"],
  wizardProtocol:["Protocol","پروتکل"], wizardSecurity:["Security and port","امنیت و پورت"],
  wizardFinish:["Forward and create","فوروارد و ساخت"], wizardImport:["Apply sync link","اعمال لینک همگام‌سازی"],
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
function chooseCreation(changes) {
  const c = state.create, d = c.draft;
  if (Object.hasOwn(changes,"role")) { if (c.role === changes.role) return; c.role = changes.role; }
  else {
    if (Object.entries(changes).every(([key,value]) => d[key] === value)) return;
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
function wizardAddress(key, required = false, family) {
  const d = state.create.draft;
  const iran = key === "iranIp";
  return controlField(t(iran ? "endpointIr" : "endpointForeign"),
    make("input",{dir:"ltr",name:key,value:d[key],required:required ? "" : null,
      inputmode:"text",spellcheck:"false",placeholder:family === 6 ? (iran ? "2001:db8::1" : "2001:db8::2") : (iran ? "192.0.2.1" : "192.0.2.2"),
      oninput:event => {d[key] = event.target.value.trim();}}),"topology");
}

function wizardDestination(c) {
  const d = c.draft;
  return make("div",{className:"wizard-stack enterprise-basics"},
    make("div",{},make("h3",{},t("wizardBasics")),make("p",{className:"muted enterprise-basics-hint"},t("wizardBasicsHint"))),
    c.role === "iran" ? controlField(t("tunnelName"),make("input",{dir:"ltr",name:"name",value:d.name,placeholder:"edge-tunnel",maxlength:32,
      required:"",pattern:"[A-Za-z0-9_\\-]{1,32}",oninput:event => {d.name = event.target.value;}})) : null,
    make("div",{className:"enterprise-basics-role"},make("strong",{},t("roleSection")),
      formOptions([["iran",t("iranRole"),t("iranDesc"),"↗"],["foreign",t("foreignRole"),t("foreignDesc"),"⇥"]],
      c.role,role => chooseCreation({role}),"roleSection")),
    c.role === "iran" ? make("div",{className:"field-grid enterprise-endpoints"},
      wizardAddress("iranIp",true),wizardAddress("foreignIp")) : null);
}

function wizardProtocols(c) {
  const d = c.draft;
  const engines = state.catalog[d.direction];
  const engine = engines.find(item => item.id === d.engine);
  return make("div",{className:"wizard-stack"},
    make("h3",{},t("topology")),
    formOptions([["reverse",t("reverse"),tr("Iran listens · Foreign connects"),"⇠"],
      ["direct",t("direct"),tr("Foreign listens · Iran connects"),"⇢"]],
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

// Local-only route art for a *draft*. Never imply a running tunnel or expose secrets.
function wizardRouteArt(reverse) {
  const svg=advancedSVG("svg",{viewBox:"0 0 560 245",class:"enterprise-route-art",role:"presentation","aria-hidden":"true",focusable:"false"});
  const el=advancedSVG;
  const defs=el("defs");
  const glass=el("linearGradient",{id:"wiz-glass",x1:"0",y1:"0",x2:"1",y2:"1"},[
    el("stop",{offset:"0","stop-color":"#8ddfff","stop-opacity":".32"}),el("stop",{offset:".55","stop-color":"#31a6e3","stop-opacity":".06"}),el("stop",{offset:"1","stop-color":"#191f63","stop-opacity":".28"})]);
  const trace=el("linearGradient",{id:"wiz-trace",x1:"0",x2:"1",y1:"0",y2:"0"},[
    el("stop",{offset:"0","stop-color":"#ffb26a"}),el("stop",{offset:".5","stop-color":"#ff6e35"}),el("stop",{offset:"1","stop-color":"#ffe0ab"})]);
  const glow=el("filter",{id:"wiz-glow",x:"-60%",y:"-120%",width:"220%",height:"340%"},[el("feGaussianBlur",{stdDeviation:"5"})]);
  const halo=el("radialGradient",{id:"wiz-halo"},[el("stop",{offset:"0","stop-color":"#f88438","stop-opacity":".4"}),el("stop",{offset:"1","stop-color":"#ff7b32","stop-opacity":"0"})]);
  const marker=el("marker",{id:"wiz-arrow",viewBox:"0 0 10 10",refX:"5",refY:"5",markerWidth:"4",markerHeight:"4",orient:"auto-start-reverse"},[el("path",{d:"M 0 0 L 10 5 L 0 10 z",fill:"#ffd7aa"})]);
  defs.append(glass,trace,glow,halo,marker);svg.append(defs);
  const grid=el("g",{class:"enterprise-wizard-grid"});
  for(let i=0;i<14;i++)grid.append(el("line",{x1:0,y1:130+i*9,x2:560,y2:130+i*9}));
  for(let i=-6;i<18;i++)grid.append(el("line",{x1:280+(i-5)*20,y1:129,x2:i*42,y2:245}));
  svg.append(grid);
  // Three panes with bright edge highlights create genuine perspective depth.
  const path=reverse?"M495 172 C443 170 424 99 371 113 S294 181 246 141 S156 118 68 174":"M68 174 C156 118 198 101 246 141 S328 156 371 113 S443 170 495 172";
  const endpoint=(x,y)=>el("g",{},[el("ellipse",{cx:x,cy:y+16,rx:52,ry:20,fill:"url(#wiz-halo)"}),
    el("path",{d:`M${x-32} ${y}v9a32 10 0 0 0 64 0v-9`,fill:"#172b39",stroke:"#5d8195","stroke-width":"1"}),
    el("ellipse",{cx:x,cy:y,rx:32,ry:10,fill:"#282737",stroke:"#73c7eb","stroke-opacity":".65"}),
    el("ellipse",{cx:x,cy:y,rx:15,ry:5,fill:"#ff6e35",filter:"url(#wiz-glow)"}),
    el("ellipse",{cx:x,cy:y,rx:15,ry:5,fill:"none",stroke:"#ff8b57","stroke-width":"2"}),
    el("ellipse",{cx:x,cy:y,rx:8,ry:3,fill:"none",stroke:"#ffe3bd","stroke-width":"1"})]);
  svg.append(endpoint(68,174),endpoint(495,172));
  const layer=(x,y,w,h)=>el("g",{},[
    el("path",{d:`M${x+4} ${y-2} Q${x} ${y} ${x} ${y+7} V${y+h} Q${x} ${y+h+8} ${x+6} ${y+h+9} l${w-10} -18 q8 -2 8 -10 v-${h-12} q0 -8 -7 -10 z`,fill:"url(#wiz-glass)",stroke:"#8bcbfa","stroke-opacity":".78","stroke-width":"1.5"}),
    el("path",{d:`M${x+7} ${y+8} L${x+w-7} ${y+13} M${x+7} ${y+h+2} L${x+w-8} ${y+h-16}`,stroke:"#c8ebff","stroke-opacity":".35",fill:"none","stroke-width":"1.2"})]);
  svg.append(layer(145,52,84,138),layer(244,35,94,153),layer(347,43,91,145));
  svg.append(el("path",{d:path,fill:"none",stroke:"#ff753f","stroke-opacity":".75","stroke-width":"17",filter:"url(#wiz-glow)"}),
    el("path",{d:path,fill:"none",stroke:"url(#wiz-trace)","stroke-opacity":".32","stroke-width":"11"}),
    el("path",{d:path,fill:"none",stroke:"url(#wiz-trace)","stroke-width":"4","stroke-linecap":"round"}),
    el("path",{d:path,fill:"none",stroke:"#ffe1b3","stroke-width":"1.3","stroke-linecap":"round","stroke-dasharray":"3 11","marker-end":"url(#wiz-arrow)"}));
  return svg;
}
function renderWizardPreview(){
  const target=$("enterprise-wizard-preview"); if(!target||!state.create||!state.catalog)return;
  const c=state.create,d=c.draft;
  const foreign=c.role==="foreign";
  const engine=state.catalog[d.direction]?.find(item=>item.id===d.engine);
  const label=(title,value)=>make("div",{className:"enterprise-route-end"},make("strong",{},title),make("bdi",{dir:"ltr"},shown(value)));
  const diagram=make("div",{className:"enterprise-route-scene"},
    make("div",{className:"enterprise-route-endpoints"},label(t("endpointIr"),foreign?null:d.iranIp),label(t("endpointForeign"),foreign?null:d.foreignIp)),
    wizardRouteArt(d.direction==="reverse"),
    make("div",{className:"enterprise-route-caption"},make("small",{},t("iranRole")),make("strong",{},foreign?t("wizardImport"):shown(engine?.title)+(d.transport?" / "+d.transport:"")),make("small",{},t("foreignRole"))));
  // Validation is deliberately a draft-input summary, not server-side or connectivity verification.
  const nameInput=$("wizard-form")?.querySelector('[name="name"]');
  const presentValue=(value)=>typeof value==="string"&&value.trim().length>0;
  const row=(key,value,supplied)=>make("div",{className:"enterprise-validation-row"},make("span",{className:supplied?"enterprise-checked":"enterprise-pending","aria-label":t(supplied?"wizardProvided":"wizardPending")},supplied?glyph("check"):"·"),make("span",{},key),make("bdi",{},shown(value)));
  const rows=foreign ? [row(t("roleSection"),t("foreignRole"),true),row(t("link"),t(presentValue(d.link)?"wizardProvided":"wizardPending"),presentValue(d.link))] : [
    row(t("tunnelName"),d.name,presentValue(d.name)&&(!nameInput||nameInput.validity.valid)),
    row(t("roleSection"),t("iranRole"),true),row(t("direction"),t(d.direction),c.step>=1),
    row(t("engine"),engine?.title,!!engine&&c.step>=1),row(t("transport"),d.transport,!!engine?.transports.some(item=>item.id===d.transport)&&c.step>=1),
    row(t("endpointIr"),d.iranIp,presentValue(d.iranIp)),row(t("endpointForeign"),d.foreignIp,presentValue(d.foreignIp)),
    row(t("forward"),d.ports.length?num(d.ports.length):null,d.ports.length>0&&d.ports.every(port=>presentValue(String(port.bind??""))&&presentValue(String(port.target??""))))];
  target.replaceChildren(make("header",{className:"enterprise-preview-heading"},make("h3",{},glyph("topology"),t("wizardPreview")),tag(t("wizardDraft"))),
    make("p",{className:"muted enterprise-preview-note"},t("wizardPreviewHint")),diagram,
    make("section",{className:"enterprise-validation"},make("h3",{},t("wizardInputSummary")),make("p",{className:"muted"},t("wizardInputSummaryHint")),...rows));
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
  form.append(body,make("aside",{id:"enterprise-wizard-preview",className:"enterprise-wizard-preview", "aria-label":t("wizardPreview")}),make("footer",{className:"wizard-footer"}));
  root.replaceChildren(steps,form);
  renderSettings();
  renderCreationSummary();
  renderDeployment();
}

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
    c.step >= 2 && (!c.schema || c.loading || c.error));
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
      button(t("close"),{onclick:() => navigate(state.createFrom || "overview")}),
    busyJob ? button(t("cancelActiveWork"),{onclick:() => cancelWorkflow(job)},"danger") : null,
    complete && finishedStep ? button(t("create"),{onclick:() => {
      state.job = null;
      state.create = newCreation();
      openCreation();
    }},"primary") : make("button",{type:"submit",className:"button primary",disabled:locked ? "" : null},
      t(finishedStep ? (c.role === "iran" ? "launch" : "applyLink") : "wizardNext")));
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
  const routeCards=list.map((row,index)=>{
    const [label,tone]=status(row),preferred=!!(view.active&&(row.preferred||row.name===view.preferred||row.name===view.manualPath));
    return make("div",{className:"adv-backend "+(tone||"unknown")+(preferred?" selected":"")+(activeConnections(row)?" carrying":"")},
      glyph("cores"),
      make("div",{},make("strong",{dir:"auto"},row.name||"—"),make("small",{dir:"auto"},[row.engine,row.transport].filter(Boolean).join(" / ")||"—")),
      make("div",{className:"enterprise-route-state"},Number.isFinite(row.weight)?make("strong",{dir:"ltr"},t("balWeight")+" "+num(row.weight,1)):null,tag(t(label),tone)));
  });
  const fabric=advancedSVG("svg",{class:"adv-routing-lines",viewBox:"0 0 1000 500",preserveAspectRatio:"none","aria-hidden":"true"});
  fabric.dataset.linkSignature=JSON.stringify([!!view.active,list.map(row=>[row.name,status(row)[1],!!(row.preferred||row.name===view.preferred||row.name===view.manualPath),activeConnections(row)])]);
  const appendWire=(d,tone)=>{
    fabric.append(advancedSVG("path",{d,class:"enterprise-wire-bed "+tone}),
      advancedSVG("path",{d,class:"adv-route-wire "+tone}),
      advancedSVG("path",{d,class:"enterprise-wire-highlight "+tone}));
  };
  const ingressD="M 150 250 C 240 250 245 280 350 250 S 430 250 495 250";
  appendWire(ingressD,view.active?(list.some(activeConnections)?"selected":"ready"):"unknown");
  if(list.some(activeConnections))fabric.append(routeStream(ingressD,"routing"));
  for(const [index,row] of list.entries()){
    const y=500*(index+.5)/list.length,[,tone]=status(row);
    const chosen=!!(view.active&&(row.preferred||row.name===view.preferred||row.name===view.manualPath));
    const wireTone=chosen&&tone==="good"?"selected":tone==="good"?"ready":tone||"unknown";
    const d=`M 495 250 C 610 250 580 ${y} 680 ${y} L 860 ${y}`;
    appendWire(d,wireTone);
    if(activeConnections(row))fabric.append(routeStream(d,"routing",index));
  }
  const col=(k,value)=>make("div",{className:"adv-stat"},make("small",{},t(k)),make("strong",{dir:"auto"},value));
  return make("section",{className:"adv-balance-scene"},
    make("div",{className:"adv-balance-title"},make("div",{},make("h3",{},t("advRoutingFabric")),make("p",{},t("advRoutingHint"))),
      tag(t(view.active?"balOn":"balOff"),view.active?"good":"")),
    make("div",{className:"adv-router-topology enterprise-routing-scene"},fabric,
      make("div",{className:"adv-ingress enterprise-routing-plane"},
        make("h3",{},t("advIngress")),make("div",{className:"enterprise-routing-chip"},glyph("tunnels"),
          make("div",{},make("strong",{dir:"auto"},view.listenPort?joined(":",view.listenAddress,view.listenPort):"—"),
            view.active&&view.protocols?.length?tag(view.protocols.join(" / ").toUpperCase(),"good"):tag(t("balOff"))))),
      make("div",{className:"adv-router-body enterprise-routing-plane"},
        make("h3",{},t("balance")),make("div",{className:"enterprise-routing-chip enterprise-routing-selected"},glyph("balance"),
          make("div",{},make("strong",{},"KEROV"),tag(t(view.active?"balOn":"balOff"),view.active?"good":""))),
        make("div",{className:"enterprise-routing-facts"},
          make("small",{},t("balStrategy")),make("strong",{},view.appliedStrategy?balanceStrategyLabel(view.appliedStrategy):"—"),
          make("small",{},t("balPreferred")),make("strong",{dir:"auto"},view.preferred||view.manualPath||"—"))),
      make("div",{className:"adv-route-endpoints enterprise-routing-plane"},make("h3",{},t("entBackends")),routeCards.length?routeCards:message(t("balNoTunnels")),
        (view.active?routes:configured).length>list.length?make("small",{},num((view.active?routes:configured).length-list.length)+" "+t("advMoreRoutes")):null)),
    make("div",{className:"adv-balance-policy-strip"},col("advRoutePolicy",view.appliedStrategy?balanceStrategyLabel(view.appliedStrategy):"—"),
      col("balPreferred",view.active?(view.preferred||view.manualPath||"—"):"—"),
      col("balUsableRoutes",view.active?num(routes.filter(row=>!row.draining&&(row.udpHealthy||row.healthy&&row.routingBlock!=="destination")).length)+" / "+num(configured.length):num(configured.length))),
    view.active&&routes.length?make("section",{className:"adv-route-table"},make("h3",{},t("advRouteTable")),
      enterpriseResponsiveTable(["name","status","balWeight","balActive","balLatency","balAssigned"].map(t),routes.map(row=>{
        const [label,tone]=status(row);return [make("strong",{dir:"auto",className:(row.preferred||row.name===view.preferred||row.name===view.manualPath)?"adv-route-preferred":""},row.name),tag(t(label),tone),num(row.weight,1),
          num(row.active),Number.isFinite(row.latency)?num(row.latency,1)+" ms":"—",num(row.total)];
      }))):null);
}

function renderBalanceStatus(view, force = false) {
  const status = $("balance-status");
  if (!force && (balanceMutation || status.contains(document.activeElement))) return;
  const key = JSON.stringify([state.lang,view.active,view.probeActive,view.destinationPort,view.configured,
    view.routes,view.protocols,view.manualPath,view.lastAssigned,view.lastUDP,view.udpPreferred,view.udpRejected,
    view.preferred,view.rejected,view.rotationBytes,view.rotationNext,view.udpRotationBytes,view.udpRotationNext,
    view.rotationPool,view.udpRotationPool,view.policy,view.appliedStrategy,view.listenPort,view.listenAddress,view.collecting]);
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
  if(routeTable)status.append(routeTable);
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
    const lanes=make("div",{className:"route-bars"});
    for(const protocol of ["tcp","udp"]){
      const field=protocol==="tcp"?"active":"udpActive";
      const total=view.routes.reduce((n,row)=>n+(row[field]||0),0);
      if(!total)continue;
      lanes.append(make("h3",{},protocol.toUpperCase()+" · "+t("balActive")+" · "+num(total)));
      for(const row of view.routes){
        const value=row[field]||0;
        lanes.append(make("div",{className:"route-share"},ltr(row.name),
          make("progress",{max:total,value,"aria-label":row.name+" "+protocol}),ltr(num(value)+" · "+num(value/total*100,1)+"%")));
      }
    }
    if(lanes.childElementCount)status.append(lanes);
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
    balanceView = view;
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
    balanceView = view;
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
$("overview-range").addEventListener("change",()=>{state.range=Number($("overview-range").value);updateChartRange();});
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
  box.replaceChildren(make("div",{className:"diagnostic-summary"},
    make("ul",{className:"diagnostic-list"},[
      make("li",{},t("otpAdmin")," · ",otpBadge(data?.adminOtpEnabled)),
      ...users.map(u=>make("li",{},ltr(u.name)," · ",otpBadge(u.otpEnabled)))
    ])));
}
function renderAudit(report) {
  const root=$("audit-result");
  if(report.available===false){root.replaceChildren(message(t("auditUnavailable")));return;}
  const rows=Array.isArray(report.events)?report.events:[];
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
    services=Array.isArray(report.services)?report.services:[],warnings=Array.isArray(report.warnings)?report.warnings:[];
  const val=(n,suffix)=>Number.isFinite(n)?num(n,1)+" "+suffix:"—";
  const labelFor=(tone)=>t(tone==="good"?"advHealthy":tone==="warning"?"warnings":tone==="bad"?"advNeedsReview":"unknown");
  const toneFor=(n,limit)=>Number.isFinite(n)?n>=limit?"warning":"good":"";
  const module=(label,icon,value,tone,hint)=>enterpriseLayer(make("div",{className:"adv-doctor-module "+(tone||"unknown")},
    glyph(icon),make("div",{},make("h3",{},t(label)),make("strong",{dir:"auto"},value),make("small",{},hint)),tag(labelFor(tone),tone)),tone||"unknown");
  const checklist=(label,summary,tone)=>make("div",{className:"adv-diag-row "+(tone||"unknown")},
    make("span",{className:"adv-diag-dot","aria-hidden":"true"},tone==="good"?"✓":tone==="warning"||tone==="bad"?"!":"?"),
    make("strong",{},t(label)),tag(labelFor(tone),tone),make("small",{dir:"auto"},summary));
  const list=(items,label)=>make("details",{className:"adv-diagnostic-detail"},make("summary",{},t(label)+" · "+num(items.length)),
    items.length?make("ul",{className:"diagnostic-list"},items.map(item=>
      make("li",{},tag(t(item.present?"doctorPresent":"doctorMissing"),item.present?"good":item.optional?"warning":"bad"),
        ltr(item.name)," · ",t(item.optional?"doctorOptional":"doctorRequired")))):message("—"));
  const absent=list=>list.filter(x=>x.present===false&&!x.optional).length;
  const serviceFailures=services.filter(row=>row.status==="failed").length;
  const serviceUnknown=services.filter(row=>!row.status||row.status==="unknown").length;
  const configBad=services.filter(row=>["missing","empty","invalid","unverified"].includes(row.config)).length;
  const backupKnown=Number.isFinite(backups.encrypted_count)&&Number.isFinite(backups.legacy_count);
  root.replaceChildren(make("div",{className:"adv-doctor-layout"},
    make("section",{className:"adv-exploded-scene"},
      make("div",{className:"enterprise-layer-title"},make("h3",{},t("entStack")),make("p",{},t("entStackHint"))),
      make("div",{className:"enterprise-glass-stack adv-machine"},
        module("doctorServices","tools",services.length?num(services.length)+" · "+num(serviceFailures)+" "+t("failed"):"—",
          services.length?serviceFailures?"bad":serviceUnknown?"warning":"good":"",t("doctorConfig")+" · "+num(configBad)+" "+t("advNeedsReview")),
        module("cores","cores",cores.length?num(cores.filter(d=>d.present===true).length)+" / "+num(cores.length):"—",
          cores.length?absent(cores)?"bad":"good":"",num(absent(cores))+" "+t("doctorMissing")),
        module("doctorDeps","tunnels",dependencies.length?num(dependencies.filter(d=>d.present===true).length)+" / "+num(dependencies.length):"—",
          dependencies.length?absent(dependencies)?"bad":"good":"",num(absent(dependencies))+" "+t("doctorMissing")),
        module("doctorSupport","cpu",[platform.os,platform.version,platform.architecture].filter(Boolean).join(" · ")||"—",
          typeof platform.supported==="boolean"?platform.supported?"good":"warning":"",t("cpu")+" "+val(resources.cpu_percent,"%")+" · "+t("ram")+" "+val(resources.memory_percent,"%")))),
    make("section",{className:"adv-doctor-checks"},
      make("div",{className:"card-heading"},make("h3",{},t("advChecklist")),make("small",{},state.doctorCheckedAt?t("advLastRun")+": "+new Date(state.doctorCheckedAt).toLocaleString(state.lang==="fa"?"fa-IR":"en-GB"):t("advRecordedCheck"))),
      checklist("cpu",val(resources.cpu_percent,"%"),toneFor(resources.cpu_percent,85)),
      checklist("ram",val(resources.memory_percent,"%"),toneFor(resources.memory_percent,85)),
      checklist("disk",val(resources.disk_percent,"%"),toneFor(resources.disk_percent,90)),
      checklist("doctorDeps",num(absent(dependencies))+" / "+num(dependencies.filter(d=>!d.optional).length)+" "+t("doctorMissing"),dependencies.length?absent(dependencies)?"bad":"good":""),
      checklist("cores",num(absent(cores))+" / "+num(cores.filter(d=>!d.optional).length)+" "+t("doctorMissing"),cores.length?absent(cores)?"bad":"good":""),
      checklist("doctorServices",num(serviceFailures)+" / "+num(services.length)+" "+t("failed"),services.length?serviceFailures?"bad":serviceUnknown?"warning":"good":""),
      checklist("doctorConfig",num(configBad)+" / "+num(services.length)+" "+t("advNeedsReview"),services.length?configBad?"warning":"good":""),
      checklist("advBackups",(backupKnown?num(backups.encrypted_count)+" "+t("advArchives"):"—"),backupKnown?backups.encrypted_count?"good":"warning":""),
      make("section",{className:"enterprise-doctor-warnings"},make("h3",{},t("entDiagnosticWarnings")),
        warnings.length?make("ul",{},warnings.filter(v=>v!=null).map(w=>make("li",{},glyph("failedTunnel"),String(w)))):message(t("doctorNoIssues"))))),
    make("div",{className:"adv-doctor-detail-grid"},list(dependencies,"doctorDeps"),list(cores,"cores"),
      make("details",{className:"adv-diagnostic-detail adv-diag-notes",open:warnings.length>0},make("summary",{},t("warnings")+" · "+num(warnings.length)),warnings.length?
        make("ul",{className:"diagnostic-list"},warnings.filter(w=>w!=null).map(w=>make("li",{},String(w)))):message(t("doctorNoIssues"))),
      make("details",{className:"adv-diagnostic-detail"},make("summary",{},t("advBackups")),make("div",{className:"pulse"},pulse([
        ["doctorEncBackups",num(backups.encrypted_count)],["doctorLegacyBackups",num(backups.legacy_count)]])))),
    make("section",{className:"adv-doctor-service-list"},make("h3",{},t("doctorServices")),services.length?
      table(["name","status","auditOutcome","doctorReason","ram","doctorCpuTime","doctorRestarts","doctorConfig"].map(t),
        services.map(row=>[ltr(row.name),serviceStatus(row.status),ltr(row.result||"—"),ltr(row.reason||"—"),
          val(row.memory_mib,"MiB"),val(row.cpu_seconds,"s"),num(row.restarts),ltr(row.config||"—")])):message("—"))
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
  dockMore:"M4 12h.2M12 12h.2M20 12h.2",dockGauge:"M3 17a9 9 0 1 1 18 0M12 16l5-6M12 16h.1M6.5 9.5l1 1M12 6v2M17.5 9.5l-1 1",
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
    const key=n.id==="bottom-tests"?"dockGauge":n.id==="bottom-more"?"dockMore":n.dataset.page==="tunnels"?"topology":n.dataset.page==="settings"?"gear":n.dataset.page;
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
function recentBench(){
  $("last-bench").replaceChildren(advancedRace(benchFlow(state.job?.flow)?state.job:null));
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

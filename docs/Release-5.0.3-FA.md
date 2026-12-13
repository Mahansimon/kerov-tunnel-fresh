# Kerov Tunnel 5.0.3

مسیر CLI برای Smart Tunnel در Kerov گزینهٔ **01 Create Tunnel → 4 Overal-Tun Smart Tunnel** است. در پنل وب از **Benchmark → Overal-Tun Smart Tunnel** وارد شوید.

این مسیر از امتیازدهی Smart Tunnel خود Overal-Tun v6.0 استفاده می‌کند. گزینه‌های هدف Auto، Spoof، Standard و Stealth هستند. تحلیل، پینگ، jitter، packet loss، پاسخ مسیر TCP، DNS دامنه، CPU/RAM، BBR و پورت پیشنهادی را گزارش می‌کند. الگوریتم اصلی بین FakeTCP، ICMP، Stealth Pro+، WSS و TLS امتیاز می‌دهد. برای آزمون واقعی هر هشت نوع اتصال از Benchmark یا Load Balancing استفاده کنید.

در ایران پس از تأیید، فرم Kerov با ترنسپورت پیشنهادی باز می‌شود. در خارج می‌توانید لینک صادرشده از ایران را اعمال کنید. اگر در فرم ایران مقصد SSH را وارد کنید، Kerov از همان قابلیت جفت‌کردن SSH نسخهٔ قبلی استفاده می‌کند.

برای انتخاب دستی، مسیر **01 Create Tunnel → 1 Iran Server → 1 Reverse → 6 Overal-Tun** را باز کنید. TLS، WSS، QUIC و KCP همان گزینه‌های مستقیم FRP هستند. Stealth Pro+ از FRP پشت Nginx استفاده می‌کند و سه حالت Raw از FRP/QUIC روی udp2raw استفاده می‌کنند.

[راهنمای نصب خودکار پیش‌نیازها](Release-5.0.2-FA.md) · [راهنمای تنظیم Overal-Tun](Release-5.0.1-FA.md)

# وب‌سایت epastech.ir

وب‌سایت شرکت الکترو پرتو افزار آزمایی سبلان (شرکت فناوری ایپاس). سایت «استاتیک» است: دیتابیس و سرور ندارد و روی GitHub Pages میزبانی می‌شود.

هر تغییری که در شاخه‌ی `main` ثبت شود، خودکار ساخته و منتشر می‌شود (حدود یک تا دو دقیقه). اگر فایلی خطا داشته باشد، ساخت متوقف می‌شود و نسخه‌ی قبلی سایت سر جایش می‌ماند.

## کدام فایل را ویرایش کنم؟

| کار | فایل |
| --- | --- |
| نام شرکت، شعار، اطلاعات تماس، حوزه‌های تخصصی، متن صفحه‌ی اصلی و درباره ما | `content/site.json` |
| محصولات و دسته‌بندی‌ها | `content/products.json` |
| عکس محصولات | `static/assets/img/products/` |
| کاتالوگ‌های PDF | `static/assets/docs/` |
| ظاهر سایت (رنگ، فاصله، فونت) | `static/assets/css/main.css` |
| چیدمان صفحه‌ها | `templates/` |

فایل‌ها را می‌توان مستقیم در سایت گیت‌هاب ویرایش کرد: فایل را باز کنید، روی آیکون مداد بزنید، تغییر دهید و **Commit changes** را بزنید.

## اطلاعات تماس (`content/site.json`)

```json
"contact": {
  "phones": [
    { "label": "تلفن دفتر", "number": "045-12345678" },
    { "label": "همراه", "number": "0912 345 6789" }
  ],
  "email": "info@epastech.ir",
  "address": "استان، شهر، خیابان، پلاک",
  "postalCode": "1234567890",
  "hours": "شنبه تا چهارشنبه، ۸ تا ۱۶",
  "mapUrl": "پیوند نشان، بلد یا Google Maps",
  "whatsapp": "0912 345 6789",
  "social": [
    { "type": "telegram", "label": "تلگرام", "url": "https://t.me/..." },
    { "type": "bale", "label": "بله", "url": "https://ble.ir/..." },
    { "type": "linkedin", "label": "لینکدین", "url": "https://www.linkedin.com/company/..." }
  ],
  "formEmbedUrl": ""
}
```

- هر موردی که خالی بماند (`""` یا `[]`) در سایت نمایش داده نمی‌شود.
- شماره‌ها را با رقم انگلیسی بنویسید؛ سایت خودش آن‌ها را فارسی نشان می‌دهد.
- `formEmbedUrl`: پیوند «جاسازی» یک فرم آنلاین (مثلاً پرس‌لاین). اگر پر شود، فرم در صفحه‌ی تماس نمایش داده می‌شود.

## افزودن محصول (`content/products.json`)

یک بلوک جدید به فهرست `products` اضافه کنید:

```json
{
  "slug": "laser-driver-ld100",
  "name": "نام محصول",
  "model": "LD-100",
  "category": "photonics",
  "featured": true,
  "summary": "توضیح یک‌خطی که روی کارت محصول دیده می‌شود.",
  "description": ["پاراگراف اول.", "پاراگراف دوم."],
  "features": ["ویژگی ۱", "ویژگی ۲"],
  "specs": [["ولتاژ ورودی", "12 V"], ["ابعاد", "100 × 60 × 30 mm"]],
  "image": "assets/img/products/ld100.webp",
  "gallery": ["assets/img/products/ld100-back.webp"],
  "datasheet": "assets/docs/ld100.pdf"
}
```

- `slug` نشانی صفحه‌ی محصول است (`epastech.ir/products/laser-driver-ld100/`): فقط حروف کوچک انگلیسی، رقم و خط تیره؛ برای هر محصول یکتا.
- `category` باید یکی از `id`های بخش `categories` همان فایل باشد.
- `featured: true` محصول را در صفحه‌ی اصلی نشان می‌دهد (سه مورد اول).
- عکس‌ها: نسبت ۴ به ۳ (مثلاً ۱۲۰۰ × ۹۰۰ پیکسل)، قالب WebP یا JPG، ترجیحاً زیر ۲۰۰ کیلوبایت.
- `model`، `description`، `features`، `specs`، `gallery` و `datasheet` اختیاری‌اند.

## حالت پیش‌نمایش

تا وقتی در `content/site.json` مقدار `"draft": true` باشد، نوار زرد «نسخه پیش‌نمایش» بالای سایت دیده می‌شود و به موتورهای جستجو گفته می‌شود سایت را فهرست نکنند. وقتی محتوا نهایی شد آن را `false` کنید.

## شعار بالای صفحه‌ی اصلی

- شعار در دو سطر نوشته می‌شود: سطر اول `home.hero.title` و سطر دوم (رنگی) `home.hero.titleHighlight` در `content/site.json`. متن کامل شعار برای پابرگ در `company.slogan` است.
- اندازه‌ی نوشته خودکار با عرض صفحه کم و زیاد می‌شود تا سطر اول روی یک خط بماند (تا عرض حدود ۳۴۰ پیکسل). این اندازه برای متن فعلی تنظیم شده است (`5.4cqi` در بخش `.hero h1` فایل `static/assets/css/main.css`)؛ اگر سطر اول بلندتر شود، آن عدد باید کوچک‌تر شود.

## لوگو و رنگ

- همه‌ی فایل‌های لوگو از فایل اصلی شرکت (`logo2.tif`، چاپی و CMYK) با حفظ پروفایل رنگ ساخته شده‌اند. رنگ بنفش برند روی نمایشگر `#a04598` است و رنگ‌های سایت در ابتدای `static/assets/css/main.css` از همین رنگ گرفته شده‌اند.
- رنگ بخش‌های بنفش در ابتدای همان فایل تنظیم می‌شود: زمینه‌ی بالای صفحه‌ها (پشت تیترها) با `--hero-tint` و `--hero-base`، نوار بالای سایت با `--header-tint`، و پابرگ، قاب نمودار سیگنال، نوار «پروژه یا نیاز خاصی دارید؟» و دکمه‌ی تیره با `--night-950` تا `--night-800`. نوشته‌های روی این رنگ‌ها سفیدند؛ اگر رنگ‌ها از مقدار فعلی روشن‌تر شوند، خوانایی نوشته‌ها (به‌خصوص نوشته‌های صورتی) کم می‌شود.
- `static/assets/img/logo-emblem.png`: نشان (سربرگ و پابرگ)؛ مسیرش در `company.logo` فایل `content/site.json` است.
- `static/assets/img/logo-wordmark-white.png`: نوشته‌ی EPAS به رنگ سفید برای زمینه‌ی تیره (پابرگ).
- `static/assets/img/logo-card.jpg`: نسخه‌ی دوم لوگو (صفحه‌ی درباره ما).
- آیکون مرورگر: `static/assets/img/favicon-32.png`، `static/assets/img/favicon-192.png` و `static/assets/img/apple-touch-icon.png`
- تصویر اشتراک‌گذاری پیوندها: `static/assets/img/og-image.jpg` (۱۲۰۰ × ۶۳۰ پیکسل؛ فایل مبدأ در `design/og-image.html`)

## عکس‌ها

- عکس بالای صفحه‌ی اصلی (`hero-pcb.webp`) و دو کارت «حوزه‌های فعالیت» (`field-electronics.webp` و `field-photonics.webp`) عکس‌های واقعی با مجوز آزاد هستند که به رنگ برند درآمده‌اند. منبع و مجوز هر کدام در `CREDITS.md` آمده است.
- این عکس‌ها موقت‌اند؛ بهتر است با عکس محصولات و محیط کار خود شرکت جایگزین شوند. مسیر هر عکس در `content/site.json` (بخش‌های `home.hero` و `home.fields.tiles`) نوشته شده است.
- نورهای متحرک روی عکس بالای صفحه با خط‌های همان عکس تنظیم شده‌اند (تابع `hero_light` در `build.py`). اگر آن عکس عوض شود، این مسیرها هم باید دوباره تنظیم شوند.
- هنگام ساخت سایت، به نشانی هر عکس یک شناسه‌ی نسخه (`?v=…`) اضافه می‌شود که با تغییر محتوای فایل عوض می‌شود. به همین دلیل اگر عکسی را با همان نام جایگزین کنید، بازدیدکننده‌ها بلافاصله عکس جدید را می‌بینند.

## ساخت روی کامپیوتر خودتان (اختیاری)

به Python 3.9 یا جدیدتر نیاز دارد؛ کتابخانه‌ی اضافه لازم نیست.

```
python build.py
python -m http.server 8000 --directory dist
```

سپس `http://localhost:8000` را در مرورگر باز کنید. پوشه‌ی `dist` خروجی ساخت است و در گیت ثبت نمی‌شود.

## دامنه و DNS

- دامنه‌ی `epastech.ir` در ایرنیک ثبت است و نیم‌سرورهایش روی Cloudflare تنظیم شده (`marlowe.ns.cloudflare.com` و `rex.ns.cloudflare.com`).
- در Cloudflare چهار رکورد A برای `@` (نشانی‌های GitHub Pages: `185.199.108.153` تا `185.199.111.153`) و یک رکورد CNAME برای `www` (به `epastech.github.io`) وجود دارد. **Proxy status همه‌ی آن‌ها «Proxied» (ابر نارنجی)** و حالت **SSL/TLS روی Full** است.
- دلیل: از داخل ایران اتصال مستقیم به GitHub Pages با دامنه‌ی اختصاصی برقرار نمی‌شود. بازدیدکننده به Cloudflare وصل می‌شود و Cloudflare سایت را از گیت‌هاب می‌گیرد. رکوردها را به «DNS only» برنگردانید.
- در Cloudflare باید **ECH (Encrypted Client Hello)** و **HTTP/3 (QUIC)** خاموش باشند؛ اتصال‌هایی که از این دو استفاده می‌کنند در ایران قطع می‌شوند و سایت در مرورگرهایی مثل Chrome باز نمی‌شود. پلن رایگان کلید ECH را در داشبورد ندارد؛ فایل `tools/disable-cloudflare-ech.cmd` هر دو را از طریق API خاموش می‌کند (توکن لازم: Zone Settings — Edit و Zone — Read برای همین دامنه). HTTP/3 را در داشبورد هم می‌توان خاموش کرد: Speed ← Settings ← Protocol Optimization.
- بررسی: نشانی `https://epastech.ir/cdn-cgi/trace` باید `sni=plaintext` و `http=http/2` نشان دهد. اگر `sni=encrypted` دیده شود، ECH هنوز روشن است.
- **Web Analytics (RUM)** در Cloudflare خاموش است (Web analytics ← Manage site ← Disable). اسکریپت آن (`static.cloudflareinsights.com`) از ایران باز نمی‌شود و اگر روشن باشد، بارگذاری هر صفحه حدود ۳۰ ثانیه طول می‌کشد.
- در گیت‌هاب (Settings ← Pages) دامنه‌ی اختصاصی `epastech.ir` ثبت و «Enforce HTTPS» روشن است.

## فونت

فونت [وزیرمتن](https://github.com/rastikerdar/vazirmatn) با مجوز SIL Open Font License 1.1 (متن مجوز: `static/assets/fonts/OFL.txt`).

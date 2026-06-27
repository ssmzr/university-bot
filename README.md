# 🎓 University Assistant Bot

ربات دستیار دانشگاه – ساخته شده با Python 3.12 + Aiogram 3.x + PostgreSQL

---

## ✨ امکانات

| بخش | قابلیت‌ها |
|---|---|
| 📚 دروس | ثبت، ویرایش، حذف – با واحد و جلوگیری از تکرار |
| 🗓 کلاس‌ها | برنامه هفتگی (شنبه تا چهارشنبه) – مشاهده امروز/فردا/هفتگی |
| 📝 تکالیف | ثبت با اولویت + تاریخ شمسی + علامت‌گذاری تکمیل |
| 📖 امتحانات | ثبت با تاریخ، ساعت، مکان و توضیحات |
| 📊 داشبورد | خلاصه کامل وضعیت تحصیلی |
| ⚙ تنظیمات | منطقه زمانی، زمان یادآوری، خروجی/ورودی داده |
| 🔔 یادآور | تکالیف: ۲۴h، ۱۲h، ۳h قبل – امتحانات: ۷d، ۳d، ۱d، ۳h قبل |
| 📅 تقویم | پشتیبانی کامل از تقویم جلالی (شمسی) |
| 📨 پیام روزانه | ارسال خودکار برنامه امروز ساعت ۰۷:۰۰ تهران |

---

## 🗂 ساختار پروژه

```
university_bot/
├── app/
│   ├── config/          # تنظیمات از .env
│   ├── database/
│   │   ├── models/      # ORM models (SQLAlchemy 2.x)
│   │   └── repositories/# Repository pattern
│   ├── handlers/        # Aiogram routers
│   ├── keyboards/       # Reply & Inline keyboards
│   ├── middlewares/     # Error + DB session
│   ├── scheduler/       # APScheduler jobs
│   ├── services/        # Business logic layer
│   ├── states/          # FSM state groups
│   └── utils/           # Jalali helpers, logging, constants
├── migrations/          # Alembic migrations
├── main.py
├── alembic.ini
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

---

## 🚀 راه‌اندازی محلی

### پیش‌نیازها

- Python 3.12+
- PostgreSQL 14+
- pip

### ۱. کلون و نصب

```bash
git clone https://github.com/your-org/university-bot.git
cd university-bot

python -m venv .venv
source .venv/bin/activate          # Linux/macOS
# یا: .venv\Scripts\activate       # Windows

pip install -r requirements.txt
```

### ۲. متغیرهای محیطی

```bash
cp .env.example .env
```

فایل `.env` را ویرایش کنید:

```env
BOT_TOKEN=your_telegram_bot_token
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/university_bot
DATABASE_SYNC_URL=postgresql://user:pass@localhost:5432/university_bot
LOG_LEVEL=INFO
TIMEZONE=Asia/Tehran
```

### ۳. ایجاد دیتابیس

```bash
createdb university_bot   # یا از pgAdmin استفاده کنید
```

### ۴. Migration

```bash
alembic upgrade head
```

### ۵. اجرا

```bash
python main.py
```

---

## 🐳 راه‌اندازی با Docker

```bash
cp .env.example .env
# BOT_TOKEN را در .env تنظیم کنید

docker compose up --build
```

> دیتابیس PostgreSQL به صورت خودکار راه‌اندازی شده و migrations اجرا می‌شوند.

---

## ☁️ استقرار در Cloud

### Railway

1. پروژه را در GitHub push کنید.
2. در [Railway](https://railway.app) یک پروژه جدید بسازید.
3. یک سرویس PostgreSQL اضافه کنید.
4. متغیرهای محیطی را در Railway تنظیم کنید.
5. Deploy کنید – Railway از `Dockerfile` استفاده می‌کند.

### Render

1. یک Web Service از GitHub بسازید.
2. Build Command: `pip install -r requirements.txt`
3. Start Command: `alembic upgrade head && python main.py`
4. متغیرهای محیطی را در Render اضافه کنید.
5. یک PostgreSQL instance در Render بسازید و URL را کپی کنید.

### Google Cloud Run

```bash
# Build & push image
gcloud builds submit --tag gcr.io/YOUR_PROJECT/university-bot

# Deploy
gcloud run deploy university-bot \
  --image gcr.io/YOUR_PROJECT/university-bot \
  --platform managed \
  --region europe-west1 \
  --set-env-vars BOT_TOKEN=xxx,DATABASE_URL=yyy
```

---

## 🔧 متغیرهای محیطی

| متغیر | توضیح | پیش‌فرض |
|---|---|---|
| `BOT_TOKEN` | توکن ربات از @BotFather | الزامی |
| `DATABASE_URL` | آدرس async PostgreSQL | الزامی |
| `DATABASE_SYNC_URL` | آدرس sync PostgreSQL (برای Alembic) | الزامی |
| `DEBUG` | نمایش SQL queries | `false` |
| `LOG_LEVEL` | سطح لاگ | `INFO` |
| `TIMEZONE` | منطقه زمانی پیش‌فرض | `Asia/Tehran` |
| `ADMIN_IDS` | آیدی ادمین‌ها (با کاما) | اختیاری |

---

## 🗄 طراحی دیتابیس

```
users
  └─── courses ──┬── schedules
                 ├── homework
                 └── exams
  └─── settings
  └─── reminder_logs
```

هر کاربر Telegram داده‌های کاملاً مجزا دارد.
Cascade delete فعال است – حذف کاربر = حذف همه داده‌ها.

---

## 📐 معماری

```
Handler (Aiogram Router)
    │
    ▼
Service Layer (Business Logic)
    │
    ▼
Repository (SQLAlchemy Queries)
    │
    ▼
PostgreSQL
```

- **Handlers**: فقط پردازش ورودی کاربر و نمایش خروجی
- **Services**: اعتبارسنجی، منطق تجاری، فرمت‌بندی
- **Repositories**: کوئری‌های دیتابیس با pattern پاک
- **Middlewares**: خطا + session دیتابیس به صورت خودکار

---

## 📅 تقویم شمسی

- تمام تاریخ‌ها با `jdatetime` به جلالی نمایش داده می‌شوند
- انتخاب تاریخ با Inline Keyboard (سال → ماه → روز)
- ذخیره داخلی به صورت Gregorian در دیتابیس

---

## 🔔 یادآورها

| رویداد | زمان یادآوری |
|---|---|
| تکلیف | ۲۴h، ۱۲h، ۳h قبل از تحویل |
| امتحان | ۷d، ۳d، ۱d، ۳h قبل از امتحان |

یادآورها توسط APScheduler هر ساعت بررسی می‌شوند.
از `reminder_logs` برای جلوگیری از ارسال تکراری استفاده می‌شود.

---

## 🛠 توسعه

```bash
# اجرای migration جدید
alembic revision --autogenerate -m "description"
alembic upgrade head

# نمایش وضعیت migration
alembic current
alembic history
```

---

## 📄 لایسنس

MIT License

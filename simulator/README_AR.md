# SALAYTA FF CONTROL — Offline Server Simulator

إضافة مستقلة داخل مشروع SALAYTA. تعيد تنفيذ مفاهيم إدارة اللاعبين والغرف والفرق وسجل الأحداث بصورة محلية، ولا تنسخ بروتوكول Free Fire التشغيلي.

## التشغيل
يتطلب Python 3.10+.

```bash
cd simulator
python -m venv .venv
# iOS/Android terminal أو Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

افتح http://127.0.0.1:5050

## الوظائف
- إنشاء وحذف لاعبين تجريبيين.
- إنشاء غرف وتحديد السعة وضم لاعب أو إخراجه.
- إنشاء وحذف فرق تجريبية.
- سجل أحداث محلي وقاعدة SQLite.
- واجهة عربية RTL من خادم Flask نفسه.

## حدود التشغيل
- لا اتصال بـ Garena أو Free Fire.
- لا تسجيل دخول لحسابات اللعبة أو إنشاء حسابات Guest.
- لا إرسال حزم اللعبة أو تنفيذ أوامر داخل مباريات حقيقية.
- لا مفاتيح أو Tokens أو قواعد بيانات مأخوذة من الأرشيف.
- الخدمة تستمع على localhost افتراضياً. لا تعرضها للإنترنت كما هي؛ أضف مصادقة وحماية مناسبة قبل أي نشر شبكي.

## API
- GET /api/health
- GET /api/state
- POST /api/players {nickname, level}
- DELETE /api/players/<id>
- POST /api/rooms {name, capacity}
- POST /api/rooms/<id>/join {player_id}
- POST /api/rooms/<id>/leave {player_id}
- DELETE /api/rooms/<id>
- POST /api/clans {name, tag}
- DELETE /api/clans/<id>
- POST /api/demo/reset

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

## ربط لوحة الموقع بالخادم

1. انشر مجلد `simulator` على خادم Python خاص، وليس على GitHub Pages.
2. عيّن متغير `SALAYTA_ALLOWED_ORIGINS` إلى أصل موقعك فقط، مثال: `https://h7gjl.github.io` (من دون مسار).
3. عيّن `SALAYTA_ADMIN_TOKEN` إلى رمز عشوائي طويل وسري، ولا تضعه داخل ملفات GitHub.
4. شغّل الخادم ثم افتح `server.html` من موقع SALAYTA، وأدخل عنوان الخدمة والرمز في خانة الاتصال.
5. أبقِ الخادم خلف HTTPS، ولا تشارك رمز الإدارة.

على استضافة بعيدة، الطلبات الإدارية تتطلب رمز `X-SALAYTA-TOKEN` ومصدراً مسموحاً. محلياً على `127.0.0.1` لا يلزم الرمز.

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
- الخدمة تستمع على localhost افتراضياً. عند النشر البعيد، استخدم HTTPS ورمز إدارة قوي وقائمة Origins محددة.
- ملف `render.yaml` يجهّز Blueprint للنشر على Render؛ لم يتم إنشاء الخدمة أو تشغيلها تلقائياً.
- إعداد Render الحالي يستخدم `/tmp` لقاعدة SQLite، وهي مساحة مؤقتة قد تُفقد بياناتها عند إعادة التشغيل أو إعادة النشر. لا تعتمد عليه كقاعدة بيانات دائمة.

## النشر على Render

من لوحة Render اختر New → Blueprint واربط مستودع SALAYTA. راجع متغيرات البيئة قبل الإنشاء، ثم انسخ عنوان الخدمة ورمز `SALAYTA_ADMIN_TOKEN` من إعدادات الخدمة إلى صفحة `server.html`. لم يتم النشر بعد، ويحتاج إنشاء الخدمة موافقتك وحساب الاستضافة.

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

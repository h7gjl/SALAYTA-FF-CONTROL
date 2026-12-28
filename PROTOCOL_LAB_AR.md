# SALAYTA Protocol Lab

أدوات عملية محلية لفحص بيانات البروتوكولات دون الاتصال بخوادم اللعبة أو إرسال حزم إليها.

## الوظائف
- AES-GCM: تشفير وفك تشفير موثّق باستخدام مفتاح يقدمه المستخدم.
- Protobuf wire decoder: قراءة الحقول ذات أنواع wire 0 و1 و2 و5 من Hex.
- JWT inspector: قراءة Header وPayload محلياً. **لا يتحقق من التوقيع ولا يثبت صحة الرمز**.

## التشغيل
```bash
pip install -r requirements.txt
python protocol_lab.py --help
python protocol_lab.py protobuf 089601
python protocol_lab.py jwt 'HEADER.PAYLOAD.SIGNATURE'
python protocol_lab.py aes-encrypt 'hello' --key-hex 00000000000000000000000000000000
python -m unittest discover -s tests -v
```

لـ AES decrypt مرّر القيم التي أعادها aes-encrypt:
```bash
python protocol_lab.py aes-decrypt --key-hex KEY --nonce-hex NONCE --tag-hex TAG --ciphertext-hex CIPHERTEXT
```

## حدود التكامل
هذه أدوات تحليل وتشفير عامة وليست نسخة من بروتوكول Garena. لا تحتوي مفاتيح اللعبة أو توقيعاتها أو endpoints خاصة، ولا تنفذ تسجيل حسابات أو دخول جلسات أو تعديل مباريات أو إرسال packets إلى لاعبين. لا تضع أسراراً أو بيانات حسابات حقيقية في المستودع.

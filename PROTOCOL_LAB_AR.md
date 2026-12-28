# SALAYTA Protocol Lab

أدوات عملية محلية لفحص بيانات يزوّدها المستخدم، دون اتصال بخوادم اللعبة أو إرسال حزم إليها.

## الوظائف
- Protobuf wire decoder: قراءة حقول wire types 0 و1 و2 و5 من Hex دون الحاجة إلى ملف .proto.
- JWT inspector: قراءة Header وPayload؛ لا يتحقق من التوقيع أو صلاحية الرمز.
- AES-GCM: تشفير وفك تشفير موثّق بمفتاح يقدمه المستخدم.

## التشغيل
```bash
pip install -r requirements.txt
python protocol_lab.py
python -m unittest discover -s tests -v
```

استخدام AES من Python:
```python
from crypto_lab import aes_gcm_encrypt, aes_gcm_decrypt
key = "00000000000000000000000000000000"  # مثال فقط
sealed = aes_gcm_encrypt("hello", key)
plain = aes_gcm_decrypt(sealed["ciphertext_hex"], key, sealed["nonce_hex"], sealed["tag_hex"])
print(plain)
```

## حدود التكامل
هذه أدوات تحليل وتشفير عامة وليست نسخة من بروتوكول Garena. لا تتضمن مفاتيح اللعبة أو endpoints خاصة، ولا تنفذ إنشاء حسابات أو دخول جلسات أو تعديل مباريات أو إرسال packets إلى لاعبين. لا ترفع أسراراً أو قواعد بيانات حسابات إلى المستودع.

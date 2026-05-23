# ⚖️ نظام الميزان — Eng. Ahmed Adma
## نشر السيستم على الإنترنت (GitHub + Render)

---

## 🗂️ هيكل المشروع

```
ميزان-web/
├── backend/          ← سيرفر Python (Render)
│   ├── app.py
│   ├── requirements.txt
│   ├── render.yaml
│   ├── start.sh
│   └── cloud_sync.py  ← تضيفه في مشروعك المحلي
└── frontend/         ← موقع GitHub Pages
    └── index.html
```

---

## 🚀 خطوات النشر (15 دقيقة)

### الخطوة 1 — GitHub
1. اعمل repo جديد على GitHub اسمه `mizan-web`
2. ارفع الملفات:
   - مجلد `backend/` كامل
   - مجلد `frontend/` كامل
3. في Settings → Pages → Source: اختار `/frontend` من main branch

### الخطوة 2 — Render (الـ API)
1. روح [render.com](https://render.com) واعمل حساب مجاني
2. New → Web Service → ربط الـ GitHub repo
3. اختار الفولدر `backend/` كـ Root Directory
4. الإعدادات:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `bash start.sh`
5. في Environment Variables أضف:
   - `API_KEY` = أي كلمة سر تختارها
   - `DB_PATH` = `/opt/render/project/data/mizan.db`
6. في Disks أضف disk اسمه `mizan-data` على المسار `/opt/render/project/data`
7. Deploy!

### الخطوة 3 — ربط الـ Frontend بالـ Backend
1. بعد ما Render يديك رابط (مثال: `https://mizan-api.onrender.com`)
2. افتح موقع GitHub Pages
3. حط الرابط في خانة "إعداد الاتصال" واضغط حفظ
4. البيانات هتظهر تلقائياً ✅

### الخطوة 4 — ربط البرنامج المحلي (اختياري)
1. انسخ `cloud_sync.py` جنب ملفات البرنامج
2. غيّر `CLOUD_URL` لرابط Render بتاعك
3. في `main.py` بعد `save_ticket(...)` أضف:
   ```python
   from cloud_sync import push_ticket
   # بعد save_ticket:
   push_ticket(data)
   ```
4. لأول مرة لرفع كل البيانات الموجودة:
   ```python
   from cloud_sync import sync_all
   sync_all(DB_PATH)
   ```

---

## 🔗 الروابط النهائية

| الرابط | الوصف |
|--------|-------|
| `https://USERNAME.github.io/mizan-web` | الموقع (Dashboard) |
| `https://mizan-api.onrender.com` | الـ API |
| `https://mizan-api.onrender.com/api/tickets` | بيانات JSON |
| `https://mizan-api.onrender.com/api/stats` | إحصائيات JSON |
| `https://mizan-api.onrender.com/api/download` | تحميل Excel |

---

## ⚠️ ملاحظات مهمة

- **Render Free Plan:** السيرفر بيتفضى بعد 15 دقيقة من عدم الاستخدام، أول request بياخد 30-60 ثانية للاستيقاظ — طبيعي.
- **GitHub Pages:** مجاني 100% وسريع.
- **البيانات:** محفوظة على Render Disk — مش بتتمسح.
- **الأمان:** API Key بيحمي الكتابة، القراءة مفتوحة.

---

## 🛠️ تغيير API Key
1. غيّر في Render: Environment Variables → `API_KEY`
2. غيّر في `cloud_sync.py`: `API_KEY = "الكلمة الجديدة"`

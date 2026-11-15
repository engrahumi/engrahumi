# نظام أعطال المختبرات 🛠

نظام أونلاين لرفع ومتابعة أعطال الحاسبات والأجهزة بالمختبرات.

## شنو يسوي النظام
- **كل أستاذ إله حساب**، ويرتبط بمختبر أو أكثر بصفة «مسؤول المختبر» أو «تدريسي».
- الأستاذ **يرفع تكت** للعطل: يختار المختبر والجهاز والأهمية (حرج / عالي / متوسط / منخفض)، ويقدر يرفق صورة.
- التكتات **تترتب تلقائياً**: الحرج أولاً، وبعدين الأقدم.
- **مسؤول المختبر والفني** يغيرون الحالة (جديد ← قيد العمل ← بانتظار قطعة غيار ← تم الحل ← مغلق)، ويسندون التكت لفني، و**يغلقونه** بعد ما يكتبون شنو تصلّح.
- التدريسي يشوف تكتات مختبراته بس، وما يكدر يغلقها.
- **سجل كامل** لكل تكت: منو غيّر شنو ومتى، مع التعليقات.
- **لوحة رئيسية**: عدد التكتات المفتوحة حسب الأهمية، ومعدل وقت الحل، وأكثر الأجهزة أعطالاً.
- **رموز QR** لكل جهاز تطبعها وتلصقها عليه، وأي أستاذ يمسحها بالموبايل تنفتح صفحة رفع تكت لنفس الجهاز.
- **إشعارات** بالإيميل أو تلغرام (اختيارية) عند فتح تكت جديد، ولصاحب التكت عند حله أو غلقه.

## الأدوار

| الدور | وين يتحدد | الصلاحيات |
|---|---|---|
| مدير النظام | دور المستخدم | يدخل **لوحة الإدارة**، ويضيف المختبرات والأساتذة والأجهزة، ويشوف ويعالج كل التكتات |
| فني صيانة | دور المستخدم | يشوف ويعالج ويغلق كل التكتات بكل المختبرات |
| مسؤول المختبر | صفته بالمختبر | يرفع تكتات، ويعالج ويغلق تكتات مختبره، ويطبع رموز QR لأجهزته |
| تدريسي | صفته بالمختبر | يرفع تكتات لمختبراته، ويتابعها ويعلق عليها |

---

## الاستضافة المجانية على PythonAnywhere (خطوة بخطوة)

PythonAnywhere يعطي استضافة مجانية لمواقع Django: الموقع يشتغل طول الوقت (ما ينام)، والبيانات تبقى محفوظة. الرابط يكون بالشكل `yourname.pythonanywhere.com`.

> ⚠️ بالخطة المجانية لازم تدخل للموقع **مرة كل 3 أشهر** وتضغط زر **Run until 3 months from today** بتبويب Web، وإلا يتوقف الموقع (البيانات ما تنمسح). يوصلك إيميل تذكير قبلها.

### 1) إنشاء الحساب
1. ادخل على <https://www.pythonanywhere.com> واضغط **Pricing & signup**، وبعدين **Create a Beginner account** (مجاني).
2. اسم المستخدم اللي تختاره يصير رابط موقعك، مثلاً `labs-uni` ← `labs-uni.pythonanywhere.com`.

### 2) تنزيل الكود
من تبويب **Consoles** افتح **Bash** واكتب:
```bash
git clone https://github.com/engrahumi/engrahumi.git
cd engrahumi/lab-tickets
```
> إذا المستودع **خاص (Private)**، راح يطلب منك اسم مستخدم وكلمة سر: اكتب اسم حسابك بـ GitHub، وبمكان كلمة السر حط **Personal Access Token** (تسويه من GitHub ← Settings ← Developer settings ← Personal access tokens).

### 3) تنصيب المتطلبات
```bash
mkvirtualenv labs --python=python3.11
pip install -r requirements.txt
```
(إذا سكّرت الكونسول ورجعت، اكتب `workon labs` حتى تفعّل البيئة.)

### 4) ملف الإعدادات `.env`
```bash
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(50))"
nano .env
```
- الصق الناتج الطويل مكان قيمة `SECRET_KEY`.
- بدّل `yourname` باسم حسابك بـ `ALLOWED_HOSTS` و `SITE_URL`.
- خلي `DEBUG=False`.
- احفظ بـ `Ctrl+O` ثم `Enter`، واطلع بـ `Ctrl+X`.

### 5) قاعدة البيانات وحساب المدير
```bash
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser
```
آخر أمر يطلب اسم مستخدم وإيميل وكلمة سر لحساب **مدير النظام**.

### 6) تشغيل الموقع
1. روح لتبويب **Web** واضغط **Add a new web app** ← **Next** ← اختر **Manual configuration** (مو Django!) ← **Python 3.11**.
2. بقسم **Virtualenv** اكتب: `/home/yourname/.virtualenvs/labs`
3. بقسم **Code** اضغط على رابط **WSGI configuration file**، امسح كل محتواه، والصق محتوى الملف [`deploy/pythonanywhere_wsgi.py`](deploy/pythonanywhere_wsgi.py) (بدّل `yourname`)، واحفظ.
4. بقسم **Static files** أضف:
   - URL: `/static/`
   - Directory: `/home/yourname/engrahumi/lab-tickets/staticfiles`
5. بقسم **Security** فعّل **Force HTTPS**.
6. اضغط الزر الأخضر **Reload** بأعلى الصفحة.

افتح `https://yourname.pythonanywhere.com` وسجّل دخول بحساب المدير. ✅

---

## أول استخدام: إضافة المختبرات والأساتذة

كل الإضافة تصير من **لوحة الإدارة** (من القائمة العلوية، أو الرابط `/admin/`):

1. **المستخدمون ← إضافة**: اسم المستخدم، الاسم، الإيميل، الدور (تدريسي / فني صيانة / مدير النظام)، وكلمة سر مؤقتة. سلّم كل أستاذ اسم المستخدم وكلمة السر، ويقدر يغيرها من قائمته بعد ما يسجل دخول.
2. **المختبرات ← إضافة**:
   - اسم المختبر والمكان.
   - بجدول **الأساتذة المرتبطون بالمختبر** اختر الأساتذة، وحدد صفة كل واحد (مسؤول المختبر / تدريسي).
   - الأجهزة: أضفها وحدة وحدة من جدول **الأجهزة**، أو افتح قسم **إضافة أجهزة بسرعة**، واكتب البادئة (مثلاً `PC`) والعدد (مثلاً `25`)، فتنضاف `PC-01` إلى `PC-25` مرة وحدة.
3. من الصفحة الرئيسية اضغط **QR** جنب المختبر، واطبع الرموز والصقها على الأجهزة.

---

## الإشعارات (اختياري)

### بالإيميل (Gmail)
1. فعّل التحقق بخطوتين بحساب Gmail، وبعدين سوّي **App Password** من <https://myaccount.google.com/apppasswords>.
2. بملف `.env` اكتب:
   ```
   EMAIL_HOST=smtp.gmail.com
   EMAIL_PORT=587
   EMAIL_HOST_USER=youraccount@gmail.com
   EMAIL_HOST_PASSWORD=كلمة-سر-التطبيق-المكونة-من-16-حرف
   ```
3. اضغط **Reload** بتبويب Web.

الإيميلات توصل لمسؤولي المختبر والفنيين عند فتح تكت جديد، ولصاحب التكت لما ينحل أو ينغلق. فلازم كل مستخدم إله إيميل بحسابه.

### بتلغرام (يوصل للكروب مباشرة)
1. بتلغرام احچي ويه `@BotFather`، واكتب `/newbot`، وخذ **التوكن**.
2. سوّي كروب للفنيين وضيف البوت بيه، وابعث أي رسالة بالكروب.
3. افتح `https://api.telegram.org/bot<التوكن>/getUpdates` بالمتصفح، ودور على `"chat":{"id":-100...`. هذا هو رقم الكروب.
4. بملف `.env`:
   ```
   TELEGRAM_BOT_TOKEN=التوكن
   TELEGRAM_CHAT_ID=-100xxxxxxxxxx
   ```
5. **Reload**.

---

## تحديث الموقع بعد أي تعديل بالكود
```bash
cd ~/engrahumi && git pull
cd lab-tickets && workon labs
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
```
وبعدين **Reload** من تبويب Web.

## نسخة احتياطية
كل البيانات موجودة بملف `db.sqlite3`، والصور بمجلد `media/`. من تبويب **Files** نزّلها بين فترة وفترة.

---

## التشغيل على حاسبتك (للتجربة)
```bash
cd lab-tickets
python -m venv venv
source venv/bin/activate        # بالويندوز: venv\Scripts\activate
pip install -r requirements.txt
echo DEBUG=True > .env
python manage.py migrate
python manage.py seed_demo --password Demo12345   # بيانات تجريبية
python manage.py runserver
```
افتح <http://127.0.0.1:8000>. المستخدمين التجريبيين: `admin` و`tech` و`ahmed` (مسؤول مختبر 1) و`omar` (مسؤول مختبر الشبكات) و`sara` (تدريسية)، وكلمة السر لكلهم `Demo12345`.

تشغيل الاختبارات: `python manage.py test core`

## التقنيات
Django 5.2، وSQLite (أو PostgreSQL عن طريق `DATABASE_URL`)، وBootstrap 5 RTL، وWhiteNoise.

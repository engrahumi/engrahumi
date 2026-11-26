/**
 * استمارة مباشرة الطلاب - Google Apps Script
 * يُنشئ نموذج Google Form تلقائياً في حسابك.
 * طريقة الاستخدام: افتح https://script.google.com ثم مشروع جديد،
 * الصق هذا الكود، واختر الدالة createStudentForm واضغط تشغيل (Run).
 */
function createStudentForm() {
  var form = FormApp.create('استمارة مباشرة الطلاب');
  form.setDescription('يرجى ملء جميع الحقول بدقة. الحقول المعلّمة بنجمة (*) إلزامية.');
  form.setCollectEmail(false);
  form.setProgressBar(false);

  // 1) اسم الطالب الرباعي
  form.addTextItem()
    .setTitle('اسم الطالب الرباعي')
    .setHelpText('اكتب الاسم الرباعي كما في الهوية')
    .setRequired(true)
    .setValidation(
      FormApp.createTextValidation()
        .requireTextMatchesPattern('^\\S+(\\s+\\S+){3,}$')
        .setHelpText('يجب كتابة الاسم الرباعي (أربعة أسماء على الأقل)')
        .build()
    );

  // 2) المرحلة
  form.addMultipleChoiceItem()
    .setTitle('المرحلة')
    .setChoiceValues(['الأولى', 'الثانية', 'الثالثة', 'الرابعة'])
    .setRequired(true);

  // 3) الدراسة
  form.addMultipleChoiceItem()
    .setTitle('الدراسة')
    .setChoiceValues(['صباحي', 'مسائي', 'مسائي وأريد استضافة للصباحي'])
    .setRequired(true);

  // 4) رقم الطالب (أرقام فقط)
  form.addTextItem()
    .setTitle('رقم الطالب')
    .setRequired(true)
    .setValidation(
      FormApp.createTextValidation()
        .requireTextMatchesPattern('^[0-9٠-٩]+$')
        .setHelpText('يرجى إدخال أرقام فقط')
        .build()
    );

  // 5) الصورة الشخصية: Google لا تسمح بإنشاء سؤال "تحميل ملف" برمجياً،
  //    لذلك نضع عنواناً توضيحياً ويُضاف السؤال يدوياً (خطوة واحدة - راجع README).
  form.addSectionHeaderItem()
    .setTitle('صورة شخصية رسمية خاصة بالهوية')
    .setHelpText('صورة حديثة بخلفية بيضاء/فاتحة، واضحة الوجه، بصيغة JPG أو PNG.');

  // ربط الردود بجدول Google Sheets
  var sheet = SpreadsheetApp.create('ردود استمارة مباشرة الطلاب');
  form.setDestination(FormApp.DestinationType.SPREADSHEET, sheet.getId());

  Logger.log('رابط تعديل الاستمارة: ' + form.getEditUrl());
  Logger.log('رابط إرسال الاستمارة للطلاب: ' + form.getPublishedUrl());
  Logger.log('جدول الردود: ' + sheet.getUrl());
}

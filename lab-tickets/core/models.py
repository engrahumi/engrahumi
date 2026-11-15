from django.conf import settings
from django.contrib.auth.models import AbstractUser, UserManager
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class AppUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra):
        extra["role"] = User.Role.ADMIN
        return super().create_superuser(username, email, password, **extra)


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "مدير النظام"
        TECH = "tech", "فني صيانة"
        STAFF = "staff", "تدريسي"

    role = models.CharField("الدور", max_length=10, choices=Role.choices, default=Role.STAFF)
    phone = models.CharField("رقم الهاتف", max_length=30, blank=True)

    objects = AppUserManager()

    class Meta:
        verbose_name = "مستخدم"
        verbose_name_plural = "المستخدمون"

    def save(self, *args, **kwargs):
        # The role is the single source of truth for admin-panel access.
        is_admin = self.role == self.Role.ADMIN
        self.is_staff = is_admin
        self.is_superuser = is_admin
        super().save(*args, **kwargs)

    def __str__(self):
        return self.get_full_name() or self.username

    @property
    def is_manager(self):
        """System admins and technicians can see and handle every ticket."""
        return self.role in (self.Role.ADMIN, self.Role.TECH)


class Lab(models.Model):
    name = models.CharField("اسم المختبر", max_length=120, unique=True)
    location = models.CharField("المكان (البناية / الطابق)", max_length=200, blank=True)
    description = models.TextField("الوصف", blank=True)
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL, through="LabMembership", related_name="labs", verbose_name="الأساتذة"
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "مختبر"
        verbose_name_plural = "المختبرات"

    def __str__(self):
        return self.name


class LabMembership(models.Model):
    class Role(models.TextChoices):
        SUPERVISOR = "supervisor", "مسؤول المختبر"
        TEACHER = "teacher", "تدريسي"

    lab = models.ForeignKey(Lab, on_delete=models.CASCADE, related_name="memberships", verbose_name="المختبر")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="memberships", verbose_name="الأستاذ"
    )
    role = models.CharField("الصفة", max_length=12, choices=Role.choices, default=Role.TEACHER)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["lab", "user"], name="unique_lab_member")]
        verbose_name = "ربط أستاذ بمختبر"
        verbose_name_plural = "ربط الأساتذة بالمختبرات"

    def __str__(self):
        return f"{self.user} — {self.lab} ({self.get_role_display()})"


class Device(models.Model):
    class Kind(models.TextChoices):
        PC = "pc", "حاسبة"
        LAPTOP = "laptop", "لابتوب"
        PRINTER = "printer", "طابعة"
        PROJECTOR = "projector", "داتا شو"
        NETWORK = "network", "شبكة / راوتر"
        AC = "ac", "تبريد"
        OTHER = "other", "أخرى"

    lab = models.ForeignKey(Lab, on_delete=models.CASCADE, related_name="devices", verbose_name="المختبر")
    code = models.CharField("رقم/اسم الجهاز", max_length=60, help_text="مثال: PC-01")
    kind = models.CharField("النوع", max_length=12, choices=Kind.choices, default=Kind.PC)
    serial = models.CharField("الرقم التسلسلي", max_length=100, blank=True)
    notes = models.CharField("ملاحظات", max_length=255, blank=True)
    is_active = models.BooleanField("في الخدمة", default=True)

    class Meta:
        ordering = ["lab__name", "code"]
        constraints = [models.UniqueConstraint(fields=["lab", "code"], name="unique_device_code_per_lab")]
        verbose_name = "جهاز"
        verbose_name_plural = "الأجهزة"

    def __str__(self):
        return f"{self.code} ({self.get_kind_display()})"


class Ticket(models.Model):
    class Priority(models.IntegerChoices):
        CRITICAL = 1, "حرج"
        HIGH = 2, "عالي"
        MEDIUM = 3, "متوسط"
        LOW = 4, "منخفض"

    class Status(models.TextChoices):
        NEW = "new", "جديد"
        IN_PROGRESS = "in_progress", "قيد العمل"
        WAITING_PARTS = "waiting_parts", "بانتظار قطعة غيار"
        RESOLVED = "resolved", "تم الحل"
        CLOSED = "closed", "مغلق"

    OPEN_STATUSES = (Status.NEW, Status.IN_PROGRESS, Status.WAITING_PARTS, Status.RESOLVED)

    lab = models.ForeignKey(Lab, on_delete=models.PROTECT, related_name="tickets", verbose_name="المختبر")
    device = models.ForeignKey(
        Device, on_delete=models.SET_NULL, null=True, blank=True, related_name="tickets", verbose_name="الجهاز"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="tickets_created", verbose_name="رافع التكت"
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tickets_assigned",
        verbose_name="المسؤول عن الإصلاح",
    )
    title = models.CharField("عنوان المشكلة", max_length=200)
    description = models.TextField("وصف المشكلة")
    priority = models.PositiveSmallIntegerField("الأهمية", choices=Priority.choices, default=Priority.MEDIUM)
    status = models.CharField("الحالة", max_length=15, choices=Status.choices, default=Status.NEW)
    image = models.ImageField("صورة", upload_to="tickets/%Y/%m/", blank=True)
    resolution = models.TextField("شنو تم تصليحه", blank=True)
    created_at = models.DateTimeField("تاريخ الإنشاء", default=timezone.now)
    updated_at = models.DateTimeField("آخر تحديث", auto_now=True)
    closed_at = models.DateTimeField("تاريخ الإغلاق", null=True, blank=True)

    class Meta:
        ordering = ["priority", "created_at"]
        indexes = [models.Index(fields=["status", "priority"])]
        verbose_name = "تكت"
        verbose_name_plural = "التكتات"

    def __str__(self):
        return f"#{self.pk} {self.title}"

    def clean(self):
        if self.device_id and self.lab_id and self.device.lab_id != self.lab_id:
            raise ValidationError({"device": "هذا الجهاز ليس من نفس المختبر."})

    @property
    def is_open(self):
        return self.status != self.Status.CLOSED

    def set_status(self, new_status):
        self.status = new_status
        if new_status == self.Status.CLOSED:
            self.closed_at = self.closed_at or timezone.now()
        else:
            self.closed_at = None


class TicketActivity(models.Model):
    class Kind(models.TextChoices):
        CREATED = "created", "إنشاء"
        COMMENT = "comment", "تعليق"
        STATUS = "status", "تغيير حالة"
        ASSIGN = "assign", "إسناد"
        PRIORITY = "priority", "تغيير أهمية"

    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="activities")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    text = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["created_at", "id"]
        verbose_name = "نشاط"
        verbose_name_plural = "سجل النشاطات"

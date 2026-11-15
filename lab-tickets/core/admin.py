from django import forms
from django.contrib import admin, messages
from django.contrib.auth.models import Group
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Device, Lab, LabMembership, Ticket, TicketActivity, User


class MembershipInlineForLab(admin.TabularInline):
    model = LabMembership
    extra = 1
    autocomplete_fields = ["user"]
    verbose_name = "أستاذ مرتبط"
    verbose_name_plural = "الأساتذة المرتبطون بالمختبر"


class MembershipInlineForUser(admin.TabularInline):
    model = LabMembership
    extra = 1
    autocomplete_fields = ["lab"]
    verbose_name = "مختبر"
    verbose_name_plural = "المختبرات المرتبط بيها"


class DeviceInline(admin.TabularInline):
    model = Device
    extra = 1
    fields = ["code", "kind", "serial", "notes", "is_active"]


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ["username", "full_name", "role", "email", "phone", "lab_list", "is_active"]
    list_filter = ["role", "is_active"]
    search_fields = ["username", "first_name", "last_name", "email", "phone"]
    inlines = [MembershipInlineForUser]
    fieldsets = (
        (None, {"fields": ("username", "password")}),
        ("المعلومات الشخصية", {"fields": ("first_name", "last_name", "email", "phone")}),
        ("الصلاحية", {"fields": ("role", "is_active"),
                      "description": "«مدير النظام» يدخل لوحة الإدارة. «فني صيانة» يشوف ويعالج كل التكتات. "
                                     "«تدريسي» يشوف تكتات مختبراته فقط."}),
        ("تواريخ", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",),
                "fields": ("username", "first_name", "last_name", "email", "phone", "role",
                           "password1", "password2")}),
    )
    readonly_fields = ["last_login", "date_joined"]

    @admin.display(description="الاسم")
    def full_name(self, obj):
        return obj.get_full_name()

    @admin.display(description="المختبرات")
    def lab_list(self, obj):
        return "، ".join(m.lab.name for m in obj.memberships.select_related("lab"))


admin.site.unregister(Group)


class LabAdminForm(forms.ModelForm):
    bulk_prefix = forms.CharField(
        label="إضافة أجهزة دفعة واحدة — البادئة", required=False, initial="PC",
        help_text="مثال: PC ← ينشئ PC-01، PC-02 ...")
    bulk_count = forms.IntegerField(
        label="عدد الأجهزة المراد إضافتها", required=False, min_value=1, max_value=200,
        help_text="اتركه فارغ إذا ما تريد تضيف أجهزة بهذي الطريقة.")
    bulk_kind = forms.ChoiceField(label="نوع الأجهزة", choices=Device.Kind.choices, initial=Device.Kind.PC)

    class Meta:
        model = Lab
        fields = "__all__"


@admin.register(Lab)
class LabAdmin(admin.ModelAdmin):
    form = LabAdminForm
    list_display = ["name", "location", "member_count", "device_count"]
    search_fields = ["name", "location"]
    inlines = [MembershipInlineForLab, DeviceInline]
    fieldsets = (
        (None, {"fields": ("name", "location", "description")}),
        ("إضافة أجهزة بسرعة", {"fields": ("bulk_prefix", "bulk_count", "bulk_kind"), "classes": ("collapse",)}),
    )

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        count, prefix = form.cleaned_data.get("bulk_count"), (form.cleaned_data.get("bulk_prefix") or "").strip()
        if not count or not prefix:
            return
        lab = form.instance
        existing = set(lab.devices.values_list("code", flat=True))
        created, n = 0, 1
        while created < count:
            code = f"{prefix}-{n:02d}"
            if code not in existing:
                Device.objects.create(lab=lab, code=code, kind=form.cleaned_data["bulk_kind"])
                created += 1
            n += 1
        messages.success(request, f"تمت إضافة {created} جهاز إلى {lab}.")

    @admin.display(description="عدد الأساتذة")
    def member_count(self, obj):
        return obj.memberships.count()

    @admin.display(description="عدد الأجهزة")
    def device_count(self, obj):
        return obj.devices.count()


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ["code", "kind", "lab", "serial", "is_active"]
    list_filter = ["lab", "kind", "is_active"]
    search_fields = ["code", "serial"]


@admin.register(LabMembership)
class LabMembershipAdmin(admin.ModelAdmin):
    list_display = ["user", "lab", "role"]
    list_filter = ["lab", "role"]
    autocomplete_fields = ["user", "lab"]


class ActivityInline(admin.TabularInline):
    model = TicketActivity
    extra = 0
    readonly_fields = ["user", "kind", "text", "created_at"]
    can_delete = False


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ["id", "title", "lab", "device", "priority", "status", "created_by", "assigned_to", "created_at"]
    list_filter = ["status", "priority", "lab"]
    search_fields = ["title", "description"]
    date_hierarchy = "created_at"
    inlines = [ActivityInline]
    raw_id_fields = ["device"]

from django import forms
from django.conf import settings

from .models import Device, Ticket, User
from .permissions import labs_for


class TicketCreateForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["lab", "device", "priority", "title", "description", "image"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "مثال: الحاسبة ما تشتغل"}),
            "description": forms.Textarea(attrs={"rows": 4, "placeholder": "اكتب تفاصيل المشكلة..."}),
            "image": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        labs = labs_for(user)
        self.fields["lab"].queryset = labs
        self.fields["lab"].empty_label = "— اختر المختبر —"
        self.fields["device"].queryset = Device.objects.filter(lab__in=labs, is_active=True).select_related("lab")
        self.fields["device"].empty_label = "— عام / بدون جهاز محدد —"
        self.fields["device"].required = False
        self.fields["priority"].help_text = (
            "حرج: المختبر متوقف أو أكو محاضرة/امتحان — عالي: عدة أجهزة — "
            "متوسط: جهاز واحد — منخفض: مشكلة بسيطة"
        )
        for name, field in self.fields.items():
            css = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs.setdefault("class", css)

    def clean_image(self):
        image = self.cleaned_data.get("image")
        if image and image.size > settings.MAX_IMAGE_BYTES:
            raise forms.ValidationError("حجم الصورة أكبر من 5 ميكا.")
        return image

    def clean(self):
        data = super().clean()
        lab, device = data.get("lab"), data.get("device")
        if lab and device and device.lab_id != lab.pk:
            self.add_error("device", "هذا الجهاز ليس من المختبر المختار.")
        return data


class TicketManageForm(forms.Form):
    status = forms.ChoiceField(label="الحالة", choices=Ticket.Status.choices)
    priority = forms.TypedChoiceField(label="الأهمية", choices=Ticket.Priority.choices, coerce=int)
    assigned_to = forms.ModelChoiceField(
        label="المسؤول عن الإصلاح", queryset=User.objects.none(), required=False, empty_label="— غير مسند —"
    )
    resolution = forms.CharField(
        label="شنو تم تصليحه", required=False, widget=forms.Textarea(attrs={"rows": 2})
    )

    def __init__(self, *args, ticket, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["assigned_to"].queryset = User.objects.filter(
            is_active=True, role__in=[User.Role.TECH, User.Role.ADMIN]
        ) | User.objects.filter(
            is_active=True, memberships__lab=ticket.lab, memberships__role="supervisor"
        )
        self.fields["assigned_to"].queryset = self.fields["assigned_to"].queryset.distinct().order_by("first_name")
        for field in self.fields.values():
            css = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs.setdefault("class", css)

    def clean(self):
        data = super().clean()
        if data.get("status") == Ticket.Status.CLOSED and not data.get("resolution", "").strip():
            self.add_error("resolution", "اكتب شنو تم تصليحه قبل إغلاق التكت.")
        return data


class CommentForm(forms.Form):
    body = forms.CharField(
        label="تعليق",
        max_length=2000,
        widget=forms.Textarea(attrs={"rows": 2, "class": "form-control", "placeholder": "اكتب تعليق أو تحديث..."}),
    )

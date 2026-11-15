import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Device, Lab, LabMembership, Ticket, User

def png_bytes():
    from io import BytesIO
    from PIL import Image
    buf = BytesIO()
    Image.new("RGB", (4, 4), "red").save(buf, "PNG")
    return buf.getvalue()


PNG = png_bytes()

MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=MEDIA, STORAGES={
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
})
class TicketFlowTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        def mk(name, role=User.Role.STAFF):
            u = User(username=name, role=role, email=f"{name}@x.com")
            u.set_password("pass12345!")
            u.save()
            return u

        self.tech = mk("tech", User.Role.TECH)
        self.sup = mk("sup")
        self.teacher = mk("teacher")
        self.outsider = mk("outsider")
        self.lab = Lab.objects.create(name="Lab A")
        self.other_lab = Lab.objects.create(name="Lab B")
        LabMembership.objects.create(lab=self.lab, user=self.sup, role=LabMembership.Role.SUPERVISOR)
        LabMembership.objects.create(lab=self.lab, user=self.teacher)
        LabMembership.objects.create(lab=self.other_lab, user=self.outsider)
        self.dev = Device.objects.create(lab=self.lab, code="PC-01")
        self.other_dev = Device.objects.create(lab=self.other_lab, code="PC-99")

    def login(self, user):
        self.client.force_login(user)

    def create_ticket(self, **extra):
        data = {"lab": self.lab.pk, "device": self.dev.pk, "priority": 1, "title": "عطل", "description": "تفاصيل"}
        data.update(extra)
        return self.client.post(reverse("ticket_create"), data)

    def test_login_required(self):
        r = self.client.get(reverse("dashboard"))
        self.assertEqual(r.status_code, 302)
        self.assertIn(reverse("login"), r["Location"])

    def test_teacher_creates_ticket_and_supervisor_is_emailed(self):
        from django.core import mail
        self.login(self.teacher)
        r = self.create_ticket(image=SimpleUploadedFile("a.png", PNG, content_type="image/png"))
        t = Ticket.objects.get()
        self.assertRedirects(r, reverse("ticket_detail", args=[t.pk]))
        self.assertEqual(t.created_by, self.teacher)
        self.assertEqual(t.activities.count(), 1)
        recipients = {addr for m in mail.outbox for addr in m.to}
        self.assertIn("sup@x.com", recipients)
        self.assertIn("tech@x.com", recipients)
        self.assertNotIn("outsider@x.com", recipients)

    def test_cannot_create_ticket_for_other_lab(self):
        self.login(self.teacher)
        r = self.create_ticket(lab=self.other_lab.pk, device=self.other_dev.pk)
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Ticket.objects.exists())

    def test_device_must_match_lab(self):
        self.login(self.tech)
        r = self.create_ticket(device=self.other_dev.pk)
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Ticket.objects.exists())

    def test_visibility(self):
        t = Ticket.objects.create(lab=self.lab, created_by=self.teacher, title="x", description="y")
        self.login(self.outsider)
        self.assertEqual(self.client.get(reverse("ticket_detail", args=[t.pk])).status_code, 404)
        self.assertNotContains(self.client.get(reverse("ticket_list")), "#%d" % t.pk)
        self.login(self.tech)
        self.assertEqual(self.client.get(reverse("ticket_detail", args=[t.pk])).status_code, 200)

    def test_teacher_cannot_close(self):
        t = Ticket.objects.create(lab=self.lab, created_by=self.teacher, title="x", description="y")
        self.login(self.teacher)
        self.client.post(reverse("ticket_manage", args=[t.pk]),
                         {"status": "closed", "priority": 3, "resolution": "done"})
        t.refresh_from_db()
        self.assertEqual(t.status, "new")

    def test_supervisor_closes_with_resolution(self):
        t = Ticket.objects.create(lab=self.lab, created_by=self.teacher, title="x", description="y")
        self.login(self.sup)
        r = self.client.post(reverse("ticket_manage", args=[t.pk]), {"status": "closed", "priority": 3, "resolution": ""})
        self.assertEqual(r.status_code, 400)  # resolution is required to close
        self.client.post(reverse("ticket_manage", args=[t.pk]),
                         {"status": "closed", "priority": 3, "resolution": "بدلنا الباور", "assigned_to": self.tech.pk})
        t.refresh_from_db()
        self.assertEqual(t.status, "closed")
        self.assertIsNotNone(t.closed_at)
        self.assertEqual(t.assigned_to, self.tech)
        self.assertTrue(t.activities.filter(kind="status").exists())
        # reopening clears the close date
        self.client.post(reverse("ticket_manage", args=[t.pk]), {"status": "in_progress", "priority": 3, "resolution": "x"})
        t.refresh_from_db()
        self.assertIsNone(t.closed_at)

    def test_image_is_permission_checked(self):
        self.login(self.teacher)
        self.create_ticket(image=SimpleUploadedFile("a.png", PNG, content_type="image/png"))
        t = Ticket.objects.get()
        url = reverse("ticket_image", args=[t.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.login(self.outsider)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_pages_render(self):
        Ticket.objects.create(lab=self.lab, device=self.dev, created_by=self.teacher, title="x", description="y")
        self.login(self.tech)
        for name, args in (("dashboard", []), ("ticket_list", []), ("ticket_create", []), ("lab_qr", [self.lab.pk])):
            self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 200, name)
        self.assertEqual(self.client.get(reverse("ticket_list") + "?state=closed&priority=1&q=%231").status_code, 200)

    def test_qr_prefills_device(self):
        self.login(self.teacher)
        r = self.client.get(reverse("ticket_create") + f"?device={self.dev.pk}")
        self.assertEqual(r.context["form"].initial, {"lab": self.lab.pk, "device": self.dev.pk})

    def test_role_controls_admin_access(self):
        self.assertFalse(self.tech.is_staff)
        self.tech.role = User.Role.ADMIN
        self.tech.save()
        self.assertTrue(self.tech.is_staff and self.tech.is_superuser)
        su = User.objects.create_superuser("root", "r@x.com", "pass12345!")
        self.assertEqual(su.role, User.Role.ADMIN)

    def test_admin_bulk_add_devices(self):
        admin_user = User.objects.create_superuser("boss", "b@x.com", "pass12345!")
        self.client.force_login(admin_user)
        r = self.client.post(reverse("admin:core_lab_add"), {
            "name": "Lab C", "location": "", "description": "",
            "bulk_prefix": "PC", "bulk_count": "3", "bulk_kind": "pc",
            "memberships-TOTAL_FORMS": "0", "memberships-INITIAL_FORMS": "0",
            "devices-TOTAL_FORMS": "0", "devices-INITIAL_FORMS": "0",
        })
        self.assertEqual(r.status_code, 302)
        codes = list(Lab.objects.get(name="Lab C").devices.values_list("code", flat=True))
        self.assertEqual(codes, ["PC-01", "PC-02", "PC-03"])

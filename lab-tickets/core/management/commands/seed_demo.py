"""Fill an empty database with sample labs, users and tickets for trying the system locally."""
from django.core.management.base import BaseCommand, CommandError

from core.models import Device, Lab, LabMembership, Ticket, TicketActivity, User


class Command(BaseCommand):
    help = "Create demo labs, users, devices and tickets (for local testing only)."

    def add_arguments(self, parser):
        parser.add_argument("--password", required=True, help="Password for all demo users")

    def handle(self, *args, password, **opts):
        if Lab.objects.exists():
            raise CommandError("The database already has labs; demo data is only for an empty database.")

        def user(username, first, last, role=User.Role.STAFF):
            u = User(username=username, first_name=first, last_name=last, role=role, email=f"{username}@example.com")
            u.set_password(password)
            u.save()
            return u

        admin = user("admin", "مدير", "النظام", User.Role.ADMIN)
        tech = user("tech", "علي", "الفني", User.Role.TECH)
        ahmed = user("ahmed", "أحمد", "كاظم")
        sara = user("sara", "سارة", "محمد")
        omar = user("omar", "عمر", "حسن")

        lab1 = Lab.objects.create(name="مختبر الحاسبات 1", location="البناية A — الطابق الأول")
        lab2 = Lab.objects.create(name="مختبر الشبكات", location="البناية B — الطابق الثاني")
        LabMembership.objects.create(lab=lab1, user=ahmed, role=LabMembership.Role.SUPERVISOR)
        LabMembership.objects.create(lab=lab1, user=sara)
        LabMembership.objects.create(lab=lab2, user=omar, role=LabMembership.Role.SUPERVISOR)
        LabMembership.objects.create(lab=lab2, user=sara)

        for lab, prefix in ((lab1, "PC"), (lab2, "NET")):
            for i in range(1, 13):
                Device.objects.create(lab=lab, code=f"{prefix}-{i:02d}")
            Device.objects.create(lab=lab, code="PROJ-1", kind=Device.Kind.PROJECTOR)

        samples = [
            (lab1, "PC-03", sara, "الحاسبة ما تشتغل نهائياً", Ticket.Priority.MEDIUM),
            (lab1, "PROJ-1", ahmed, "الداتا شو عاطل وعندي محاضرة الساعة 10", Ticket.Priority.CRITICAL),
            (lab2, "NET-07", omar, "الشبكة مقطوعة عن نصف المختبر", Ticket.Priority.HIGH),
            (lab2, "NET-02", sara, "الماوس ما يشتغل", Ticket.Priority.LOW),
        ]
        for lab, code, who, title, prio in samples:
            t = Ticket.objects.create(
                lab=lab, device=Device.objects.get(lab=lab, code=code), created_by=who,
                title=title, description=title + ". تم التأكد من الكهرباء والكيبلات.", priority=prio,
            )
            TicketActivity.objects.create(ticket=t, user=who, kind="created",
                                          text=f"رفع التكت بأهمية «{t.get_priority_display()}»")

        self.stdout.write(self.style.SUCCESS(
            "Demo data created. Users: admin, tech, ahmed (supervisor lab 1), omar (supervisor lab 2), sara (teacher)."
        ))

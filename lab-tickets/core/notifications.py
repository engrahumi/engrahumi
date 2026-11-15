"""Email and Telegram alerts. Failures are logged and never break the request."""
import json
import logging
import urllib.parse
import urllib.request

from django.conf import settings
from django.core.mail import send_mail
from django.urls import reverse

from .models import LabMembership, Ticket, User

log = logging.getLogger("core")


def _ticket_url(ticket):
    path = reverse("ticket_detail", args=[ticket.pk])
    return f"{settings.SITE_URL}{path}" if settings.SITE_URL else path


def _email(recipients, subject, body):
    recipients = sorted({r for r in recipients if r})
    if not recipients:
        return
    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, recipients, fail_silently=False)
    except Exception:
        log.exception("Failed to send email: %s", subject)


def _telegram(text):
    if not (settings.TELEGRAM_BOT_TOKEN and settings.TELEGRAM_CHAT_ID):
        return
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": settings.TELEGRAM_CHAT_ID, "text": text}).encode()
    try:
        with urllib.request.urlopen(url, data=data, timeout=8) as resp:
            json.load(resp)
    except Exception:
        log.exception("Failed to send Telegram message")


def ticket_created(ticket):
    supervisors = User.objects.filter(
        memberships__lab=ticket.lab, memberships__role=LabMembership.Role.SUPERVISOR, is_active=True
    )
    techs = User.objects.filter(role__in=[User.Role.TECH, User.Role.ADMIN], is_active=True)
    recipients = [u.email for u in supervisors] + [u.email for u in techs]
    recipients = [e for e in recipients if e != ticket.created_by.email]

    icon = "🔴" if ticket.priority == Ticket.Priority.CRITICAL else "🛠"
    device = f" — {ticket.device.code}" if ticket.device else ""
    body = (
        f"{icon} تكت جديد #{ticket.pk} ({ticket.get_priority_display()})\n"
        f"المختبر: {ticket.lab}{device}\n"
        f"المشكلة: {ticket.title}\n"
        f"رفعه: {ticket.created_by}\n"
        f"{_ticket_url(ticket)}"
    )
    _email(recipients, f"[{ticket.get_priority_display()}] تكت جديد #{ticket.pk}: {ticket.title}", body)
    _telegram(body)


def ticket_status_changed(ticket, actor):
    if ticket.status not in (Ticket.Status.RESOLVED, Ticket.Status.CLOSED):
        return
    if ticket.created_by == actor:
        return
    body = (
        f"التكت #{ticket.pk} «{ticket.title}» صارت حالته: {ticket.get_status_display()}\n"
        f"{('الإصلاح: ' + ticket.resolution) if ticket.resolution else ''}\n"
        f"{_ticket_url(ticket)}"
    )
    _email([ticket.created_by.email], f"تحديث التكت #{ticket.pk}: {ticket.get_status_display()}", body)
    if ticket.status == Ticket.Status.CLOSED:
        _telegram(f"✅ تم إغلاق التكت #{ticket.pk} ({ticket.lab}) — {ticket.title}")

import mimetypes
from datetime import timedelta

import qrcode
import qrcode.image.svg
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Count, DurationField, Exists, ExpressionWrapper, F, OuterRef, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import notifications
from .forms import CommentForm, TicketCreateForm, TicketManageForm
from .models import Device, Lab, LabMembership, Ticket, TicketActivity
from .permissions import can_manage_lab, can_manage_ticket, can_view_ticket, labs_for, visible_tickets


def _get_visible_ticket(user, pk):
    ticket = get_object_or_404(Ticket.objects.select_related("lab", "device", "created_by", "assigned_to"), pk=pk)
    if not can_view_ticket(user, ticket):
        raise Http404
    return ticket


@login_required
def dashboard(request):
    tickets = visible_tickets(request.user)
    open_qs = tickets.exclude(status=Ticket.Status.CLOSED)

    by_priority = {row["priority"]: row["n"] for row in open_qs.values("priority").annotate(n=Count("id"))}
    priority_cards = [(value, label, by_priority.get(value, 0)) for value, label in Ticket.Priority.choices]

    month_ago = timezone.now() - timedelta(days=30)
    closed_recent = tickets.filter(status=Ticket.Status.CLOSED, closed_at__gte=month_ago)
    avg = closed_recent.annotate(
        took=ExpressionWrapper(F("closed_at") - F("created_at"), output_field=DurationField())
    ).aggregate(a=Avg("took"))["a"]

    labs = (
        labs_for(request.user)
        .annotate(
            open_count=Count("tickets", filter=~Q(tickets__status=Ticket.Status.CLOSED), distinct=True),
            device_count=Count("devices", distinct=True),
            is_supervisor=Exists(LabMembership.objects.filter(
                lab=OuterRef("pk"), user=request.user, role=LabMembership.Role.SUPERVISOR)),
        )
        .order_by("-open_count", "name")
    )
    top_devices = (
        Device.objects.filter(tickets__in=tickets.filter(created_at__gte=timezone.now() - timedelta(days=90)))
        .annotate(n=Count("tickets"))
        .filter(n__gte=2)
        .select_related("lab")
        .order_by("-n")[:5]
    )

    context = {
        "open_total": open_qs.count(),
        "closed_month": closed_recent.count(),
        "avg_hours": round(avg.total_seconds() / 3600, 1) if avg else None,
        "priority_cards": priority_cards,
        "urgent": open_qs.filter(priority__lte=Ticket.Priority.HIGH).select_related("lab", "device")[:8],
        "mine": tickets.filter(created_by=request.user).select_related("lab").order_by("-created_at")[:5],
        "labs": labs,
        "top_devices": top_devices,
    }
    return render(request, "core/dashboard.html", context)


@login_required
def ticket_list(request):
    qs = visible_tickets(request.user).select_related("lab", "device", "created_by", "assigned_to")
    state = request.GET.get("state", "open")
    status = request.GET.get("status", "")
    priority = request.GET.get("priority", "")
    lab = request.GET.get("lab", "")
    q = request.GET.get("q", "").strip()

    if status in Ticket.Status.values:
        qs = qs.filter(status=status)
    elif state == "open":
        qs = qs.exclude(status=Ticket.Status.CLOSED)
    elif state == "closed":
        qs = qs.filter(status=Ticket.Status.CLOSED)
    if priority.isdigit():
        qs = qs.filter(priority=int(priority))
    if lab.isdigit():
        qs = qs.filter(lab_id=int(lab))
    if request.GET.get("mine"):
        qs = qs.filter(Q(created_by=request.user) | Q(assigned_to=request.user))
    if q:
        filt = Q(title__icontains=q) | Q(description__icontains=q) | Q(device__code__icontains=q)
        if q.lstrip("#").isdigit():
            filt |= Q(pk=int(q.lstrip("#")))
        qs = qs.filter(filt)

    qs = qs.order_by("-closed_at") if state == "closed" and not status else qs.order_by("priority", "created_at")
    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    return render(
        request,
        "core/ticket_list.html",
        {
            "page": page,
            "labs": labs_for(request.user),
            "statuses": Ticket.Status.choices,
            "priorities": Ticket.Priority.choices,
            "f": {"state": state, "status": status, "priority": priority, "lab": lab, "q": q,
                  "mine": request.GET.get("mine", "")},
            "querystring": params.urlencode(),
        },
    )


@login_required
def ticket_create(request):
    if not labs_for(request.user).exists():
        messages.warning(request, "حسابك غير مرتبط بأي مختبر بعد. راجع مدير النظام.")
        return redirect("dashboard")

    if request.method == "POST":
        form = TicketCreateForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            with transaction.atomic():
                ticket = form.save(commit=False)
                ticket.created_by = request.user
                ticket.save()
                TicketActivity.objects.create(
                    ticket=ticket, user=request.user, kind=TicketActivity.Kind.CREATED,
                    text=f"رفع التكت بأهمية «{ticket.get_priority_display()}»",
                )
            notifications.ticket_created(ticket)
            messages.success(request, f"تم رفع التكت #{ticket.pk} بنجاح.")
            return redirect("ticket_detail", pk=ticket.pk)
    else:
        initial = {}
        device_id = request.GET.get("device", "")
        if device_id.isdigit():
            device = Device.objects.filter(pk=int(device_id), lab__in=labs_for(request.user)).first()
            if device:
                initial = {"lab": device.lab_id, "device": device.pk}
        form = TicketCreateForm(initial=initial, user=request.user)

    device_labs = {d.pk: d.lab_id for d in form.fields["device"].queryset}
    return render(request, "core/ticket_form.html", {"form": form, "device_labs": device_labs})


@login_required
def ticket_detail(request, pk):
    ticket = _get_visible_ticket(request.user, pk)
    can_manage = can_manage_ticket(request.user, ticket)
    manage_form = None
    if can_manage:
        manage_form = TicketManageForm(
            ticket=ticket,
            initial={"status": ticket.status, "priority": ticket.priority,
                     "assigned_to": ticket.assigned_to_id, "resolution": ticket.resolution},
        )
    return render(
        request,
        "core/ticket_detail.html",
        {
            "ticket": ticket,
            "activities": ticket.activities.select_related("user"),
            "comment_form": CommentForm(),
            "manage_form": manage_form,
            "can_manage": can_manage,
        },
    )


@login_required
@require_POST
def ticket_comment(request, pk):
    ticket = _get_visible_ticket(request.user, pk)
    form = CommentForm(request.POST)
    if form.is_valid():
        TicketActivity.objects.create(
            ticket=ticket, user=request.user, kind=TicketActivity.Kind.COMMENT, text=form.cleaned_data["body"]
        )
        ticket.save(update_fields=["updated_at"])
        messages.success(request, "تمت إضافة التعليق.")
    return redirect("ticket_detail", pk=pk)


@login_required
@require_POST
def ticket_manage(request, pk):
    ticket = _get_visible_ticket(request.user, pk)
    if not can_manage_ticket(request.user, ticket):
        messages.error(request, "ما عندك صلاحية تعديل هذا التكت.")
        return redirect("ticket_detail", pk=pk)

    form = TicketManageForm(request.POST, ticket=ticket)
    if not form.is_valid():
        return render(
            request,
            "core/ticket_detail.html",
            {"ticket": ticket, "activities": ticket.activities.select_related("user"),
             "comment_form": CommentForm(), "manage_form": form, "can_manage": True},
            status=400,
        )

    data = form.cleaned_data
    log = []
    status_changed = data["status"] != ticket.status
    if status_changed:
        old = ticket.get_status_display()
        ticket.set_status(data["status"])
        log.append((TicketActivity.Kind.STATUS, f"غيّر الحالة من «{old}» إلى «{ticket.get_status_display()}»"))
    if data["priority"] != ticket.priority:
        old = ticket.get_priority_display()
        ticket.priority = data["priority"]
        log.append((TicketActivity.Kind.PRIORITY, f"غيّر الأهمية من «{old}» إلى «{ticket.get_priority_display()}»"))
    if data["assigned_to"] != ticket.assigned_to:
        ticket.assigned_to = data["assigned_to"]
        who = ticket.assigned_to or "لا أحد"
        log.append((TicketActivity.Kind.ASSIGN, f"أسند التكت إلى {who}"))
    if data["resolution"] != ticket.resolution:
        ticket.resolution = data["resolution"]
        if not log:
            log.append((TicketActivity.Kind.COMMENT, f"حدّث ملاحظة الإصلاح: {ticket.resolution}"))

    with transaction.atomic():
        ticket.save()
        for kind, text in log:
            TicketActivity.objects.create(ticket=ticket, user=request.user, kind=kind, text=text)
    if status_changed:
        notifications.ticket_status_changed(ticket, request.user)
    messages.success(request, "تم حفظ التغييرات." if log else "ما صار أي تغيير.")
    return redirect("ticket_detail", pk=pk)


@login_required
def ticket_image(request, pk):
    ticket = _get_visible_ticket(request.user, pk)
    if not ticket.image:
        raise Http404
    content_type = mimetypes.guess_type(ticket.image.name)[0] or "application/octet-stream"
    if not content_type.startswith("image/"):
        raise Http404
    response = FileResponse(ticket.image.open("rb"), content_type=content_type)
    response["Cache-Control"] = "private, max-age=3600"
    return response


@login_required
def lab_qr(request, pk):
    lab = get_object_or_404(Lab, pk=pk)
    if not can_manage_lab(request.user, lab):
        raise Http404
    items = []
    for device in lab.devices.filter(is_active=True):
        url = request.build_absolute_uri(f"/tickets/new/?device={device.pk}")
        img = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, box_size=8, border=2)
        items.append((device, img.to_string(encoding="unicode")))
    return render(request, "core/lab_qr.html", {"lab": lab, "items": items})

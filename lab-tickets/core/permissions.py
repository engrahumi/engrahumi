"""Who can see and do what. Every view goes through these helpers."""
from .models import Lab, LabMembership, Ticket


def labs_for(user):
    """Labs the user may report problems for."""
    if user.is_manager:
        return Lab.objects.all()
    return Lab.objects.filter(memberships__user=user).distinct()


def visible_tickets(user):
    if user.is_manager:
        return Ticket.objects.all()
    return Ticket.objects.filter(lab__memberships__user=user).distinct()


def can_view_ticket(user, ticket):
    return user.is_manager or LabMembership.objects.filter(lab_id=ticket.lab_id, user=user).exists()


def is_lab_supervisor(user, lab_id):
    return LabMembership.objects.filter(
        lab_id=lab_id, user=user, role=LabMembership.Role.SUPERVISOR
    ).exists()


def can_manage_ticket(user, ticket):
    """Change status, priority, assignee and close: admins, technicians, lab supervisors."""
    return user.is_manager or is_lab_supervisor(user, ticket.lab_id)


def can_manage_lab(user, lab):
    return user.is_manager or is_lab_supervisor(user, lab.pk)

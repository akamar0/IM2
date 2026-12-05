from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
import mimetypes

from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import User
from .forms import TicketAdminUpdateForm, TicketCreateForm, TicketTechnicianUpdateForm
from .models import SupportTicket, TicketUpdate


ADMIN_ROLES = {User.Role.IT_ADMIN, User.Role.SYSTEM_ADMIN}


def _visible_tickets(user):
    if user.role == User.Role.UNIVERSITY_PERSONNEL:
        return SupportTicket.objects.filter(created_by=user)
    if user.role == User.Role.IT_TECHNICIAN:
        return SupportTicket.objects.filter(assigned_to=user)
    if user.role in ADMIN_ROLES or user.is_superuser:
        return SupportTicket.objects.all()
    raise PermissionDenied("Your role cannot access support tickets.")


def _get_visible_ticket(user, pk):
    return get_object_or_404(_visible_tickets(user).select_related("created_by", "assigned_to"), pk=pk)


def _record_update(ticket, author, message):
    message = (message or "").strip()
    if message:
        TicketUpdate.objects.create(ticket=ticket, author=author, message=message, status_snapshot=ticket.status)


@login_required
def ticket_list(request):
    tickets = _visible_tickets(request.user).select_related("created_by", "assigned_to")
    status = request.GET.get("status", "")
    valid_statuses = {value for value, _label in SupportTicket.Status.choices}
    if status in valid_statuses:
        tickets = tickets.filter(status=status)
    return render(request, "tickets/list.html", {
        "tickets": tickets,
        "statuses": SupportTicket.Status.choices,
        "selected_status": status,
        "is_personnel": request.user.role == User.Role.UNIVERSITY_PERSONNEL,
        "is_technician": request.user.role == User.Role.IT_TECHNICIAN,
    })


@login_required
def ticket_create(request):
    if request.user.role != User.Role.UNIVERSITY_PERSONNEL:
        raise PermissionDenied("Only University Personnel can submit a support ticket.")
    if request.method == "POST":
        form = TicketCreateForm(request.POST, request.FILES)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.created_by = request.user
            ticket.department = request.user.department
            ticket.save()
            messages.success(
                request,
                f"Ticket {ticket.ticket_number} was sent to IT Support for review. You can track it in My tickets.",
            )
            return redirect("tickets:detail", pk=ticket.pk)
    else:
        form = TicketCreateForm()
    return render(request, "tickets/form.html", {"form": form, "page_title": "Submit a support ticket", "submit_label": "Submit ticket"})


@login_required
def ticket_detail(request, pk):
    ticket = _get_visible_ticket(request.user, pk)
    return render(request, "tickets/detail.html", {
        "ticket": ticket,
        "updates": ticket.updates.select_related("author"),
        "can_reporter_edit": request.user == ticket.created_by and ticket.can_be_edited_by_reporter,
        "can_manage": request.user.role in ADMIN_ROLES or request.user.is_superuser,
        "can_technician_update": (
            request.user.role == User.Role.IT_TECHNICIAN
            and ticket.assigned_to_id == request.user.pk
            and ticket.status in {SupportTicket.Status.ACKNOWLEDGED, SupportTicket.Status.IN_PROGRESS}
        ),
    })


@login_required
def ticket_edit(request, pk):
    ticket = _get_visible_ticket(request.user, pk)
    if ticket.created_by_id != request.user.pk or not ticket.can_be_edited_by_reporter:
        raise PermissionDenied("Only the reporter can edit a pending ticket.")
    if request.method == "POST":
        form = TicketCreateForm(request.POST, request.FILES, instance=ticket)
        if form.is_valid():
            form.save()
            messages.success(request, "Your ticket was updated.")
            return redirect("tickets:detail", pk=ticket.pk)
    else:
        form = TicketCreateForm(instance=ticket)
    return render(request, "tickets/form.html", {"form": form, "page_title": f"Edit {ticket.ticket_number}", "submit_label": "Save changes", "ticket": ticket})


@login_required
@require_POST
def ticket_delete(request, pk):
    ticket = _get_visible_ticket(request.user, pk)
    reporter_can_delete = ticket.created_by_id == request.user.pk and ticket.can_be_edited_by_reporter
    admin_can_delete = request.user.role in ADMIN_ROLES or request.user.is_superuser
    if not (reporter_can_delete or admin_can_delete):
        raise PermissionDenied("This ticket cannot be deleted by your account.")
    ticket_number = ticket.ticket_number
    ticket.delete()
    messages.success(request, f"Ticket {ticket_number} was deleted.")
    return redirect("tickets:list")


@login_required
def ticket_manage(request, pk):
    if request.user.role not in ADMIN_ROLES and not request.user.is_superuser:
        raise PermissionDenied("Only IT Support Administrators can manage the ticket queue.")
    ticket = _get_visible_ticket(request.user, pk)
    old_status = ticket.status
    if request.method == "POST":
        form = TicketAdminUpdateForm(request.POST, ticket=ticket)
        if form.is_valid():
            with transaction.atomic():
                ticket.status = form.cleaned_data["status"]
                report = form.cleaned_data["update_message"]
                if ticket.status == SupportTicket.Status.RESOLVED:
                    ticket.resolution_notes = report
                ticket.save()
                _record_update(ticket, request.user, report)
            if ticket.status == SupportTicket.Status.RESOLVED and old_status != ticket.status:
                messages.success(
                    request,
                    f"Ticket {ticket.ticket_number} is marked Solve / Done. Your report is now visible to the staff member in My tickets.",
                )
            else:
                messages.success(request, f"Your report for {ticket.ticket_number} is now visible to the staff member.")
            return redirect("tickets:detail", pk=ticket.pk)
    else:
        form = TicketAdminUpdateForm(ticket=ticket)
    return render(request, "tickets/manage.html", {"form": form, "ticket": ticket, "page_title": f"Manage {ticket.ticket_number}", "admin_mode": True})


@login_required
def ticket_technician_update(request, pk):
    ticket = _get_visible_ticket(request.user, pk)
    if request.user.role != User.Role.IT_TECHNICIAN or ticket.assigned_to_id != request.user.pk:
        raise PermissionDenied("Technicians can update only tickets assigned to them.")
    if ticket.status not in {SupportTicket.Status.ACKNOWLEDGED, SupportTicket.Status.IN_PROGRESS}:
        raise PermissionDenied("Only active tickets can receive technician work updates.")
    old_status = ticket.status
    if request.method == "POST":
        form = TicketTechnicianUpdateForm(request.POST, instance=ticket)
        if form.is_valid():
            with transaction.atomic():
                updated = form.save()
                note = form.cleaned_data["update_message"]
                if old_status != updated.status:
                    note = f"{note}\nStatus changed to {updated.get_status_display()}."
                _record_update(updated, request.user, note)
            messages.success(request, f"Your work update for {ticket.ticket_number} was saved.")
            return redirect("tickets:detail", pk=ticket.pk)
    else:
        form = TicketTechnicianUpdateForm(instance=ticket)
    return render(request, "tickets/manage.html", {"form": form, "ticket": ticket, "page_title": f"Update {ticket.ticket_number}"})


@login_required
def ticket_attachment(request, pk):
    ticket = _get_visible_ticket(request.user, pk)
    if not ticket.attachment:
        raise Http404("This ticket has no attachment.")
    filename = ticket.attachment.name.rsplit("/", 1)[-1]
    content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    return FileResponse(ticket.attachment.open("rb"), as_attachment=False, filename=filename, content_type=content_type)

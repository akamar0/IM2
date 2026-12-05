from django.contrib import admin
from .models import SupportTicket, TicketUpdate


class TicketUpdateInline(admin.TabularInline):
    model = TicketUpdate
    extra = 0
    readonly_fields = ("author", "message", "status_snapshot", "created_at")
    can_delete = False


@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = (
        "ticket_number", "subject", "created_by",
        "priority", "status", "created_at",
    )
    list_filter = ("status", "priority", "category", "created_at")
    search_fields = ("ticket_number", "subject", "equipment_name", "created_by__username", "created_by__email")
    readonly_fields = (
        "ticket_number", "created_by", "department", "category", "equipment_name",
        "subject", "description", "attachment", "priority", "status",
        "resolution_notes", "created_at", "updated_at", "resolved_at",
    )
    exclude = ("assigned_to",)
    inlines = (TicketUpdateInline,)

    def has_add_permission(self, request):
        return False


@admin.register(TicketUpdate)
class TicketUpdateAdmin(admin.ModelAdmin):
    list_display = ("ticket", "author", "status_snapshot", "created_at")
    list_filter = ("status_snapshot", "created_at")
    search_fields = ("ticket__ticket_number", "message", "author__username")
    readonly_fields = ("ticket", "author", "message", "status_snapshot", "created_at")

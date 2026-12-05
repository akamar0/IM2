from django.urls import path
from . import views

app_name = "tickets"

urlpatterns = [
    path("", views.ticket_list, name="list"),
    path("new/", views.ticket_create, name="create"),
    path("<int:pk>/", views.ticket_detail, name="detail"),
    path("<int:pk>/edit/", views.ticket_edit, name="edit"),
    path("<int:pk>/delete/", views.ticket_delete, name="delete"),
    path("<int:pk>/manage/", views.ticket_manage, name="manage"),
    path("<int:pk>/work-update/", views.ticket_technician_update, name="technician_update"),
    path("<int:pk>/attachment/", views.ticket_attachment, name="attachment"),
]

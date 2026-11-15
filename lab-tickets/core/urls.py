from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("tickets/", views.ticket_list, name="ticket_list"),
    path("tickets/new/", views.ticket_create, name="ticket_create"),
    path("tickets/<int:pk>/", views.ticket_detail, name="ticket_detail"),
    path("tickets/<int:pk>/comment/", views.ticket_comment, name="ticket_comment"),
    path("tickets/<int:pk>/manage/", views.ticket_manage, name="ticket_manage"),
    path("tickets/<int:pk>/image/", views.ticket_image, name="ticket_image"),
    path("labs/<int:pk>/qr/", views.lab_qr, name="lab_qr"),
]

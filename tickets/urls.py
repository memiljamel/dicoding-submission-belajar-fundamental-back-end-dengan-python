from django.urls import path

from tickets import views

urlpatterns = [
    path('tickets/', views.TicketListCreateView.as_view(), name='ticket-list'),
    path('tickets/<uuid:pk>/', views.TicketDetailView.as_view(), name='ticket-detail'),
    path('registrations/', views.RegistrationListCreateView.as_view(), name='registration-list'),
    path('registrations/<uuid:pk>/', views.RegistrationDetailView.as_view(), name='registration-detail'),
]

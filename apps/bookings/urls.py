from django.urls import path
from .views import booking_list, booking_create, booking_detail, booking_cancel

urlpatterns = [
    path('', booking_list, name='booking-list'),
    path('create/', booking_create, name='booking-create'),
    path('<int:pk>/', booking_detail, name='booking-detail'),
    path('<int:pk>/cancel/', booking_cancel, name='booking-cancel'),
]
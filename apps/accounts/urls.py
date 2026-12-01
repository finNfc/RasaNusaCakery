from django.urls import path
from .views import profile_view, guest_dashboard, host_dashboard
from .auth_views import register, login, logout

urlpatterns = [
    path('register/', register, name='register'),
    path('login/', login, name='login'),
    path('logout/', logout, name='logout'),
    path('profile/', profile_view, name='profile'),
    path('dashboard/guest/', guest_dashboard, name='guest-dashboard'),
    path('dashboard/host/', host_dashboard, name='host-dashboard'),
]

from django.urls import path
from .views import VillaListView, VillaDetailView, VillaSearchView
from .wishlist_views import wishlist_list, wishlist_toggle

urlpatterns = [
    path('', VillaListView.as_view(), name='villa-list'),
    path('search/', VillaSearchView.as_view(), name='villa-search'),
    path('wishlist/', wishlist_list, name='wishlist-list'),
    path('<slug:slug>/', VillaDetailView.as_view(), name='villa-detail'),
    path('<slug:slug>/wishlist/', wishlist_toggle, name='wishlist-toggle'),
]
from decimal import Decimal
from django.db.models import Q
from .models import Villa, BlockedDate
from apps.bookings.models import Booking


def compute_total_price(villa, nights):
    """Return total price for a villa over `nights` nights."""
    price = Decimal(str(villa.base_price)) * Decimal(nights)
    price += Decimal(str(villa.cleaning_fee))
    service = price * Decimal(str(villa.service_fee_percent)) / Decimal(100)
    price += service
    return price


def check_availability(villa, check_in, check_out):
    """Return True if villa is free for the given date range."""
    overlap_booking = Booking.objects.filter(
        villa=villa,
        check_out__gt=check_in,
        check_in__lt=check_out,
    ).exclude(
        status__in=['cancelled', 'completed', 'expired']
    ).exists()
    blocked = BlockedDate.objects.filter(
        villa=villa,
        start_date__lt=check_out,
        end_date__gte=check_in,
    ).exists()
    return not (overlap_booking or blocked)


def get_filtered_villas(filters):
    """Apply search filters to Villa queryset."""
    queryset = Villa.objects.all()
    location = filters.get('location')
    if location:
        queryset = queryset.filter(location__icontains=location)
    min_price = filters.get('min_price')
    if min_price is not None:
        queryset = queryset.filter(base_price__gte=min_price)
    max_price = filters.get('max_price')
    if max_price is not None:
        queryset = queryset.filter(base_price__lte=max_price)
    min_capacity = filters.get('min_capacity')
    if min_capacity is not None:
        queryset = queryset.filter(capacity__gte=min_capacity)
    return queryset.prefetch_related('images', 'amenities')

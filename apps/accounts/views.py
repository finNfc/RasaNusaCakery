from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from apps.bookings.models import Booking
from apps.villas.models import Villa
from .serializers import UserProfileSerializer, BookingDashboardSerializer, VillaDashboardSerializer


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def profile_view(request):
    serializer = UserProfileSerializer(request.user)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def guest_dashboard(request):
    user = request.user
    bookings = Booking.objects.filter(guest=user).select_related('villa').order_by('-created_at')
    serializer = BookingDashboardSerializer(bookings, many=True)
    return Response({
        'user': UserProfileSerializer(user).data,
        'bookings': serializer.data
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def host_dashboard(request):
    user = request.user
    if user.role != 'host':
        return Response({'detail': 'Only hosts can access host dashboard'}, status=status.HTTP_403_FORBIDDEN)
    
    villas = Villa.objects.filter(host=user)
    villas_data = VillaDashboardSerializer(villas, many=True).data
    
    bookings = Booking.objects.filter(villa__host=user).select_related('villa', 'guest').order_by('-created_at')
    bookings_data = BookingDashboardSerializer(bookings, many=True).data
    
    total_revenue = sum(b.total_price for b in bookings if b.status == 'confirmed')
    
    return Response({
        'user': UserProfileSerializer(user).data,
        'villas_count': len(villas_data),
        'bookings_count': len(bookings_data),
        'total_revenue': float(total_revenue),
        'villas': villas_data,
        'bookings': bookings_data
    })

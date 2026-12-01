from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework import permissions
from .models import Villa, VillaImage, SeasonalPrice, BlockedDate, Amenity, VillaAmenity
from .serializers import VillaSerializer, VillaSearchSerializer
from .services import get_filtered_villas, check_availability, compute_total_price


class VillaListView(generics.ListAPIView):
    serializer_class = VillaSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None

    def get_queryset(self):
        filters = {}
        request = self.request
        # location filter
        location = request.query_params.get('location')
        if location:
            filters['location'] = location
        # price range
        min_price = request.query_params.get('min_price')
        if min_price:
            filters['min_price'] = float(min_price)
        max_price = request.query_params.get('max_price')
        if max_price:
            filters['max_price'] = float(max_price)
        min_capacity = request.query_params.get('min_capacity')
        if min_capacity:
            filters['min_capacity'] = int(min_capacity)
        min_nights = request.query_params.get('min_nights')
        if min_nights:
            filters['min_nights'] = int(min_nights)
        # date range
        check_in = request.query_params.get('check_in')
        check_out = request.query_params.get('check_out')
        if check_in and check_out:
            filters['check_in'] = check_in
            filters['check_out'] = check_out
        if filters:
            return get_filtered_villas(filters)
        return Villa.objects.all()


class VillaDetailView(generics.RetrieveAPIView):
    serializer_class = VillaSerializer
    lookup_field = 'slug'
    permission_classes = [permissions.AllowAny]

    def get(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        data = serializer.data
        if 'nights' in request.query_params:
            nights = int(request.query_params['nights'])
            total_price = compute_total_price(instance, nights)
            data['total_price'] = float(total_price)
        return Response(data)


class VillaSearchView(generics.ListAPIView):
    serializer_class = VillaSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None

    def get_serializer_class(self):
        if 'search' in self.request.path:
            return VillaSerializer  # Search results still return Villa objects
        return VillaSerializer

    def get_queryset(self):
        filters = {}
        request = self.request
        location = request.query_params.get('location')
        if location:
            filters['location'] = location
        min_price = request.query_params.get('min_price')
        if min_price:
            filters['min_price'] = float(min_price)
        max_price = request.query_params.get('max_price')
        if max_price:
            filters['max_price'] = float(max_price)
        min_capacity = request.query_params.get('min_capacity')
        if min_capacity:
            filters['min_capacity'] = int(min_capacity)
        check_in = request.query_params.get('check_in')
        check_out = request.query_params.get('check_out')
        if check_in and check_out:
            # availability check
            villas = Villa.objects.all()
            available_villas = []
            for villa in villas:
                if check_availability(villa, check_in, check_out):
                    villas = villas.filter(id=villa.id)
                    break
            filters['id__in'] = [villa.id for villa in villas]
        return get_filtered_villas(filters)
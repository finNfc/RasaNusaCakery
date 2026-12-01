from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from .models import Villa, Wishlist
from .serializers import VillaSerializer


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def wishlist_list(request):
    villas = Villa.objects.filter(wishlist=request.user)
    serializer = VillaSerializer(villas, many=True, context={'request': request})
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def wishlist_toggle(request, slug):
    try:
        villa = Villa.objects.get(slug=slug)
    except Villa.DoesNotExist:
        return Response({'detail': 'Villa not found'}, status=status.HTTP_404_NOT_FOUND)
    
    wishlist_item = Wishlist.objects.filter(user=request.user, villa=villa)
    
    if wishlist_item.exists():
        wishlist_item.delete()
        return Response({'is_wishlisted': False, 'detail': 'Removed from wishlist'})
    else:
        Wishlist.objects.create(user=request.user, villa=villa)
        return Response({'is_wishlisted': True, 'detail': 'Added to wishlist'})

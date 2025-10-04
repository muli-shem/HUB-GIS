from rest_framework import generics, status, permissions, filters
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend
from django.contrib.gis.geos import Point
from django.contrib.gis.measure import Distance
from django.contrib.gis.db.models.functions import Distance as DistanceFunction
from django.db.models import Q, Prefetch
from django.utils import timezone
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from .models import Property, MediaAsset, Booking, Contract, Commission
from .serializers import (
    PropertyListSerializer, PropertyDetailSerializer, PropertyCreateUpdateSerializer,
    MediaAssetSerializer, MediaAssetUploadSerializer, BookingSerializer,
    ContractSerializer, CommissionSerializer, NearbyPropertySerializer
)
from .filters import PropertyFilter
from accounts.permissions import IsOwnerOrReadOnly, IsAgentOrAdmin, IsVerifiedUser


class PropertyListCreateView(generics.ListCreateAPIView):
    """List properties with filtering and create new properties"""
    
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = PropertyFilter
    search_fields = ['title', 'description', 'city', 'state', 'property_type']
    ordering_fields = ['price', 'created_at', 'updated_at']
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return PropertyCreateUpdateSerializer
        return PropertyListSerializer
    
    def get_permissions(self):
        if self.request.method == 'POST':
            return [permissions.IsAuthenticated(), IsVerifiedUser()]
        return [permissions.AllowAny()]
    
    def get_queryset(self):
        """Get properties with proper filtering and prefetching"""
        queryset = Property.objects.select_related('owner', 'agency').prefetch_related(
            Prefetch('media_assets', queryset=MediaAsset.objects.filter(is_primary=True))
        )
        
        # Only show visible properties to non-owners
        if not self.request.user.is_authenticated or self.request.user.role not in ['ADMIN']:
            queryset = queryset.filter(
                Q(is_published=True, is_paid=True) | Q(admin_override=True)
            )
        
        # Add distance annotation if lat/lng provided
        lat = self.request.query_params.get('lat')
        lng = self.request.query_params.get('lng')
        
        if lat and lng:
            try:
                user_location = Point(float(lng), float(lat), srid=4326)
                queryset = queryset.annotate(
                    distance=DistanceFunction('location', user_location)
                ).order_by('distance')
            except (ValueError, TypeError):
                pass
        
        return queryset
    
    @extend_schema(
        summary="List properties",
        description="Get paginated list of properties with filtering and search",
        parameters=[
            OpenApiParameter('q', OpenApiTypes.STR, description='Search query'),
            OpenApiParameter('category', OpenApiTypes.STR, description='Property category'),
            OpenApiParameter('property_type', OpenApiTypes.STR, description='Property type'),
            OpenApiParameter('min_price', OpenApiTypes.NUMBER, description='Minimum price'),
            OpenApiParameter('max_price', OpenApiTypes.NUMBER, description='Maximum price'),
            OpenApiParameter('for_sale', OpenApiTypes.BOOL, description='For sale properties'),
            OpenApiParameter('for_rent', OpenApiTypes.BOOL, description='For rent properties'),
            OpenApiParameter('is_featured', OpenApiTypes.BOOL, description='Featured properties'),
            OpenApiParameter('lat', OpenApiTypes.NUMBER, description='Latitude for distance sorting'),
            OpenApiParameter('lng', OpenApiTypes.NUMBER, description='Longitude for distance sorting'),
            OpenApiParameter('ordering', OpenApiTypes.STR, description='Ordering field'),
        ],
        responses={200: PropertyListSerializer(many=True)}
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
    
    @extend_schema(
        summary="Create property",
        description="Create a new property listing",
        request=PropertyCreateUpdateSerializer,
        responses={201: PropertyDetailSerializer}
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class PropertyDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Property detail, update, and delete"""
    
    queryset = Property.objects.select_related('owner', 'agency').prefetch_related('media_assets')
    serializer_class = PropertyDetailSerializer
    lookup_field = 'slug'
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return PropertyCreateUpdateSerializer
        return PropertyDetailSerializer
    
    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [permissions.IsAuthenticated(), IsOwnerOrReadOnly()]
        return [permissions.AllowAny()]
    
    @extend_schema(
        summary="Get property details",
        description="Retrieve detailed information about a property",
        responses={200: PropertyDetailSerializer}
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
    
    @extend_schema(
        summary="Update property",
        description="Update property information",
        request=PropertyCreateUpdateSerializer,
        responses={200: PropertyDetailSerializer}
    )
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)
    
    @extend_schema(
        summary="Delete property",
        description="Delete a property listing",
        responses={204: None}
    )
    def delete(self, request, *args, **kwargs):
        return super().delete(request, *args, **kwargs)


class PropertySubmitView(APIView):
    """Submit property for admin review"""
    
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]
    
    @extend_schema(
        summary="Submit property for review",
        description="Submit property to admin for approval",
        responses={200: {"message": "Property submitted for review"}}
    )
    def post(self, request, property_id):
        try:
            property_obj = Property.objects.get(id=property_id, owner=request.user)
            
            if property_obj.status != Property.Status.DRAFT:
                return Response(
                    {"error": "Only draft properties can be submitted"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            property_obj.status = Property.Status.PENDING
            property_obj.save()
            
            return Response({"message": "Property submitted for review"})
            
        except Property.DoesNotExist:
            return Response(
                {"error": "Property not found"},
                status=status.HTTP_404_NOT_FOUND
            )


class PropertyActivateView(APIView):
    """Activate property after payment"""
    
    permission_classes = [permissions.IsAuthenticated]
    
    @extend_schema(
        summary="Activate property",
        description="Mark property as paid (called after payment webhook)",
        responses={200: {"message": "Property activated"}}
    )
    def post(self, request, property_id):
        try:
            property_obj = Property.objects.get(id=property_id)
            
            # This would typically be called from payment webhook
            # Add proper authorization checks here
            
            property_obj.is_paid = True
            property_obj.save()
            
            return Response({"message": "Property activated"})
            
        except Property.DoesNotExist:
            return Response(
                {"error": "Property not found"},
                status=status.HTTP_404_NOT_FOUND
            )


class PropertyPublishView(APIView):
    """Admin publish property"""
    
    permission_classes = [permissions.IsAuthenticated, IsAgentOrAdmin]
    
    @extend_schema(
        summary="Publish property",
        description="Admin approve and publish property",
        responses={200: {"message": "Property published"}}
    )
    def post(self, request, property_id):
        try:
            property_obj = Property.objects.get(id=property_id)
            
            property_obj.status = Property.Status.APPROVED
            property_obj.is_published = True
            property_obj.published_at = timezone.now()
            property_obj.save()
            
            return Response({"message": "Property published"})
            
        except Property.DoesNotExist:
            return Response(
                {"error": "Property not found"},
                status=status.HTTP_404_NOT_FOUND
            )


class NearbyPropertiesView(generics.ListAPIView):
    """Get nearby properties using PostGIS"""
    
    serializer_class = NearbyPropertySerializer
    permission_classes = [permissions.AllowAny]
    
    @extend_schema(
        summary="Get nearby properties",
        description="Find properties within specified radius using PostGIS",
        parameters=[
            OpenApiParameter('lat', OpenApiTypes.NUMBER, required=True, description='Latitude'),
            OpenApiParameter('lng', OpenApiTypes.NUMBER, required=True, description='Longitude'),
            OpenApiParameter('radius', OpenApiTypes.NUMBER, description='Radius in kilometers (default: 10)'),
        ],
        responses={200: NearbyPropertySerializer(many=True)}
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
    
    def get_queryset(self):
        """Get properties within radius using PostGIS ST_DWithin"""
        lat = self.request.query_params.get('lat')
        lng = self.request.query_params.get('lng')
        radius = float(self.request.query_params.get('radius', 10))  # Default 10km
        
        if not lat or not lng:
            return Property.objects.none()
        
        try:
            user_location = Point(float(lng), float(lat), srid=4326)
            
            # Use PostGIS ST_DWithin for efficient geospatial query
            queryset = Property.objects.filter(
                location__dwithin=(user_location, Distance(km=radius)),
                is_published=True,
                is_paid=True
            ).select_related('owner', 'agency').prefetch_related(
                Prefetch('media_assets', queryset=MediaAsset.objects.filter(is_primary=True))
            ).annotate(
                distance=DistanceFunction('location', user_location)
            ).order_by('distance')
            
            return queryset
            
        except (ValueError, TypeError):
            return Property.objects.none()


class PropertyMediaListCreateView(generics.ListCreateAPIView):
    """List and upload property media"""
    
    serializer_class = MediaAssetSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return MediaAssetUploadSerializer
        return MediaAssetSerializer
    
    def get_queryset(self):
        property_id = self.kwargs['property_id']
        return MediaAsset.objects.filter(property_id=property_id).order_by('-is_primary', 'created_at')
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        property_id = self.kwargs['property_id']
        try:
            property_obj = Property.objects.get(id=property_id)
            context['property'] = property_obj
        except Property.DoesNotExist:
            pass
        return context
    
    @extend_schema(
        summary="List property media",
        description="Get all media assets for a property",
        responses={200: MediaAssetSerializer(many=True)}
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
    
    @extend_schema(
        summary="Upload property media",
        description="Upload image or video for property",
        request=MediaAssetUploadSerializer,
        responses={201: MediaAssetSerializer}
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class PropertyMediaDetailView(generics.RetrieveDestroyAPIView):
    """Property media detail and delete"""
    
    serializer_class = MediaAssetSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        property_id = self.kwargs['property_id']
        return MediaAsset.objects.filter(property_id=property_id)
    
    @extend_schema(
        summary="Delete property media",
        description="Delete a media asset from property",
        responses={204: None}
    )
    def delete(self, request, *args, **kwargs):
        return super().delete(request, *args, **kwargs)


class BookingListCreateView(generics.ListCreateAPIView):
    """List and create property bookings"""
    
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """Get bookings for current user"""
        return Booking.objects.filter(user=self.request.user).select_related('property', 'user')
    
    def perform_create(self, serializer):
        """Set user when creating booking"""
        serializer.save(user=self.request.user)
    
    @extend_schema(
        summary="List user bookings",
        description="Get all bookings for current user",
        responses={200: BookingSerializer(many=True)}
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
    
    @extend_schema(
        summary="Create booking",
        description="Schedule a property viewing appointment",
        request=BookingSerializer,
        responses={201: BookingSerializer}
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class BookingDetailView(generics.RetrieveUpdateAPIView):
    """Booking detail and status update"""
    
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """Get bookings for current user or property owner"""
        user = self.request.user
        return Booking.objects.filter(
            Q(user=user) | Q(property__owner=user)
        ).select_related('property', 'user')
    
    @extend_schema(
        summary="Update booking",
        description="Update booking status (confirm/decline/cancel)",
        request=BookingSerializer,
        responses={200: BookingSerializer}
    )
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)

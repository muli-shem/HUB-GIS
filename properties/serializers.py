from rest_framework import serializers
from rest_framework_gis.serializers import GeoFeatureModelSerializer
from django.contrib.gis.geos import Point
from django.contrib.gis.measure import Distance
from django.contrib.gis.db.models.functions import Distance as DistanceFunction
from .models import Property, MediaAsset, Booking, Contract, Commission
from accounts.serializers import UserProfileSerializer


class MediaAssetSerializer(serializers.ModelSerializer):
    """Serializer for property media assets"""
    
    class Meta:
        model = MediaAsset
        fields = [
            'id', 'kind', 'url', 'width', 'height', 'duration', 
            'is_primary', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class PropertyListSerializer(serializers.ModelSerializer):
    """Serializer for property list view (minimal data)"""
    
    primary_image = serializers.SerializerMethodField()
    owner_name = serializers.CharField(source='owner.get_full_name', read_only=True)
    agency_name = serializers.CharField(source='agency.name', read_only=True)
    distance = serializers.SerializerMethodField()
    
    class Meta:
        model = Property
        fields = [
            'id', 'title', 'slug', 'category', 'property_type', 'price', 
            'currency', 'for_sale', 'for_rent', 'rent_frequency', 'city', 
            'state', 'country', 'bedrooms', 'bathrooms', 'floor_area',
            'is_featured', 'primary_image', 'owner_name', 'agency_name',
            'distance', 'created_at'
        ]
    
    def get_primary_image(self, obj):
        """Get primary image URL"""
        primary_media = obj.media_assets.filter(is_primary=True, kind='image').first()
        return primary_media.url if primary_media else None
    
    def get_distance(self, obj):
        """Get distance if available from annotation"""
        return getattr(obj, 'distance', None)


class PropertyDetailSerializer(serializers.ModelSerializer):
    """Serializer for property detail view (full data)"""
    
    media_assets = MediaAssetSerializer(many=True, read_only=True)
    owner = UserProfileSerializer(read_only=True)
    agency_name = serializers.CharField(source='agency.name', read_only=True)
    location_coordinates = serializers.SerializerMethodField()
    
    class Meta:
        model = Property
        fields = [
            'id', 'title', 'slug', 'description', 'owner', 'agency', 'agency_name',
            'category', 'property_type', 'price', 'currency', 'for_sale', 'for_rent',
            'rent_frequency', 'location_coordinates', 'city', 'state', 'country', 
            'address', 'bedrooms', 'bathrooms', 'parking_spaces', 'land_size',
            'floor_area', 'year_built', 'features', 'status', 'is_featured',
            'media_assets', 'created_at', 'updated_at', 'published_at'
        ]
    
    def get_location_coordinates(self, obj):
        """Get location as [longitude, latitude]"""
        if obj.location:
            return [obj.location.x, obj.location.y]
        return None


class PropertyCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating properties"""
    
    latitude = serializers.FloatField(write_only=True)
    longitude = serializers.FloatField(write_only=True)
    
    class Meta:
        model = Property
        fields = [
            'title', 'description', 'agency', 'category', 'property_type',
            'price', 'currency', 'for_sale', 'for_rent', 'rent_frequency',
            'latitude', 'longitude', 'city', 'state', 'country', 'address',
            'bedrooms', 'bathrooms', 'parking_spaces', 'land_size',
            'floor_area', 'year_built', 'features'
        ]
    
    def validate(self, attrs):
        """Validate property data"""
        # Validate coordinates
        lat = attrs.get('latitude')
        lng = attrs.get('longitude')
        
        if not (-90 <= lat <= 90):
            raise serializers.ValidationError("Latitude must be between -90 and 90")
        if not (-180 <= lng <= 180):
            raise serializers.ValidationError("Longitude must be between -180 and 180")
        
        # Validate price
        if attrs.get('price', 0) <= 0:
            raise serializers.ValidationError("Price must be greater than 0")
        
        # Validate rent frequency if for rent
        if attrs.get('for_rent') and not attrs.get('rent_frequency'):
            raise serializers.ValidationError("Rent frequency is required for rental properties")
        
        return attrs
    
    def create(self, validated_data):
        """Create property with location point"""
        lat = validated_data.pop('latitude')
        lng = validated_data.pop('longitude')
        
        # Create Point geometry
        validated_data['location'] = Point(lng, lat, srid=4326)
        validated_data['owner'] = self.context['request'].user
        
        return super().create(validated_data)
    
    def update(self, instance, validated_data):
        """Update property with location point"""
        lat = validated_data.pop('latitude', None)
        lng = validated_data.pop('longitude', None)
        
        if lat is not None and lng is not None:
            validated_data['location'] = Point(lng, lat, srid=4326)
        
        return super().update(instance, validated_data)


class MediaAssetUploadSerializer(serializers.ModelSerializer):
    """Serializer for uploading media assets"""
    
    class Meta:
        model = MediaAsset
        fields = ['kind', 'url', 'width', 'height', 'duration', 'is_primary']
    
    def create(self, validated_data):
        """Create media asset with property and uploader"""
        validated_data['property'] = self.context['property']
        validated_data['uploader'] = self.context['request'].user
        return super().create(validated_data)


class BookingSerializer(serializers.ModelSerializer):
    """Serializer for property bookings"""
    
    property_title = serializers.CharField(source='property.title', read_only=True)
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    
    class Meta:
        model = Booking
        fields = [
            'id', 'property', 'property_title', 'user', 'user_name',
            'scheduled_datetime', 'note', 'status', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']
    
    def validate_scheduled_datetime(self, value):
        """Validate booking datetime is in the future"""
        from django.utils import timezone
        if value <= timezone.now():
            raise serializers.ValidationError("Booking must be scheduled for a future date and time")
        return value


class ContractSerializer(serializers.ModelSerializer):
    """Serializer for commission contracts"""
    
    property_title = serializers.CharField(source='property.title', read_only=True)
    agent_name = serializers.CharField(source='agent.get_full_name', read_only=True)
    seller_name = serializers.CharField(source='seller.get_full_name', read_only=True)
    
    class Meta:
        model = Contract
        fields = [
            'id', 'property', 'property_title', 'agent', 'agent_name',
            'seller', 'seller_name', 'commission_rate', 'terms', 'status',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate_commission_rate(self, value):
        """Validate commission rate is reasonable"""
        if not (0 < value <= 50):
            raise serializers.ValidationError("Commission rate must be between 0 and 50 percent")
        return value


class CommissionSerializer(serializers.ModelSerializer):
    """Serializer for commission payouts"""
    
    contract_details = ContractSerializer(source='contract', read_only=True)
    
    class Meta:
        model = Commission
        fields = [
            'id', 'contract', 'contract_details', 'amount', 'currency',
            'status', 'paid_at', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class NearbyPropertySerializer(GeoFeatureModelSerializer):
    """GeoJSON serializer for nearby properties"""
    
    primary_image = serializers.SerializerMethodField()
    distance_km = serializers.SerializerMethodField()
    
    class Meta:
        model = Property
        geo_field = 'location'
        fields = [
            'id', 'title', 'price', 'currency', 'category', 'property_type',
            'bedrooms', 'bathrooms', 'primary_image', 'distance_km'
        ]
    
    def get_primary_image(self, obj):
        """Get primary image URL"""
        primary_media = obj.media_assets.filter(is_primary=True, kind='image').first()
        return primary_media.url if primary_media else None
    
    def get_distance_km(self, obj):
        """Get distance in kilometers"""
        distance = getattr(obj, 'distance', None)
        if distance:
            return round(distance.km, 2)
        return None

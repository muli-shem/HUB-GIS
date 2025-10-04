from django.contrib import admin
from django.contrib.gis.admin import GISModelAdmin
from .models import Property, MediaAsset


@admin.register(Property)
class PropertyAdmin(GISModelAdmin):
    """Property admin with geospatial support"""
    
    list_display = [
        'title', 'owner', 'category', 'property_type', 'price', 
        'city', 'status', 'is_paid', 'is_published', 'created_at'
    ]
    list_filter = [
        'category', 'property_type', 'status', 'is_paid', 'is_published', 
        'is_featured', 'for_sale', 'for_rent', 'created_at'
    ]
    search_fields = ['title', 'description', 'city', 'state', 'owner__email']
    readonly_fields = ['slug', 'created_at', 'updated_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'slug', 'description', 'owner', 'agency')
        }),
        ('Classification', {
            'fields': ('category', 'property_type')
        }),
        ('Pricing', {
            'fields': ('price', 'currency', 'for_sale', 'for_rent', 'rent_frequency')
        }),
        ('Location', {
            'fields': ('location', 'city', 'state', 'country', 'address')
        }),
        ('Details', {
            'fields': ('bedrooms', 'bathrooms', 'parking_spaces', 'land_size', 'floor_area', 'year_built', 'features')
        }),
        ('Status', {
            'fields': ('status', 'is_paid', 'is_published', 'is_featured', 'admin_override')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'published_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(MediaAsset)
class MediaAssetAdmin(admin.ModelAdmin):
    """Media asset admin"""
    
    list_display = ['property', 'kind', 'is_primary', 'uploader', 'created_at']
    list_filter = ['kind', 'is_primary', 'created_at']
    search_fields = ['property__title', 'uploader__email']
    ordering = ['-created_at']
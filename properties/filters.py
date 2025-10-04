import django_filters
from django.db.models import Q
from .models import Property


class PropertyFilter(django_filters.FilterSet):
    """Advanced filtering for properties"""
    
    # Price range filters
    min_price = django_filters.NumberFilter(field_name='price', lookup_expr='gte')
    max_price = django_filters.NumberFilter(field_name='price', lookup_expr='lte')
    
    # Location filters
    city = django_filters.CharFilter(field_name='city', lookup_expr='icontains')
    state = django_filters.CharFilter(field_name='state', lookup_expr='icontains')
    country = django_filters.CharFilter(field_name='country', lookup_expr='icontains')
    
    # Property details filters
    min_bedrooms = django_filters.NumberFilter(field_name='bedrooms', lookup_expr='gte')
    max_bedrooms = django_filters.NumberFilter(field_name='bedrooms', lookup_expr='lte')
    min_bathrooms = django_filters.NumberFilter(field_name='bathrooms', lookup_expr='gte')
    max_bathrooms = django_filters.NumberFilter(field_name='bathrooms', lookup_expr='lte')
    
    # Area filters
    min_floor_area = django_filters.NumberFilter(field_name='floor_area', lookup_expr='gte')
    max_floor_area = django_filters.NumberFilter(field_name='floor_area', lookup_expr='lte')
    min_land_size = django_filters.NumberFilter(field_name='land_size', lookup_expr='gte')
    max_land_size = django_filters.NumberFilter(field_name='land_size', lookup_expr='lte')
    
    # Year built filter
    min_year_built = django_filters.NumberFilter(field_name='year_built', lookup_expr='gte')
    max_year_built = django_filters.NumberFilter(field_name='year_built', lookup_expr='lte')
    
    # Boolean filters
    for_sale = django_filters.BooleanFilter(field_name='for_sale')
    for_rent = django_filters.BooleanFilter(field_name='for_rent')
    is_featured = django_filters.BooleanFilter(field_name='is_featured')
    
    # Category and type filters
    category = django_filters.ChoiceFilter(choices=Property.Category.choices)
    property_type = django_filters.CharFilter(field_name='property_type', lookup_expr='icontains')
    
    # Agency filter
    agency = django_filters.NumberFilter(field_name='agency__id')
    
    # Features filter (JSON field)
    has_pool = django_filters.BooleanFilter(method='filter_has_feature')
    has_garden = django_filters.BooleanFilter(method='filter_has_feature')
    has_security = django_filters.BooleanFilter(method='filter_has_feature')
    has_parking = django_filters.BooleanFilter(field_name='parking_spaces', lookup_expr='gt', exclude=True)
    
    class Meta:
        model = Property
        fields = [
            'category', 'property_type', 'for_sale', 'for_rent', 'is_featured',
            'city', 'state', 'country', 'agency'
        ]
    
    def filter_has_feature(self, queryset, name, value):
        """Filter properties by JSON features"""
        if value:
            feature_name = name.replace('has_', '')
            return queryset.filter(features__has_key=feature_name, features__feature_name=True)
        return queryset

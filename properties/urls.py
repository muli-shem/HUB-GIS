from django.urls import path
from .views import (
    PropertyListCreateView, PropertyDetailView, PropertySubmitView,
    PropertyActivateView, PropertyPublishView, NearbyPropertiesView,
    PropertyMediaListCreateView, PropertyMediaDetailView,
    BookingListCreateView, BookingDetailView
)

app_name = 'properties'

urlpatterns = [
    # Property CRUD
    path('', PropertyListCreateView.as_view(), name='property_list_create'),
    path('<slug:slug>/', PropertyDetailView.as_view(), name='property_detail'),
    
    # Property actions
    path('<int:property_id>/submit/', PropertySubmitView.as_view(), name='property_submit'),
    path('<int:property_id>/activate/', PropertyActivateView.as_view(), name='property_activate'),
    path('<int:property_id>/publish/', PropertyPublishView.as_view(), name='property_publish'),
    
    # Geospatial queries
    path('nearby/', NearbyPropertiesView.as_view(), name='nearby_properties'),
    
    # Media management
    path('<int:property_id>/media/', PropertyMediaListCreateView.as_view(), name='property_media_list'),
    path('<int:property_id>/media/<int:pk>/', PropertyMediaDetailView.as_view(), name='property_media_detail'),
    
    # Bookings
    path('bookings/', BookingListCreateView.as_view(), name='booking_list_create'),
    path('bookings/<int:pk>/', BookingDetailView.as_view(), name='booking_detail'),
]

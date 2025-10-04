"""
URL configuration for EstateHub project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import JsonResponse
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

def health_check(request):
    """Health check endpoint for load balancers"""
    return JsonResponse({'status': 'healthy', 'service': 'EstateHub API'})

urlpatterns = [
    path('admin/', admin.site.urls),
    path('health/', health_check, name='health-check'),
    
    # API endpoints
    path('api/v1/auth/', include('accounts.urls')),
    path('api/v1/properties/', include('properties.urls')),
    path('api/v1/payments/', include('payments.urls')),
    path('api/v1/messaging/', include('messaging.urls')),
    path('api/v1/notifications/', include('notifications.urls')),
    path('api/v1/', include('bookings.urls')),
    
    # API Documentation
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

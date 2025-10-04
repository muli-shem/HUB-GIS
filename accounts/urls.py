from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    UserRegistrationView, CustomTokenObtainPairView, LogoutView,
    UserProfileView, PasswordResetRequestView, PasswordResetConfirmView,
    EmailVerificationView, GoogleAuthView, AgencyListView
)

app_name = 'accounts'

urlpatterns = [
    # Authentication endpoints
    path('register/', UserRegistrationView.as_view(), name='register'),
    path('login/', CustomTokenObtainPairView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    
    # User profile
    path('me/', UserProfileView.as_view(), name='user_profile'),
    
    # Password reset
    path('password-reset/', PasswordResetRequestView.as_view(), name='password_reset_request'),
    path('password-reset/confirm/', PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    
    # Email verification
    path('verify-email/', EmailVerificationView.as_view(), name='email_verification'),
    
    # OAuth
    path('google/', GoogleAuthView.as_view(), name='google_auth'),
    
    # Agencies
    path('agencies/', AgencyListView.as_view(), name='agency_list'),
]

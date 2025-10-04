from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.gis.admin import GISModelAdmin
from .models import User, Agency, Wallet


@admin.register(User)
class UserAdmin(BaseUserAdmin, GISModelAdmin):
    """Custom user admin with geospatial support"""
    
    list_display = ['email', 'first_name', 'last_name', 'role', 'is_verified', 'kyc_status', 'created_at']
    list_filter = ['role', 'is_verified', 'kyc_status', 'is_active', 'created_at']
    search_fields = ['email', 'first_name', 'last_name', 'phone']
    ordering = ['-created_at']
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('EstateHub Info', {
            'fields': ('phone', 'role', 'is_verified', 'kyc_status', 'agency', 'location')
        }),
    )
    
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('EstateHub Info', {
            'fields': ('email', 'first_name', 'last_name', 'phone', 'role')
        }),
    )


@admin.register(Agency)
class AgencyAdmin(admin.ModelAdmin):
    """Agency admin"""
    
    list_display = ['name', 'contact', 'created_at']
    search_fields = ['name', 'contact']
    ordering = ['-created_at']


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    """Wallet admin"""
    
    list_display = ['user', 'balance', 'currency', 'updated_at']
    list_filter = ['currency', 'updated_at']
    search_fields = ['user__email', 'user__first_name', 'user__last_name']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-updated_at']

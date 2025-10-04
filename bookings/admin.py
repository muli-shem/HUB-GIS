from django.contrib import admin
from properties.models import Booking, Contract, Commission


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ['property', 'user', 'scheduled_datetime', 'status', 'created_at']
    list_filter = ['status', 'created_at', 'scheduled_datetime']
    search_fields = ['property__title', 'user__email', 'note']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'scheduled_datetime'
    
    fieldsets = (
        (None, {
            'fields': ('property', 'user', 'scheduled_datetime', 'note')
        }),
        ('Status', {
            'fields': ('status',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Contract)
class ContractAdmin(admin.ModelAdmin):
    list_display = ['property', 'agent', 'seller', 'commission_rate', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['property__title', 'agent__email', 'seller__email', 'terms']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        (None, {
            'fields': ('property', 'agent', 'seller')
        }),
        ('Contract Details', {
            'fields': ('commission_rate', 'terms', 'status')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Commission)
class CommissionAdmin(admin.ModelAdmin):
    list_display = ['contract', 'amount', 'currency', 'status', 'paid_at', 'created_at']
    list_filter = ['status', 'currency', 'created_at', 'paid_at']
    search_fields = ['contract__property__title', 'contract__agent__email']
    readonly_fields = ['created_at', 'paid_at']
    
    fieldsets = (
        (None, {
            'fields': ('contract', 'amount', 'currency')
        }),
        ('Status', {
            'fields': ('status', 'paid_at')
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def get_readonly_fields(self, request, obj=None):
        readonly_fields = list(self.readonly_fields)
        if obj and obj.status == 'paid':
            readonly_fields.extend(['amount', 'currency', 'contract'])
        return readonly_fields
from django.contrib import admin
from .models import Payment, Transaction


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    """Payment admin"""
    
    list_display = [
        'id', 'user', 'amount', 'currency', 'payment_type', 
        'method', 'status', 'created_at', 'completed_at'
    ]
    list_filter = [
        'payment_type', 'method', 'status', 'currency', 'created_at'
    ]
    search_fields = [
        'user__email', 'transaction_id', 'stripe_payment_intent_id',
        'paypal_order_id', 'mpesa_checkout_request_id'
    ]
    readonly_fields = ['created_at', 'updated_at', 'completed_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'property', 'booking', 'amount', 'currency', 'payment_type')
        }),
        ('Payment Details', {
            'fields': ('method', 'status', 'transaction_id')
        }),
        ('Gateway References', {
            'fields': ('stripe_payment_intent_id', 'paypal_order_id', 'mpesa_checkout_request_id'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('metadata',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'completed_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    """Transaction admin"""
    
    list_display = [
        'id', 'wallet', 'type', 'amount', 'balance_after', 
        'reference_payment', 'created_at'
    ]
    list_filter = ['type', 'created_at']
    search_fields = ['wallet__user__email', 'description']
    readonly_fields = ['created_at']
    ordering = ['-created_at']

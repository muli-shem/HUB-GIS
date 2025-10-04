from django.db import models
from accounts.models import User, Wallet
from properties.models import Property, Booking


class Payment(models.Model):
    """Payment transactions"""
    
    class PaymentType(models.TextChoices):
        ADVERTISING = 'advertising', 'Advertising'
        FEATURED = 'featured', 'Featured Listing'
        BOOKING_FEE = 'booking_fee', 'Booking Fee'
        COMMISSION = 'commission', 'Commission'
    
    class Method(models.TextChoices):
        STRIPE = 'stripe', 'Stripe'
        PAYPAL = 'paypal', 'PayPal'
        MPESA = 'mpesa', 'M-Pesa'
        WALLET = 'wallet', 'Wallet'
    
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PROCESSING = 'processing', 'Processing'
        COMPLETED = 'completed', 'Completed'
        FAILED = 'failed', 'Failed'
        CANCELLED = 'cancelled', 'Cancelled'
        REFUNDED = 'refunded', 'Refunded'
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments')
    property = models.ForeignKey(Property, on_delete=models.SET_NULL, null=True, blank=True)
    booking = models.ForeignKey(Booking, on_delete=models.SET_NULL, null=True, blank=True)
    
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='USD')
    payment_type = models.CharField(max_length=15, choices=PaymentType.choices)
    method = models.CharField(max_length=10, choices=Method.choices)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    
    # External transaction references
    transaction_id = models.CharField(max_length=200, blank=True)
    stripe_payment_intent_id = models.CharField(max_length=200, blank=True)
    paypal_order_id = models.CharField(max_length=200, blank=True)
    mpesa_checkout_request_id = models.CharField(max_length=200, blank=True)
    
    # Metadata
    metadata = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'payments'
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['property']),
            models.Index(fields=['status']),
            models.Index(fields=['payment_type']),
            models.Index(fields=['method']),
            models.Index(fields=['transaction_id']),
            models.Index(fields=['created_at']),
        ]
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Payment: {self.amount} {self.currency} - {self.status}"


class Transaction(models.Model):
    """Wallet transactions"""
    
    class Type(models.TextChoices):
        CREDIT = 'credit', 'Credit'
        DEBIT = 'debit', 'Debit'
    
    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name='transactions')
    type = models.CharField(max_length=6, choices=Type.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    balance_before = models.DecimalField(max_digits=12, decimal_places=2)
    balance_after = models.DecimalField(max_digits=12, decimal_places=2)
    reference_payment = models.ForeignKey(Payment, on_delete=models.SET_NULL, null=True, blank=True)
    description = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'transactions'
        indexes = [
            models.Index(fields=['wallet']),
            models.Index(fields=['type']),
            models.Index(fields=['reference_payment']),
            models.Index(fields=['created_at']),
        ]
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.type}: {self.amount} - {self.wallet.user.email}"

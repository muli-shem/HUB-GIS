from django.db import models
from accounts.models import User


class Notification(models.Model):
    """User notifications"""
    
    class Type(models.TextChoices):
        PROPERTY_APPROVED = 'property_approved', 'Property Approved'
        PROPERTY_REJECTED = 'property_rejected', 'Property Rejected'
        BOOKING_CONFIRMED = 'booking_confirmed', 'Booking Confirmed'
        BOOKING_CANCELLED = 'booking_cancelled', 'Booking Cancelled'
        MESSAGE_RECEIVED = 'message_received', 'Message Received'
        PAYMENT_COMPLETED = 'payment_completed', 'Payment Completed'
        COMMISSION_PAID = 'commission_paid', 'Commission Paid'
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    type = models.CharField(max_length=20, choices=Type.choices)
    message = models.CharField(max_length=255)
    payload = models.JSONField(default=dict, blank=True)  # Additional data
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'notifications'
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['type']),
            models.Index(fields=['is_read']),
            models.Index(fields=['created_at']),
        ]
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Notification for {self.user.email}: {self.message}"

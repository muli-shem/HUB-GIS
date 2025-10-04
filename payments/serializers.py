from rest_framework import serializers
from decimal import Decimal
from .models import Payment, Transaction
from accounts.models import Wallet
from properties.models import Property, Booking


class PaymentSerializer(serializers.ModelSerializer):
    """Serializer for payment transactions"""
    
    property_title = serializers.CharField(source='property.title', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)
    
    class Meta:
        model = Payment
        fields = [
            'id', 'user', 'user_email', 'property', 'property_title', 'booking',
            'amount', 'currency', 'payment_type', 'method', 'status',
            'transaction_id', 'metadata', 'created_at', 'updated_at', 'completed_at'
        ]
        read_only_fields = [
            'id', 'user', 'status', 'transaction_id', 'created_at', 
            'updated_at', 'completed_at'
        ]
    
    def validate_amount(self, value):
        """Validate payment amount"""
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than 0")
        if value > Decimal('1000000'):
            raise serializers.ValidationError("Amount exceeds maximum limit")
        return value


class StripePaymentSerializer(serializers.Serializer):
    """Serializer for Stripe payment creation"""
    
    property_id = serializers.IntegerField(required=False)
    booking_id = serializers.IntegerField(required=False)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    currency = serializers.CharField(max_length=3, default='USD')
    payment_type = serializers.ChoiceField(choices=Payment.PaymentType.choices)
    success_url = serializers.URLField()
    cancel_url = serializers.URLField()
    
    def validate(self, attrs):
        """Validate Stripe payment data"""
        payment_type = attrs.get('payment_type')
        property_id = attrs.get('property_id')
        booking_id = attrs.get('booking_id')
        
        # Validate required fields based on payment type
        if payment_type in ['advertising', 'featured'] and not property_id:
            raise serializers.ValidationError("Property ID is required for property-related payments")
        
        if payment_type == 'booking_fee' and not booking_id:
            raise serializers.ValidationError("Booking ID is required for booking fee payments")
        
        # Validate property exists
        if property_id:
            try:
                from properties.models import Property
                Property.objects.get(id=property_id)
            except Property.DoesNotExist:
                raise serializers.ValidationError("Property not found")
        
        # Validate booking exists
        if booking_id:
            try:
                Booking.objects.get(id=booking_id)
            except Booking.DoesNotExist:
                raise serializers.ValidationError("Booking not found")
        
        return attrs


class PayPalPaymentSerializer(serializers.Serializer):
    """Serializer for PayPal payment creation"""
    
    property_id = serializers.IntegerField(required=False)
    booking_id = serializers.IntegerField(required=False)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    currency = serializers.CharField(max_length=3, default='USD')
    payment_type = serializers.ChoiceField(choices=Payment.PaymentType.choices)
    return_url = serializers.URLField()
    cancel_url = serializers.URLField()
    
    def validate(self, attrs):
        """Validate PayPal payment data"""
        # Similar validation as Stripe
        payment_type = attrs.get('payment_type')
        property_id = attrs.get('property_id')
        booking_id = attrs.get('booking_id')
        
        if payment_type in ['advertising', 'featured'] and not property_id:
            raise serializers.ValidationError("Property ID is required for property-related payments")
        
        if payment_type == 'booking_fee' and not booking_id:
            raise serializers.ValidationError("Booking ID is required for booking fee payments")
        
        return attrs


class MPesaPaymentSerializer(serializers.Serializer):
    """Serializer for M-Pesa STK Push payment"""
    
    property_id = serializers.IntegerField(required=False)
    booking_id = serializers.IntegerField(required=False)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    phone_number = serializers.CharField(max_length=15)
    payment_type = serializers.ChoiceField(choices=Payment.PaymentType.choices)
    
    def validate_phone_number(self, value):
        """Validate M-Pesa phone number format"""
        import re
        # Kenyan phone number format
        if not re.match(r'^254[0-9]{9}$', value):
            raise serializers.ValidationError("Invalid phone number format. Use 254XXXXXXXXX")
        return value
    
    def validate_amount(self, value):
        """Validate M-Pesa amount limits"""
        if value < Decimal('1'):
            raise serializers.ValidationError("Minimum amount is 1 KES")
        if value > Decimal('70000'):
            raise serializers.ValidationError("Maximum amount is 70,000 KES")
        return value


class WalletSerializer(serializers.ModelSerializer):
    """Serializer for wallet information"""
    
    user_email = serializers.CharField(source='user.email', read_only=True)
    
    class Meta:
        model = Wallet
        fields = ['id', 'user', 'user_email', 'balance', 'currency', 'created_at', 'updated_at']
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']


class TransactionSerializer(serializers.ModelSerializer):
    """Serializer for wallet transactions"""
    
    wallet_user = serializers.CharField(source='wallet.user.email', read_only=True)
    
    class Meta:
        model = Transaction
        fields = [
            'id', 'wallet', 'wallet_user', 'type', 'amount', 'balance_before',
            'balance_after', 'reference_payment', 'description', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class WalletPaymentSerializer(serializers.Serializer):
    """Serializer for wallet payments"""
    
    property_id = serializers.IntegerField(required=False)
    booking_id = serializers.IntegerField(required=False)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    payment_type = serializers.ChoiceField(choices=Payment.PaymentType.choices)
    
    def validate(self, attrs):
        """Validate wallet payment"""
        user = self.context['request'].user
        amount = attrs['amount']
        
        # Check wallet balance
        try:
            wallet = user.wallet
            if wallet.balance < amount:
                raise serializers.ValidationError("Insufficient wallet balance")
        except Wallet.DoesNotExist:
            raise serializers.ValidationError("Wallet not found")
        
        return attrs

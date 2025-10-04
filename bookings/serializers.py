from rest_framework import serializers
from django.utils import timezone
from datetime import timedelta
from properties.models import Booking, Contract, Commission
from properties.serializers import PropertyListSerializer
from accounts.serializers import UserSerializer


class BookingSerializer(serializers.ModelSerializer):
    property_details = PropertyListSerializer(source='property', read_only=True)
    user_details = UserSerializer(source='user', read_only=True)
    
    class Meta:
        model = Booking
        fields = [
            'id', 'property', 'property_details', 'user', 'user_details',
            'scheduled_datetime', 'note', 'status', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate_scheduled_datetime(self, value):
        """Ensure booking is at least 1 hour in the future"""
        if value <= timezone.now() + timedelta(hours=1):
            raise serializers.ValidationError(
                "Booking must be scheduled at least 1 hour in advance"
            )
        return value
    
    def validate(self, attrs):
        """Check for conflicting bookings"""
        property_obj = attrs.get('property')
        scheduled_datetime = attrs.get('scheduled_datetime')
        
        if property_obj and scheduled_datetime:
            # Check for existing bookings within 1 hour window
            start_time = scheduled_datetime - timedelta(minutes=30)
            end_time = scheduled_datetime + timedelta(minutes=30)
            
            existing_booking = Booking.objects.filter(
                property=property_obj,
                scheduled_datetime__range=(start_time, end_time),
                status__in=['pending', 'confirmed']
            ).exclude(id=self.instance.id if self.instance else None)
            
            if existing_booking.exists():
                raise serializers.ValidationError(
                    "There is already a booking scheduled around this time"
                )
        
        return attrs


class BookingCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = ['property', 'scheduled_datetime', 'note']
    
    def validate_scheduled_datetime(self, value):
        """Ensure booking is at least 1 hour in the future"""
        if value <= timezone.now() + timedelta(hours=1):
            raise serializers.ValidationError(
                "Booking must be scheduled at least 1 hour in advance"
            )
        return value


class ContractSerializer(serializers.ModelSerializer):
    property_details = PropertyListSerializer(source='property', read_only=True)
    agent_details = UserSerializer(source='agent', read_only=True)
    seller_details = UserSerializer(source='seller', read_only=True)
    
    class Meta:
        model = Contract
        fields = [
            'id', 'property', 'property_details', 'agent', 'agent_details',
            'seller', 'seller_details', 'commission_rate', 'terms',
            'status', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate_commission_rate(self, value):
        """Ensure commission rate is reasonable"""
        if value < 0 or value > 50:
            raise serializers.ValidationError(
                "Commission rate must be between 0% and 50%"
            )
        return value
    
    def validate(self, attrs):
        """Ensure agent and seller are different users"""
        agent = attrs.get('agent')
        seller = attrs.get('seller')
        
        if agent and seller and agent == seller:
            raise serializers.ValidationError(
                "Agent and seller cannot be the same person"
            )
        
        return attrs


class ContractCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contract
        fields = ['property', 'agent', 'seller', 'commission_rate', 'terms']
    
    def validate_commission_rate(self, value):
        """Ensure commission rate is reasonable"""
        if value < 0 or value > 50:
            raise serializers.ValidationError(
                "Commission rate must be between 0% and 50%"
            )
        return value


class CommissionSerializer(serializers.ModelSerializer):
    contract_details = ContractSerializer(source='contract', read_only=True)
    
    class Meta:
        model = Commission
        fields = [
            'id', 'contract', 'contract_details', 'amount', 'currency',
            'status', 'paid_at', 'created_at'
        ]
        read_only_fields = ['id', 'created_at', 'paid_at']
    
    def validate_amount(self, value):
        """Ensure commission amount is positive"""
        if value <= 0:
            raise serializers.ValidationError(
                "Commission amount must be positive"
            )
        return value


class CommissionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Commission
        fields = ['contract', 'amount', 'currency']
    
    def validate_amount(self, value):
        """Ensure commission amount is positive"""
        if value <= 0:
            raise serializers.ValidationError(
                "Commission amount must be positive"
            )
        return value

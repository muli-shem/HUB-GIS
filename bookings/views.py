from rest_framework import generics, status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from properties.models import Booking, Contract, Commission, Property
from .serializers import (
    BookingSerializer, BookingCreateSerializer,
    ContractSerializer, ContractCreateSerializer,
    CommissionSerializer, CommissionCreateSerializer
)
from accounts.permissions import IsOwnerOrReadOnly


class BookingListCreateView(generics.ListCreateAPIView):
    """List and create property bookings"""
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status', 'property']
    search_fields = ['property__title', 'note']
    ordering_fields = ['scheduled_datetime', 'created_at']
    ordering = ['-created_at']
    
    def get_queryset(self):
        user = self.request.user
        if user.role == 'admin':
            return Booking.objects.select_related('property', 'user').all()
        elif user.role in ['agent', 'seller']:
            # Agents and sellers can see bookings for their properties
            return Booking.objects.select_related('property', 'user').filter(
                Q(property__owner=user) | Q(property__agency__agents=user)
            )
        else:
            # Buyers can only see their own bookings
            return Booking.objects.select_related('property', 'user').filter(user=user)
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return BookingCreateSerializer
        return BookingSerializer
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class BookingDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a booking"""
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]
    
    def get_queryset(self):
        user = self.request.user
        if user.role == 'admin':
            return Booking.objects.select_related('property', 'user').all()
        elif user.role in ['agent', 'seller']:
            # Agents and sellers can manage bookings for their properties
            return Booking.objects.select_related('property', 'user').filter(
                Q(property__owner=user) | Q(property__agency__agents=user) | Q(user=user)
            )
        else:
            # Buyers can only manage their own bookings
            return Booking.objects.select_related('property', 'user').filter(user=user)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def confirm_booking(request, booking_id):
    """Confirm a booking (property owner/agent only)"""
    booking = get_object_or_404(Booking, id=booking_id)
    
    # Check permissions
    user = request.user
    if not (user.role == 'admin' or 
            booking.property.owner == user or 
            (booking.property.agency and user in booking.property.agency.agents.all())):
        return Response(
            {'error': 'You do not have permission to confirm this booking'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    if booking.status != 'pending':
        return Response(
            {'error': 'Only pending bookings can be confirmed'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    booking.status = 'confirmed'
    booking.save()
    
    serializer = BookingSerializer(booking)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def decline_booking(request, booking_id):
    """Decline a booking (property owner/agent only)"""
    booking = get_object_or_404(Booking, id=booking_id)
    
    # Check permissions
    user = request.user
    if not (user.role == 'admin' or 
            booking.property.owner == user or 
            (booking.property.agency and user in booking.property.agency.agents.all())):
        return Response(
            {'error': 'You do not have permission to decline this booking'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    if booking.status != 'pending':
        return Response(
            {'error': 'Only pending bookings can be declined'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    booking.status = 'declined'
    booking.save()
    
    serializer = BookingSerializer(booking)
    return Response(serializer.data)


class ContractListCreateView(generics.ListCreateAPIView):
    """List and create commission contracts"""
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status', 'property', 'agent', 'seller']
    search_fields = ['property__title', 'terms']
    ordering_fields = ['commission_rate', 'created_at']
    ordering = ['-created_at']
    
    def get_queryset(self):
        user = self.request.user
        if user.role == 'admin':
            return Contract.objects.select_related('property', 'agent', 'seller').all()
        else:
            # Users can see contracts where they are agent or seller
            return Contract.objects.select_related('property', 'agent', 'seller').filter(
                Q(agent=user) | Q(seller=user)
            )
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ContractCreateSerializer
        return ContractSerializer


class ContractDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a contract"""
    serializer_class = ContractSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if user.role == 'admin':
            return Contract.objects.select_related('property', 'agent', 'seller').all()
        else:
            # Users can manage contracts where they are agent or seller
            return Contract.objects.select_related('property', 'agent', 'seller').filter(
                Q(agent=user) | Q(seller=user)
            )


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def activate_contract(request, contract_id):
    """Activate a contract (seller only)"""
    contract = get_object_or_404(Contract, id=contract_id)
    
    # Only seller can activate contract
    if contract.seller != request.user and request.user.role != 'admin':
        return Response(
            {'error': 'Only the seller can activate this contract'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    if contract.status != 'draft':
        return Response(
            {'error': 'Only draft contracts can be activated'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    contract.status = 'active'
    contract.save()
    
    serializer = ContractSerializer(contract)
    return Response(serializer.data)


class CommissionListCreateView(generics.ListCreateAPIView):
    """List and create commissions"""
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status', 'contract', 'currency']
    ordering_fields = ['amount', 'created_at']
    ordering = ['-created_at']
    
    def get_queryset(self):
        user = self.request.user
        if user.role == 'admin':
            return Commission.objects.select_related('contract').all()
        else:
            # Users can see commissions for contracts they're involved in
            return Commission.objects.select_related('contract').filter(
                Q(contract__agent=user) | Q(contract__seller=user)
            )
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return CommissionCreateSerializer
        return CommissionSerializer


class CommissionDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete a commission"""
    serializer_class = CommissionSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if user.role == 'admin':
            return Commission.objects.select_related('contract').all()
        else:
            # Users can manage commissions for contracts they're involved in
            return Commission.objects.select_related('contract').filter(
                Q(contract__agent=user) | Q(contract__seller=user)
            )


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def mark_commission_paid(request, commission_id):
    """Mark commission as paid (admin only)"""
    commission = get_object_or_404(Commission, id=commission_id)
    
    # Only admin can mark commissions as paid
    if request.user.role != 'admin':
        return Response(
            {'error': 'Only administrators can mark commissions as paid'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    if commission.status != 'pending':
        return Response(
            {'error': 'Only pending commissions can be marked as paid'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    commission.status = 'paid'
    commission.paid_at = timezone.now()
    commission.save()
    
    serializer = CommissionSerializer(commission)
    return Response(serializer.data)

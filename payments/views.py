from rest_framework import generics, status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from drf_spectacular.utils import extend_schema
import stripe
import paypalrestsdk
import requests
import json
import base64
from datetime import datetime
from .models import Payment, Transaction
from .serializers import (
    PaymentSerializer, StripePaymentSerializer, PayPalPaymentSerializer,
    MPesaPaymentSerializer, WalletSerializer, TransactionSerializer,
    WalletPaymentSerializer
)
from accounts.models import Wallet
from properties.models import Property
from notifications.models import Notification

# Configure payment gateways
stripe.api_key = settings.STRIPE_SECRET_KEY

paypalrestsdk.configure({
    "mode": settings.PAYPAL_MODE,
    "client_id": settings.PAYPAL_CLIENT_ID,
    "client_secret": settings.PAYPAL_CLIENT_SECRET
})


class StripeCheckoutView(APIView):
    """Create Stripe checkout session"""
    
    permission_classes = [permissions.IsAuthenticated]
    
    @extend_schema(
        summary="Create Stripe checkout session",
        description="Create a Stripe checkout session for payment",
        request=StripePaymentSerializer,
        responses={200: {"checkout_url": "string", "payment_id": "integer"}}
    )
    def post(self, request):
        serializer = StripePaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            # Create payment record
            payment_data = {
                'user': request.user,
                'amount': serializer.validated_data['amount'],
                'currency': serializer.validated_data['currency'],
                'payment_type': serializer.validated_data['payment_type'],
                'method': Payment.Method.STRIPE,
                'status': Payment.Status.PENDING
            }
            
            if serializer.validated_data.get('property_id'):
                payment_data['property_id'] = serializer.validated_data['property_id']
            
            if serializer.validated_data.get('booking_id'):
                payment_data['booking_id'] = serializer.validated_data['booking_id']
            
            payment = Payment.objects.create(**payment_data)
            
            # Create Stripe checkout session
            checkout_session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=[{
                    'price_data': {
                        'currency': serializer.validated_data['currency'].lower(),
                        'product_data': {
                            'name': f"EstateHub - {payment.get_payment_type_display()}",
                        },
                        'unit_amount': int(serializer.validated_data['amount'] * 100),  # Convert to cents
                    },
                    'quantity': 1,
                }],
                mode='payment',
                success_url=serializer.validated_data['success_url'],
                cancel_url=serializer.validated_data['cancel_url'],
                metadata={
                    'payment_id': payment.id,
                    'user_id': request.user.id,
                }
            )
            
            # Update payment with Stripe session ID
            payment.stripe_payment_intent_id = checkout_session.id
            payment.save()
            
            return Response({
                'checkout_url': checkout_session.url,
                'payment_id': payment.id
            })
            
        except stripe.error.StripeError as e:
            return Response(
                {'error': f'Stripe error: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': f'Payment creation failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class PayPalCreateOrderView(APIView):
    """Create PayPal order"""
    
    permission_classes = [permissions.IsAuthenticated]
    
    @extend_schema(
        summary="Create PayPal order",
        description="Create a PayPal order for payment",
        request=PayPalPaymentSerializer,
        responses={200: {"order_id": "string", "approval_url": "string", "payment_id": "integer"}}
    )
    def post(self, request):
        serializer = PayPalPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            # Create payment record
            payment_data = {
                'user': request.user,
                'amount': serializer.validated_data['amount'],
                'currency': serializer.validated_data['currency'],
                'payment_type': serializer.validated_data['payment_type'],
                'method': Payment.Method.PAYPAL,
                'status': Payment.Status.PENDING
            }
            
            if serializer.validated_data.get('property_id'):
                payment_data['property_id'] = serializer.validated_data['property_id']
            
            if serializer.validated_data.get('booking_id'):
                payment_data['booking_id'] = serializer.validated_data['booking_id']
            
            payment = Payment.objects.create(**payment_data)
            
            # Create PayPal order
            paypal_payment = paypalrestsdk.Payment({
                "intent": "sale",
                "payer": {"payment_method": "paypal"},
                "redirect_urls": {
                    "return_url": serializer.validated_data['return_url'],
                    "cancel_url": serializer.validated_data['cancel_url']
                },
                "transactions": [{
                    "item_list": {
                        "items": [{
                            "name": f"EstateHub - {payment.get_payment_type_display()}",
                            "sku": f"payment_{payment.id}",
                            "price": str(serializer.validated_data['amount']),
                            "currency": serializer.validated_data['currency'],
                            "quantity": 1
                        }]
                    },
                    "amount": {
                        "total": str(serializer.validated_data['amount']),
                        "currency": serializer.validated_data['currency']
                    },
                    "description": f"EstateHub payment for {payment.get_payment_type_display()}"
                }]
            })
            
            if paypal_payment.create():
                # Update payment with PayPal order ID
                payment.paypal_order_id = paypal_payment.id
                payment.save()
                
                # Get approval URL
                approval_url = None
                for link in paypal_payment.links:
                    if link.rel == "approval_url":
                        approval_url = link.href
                        break
                
                return Response({
                    'order_id': paypal_payment.id,
                    'approval_url': approval_url,
                    'payment_id': payment.id
                })
            else:
                return Response(
                    {'error': f'PayPal error: {paypal_payment.error}'},
                    status=status.HTTP_400_BAD_REQUEST
                )
                
        except Exception as e:
            return Response(
                {'error': f'Payment creation failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class MPesaSTKPushView(APIView):
    """Initiate M-Pesa STK Push"""
    
    permission_classes = [permissions.IsAuthenticated]
    
    @extend_schema(
        summary="Initiate M-Pesa STK Push",
        description="Initiate M-Pesa STK Push payment",
        request=MPesaPaymentSerializer,
        responses={200: {"checkout_request_id": "string", "payment_id": "integer"}}
    )
    def post(self, request):
        serializer = MPesaPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            # Create payment record
            payment_data = {
                'user': request.user,
                'amount': serializer.validated_data['amount'],
                'currency': 'KES',  # M-Pesa is KES only
                'payment_type': serializer.validated_data['payment_type'],
                'method': Payment.Method.MPESA,
                'status': Payment.Status.PENDING
            }
            
            if serializer.validated_data.get('property_id'):
                payment_data['property_id'] = serializer.validated_data['property_id']
            
            if serializer.validated_data.get('booking_id'):
                payment_data['booking_id'] = serializer.validated_data['booking_id']
            
            payment = Payment.objects.create(**payment_data)
            
            # Get M-Pesa access token
            access_token = self.get_mpesa_access_token()
            
            if not access_token:
                return Response(
                    {'error': 'Failed to get M-Pesa access token'},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            
            # Initiate STK Push
            stk_response = self.initiate_stk_push(
                access_token,
                serializer.validated_data['phone_number'],
                serializer.validated_data['amount'],
                payment.id
            )
            
            if stk_response.get('ResponseCode') == '0':
                # Update payment with checkout request ID
                payment.mpesa_checkout_request_id = stk_response.get('CheckoutRequestID')
                payment.save()
                
                return Response({
                    'checkout_request_id': stk_response.get('CheckoutRequestID'),
                    'payment_id': payment.id,
                    'message': 'STK Push initiated. Please check your phone.'
                })
            else:
                return Response(
                    {'error': f'M-Pesa error: {stk_response.get("errorMessage", "Unknown error")}'},
                    status=status.HTTP_400_BAD_REQUEST
                )
                
        except Exception as e:
            return Response(
                {'error': f'Payment creation failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def get_mpesa_access_token(self):
        """Get M-Pesa access token"""
        try:
            consumer_key = settings.MPESA_CONSUMER_KEY
            consumer_secret = settings.MPESA_CONSUMER_SECRET
            
            api_url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"
            
            r = requests.get(api_url, auth=(consumer_key, consumer_secret))
            
            if r.status_code == 200:
                return r.json().get('access_token')
            return None
            
        except Exception:
            return None
    
    def initiate_stk_push(self, access_token, phone_number, amount, payment_id):
        """Initiate M-Pesa STK Push"""
        try:
            api_url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
            
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json"
            }
            
            timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
            shortcode = settings.MPESA_SHORTCODE
            passkey = settings.MPESA_PASSKEY
            
            password = base64.b64encode(f"{shortcode}{passkey}{timestamp}".encode()).decode('utf-8')
            
            payload = {
                "BusinessShortCode": shortcode,
                "Password": password,
                "Timestamp": timestamp,
                "TransactionType": "CustomerPayBillOnline",
                "Amount": int(amount),
                "PartyA": phone_number,
                "PartyB": shortcode,
                "PhoneNumber": phone_number,
                "CallBackURL": f"{settings.BACKEND_URL}/api/v1/payments/webhooks/mpesa/",
                "AccountReference": f"EstateHub-{payment_id}",
                "TransactionDesc": "EstateHub Payment"
            }
            
            response = requests.post(api_url, json=payload, headers=headers)
            return response.json()
            
        except Exception as e:
            return {"ResponseCode": "1", "errorMessage": str(e)}


class WalletPaymentView(APIView):
    """Process wallet payment"""
    
    permission_classes = [permissions.IsAuthenticated]
    
    @extend_schema(
        summary="Process wallet payment",
        description="Pay using wallet balance",
        request=WalletPaymentSerializer,
        responses={200: PaymentSerializer}
    )
    def post(self, request):
        serializer = WalletPaymentSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        
        try:
            with transaction.atomic():
                # Create payment record
                payment_data = {
                    'user': request.user,
                    'amount': serializer.validated_data['amount'],
                    'currency': request.user.wallet.currency,
                    'payment_type': serializer.validated_data['payment_type'],
                    'method': Payment.Method.WALLET,
                    'status': Payment.Status.COMPLETED,
                    'completed_at': timezone.now()
                }
                
                if serializer.validated_data.get('property_id'):
                    payment_data['property_id'] = serializer.validated_data['property_id']
                
                if serializer.validated_data.get('booking_id'):
                    payment_data['booking_id'] = serializer.validated_data['booking_id']
                
                payment = Payment.objects.create(**payment_data)
                
                # Deduct from wallet
                wallet = request.user.wallet
                amount = serializer.validated_data['amount']
                
                # Create transaction record
                Transaction.objects.create(
                    wallet=wallet,
                    type=Transaction.Type.DEBIT,
                    amount=amount,
                    balance_before=wallet.balance,
                    balance_after=wallet.balance - amount,
                    reference_payment=payment,
                    description=f"Payment for {payment.get_payment_type_display()}"
                )
                
                # Update wallet balance
                wallet.balance -= amount
                wallet.save()
                
                # Process payment completion
                self.process_payment_completion(payment)
                
                return Response(PaymentSerializer(payment).data)
                
        except Exception as e:
            return Response(
                {'error': f'Wallet payment failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def process_payment_completion(self, payment):
        """Process payment completion actions"""
        if payment.property:
            if payment.payment_type in ['advertising', 'featured']:
                payment.property.is_paid = True
                if payment.payment_type == 'featured':
                    payment.property.is_featured = True
                payment.property.save()


class WalletView(generics.RetrieveAPIView):
    """Get wallet information"""
    
    serializer_class = WalletSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self):
        return self.request.user.wallet
    
    @extend_schema(
        summary="Get wallet information",
        description="Retrieve current user's wallet balance and details",
        responses={200: WalletSerializer}
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class WalletTransactionsView(generics.ListAPIView):
    """List wallet transactions"""
    
    serializer_class = TransactionSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Transaction.objects.filter(wallet=self.request.user.wallet).order_by('-created_at')
    
    @extend_schema(
        summary="List wallet transactions",
        description="Get paginated list of wallet transactions",
        responses={200: TransactionSerializer(many=True)}
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


# Webhook Views
@method_decorator(csrf_exempt, name='dispatch')
class StripeWebhookView(APIView):
    """Handle Stripe webhooks"""
    
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        payload = request.body
        sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
        endpoint_secret = settings.STRIPE_WEBHOOK_SECRET
        
        try:
            event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
        except ValueError:
            return Response({'error': 'Invalid payload'}, status=400)
        except stripe.error.SignatureVerificationError:
            return Response({'error': 'Invalid signature'}, status=400)
        
        # Handle the event
        if event['type'] == 'checkout.session.completed':
            session = event['data']['object']
            payment_id = session['metadata'].get('payment_id')
            
            if payment_id:
                try:
                    payment = Payment.objects.get(id=payment_id)
                    payment.status = Payment.Status.COMPLETED
                    payment.completed_at = timezone.now()
                    payment.transaction_id = session['payment_intent']
                    payment.save()
                    
                    # Process payment completion
                    self.process_payment_completion(payment)
                    
                except Payment.DoesNotExist:
                    pass
        
        return Response({'status': 'success'})
    
    def process_payment_completion(self, payment):
        """Process payment completion actions"""
        if payment.property:
            if payment.payment_type in ['advertising', 'featured']:
                payment.property.is_paid = True
                if payment.payment_type == 'featured':
                    payment.property.is_featured = True
                payment.property.save()
        
        # Send notification
        Notification.objects.create(
            user=payment.user,
            type=Notification.Type.PAYMENT_COMPLETED,
            message=f"Payment of {payment.amount} {payment.currency} completed successfully",
            payload={'payment_id': payment.id}
        )


@method_decorator(csrf_exempt, name='dispatch')
class PayPalWebhookView(APIView):
    """Handle PayPal webhooks"""
    
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        # PayPal webhook implementation would go here
        # This is a simplified version
        return Response({'status': 'success'})


@method_decorator(csrf_exempt, name='dispatch')
class MPesaWebhookView(APIView):
    """Handle M-Pesa webhooks"""
    
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        try:
            data = json.loads(request.body)
            
            # Extract callback data
            callback_data = data.get('Body', {}).get('stkCallback', {})
            result_code = callback_data.get('ResultCode')
            checkout_request_id = callback_data.get('CheckoutRequestID')
            
            if checkout_request_id:
                try:
                    payment = Payment.objects.get(mpesa_checkout_request_id=checkout_request_id)
                    
                    if result_code == 0:  # Success
                        payment.status = Payment.Status.COMPLETED
                        payment.completed_at = timezone.now()
                        
                        # Extract transaction ID from callback metadata
                        callback_metadata = callback_data.get('CallbackMetadata', {}).get('Item', [])
                        for item in callback_metadata:
                            if item.get('Name') == 'MpesaReceiptNumber':
                                payment.transaction_id = item.get('Value')
                                break
                        
                        payment.save()
                        
                        # Process payment completion
                        self.process_payment_completion(payment)
                        
                    else:  # Failed
                        payment.status = Payment.Status.FAILED
                        payment.save()
                        
                except Payment.DoesNotExist:
                    pass
            
            return Response({'ResultCode': 0, 'ResultDesc': 'Success'})
            
        except Exception as e:
            return Response({'ResultCode': 1, 'ResultDesc': str(e)})
    
    def process_payment_completion(self, payment):
        """Process payment completion actions"""
        if payment.property:
            if payment.payment_type in ['advertising', 'featured']:
                payment.property.is_paid = True
                if payment.payment_type == 'featured':
                    payment.property.is_featured = True
                payment.property.save()
        
        # Send notification
        Notification.objects.create(
            user=payment.user,
            type=Notification.Type.PAYMENT_COMPLETED,
            message=f"M-Pesa payment of {payment.amount} KES completed successfully",
            payload={'payment_id': payment.id}
        )

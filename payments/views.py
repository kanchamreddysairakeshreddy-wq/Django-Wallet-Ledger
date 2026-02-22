from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from rest_framework.throttling import UserRateThrottle
from django.contrib.auth.models import User
from .payment_service import PaymentService
from .query_service import QueryService
from .serializers import UserSerializer, TransactionSerializer
from .tasks import send_email_notification, log_analytics_event

class StandardPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100

class WalletBalanceView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        balance = QueryService.get_balance(request.user)
        return Response({'balance': balance, 'currency': 'INR'})

class DepositView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [UserRateThrottle]

    def post(self, request):
        amount = request.data.get('amount')
        reference_id = request.data.get('reference_id')
        idempotency_key = request.data.get('idempotency_key')

        if not amount:
            return Response({'error': 'Amount required'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            txn = PaymentService.deposit_funds(
                request.user, 
                float(amount), 
                reference_id,
                idempotency_key=idempotency_key
            )
            
            send_email_notification.delay(
                request.user.id, 
                "Deposit Successful", 
                f"You deposited {amount}"
            )
            
            return Response({'status': 'success', 'txn_id': txn.id})
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

class PaymentView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [UserRateThrottle]

    def post(self, request):
        amount = request.data.get('amount')
        idempotency_key = request.data.get('idempotency_key')

        if not amount or not idempotency_key:
            return Response({'error': 'Amount and Idempotency Key required'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            txn = PaymentService.process_payment(request.user, float(amount), idempotency_key)
            log_analytics_event.delay('PAYMENT_PROCESSED', {'user': request.user.id, 'amount': amount})
            return Response({'status': 'success', 'txn_id': txn.id})
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class UserListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        users = User.objects.exclude(id=request.user.id)
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)

class TransferView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [UserRateThrottle]

    def post(self, request):
        recipient_username = request.data.get('recipient')
        amount = request.data.get('amount')
        idempotency_key = request.data.get('idempotency_key')

        if not recipient_username or not amount or not idempotency_key:
            return Response({'error': 'Recipient, Amount and Idempotency Key required'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            txn = PaymentService.process_transfer(
                request.user, 
                recipient_username, 
                float(amount), 
                idempotency_key
            )
            
            log_analytics_event.delay('TRANSFER_PROCESSED', {'sender': request.user.id, 'recipient': recipient_username, 'amount': amount})
            return Response({'status': 'success', 'txn_id': txn.id})
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class TransactionHistoryView(APIView, StandardPagination):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from .models import Transaction
        qs = Transaction.objects.filter(wallet__user=request.user).order_by('-created_at')
        
        results = self.paginate_queryset(qs, request, view=self)
        if results is not None:
            serializer = TransactionSerializer(results, many=True)
            return self.get_paginated_response(serializer.data)

        return Response([])

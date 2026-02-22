from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Wallet, Transaction, PaymentIntent

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email']

class WalletSerializer(serializers.ModelSerializer):
    class Meta:
        model = Wallet
        fields = ['currency', 'updated_at'] # Removed balance as it is calculated dynamically

class TransactionSerializer(serializers.ModelSerializer):
    counterparty = UserSerializer(read_only=True)
    
    class Meta:
        model = Transaction
        fields = ['id', 'amount', 'type', 'status', 'reference_id', 'created_at', 'counterparty', 'idempotency_key']

class DepositSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)

class PaymentSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    idempotency_key = serializers.CharField(max_length=255)

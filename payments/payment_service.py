from django.db import transaction
from django.contrib.auth.models import User
from django.db.models import Sum
from django.core.cache import cache
from decimal import Decimal
from .models import Wallet, PaymentIntent, LedgerEntry, Transaction
import uuid

class LedgerService:
    @staticmethod
    def create_entry(transaction_group_id, account, amount, entry_type):
        return LedgerEntry.objects.create(
            transaction_group_id=transaction_group_id,
            account=account,
            amount=amount,
            type=entry_type
        )

    @staticmethod
    def record_transaction(transaction_group_id, debit_account, credit_account, amount):
        LedgerService.create_entry(transaction_group_id, debit_account, amount, 'DEBIT')
        LedgerService.create_entry(transaction_group_id, credit_account, amount, 'CREDIT')
    
    @staticmethod
    def get_wallet_balance(user_id):
        account = f'USER:{user_id}'
        credits = LedgerEntry.objects.filter(account=account, type='CREDIT').aggregate(Sum('amount'))['amount__sum'] or Decimal(0)
        debits = LedgerEntry.objects.filter(account=account, type='DEBIT').aggregate(Sum('amount'))['amount__sum'] or Decimal(0)
        return credits - debits

class PaymentService:
    @staticmethod
    @transaction.atomic
    def deposit_funds(user, amount, reference_id, idempotency_key=None):
        if idempotency_key:
             existing = Transaction.objects.filter(idempotency_key=idempotency_key).first()
             if existing:
                 return existing

        wallet = Wallet.objects.select_for_update().get(user=user)
        
        group_id = uuid.uuid4()
        LedgerService.record_transaction(
            group_id,
            debit_account='GL:BANK_ACCOUNT',
            credit_account=f'USER:{user.id}',
            amount=amount
        )

        cache.delete(f"wallet_balance_{user.id}")
        
        return Transaction.objects.create(
            wallet=wallet,
            amount=amount,
            type='DEPOSIT',
            status='SUCCESS',
            reference_id=reference_id,
            idempotency_key=idempotency_key
        )

    @staticmethod
    @transaction.atomic
    def process_payment(user, amount, idempotency_key):
        existing_txn = Transaction.objects.filter(idempotency_key=idempotency_key).first()
        if existing_txn:
             return existing_txn

        wallet = Wallet.objects.select_for_update().get(user=user)
        
        balance = LedgerService.get_wallet_balance(user.id)
        if balance < amount:
            raise ValueError(f"Insufficient funds. Available: {balance}")

        intent = PaymentIntent.objects.create(
            user=user,
            amount=amount,
            status='SUCCESS', 
            idempotency_key=idempotency_key
        )

        group_id = uuid.uuid4()
        LedgerService.record_transaction(
            group_id,
            debit_account=f'USER:{user.id}',
            credit_account='GL:MERCHANT_SETTLEMENT',
            amount=amount
        )

        cache.delete(f"wallet_balance_{user.id}")

        return Transaction.objects.create(
            wallet=wallet,
            amount=amount,
            type='PAYMENT',
            status='SUCCESS',
            reference_id=str(intent.id),
            idempotency_key=idempotency_key
        )

    @staticmethod
    @transaction.atomic
    def process_transfer(sender, recipient_username, amount, idempotency_key):
        existing_txn = Transaction.objects.filter(idempotency_key=idempotency_key, wallet__user=sender).first()
        if existing_txn:
             return existing_txn

        if sender.username == recipient_username:
            raise ValueError("Cannot transfer to self.")
            
        try:
            recipient = User.objects.get(username=recipient_username)
        except User.DoesNotExist:
            raise ValueError("Recipient not found.")

        # Lock both wallets to prevent deadlocks (simplified)
        sender_wallet = Wallet.objects.select_for_update().get(user=sender)
        recipient_wallet = Wallet.objects.select_for_update().get(user=recipient)

        sender_balance = LedgerService.get_wallet_balance(sender.id)
        if sender_balance < amount:
            raise ValueError(f"Insufficient funds. Available: {sender_balance}")

        group_id = uuid.uuid4()
        LedgerService.record_transaction(
            group_id,
            debit_account=f'USER:{sender.id}',
            credit_account=f'USER:{recipient.id}',
            amount=amount
        )

        cache.delete(f"wallet_balance_{sender.id}")
        cache.delete(f"wallet_balance_{recipient.id}")

        sender_txn = Transaction.objects.create(
            wallet=sender_wallet,
            amount=amount,
            type='TRANSFER_OUT',
            status='SUCCESS',
            counterparty=recipient,
            reference_id=f"TO:{recipient.username}:{group_id}",
            idempotency_key=idempotency_key
        )
        
        Transaction.objects.create(
            wallet=recipient_wallet,
            amount=amount,
            type='TRANSFER_IN',
            status='SUCCESS',
            counterparty=sender,
            reference_id=f"FROM:{sender.username}:{group_id}",
            idempotency_key=None 
        )
        
        return sender_txn

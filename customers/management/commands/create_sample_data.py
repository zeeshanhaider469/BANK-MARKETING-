# customers/management/commands/create_sample_data.py
# Create this file: customers/management/commands/create_sample_data.py

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from customers.models import (
    Customer, Transaction, AccountBalance, CreditCard, 
    Loan, Deposit, Notification
)


class Command(BaseCommand):
    help = 'Create sample data for testing'

    def handle(self, *args, **kwargs):
        self.stdout.write('Creating sample data...')

        # Get or create a test customer
        customer, created = Customer.objects.get_or_create(
            email='testcustomer@example.com',
            defaults={
                'first_name': 'John',
                'last_name': 'Doe',
                'phone': '0300-1234567',
                'age': 30,
                'job': 'Software Engineer',
                'marital_status': 'Single',
                'education': 'Bachelor',
                'city': 'Lahore',
                'country': 'Pakistan',
                'is_active': True,
                'email_verified': True,
            }
        )
        
        if created:
            customer.set_password('Test@123')
            customer.save()
            self.stdout.write(self.style.SUCCESS(f'Created customer: {customer.email}'))
        else:
            self.stdout.write(self.style.WARNING(f'Customer already exists: {customer.email}'))

        # Create or update account balance
        account_balance, created = AccountBalance.objects.get_or_create(
            customer=customer,
            defaults={
                'current_balance': 125450.00,
                'available_balance': 125450.00
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('Created account balance'))

        # Create sample transactions
        transactions_data = [
            {
                'transaction_type': 'credit',
                'category': 'salary',
                'amount': 50000.00,
                'description': 'Salary Deposit - December 2024',
            },
            {
                'transaction_type': 'debit',
                'category': 'bill_payment',
                'amount': 3500.00,
                'description': 'Electricity Bill Payment',
            },
            {
                'transaction_type': 'debit',
                'category': 'online_shopping',
                'amount': 8500.00,
                'description': 'Online Shopping - Daraz.pk',
            },
            {
                'transaction_type': 'debit',
                'category': 'mobile_recharge',
                'amount': 500.00,
                'description': 'Mobile Recharge - Jazz',
            },
            {
                'transaction_type': 'credit',
                'category': 'transfer_in',
                'amount': 15000.00,
                'description': 'Transfer from Ali Khan',
            },
            {
                'transaction_type': 'debit',
                'category': 'atm_withdrawal',
                'amount': 5000.00,
                'description': 'ATM Withdrawal',
            },
        ]

        for i, trans_data in enumerate(transactions_data):
            created_at = timezone.now() - timedelta(days=len(transactions_data) - i)
            Transaction.objects.get_or_create(
                customer=customer,
                description=trans_data['description'],
                defaults={
                    **trans_data,
                    'balance_after': account_balance.current_balance,
                    'created_at': created_at,
                }
            )
        
        self.stdout.write(self.style.SUCCESS(f'Created {len(transactions_data)} transactions'))

        # Create credit card
        if not CreditCard.objects.filter(customer=customer).exists():
            CreditCard.objects.create(
                customer=customer,
                card_number='4532123456789012',
                card_type='platinum',
                card_holder_name=customer.get_full_name(),
                expiry_date=timezone.now().date() + timedelta(days=1095),  # 3 years
                credit_limit=200000.00,
                available_credit=180000.00,
                status='active'
            )
            customer.has_credit_card = True
            customer.save()
            self.stdout.write(self.style.SUCCESS('Created credit card'))

        # Create loan
        if not Loan.objects.filter(customer=customer).exists():
            Loan.objects.create(
                customer=customer,
                loan_type='personal',
                loan_amount=500000.00,
                outstanding_amount=350000.00,
                interest_rate=12.5,
                monthly_payment=15000.00,
                tenure_months=36,
                start_date=timezone.now().date() - timedelta(days=180),
                end_date=timezone.now().date() + timedelta(days=900),
                status='active'
            )
            customer.has_loan = True
            customer.save()
            self.stdout.write(self.style.SUCCESS('Created loan'))

        # Create deposit
        if not Deposit.objects.filter(customer=customer).exists():
            Deposit.objects.create(
                customer=customer,
                deposit_type='fixed',
                principal_amount=50000.00,
                current_amount=52500.00,
                interest_rate=5.0,
                tenure_months=12,
                start_date=timezone.now().date() - timedelta(days=90),
                maturity_date=timezone.now().date() + timedelta(days=275),
                status='active'
            )
            customer.has_deposit = True
            customer.save()
            self.stdout.write(self.style.SUCCESS('Created deposit'))

        # Create notifications
        notifications_data = [
            {
                'notification_type': 'campaign',
                'title': 'New Campaign Available',
                'message': 'Special savings account with 5% interest rate. Apply now!',
                'icon': 'bi-megaphone',
            },
            {
                'notification_type': 'offer',
                'title': 'Credit Card Offer',
                'message': 'Apply for a credit card with zero annual fee for the first year.',
                'icon': 'bi-credit-card',
            },
            {
                'notification_type': 'security',
                'title': 'Security Alert',
                'message': 'Your account is secure. Enable 2FA for extra protection.',
                'icon': 'bi-shield-check',
            },
        ]

        for notif_data in notifications_data:
            Notification.objects.get_or_create(
                customer=customer,
                title=notif_data['title'],
                defaults=notif_data
            )
        
        self.stdout.write(self.style.SUCCESS(f'Created {len(notifications_data)} notifications'))
        
        self.stdout.write(self.style.SUCCESS('\n=== Sample Data Created Successfully ==='))
        self.stdout.write(self.style.SUCCESS(f'Email: testcustomer@example.com'))
        self.stdout.write(self.style.SUCCESS(f'Password: Test@123'))
        self.stdout.write(self.style.SUCCESS('You can now login with these credentials'))
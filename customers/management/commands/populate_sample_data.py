# customers/management/commands/populate_sample_data.py
"""
Create this file in: customers/management/commands/populate_sample_data.py

Directory structure:
customers/
    management/
        __init__.py
        commands/
            __init__.py
            populate_sample_data.py
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
import random
from customers.models import (
    Customer, 
    AccountBalance, 
    Transaction, 
    CreditCard, 
    Loan, 
    Deposit,
    Notification
)


class Command(BaseCommand):
    help = 'Populate database with sample data for testing'

    def add_arguments(self, parser):
        parser.add_argument(
            '--email',
            type=str,
            help='Email of the customer to add data for',
        )

    def handle(self, *args, **options):
        email = options.get('email')
        
        if not email:
            self.stdout.write(self.style.ERROR('Please provide customer email using --email'))
            return
        
        try:
            customer = Customer.objects.get(email=email)
        except Customer.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'Customer with email {email} does not exist'))
            return
        
        self.stdout.write(f'Adding sample data for {customer.get_full_name()}...')
        
        # 1. Create or Update Account Balance
        account_balance, created = AccountBalance.objects.get_or_create(
            customer=customer,
            defaults={
                'current_balance': Decimal('125450.00'),
                'available_balance': Decimal('125450.00')
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('✓ Account Balance created'))
        else:
            self.stdout.write(self.style.WARNING('✓ Account Balance already exists'))
        
        # 2. Create Sample Transactions
        if not Transaction.objects.filter(customer=customer).exists():
            transactions_data = [
                {
                    'transaction_type': 'credit',
                    'category': 'salary',
                    'amount': Decimal('85000.00'),
                    'description': 'Monthly Salary Deposit',
                    'days_ago': 5
                },
                {
                    'transaction_type': 'debit',
                    'category': 'bill_payment',
                    'amount': Decimal('3500.00'),
                    'description': 'Electricity Bill Payment',
                    'reference_number': 'ELEC123456',
                    'days_ago': 4
                },
                {
                    'transaction_type': 'debit',
                    'category': 'online_shopping',
                    'amount': Decimal('12500.00'),
                    'description': 'Online Shopping - Daraz.pk',
                    'days_ago': 3
                },
                {
                    'transaction_type': 'credit',
                    'category': 'transfer_in',
                    'amount': Decimal('25000.00'),
                    'description': 'Transfer from Ahmad Ali',
                    'days_ago': 2
                },
                {
                    'transaction_type': 'debit',
                    'category': 'mobile_recharge',
                    'amount': Decimal('500.00'),
                    'description': 'Mobile Recharge - Jazz',
                    'days_ago': 1
                },
                {
                    'transaction_type': 'debit',
                    'category': 'atm_withdrawal',
                    'amount': Decimal('10000.00'),
                    'description': 'ATM Withdrawal - Main Branch',
                    'days_ago': 1
                },
                {
                    'transaction_type': 'credit',
                    'category': 'interest',
                    'amount': Decimal('450.00'),
                    'description': 'Monthly Interest Credit',
                    'days_ago': 0
                },
            ]
            
            balance = account_balance.current_balance
            for txn_data in transactions_data:
                days_ago = txn_data.pop('days_ago')
                
                if txn_data['transaction_type'] == 'credit':
                    balance += txn_data['amount']
                else:
                    balance -= txn_data['amount']
                
                Transaction.objects.create(
                    customer=customer,
                    balance_after=balance,
                    created_at=timezone.now() - timedelta(days=days_ago),
                    **txn_data
                )
            
            self.stdout.write(self.style.SUCCESS(f'✓ Created {len(transactions_data)} sample transactions'))
        else:
            self.stdout.write(self.style.WARNING('✓ Transactions already exist'))
        
        # 3. Create Sample Credit Cards
        if not CreditCard.objects.filter(customer=customer).exists():
            credit_cards_data = [
                {
                    'card_number': '4532' + ''.join([str(random.randint(0, 9)) for _ in range(12)]),
                    'card_type': 'platinum',
                    'card_holder_name': customer.get_full_name().upper(),
                    'expiry_date': timezone.now().date() + timedelta(days=1095),  # 3 years
                    'credit_limit': Decimal('500000.00'),
                    'available_credit': Decimal('425000.00'),
                    'status': 'active'
                },
                {
                    'card_number': '5425' + ''.join([str(random.randint(0, 9)) for _ in range(12)]),
                    'card_type': 'gold',
                    'card_holder_name': customer.get_full_name().upper(),
                    'expiry_date': timezone.now().date() + timedelta(days=730),  # 2 years
                    'credit_limit': Decimal('300000.00'),
                    'available_credit': Decimal('280000.00'),
                    'status': 'active'
                }
            ]
            
            for card_data in credit_cards_data:
                CreditCard.objects.create(customer=customer, **card_data)
            
            # Update customer flag
            customer.has_credit_card = True
            customer.save(update_fields=['has_credit_card'])
            
            self.stdout.write(self.style.SUCCESS(f'✓ Created {len(credit_cards_data)} credit cards'))
        else:
            self.stdout.write(self.style.WARNING('✓ Credit cards already exist'))
        
        # 4. Create Sample Loans
        if not Loan.objects.filter(customer=customer).exists():
            loans_data = [
                {
                    'loan_type': 'personal',
                    'loan_amount': Decimal('500000.00'),
                    'outstanding_amount': Decimal('325000.00'),
                    'interest_rate': Decimal('12.50'),
                    'monthly_payment': Decimal('15500.00'),
                    'tenure_months': 36,
                    'start_date': timezone.now().date() - timedelta(days=365),
                    'end_date': timezone.now().date() + timedelta(days=730),
                    'status': 'active'
                },
                {
                    'loan_type': 'car',
                    'loan_amount': Decimal('1500000.00'),
                    'outstanding_amount': Decimal('1125000.00'),
                    'interest_rate': Decimal('10.75'),
                    'monthly_payment': Decimal('32500.00'),
                    'tenure_months': 60,
                    'start_date': timezone.now().date() - timedelta(days=180),
                    'end_date': timezone.now().date() + timedelta(days=1620),
                    'status': 'active'
                }
            ]
            
            for loan_data in loans_data:
                Loan.objects.create(customer=customer, **loan_data)
            
            # Update customer flag
            customer.has_loan = True
            customer.save(update_fields=['has_loan'])
            
            self.stdout.write(self.style.SUCCESS(f'✓ Created {len(loans_data)} loans'))
        else:
            self.stdout.write(self.style.WARNING('✓ Loans already exist'))
        
        # 5. Create Sample Deposits
        if not Deposit.objects.filter(customer=customer).exists():
            deposits_data = [
                {
                    'deposit_type': 'fixed',
                    'principal_amount': Decimal('200000.00'),
                    'current_amount': Decimal('215600.00'),
                    'interest_rate': Decimal('8.50'),
                    'tenure_months': 12,
                    'start_date': timezone.now().date() - timedelta(days=180),
                    'maturity_date': timezone.now().date() + timedelta(days=185),
                    'status': 'active'
                },
                {
                    'deposit_type': 'recurring',
                    'principal_amount': Decimal('60000.00'),
                    'current_amount': Decimal('62400.00'),
                    'interest_rate': Decimal('7.25'),
                    'tenure_months': 24,
                    'start_date': timezone.now().date() - timedelta(days=365),
                    'maturity_date': timezone.now().date() + timedelta(days=365),
                    'status': 'active'
                }
            ]
            
            for deposit_data in deposits_data:
                Deposit.objects.create(customer=customer, **deposit_data)
            
            # Update customer flag
            customer.has_deposit = True
            customer.save(update_fields=['has_deposit'])
            
            self.stdout.write(self.style.SUCCESS(f'✓ Created {len(deposits_data)} deposits'))
        else:
            self.stdout.write(self.style.WARNING('✓ Deposits already exist'))
        
        # 6. Create Sample Notifications
        if not Notification.objects.filter(customer=customer).exists():
            notifications_data = [
                {
                    'notification_type': 'security',
                    'title': 'New Login Detected',
                    'message': 'A new login was detected from your account. If this wasn\'t you, please secure your account immediately.',
                    'icon': 'bi-shield-exclamation',
                    'is_read': False
                },
                {
                    'notification_type': 'transaction',
                    'title': 'Large Transaction Alert',
                    'message': 'A transaction of PKR 12,500 was made from your account for online shopping.',
                    'icon': 'bi-credit-card',
                    'is_read': False
                },
                {
                    'notification_type': 'offer',
                    'title': 'Special Offer: 0% Interest',
                    'message': 'Get 0% interest on balance transfers for 6 months on your Platinum Card!',
                    'icon': 'bi-gift',
                    'is_read': False
                },
                {
                    'notification_type': 'campaign',
                    'title': 'Upgrade to Premium',
                    'message': 'Upgrade to our Premium account and enjoy exclusive benefits and higher interest rates.',
                    'icon': 'bi-star',
                    'is_read': False
                },
                {
                    'notification_type': 'alert',
                    'title': 'Bill Payment Due',
                    'message': 'Your credit card bill payment of PKR 25,000 is due on 20th December.',
                    'icon': 'bi-exclamation-triangle',
                    'is_read': False
                }
            ]
            
            for notif_data in notifications_data:
                Notification.objects.create(customer=customer, **notif_data)
            
            self.stdout.write(self.style.SUCCESS(f'✓ Created {len(notifications_data)} notifications'))
        else:
            self.stdout.write(self.style.WARNING('✓ Notifications already exist'))
        
        self.stdout.write(self.style.SUCCESS(f'\n✅ Sample data populated successfully for {customer.email}!'))
        self.stdout.write(self.style.SUCCESS('You can now view the dashboard with complete data.'))
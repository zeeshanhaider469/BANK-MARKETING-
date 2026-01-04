# customers/financial_views.py
"""
Views for Credit Cards, Loans, and Deposits
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from decimal import Decimal
from .models import CreditCard, Loan, Deposit, Transaction, AccountBalance
import logging

logger = logging.getLogger(__name__)


# ==================== CREDIT CARDS ====================

@login_required(login_url='customer_login')
def credit_cards_list(request):
    """View all credit cards"""
    customer = request.user
    
    # Get all credit cards
    credit_cards = CreditCard.objects.filter(customer=customer).order_by('-issue_date')
    
    # Calculate totals
    total_credit_limit = sum(card.credit_limit for card in credit_cards)
    total_available_credit = sum(card.available_credit for card in credit_cards)
    total_used_credit = total_credit_limit - total_available_credit
    
    context = {
        'customer': customer,
        'credit_cards': credit_cards,
        'total_credit_limit': total_credit_limit,
        'total_available_credit': total_available_credit,
        'total_used_credit': total_used_credit,
        'cards_count': credit_cards.count(),
    }
    
    return render(request, 'customers/credit_cards.html', context)


@login_required(login_url='customer_login')
def credit_card_detail(request, card_id):
    """View detailed information of a specific credit card"""
    customer = request.user
    credit_card = get_object_or_404(CreditCard, id=card_id, customer=customer)
    
    # Get recent transactions for this card (you can filter by card if you have that field)
    # For now, showing general transactions
    recent_transactions = Transaction.objects.filter(
        customer=customer,
        category__in=['online_shopping', 'bill_payment']
    ).order_by('-created_at')[:10]
    
    # Calculate usage percentage
    usage_percentage = ((credit_card.credit_limit - credit_card.available_credit) / credit_card.credit_limit * 100) if credit_card.credit_limit > 0 else 0
    
    context = {
        'customer': customer,
        'credit_card': credit_card,
        'recent_transactions': recent_transactions,
        'usage_percentage': round(usage_percentage, 1),
    }
    
    return render(request, 'customers/credit_card_detail.html', context)


@login_required(login_url='customer_login')
def credit_card_payment(request, card_id):
    """Make payment for credit card"""
    customer = request.user
    credit_card = get_object_or_404(CreditCard, id=card_id, customer=customer)
    
    if request.method == 'POST':
        amount = Decimal(request.POST.get('amount'))
        
        # Get customer's account balance
        try:
            account_balance = AccountBalance.objects.get(customer=customer)
            
            # Check if sufficient balance
            if account_balance.available_balance >= amount:
                # Deduct from account balance
                account_balance.current_balance -= amount
                account_balance.available_balance -= amount
                account_balance.save()
                
                # Add to credit card available credit
                credit_card.available_credit += amount
                credit_card.save()
                
                # Create transaction record
                Transaction.objects.create(
                    customer=customer,
                    transaction_type='debit',
                    category='bill_payment',
                    amount=amount,
                    description=f'Credit Card Payment - {credit_card.card_type.title()} Card (****{credit_card.card_number[-4:]})',
                    balance_after=account_balance.current_balance
                )
                
                messages.success(request, f'Successfully paid PKR {amount:,.2f} towards your credit card')
                logger.info(f"Credit card payment: {customer.email} - PKR {amount}")
                return redirect('credit_card_detail', card_id=card_id)
            else:
                messages.error(request, 'Insufficient balance for this payment')
        except AccountBalance.DoesNotExist:
            messages.error(request, 'Account balance not found')
    
    # Get account balance for display
    try:
        account_balance = AccountBalance.objects.get(customer=customer)
    except AccountBalance.DoesNotExist:
        account_balance = None
    
    context = {
        'customer': customer,
        'credit_card': credit_card,
        'account_balance': account_balance,
    }
    
    return render(request, 'customers/credit_card_payment.html', context)


@login_required(login_url='customer_login')
def block_credit_card(request, card_id):
    """Block/Unblock credit card"""
    customer = request.user
    credit_card = get_object_or_404(CreditCard, id=card_id, customer=customer)
    
    if request.method == 'POST':
        if credit_card.status == 'active':
            credit_card.status = 'blocked'
            messages.success(request, f'Credit card ****{credit_card.card_number[-4:]} has been blocked')
            logger.info(f"Credit card blocked: {customer.email} - {credit_card.card_number[-4:]}")
        elif credit_card.status == 'blocked':
            credit_card.status = 'active'
            messages.success(request, f'Credit card ****{credit_card.card_number[-4:]} has been unblocked')
            logger.info(f"Credit card unblocked: {customer.email} - {credit_card.card_number[-4:]}")
        
        credit_card.save()
        return redirect('credit_card_detail', card_id=card_id)
    
    context = {
        'customer': customer,
        'credit_card': credit_card,
    }
    
    return render(request, 'customers/block_credit_card.html', context)


# ==================== LOANS ====================

@login_required(login_url='customer_login')
def loans_list(request):
    """View all loans"""
    customer = request.user
    
    # Get all loans
    loans = Loan.objects.filter(customer=customer).order_by('-start_date')
    
    # Calculate totals
    total_loan_amount = sum(loan.loan_amount for loan in loans)
    total_outstanding = sum(loan.outstanding_amount for loan in loans if loan.status == 'active')
    total_monthly_payment = sum(loan.monthly_payment for loan in loans if loan.status == 'active')
    
    # Calculate total paid
    total_paid = total_loan_amount - total_outstanding
    
    context = {
        'customer': customer,
        'loans': loans,
        'total_loan_amount': total_loan_amount,
        'total_outstanding': total_outstanding,
        'total_paid': total_paid,
        'total_monthly_payment': total_monthly_payment,
        'loans_count': loans.count(),
        'active_loans_count': loans.filter(status='active').count(),
    }
    
    return render(request, 'customers/loans.html', context)


@login_required(login_url='customer_login')
def loan_detail(request, loan_id):
    """View detailed information of a specific loan"""
    customer = request.user
    loan = get_object_or_404(Loan, id=loan_id, customer=customer)
    
    # Calculate loan progress
    total_paid = loan.loan_amount - loan.outstanding_amount
    progress_percentage = (total_paid / loan.loan_amount * 100) if loan.loan_amount > 0 else 0
    
    # Calculate months elapsed and remaining
    months_elapsed = (timezone.now().date().year - loan.start_date.year) * 12 + (timezone.now().date().month - loan.start_date.month)
    months_remaining = loan.tenure_months - months_elapsed
    
    # Get recent loan payments
    recent_payments = Transaction.objects.filter(
        customer=customer,
        category='loan_payment',
        description__icontains=loan.loan_type
    ).order_by('-created_at')[:10]
    
    context = {
        'customer': customer,
        'loan': loan,
        'total_paid': total_paid,
        'progress_percentage': round(progress_percentage, 1),
        'months_elapsed': max(0, months_elapsed),
        'months_remaining': max(0, months_remaining),
        'recent_payments': recent_payments,
    }
    
    return render(request, 'customers/loan_detail.html', context)


@login_required(login_url='customer_login')
def loan_payment(request, loan_id):
    """Make payment for loan"""
    customer = request.user
    loan = get_object_or_404(Loan, id=loan_id, customer=customer)
    
    if request.method == 'POST':
        amount = Decimal(request.POST.get('amount'))
        
        # Get customer's account balance
        try:
            account_balance = AccountBalance.objects.get(customer=customer)
            
            # Check if sufficient balance
            if account_balance.available_balance >= amount:
                # Deduct from account balance
                account_balance.current_balance -= amount
                account_balance.available_balance -= amount
                account_balance.save()
                
                # Reduce loan outstanding amount
                loan.outstanding_amount -= amount
                if loan.outstanding_amount <= 0:
                    loan.outstanding_amount = Decimal('0.00')
                    loan.status = 'closed'
                loan.save()
                
                # Create transaction record
                Transaction.objects.create(
                    customer=customer,
                    transaction_type='debit',
                    category='loan_payment',
                    amount=amount,
                    description=f'{loan.get_loan_type_display()} Payment - {loan.loan_id}',
                    balance_after=account_balance.current_balance
                )
                
                messages.success(request, f'Successfully paid PKR {amount:,.2f} towards your loan')
                logger.info(f"Loan payment: {customer.email} - {loan.loan_id} - PKR {amount}")
                return redirect('loan_detail', loan_id=loan_id)
            else:
                messages.error(request, 'Insufficient balance for this payment')
        except AccountBalance.DoesNotExist:
            messages.error(request, 'Account balance not found')
    
    # Get account balance for display
    try:
        account_balance = AccountBalance.objects.get(customer=customer)
    except AccountBalance.DoesNotExist:
        account_balance = None
    
    context = {
        'customer': customer,
        'loan': loan,
        'account_balance': account_balance,
    }
    
    return render(request, 'customers/loan_payment.html', context)


@login_required(login_url='customer_login')
def apply_loan(request):
    """Apply for a new loan"""
    customer = request.user
    
    if request.method == 'POST':
        loan_type = request.POST.get('loan_type')
        loan_amount = Decimal(request.POST.get('loan_amount'))
        tenure_months = int(request.POST.get('tenure_months'))
        purpose = request.POST.get('purpose', '')
        
        # Calculate interest rate based on loan type
        interest_rates = {
            'personal': Decimal('12.50'),
            'home': Decimal('8.75'),
            'car': Decimal('10.50'),
            'education': Decimal('9.25'),
            'business': Decimal('11.00'),
        }
        
        interest_rate = interest_rates.get(loan_type, Decimal('12.00'))
        
        # Simple EMI calculation (simplified)
        monthly_interest_rate = interest_rate / 100 / 12
        monthly_payment = loan_amount * (monthly_interest_rate * (1 + monthly_interest_rate) ** tenure_months) / ((1 + monthly_interest_rate) ** tenure_months - 1)
        
        # Create loan application (in real app, this would be pending approval)
        loan = Loan.objects.create(
            customer=customer,
            loan_type=loan_type,
            loan_amount=loan_amount,
            outstanding_amount=loan_amount,
            interest_rate=interest_rate,
            monthly_payment=round(monthly_payment, 2),
            tenure_months=tenure_months,
            start_date=timezone.now().date(),
            end_date=timezone.now().date() + timezone.timedelta(days=tenure_months * 30),
            status='active'
        )
        
        # Update customer flag
        customer.has_loan = True
        customer.save(update_fields=['has_loan'])
        
        messages.success(request, f'Your {loan.get_loan_type_display()} application has been approved! Loan ID: {loan.loan_id}')
        logger.info(f"New loan created: {customer.email} - {loan.loan_id}")
        return redirect('loan_detail', loan_id=loan.id)
    
    context = {
        'customer': customer,
    }
    
    return render(request, 'customers/apply_loan.html', context)


# ==================== DEPOSITS ====================

@login_required(login_url='customer_login')
def deposits_list(request):
    """View all deposits"""
    customer = request.user
    
    # Get all deposits
    deposits = Deposit.objects.filter(customer=customer).order_by('-start_date')
    
    # Calculate totals
    total_principal = sum(deposit.principal_amount for deposit in deposits)
    total_current = sum(deposit.current_amount for deposit in deposits if deposit.status == 'active')
    total_interest_earned = total_current - total_principal
    
    context = {
        'customer': customer,
        'deposits': deposits,
        'total_principal': total_principal,
        'total_current': total_current,
        'total_interest_earned': total_interest_earned,
        'deposits_count': deposits.count(),
        'active_deposits_count': deposits.filter(status='active').count(),
    }
    
    return render(request, 'customers/deposits.html', context)


@login_required(login_url='customer_login')
def deposit_detail(request, deposit_id):
    """View detailed information of a specific deposit"""
    customer = request.user
    deposit = get_object_or_404(Deposit, id=deposit_id, customer=customer)
    
    # Calculate interest earned
    interest_earned = deposit.current_amount - deposit.principal_amount
    
    # Calculate days to maturity
    days_to_maturity = (deposit.maturity_date - timezone.now().date()).days
    
    # Calculate progress
    total_days = (deposit.maturity_date - deposit.start_date).days
    days_elapsed = (timezone.now().date() - deposit.start_date).days
    progress_percentage = (days_elapsed / total_days * 100) if total_days > 0 else 0
    
    context = {
        'customer': customer,
        'deposit': deposit,
        'interest_earned': interest_earned,
        'days_to_maturity': max(0, days_to_maturity),
        'progress_percentage': min(100, round(progress_percentage, 1)),
    }
    
    return render(request, 'customers/deposit_detail.html', context)


@login_required(login_url='customer_login')
def create_deposit(request):
    """Create a new deposit"""
    customer = request.user
    
    if request.method == 'POST':
        deposit_type = request.POST.get('deposit_type')
        principal_amount = Decimal(request.POST.get('principal_amount'))
        tenure_months = int(request.POST.get('tenure_months'))
        
        # Get customer's account balance
        try:
            account_balance = AccountBalance.objects.get(customer=customer)
            
            # Check if sufficient balance
            if account_balance.available_balance >= principal_amount:
                # Interest rates based on deposit type
                interest_rates = {
                    'fixed': Decimal('8.50'),
                    'recurring': Decimal('7.25'),
                    'savings': Decimal('5.00'),
                }
                
                interest_rate = interest_rates.get(deposit_type, Decimal('6.00'))
                
                # Calculate maturity amount (simplified)
                maturity_multiplier = 1 + (interest_rate / 100 * tenure_months / 12)
                current_amount = principal_amount * maturity_multiplier
                
                # Deduct from account balance
                account_balance.current_balance -= principal_amount
                account_balance.available_balance -= principal_amount
                account_balance.save()
                
                # Create deposit
                deposit = Deposit.objects.create(
                    customer=customer,
                    deposit_type=deposit_type,
                    principal_amount=principal_amount,
                    current_amount=round(current_amount, 2),
                    interest_rate=interest_rate,
                    tenure_months=tenure_months,
                    start_date=timezone.now().date(),
                    maturity_date=timezone.now().date() + timezone.timedelta(days=tenure_months * 30),
                    status='active'
                )
                
                # Update customer flag
                customer.has_deposit = True
                customer.save(update_fields=['has_deposit'])
                
                # Create transaction record
                Transaction.objects.create(
                    customer=customer,
                    transaction_type='debit',
                    category='deposit',
                    amount=principal_amount,
                    description=f'{deposit.get_deposit_type_display()} Created - {deposit.deposit_id}',
                    balance_after=account_balance.current_balance
                )
                
                messages.success(request, f'Your {deposit.get_deposit_type_display()} has been created successfully! Deposit ID: {deposit.deposit_id}')
                logger.info(f"New deposit created: {customer.email} - {deposit.deposit_id}")
                return redirect('deposit_detail', deposit_id=deposit.id)
            else:
                messages.error(request, 'Insufficient balance to create this deposit')
        except AccountBalance.DoesNotExist:
            messages.error(request, 'Account balance not found')
    
    # Get account balance for display
    try:
        account_balance = AccountBalance.objects.get(customer=customer)
    except AccountBalance.DoesNotExist:
        account_balance = None
    
    context = {
        'customer': customer,
        'account_balance': account_balance,
    }
    
    return render(request, 'customers/create_deposit.html', context)


@login_required(login_url='customer_login')
def withdraw_deposit(request, deposit_id):
    """Withdraw/Close a deposit"""
    customer = request.user
    deposit = get_object_or_404(Deposit, id=deposit_id, customer=customer)
    
    if request.method == 'POST':
        # Get customer's account balance
        try:
            account_balance = AccountBalance.objects.get(customer=customer)
            
            # Add deposit amount to account balance
            account_balance.current_balance += deposit.current_amount
            account_balance.available_balance += deposit.current_amount
            account_balance.save()
            
            # Close the deposit
            withdrawal_amount = deposit.current_amount
            deposit.status = 'closed'
            deposit.save()
            
            # Create transaction record
            Transaction.objects.create(
                customer=customer,
                transaction_type='credit',
                category='deposit',
                amount=withdrawal_amount,
                description=f'{deposit.get_deposit_type_display()} Withdrawal - {deposit.deposit_id}',
                balance_after=account_balance.current_balance
            )
            
            messages.success(request, f'Successfully withdrawn PKR {withdrawal_amount:,.2f} from your deposit')
            logger.info(f"Deposit withdrawn: {customer.email} - {deposit.deposit_id}")
            return redirect('deposits_list')
        except AccountBalance.DoesNotExist:
            messages.error(request, 'Account balance not found')
    
    context = {
        'customer': customer,
        'deposit': deposit,
    }
    
    return render(request, 'customers/withdraw_deposit.html', context)
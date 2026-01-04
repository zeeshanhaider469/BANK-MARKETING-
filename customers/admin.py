# customers/admin.py
from django.contrib import admin
from .models import (
    Customer, CustomerLoginHistory, Transaction, AccountBalance,
    CreditCard, Loan, Deposit, Notification
)


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['customer_id', 'email', 'first_name', 'last_name', 'is_active', 'email_verified', 'date_joined']
    list_filter = ['is_active', 'email_verified', 'two_factor_enabled', 'has_credit_card', 'has_loan', 'has_deposit']
    search_fields = ['email', 'first_name', 'last_name', 'customer_id', 'account_number']
    readonly_fields = ['customer_id', 'account_number', 'date_joined', 'last_login']
    
    fieldsets = (
        ('Authentication', {
            'fields': ('email', 'password', 'customer_id')
        }),
        ('Personal Information', {
            'fields': ('first_name', 'last_name', 'phone', 'date_of_birth', 'profile_picture')
        }),
        ('Address', {
            'fields': ('address', 'city', 'state', 'postal_code', 'country')
        }),
        ('Demographics', {
            'fields': ('age', 'job', 'marital_status', 'education')
        }),
        ('Banking', {
            'fields': ('account_number', 'account_type', 'has_credit_card', 'has_loan', 'has_deposit')
        }),
        ('Security', {
            'fields': ('two_factor_enabled', 'email_verified', 'is_verified')
        }),
        ('Status', {
            'fields': ('is_active', 'is_staff', 'date_joined', 'last_login')
        }),
    )


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['transaction_id', 'customer', 'transaction_type', 'category', 'amount', 'created_at']
    list_filter = ['transaction_type', 'category', 'created_at']
    search_fields = ['transaction_id', 'customer__email', 'description', 'reference_number']
    readonly_fields = ['transaction_id', 'created_at']
    date_hierarchy = 'created_at'


@admin.register(AccountBalance)
class AccountBalanceAdmin(admin.ModelAdmin):
    list_display = ['customer', 'current_balance', 'available_balance', 'last_updated']
    search_fields = ['customer__email', 'customer__customer_id']
    readonly_fields = ['last_updated']


@admin.register(CreditCard)
class CreditCardAdmin(admin.ModelAdmin):
    list_display = ['customer', 'card_type', 'card_number', 'credit_limit', 'available_credit', 'status', 'expiry_date']
    list_filter = ['card_type', 'status']
    search_fields = ['customer__email', 'card_number', 'card_holder_name']


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = ['loan_id', 'customer', 'loan_type', 'loan_amount', 'outstanding_amount', 'status', 'start_date']
    list_filter = ['loan_type', 'status']
    search_fields = ['loan_id', 'customer__email']
    readonly_fields = ['loan_id']


@admin.register(Deposit)
class DepositAdmin(admin.ModelAdmin):
    list_display = ['deposit_id', 'customer', 'deposit_type', 'principal_amount', 'current_amount', 'status', 'maturity_date']
    list_filter = ['deposit_type', 'status']
    search_fields = ['deposit_id', 'customer__email']
    readonly_fields = ['deposit_id']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['title', 'customer', 'notification_type', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read', 'created_at']
    search_fields = ['title', 'customer__email', 'message']
    date_hierarchy = 'created_at'


@admin.register(CustomerLoginHistory)
class CustomerLoginHistoryAdmin(admin.ModelAdmin):
    list_display = ['customer', 'login_time', 'ip_address', 'device']
    list_filter = ['login_time']
    search_fields = ['customer__email', 'ip_address']
    date_hierarchy = 'login_time'
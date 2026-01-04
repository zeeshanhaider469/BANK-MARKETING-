# accounts/views.py - COMPLETE VERSION WITH ALL FUNCTIONS
from django.contrib.auth import login, authenticate, logout, update_session_auth_hash
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.db.models import Sum, Avg, Count, Q, F, Case, When, FloatField
from django.db.models.functions import Cast

from .forms import SignUpForm, UserProfileEditForm, CustomPasswordChangeForm
from .models import User
from campaigns.models import Campaign, Segment, CampaignResponse
from customers.models import Customer
from utils.email_utils import send_otp_email

import logging

logger = logging.getLogger(__name__)


# ============================================
# UTILITY FUNCTIONS
# ============================================

def get_client_ip(request):
    """Get client IP address"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


# ============================================
# PUBLIC VIEWS (NO LOGIN REQUIRED)
# ============================================

def home(request):
    """Professional home page"""
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')
    
    context = {
        'page_title': 'Bank Marketing Analysis',
        'features': [
            {
                'icon': 'bi-graph-up-arrow',
                'title': 'Advanced Analytics',
                'description': 'Get deep insights into campaign performance with real-time analytics and reporting.'
            },
            {
                'icon': 'bi-people',
                'title': 'Customer Segmentation',
                'description': 'Create targeted segments based on demographics, behavior, and preferences.'
            },
            {
                'icon': 'bi-megaphone',
                'title': 'Campaign Management',
                'description': 'Design, launch, and track marketing campaigns across multiple channels.'
            },
            {
                'icon': 'bi-bar-chart',
                'title': 'Performance Tracking',
                'description': 'Monitor ROI, conversion rates, and engagement metrics in real-time.'
            },
        ],
        'stats': [
            {'value': '10K+', 'label': 'Active Customers'},
            {'value': '500+', 'label': 'Campaigns Launched'},
            {'value': '95%', 'label': 'Success Rate'},
            {'value': '24/7', 'label': 'Support'},
        ]
    }
    return render(request, 'home.html', context)


# ============================================
# AUTHENTICATION VIEWS
# ============================================

def signup(request):
    """Handle user registration"""
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')
    
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            
            # Send verification email
            try:
                user.send_verification_email()
                logger.info(f"Verification email sent to: {user.email}")
            except Exception as e:
                logger.error(f"Error sending verification email: {str(e)}")
            
            # Log the user in
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password1')
            user = authenticate(username=username, password=password)
            login(request, user)
            
            messages.success(
                request,
                f'Welcome {user.first_name}! Your account has been created successfully.'
            )
            messages.info(request, 'Please check your email to verify your account.')
            return redirect('accounts:dashboard')
        else:
            messages.error(
                request,
                'Please correct the errors below.'
            )
    else:
        form = SignUpForm()
    
    return render(request, 'accounts/signup.html', {'form': form})


def user_login(request):
    """Handle user login with 2FA support"""
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            # Check if 2FA is enabled
            if user.two_factor_enabled:
                logger.info(f"2FA is enabled for user: {username}")
                
                # Generate and send OTP
                try:
                    otp = user.generate_otp()
                    send_otp_email(user.email, otp, 'login')
                    logger.info(f"OTP sent to: {user.email}")
                except Exception as e:
                    logger.error(f"Error sending OTP: {str(e)}")
                    messages.error(request, 'Error sending verification code. Please try again.')
                    return render(request, 'accounts/login.html')
                
                # Store username and password in session for OTP verification
                request.session['pending_2fa_username'] = username
                request.session['pending_2fa_password'] = password
                
                messages.info(request, 'A verification code has been sent to your email.')
                return redirect('accounts:user_verify_otp')
            else:
                # Login without 2FA
                login(request, user)
                messages.success(request, f'Welcome back, {user.first_name}!')
                
                # Redirect to next page if provided
                next_url = request.GET.get('next')
                if next_url:
                    return redirect(next_url)
                return redirect('accounts:dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'accounts/login.html')


def user_verify_otp(request):
    """Verify OTP for login"""
    username = request.session.get('pending_2fa_username')
    password = request.session.get('pending_2fa_password')
    
    if not username or not password:
        messages.error(request, 'Invalid session. Please login again.')
        return redirect('accounts:login')
    
    if request.method == 'POST':
        otp = request.POST.get('otp', '').strip()
        
        if not otp:
            messages.error(request, 'Please enter the verification code.')
            return render(request, 'accounts/verify_otp.html', {'username': username})
        
        user = authenticate(request, username=username, password=password)
        
        if user and user.verify_otp(otp):
            # Clear OTP
            user.clear_otp()
            
            # Login user
            login(request, user)
            
            # Clear session
            del request.session['pending_2fa_username']
            del request.session['pending_2fa_password']
            
            messages.success(request, f'Welcome back, {user.first_name}!')
            return redirect('accounts:dashboard')
        else:
            messages.error(request, 'Invalid or expired verification code. Please try again.')
    
    return render(request, 'accounts/verify_otp.html', {'username': username})


@login_required
def accounts_logout(request):
    """User logout view"""
    # Store user information before logout
    email = request.user.email
    username = request.user.username
    
    # Logout the user
    logout(request)
    
    # Add success message
    messages.success(request, 'You have been logged out successfully.')
    
    # Log the action
    logger.info(f"User logged out - Username: {username}, Email: {email}")
    
    return redirect('accounts:login')


# ============================================
# EMAIL VERIFICATION VIEWS
# ============================================

def user_verify_email(request, token):
    """Verify user email"""
    try:
        user = get_object_or_404(User, email_verification_token=token)
        
        if user.email_verified:
            messages.info(request, 'Your email is already verified.')
        else:
            user.email_verified = True
            user.save(update_fields=['email_verified'])
            messages.success(request, 'Your email has been verified successfully!')
            logger.info(f"Email verified for user: {user.username}")
        
        return redirect('accounts:login')
    except Exception as e:
        logger.error(f"Error verifying email: {str(e)}")
        messages.error(request, 'Invalid or expired verification link.')
        return redirect('accounts:login')


@login_required
def user_resend_verification(request):
    """Resend email verification"""
    user = request.user
    
    if user.email_verified:
        messages.info(request, 'Your email is already verified.')
    else:
        try:
            user.send_verification_email()
            messages.success(request, 'Verification email has been sent. Please check your inbox.')
            logger.info(f"Verification email resent to: {user.email}")
        except Exception as e:
            logger.error(f"Error resending verification email: {str(e)}")
            messages.error(request, 'Error sending verification email. Please try again later.')
    
    return redirect('accounts:profile')


# ============================================
# USER PROFILE VIEWS
# ============================================

@login_required
def profile(request):
    """Display user profile"""
    context = {
        'user': request.user,
        'page_title': 'My Profile'
    }
    return render(request, 'accounts/profile.html', context)


@login_required
def edit_profile(request):
    """Edit user profile"""
    if request.method == 'POST':
        form = UserProfileEditForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated successfully!')
            return redirect('accounts:profile')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = UserProfileEditForm(instance=request.user)
    
    context = {
        'form': form,
        'page_title': 'Edit Profile'
    }
    return render(request, 'accounts/edit_profile.html', context)


@login_required
def change_password(request):
    """Change user password"""
    if request.method == 'POST':
        form = CustomPasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            # Update session to prevent logout
            update_session_auth_hash(request, user)
            messages.success(request, 'Your password has been changed successfully!')
            return redirect('accounts:profile')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = CustomPasswordChangeForm(request.user)
    
    context = {
        'form': form,
        'page_title': 'Change Password'
    }
    return render(request, 'accounts/change_password.html', context)


# ============================================
# TWO-FACTOR AUTHENTICATION VIEWS
# ============================================

@login_required
def user_enable_2fa(request):
    """Enable/disable 2FA"""
    user = request.user
    
    if request.method == 'POST':
        user.two_factor_enabled = not user.two_factor_enabled
        user.save(update_fields=['two_factor_enabled'])
        
        status = 'enabled' if user.two_factor_enabled else 'disabled'
        messages.success(request, f'Two-factor authentication has been {status}.')
        logger.info(f"2FA {status} for user: {user.username}")
        
        if user.two_factor_enabled:
            messages.info(request, 'You will receive a verification code via email on your next login.')
        
        return redirect('accounts:profile')
    
    return render(request, 'accounts/enable_2fa.html', {'user': user})


# ============================================
# DASHBOARD VIEW - FIXED VERSION
# ============================================

@login_required
def dashboard(request):
    """Main dashboard with real campaign statistics"""
    
    # ============================================
    # KPI CALCULATIONS
    # ============================================
    
    # Total active customers
    total_customers = Customer.objects.filter(is_active=True).count()
    
    # Active campaigns count
    active_campaigns = Campaign.objects.filter(status='active').count()
    
    # Total campaigns (all statuses)
    total_campaigns = Campaign.objects.count()
    
    # Total segments
    total_segments = Segment.objects.count()
    
    # Total responses
    total_responses = CampaignResponse.objects.count()
    
    # Total revenue from all campaigns
    total_revenue = Campaign.objects.aggregate(
        total=Sum('revenue')
    )['total'] or 0
    
    # ============================================
    # CALCULATE OVERALL METRICS
    # ============================================
    
    # Get aggregate campaign statistics
    campaign_stats = Campaign.objects.aggregate(
        total_impressions=Sum('impressions'),
        total_clicks=Sum('clicks'),
        total_conversions=Sum('conversions')
    )
    
    total_impressions = campaign_stats['total_impressions'] or 0
    total_clicks = campaign_stats['total_clicks'] or 0
    total_conversions = campaign_stats['total_conversions'] or 0
    
    # Calculate overall CTR (Click Through Rate)
    overall_ctr = 0
    if total_impressions > 0:
        overall_ctr = (total_clicks / total_impressions) * 100
    
    # Calculate average conversion rate
    avg_conversion_rate = 0
    if total_clicks > 0:
        avg_conversion_rate = (total_conversions / total_clicks) * 100
    
    # ============================================
    # GET ACTIVE CAMPAIGNS FOR TABLE
    # ============================================
    
    # Get up to 10 most recent active campaigns
    campaigns = Campaign.objects.filter(
        status='active'
    ).select_related('created_by').order_by('-created_at')[:10]
    
    # ============================================
    # GET TOP PERFORMING CAMPAIGNS - FIXED!
    # ============================================
    
    # Calculate CTR at database level using annotation
    # This fixes the FieldError: Cannot resolve keyword 'click_through_rate'
    # by computing it as a database field instead of a Python property
    top_campaigns = Campaign.objects.filter(
        status='active',
        impressions__gt=0
    ).annotate(
        # Calculate click-through rate in the database query
        calculated_ctr=Case(
            When(
                impressions__gt=0,
                then=Cast(F('clicks'), FloatField()) / Cast(F('impressions'), FloatField()) * 100
            ),
            default=0.0,
            output_field=FloatField()
        )
    ).order_by('-calculated_ctr')[:5]  # Now we can order by the calculated field
    
    # ============================================
    # GET RECENT ACTIVITY
    # ============================================
    
    # Get last 10 campaign responses for activity feed
    recent_responses = CampaignResponse.objects.select_related(
        'campaign', 'customer'
    ).order_by('-response_date')[:10]
    
    # ============================================
    # GET RECENT SEGMENTS FOR LEFT SIDEBAR
    # ============================================
    
    # Get 5 most recently created segments
    recent_segments = Segment.objects.all().order_by('-created_at')[:5]
    
    # ============================================
    # PREPARE CONTEXT
    # ============================================
    
    context = {
        # KPI Cards (Top of Dashboard)
        'total_customers': total_customers,
        'active_campaigns': active_campaigns,
        'overall_ctr': overall_ctr,
        'total_revenue': total_revenue,
        
        # Stats for right sidebar
        'total_campaigns': total_campaigns,
        'total_segments': total_segments,
        'avg_conversion_rate': avg_conversion_rate,
        'total_responses': total_responses,
        
        # Main content (center)
        'campaigns': campaigns,
        'recent_responses': recent_responses,
        
        # Sidebars
        'recent_segments': recent_segments,
        'top_campaigns': top_campaigns,
    }
    
    return render(request, 'dashboard.html', context)
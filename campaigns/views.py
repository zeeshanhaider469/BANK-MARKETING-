# campaigns/views.py (COMPLETE VERSION)
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Count, Sum
from django.core.paginator import Paginator
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from .models import Campaign, Segment, CampaignResponse, EmailTemplate, CampaignEmail
from .forms import CampaignForm, SegmentForm, CampaignMetricsForm, EmailTemplateForm
from customers.models import Customer

# ============================================
# CAMPAIGN VIEWS
# ============================================
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Avg, Count, Q
from campaigns.models import Campaign, Segment, CampaignResponse
from customers.models import Customer


@login_required
def dashboard(request):
    """Main admin/staff dashboard with real campaign statistics"""
    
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
    # GET TOP PERFORMING CAMPAIGNS
    # ============================================
    
    # Get top 5 campaigns by CTR (with at least some impressions)
    top_campaigns = Campaign.objects.filter(
        status='active',
        impressions__gt=0
    ).order_by('-click_through_rate')[:5]
    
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
        # KPI Cards
        'total_customers': total_customers,
        'active_campaigns': active_campaigns,
        'overall_ctr': overall_ctr,
        'total_revenue': total_revenue,
        
        # Stats for right sidebar
        'total_campaigns': total_campaigns,
        'total_segments': total_segments,
        'avg_conversion_rate': avg_conversion_rate,
        'total_responses': total_responses,
        
        # Main content
        'campaigns': campaigns,
        'recent_responses': recent_responses,
        
        # Sidebars
        'recent_segments': recent_segments,
        'top_campaigns': top_campaigns,
    }
    
    return render(request, 'dashboard.html', context)


# ============================================
# OPTIONAL: STAFF-ONLY VERSION
# ============================================

from django.contrib.admin.views.decorators import staff_member_required

@staff_member_required
def staff_dashboard(request):
    """
    Staff-only dashboard - use this if you want to restrict access
    Add this to your urls.py:
    path('staff/dashboard/', views.staff_dashboard, name='staff_dashboard'),
    """
    return dashboard(request)
@login_required
def campaign_list(request):
    """List all campaigns with filters"""
    campaigns = Campaign.objects.all().select_related('created_by')
    
    status = request.GET.get('status')
    if status:
        campaigns = campaigns.filter(status=status)
    
    search = request.GET.get('search')
    if search:
        campaigns = campaigns.filter(
            Q(name__icontains=search) |
            Q(description__icontains=search)
        )
    
    paginator = Paginator(campaigns, 10)
    page = request.GET.get('page')
    campaigns = paginator.get_page(page)
    
    stats = {
        'total': Campaign.objects.count(),
        'active': Campaign.objects.filter(status='active').count(),
        'completed': Campaign.objects.filter(status='completed').count(),
        'total_revenue': Campaign.objects.aggregate(Sum('revenue'))['revenue__sum'] or 0,
        'emails_sent': Campaign.objects.aggregate(Sum('emails_sent'))['emails_sent__sum'] or 0,
    }
    
    context = {
        'campaigns': campaigns,
        'stats': stats,
        'status_choices': Campaign.STATUS_CHOICES,
    }
    return render(request, 'campaigns/campaign_list.html', context)


@login_required
def campaign_detail(request, pk):
    """View campaign details"""
    campaign = get_object_or_404(Campaign, pk=pk)
    
    recent_responses = CampaignResponse.objects.filter(
        campaign=campaign
    ).select_related('customer')[:10]
    
    # Email statistics
    email_stats = {
        'sent': campaign.emails_sent,
        'delivered': campaign.emails_delivered,
        'opened': campaign.emails_opened,
        'clicked': campaign.emails_clicked,
        'bounced': campaign.emails_bounced,
        'open_rate': campaign.email_open_rate,
        'click_rate': campaign.email_click_rate,
    }
    
    segments = campaign.target_segments.all()
    
    context = {
        'campaign': campaign,
        'recent_responses': recent_responses,
        'segments': segments,
        'total_target': campaign.get_total_target_customers(),
        'email_stats': email_stats,
        'widget_code': campaign.get_widget_embed_code(request) if campaign.widget_enabled else None,
    }
    return render(request, 'campaigns/campaign_detail.html', context)


@login_required
def campaign_create(request):
    """Create new campaign"""
    if request.method == 'POST':
        form = CampaignForm(request.POST)
        if form.is_valid():
            campaign = form.save(commit=False)
            campaign.created_by = request.user
            campaign.save()
            form.save_m2m()
            
            messages.success(request, f'Campaign "{campaign.name}" created successfully!')
            
            if campaign.widget_enabled:
                messages.info(
                    request, 
                    'Widget is enabled! Visit the campaign detail page to get the embed code.'
                )
            
            return redirect('campaign_detail', pk=campaign.pk)
    else:
        form = CampaignForm()
    
    email_templates = EmailTemplate.objects.filter(is_active=True)
    
    context = {
        'form': form,
        'action': 'Create',
        'email_templates': email_templates,
    }
    return render(request, 'campaigns/campaign_form.html', context)


@login_required
def campaign_edit(request, pk):
    """Edit existing campaign"""
    campaign = get_object_or_404(Campaign, pk=pk)
    
    if request.method == 'POST':
        form = CampaignForm(request.POST, instance=campaign)
        if form.is_valid():
            campaign = form.save()
            messages.success(request, f'Campaign "{campaign.name}" updated successfully!')
            return redirect('campaign_detail', pk=campaign.pk)
    else:
        form = CampaignForm(instance=campaign)
    
    email_templates = EmailTemplate.objects.filter(is_active=True)
    
    context = {
        'form': form,
        'campaign': campaign,
        'action': 'Edit',
        'email_templates': email_templates,
    }
    return render(request, 'campaigns/campaign_form.html', context)


@login_required
def campaign_delete(request, pk):
    """Delete campaign"""
    campaign = get_object_or_404(Campaign, pk=pk)
    
    if request.method == 'POST':
        campaign_name = campaign.name
        campaign.delete()
        messages.success(request, f'Campaign "{campaign_name}" deleted successfully!')
        return redirect('campaign_list')
    
    context = {'campaign': campaign}
    return render(request, 'campaigns/campaign_confirm_delete.html', context)


@login_required
def campaign_update_metrics(request, pk):
    """Update campaign metrics"""
    campaign = get_object_or_404(Campaign, pk=pk)
    
    if request.method == 'POST':
        form = CampaignMetricsForm(request.POST, instance=campaign)
        if form.is_valid():
            form.save()
            messages.success(request, 'Campaign metrics updated successfully!')
            return redirect('campaign_detail', pk=campaign.pk)
    else:
        form = CampaignMetricsForm(instance=campaign)
    
    context = {
        'form': form,
        'campaign': campaign,
    }
    return render(request, 'campaigns/campaign_metrics_form.html', context)


@login_required
def campaign_send_emails(request, pk):
    """Send emails for campaign"""
    campaign = get_object_or_404(Campaign, pk=pk)
    
    if request.method == 'POST':
        if 'email' not in campaign.channels:
            messages.error(request, 'Email channel is not enabled for this campaign.')
            return redirect('campaign_detail', pk=pk)
        
        if not campaign.email_template:
            messages.error(request, 'Please select an email template first.')
            return redirect('campaign_edit', pk=pk)
        
        # Note: You need to implement CampaignEmailService
        # For now, we'll just show a success message
        messages.success(request, 'Email sending functionality to be implemented.')
        return redirect('campaign_detail', pk=pk)
    
    # Show confirmation page
    target_count = campaign.get_total_target_customers()
    context = {
        'campaign': campaign,
        'target_count': target_count,
    }
    return render(request, 'campaigns/campaign_send_emails.html', context)


@login_required
def campaign_email_preview(request, pk):
    """Preview campaign email"""
    campaign = get_object_or_404(Campaign, pk=pk)
    
    if not campaign.email_template:
        messages.error(request, 'No email template selected for this campaign.')
        return redirect('campaign_detail', pk=pk)
    
    # Use a sample customer or the first customer
    sample_customer = None
    if campaign.target_segments.exists():
        first_segment = campaign.target_segments.first()
        if first_segment and first_segment.customers.exists():
            sample_customer = first_segment.customers.first()
    
    if not sample_customer:
        messages.warning(request, 'No customers in target segments to preview.')
        return redirect('campaign_detail', pk=pk)
    
    # Render preview
    context_dict = {
        'first_name': sample_customer.first_name,
        'last_name': sample_customer.last_name,
        'email': sample_customer.email,
        'campaign_name': campaign.name,
        'customer_id': sample_customer.customer_id,
        'unsubscribe_url': '#',
    }
    
    html_content = campaign.email_template.render(context_dict)
    
    return HttpResponse(html_content)


@login_required
def get_widget_code(request, pk):
    """Get widget embed code for campaign"""
    campaign = get_object_or_404(Campaign, pk=pk)
    
    if not campaign.widget_enabled:
        messages.error(request, 'Widget is not enabled for this campaign.')
        return redirect('campaign_detail', pk=pk)
    
    # Generate embed code with current request context
    widget_code = campaign.get_widget_embed_code(request)
    
    context = {
        'campaign': campaign,
        'widget_code': widget_code,
        'preview_url': request.build_absolute_uri(f'/campaigns/widget-preview/{campaign.widget_code}/'),
    }
    return render(request, 'campaigns/widget_code.html', context)


@login_required
def widget_preview(request, widget_code):
    """Preview the widget"""
    campaign = get_object_or_404(Campaign, widget_code=widget_code, widget_enabled=True)
    
    widget_embed = campaign.get_widget_embed_code(request)
    
    context = {
        'campaign': campaign,
        'widget_embed': widget_embed,
    }
    return render(request, 'campaigns/widget_preview.html', context)


# ============================================
# EMAIL TEMPLATE VIEWS
# ============================================

@login_required
def email_template_list(request):
    """List all email templates"""
    templates = EmailTemplate.objects.all()
    
    context = {
        'templates': templates,
    }
    return render(request, 'campaigns/email_template_list.html', context)


@login_required
def email_template_create(request):
    """Create new email template"""
    if request.method == 'POST':
        form = EmailTemplateForm(request.POST, request.FILES)
        if form.is_valid():
            template = form.save()
            messages.success(request, f'Email template "{template.name}" created successfully!')
            return redirect('email_template_list')
    else:
        form = EmailTemplateForm()
    
    context = {
        'form': form,
        'action': 'Create',
    }
    return render(request, 'campaigns/email_template_form.html', context)


@login_required
def email_template_edit(request, pk):
    """Edit email template"""
    template = get_object_or_404(EmailTemplate, pk=pk)
    
    if request.method == 'POST':
        form = EmailTemplateForm(request.POST, request.FILES, instance=template)
        if form.is_valid():
            template = form.save()
            messages.success(request, f'Email template "{template.name}" updated successfully!')
            return redirect('email_template_list')
    else:
        form = EmailTemplateForm(instance=template)
    
    context = {
        'form': form,
        'template': template,
        'action': 'Edit',
    }
    return render(request, 'campaigns/email_template_form.html', context)


# ============================================
# TRACKING VIEWS
# ============================================

@csrf_exempt
def track_email_open(request, tracking_token):
    """Track email open (1x1 pixel)"""
    try:
        campaign_email = CampaignEmail.objects.get(tracking_token=tracking_token)
        
        # Update email stats
        if campaign_email.status != 'opened':
            campaign_email.status = 'opened'
            campaign_email.opened_at = timezone.now()
        campaign_email.open_count += 1
        campaign_email.save()
        
        # Update campaign stats
        campaign = campaign_email.campaign
        campaign.emails_opened += 1
        campaign.save(update_fields=['emails_opened'])
        
    except CampaignEmail.DoesNotExist:
        pass
    
    # Return 1x1 transparent GIF
    pixel = b'GIF89a\x01\x00\x01\x00\x80\x00\x00\xff\xff\xff\x00\x00\x00!\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;'
    return HttpResponse(pixel, content_type='image/gif')


@csrf_exempt
def track_email_click(request, tracking_token):
    """Track email click and redirect"""
    url = request.GET.get('url', '/')
    
    try:
        campaign_email = CampaignEmail.objects.get(tracking_token=tracking_token)
        
        # Update email stats
        if campaign_email.status != 'clicked':
            campaign_email.status = 'clicked'
            campaign_email.clicked_at = timezone.now()
        campaign_email.click_count += 1
        campaign_email.save()
        
        # Update campaign stats
        campaign = campaign_email.campaign
        campaign.emails_clicked += 1
        campaign.save(update_fields=['emails_clicked'])
        
    except CampaignEmail.DoesNotExist:
        pass
    
    return redirect(url)


# ============================================
# WIDGET API VIEWS
# ============================================

@csrf_exempt
def widget_api(request, widget_code):
    """API endpoint for widget to fetch campaign data"""
    try:
        campaign = Campaign.objects.get(
            widget_code=widget_code,
            widget_enabled=True,
            status='active'
        )
        
        # Check if campaign is within date range
        today = timezone.now().date()
        if not (campaign.start_date <= today <= campaign.end_date):
            return JsonResponse({'error': 'Campaign not active'}, status=404)
        
        data = {
            'campaign_id': campaign.id,
            'name': campaign.name,
            'message': campaign.message_content,
            'config': campaign.widget_config or {},
        }
        
        # Track impression
        campaign.impressions += 1
        campaign.save(update_fields=['impressions'])
        
        return JsonResponse(data)
    except Campaign.DoesNotExist:
        return JsonResponse({'error': 'Campaign not found'}, status=404)


@csrf_exempt
def widget_track_click(request, widget_code):
    """Track widget click"""
    try:
        campaign = Campaign.objects.get(widget_code=widget_code)
        campaign.clicks += 1
        campaign.save(update_fields=['clicks'])
        
        return JsonResponse({'success': True})
    except Campaign.DoesNotExist:
        return JsonResponse({'error': 'Campaign not found'}, status=404)


@csrf_exempt
def widget_track_conversion(request, widget_code):
    """Track widget conversion"""
    try:
        campaign = Campaign.objects.get(widget_code=widget_code)
        campaign.conversions += 1
        
        # Optionally track revenue
        if request.method == 'POST':
            import json
            try:
                data = json.loads(request.body)
                revenue = data.get('revenue', 0)
                if revenue:
                    campaign.revenue += float(revenue)
            except (json.JSONDecodeError, ValueError):
                pass
        
        campaign.save(update_fields=['conversions', 'revenue'])
        
        return JsonResponse({'success': True})
    except Campaign.DoesNotExist:
        return JsonResponse({'error': 'Campaign not found'}, status=404)


# ============================================
# SEGMENT VIEWS
# ============================================

@login_required
def segment_list(request):
    """List all segments"""
    segments = Segment.objects.all().select_related('created_by')
    
    search = request.GET.get('search')
    if search:
        segments = segments.filter(
            Q(name__icontains=search) |
            Q(description__icontains=search)
        )
    
    paginator = Paginator(segments, 12)
    page = request.GET.get('page')
    segments = paginator.get_page(page)
    
    stats = {
        'total_segments': Segment.objects.count(),
        'total_customers': Customer.objects.count(),
    }
    
    context = {
        'segments': segments,
        'stats': stats,
    }
    return render(request, 'campaigns/segment_list.html', context)


@login_required
def segment_detail(request, pk):
    """View segment details"""
    segment = get_object_or_404(Segment, pk=pk)
    
    customers = segment.customers.all()
    
    paginator = Paginator(customers, 20)
    page = request.GET.get('page')
    customers = paginator.get_page(page)
    
    campaigns = segment.campaigns.all()[:5]
    
    context = {
        'segment': segment,
        'customers': customers,
        'campaigns': campaigns,
    }
    return render(request, 'campaigns/segment_detail.html', context)


@login_required
def segment_create(request):
    """Create new segment"""
    if request.method == 'POST':
        form = SegmentForm(request.POST)
        if form.is_valid():
            segment = form.save(commit=False)
            segment.created_by = request.user
            segment.save()
            
            apply_segment_criteria(segment)
            
            messages.success(
                request,
                f'Segment "{segment.name}" created with {segment.customer_count} customers!'
            )
            return redirect('segment_detail', pk=segment.pk)
    else:
        form = SegmentForm()
    
    context = {
        'form': form,
        'action': 'Create',
    }
    return render(request, 'campaigns/segment_form.html', context)


@login_required
def segment_edit(request, pk):
    """Edit existing segment"""
    segment = get_object_or_404(Segment, pk=pk)
    
    if request.method == 'POST':
        form = SegmentForm(request.POST, instance=segment)
        if form.is_valid():
            segment = form.save()
            
            # Reapply segmentation criteria
            apply_segment_criteria(segment)
            
            messages.success(request, f'Segment "{segment.name}" updated successfully!')
            return redirect('segment_detail', pk=segment.pk)
    else:
        # Pre-populate form with criteria
        initial_data = segment.criteria.copy()
        form = SegmentForm(instance=segment, initial=initial_data)
    
    context = {
        'form': form,
        'segment': segment,
        'action': 'Edit',
    }
    return render(request, 'campaigns/segment_form.html', context)


@login_required
def segment_delete(request, pk):
    """Delete segment"""
    segment = get_object_or_404(Segment, pk=pk)
    
    if request.method == 'POST':
        segment_name = segment.name
        segment.delete()
        messages.success(request, f'Segment "{segment_name}" deleted successfully!')
        return redirect('segment_list')
    
    context = {'segment': segment}
    return render(request, 'campaigns/segment_confirm_delete.html', context)


# ============================================
# HELPER FUNCTIONS
# ============================================

def apply_segment_criteria(segment):
    """Apply segmentation criteria to find matching customers"""
    criteria = segment.criteria
    customers = Customer.objects.filter(is_active=True)
    
    if 'age_min' in criteria:
        customers = customers.filter(age__gte=criteria['age_min'])
    if 'age_max' in criteria:
        customers = customers.filter(age__lte=criteria['age_max'])
    if 'job' in criteria and criteria['job']:
        customers = customers.filter(job__icontains=criteria['job'])
    if 'marital_status' in criteria and criteria['marital_status']:
        customers = customers.filter(marital_status=criteria['marital_status'])
    if 'education' in criteria and criteria['education']:
        customers = customers.filter(education=criteria['education'])
    if 'has_credit_card' in criteria:
        customers = customers.filter(has_credit_card=criteria['has_credit_card'])
    if 'has_loan' in criteria:
        customers = customers.filter(has_loan=criteria['has_loan'])
    if 'has_deposit' in criteria:
        customers = customers.filter(has_deposit=criteria['has_deposit'])
    
    segment.customers.set(customers)
    segment.update_customer_count()
    
    return customers.count()
# Add to campaigns/views.py

@login_required
def campaign_analytics(request, pk):
    """Detailed analytics for a campaign"""
    campaign = get_object_or_404(Campaign, pk=pk)
    
    # Calculate costs
    cost_per_impression = 0
    if campaign.impressions > 0:
        cost_per_impression = float(campaign.spent) / campaign.impressions
    
    cost_per_click = 0
    if campaign.clicks > 0:
        cost_per_click = float(campaign.spent) / campaign.clicks
    
    cost_per_conversion = 0
    if campaign.conversions > 0:
        cost_per_conversion = float(campaign.spent) / campaign.conversions
    
    # Calculate remaining budget
    remaining_budget = float(campaign.budget) - float(campaign.spent)
    
    # Calculate budget percentage
    budget_percentage = 0
    if campaign.budget > 0:
        budget_percentage = (float(campaign.spent) / float(campaign.budget)) * 100
    
    # Calculate profit
    profit = float(campaign.revenue) - float(campaign.spent)
    
    # Calculate engagement score (0-100)
    engagement_score = 0
    if campaign.impressions > 0:
        click_score = (campaign.clicks / campaign.impressions) * 50
        conversion_score = (campaign.conversions / max(campaign.clicks, 1)) * 50
        engagement_score = min(100, click_score + conversion_score)
    
    # Get segment statistics
    segment_stats = []
    for segment in campaign.target_segments.all():
        # Get responses for this segment's customers
        segment_customers = segment.customers.all()
        responses = CampaignResponse.objects.filter(
            campaign=campaign,
            customer__in=segment_customers
        )
        
        impressions = responses.filter(
            response_type__in=['delivered', 'opened', 'clicked']
        ).count()
        
        clicks = responses.filter(response_type='clicked').count()
        
        ctr = 0
        if impressions > 0:
            ctr = (clicks / impressions) * 100
        
        segment_stats.append({
            'segment': segment,
            'customer_count': segment.customer_count,
            'impressions': impressions,
            'clicks': clicks,
            'ctr': ctr
        })
    
    # Get top performing customers
    from django.db.models import Count, Q
    top_customers_data = CampaignResponse.objects.filter(
        campaign=campaign
    ).values('customer').annotate(
        impressions=Count('id', filter=Q(response_type__in=['delivered', 'opened'])),
        clicks=Count('id', filter=Q(response_type='clicked'))
    ).order_by('-clicks')[:5]
    
    top_customers = []
    for data in top_customers_data:
        customer = Customer.objects.get(id=data['customer'])
        top_customers.append({
            'customer': customer,
            'impressions': data['impressions'],
            'clicks': data['clicks']
        })
    
    # Get recent responses
    recent_responses = CampaignResponse.objects.filter(
        campaign=campaign
    ).select_related('customer').order_by('-response_date')[:20]
    
    context = {
        'campaign': campaign,
        'cost_per_impression': cost_per_impression,
        'cost_per_click': cost_per_click,
        'cost_per_conversion': cost_per_conversion,
        'remaining_budget': remaining_budget,
        'budget_percentage': budget_percentage,
        'profit': profit,
        'engagement_score': engagement_score,
        'segment_stats': segment_stats,
        'top_customers': top_customers,
        'recent_responses': recent_responses,
    }
    
    return render(request, 'campaigns/campaign_analytics.html', context)


@login_required
def campaign_cost_settings(request, pk):
    """Configure cost settings for a campaign"""
    campaign = get_object_or_404(Campaign, pk=pk)
    
    if request.method == 'POST':
        # Update cost configuration
        cost_per_impression = request.POST.get('cost_per_impression', 0.10)
        cost_per_click = request.POST.get('cost_per_click', 0.50)
        
        # Store in campaign metadata or separate model
        if not campaign.widget_config:
            campaign.widget_config = {}
        
        campaign.widget_config['cost_per_impression'] = float(cost_per_impression)
        campaign.widget_config['cost_per_click'] = float(cost_per_click)
        campaign.save()
        
        messages.success(request, 'Cost settings updated successfully!')
        return redirect('campaign_analytics', pk=pk)
    
    # Get current settings
    current_cpi = 0.10
    current_cpc = 0.50
    
    if campaign.widget_config:
        current_cpi = campaign.widget_config.get('cost_per_impression', 0.10)
        current_cpc = campaign.widget_config.get('cost_per_click', 0.50)
    
    context = {
        'campaign': campaign,
        'current_cpi': current_cpi,
        'current_cpc': current_cpc,
    }
    
    return render(request, 'campaigns/campaign_cost_settings.html', context)


@login_required
def export_campaign_analytics(request, pk):
    """Export campaign analytics as CSV"""
    import csv
    from django.http import HttpResponse
    
    campaign = get_object_or_404(Campaign, pk=pk)
    
    # Create the HttpResponse object with CSV header
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="campaign_{campaign.id}_analytics.csv"'
    
    writer = csv.writer(response)
    
    # Write header
    writer.writerow([
        'Campaign Name',
        'Status',
        'Start Date',
        'End Date',
        'Budget',
        'Spent',
        'Impressions',
        'Clicks',
        'Conversions',
        'CTR %',
        'Conversion Rate %',
        'Cost Per Impression',
        'Cost Per Click',
        'Cost Per Conversion',
        'Revenue',
        'ROI %'
    ])
    
    # Calculate metrics
    cpi = float(campaign.spent) / campaign.impressions if campaign.impressions > 0 else 0
    cpc = float(campaign.spent) / campaign.clicks if campaign.clicks > 0 else 0
    cpcv = float(campaign.spent) / campaign.conversions if campaign.conversions > 0 else 0
    
    # Write data
    writer.writerow([
        campaign.name,
        campaign.get_status_display(),
        campaign.start_date,
        campaign.end_date,
        float(campaign.budget),
        float(campaign.spent),
        campaign.impressions,
        campaign.clicks,
        campaign.conversions,
        campaign.click_through_rate,
        campaign.conversion_rate,
        cpi,
        cpc,
        cpcv,
        float(campaign.revenue),
        campaign.roi
    ])
    
    # Write customer responses
    writer.writerow([])
    writer.writerow(['Customer Interactions'])
    writer.writerow(['Date', 'Customer ID', 'Customer Name', 'Action', 'Channel'])
    
    responses = CampaignResponse.objects.filter(
        campaign=campaign
    ).select_related('customer').order_by('-response_date')
    
    for response in responses:
        writer.writerow([
            response.response_date,
            response.customer.customer_id,
            f"{response.customer.first_name} {response.customer.last_name}",
            response.get_response_type_display(),
            response.channel
        ])
    
    return response
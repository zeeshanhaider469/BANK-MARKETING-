# campaigns/services.py - SQLite Compatible Version
from django.db.models import Q, Count
from django.utils import timezone
from .models import Campaign, CampaignResponse
from customers.models import Customer
from decimal import Decimal

class CampaignMatchingService:
    """Service to match campaigns with customer profiles"""
    
    @staticmethod
    def get_targeted_campaigns_for_customer(customer, limit=3):
        """
        Get campaigns that match the customer's profile
        Returns campaigns ordered by relevance
        """
        today = timezone.now().date()
        
        # Base query: active campaigns with display/widget channel
        # Note: We fetch all and filter in Python because SQLite doesn't support JSONField contains
        campaigns = Campaign.objects.filter(
            status='active',
            start_date__lte=today,
            end_date__gte=today,
            widget_enabled=True
        )
        
        matched_campaigns = []
        
        for campaign in campaigns:
            # Check if campaign has web or widget channel
            channels = campaign.channels if isinstance(campaign.channels, list) else []
            if 'widget' not in channels and 'web' not in channels:
                continue
            
            score = CampaignMatchingService._calculate_match_score(campaign, customer)
            if score > 0:
                matched_campaigns.append({
                    'campaign': campaign,
                    'score': score
                })
        
        # Sort by score (highest first)
        matched_campaigns.sort(key=lambda x: x['score'], reverse=True)
        
        # Return top campaigns
        return [item['campaign'] for item in matched_campaigns[:limit]]
    
    @staticmethod
    def _calculate_match_score(campaign, customer):
        """
        Calculate how well a campaign matches a customer
        Returns score from 0-100
        """
        score = 50  # Base score
        
        # Check if customer is in target segments
        customer_segments = customer.segments.all()
        campaign_segments = campaign.target_segments.all()
        
        if campaign_segments.exists():
            # Check for segment match
            matching_segments = set(customer_segments) & set(campaign_segments)
            if matching_segments:
                score += 30  # Strong match
            else:
                # No direct segment match, check criteria
                criteria_match = CampaignMatchingService._check_criteria_match(
                    campaign, customer
                )
                if criteria_match:
                    score += 15  # Partial match
                else:
                    return 0  # No match
        
        # Boost score based on campaign objective and customer profile
        if campaign.objective == 'upsell':
            # Prefer customers with existing products
            if customer.has_credit_card or customer.has_loan:
                score += 10
        elif campaign.objective == 'conversion':
            # Prefer customers without products
            if not customer.has_credit_card and not customer.has_loan:
                score += 10
        
        # Check if customer already saw this campaign
        already_seen = CampaignResponse.objects.filter(
            campaign=campaign,
            customer=customer,
            response_type__in=['sent', 'delivered', 'opened']
        ).exists()
        
        if already_seen:
            score -= 20  # Reduce score for already seen campaigns
        
        return max(0, min(100, score))  # Clamp between 0-100
    
    @staticmethod
    def _check_criteria_match(campaign, customer):
        """Check if customer matches campaign target criteria"""
        # Get first segment's criteria as reference
        first_segment = campaign.target_segments.first()
        if not first_segment:
            return True  # No criteria, accept all
        
        criteria = first_segment.criteria
        if not criteria or not isinstance(criteria, dict):
            return True
        
        # Check age (with None safety)
        if 'age_min' in criteria:
            if customer.age is None or customer.age < criteria['age_min']:
                return False
        if 'age_max' in criteria:
            if customer.age is None or customer.age > criteria['age_max']:
                return False
        
        # Check job (with None safety)
        if 'job' in criteria and criteria['job']:
            if not customer.job or criteria['job'].lower() not in customer.job.lower():
                return False
        
        # Check marital status (with None safety)
        if 'marital_status' in criteria and criteria['marital_status']:
            if not customer.marital_status or customer.marital_status != criteria['marital_status']:
                return False
        
        # Check education (with None safety)
        if 'education' in criteria and criteria['education']:
            if not customer.education or customer.education != criteria['education']:
                return False
        
        # Check products (these are boolean fields, should not be None)
        if 'has_credit_card' in criteria:
            if customer.has_credit_card != criteria['has_credit_card']:
                return False
        
        if 'has_loan' in criteria:
            if customer.has_loan != criteria['has_loan']:
                return False
        
        if 'has_deposit' in criteria:
            if customer.has_deposit != criteria['has_deposit']:
                return False
        
        return True
    
    @staticmethod
    def track_impression(campaign, customer):
        """Track that customer saw the campaign"""
        # Update campaign impressions
        campaign.impressions += 1
        campaign.save(update_fields=['impressions'])
        
        # Create or update campaign response
        CampaignResponse.objects.get_or_create(
            campaign=campaign,
            customer=customer,
            channel='web',
            defaults={'response_type': 'delivered'}
        )
    
    @staticmethod
    def track_click(campaign, customer):
        """Track that customer clicked on the campaign"""
        # Update campaign clicks
        campaign.clicks += 1
        campaign.save(update_fields=['clicks'])
        
        # Update or create campaign response
        response, created = CampaignResponse.objects.get_or_create(
            campaign=campaign,
            customer=customer,
            channel='web'
        )
        response.response_type = 'clicked'
        response.save()
    
    @staticmethod
    def calculate_cost_per_impression(campaign):
        """Calculate cost per impression for the campaign"""
        if campaign.impressions > 0:
            return float(campaign.spent) / campaign.impressions
        return 0
    
    @staticmethod
    def calculate_cost_per_click(campaign):
        """Calculate cost per click for the campaign"""
        if campaign.clicks > 0:
            return float(campaign.spent) / campaign.clicks
        return 0
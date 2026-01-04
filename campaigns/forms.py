# campaigns/forms.py (COMPLETE VERSION)
from django import forms
from .models import Campaign, Segment, EmailTemplate
import json

class CampaignForm(forms.ModelForm):
    """Enhanced form for creating and editing campaigns"""
    
    channels = forms.MultipleChoiceField(
        choices=Campaign.CHANNEL_CHOICES,
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
        required=True
    )
    
    # Widget configuration fields
    widget_position = forms.ChoiceField(
        required=False,
        choices=[
            ('bottom-right', 'Bottom Right'),
            ('bottom-left', 'Bottom Left'),
            ('top-right', 'Top Right'),
            ('top-left', 'Top Left'),
            ('bottom-center', 'Bottom Center'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),
        initial='bottom-right'
    )
    
    widget_color = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'type': 'color',
            'value': '#667eea'
        }),
        initial='#667eea'
    )
    
    widget_background_color = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'type': 'color',
            'value': '#ffffff'
        }),
        initial='#ffffff'
    )
    
    widget_text_color = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'type': 'color',
            'value': '#333333'
        }),
        initial='#333333'
    )
    
    widget_button_text = forms.CharField(
        required=False,
        max_length=50,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Learn More'
        }),
        initial='Learn More'
    )
    
    widget_show_close = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    widget_animation = forms.ChoiceField(
        required=False,
        choices=[
            ('slide', 'Slide'),
            ('fade', 'Fade'),
            ('bounce', 'Bounce'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),
        initial='slide'
    )
    
    widget_delay = forms.IntegerField(
        required=False,
        min_value=0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': '2000'
        }),
        initial=2000,
        help_text='Delay in milliseconds before showing widget'
    )
    
    widget_action_url = forms.URLField(
        required=False,
        widget=forms.URLInput(attrs={
            'class': 'form-control',
            'placeholder': 'https://example.com/offer'
        })
    )
    
    class Meta:
        model = Campaign
        fields = [
            'name', 'description', 'objective', 'status',
            'target_segments', 'channels', 'message_content',
            'email_template', 'email_subject',
            'widget_enabled',
            'budget', 'start_date', 'end_date'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter campaign name'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Describe your campaign objectives and strategy'
            }),
            'objective': forms.Select(attrs={
                'class': 'form-select'
            }),
            'status': forms.Select(attrs={
                'class': 'form-select'
            }),
            'target_segments': forms.CheckboxSelectMultiple(attrs={
                'class': 'form-check-input'
            }),
            'message_content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 6,
                'placeholder': 'Enter your campaign message'
            }),
            'email_template': forms.Select(attrs={
                'class': 'form-select'
            }),
            'email_subject': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Email subject line'
            }),
            'widget_enabled': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'budget': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '0.00',
                'step': '0.01'
            }),
            'start_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'end_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Set initial channels
        if self.instance and self.instance.pk:
            if isinstance(self.instance.channels, list):
                self.initial['channels'] = self.instance.channels
            
            # Set widget config initial values
            if self.instance.widget_config:
                config = self.instance.widget_config
                self.initial['widget_position'] = config.get('position', 'bottom-right')
                self.initial['widget_color'] = config.get('color', '#667eea')
                self.initial['widget_background_color'] = config.get('backgroundColor', '#ffffff')
                self.initial['widget_text_color'] = config.get('textColor', '#333333')
                self.initial['widget_button_text'] = config.get('buttonText', 'Learn More')
                self.initial['widget_show_close'] = config.get('showCloseButton', True)
                self.initial['widget_animation'] = config.get('animation', 'slide')
                self.initial['widget_delay'] = config.get('delay', 2000)
                self.initial['widget_action_url'] = config.get('actionUrl', '')
        
        # Make optional fields not required
        self.fields['email_template'].required = False
        self.fields['email_subject'].required = False
        self.fields['message_content'].required = False
    
    def clean_channels(self):
        """Convert selected channels to list"""
        channels = self.cleaned_data.get('channels')
        return list(channels) if channels else []
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        channels = cleaned_data.get('channels', [])
        
        if start_date and end_date:
            if end_date < start_date:
                raise forms.ValidationError('End date must be after start date.')
        
        # Validate email requirements
        if 'email' in channels:
            if not cleaned_data.get('email_template'):
                raise forms.ValidationError('Email template is required when email channel is selected.')
        
        return cleaned_data
    
    def save(self, commit=True):
        campaign = super().save(commit=False)
        
        # Build widget config from form fields
        if campaign.widget_enabled:
            campaign.widget_config = {
                'position': self.cleaned_data.get('widget_position', 'bottom-right'),
                'color': self.cleaned_data.get('widget_color', '#667eea'),
                'backgroundColor': self.cleaned_data.get('widget_background_color', '#ffffff'),
                'textColor': self.cleaned_data.get('widget_text_color', '#333333'),
                'buttonText': self.cleaned_data.get('widget_button_text', 'Learn More'),
                'showCloseButton': self.cleaned_data.get('widget_show_close', True),
                'animation': self.cleaned_data.get('widget_animation', 'slide'),
                'delay': self.cleaned_data.get('widget_delay', 2000),
                'actionUrl': self.cleaned_data.get('widget_action_url', ''),
            }
        
        if commit:
            campaign.save()
            self.save_m2m()
        
        return campaign


class SegmentForm(forms.ModelForm):
    """Form for creating and editing segments"""
    
    age_min = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Min age'
        })
    )
    age_max = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Max age'
        })
    )
    
    job = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g., admin, technician'
        })
    )
    
    marital_status = forms.ChoiceField(
        required=False,
        choices=[('', 'Any')] + [
            ('single', 'Single'),
            ('married', 'Married'),
            ('divorced', 'Divorced'),
            ('widowed', 'Widowed'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    education = forms.ChoiceField(
        required=False,
        choices=[('', 'Any')] + [
            ('high_school', 'High School'),
            ('bachelors', 'Bachelors'),
            ('masters', 'Masters'),
            ('phd', 'PhD'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    has_credit_card = forms.ChoiceField(
        required=False,
        choices=[('', 'Any'), ('yes', 'Yes'), ('no', 'No')],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    has_loan = forms.ChoiceField(
        required=False,
        choices=[('', 'Any'), ('yes', 'Yes'), ('no', 'No')],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    has_deposit = forms.ChoiceField(
        required=False,
        choices=[('', 'Any'), ('yes', 'Yes'), ('no', 'No')],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    class Meta:
        model = Segment
        fields = ['name', 'description']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter segment name'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Describe this customer segment'
            }),
        }
    
    def save(self, commit=True):
        segment = super().save(commit=False)
        
        criteria = {}
        
        if self.cleaned_data.get('age_min'):
            criteria['age_min'] = self.cleaned_data['age_min']
        if self.cleaned_data.get('age_max'):
            criteria['age_max'] = self.cleaned_data['age_max']
        if self.cleaned_data.get('job'):
            criteria['job'] = self.cleaned_data['job']
        if self.cleaned_data.get('marital_status'):
            criteria['marital_status'] = self.cleaned_data['marital_status']
        if self.cleaned_data.get('education'):
            criteria['education'] = self.cleaned_data['education']
        if self.cleaned_data.get('has_credit_card'):
            criteria['has_credit_card'] = self.cleaned_data['has_credit_card'] == 'yes'
        if self.cleaned_data.get('has_loan'):
            criteria['has_loan'] = self.cleaned_data['has_loan'] == 'yes'
        if self.cleaned_data.get('has_deposit'):
            criteria['has_deposit'] = self.cleaned_data['has_deposit'] == 'yes'
        
        segment.criteria = criteria
        
        if commit:
            segment.save()
        
        return segment


class EmailTemplateForm(forms.ModelForm):
    """Form for creating and editing email templates"""
    
    class Meta:
        model = EmailTemplate
        fields = [
            'name', 'subject', 'template_type',
            'html_content', 'text_content',
            'preview_image', 'is_active'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Template name'
            }),
            'subject': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Email subject with {{variables}}'
            }),
            'template_type': forms.Select(attrs={
                'class': 'form-select'
            }),
            'html_content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 15,
                'placeholder': 'HTML content with Django template syntax'
            }),
            'text_content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 8,
                'placeholder': 'Plain text version (optional)'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }


class CampaignMetricsForm(forms.ModelForm):
    """Form for updating campaign metrics manually"""
    
    class Meta:
        model = Campaign
        fields = ['impressions', 'clicks', 'conversions', 'revenue', 'spent']
        widgets = {
            'impressions': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'clicks': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'conversions': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'revenue': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
            'spent': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
        }
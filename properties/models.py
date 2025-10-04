from django.contrib.gis.db import models
from django.contrib.gis.geos import Point
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.text import slugify
from accounts.models import User, Agency


class Property(models.Model):
    """Main property model with geospatial support"""
    
    class Category(models.TextChoices):
        RESIDENTIAL = 'residential', 'Residential'
        COMMERCIAL = 'commercial', 'Commercial'
        INDUSTRIAL = 'industrial', 'Industrial'
        HOSPITALITY = 'hospitality', 'Hospitality'
        LAND = 'land', 'Land'
        SPECIAL = 'special', 'Special Purpose'
        SHORT_TERM = 'short_term', 'Short Term Rental'
    
    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        PENDING = 'pending', 'Pending Review'
        APPROVED = 'approved', 'Approved'
        REJECTED = 'rejected', 'Rejected'
        ARCHIVED = 'archived', 'Archived'
    
    class RentFrequency(models.TextChoices):
        DAILY = 'daily', 'Daily'
        WEEKLY = 'weekly', 'Weekly'
        MONTHLY = 'monthly', 'Monthly'
        YEARLY = 'yearly', 'Yearly'
    
    # Basic Information
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField()
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='owned_properties')
    agency = models.ForeignKey(Agency, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Property Classification
    category = models.CharField(max_length=20, choices=Category.choices)
    property_type = models.CharField(max_length=100)  # apartment, godown, office, etc.
    
    # Pricing
    price = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='USD')
    for_sale = models.BooleanField(default=True)
    for_rent = models.BooleanField(default=False)
    rent_frequency = models.CharField(max_length=10, choices=RentFrequency.choices, blank=True)
    
    # Location (PostGIS)
    location = models.PointField(srid=4326)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    country = models.CharField(max_length=100)
    address = models.TextField()
    
    # Property Details
    bedrooms = models.PositiveIntegerField(null=True, blank=True)
    bathrooms = models.PositiveIntegerField(null=True, blank=True)
    parking_spaces = models.PositiveIntegerField(null=True, blank=True)
    land_size = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)  # in sqm
    floor_area = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)  # in sqm
    year_built = models.PositiveIntegerField(null=True, blank=True)
    
    # Additional Features (JSON field for flexibility)
    features = models.JSONField(default=dict, blank=True)  # pool, garden, security, etc.
    
    # Status and Visibility
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    is_paid = models.BooleanField(default=False)
    is_published = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False)
    admin_override = models.BooleanField(default=False)  # Admin can override visibility rules
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'properties'
        indexes = [
            # GIST index for geospatial queries
            models.Index(fields=['location'], name='properties_location_gist'),
            # B-tree indexes for common queries
            models.Index(fields=['is_published', 'is_paid']),
            models.Index(fields=['created_at']),
            models.Index(fields=['price']),
            models.Index(fields=['category']),
            models.Index(fields=['for_sale']),
            models.Index(fields=['for_rent']),
            models.Index(fields=['is_featured']),
            # Partial index for active listings
            models.Index(
                fields=['created_at'],
                condition=models.Q(is_published=True, is_paid=True),
                name='active_listings_idx'
            ),
        ]
        ordering = ['-created_at']
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)
    
    def __str__(self):
        return self.title
    
    @property
    def is_visible(self):
        """Property is visible if paid and published OR admin override"""
        return (self.is_paid and self.is_published) or self.admin_override


class MediaAsset(models.Model):
    """Media assets for properties"""
    
    class Kind(models.TextChoices):
        IMAGE = 'image', 'Image'
        VIDEO = 'video', 'Video'
    
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='media_assets')
    uploader = models.ForeignKey(User, on_delete=models.CASCADE)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    url = models.URLField()  # Cloudinary URL
    width = models.PositiveIntegerField(null=True, blank=True)
    height = models.PositiveIntegerField(null=True, blank=True)
    duration = models.PositiveIntegerField(null=True, blank=True)  # for videos, in seconds
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'media_assets'
        indexes = [
            models.Index(fields=['property']),
            models.Index(fields=['kind']),
            models.Index(fields=['is_primary']),
            models.Index(fields=['created_at']),
        ]
        ordering = ['-is_primary', 'created_at']
    
    def __str__(self):
        return f"{self.property.title} - {self.kind}"


class Booking(models.Model):
    """Property viewing bookings"""
    
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        CONFIRMED = 'confirmed', 'Confirmed'
        DECLINED = 'declined', 'Declined'
        CANCELLED = 'cancelled', 'Cancelled'
        COMPLETED = 'completed', 'Completed'
    
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='bookings')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    scheduled_datetime = models.DateTimeField()
    note = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'bookings'
        indexes = [
            models.Index(fields=['property']),
            models.Index(fields=['user']),
            models.Index(fields=['status']),
            models.Index(fields=['scheduled_datetime']),
            models.Index(fields=['created_at']),
        ]
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.email} - {self.property.title} - {self.scheduled_datetime}"


class Contract(models.Model):
    """Commission contracts between agents and sellers"""
    
    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        ACTIVE = 'active', 'Active'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'
    
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='contracts')
    agent = models.ForeignKey(User, on_delete=models.CASCADE, related_name='agent_contracts')
    seller = models.ForeignKey(User, on_delete=models.CASCADE, related_name='seller_contracts')
    commission_rate = models.DecimalField(
        max_digits=5, 
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )  # Percentage
    terms = models.TextField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'contracts'
        indexes = [
            models.Index(fields=['property']),
            models.Index(fields=['agent']),
            models.Index(fields=['seller']),
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"Contract: {self.property.title} - {self.commission_rate}%"


class Commission(models.Model):
    """Commission payouts"""
    
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PAID = 'paid', 'Paid'
        CANCELLED = 'cancelled', 'Cancelled'
    
    contract = models.ForeignKey(Contract, on_delete=models.CASCADE, related_name='commissions')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='USD')
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'commissions'
        indexes = [
            models.Index(fields=['contract']),
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"Commission: {self.amount} {self.currency} - {self.status}"

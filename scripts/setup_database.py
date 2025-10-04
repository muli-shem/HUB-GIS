#!/usr/bin/env python
"""
Database setup script for EstateHub
Run this script to create initial database structure and sample data
"""

import os
import sys
import django
from decimal import Decimal
from django.contrib.gis.geos import Point

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'estatehub.settings')
django.setup()

from django.contrib.auth import get_user_model
from accounts.models import Agency
from properties.models import Property, MediaAsset, Contract
from payments.models import Wallet

User = get_user_model()

def create_sample_data():
    """Create sample data for development"""
    
    print("Creating sample users...")
    
    # Create admin user
    admin_user, created = User.objects.get_or_create(
        email='admin@estatehub.com',
        defaults={
            'first_name': 'Admin',
            'last_name': 'User',
            'role': 'admin',
            'is_staff': True,
            'is_superuser': True,
            'is_verified': True
        }
    )
    if created:
        admin_user.set_password('admin123')
        admin_user.save()
        print(f"Created admin user: {admin_user.email}")
    
    # Create sample agency
    agency, created = Agency.objects.get_or_create(
        name='Prime Real Estate',
        defaults={
            'description': 'Leading real estate agency in the city',
            'email': 'info@primerealestate.com',
            'phone': '+1234567890',
            'address': '123 Main Street, City Center',
            'license_number': 'RE-2024-001',
            'is_verified': True
        }
    )
    if created:
        print(f"Created agency: {agency.name}")
    
    # Create sample agent
    agent_user, created = User.objects.get_or_create(
        email='agent@estatehub.com',
        defaults={
            'first_name': 'John',
            'last_name': 'Agent',
            'role': 'agent',
            'phone': '+1234567891',
            'is_verified': True
        }
    )
    if created:
        agent_user.set_password('agent123')
        agent_user.save()
        agency.agents.add(agent_user)
        print(f"Created agent user: {agent_user.email}")
    
    # Create sample seller
    seller_user, created = User.objects.get_or_create(
        email='seller@estatehub.com',
        defaults={
            'first_name': 'Jane',
            'last_name': 'Seller',
            'role': 'seller',
            'phone': '+1234567892',
            'is_verified': True
        }
    )
    if created:
        seller_user.set_password('seller123')
        seller_user.save()
        print(f"Created seller user: {seller_user.email}")
    
    # Create sample buyer
    buyer_user, created = User.objects.get_or_create(
        email='buyer@estatehub.com',
        defaults={
            'first_name': 'Bob',
            'last_name': 'Buyer',
            'role': 'buyer',
            'phone': '+1234567893',
            'is_verified': True
        }
    )
    if created:
        buyer_user.set_password('buyer123')
        buyer_user.save()
        print(f"Created buyer user: {buyer_user.email}")
    
    # Create wallets for users
    for user in [admin_user, agent_user, seller_user, buyer_user]:
        wallet, created = Wallet.objects.get_or_create(
            user=user,
            defaults={'balance': Decimal('1000.00')}
        )
        if created:
            print(f"Created wallet for {user.email}")
    
    # Create sample properties
    print("Creating sample properties...")
    
    sample_properties = [
        {
            'title': 'Luxury Downtown Apartment',
            'description': 'Beautiful 2-bedroom apartment in the heart of downtown with stunning city views.',
            'category': 'residential',
            'property_type': 'apartment',
            'price': Decimal('450000.00'),
            'for_sale': True,
            'for_rent': False,
            'location': Point(-74.0060, 40.7128),  # New York coordinates
            'city': 'New York',
            'state': 'NY',
            'country': 'USA',
            'address': '123 Broadway, New York, NY 10001',
            'bedrooms': 2,
            'bathrooms': 2,
            'parking_spaces': 1,
            'floor_area': Decimal('1200.00'),
            'year_built': 2020,
            'features': {
                'amenities': ['gym', 'pool', 'concierge', 'rooftop_terrace'],
                'appliances': ['dishwasher', 'washer_dryer', 'central_ac']
            },
            'is_paid': True,
            'is_published': True,
            'owner': seller_user,
            'agency': agency
        },
        {
            'title': 'Suburban Family Home',
            'description': 'Spacious 4-bedroom family home with large backyard and garage.',
            'category': 'residential',
            'property_type': 'house',
            'price': Decimal('650000.00'),
            'for_sale': True,
            'for_rent': True,
            'rent_frequency': 'monthly',
            'location': Point(-74.2591, 40.7282),  # New Jersey coordinates
            'city': 'Newark',
            'state': 'NJ',
            'country': 'USA',
            'address': '456 Oak Street, Newark, NJ 07102',
            'bedrooms': 4,
            'bathrooms': 3,
            'parking_spaces': 2,
            'land_size': Decimal('800.00'),
            'floor_area': Decimal('2500.00'),
            'year_built': 2015,
            'features': {
                'amenities': ['garden', 'garage', 'fireplace'],
                'appliances': ['dishwasher', 'washer_dryer']
            },
            'is_paid': True,
            'is_published': True,
            'owner': seller_user,
            'agency': agency
        },
        {
            'title': 'Commercial Office Space',
            'description': 'Modern office space perfect for startups and small businesses.',
            'category': 'commercial',
            'property_type': 'office',
            'price': Decimal('3500.00'),
            'for_sale': False,
            'for_rent': True,
            'rent_frequency': 'monthly',
            'location': Point(-74.0445, 40.6892),  # Brooklyn coordinates
            'city': 'Brooklyn',
            'state': 'NY',
            'country': 'USA',
            'address': '789 Business Ave, Brooklyn, NY 11201',
            'parking_spaces': 5,
            'floor_area': Decimal('1800.00'),
            'year_built': 2018,
            'features': {
                'amenities': ['elevator', 'security', 'conference_rooms'],
                'appliances': ['central_ac', 'high_speed_internet']
            },
            'is_paid': True,
            'is_published': True,
            'owner': seller_user,
            'agency': agency
        }
    ]
    
    for prop_data in sample_properties:
        property_obj, created = Property.objects.get_or_create(
            title=prop_data['title'],
            defaults=prop_data
        )
        if created:
            print(f"Created property: {property_obj.title}")
            
            # Create sample contract for the property
            contract, created = Contract.objects.get_or_create(
                property=property_obj,
                agent=agent_user,
                seller=seller_user,
                defaults={
                    'commission_rate': Decimal('5.00'),
                    'terms': 'Standard commission agreement for property sale/rental',
                    'status': 'active'
                }
            )
            if created:
                print(f"Created contract for {property_obj.title}")
    
    print("Sample data creation completed!")

if __name__ == '__main__':
    create_sample_data()

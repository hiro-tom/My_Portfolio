#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Test data creation script"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'portfolio.settings')
django.setup()

from portfolio_app.models import User, Profile

# Admin user role setup
admin = User.objects.filter(username='admin').first()
if admin:
    admin.role = 'ADMIN'
    admin.save()
    print("Admin user role updated to ADMIN")

# Create or update profile
profile, created = Profile.objects.get_or_create(
    defaults={
        'name': 'Portfolio User',
        'catchphrase': 'Django Developer',
        'current_position': 'Senior Engineer',
        'years_experience': 5,
        'prefecture': 'Tokyo',
        'bio': 'This is a test portfolio.',
        'is_public': True,
    }
)

if created:
    print("Profile created successfully")
else:
    print("Profile already exists")

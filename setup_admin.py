#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Setup admin user"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'portfolio.settings')
django.setup()

from portfolio_app.models import User

# Check admin user
admin = User.objects.filter(username='admin').first()
if admin:
    print(f"Admin user exists: {admin.username}")
    print(f"Admin role: {admin.role}")
    print(f"Admin is_enabled: {admin.is_enabled}")
    # Set password
    admin.set_password('admin123')
    admin.role = 'ADMIN'
    admin.is_enabled = True
    admin.save()
    print("Admin user updated with password: admin123")
else:
    print("Admin user not found. Creating...")
    admin = User.objects.create_user(
        username='admin',
        password='admin123',
        email='admin@example.com',
        role='ADMIN',
        is_staff=True,
        is_superuser=True,
        is_enabled=True
    )
    print(f"Admin user created: {admin.username}")

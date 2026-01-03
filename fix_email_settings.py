#!/usr/bin/env python
"""
メール設定のポートとTLS/SSL設定を修正するスクリプト
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'portfolio.settings')
django.setup()

from portfolio_app.models import EmailSettings

settings = EmailSettings.objects.first()
if settings:
    print(f"現在の設定:")
    print(f"  ポート: {settings.smtp_port}")
    print(f"  TLS使用: {settings.smtp_use_tls}")
    print(f"  SSL使用: {settings.smtp_use_ssl}")
    
    # ポート465の場合はSSLに設定
    if settings.smtp_port == 465:
        settings.smtp_use_tls = False
        settings.smtp_use_ssl = True
        print("\n修正: ポート465用にSSLを有効化、TLSを無効化")
    # ポート587の場合はTLSに設定
    elif settings.smtp_port == 587:
        settings.smtp_use_tls = True
        settings.smtp_use_ssl = False
        print("\n修正: ポート587用にTLSを有効化、SSLを無効化")
    
    settings.save()
    
    print(f"\n修正後の設定:")
    print(f"  ポート: {settings.smtp_port}")
    print(f"  TLS使用: {settings.smtp_use_tls}")
    print(f"  SSL使用: {settings.smtp_use_ssl}")
    print("\n✅ メール設定を修正しました")
else:
    print("❌ メール設定が見つかりません")

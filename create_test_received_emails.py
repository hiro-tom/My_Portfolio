#!/usr/bin/env python
"""
Test script to verify received email functionality
"""
import os
import sys
import django

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'portfolio.settings')
django.setup()

from datetime import datetime, timedelta
from portfolio_app.models import ReceivedEmail
from django.utils import timezone

def create_test_received_emails():
    """Create test received emails for testing."""
    test_emails = [
        {
            'uid': 'uid_001',
            'from_address': 'client1@example.com',
            'from_name': 'クライアント1 太郎',
            'to_addresses': 'admin@portfolio.local',
            'cc_addresses': '',
            'bcc_addresses': '',
            'subject': '【プロジェクト確認】新規案件について',
            'body': '''いつもお世話になっております。

クライアント1 太郎です。

先日お話しした新規案件について、
詳細条件をお送りいたします。

【案件概要】
・プロジェクト期間：2026年2月～2026年5月
・予算：○○万円
・要件：フルスタック開発（フロントエンド・バックエンド）

ご確認のほど、よろしくお願いいたします。

---
クライアント1 太郎
クライアント企業 営業部
Tel: 03-XXXX-XXXX
Email: client1@example.com''',
            'html_body': '',
            'received_at': timezone.now() - timedelta(days=2),
            'is_read': False,
        },
        {
            'uid': 'uid_002',
            'from_address': 'hr@company.jp',
            'from_name': 'Company HR Team',
            'to_addresses': 'admin@portfolio.local',
            'cc_addresses': '',
            'bcc_addresses': '',
            'subject': '契約更新手続きのお知らせ',
            'body': '''お疲れ様です。

HR部門です。

現在の契約が次月で満期となります。
更新手続きについて、以下のリンクからご対応ください。

https://hr.company.jp/contract/renewal

期限：2026年1月15日

ご質問等ありましたら、お気軽にお問い合わせください。

よろしくお願いいたします。''',
            'html_body': '',
            'received_at': timezone.now() - timedelta(days=1),
            'is_read': False,
        },
        {
            'uid': 'uid_003',
            'from_address': 'support@tool.jp',
            'from_name': 'ツールサポートチーム',
            'to_addresses': 'admin@portfolio.local',
            'cc_addresses': '',
            'bcc_addresses': '',
            'subject': '【重要】セキュリティ更新が利用可能です',
            'body': '''このメールはシステムメッセージです。

ツールのセキュリティアップデートがリリースされました。

【バージョン】2.5.1
【内容】セキュリティ脆弱性の修正

アップデートは以下から実施してください：
https://tool.jp/download/2.5.1

サポートチーム一同''',
            'html_body': '',
            'received_at': timezone.now() - timedelta(hours=5),
            'is_read': True,
        },
    ]
    
    created_count = 0
    for email_data in test_emails:
        email, created = ReceivedEmail.objects.get_or_create(
            uid=email_data['uid'],
            defaults=email_data
        )
        if created:
            created_count += 1
            print(f'✓ Created: {email.subject} ({email.from_name})')
        else:
            print(f'- Already exists: {email.subject}')
    
    print(f'\n合計: {created_count}件のテストメールを作成しました。')
    print(f'データベースには現在 {ReceivedEmail.objects.count()}件のメールが保存されています。')

if __name__ == '__main__':
    create_test_received_emails()

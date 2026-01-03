#!/usr/bin/env python
"""
Create test emails with proper Japanese encoding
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
    """Create test received emails with proper encoding."""
    test_emails = [
        {
            'uid': 'test_001',
            'from_address': 'client1@example.com',
            'from_name': '山田太郎',
            'to_addresses': 'admin@portfolio.local',
            'cc_addresses': '',
            'bcc_addresses': '',
            'subject': 'プロジェクト提案のご確認について',
            'body': '''いつもお世話になっております。

山田太郎です。

先日のお打ち合わせの件、
プロジェクト提案書をお送りいたします。

【プロジェクト概要】
・期間: 2026年2月～2026年5月
・予算: 3,000,000円
・内容: フルスタック開発（React + Django）

ご確認のほど、よろしくお願いいたします。

---
山田太郎
YMD株式会社 営業部
Tel: 03-XXXX-XXXX
Email: client1@example.com''',
            'html_body': '',
            'received_at': timezone.now() - timedelta(days=2),
            'is_read': False,
        },
        {
            'uid': 'test_002',
            'from_address': 'info@company.jp',
            'from_name': '鈴木花子',
            'to_addresses': 'admin@portfolio.local',
            'cc_addresses': 'manager@company.jp',
            'bcc_addresses': '',
            'subject': '契約更新手続きについてのご連絡',
            'body': '''お疲れ様です。

人事部の鈴木花子です。

現在のご契約が次月末で満期となります。
以下の期限までに更新手続きをお願いいたします。

【更新期限】2026年1月31日
【手続き方法】専用ポータルサイトからのお手続き
https://company.jp/contract/renewal

ご不明な点はお気軽にお問い合わせください。

よろしくお願いいたします。

---
鈴木花子
YMD株式会社 人事部''',
            'html_body': '',
            'received_at': timezone.now() - timedelta(days=1),
            'is_read': False,
        },
        {
            'uid': 'test_003',
            'from_address': 'support@platform.jp',
            'from_name': 'サポートチーム',
            'to_addresses': 'admin@portfolio.local',
            'cc_addresses': '',
            'bcc_addresses': '',
            'subject': '【重要】セキュリティ更新が利用可能です',
            'body': '''このメールはシステムメッセージです。

サポートチームです。

開発プラットフォームのセキュリティアップデートがリリースされました。

【更新内容】
・セキュリティ脆弱性の修正（3件）
・パフォーマンス向上
・UI/UX の改善

【更新バージョン】
version 2.5.2

【更新手順】
1. 管理画面にログイン
2. 設定 > システム更新
3. 「今すぐ更新」ボタンをクリック

推奨される更新です。
ご対応よろしくお願いいたします。

---
サポートチーム一同''',
            'html_body': '',
            'received_at': timezone.now() - timedelta(hours=5),
            'is_read': True,
        },
        {
            'uid': 'test_004',
            'from_address': 'developer@opensource.org',
            'from_name': 'Open Source Developer',
            'to_addresses': 'admin@portfolio.local',
            'cc_addresses': '',
            'bcc_addresses': '',
            'subject': 'Django ライブラリの新バージョンリリース',
            'body': '''We are pleased to announce the release of Django 5.0.

This release includes:
- Performance improvements
- New database features
- Enhanced security

Visit https://www.djangoproject.com/ for more information.

Best regards,
The Django Team''',
            'html_body': '',
            'received_at': timezone.now() - timedelta(hours=12),
            'is_read': True,
        },
        {
            'uid': 'test_005',
            'from_address': 'admin@monitor.jp',
            'from_name': 'システム監視',
            'to_addresses': 'admin@portfolio.local',
            'cc_addresses': '',
            'bcc_addresses': '',
            'subject': '【警告】サーバーリソース使用率が高くなっています',
            'body': '''自動システム監視メール

現在のサーバーリソース使用状況:

【CPU使用率】 85%
【メモリ使用率】 78%
【ディスク使用率】 92%

対応をお願いいたします。

---
自動監視システム''',
            'html_body': '',
            'received_at': timezone.now() - timedelta(hours=1),
            'is_read': False,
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

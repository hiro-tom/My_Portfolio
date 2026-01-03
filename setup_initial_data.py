"""
初期データセットアップスクリプト
このスクリプトを実行して初期データを作成できます

python manage.py shell < setup_initial_data.py
"""

from portfolio_app.models import (
    User, Profile, Summary, SkillCategory, Skill, Tag, 
    Project, Management, Output, Certification
)
from django.utils import timezone
from datetime import date, timedelta

# Admin ユーザーの role を ADMIN に設定
admin_user = User.objects.filter(username='admin').first()
if admin_user:
    admin_user.role = 'ADMIN'
    admin_user.save()
    print("✓ Admin ユーザーを ADMIN ロールに設定しました")

# Profile を作成
profile, created = Profile.objects.get_or_create(
    defaults={
        'name': 'サンプル太郎',
        'catchphrase': 'Python / Django エンジニア',
        'current_position': 'シニアエンジニア',
        'years_experience': 5,
        'prefecture': '東京都',
        'bio': '転職活動向けのポートフォリオサイトです。\nこのサイトで職務経歴、スキル、実績などを紹介しています。',
        'is_public': True,
    }
)
if created:
    print("✓ Profile を作成しました")
else:
    print("✓ Profile は既に存在します")

# Summary を作成
summary, created = Summary.objects.get_or_create(
    defaults={
        'content': '''5年以上のPython/Django開発経験があります。
小規模スタートアップから大規模エンタープライズまで、
様々な規模のプロジェクトに携わってきました。
バックエンド開発が主な業務ですが、フロントエンドも対応可能です。
アジャイル開発、Docker/Kubernetes環境での開発経験も豊富です。''',
        'strengths': 'Python,Django,JavaScript,SQL,Docker,AWS,アジャイル開発',
        'is_public': True,
    }
)
if created:
    print("✓ Summary を作成しました")
else:
    print("✓ Summary は既に存在します")

# スキルカテゴリを作成
categories = {
    '言語': 1,
    'フレームワーク': 2,
    'データベース': 3,
    'クラウド': 4,
}

for cat_name, order in categories.items():
    SkillCategory.objects.get_or_create(
        name=cat_name,
        defaults={'display_order': order}
    )
print(f"✓ {len(categories)} 個のスキルカテゴリを作成しました")

# スキルを追加
skills_data = [
    ('言語', 'Python', 5, 5),
    ('言語', 'JavaScript', 3, 4),
    ('言語', 'SQL', 4, 4),
    ('フレームワーク', 'Django', 5, 5),
    ('フレームワーク', 'React', 2, 3),
    ('データベース', 'PostgreSQL', 4, 4),
    ('データベース', 'Redis', 2, 3),
    ('クラウド', 'AWS', 3, 4),
    ('クラウド', 'Docker', 3, 4),
]

for cat_name, skill_name, years, level in skills_data:
    category = SkillCategory.objects.get(name=cat_name)
    Skill.objects.get_or_create(
        category=category,
        name=skill_name,
        defaults={
            'years_experience': years,
            'level': level,
            'is_public': True,
            'display_order': 0,
        }
    )
print(f"✓ {len(skills_data)} 個のスキルを作成しました")

# タグを作成
tags_data = ['Python', 'Django', 'PostgreSQL', 'Docker', 'AWS', 'React', 'JavaScript']
for tag_name in tags_data:
    Tag.objects.get_or_create(name=tag_name)
print(f"✓ {len(tags_data)} 個のタグを作成しました")

# サンプルプロジェクトを作成
projects = [
    {
        'name': 'ECサイトシステム開発',
        'company': 'ABC商社',
        'position': 'リードエンジニア',
        'team_size': 8,
        'overview': '大規模ECサイトの構築・保守',
        'tags': ['Python', 'Django', 'PostgreSQL', 'Docker'],
    },
    {
        'name': '社員管理システム',
        'company': 'XYZ企業',
        'position': 'SE',
        'team_size': 4,
        'overview': 'クラウドベースの社員管理システム開発',
        'tags': ['Python', 'Django', 'AWS'],
    },
]

for i, proj_data in enumerate(projects):
    start_date = date.today() - timedelta(days=365 * (3 - i))
    end_date = start_date + timedelta(days=180)
    
    project, created = Project.objects.get_or_create(
        name=proj_data['name'],
        company=proj_data['company'],
        defaults={
            'start_date': start_date,
            'end_date': end_date,
            'position': proj_data['position'],
            'team_size': proj_data['team_size'],
            'overview': proj_data['overview'],
            'challenge': 'スケーラビリティとパフォーマンスの最適化',
            'implementation': 'マイクロサービスアーキテクチャの導入',
            'achievement': 'レスポンスタイム 50% 削減、トラフィック 3 倍対応',
            'is_public': True,
            'display_order': i,
        }
    )
    if created:
        # タグを追加
        for tag_name in proj_data['tags']:
            tag = Tag.objects.get(name=tag_name)
            project.tags.add(tag)

print(f"✓ {len(projects)} 個のプロジェクトを作成しました")

# マネジメント実績を追加
Management.objects.get_or_create(
    title='新人エンジニア育成',
    defaults={
        'num_managed': 3,
        'description': '3名の新人エンジニアのオンボーディングと技術指導を実施。\n6ヶ月で全員が独立して案件に対応できるレベルまで成長。',
        'is_public': True,
        'display_order': 0,
    }
)
print("✓ マネジメント実績を作成しました")

# 成果物を追加
Output.objects.get_or_create(
    title='ポートフォリオサイト',
    defaults={
        'description': 'Django + PostgreSQL で構築した転職活動向けポートフォリオサイト',
        'output_type': 'APP',
        'url': 'https://github.com/example/portfolio-site',
        'is_public': True,
        'display_order': 0,
    }
)
print("✓ 成果物を作成しました")

# 資格を追加
Certification.objects.get_or_create(
    name='AWS認定ソリューションアーキテクト – アソシエイト',
    defaults={
        'issuer': 'Amazon Web Services',
        'issue_date': date(2023, 6, 15),
        'credential_id': 'AWS-CERT-12345',
        'is_public': True,
        'display_order': 0,
    }
)
print("✓ 資格を作成しました")

print("\n✅ 初期データセットアップが完了しました！")
print("https://localhost:8000/admin/ からログインして確認してください")

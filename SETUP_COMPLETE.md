# プロジェクト初期化完了

✅ **Django + PostgreSQL ポートフォリオサイト**の初期化が完了しました。

## 完成した構成

```
My_portfolio_python_Django/
├── manage.py                          # Django 管理コマンド
├── requirements.txt                   # Python 依存関係
├── README.md                          # 詳細ドキュメント
├── .env.example                       # 環境変数テンプレート
│
├── portfolio/                         # Django プロジェクト設定
│   ├── settings.py                    # Django 設定（DB, INSTALLED_APPS等）
│   ├── urls.py                        # プロジェクト URL ルーティング
│   ├── wsgi.py                        # WSGI 設定
│   ├── asgi.py                        # ASGI 設定
│   └── __init__.py
│
├── portfolio_app/                     # メイン Django アプリ
│   ├── models.py                      # 13個のモデル実装
│   │   - User（拡張）/ Profile / Summary / Skill
│   │   - SkillCategory / Project / Management / Output
│   │   - Certification / Attachment / AccessRequest / AuditLog
│   ├── views.py                       # 25+ 個のビュー実装
│   │   - 認証系: login, logout, password_change, request_access
│   │   - VIEWER: portfolio_view（1ページ表示）
│   │   - ADMIN: 管理画面全般
│   ├── forms.py                       # 10個のフォーム
│   ├── urls.py                        # URL ルーティング（25+ エンドポイント）
│   ├── admin.py                       # Django Admin カスタマイズ
│   ├── apps.py                        # アプリ設定
│   ├── utils.py                       # ユーティリティ関数
│   ├── migrations/
│   │   ├── __init__.py
│   │   └── 0001_initial.py            # 自動生成マイグレーション
│   └── __init__.py
│
├── templates/                         # HTML テンプレート
│   ├── base.html                      # ベーステンプレート（Bootstrap）
│   ├── auth/
│   │   ├── login.html                 # ログインページ
│   │   ├── password_change.html       # パスワード変更
│   │   └── request_access.html        # 閲覧申請フォーム
│   ├── portfolio/
│   │   └── view.html                  # 1ページポートフォリオ表示
│   └── admin/
│       ├── dashboard.html             # 管理ダッシュボード
│       ├── profile_edit.html          # プロフィール編集
│       ├── summary_edit.html          # 職務要約編集
│       ├── skills_list.html           # スキル一覧
│       ├── skill_edit.html            # スキル編集
│       ├── projects_list.html         # 案件一覧
│       ├── project_edit.html          # 案件編集
│       ├── management_list.html       # マネジメント管理
│       ├── outputs_list.html          # 成果物管理
│       ├── certifications_list.html   # 資格管理
│       ├── attachments_list.html      # 添付資料管理
│       ├── attachment_edit.html       # 添付資料編集
│       ├── access_requests_list.html  # 申請一覧
│       ├── access_request_detail.html # 申請詳細（承認/却下）
│       ├── users_list.html            # ビューアー管理
│       └── audit_logs.html            # 監査ログ
│
├── static/                            # CSS, JS, 画像用
├── media/                             # アップロードファイル用
├── logs/                              # ログファイル出力用
│
└── db.sqlite3                         # SQLite データベース（開発用）
```

## 実装済み機能

### 認証・権限管理
✅ User 拡張（role, expires_at, failed_count, locked_until）
✅ ログイン/ログアウト
✅ パスワード変更
✅ ログイン失敗回数による一時ロック（5回/10分）
✅ ADMIN/VIEWER ロール分離

### 閲覧機能（VIEWER）
✅ 1ページポートフォリオ表示
✅ プロフィール、職務要約、スキル表示
✅ 案件実績をテーブル表示（詳細はアコーディオン展開）
✅ マネジメント実績、成果物、資格表示
✅ PDF 添付ファイルの表示/ダウンロード制御
✅ 公開/非公開、有効期限制御

### 管理機能（ADMIN）
✅ プロフィール編集
✅ 職務要約編集
✅ スキル管理（CRUD）
✅ 案件管理（CRUD）
✅ マネジメント実績管理
✅ 成果物管理
✅ 資格管理
✅ 添付資料管理（公開、ダウンロード許可、期限設定）
✅ 閲覧申請管理（申請一覧、詳細、承認、却下）
✅ VIEWERユーザー管理
✅ 監査ログ参照

### セキュリティ
✅ 全ページ認証必須（未ログイン→ログイン画面）
✅ URL直叩き対策（role チェック）
✅ 権限違反時 403 返却
✅ CSRF対策（Django標準）
✅ パスワード暗号化（Django標準 PBKDF2）
✅ 監査ログ記録（LOGIN, LOGOUT, VIEW, DOWNLOAD, EDIT, DELETE, APPROVE, REJECT）

### データベース
✅ PostgreSQL 対応（デフォルトは SQLite）
✅ 13個のモデル実装
✅ マイグレーション自動生成済

## クイックスタート

### 1. Python 環境確認

```bash
cd d:\WorkSpace\My_portfolio_python_Django
.venv\Scripts\python.exe --version
```

### 2. 初期データセットアップ（オプション）

```bash
.venv\Scripts\python.exe manage.py shell < setup_initial_data.py
```

### 3. 開発サーバー起動

```bash
.venv\Scripts\python.exe manage.py runserver
```

### 4. ブラウザアクセス

- **管理画面**: http://localhost:8000/admin/
- **ログイン**: http://localhost:8000/login
- **ポートフォリオ**: http://localhost:8000/

## ログインテスト

### 管理者ユーザー
- **ユーザー名**: admin
- **初期パスワード**: (createsuperuser で設定)

### 閲覧ユーザーの追加方法

1. ログイン画面の「アクセス申請はこちら」から申請
2. 管理画面 `/admin/access-requests` で申請を承認
3. 自動生成される ID/パスワードで VIEWER ユーザーがログイン可能

## PostgreSQL への切り替え

### 1. PostgreSQL インストール・起動

```bash
# Docker で起動する場合
docker run -d --name portfolio-postgres \
  -e POSTGRES_DB=portfolio_db \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=postgres \
  -p 5432:5432 \
  postgres:15
```

### 2. settings.py 更新

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'portfolio_db',
        'USER': 'postgres',
        'PASSWORD': 'postgres',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

### 3. マイグレーション

```bash
python manage.py migrate
python manage.py createsuperuser
```

## URL エンドポイント一覧

### 認証（未ログイン可）
- `POST /login` - ログイン
- `GET /request-access` - 申請フォーム
- `POST /request-access` - 申請登録

### ログイン後共通
- `POST /logout` - ログアウト
- `GET /password` - パスワード変更ページ
- `POST /password` - パスワード更新

### VIEWER
- `GET /` - ポートフォリオ表示
- `GET /attachment/<id>/view` - PDF 表示
- `GET /attachment/<id>/download` - PDF ダウンロード

### ADMIN
- `GET /admin/` - ダッシュボード
- `/admin/profile/*` - プロフィール管理
- `/admin/summary/*` - 職務要約管理
- `/admin/skills/*` - スキル管理
- `/admin/projects/*` - 案件管理
- `/admin/management` - マネジメント管理
- `/admin/outputs` - 成果物管理
- `/admin/certifications` - 資格管理
- `/admin/attachments/*` - 添付資料管理
- `/admin/access-requests/*` - 申請管理
- `/admin/users` - ユーザー管理
- `/admin/audit` - 監査ログ

## トラブルシューティング

### マイグレーションエラー
```bash
# マイグレーション状態確認
python manage.py showmigrations

# リセット（開発環境のみ）
rm portfolio_app/migrations/0001_initial.py
python manage.py makemigrations portfolio_app
python manage.py migrate --fake-initial
```

### ポート使用中
```bash
# 別のポートで起動
python manage.py runserver 8080
```

### DB 接続エラー
```bash
# SQLite に戻す
# settings.py で DATABASES を更新してから
python manage.py migrate
```

## 次のステップ

### 本番デプロイメント時に実施すべき項目

1. **環境変数設定**
   - `.env` ファイル作成
   - `SECRET_KEY` 変更
   - `DEBUG = False`

2. **データベース**
   - PostgreSQL に切り替え
   - スケーラビリティ設定

3. **セキュリティ**
   - HTTPS/SSL 証明書設定
   - CSRF_TRUSTED_ORIGINS 設定
   - SECURE_SSL_REDIRECT = True
   - SESSION_COOKIE_SECURE = True

4. **ファイルストレージ**
   - S3 互換ストレージに変更
   - django-storages インストール

5. **Web サーバー**
   - Gunicorn + Nginx 構成
   - ロードバランサー設定

6. **モニタリング**
   - ログ集約
   - エラートラッキング
   - パフォーマンス監視

## ドキュメント

- 詳細は [README.md](README.md) を参照

---

**初期化日**: 2024年
**Django バージョン**: 4.2.7
**Python バージョン**: 3.10
**推奨 DB**: PostgreSQL 15+

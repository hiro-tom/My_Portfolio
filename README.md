# ポートフォリオサイト - Django + PostgreSQL

転職活動向けの閲覧制限付きポートフォリオサイトです。

## システム概要

- **方式**: サーバーサイドレンダリング（SSR）
- **認証**: 全ページ認証必須
- **DB**: PostgreSQL
- **ロール**: ADMIN（管理者）/ VIEWER（閲覧者）

## セットアップ

### 1. 環境構築

```bash
# 仮想環境作成（既存の .venv を使用）
# 依存関係インストール
pip install -r requirements.txt

# .env.example をコピーして .env を作成
cp .env.example .env

# .env ファイルを編集（DB接続情報など）
```

### 2. PostgreSQL セットアップ

```bash
# PostgreSQL を起動（Windows の場合）
# または Docker で起動
docker run -d --name portfolio-db \
  -e POSTGRES_DB=portfolio_db \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=postgres \
  -p 5432:5432 \
  postgres:15
```

### 3. Django セットアップ

```bash
# マイグレーション実行
python manage.py migrate

# 管理者ユーザー作成
python manage.py createsuperuser

# 開発サーバー起動
python manage.py runserver
```

### 4. アクセス

- **ログインページ**: http://localhost:8000/login
- **ポートフォリオ閲覧**: http://localhost:8000/
- **Django Admin**: http://localhost:8000/admin-panel/
- **管理画面**: http://localhost:8000/admin/

## 主要な URL

### 未ログイン

- `GET /login` - ログインページ
- `POST /login` - ログイン処理
- `GET /request-access` - 閲覧申請フォーム
- `POST /request-access` - 申請登録

### ログイン後共通

- `POST /logout` - ログアウト
- `GET /password` - パスワード変更
- `POST /password` - パスワード更新

### VIEWER（閲覧者）

- `GET /` - ポートフォリオ1ページ表示
- `GET /attachment/<id>/view` - PDF表示
- `GET /attachment/<id>/download` - PDFダウンロード

### ADMIN（管理者）

- `GET /admin/` - 管理ダッシュボード
- `GET /admin/profile/edit` - プロフィール編集
- `GET /admin/summary/edit` - 職務要約編集
- `/admin/skills` - スキル管理（CRUD）
- `/admin/projects` - 案件実績管理（CRUD）
- `/admin/management` - マネジメント実績管理
- `/admin/outputs` - 成果物管理
- `/admin/certifications` - 資格管理
- `/admin/attachments` - 添付資料管理
- `/admin/access-requests` - 閲覧申請管理
- `/admin/users` - ビューアーユーザー管理
- `/admin/audit` - 監査ログ

## モデル一覧

### User（拡張）
- role（ADMIN/VIEWER）
- is_enabled
- expires_at
- failed_count, locked_until（ロック機構用）

### Profile
プロフィール情報（1件）

### Summary
職務要約（1件）

### Skill / SkillCategory
スキル管理

### Project
案件実績（複数件）

### Management
マネジメント実績

### Output
成果物

### Certification
資格

### Attachment
PDFファイル（ダウンロード/閲覧制御）

### AccessRequest
閲覧申請（PENDING → APPROVED → ユーザー生成）

### AuditLog
監査ログ（全操作記録）

## 権限制御

### ADMIN（管理者のみ）
- ポートフォリオ編集（プロフィール、スキル、案件等）
- 閲覧申請承認/却下
- VIEWERユーザー管理
- 監査ログ参照

### VIEWER（閲覧者）
- ポートフォリオ1ページ表示
- 公開PDFの表示/ダウンロード

## セキュリティ機能

- ログイン失敗回数による一時ロック（デフォルト：5回/10分）
- VIEWERアカウント有効期限管理
- パスワード変更
- CSRF対策（Django標準）
- 権限チェック（URL直叩き対策）
- 監査ログ記録

## ファイル構成

```
.
├── manage.py
├── requirements.txt
├── .env.example
├── portfolio/                 # プロジェクト設定
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── portfolio_app/            # Django アプリ
│   ├── models.py
│   ├── views.py
│   ├── forms.py
│   ├── urls.py
│   ├── admin.py
│   ├── apps.py
│   └── utils.py
├── templates/                # HTML テンプレート
│   ├── base.html
│   ├── auth/
│   │   ├── login.html
│   │   ├── password_change.html
│   │   └── request_access.html
│   ├── portfolio/
│   │   └── view.html
│   └── admin/
│       ├── dashboard.html
│       ├── profile_edit.html
│       ├── skills_list.html
│       └── ...
├── static/                   # CSS, JS, 画像
└── media/                    # アップロードファイル
```

## トラブルシューティング

### DB接続エラー
```
psycopg2.OperationalError: could not connect to server
```
→ PostgreSQL が起動しているか確認してください

### マイグレーションエラー
```python
python manage.py makemigrations
python manage.py migrate
```

### ポート 8000 が使用中
```bash
python manage.py runserver 8080
```

## デプロイメント

本番環境では以下の設定変更が必要です：

1. `.env` の設定変更
   - `SECRET_KEY` を変更
   - `DEBUG = False`
   - `ALLOWED_HOSTS` を本番ドメインに設定

2. HTTPS の有効化
   - `SECURE_SSL_REDIRECT = True`
   - `SESSION_COOKIE_SECURE = True`

3. ファイルストレージ
   - S3 互換ストレージに変更（django-storages 等）

4. Web サーバー
   - Gunicorn + Nginx で運用

## 開発者向け情報

### モデル追加時
```bash
python manage.py makemigrations
python manage.py migrate
```

### Django Shell
```bash
python manage.py shell
```

### テスト実行
```bash
python manage.py test
```

## ライセンス

（必要に応じて記載）

## サポート

（必要に応じて記載）

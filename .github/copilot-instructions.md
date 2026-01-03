# Copilot 指示メモ（プロジェクト固有）

目的: このリポジトリでAI支援コーディングを行う際、最短で生産的になれるための固有ルールと主要ポイントをまとめる。

重要な全体像
- アーキテクチャ: Python + Django（SSR）で単一ページのポートフォリオ表示を行う。DBはPostgreSQL、開発中はファイルは `MEDIA_ROOT` に保存。添付PDFはメタをDBに保存し、実体はローカルまたはオブジェクトストレージを想定（仕様参照）。
- 認証/権限: 全ページ認証必須。ロールは `ADMIN`（編集） と `VIEWER`（閲覧）の2種。Viewでは `login_required` と role チェックが必須。

主要ファイル/探索ポイント（まずここを見てください）
- Django プロジェクトの `settings.py`（DB接続、MEDIA_ROOT、STATIC設定、認証拡張）
- アプリケーションフォルダ（`models.py` に `User` 拡張、`Profile` / `Project` / `Attachment` 等のモデルが存在する想定）
- テンプレート: 1ページ表示のテンプレート（例: `templates/index.html`）
- 管理画面ルート: `/admin`（Django Admin と専用管理画面の併用が想定）
- 閲覧申請エンドポイント: `/request-access`（GET/POST）および管理側 `/admin/access-requests` 一覧/承認API

プロジェクト固有の開発ワークフロー（発見可能なコマンド）
- 依存関係のインストール: `pip install -r requirements.txt` を期待
- ローカルDB/マイグレーション: `python manage.py migrate`
- 管理者作成: `python manage.py createsuperuser`
- 開発サーバ起動: `python manage.py runserver`
- テスト実行: `python manage.py test`（テストが存在する場合）

実装パターン／約束事（このリポジトリ固有）
- 表示制御: `is_public=false` や `status=DRAFT` は VIEW 表示から除外する。モデル側にフラグがある想定。
- 添付ファイル: 直リンク禁止。ダウンロード/表示は専用 View を通して権限チェック（`allow_download`, `expires_on` を確認）
- 権限チェック: View 関数・Class Based View 両方で `login_required` + role チェックを実装する。権限不足は 403 を返す。
- 申請承認フロー: PENDING のみ承認可能。承認時に VIEWER ユーザ作成、 `expires_at` を設定、監査ログに APPROVE を記録する。

注意点（AIが守るべきこと）
- 直接ファイルURLを書き換えたり、添付ファイルを公開しないこと。必ず既存の添付用 View を再利用して権限チェックを行う。
- 認可ルールは仕様どおり厳格に守る（ADMIN 固有の操作は管理画面経由のみ）。URL直叩き対策のある箇所を変更する場合は、テストと監査ログを追加する。
- ロール判定はモデルの `role` フィールドか Django Group/Permission を想定。どちらを使うかは既存実装に合わせる。

コーディング例（検索/修正時のヒント）
- ログイン制御を追加する例: views 内で `@login_required` と `if request.user.role != 'ADMIN': raise PermissionDenied`
- 添付ファイル配信例: `attachment = get_object_or_404(Attachment, pk=pk); if not attachment.is_public and not user_is_allowed: raise PermissionDenied; return FileResponse(...)`

レビュー / 追加情報の求め方
- 不明点（実装済みファイルパス、環境変数名、Docker/Docker-Compose の有無など）はここに短くコメントで質問してください。
- このファイルは現在のリポジトリ状態（仕様書に基づく想定）をまとめたものです。実コードと差分がある場合、実ファイルのパスを教えてください。

参考: 添付仕様書に記載された主要要件をベースに作成しています（認証必須、1ページ表示、Postgres、添付の権限制御など）。

---
更新リクエストください：不明点、足りない具体ファイル参照、またはコマンドを教えてください。

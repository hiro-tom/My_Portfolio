from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from datetime import timedelta
import string
import random


class User(AbstractUser):
    """Extended Django User model with role and account management."""
    
    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'Admin'
        VIEWER = 'VIEWER', 'Viewer'
    
    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.VIEWER
    )
    is_enabled = models.BooleanField(default=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    failed_count = models.IntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def is_locked(self):
        """Check if account is locked."""
        if self.locked_until:
            return self.locked_until > timezone.now()
        return False
    
    def is_expired(self):
        """Check if account has expired."""
        if self.expires_at:
            return self.expires_at < timezone.now()
        return False
    
    def can_login(self):
        """Check if user can login."""
        return self.is_enabled and not self.is_locked() and not self.is_expired()
    
    class Meta:
        verbose_name = 'ユーザー'
        verbose_name_plural = 'ユーザー'


class Profile(models.Model):
    """Portfolio profile - one per site."""
    
    name = models.CharField(max_length=100, verbose_name='氏名')
    photo = models.ImageField(upload_to='profile/', blank=True, null=True, verbose_name='写真')
    catchphrase = models.CharField(max_length=200, blank=True, verbose_name='キャッチコピー')
    current_position = models.CharField(max_length=100, blank=True, verbose_name='現職')
    years_experience = models.IntegerField(default=0, verbose_name='経験年数')
    prefecture = models.CharField(max_length=50, blank=True, verbose_name='居住地（都道府県）')
    
    # External links
    github_url = models.URLField(blank=True, verbose_name='GitHub URL')
    linkedin_url = models.URLField(blank=True, verbose_name='LinkedIn URL')
    portfolio_url = models.URLField(blank=True, verbose_name='ポートフォリオURL')
    
    bio = models.TextField(blank=True, verbose_name='自己紹介')
    
    is_public = models.BooleanField(default=True, verbose_name='公開')
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'プロフィール'
        verbose_name_plural = 'プロフィール'
    
    def __str__(self):
        return f"Profile - {self.name}"


class Summary(models.Model):
    """Job summary - one per site."""
    
    content = models.TextField(verbose_name='職務要約')
    strengths = models.TextField(blank=True, help_text='強みタグ（カンマ区切り）', verbose_name='強み')
    
    is_public = models.BooleanField(default=True, verbose_name='公開')
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = '職務要約'
        verbose_name_plural = '職務要約'
    
    def __str__(self):
        return "Job Summary"


class SkillCategory(models.Model):
    """Skill category (language, framework, cloud, etc.)."""
    
    name = models.CharField(max_length=100, unique=True, verbose_name='カテゴリ名')
    display_order = models.IntegerField(default=0, verbose_name='表示順')
    
    class Meta:
        verbose_name = 'スキルカテゴリ'
        verbose_name_plural = 'スキルカテゴリ'
        ordering = ['display_order']
    
    def __str__(self):
        return self.name


class Skill(models.Model):
    """Skill entry."""
    
    category = models.ForeignKey(
        SkillCategory,
        on_delete=models.CASCADE,
        related_name='skills'
    )
    name = models.CharField(max_length=100, verbose_name='スキル名')
    years_experience = models.IntegerField(default=0, verbose_name='経験年数')
    level = models.IntegerField(
        choices=[(i, str(i)) for i in range(1, 6)],
        default=3,
        verbose_name='レベル（1-5）'
    )
    
    is_public = models.BooleanField(default=True, verbose_name='公開')
    display_order = models.IntegerField(default=0, verbose_name='表示順')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'スキル'
        verbose_name_plural = 'スキル'
        ordering = ['category', 'display_order']
    
    def __str__(self):
        return f"{self.category.name} - {self.name}"


class Tag(models.Model):
    """Tag for technologies used in projects."""
    
    name = models.CharField(max_length=50, unique=True, verbose_name='タグ名')
    
    class Meta:
        verbose_name = 'タグ'
        verbose_name_plural = 'タグ'
    
    def __str__(self):
        return self.name


class Project(models.Model):
    """Project/achievement record."""
    
    name = models.CharField(max_length=200, verbose_name='案件名')
    company = models.CharField(max_length=100, verbose_name='会社名')
    
    start_date = models.DateField(verbose_name='開始日')
    end_date = models.DateField(verbose_name='終了日')
    
    position = models.CharField(
        max_length=50,
        blank=True,
        help_text='PM, PMO, PL, SE, PG等',
        verbose_name='立場'
    )
    team_size = models.IntegerField(default=0, verbose_name='チーム規模')
    
    overview = models.TextField(verbose_name='概要')
    challenge = models.TextField(blank=True, verbose_name='課題')
    implementation = models.TextField(blank=True, verbose_name='施策（実施内容）')
    achievement = models.TextField(blank=True, verbose_name='成果（定量/定性）')
    phases = models.CharField(
        max_length=200,
        blank=True,
        help_text='要件定義, 基本設計, 詳細設計等',
        verbose_name='担当フェーズ'
    )
    notes = models.TextField(blank=True, verbose_name='補足/アピール')
    
    tags = models.ManyToManyField(Tag, blank=True, verbose_name='使用技術')
    
    is_public = models.BooleanField(default=True, verbose_name='公開')
    display_order = models.IntegerField(default=0, verbose_name='表示順')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = '案件実績'
        verbose_name_plural = '案件実績'
        ordering = ['-start_date', 'display_order']
    
    def __str__(self):
        return self.name


class Management(models.Model):
    """Management experience record."""
    
    title = models.CharField(max_length=200, verbose_name='タイトル')
    num_managed = models.IntegerField(verbose_name='マネジメント人数')
    description = models.TextField(verbose_name='説明')
    
    is_public = models.BooleanField(default=True, verbose_name='公開')
    display_order = models.IntegerField(default=0, verbose_name='表示順')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'マネジメント実績'
        verbose_name_plural = 'マネジメント実績'
        ordering = ['display_order']
    
    def __str__(self):
        return self.title


class Output(models.Model):
    """Portfolio output (app, article, etc.)."""
    
    title = models.CharField(max_length=200, verbose_name='タイトル')
    description = models.TextField(verbose_name='説明')
    
    output_type = models.CharField(
        max_length=50,
        choices=[
            ('APP', 'アプリ'),
            ('ARTICLE', '記事'),
            ('GITHUB', 'GitHub'),
            ('OTHER', 'その他'),
        ],
        default='OTHER',
        verbose_name='成果物タイプ'
    )
    
    url = models.URLField(blank=True, verbose_name='URL')
    
    is_public = models.BooleanField(default=True, verbose_name='公開')
    display_order = models.IntegerField(default=0, verbose_name='表示順')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = '成果物'
        verbose_name_plural = '成果物'
        ordering = ['display_order']
    
    def __str__(self):
        return self.title


class Certification(models.Model):
    """Certification/qualification record."""
    
    name = models.CharField(max_length=200, verbose_name='資格名')
    issuer = models.CharField(max_length=100, verbose_name='発行者')
    
    issue_date = models.DateField(verbose_name='取得日')
    expiry_date = models.DateField(null=True, blank=True, verbose_name='有効期限')
    
    credential_id = models.CharField(max_length=200, blank=True, verbose_name='認証ID')
    credential_url = models.URLField(blank=True, verbose_name='認証URL')
    
    is_public = models.BooleanField(default=True, verbose_name='公開')
    display_order = models.IntegerField(default=0, verbose_name='表示順')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = '資格'
        verbose_name_plural = '資格'
        ordering = ['-issue_date', 'display_order']
    
    def __str__(self):
        return self.name


class Attachment(models.Model):
    """PDF attachment with access control."""
    
    title = models.CharField(max_length=200, verbose_name='タイトル')
    file = models.FileField(upload_to='attachments/', verbose_name='ファイル')
    
    is_public = models.BooleanField(default=False, verbose_name='公開')
    allow_download = models.BooleanField(default=False, verbose_name='ダウンロード許可')
    expires_on = models.DateField(null=True, blank=True, verbose_name='有効期限')
    
    display_order = models.IntegerField(default=0, verbose_name='表示順')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = '添付資料'
        verbose_name_plural = '添付資料'
        ordering = ['display_order']
    
    def __str__(self):
        return self.title
    
    def is_expired(self):
        """Check if attachment has expired."""
        if self.expires_on:
            return self.expires_on < timezone.now().date()
        return False


class AccessRequest(models.Model):
    """Access request for viewing portfolio."""
    
    class Status(models.TextChoices):
        PENDING = 'PENDING', '保留中'
        APPROVED = 'APPROVED', '承認済'
        REJECTED = 'REJECTED', '却下'
        EXPIRED = 'EXPIRED', '期限切れ'
    
    # Request info
    name = models.CharField(max_length=100, verbose_name='氏名')
    email = models.EmailField(verbose_name='メールアドレス')
    organization = models.CharField(max_length=200, verbose_name='組織')
    purpose = models.TextField(verbose_name='閲覧目的')
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name='ステータス'
    )
    
    requested_at = models.DateTimeField(auto_now_add=True, verbose_name='申請日時')
    processed_at = models.DateTimeField(null=True, blank=True, verbose_name='処理日時')
    
    # Approval info
    approved_user = models.OneToOneField(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='approved_request',
        verbose_name='承認ユーザー'
    )
    
    initial_password = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='初期パスワード'
    )
    
    class Meta:
        verbose_name = '閲覧申請'
        verbose_name_plural = '閲覧申請'
        ordering = ['-requested_at']
    
    def __str__(self):
        return f"{self.name} - {self.get_status_display()}"


class AuditLog(models.Model):
    """Audit log for important actions."""
    
    class Action(models.TextChoices):
        LOGIN = 'LOGIN', 'ログイン'
        LOGOUT = 'LOGOUT', 'ログアウト'
        VIEW = 'VIEW', '表示'
        DOWNLOAD = 'DOWNLOAD', 'ダウンロード'
        EDIT = 'EDIT', '編集'
        DELETE = 'DELETE', '削除'
        APPROVE = 'APPROVE', '承認'
        REJECT = 'REJECT', '却下'
        EXPIRE = 'EXPIRE', '期限切れ'
    
    user = models.ForeignKey(
        User,
        null=True,
        on_delete=models.SET_NULL,
        related_name='audit_logs',
        verbose_name='ユーザー'
    )
    
    action = models.CharField(
        max_length=20,
        choices=Action.choices,
        verbose_name='アクション'
    )
    
    target_type = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='対象タイプ'
    )
    target_id = models.IntegerField(null=True, blank=True, verbose_name='対象ID')
    
    details = models.JSONField(default=dict, blank=True, verbose_name='詳細')
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name='IPアドレス')
    user_agent = models.TextField(blank=True, verbose_name='User Agent')
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='日時')
    
    class Meta:
        verbose_name = '監査ログ'
        verbose_name_plural = '監査ログ'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['action', '-created_at']),
        ]
    
    def __str__(self):
        return f"{self.user} - {self.get_action_display()} ({self.created_at})"


class EmailSettings(models.Model):
    """Email server settings - one per site."""
    
    # SMTP送信設定
    smtp_host = models.CharField(max_length=255, default='', verbose_name='SMTPホスト')
    smtp_port = models.IntegerField(default=587, verbose_name='SMTPポート')
    smtp_username = models.CharField(max_length=255, default='', verbose_name='SMTPユーザー名')
    smtp_password = models.CharField(max_length=255, default='', verbose_name='SMTPパスワード')
    smtp_use_tls = models.BooleanField(default=True, verbose_name='TLS使用')
    smtp_use_ssl = models.BooleanField(default=False, verbose_name='SSL使用')
    
    # 送信元設定
    from_email = models.EmailField(default='', verbose_name='送信元メールアドレス')
    from_name = models.CharField(max_length=255, default='ポートフォリオサイト', verbose_name='送信者名')
    
    # IMAP受信設定（オプション）
    imap_host = models.CharField(max_length=255, blank=True, default='', verbose_name='IMAPホスト')
    imap_port = models.IntegerField(default=993, verbose_name='IMAPポート')
    imap_username = models.CharField(max_length=255, blank=True, default='', verbose_name='IMAPユーザー名')
    imap_password = models.CharField(max_length=255, blank=True, default='', verbose_name='IMAPパスワード')
    imap_use_ssl = models.BooleanField(default=True, verbose_name='IMAP SSL使用')
    
    # テストメール
    test_email = models.EmailField(blank=True, verbose_name='テスト送信先')
    
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'メール設定'
        verbose_name_plural = 'メール設定'
    
    def clean(self):
        """バリデーション"""
        from django.core.exceptions import ValidationError
        
        # ポート465はSSL専用、ポート587はTLS専用
        if self.smtp_port == 465 and self.smtp_use_tls and not self.smtp_use_ssl:
            raise ValidationError('ポート465を使用する場合は、TLSではなくSSLを使用してください。')
        
        if self.smtp_port == 587 and self.smtp_use_ssl and not self.smtp_use_tls:
            raise ValidationError('ポート587を使用する場合は、SSLではなくTLSを使用してください。')
    
    def save(self, *args, **kwargs):
        """保存時にポートに応じてTLS/SSLを自動調整"""
        # ポート465の場合は自動的にSSLに設定
        if self.smtp_port == 465:
            self.smtp_use_tls = False
            self.smtp_use_ssl = True
        # ポート587の場合は自動的にTLSに設定
        elif self.smtp_port == 587:
            self.smtp_use_tls = True
            self.smtp_use_ssl = False
        
        super().save(*args, **kwargs)
    
    def __str__(self):
        return "メールサーバー設定"


class EmailLog(models.Model):
    """Email sending log."""
    
    class Status(models.TextChoices):
        PENDING = 'PENDING', '送信待ち'
        SENT = 'SENT', '送信済み'
        FAILED = 'FAILED', '失敗'
    
    sender = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name='送信者')
    to_addresses = models.TextField(verbose_name='宛先')
    cc_addresses = models.TextField(blank=True, verbose_name='CC')
    bcc_addresses = models.TextField(blank=True, verbose_name='BCC')
    subject = models.CharField(max_length=500, verbose_name='件名')
    body = models.TextField(verbose_name='本文')
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name='ステータス'
    )
    
    error_message = models.TextField(blank=True, verbose_name='エラーメッセージ')
    sent_at = models.DateTimeField(null=True, blank=True, verbose_name='送信日時')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='作成日時')
    
    class Meta:
        verbose_name = 'メール送信履歴'
        verbose_name_plural = 'メール送信履歴'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.subject} - {self.get_status_display()}"


class ReceivedEmail(models.Model):
    """Received email from IMAP."""
    
    from_address = models.EmailField(verbose_name='送信者')
    from_name = models.CharField(max_length=255, blank=True, verbose_name='送信者名')
    to_addresses = models.TextField(verbose_name='宛先')
    cc_addresses = models.TextField(blank=True, verbose_name='CC')
    bcc_addresses = models.TextField(blank=True, verbose_name='BCC')
    
    subject = models.CharField(max_length=500, verbose_name='件名')
    body = models.TextField(verbose_name='本文')
    html_body = models.TextField(blank=True, verbose_name='HTML本文')
    
    folder = models.CharField(max_length=255, default='INBOX', verbose_name='フォルダー')
    uid = models.CharField(max_length=255, verbose_name='メールUID')
    is_read = models.BooleanField(default=False, verbose_name='既読')
    is_flagged = models.BooleanField(default=False, verbose_name='フラグ')
    
    received_at = models.DateTimeField(verbose_name='受信日時')
    fetched_at = models.DateTimeField(auto_now_add=True, verbose_name='取得日時')
    
    class Meta:
        verbose_name = '受信メール'
        verbose_name_plural = '受信メール'
        ordering = ['-received_at']
        unique_together = [['folder', 'uid']]
    
    def __str__(self):
        return f"{self.subject} - {self.from_address}"

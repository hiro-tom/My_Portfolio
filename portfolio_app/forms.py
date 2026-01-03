from django import forms
from django.contrib.auth.forms import UserCreationForm, PasswordChangeForm as DjangoPasswordChangeForm
from .models import (
    User, Profile, Summary, Skill, Project, Management, Output,
    Certification, Attachment, AccessRequest, EmailSettings, EmailLog
)


class LoginForm(forms.Form):
    """Login form."""
    username = forms.CharField(
        max_length=150,
        label='ユーザー名',
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'ユーザー名を入力',
            'autocomplete': 'username'
        })
    )
    password = forms.CharField(
        label='パスワード',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'パスワードを入力',
            'autocomplete': 'current-password'
        })
    )


class PasswordChangeForm(DjangoPasswordChangeForm):
    """Password change form."""
    old_password = forms.CharField(
        label='現在のパスワード',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': '現在のパスワード',
            'autocomplete': 'current-password'
        })
    )
    new_password1 = forms.CharField(
        label='新しいパスワード',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': '新しいパスワード',
            'autocomplete': 'new-password'
        })
    )
    new_password2 = forms.CharField(
        label='新しいパスワード（確認）',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': '新しいパスワード（確認）',
            'autocomplete': 'new-password'
        })
    )


class AccessRequestForm(forms.ModelForm):
    """Access request form."""
    class Meta:
        model = AccessRequest
        fields = ['name', 'email', 'organization', 'purpose']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': '氏名'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'メールアドレス'
            }),
            'organization': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '組織'
            }),
            'purpose': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': '閲覧目的をご記入ください',
                'style': 'resize: vertical;'
            }),
        }
        labels = {
            'name': '氏名',
            'email': 'メールアドレス',
            'organization': '組織',
            'purpose': '閲覧目的',
        }


class ProfileForm(forms.ModelForm):
    """Profile edit form."""
    class Meta:
        model = Profile
        fields = [
            'name', 'photo', 'catchphrase', 'current_position', 'years_experience',
            'prefecture', 'github_url', 'linkedin_url', 'portfolio_url',
            'bio', 'is_public'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '氏名'}),
            'photo': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
            'catchphrase': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'キャッチコピー'}),
            'current_position': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '現職'}),
            'years_experience': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '経験年数'}),
            'prefecture': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '都道府県'}),
            'github_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://github.com/...'}),
            'linkedin_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://linkedin.com/...'}),
            'portfolio_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://...'}),
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': '自己紹介', 'style': 'resize: vertical;'}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'name': '氏名',
            'photo': '写真',
            'catchphrase': 'キャッチコピー',
            'current_position': '現職',
            'years_experience': '経験年数',
            'prefecture': '居住地（都道府県）',
            'github_url': 'GitHub URL',
            'linkedin_url': 'LinkedIn URL',
            'portfolio_url': 'ポートフォリオURL',
            'bio': '自己紹介',
            'is_public': 'プロフィールを公開',
        }


class SummaryForm(forms.ModelForm):
    """Summary edit form."""
    class Meta:
        model = Summary
        fields = ['content', 'strengths', 'is_public']
        widgets = {
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 6, 'placeholder': '職務要約を入力', 'style': 'resize: vertical;'}),
            'strengths': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': '強みをカンマ区切りで入力', 'style': 'resize: vertical;'}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'content': '職務要約',
            'strengths': '強み',
            'is_public': '職務要約を公開',
        }


class SkillForm(forms.ModelForm):
    """Skill edit form."""
    class Meta:
        model = Skill
        fields = ['category', 'name', 'years_experience', 'level', 'is_public', 'display_order']
        widgets = {
            'category': forms.Select(attrs={'class': 'form-select'}),
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'スキル名'}),
            'years_experience': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '経験年数'}),
            'level': forms.Select(attrs={'class': 'form-select'}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'display_order': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '表示順'}),
        }
        labels = {
            'category': 'カテゴリ',
            'name': 'スキル名',
            'years_experience': '経験年数',
            'level': 'レベル（1-5）',
            'is_public': '公開',
            'display_order': '表示順',
        }


class ProjectForm(forms.ModelForm):
    """Project edit form."""
    class Meta:
        model = Project
        fields = [
            'name', 'company', 'start_date', 'end_date', 'position',
            'team_size', 'overview', 'challenge', 'implementation',
            'achievement', 'phases', 'notes', 'tags', 'is_public', 'display_order'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '案件名'}),
            'company': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '会社名'}),
            'start_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'end_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'position': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'PM/PL/SE等'}),
            'team_size': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'チーム規模'}),
            'overview': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': '案件概要', 'style': 'resize: vertical;'}),
            'challenge': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': '課題', 'style': 'resize: vertical;'}),
            'implementation': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': '実施内容', 'style': 'resize: vertical;'}),
            'achievement': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': '成果', 'style': 'resize: vertical;'}),
            'phases': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '要件定義, 基本設計等'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': '補足/アピール', 'style': 'resize: vertical;'}),
            'tags': forms.CheckboxSelectMultiple(attrs={'class': 'form-check'}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'display_order': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '表示順'}),
        }
        labels = {
            'name': '案件名',
            'company': '会社名',
            'start_date': '開始日',
            'end_date': '終了日',
            'position': '立場',
            'team_size': 'チーム規模',
            'overview': '概要',
            'challenge': '課題',
            'implementation': '施策（実施内容）',
            'achievement': '成果（定量/定性）',
            'phases': '担当フェーズ',
            'notes': '補足/アピール',
            'tags': '使用技術',
            'is_public': '公開',
            'display_order': '表示順',
        }


class ManagementForm(forms.ModelForm):
    """Management experience edit form."""
    class Meta:
        model = Management
        fields = ['title', 'num_managed', 'description', 'is_public', 'display_order']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'タイトル'}),
            'num_managed': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'マネジメント人数'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': '説明', 'style': 'resize: vertical;'}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'display_order': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '表示順'}),
        }
        labels = {
            'title': 'タイトル',
            'num_managed': 'マネジメント人数',
            'description': '説明',
            'is_public': '公開',
            'display_order': '表示順',
        }


class OutputForm(forms.ModelForm):
    """Output edit form."""
    class Meta:
        model = Output
        fields = ['title', 'description', 'output_type', 'url', 'is_public', 'display_order']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'タイトル'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': '説明', 'style': 'resize: vertical;'}),
            'output_type': forms.Select(attrs={'class': 'form-select'}),
            'url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://...'}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'display_order': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '表示順'}),
        }
        labels = {
            'title': 'タイトル',
            'description': '説明',
            'output_type': '成果物タイプ',
            'url': 'URL',
            'is_public': '公開',
            'display_order': '表示順',
        }


class CertificationForm(forms.ModelForm):
    """Certification edit form."""
    class Meta:
        model = Certification
        fields = [
            'name', 'issuer', 'issue_date', 'expiry_date',
            'credential_id', 'credential_url', 'is_public', 'display_order'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '資格名'}),
            'issuer': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '発行者'}),
            'issue_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'expiry_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'credential_id': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '認証ID'}),
            'credential_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://...'}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'display_order': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '表示順'}),
        }
        labels = {
            'name': '資格名',
            'issuer': '発行者',
            'issue_date': '取得日',
            'expiry_date': '有効期限',
            'credential_id': '認証ID',
            'credential_url': '認証URL',
            'is_public': '公開',
            'display_order': '表示順',
        }


class AttachmentForm(forms.ModelForm):
    """Attachment upload/edit form."""
    class Meta:
        model = Attachment
        fields = ['title', 'file', 'is_public', 'allow_download', 'expires_on', 'display_order']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'ファイルタイトル'}),
            'file': forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf'}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'allow_download': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'expires_on': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'display_order': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '表示順'}),
        }
        labels = {
            'title': 'ファイルタイトル',
            'file': 'ファイル（PDF形式）',
            'is_public': '公開',
            'allow_download': 'ダウンロード許可',
            'expires_on': '有効期限',
            'display_order': '表示順',
        }


class EmailSettingsForm(forms.ModelForm):
    """Email settings form."""
    
    smtp_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': '変更しない場合は空欄'
        }),
        label='SMTPパスワード'
    )
    
    imap_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': '変更しない場合は空欄'
        }),
        label='IMAPパスワード'
    )
    
    class Meta:
        model = EmailSettings
        fields = [
            'smtp_host', 'smtp_port', 'smtp_username', 'smtp_password',
            'smtp_use_tls', 'smtp_use_ssl', 'from_email', 'from_name',
            'imap_host', 'imap_port', 'imap_username', 'imap_password',
            'imap_use_ssl', 'test_email'
        ]
        widgets = {
            'smtp_host': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'smtp.gmail.com'}),
            'smtp_port': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '587'}),
            'smtp_username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'user@example.com'}),
            'smtp_use_tls': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'smtp_use_ssl': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'from_email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'noreply@example.com'}),
            'from_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'ポートフォリオサイト'}),
            'imap_host': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'imap.gmail.com'}),
            'imap_port': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '993'}),
            'imap_username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'user@example.com'}),
            'imap_use_ssl': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'test_email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'test@example.com'}),
        }


class EmailComposeForm(forms.Form):
    """Email compose form."""
    
    to_addresses = forms.CharField(
        label='宛先（To）',
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 2,
            'placeholder': 'メールアドレスをカンマ区切りで入力\n例: user1@example.com, user2@example.com'
        }),
        help_text='複数のメールアドレスをカンマで区切って入力してください'
    )
    
    cc_addresses = forms.CharField(
        required=False,
        label='CC',
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 2,
            'placeholder': 'CCメールアドレス（オプション）'
        })
    )
    
    bcc_addresses = forms.CharField(
        required=False,
        label='BCC',
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 2,
            'placeholder': 'BCCメールアドレス（オプション）'
        })
    )
    
    subject = forms.CharField(
        label='件名',
        max_length=500,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '件名を入力'
        })
    )
    
    body = forms.CharField(
        label='本文',
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 15,
            'placeholder': 'メール本文を入力'
        })
    )

from django.shortcuts import render, redirect, get_object_or_404

# Outlook-style mailbox views
from .simple_mailbox_views import (
    simple_mailbox,
    mailbox_debug,
    api_simple_get_emails,
    api_simple_get_email_body,
    api_simple_send_email,
    api_toggle_flag,
    api_mark_read,
    api_mark_unread,
    api_get_mailboxes
)
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponseForbidden, FileResponse, Http404, JsonResponse
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.db.models import Q
from django.core.mail import send_mail
from datetime import datetime, timedelta
import string
import random
import logging
import imaplib
import smtplib
import ssl
import email
from email.header import decode_header
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from .models import (
    User, Profile, Summary, Skill, SkillCategory, Project, Management,
    Output, Certification, Attachment, AccessRequest, AuditLog, EmailSettings,
    EmailLog, ReceivedEmail
)
from .forms import (
    LoginForm, AccessRequestForm, PasswordChangeForm, ProfileForm, SummaryForm,
    SkillForm, ProjectForm, ManagementForm, OutputForm, CertificationForm,
    AttachmentForm, EmailSettingsForm, EmailComposeForm
)
from .utils import get_client_ip, log_audit, is_admin, is_viewer, require_role

logger = logging.getLogger(__name__)


# ======================== Helper Functions ========================

def send_email_with_smtp_auth(email_settings, subject, body, from_email, to_addresses, cc_addresses=None, bcc_addresses=None):
    """
    SMTP認証を明示的に実行してメールを送信し、Sentフォルダーに保存
    
    Args:
        email_settings: EmailSettingsモデルインスタンス
        subject: メール件名
        body: メール本文
        from_email: 送信元アドレス（表示名含む）
        to_addresses: 宛先リスト
        cc_addresses: CCリスト（オプション）
        bcc_addresses: BCCリスト（オプション）
    
    Returns:
        bool: 送信成功時True
    
    Raises:
        各種SMTPException
    """
    # MIMEメッセージを作成
    msg = MIMEMultipart()
    msg['From'] = from_email
    msg['To'] = ', '.join(to_addresses)
    msg['Subject'] = subject
    
    if cc_addresses:
        msg['Cc'] = ', '.join(cc_addresses)
    
    # 本文を追加
    msg.attach(MIMEText(body, 'plain', 'utf-8'))
    
    # 全受信者リストを作成
    all_recipients = to_addresses[:]
    if cc_addresses:
        all_recipients.extend(cc_addresses)
    if bcc_addresses:
        all_recipients.extend(bcc_addresses)
    
    # SMTP接続とログイン
    logger.info(f"SMTP接続開始: host={email_settings.smtp_host}, port={email_settings.smtp_port}, "
               f"use_tls={email_settings.smtp_use_tls}, use_ssl={email_settings.smtp_use_ssl}")
    
    smtp_conn = None
    try:
        # SSL接続
        if email_settings.smtp_use_ssl:
            logger.info(f"SSL接続を確立中...")
            context = ssl.create_default_context()
            smtp_conn = smtplib.SMTP_SSL(email_settings.smtp_host, email_settings.smtp_port, context=context)
            logger.info(f"✅ SSL接続成功")
        else:
            # 通常のSMTP接続
            logger.info(f"SMTP接続を確立中...")
            smtp_conn = smtplib.SMTP(email_settings.smtp_host, email_settings.smtp_port)
            smtp_conn.ehlo()
            
            # TLS接続
            if email_settings.smtp_use_tls:
                logger.info(f"TLSアップグレード中...")
                smtp_conn.starttls()
                smtp_conn.ehlo()
                logger.info(f"✅ TLS接続成功")
        
        # SMTP認証（明示的にログイン）
        logger.info(f"SMTP認証実行中: user={email_settings.smtp_username}")
        smtp_conn.login(email_settings.smtp_username, email_settings.smtp_password)
        logger.info(f"✅ SMTP認証成功")
        
        # メール送信
        logger.info(f"メール送信中: 受信者数={len(all_recipients)}")
        smtp_conn.sendmail(from_email, all_recipients, msg.as_string())
        logger.info(f"✅ メール送信成功")
        
        # Sentフォルダーに保存
        try:
            logger.info("Sentフォルダーへの保存を開始...")
            imap_conn = imaplib.IMAP4(email_settings.imap_host, email_settings.imap_port)
            imap_conn.login(email_settings.imap_username, email_settings.imap_password)
            
            # メッセージを Sent フォルダーに追加
            # IMAP フラグ: \Seen は既読、\Draft は下書き
            imap_conn.append('Sent', '(\\Seen)', None, msg.as_bytes())
            logger.info("✅ Sentフォルダーへの保存成功")
            imap_conn.logout()
        except Exception as e:
            logger.warning(f"Sentフォルダーへの保存に失敗（メール送信は完了）: {str(e)}")
            # Sentフォルダー保存は失敗してもメール送信は成功したのでエラーは返さない
        
        return True
        
    finally:
        # 接続を閉じる
        if smtp_conn:
            try:
                smtp_conn.quit()
                logger.info("SMTP接続を正常にクローズしました")
            except:
                pass


# ======================== Auth Views ========================

@require_http_methods(["GET", "POST"])
def login_view(request):
    """User login."""
    if request.user.is_authenticated:
        if is_admin(request.user):
            return redirect('admin_dashboard')
        return redirect('portfolio_view')
    
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            
            try:
                user = User.objects.get(username=username)
                
                # Check account status
                if not user.is_enabled:
                    messages.error(request, 'このアカウントは無効です。')
                    log_audit(request, AuditLog.Action.LOGIN, details={'status': 'account_disabled'})
                    return render(request, 'auth/login.html', {'form': form})
                
                if user.is_expired():
                    messages.error(request, 'このアカウントは期限切れです。')
                    log_audit(request, AuditLog.Action.LOGIN, details={'status': 'account_expired'})
                    return render(request, 'auth/login.html', {'form': form})
                
                if user.is_locked():
                    messages.error(request, 'このアカウントはロックされています。後で再度お試しください。')
                    log_audit(request, AuditLog.Action.LOGIN, details={'status': 'account_locked'})
                    return render(request, 'auth/login.html', {'form': form})
                
                # Authenticate user
                user = authenticate(request, username=username, password=password)
                if user is not None:
                    login(request, user)
                    
                    # Reset failed count
                    user.failed_count = 0
                    user.save()
                    
                    log_audit(request, AuditLog.Action.LOGIN, user=user)
                    
                    next_url = request.GET.get('next', '')
                    if next_url:
                        return redirect(next_url)
                    
                    if is_admin(user):
                        return redirect('admin_dashboard')
                    return redirect('portfolio_view')
                else:
                    # Login failed
                    user = User.objects.get(username=username)
                    user.failed_count += 1
                    
                    if user.failed_count >= 5:
                        user.locked_until = timezone.now() + timedelta(minutes=10)
                        messages.error(request, 'ログイン試行回数が多すぎます。10分後に再度お試しください。')
                    else:
                        messages.error(request, 'ユーザー名またはパスワードが正しくありません。')
                    
                    user.save()
                    log_audit(request, AuditLog.Action.LOGIN, details={'status': 'failed'})
                    
            except User.DoesNotExist:
                messages.error(request, 'ユーザーが見つかりません。')
                log_audit(request, AuditLog.Action.LOGIN, details={'status': 'user_not_found'})
    else:
        form = LoginForm()
    
    return render(request, 'auth/login.html', {'form': form})


@login_required(login_url='login')
@require_http_methods(["POST"])
def logout_view(request):
    """User logout."""
    log_audit(request, AuditLog.Action.LOGOUT, user=request.user)
    logout(request)
    messages.success(request, 'ログアウトしました。')
    return redirect('login')


@login_required(login_url='login')
@require_http_methods(["GET", "POST"])
def password_change_view(request):
    """Change password."""
    if request.method == 'POST':
        form = PasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            form.save()
            log_audit(request, AuditLog.Action.EDIT, target_type='password')
            messages.success(request, 'パスワードを変更しました。')
            return redirect('portfolio_view')
    else:
        form = PasswordChangeForm(user=request.user)
    
    return render(request, 'auth/password_change.html', {'form': form})


@require_http_methods(["GET", "POST"])
def request_access_view(request):
    """Request portfolio access."""
    if request.user.is_authenticated:
        return redirect('portfolio_view')
    
    if request.method == 'POST':
        form = AccessRequestForm(request.POST)
        if form.is_valid():
            access_request = form.save()
            log_audit(request, AuditLog.Action.EDIT, target_type='AccessRequest', target_id=access_request.id)
            messages.success(request, '申請を受け付けました。管理者の承認をお待ちください。')
            return redirect('login')
    else:
        form = AccessRequestForm()
    
    return render(request, 'auth/request_access.html', {'form': form})


@require_http_methods(["GET", "POST"])
def forgot_password_view(request):
    """Forgot password - request password reset."""
    if request.user.is_authenticated:
        return redirect('portfolio_view')
    
    if request.method == 'POST':
        identifier = request.POST.get('identifier', '').strip()
        
        if not identifier:
            messages.error(request, 'ユーザー名またはメールアドレスを入力してください。')
            return render(request, 'auth/forgot_password.html')
        
        # Search by username or email
        user = User.objects.filter(
            role=User.Role.VIEWER,
            is_enabled=True
        ).filter(
            Q(username=identifier) | Q(email=identifier)
        ).first()
        
        if user is None or user.is_expired():
            # Don't reveal if user exists for security
            messages.info(request, 'ユーザー名またはメールアドレスが見つかりません。')
            return render(request, 'auth/forgot_password.html')
        
        # Generate temporary password
        chars = string.ascii_letters + string.digits
        temp_password = ''.join(random.choice(chars) for _ in range(12))
        
        user.set_password(temp_password)
        user.save()
        
        log_audit(request, AuditLog.Action.EDIT, 
                 details={'action': 'password_reset_request', 'user': user.username})
        
        # Render confirmation page
        return render(request, 'auth/password_reset_confirm.html', {
            'user': user,
            'temp_password': temp_password
        })
    
    return render(request, 'auth/forgot_password.html')


# ======================== Portfolio View ========================

@login_required(login_url='login')
def portfolio_view(request):
    """View portfolio (1-page display)."""
    
    # Check if VIEWER account is expired
    if is_viewer(request.user) and request.user.is_expired():
        logout(request)
        messages.error(request, 'アカウントの有効期限が切れました。')
        return redirect('login')
    
    log_audit(request, AuditLog.Action.VIEW, target_type='Portfolio')
    
    # Fetch all public portfolio data
    profile = Profile.objects.filter(is_public=True).first()
    summary = Summary.objects.filter(is_public=True).first()
    
    skill_categories = SkillCategory.objects.prefetch_related(
        'skills__query'  # This would need to be skills with filter
    ).all()
    
    # Filter public skills
    for category in skill_categories:
        category.public_skills = category.skills.filter(is_public=True)
    
    projects = Project.objects.filter(is_public=True).prefetch_related('tags').all()
    management = Management.objects.filter(is_public=True).all()
    outputs = Output.objects.filter(is_public=True).all()
    certifications = Certification.objects.filter(is_public=True).all()
    attachments = Attachment.objects.filter(is_public=True).all()
    
    # Filter expired attachments
    valid_attachments = []
    for attachment in attachments:
        if not attachment.is_expired():
            valid_attachments.append(attachment)
    
    # Process summary strengths
    strengths_list = []
    if summary and summary.strengths:
        strengths_list = [s.strip() for s in summary.strengths.split(',')]
    
    context = {
        'profile': profile,
        'summary': summary,
        'strengths_list': strengths_list,
        'skill_categories': skill_categories,
        'projects': projects,
        'management': management,
        'outputs': outputs,
        'certifications': certifications,
        'attachments': valid_attachments,
    }
    
    return render(request, 'portfolio/view.html', context)


@login_required(login_url='login')
def attachment_view(request, attachment_id):
    """View PDF attachment with access control."""
    attachment = get_object_or_404(Attachment, id=attachment_id)
    
    # Check access
    if not attachment.is_public:
        return HttpResponseForbidden('このファイルにアクセス権限がありません。')
    
    if attachment.is_expired():
        return Http404('このファイルは期限切れです。')
    
    log_audit(request, AuditLog.Action.VIEW, target_type='Attachment', target_id=attachment_id)
    
    # Return file
    try:
        return FileResponse(attachment.file.open('rb'), content_type='application/pdf')
    except:
        return Http404('ファイルが見つかりません。')


@login_required(login_url='login')
def attachment_download(request, attachment_id):
    """Download PDF attachment with access control."""
    attachment = get_object_or_404(Attachment, id=attachment_id)
    
    # Check access
    if not attachment.is_public or not attachment.allow_download:
        return HttpResponseForbidden('このファイルのダウンロード権限がありません。')
    
    if attachment.is_expired():
        return Http404('このファイルは期限切れです。')
    
    log_audit(request, AuditLog.Action.DOWNLOAD, target_type='Attachment', target_id=attachment_id)
    
    # Return file for download
    try:
        response = FileResponse(attachment.file.open('rb'), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{attachment.title}.pdf"'
        return response
    except:
        return Http404('ファイルが見つかりません。')


# ======================== Admin Views ========================

@login_required(login_url='login')
def admin_dashboard(request):
    """Admin dashboard."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    context = {
        'pending_requests': AccessRequest.objects.filter(status=AccessRequest.Status.PENDING).count(),
        'active_viewers': User.objects.filter(role=User.Role.VIEWER, is_enabled=True).count(),
        'total_projects': Project.objects.count(),
        'unread_emails': ReceivedEmail.objects.filter(is_read=False).count(),
        'recent_logs': AuditLog.objects.all()[:10],
    }
    
    return render(request, 'admin/dashboard.html', context)


@login_required(login_url='login')
def admin_profile_edit(request):
    """Edit profile (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    profile = Profile.objects.first()
    
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            log_audit(request, AuditLog.Action.EDIT, target_type='Profile')
            messages.success(request, 'プロフィールを更新しました。')
            return redirect('admin_dashboard')
    else:
        form = ProfileForm(instance=profile)
    
    return render(request, 'admin/profile_edit.html', {'form': form})


@login_required(login_url='login')
def admin_summary_edit(request):
    """Edit summary (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    summary = Summary.objects.first()
    
    if request.method == 'POST':
        form = SummaryForm(request.POST, instance=summary)
        if form.is_valid():
            form.save()
            log_audit(request, AuditLog.Action.EDIT, target_type='Summary')
            messages.success(request, '職務要約を更新しました。')
            return redirect('admin_dashboard')
    else:
        form = SummaryForm(instance=summary)
    
    return render(request, 'admin/summary_edit.html', {'form': form})


# Skills management
@login_required(login_url='login')
def admin_skills_list(request):
    """List skills (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    skills = Skill.objects.all()
    return render(request, 'admin/skills_list.html', {'skills': skills})


@login_required(login_url='login')
def admin_skill_edit(request, skill_id=None):
    """Edit/create skill (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    skill = None
    if skill_id:
        skill = get_object_or_404(Skill, id=skill_id)
    
    if request.method == 'POST':
        form = SkillForm(request.POST, instance=skill)
        if form.is_valid():
            form.save()
            log_audit(request, AuditLog.Action.EDIT, target_type='Skill', target_id=skill_id)
            messages.success(request, 'スキルを保存しました。')
            return redirect('admin_skills_list')
    else:
        form = SkillForm(instance=skill)
    
    return render(request, 'admin/skill_edit.html', {'form': form, 'skill': skill})


# Projects management
@login_required(login_url='login')
def admin_projects_list(request):
    """List projects (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    projects = Project.objects.all()
    return render(request, 'admin/projects_list.html', {'projects': projects})


@login_required(login_url='login')
def admin_project_edit(request, project_id=None):
    """Edit/create project (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    project = None
    if project_id:
        project = get_object_or_404(Project, id=project_id)
    
    if request.method == 'POST':
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            log_audit(request, AuditLog.Action.EDIT, target_type='Project', target_id=project_id)
            messages.success(request, '案件を保存しました。')
            return redirect('admin_projects_list')
    else:
        form = ProjectForm(instance=project)
    
    return render(request, 'admin/project_edit.html', {'form': form, 'project': project})


# Management records
@login_required(login_url='login')
def admin_management_list(request):
    """List management records (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    records = Management.objects.all()
    return render(request, 'admin/management_list.html', {'records': records})


# Outputs management
@login_required(login_url='login')
def admin_outputs_list(request):
    """List outputs (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    outputs = Output.objects.all()
    return render(request, 'admin/outputs_list.html', {'outputs': outputs})


# Certifications management
@login_required(login_url='login')
def admin_certifications_list(request):
    """List certifications (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    certifications = Certification.objects.all()
    return render(request, 'admin/certifications_list.html', {'certifications': certifications})


# Attachments management
@login_required(login_url='login')
def admin_attachments_list(request):
    """List attachments (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    attachments = Attachment.objects.all()
    return render(request, 'admin/attachments_list.html', {'attachments': attachments})


@login_required(login_url='login')
def admin_attachment_edit(request, attachment_id=None):
    """Edit/upload attachment (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    attachment = None
    if attachment_id:
        attachment = get_object_or_404(Attachment, id=attachment_id)
    
    if request.method == 'POST':
        form = AttachmentForm(request.POST, request.FILES, instance=attachment)
        if form.is_valid():
            form.save()
            log_audit(request, AuditLog.Action.EDIT, target_type='Attachment', target_id=attachment_id)
            messages.success(request, '添付資料を保存しました。')
            return redirect('admin_attachments_list')
    else:
        form = AttachmentForm(instance=attachment)
    
    return render(request, 'admin/attachment_edit.html', {'form': form, 'attachment': attachment})


# Access requests management
@login_required(login_url='login')
def admin_access_requests_list(request):
    """List access requests (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    requests = AccessRequest.objects.all()
    return render(request, 'admin/access_requests_list.html', {'requests': requests})


@login_required(login_url='login')
def admin_access_request_detail(request, request_id):
    """View access request detail (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    access_request = get_object_or_404(AccessRequest, id=request_id)
    return render(request, 'admin/access_request_detail.html', {'request': access_request})


def generate_random_password(length=12):
    """Generate random password."""
    chars = string.ascii_letters + string.digits + string.punctuation
    return ''.join(random.choice(chars) for _ in range(length))


@login_required(login_url='login')
def admin_access_request_approve(request, request_id):
    """Approve access request (ADMIN)."""
    if request.method != 'POST':
        return HttpResponseForbidden()
    
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    access_request = get_object_or_404(AccessRequest, id=request_id)
    
    if access_request.status != AccessRequest.Status.PENDING:
        messages.error(request, '保留中の申請のみ承認できます。')
        return redirect('admin_access_request_detail', request_id=request_id)
    
    # Create VIEWER user
    password = generate_random_password()
    login_id = f"viewer_{access_request.id}"
    
    viewer_user = User.objects.create_user(
        username=login_id,
        email=access_request.email,
        first_name=access_request.name,
        password=password,
        role=User.Role.VIEWER,
        expires_at=timezone.now() + timedelta(days=30)
    )
    
    # Update access request
    access_request.approved_user = viewer_user
    access_request.status = AccessRequest.Status.APPROVED
    access_request.initial_password = password
    access_request.processed_at = timezone.now()
    access_request.save()
    
    log_audit(request, AuditLog.Action.APPROVE, target_type='AccessRequest', target_id=request_id)
    messages.success(request, f'申請を承認しました。ID: {login_id}, パスワード: {password}')
    
    return redirect('admin_access_request_detail', request_id=request_id)


@login_required(login_url='login')
def admin_access_request_reject(request, request_id):
    """Reject access request (ADMIN)."""
    if request.method != 'POST':
        return HttpResponseForbidden()
    
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    access_request = get_object_or_404(AccessRequest, id=request_id)
    access_request.status = AccessRequest.Status.REJECTED
    access_request.processed_at = timezone.now()
    access_request.save()
    
    log_audit(request, AuditLog.Action.REJECT, target_type='AccessRequest', target_id=request_id)
    messages.success(request, '申請を却下しました。')
    
    return redirect('admin_access_requests_list')


# Audit logs
@login_required(login_url='login')
def admin_audit_logs(request):
    """View audit logs (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    logs = AuditLog.objects.all()
    return render(request, 'admin/audit_logs.html', {'logs': logs})


# Users management
@login_required(login_url='login')
def admin_users_list(request):
    """List VIEWER users (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    users = User.objects.filter(role=User.Role.VIEWER)
    return render(request, 'admin/users_list.html', {'users': users})


@login_required(login_url='login')
@require_http_methods(["GET", "POST"])
def admin_user_edit(request, user_id):
    """Edit VIEWER user (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    user = get_object_or_404(User, id=user_id, role=User.Role.VIEWER)
    
    if request.method == 'POST':
        user.username = request.POST.get('username', user.username)
        user.email = request.POST.get('email', user.email)
        user.is_enabled = request.POST.get('is_enabled') == 'on'
        
        # 閲覧申請情報の氏名と組織名を更新
        if user.approved_request:
            user.approved_request.name = request.POST.get('name', user.approved_request.name)
            user.approved_request.organization = request.POST.get('organization', user.approved_request.organization)
            user.approved_request.save()
        
        expires_at_str = request.POST.get('expires_at', '')
        if expires_at_str:
            try:
                user.expires_at = datetime.strptime(expires_at_str, '%Y-%m-%d')
            except ValueError:
                messages.error(request, '日付形式が正しくありません。')
                return render(request, 'admin/user_edit.html', {'user': user})
        
        user.save()
        log_audit(request, AuditLog.Action.EDIT, user=user, details={'target_user_id': user_id})
        messages.success(request, 'ユーザーを更新しました。')
        return redirect('admin_users_list')
    
    return render(request, 'admin/user_edit.html', {'user': user})


@login_required(login_url='login')
@require_http_methods(["GET", "POST"])
def admin_user_delete(request, user_id):
    """Delete VIEWER user (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    user = get_object_or_404(User, id=user_id, role=User.Role.VIEWER)
    
    if request.method == 'POST':
        username = user.username
        user.delete()
        log_audit(request, AuditLog.Action.DELETE, details={'deleted_user': username, 'user_id': user_id})
        messages.success(request, f'ユーザー "{username}" を削除しました。')
        return redirect('admin_users_list')
    
    return render(request, 'admin/user_delete_confirm.html', {'user': user})


@login_required(login_url='login')
@require_http_methods(["GET", "POST"])
def admin_user_reset_password(request, user_id):
    """Reset VIEWER user password (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    user = get_object_or_404(User, id=user_id, role=User.Role.VIEWER)
    
    if request.method == 'POST':
        password_option = request.POST.get('password_option', 'random')
        new_password = ''
        
        if password_option == 'random':
            # Generate random password
            chars = string.ascii_letters + string.digits + string.punctuation
            new_password = ''.join(random.choice(chars) for _ in range(12))
        else:
            # User specified password
            new_password = request.POST.get('custom_password', '')
            if not new_password or len(new_password) < 8:
                messages.error(request, 'パスワードは8文字以上である必要があります。')
                return render(request, 'admin/user_reset_password.html', {'user': user})
        
        # Set password
        user.set_password(new_password)
        user.failed_count = 0  # Reset failed login count
        user.locked_until = None  # Unlock account
        user.save()
        
        log_audit(request, AuditLog.Action.EDIT, user=user, 
                 details={'action': 'password_reset', 'target_user_id': user_id})
        
        # Render confirmation page with password
        return render(request, 'admin/user_password_reset_confirm.html', {
            'user': user,
            'new_password': new_password,
            'password_option': password_option
        })
    
    return render(request, 'admin/user_reset_password.html', {'user': user})


# ======================== Admin Account ========================

@login_required(login_url='login')
@require_http_methods(["GET", "POST"])
def admin_account_settings(request):
    """Admin account settings."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    admin_user = request.user
    
    if request.method == 'POST':
        admin_user.username = request.POST.get('username', admin_user.username)
        admin_user.first_name = request.POST.get('first_name', admin_user.first_name)
        admin_user.email = request.POST.get('email', admin_user.email)
        admin_user.save()
        log_audit(request, AuditLog.Action.EDIT, user=admin_user, 
                 details={'action': 'admin_account_update'})
        messages.success(request, '管理者アカウント情報を更新しました。')
        return redirect('admin_account_settings')
    
    return render(request, 'admin/admin_account_settings.html', {'admin_user': admin_user})


@login_required(login_url='login')
@require_http_methods(["GET", "POST"])
def admin_change_password(request):
    """Admin change password."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    if request.method == 'POST':
        old_password = request.POST.get('old_password', '')
        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')
        
        # Validate old password
        if not request.user.check_password(old_password):
            messages.error(request, '現在のパスワードが正しくありません。')
            return render(request, 'admin/admin_change_password.html')
        
        # Validate new password
        if len(new_password) < 8:
            messages.error(request, 'パスワードは8文字以上である必要があります。')
            return render(request, 'admin/admin_change_password.html')
        
        if new_password != confirm_password:
            messages.error(request, 'パスワードが一致しません。')
            return render(request, 'admin/admin_change_password.html')
        
        # Change password
        request.user.set_password(new_password)
        request.user.save()
        
        log_audit(request, AuditLog.Action.EDIT, user=request.user,
                 details={'action': 'admin_password_change'})
        
        messages.success(request, 'パスワードを変更しました。')
        return redirect('admin_account_settings')
    
    return render(request, 'admin/admin_change_password.html')


@login_required(login_url='login')
@require_http_methods(["GET", "POST"])
def admin_email_settings(request):
    """Email settings (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    from .models import EmailSettings
    from .forms import EmailSettingsForm
    
    settings_obj = EmailSettings.objects.first()
    if not settings_obj:
        settings_obj = EmailSettings.objects.create()
    
    if request.method == 'POST':
        # テスト送信リクエスト
        if 'test_smtp' in request.POST:
            test_email = request.POST.get('test_email')
            if not test_email:
                messages.error(request, 'テスト送信先メールアドレスを入力してください。')
            else:
                try:
                    # send_email_with_smtp_auth() を使用して明示的に認証
                    logger.info(f"SMTP接続テスト開始: host={settings_obj.smtp_host}, port={settings_obj.smtp_port}, "
                               f"use_tls={settings_obj.smtp_use_tls}, use_ssl={settings_obj.smtp_use_ssl}")
                    
                    send_email_with_smtp_auth(
                        email_settings=settings_obj,
                        subject='SMTPテスト送信',
                        body='これはSMTP設定のテストメールです。このメールが届けば、設定は正常に動作しています。',
                        from_email=f"{settings_obj.from_name} <{settings_obj.smtp_username}>",
                        to_addresses=[test_email]
                    )
                    
                    messages.success(request, f'テストメールを {test_email} に送信しました。受信トレイを確認してください。')
                    logger.info(f"SMTP test successful to {test_email}")
                    
                except smtplib.SMTPRecipientsRefused as e:
                    error_msg = f'受信者アドレスが拒否されました: {str(e)}'
                    logger.error(f"SMTP Test - Recipients Refused: {str(e)}")
                    
                    # OCN特有の問題かチェック
                    is_ocn = 'ocn.ne.jp' in settings_obj.smtp_host.lower()
                    error_detail = str(e)
                    
                    if is_ocn and ('Access denied' in error_detail or '5.7.1' in error_detail):
                        messages.error(request, 
                            'テスト送信に失敗しました。OCNのSMTPサーバーが外部ドメインへの送信を拒否しました。'
                            '<br><strong>対処法:</strong>'
                            '<br>1. OCNの送信認証サービス（SMTP-AUTH）が有効か確認'
                            '<br>2. 送信先がOCNドメイン以外の場合、プロバイダの送信制限を確認'
                            '<br>3. または、Gmail/Outlook等の他のSMTPサーバーを使用することを推奨します')
                    else:
                        messages.error(request, f'テスト送信に失敗しました。{error_msg}。送信元アドレス（{settings_obj.from_email}）がSMTPサーバーで認証されているか確認してください。')
                except smtplib.SMTPAuthenticationError as e:
                    logger.error(f"SMTP Test - Authentication Error: {str(e)}")
                    
                    # Gmail特有の問題かチェック
                    is_gmail = 'gmail.com' in settings_obj.smtp_host.lower()
                    
                    if is_gmail:
                        messages.error(request, 
                            'SMTP認証に失敗しました。Gmailでは通常のパスワードではなく、アプリパスワードが必要です。'
                            '<br><strong>アプリパスワードの生成手順:</strong>'
                            '<br>1. Googleアカウントにログイン'
                            '<br>2. 「セキュリティ」→「2段階認証」を有効化（まだの場合）'
                            '<br>3. 「セキュリティ」→「アプリパスワード」を選択'
                            '<br>4. アプリ名を入力（例: "ポートフォリオサイト"）'
                            '<br>5. 生成された16桁のパスワードをメール設定のパスワード欄に入力'
                            '<br><br><a href="https://myaccount.google.com/apppasswords" target="_blank">アプリパスワード生成ページを開く →</a>')
                    else:
                        messages.error(request, f'SMTP認証に失敗しました。ユーザー名（{settings_obj.smtp_username}）とパスワードを確認してください。')
                except smtplib.SMTPServerDisconnected as e:
                    logger.error(f"SMTP Test - Server Disconnected: {str(e)}")
                    messages.error(request, f'SMTP接続が切断されました。TLS/SSL設定とポート番号を確認してください。（現在の設定: TLS={settings_obj.smtp_use_tls}, SSL={settings_obj.smtp_use_ssl}, Port={settings_obj.smtp_port}）')
                except smtplib.SMTPException as e:
                    logger.error(f"SMTP Test - SMTP Exception: {str(e)}")
                    messages.error(request, f'SMTPエラー: {str(e)}')
                except Exception as e:
                    logger.error(f"SMTP Test - General Exception: {str(e)}")
                    messages.error(request, f'テスト送信に失敗しました: {str(e)}')
            # テスト送信後もフォームを表示するため、フォームを初期化
            form = EmailSettingsForm(instance=settings_obj)
        else:
            # 通常の設定保存
            form = EmailSettingsForm(request.POST, instance=settings_obj)
            if form.is_valid():
                email_settings = form.save(commit=False)
                
                # パスワードが入力されている場合のみ更新
                if form.cleaned_data.get('smtp_password'):
                    email_settings.smtp_password = form.cleaned_data['smtp_password']
                if form.cleaned_data.get('imap_password'):
                    email_settings.imap_password = form.cleaned_data['imap_password']
                
                email_settings.save()
                log_audit(request, AuditLog.Action.EDIT, target_type='EmailSettings')
                messages.success(request, 'メール設定を更新しました。')
                return redirect('admin_email_settings')
    else:
        form = EmailSettingsForm(instance=settings_obj)
    
    return render(request, 'admin/email_settings.html', {'form': form, 'settings': settings_obj})


@login_required(login_url='login')
@require_http_methods(["GET", "POST"])
def admin_mailer(request):
    """Email composer (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    from .models import EmailSettings, EmailLog
    from .forms import EmailComposeForm
    from django.core.mail import send_mail
    from django.utils import timezone
    
    # メール設定の確認
    email_settings = EmailSettings.objects.first()
    if not email_settings or not email_settings.smtp_host:
        messages.warning(request, 'メールサーバー設定が未設定です。先に設定を行ってください。')
        return redirect('admin_email_settings')
    
    if request.method == 'POST':
        form = EmailComposeForm(request.POST)
        if form.is_valid():
            # メールログを作成
            email_log = EmailLog.objects.create(
                sender=request.user,
                to_addresses=form.cleaned_data['to_addresses'],
                cc_addresses=form.cleaned_data.get('cc_addresses', ''),
                bcc_addresses=form.cleaned_data.get('bcc_addresses', ''),
                subject=form.cleaned_data['subject'],
                body=form.cleaned_data['body'],
                status=EmailLog.Status.PENDING
            )
            
            try:
                # メールアドレスリストを作成
                to_list = [email.strip() for email in form.cleaned_data['to_addresses'].split(',') if email.strip()]
                cc_list = [email.strip() for email in form.cleaned_data.get('cc_addresses', '').split(',') if email.strip()]
                bcc_list = [email.strip() for email in form.cleaned_data.get('bcc_addresses', '').split(',') if email.strip()]
                
                # 送信元アドレス（SMTP認証ユーザーと同一に設定）
                from_email_display = f"{email_settings.from_name} <{email_settings.smtp_username}>"
                
                # SMTP認証を明示的に実行してメール送信
                send_email_with_smtp_auth(
                    email_settings=email_settings,
                    subject=form.cleaned_data['subject'],
                    body=form.cleaned_data['body'],
                    from_email=from_email_display,
                    to_addresses=to_list,
                    cc_addresses=cc_list if cc_list else None,
                    bcc_addresses=bcc_list if bcc_list else None
                )
                
                # ログを更新
                email_log.status = EmailLog.Status.SENT
                email_log.sent_at = timezone.now()
                email_log.save()
                
                # 全受信者数を計算
                total_recipients = len(to_list) + len(cc_list) + len(bcc_list)
                
                try:
                    log_audit(request, AuditLog.Action.CREATE, target_type='EmailLog', 
                             details={'recipients': total_recipients})
                except Exception as audit_error:
                    logger.error(f"Audit log error: {str(audit_error)}")
                
                messages.success(request, f'メールを送信しました（宛先: {total_recipients}件）')
                return redirect('admin_mailer_history')
                
            except smtplib.SMTPRecipientsRefused as e:
                # 受信者が拒否された場合
                email_log.status = EmailLog.Status.FAILED
                email_log.error_message = f"受信者アドレスが拒否されました: {str(e)}"
                email_log.save()
                logger.error(f"SMTP Recipients Refused: {str(e)}")
                
                # OCN特有の問題かチェック
                is_ocn = 'ocn.ne.jp' in email_settings.smtp_host.lower()
                error_detail = str(e)
                
                if is_ocn and ('Access denied' in error_detail or '5.7.1' in error_detail):
                    messages.error(request, 
                        'メール送信に失敗しました。OCNのSMTPサーバーが外部ドメインへの送信を拒否しました。'
                        '<br><strong>対処法:</strong>'
                        '<br>1. OCNの送信認証サービス（SMTP-AUTH）が有効か確認'
                        '<br>2. 送信先がOCNドメイン以外の場合、プロバイダの送信制限を確認'
                        '<br>3. または、Gmail/Outlook等の他のSMTPサーバーを使用することを推奨します')
                else:
                    messages.error(request, f'メール送信に失敗しました。受信者アドレスがメールサーバーに拒否されました。送信元アドレス（{email_settings.from_email}）とSMTP認証アカウント（{email_settings.smtp_username}）が一致しているか確認してください。')
            except smtplib.SMTPAuthenticationError as e:
                # SMTP認証エラー
                email_log.status = EmailLog.Status.FAILED
                email_log.error_message = f"SMTP認証エラー: {str(e)}"
                email_log.save()
                logger.error(f"SMTP Authentication Error: {str(e)}")
                
                # Gmail特有の問題かチェック
                is_gmail = 'gmail.com' in email_settings.smtp_host.lower()
                
                if is_gmail:
                    messages.error(request, 
                        'SMTP認証に失敗しました。Gmailでは通常のパスワードではなく、アプリパスワードが必要です。'
                        '<br><strong>アプリパスワードの生成手順:</strong>'
                        '<br>1. Googleアカウントにログイン'
                        '<br>2. 「セキュリティ」→「2段階認証」を有効化（まだの場合）'
                        '<br>3. 「セキュリティ」→「アプリパスワード」を選択'
                        '<br>4. アプリ名を入力（例: "ポートフォリオサイト"）'
                        '<br>5. 生成された16桁のパスワードをメール設定のパスワード欄に入力'
                        '<br><br><a href="https://myaccount.google.com/apppasswords" target="_blank">アプリパスワード生成ページを開く →</a>')
                else:
                    messages.error(request, f'SMTP認証に失敗しました。ユーザー名（{email_settings.smtp_username}）とパスワードを確認してください。')
            except smtplib.SMTPServerDisconnected as e:
                # SMTP接続が切断された
                email_log.status = EmailLog.Status.FAILED
                email_log.error_message = f"SMTP接続エラー: {str(e)}"
                email_log.save()
                logger.error(f"SMTP Server Disconnected: {str(e)}")
                messages.error(request, f'メール送信に失敗しました。SMTP接続が予期せず閉じられました。TLS/SSL設定、ポート番号 (TLSは587, SSLは465が一般的)、またはファイアウォール設定を確認してください。')
            except smtplib.SMTPException as e:
                # その他のSMTPエラー
                email_log.status = EmailLog.Status.FAILED
                email_log.error_message = f"SMTPエラー: {str(e)}"
                email_log.save()
                logger.error(f"SMTP Exception: {str(e)}")
                messages.error(request, f'メール送信に失敗しました。SMTPエラー: {str(e)}')
            except Exception as e:
                # その他の一般的なエラー
                email_log.status = EmailLog.Status.FAILED
                email_log.error_message = str(e)
                email_log.save()
                logger.error(f"General Exception in email sending: {str(e)}")
                messages.error(request, f'メール送信に失敗しました: {str(e)}')
    else:
        form = EmailComposeForm()
    
    return render(request, 'admin/mailer.html', {'form': form, 'email_settings': email_settings})


@login_required(login_url='login')
def admin_mailer_history(request):
    """Email sending history (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    from .models import EmailLog
    
    email_logs = EmailLog.objects.all().order_by('-created_at')[:100]
    
    return render(request, 'admin/mailer_history.html', {'email_logs': email_logs})


@login_required(login_url='login')
def admin_fetch_emails(request):
    """Redirect to mailbox (IMAP emails are fetched directly, not stored in DB)."""
    folder = request.GET.get('folder', 'INBOX')
    return redirect(f"{reverse('admin_mailbox')}?tab=received&folder={folder}")


def _fetch_imap_emails(email_settings, folder='INBOX', limit=50):
    """Fetch emails directly from IMAP server without storing in DB - Chunked Batch Fetch."""
    emails = []
    import re
    import base64
    
    # Modified UTF-7エンコード関数
    def encode_mailbox_name(name):
        """IMAPのModified UTF-7エンコーディングにエンコード"""
        try:
            # ASCII文字のみの場合はそのまま返す
            if all(ord(c) < 128 for c in name):
                # ただし & は &- にエスケープ
                return name.replace('&', '&-')
            
            parts = []
            i = 0
            buffer = ''
            
            while i < len(name):
                char = name[i]
                
                # ASCII文字
                if ord(char) < 128:
                    # バッファに非ASCII文字がある場合はエンコード
                    if buffer:
                        # UTF-16 Big Endianでエンコード
                        utf16_bytes = buffer.encode('utf-16-be')
                        # Base64エンコード（Modified UTF-7では + の代わりに , を使う）
                        b64 = base64.b64encode(utf16_bytes).decode('ascii')
                        b64 = b64.rstrip('=').replace('/', ',')
                        parts.append('&' + b64 + '-')
                        buffer = ''
                    
                    # & は &- にエスケープ
                    if char == '&':
                        parts.append('&-')
                    else:
                        parts.append(char)
                else:
                    # 非ASCII文字はバッファに追加
                    buffer += char
                
                i += 1
            
            # 残りのバッファを処理
            if buffer:
                utf16_bytes = buffer.encode('utf-16-be')
                b64 = base64.b64encode(utf16_bytes).decode('ascii')
                b64 = b64.rstrip('=').replace('/', ',')
                parts.append('&' + b64 + '-')
            
            return ''.join(parts)
        except Exception as e:
            logger.warning(f'Failed to encode mailbox name {name}: {e}')
            return name
    
    try:
        # IMAP接続（短いタイムアウトでフリーズ防止）
        timeout = 5
        if email_settings.imap_use_ssl:
            imap_server = imaplib.IMAP4_SSL(email_settings.imap_host, email_settings.imap_port, timeout=timeout)
        else:
            imap_server = imaplib.IMAP4(email_settings.imap_host, email_settings.imap_port, timeout=timeout)
        
        imap_server.login(email_settings.imap_username, email_settings.imap_password)
        
        # フォルダー名をModified UTF-7にエンコード
        encoded_folder = encode_mailbox_name(folder)
        logger.info(f'Selecting folder: {folder} -> {encoded_folder}')
        
        # フォルダーを選択
        status, mailbox_data = imap_server.select(f'"{encoded_folder}"' if ' ' in encoded_folder else encoded_folder, readonly=True)
        if status != 'OK':
            logger.error(f'Failed to select folder: {folder} (encoded: {encoded_folder})')
            imap_server.logout()
            return emails
        
        # UID検索
        status, data = imap_server.uid('search', None, 'ALL')
        if status != 'OK':
            imap_server.logout()
            return emails
        
        all_uids = data[0].split()
        if not all_uids:
            imap_server.logout()
            return emails
            
        # 最新limit件のUIDを取得
        email_uids = all_uids[-limit:] if len(all_uids) > limit else all_uids
        # 新しい順に並べ替え
        email_uids = sorted(email_uids, key=lambda x: int(x), reverse=True)
        
        # 小さなチャンクサイズでタイムアウトを防止
        chunk_size = 5
        
        for i in range(0, len(email_uids), chunk_size):
            chunk = email_uids[i:i+chunk_size]
            if not chunk:
                continue
                
            uids_str = ','.join([u.decode() if isinstance(u, bytes) else str(u) for u in chunk])
            
            try:
                # 必要なヘッダーのみ取得
                fetch_cmd = '(FLAGS BODY.PEEK[HEADER.FIELDS (FROM TO CC SUBJECT DATE)])'
                status, messages_data = imap_server.uid('fetch', uids_str, fetch_cmd)
                
                if status != 'OK':
                    continue

                # レスポンス解析
                for item in messages_data:
                    if not isinstance(item, tuple):
                        continue
                        
                    try:
                        metadata = item[0].decode() if isinstance(item[0], bytes) else str(item[0])
                        header_content = item[1]
                        
                        # UID抽出
                        uid_match = re.search(r'UID (\d+)', metadata)
                        if not uid_match:
                            continue
                        uid = uid_match.group(1)
                        
                        # FLAGS抽出
                        is_read = '\\Seen' in metadata
                        is_flagged = '\\Flagged' in metadata
                        
                        # ヘッダーパース
                        msg = email.message_from_bytes(header_content)
                        
                        # メール情報を抽出
                        from_header = msg.get('From', '')
                        from_addr, from_name = _parse_email_header(from_header)
                        
                        to_header = msg.get('To', '')
                        if to_header:
                            to_header = _decode_header(to_header)
                        
                        cc_header = msg.get('Cc', '')
                        if cc_header:
                            cc_header = _decode_header(cc_header)
                        
                        subject_header = msg.get('Subject', '(件名なし)')
                        subject = _decode_header(subject_header)
                        
                        date_header = msg.get('Date', '')
                        received_at = _parse_email_date(date_header)
                        
                        emails.append({
                            'id': uid,
                            'uid': uid,
                            'folder': folder,
                            'from_address': from_addr,
                            'from_name': from_name,
                            'to_addresses': to_header or '',
                            'cc_addresses': cc_header or '',
                            'subject': subject,
                            'body': '(本文を表示するにはメールをクリックしてください)',
                            'html_body': '',
                            'is_read': is_read,
                            'is_flagged': is_flagged,
                            'received_at': received_at,
                        })
                    except Exception as parse_error:
                        logger.error(f'Error parsing email: {str(parse_error)}')
                        continue
                        
            except Exception as chunk_error:
                logger.error(f'Chunk fetch error: {str(chunk_error)}')
                continue
        
        imap_server.close()
        imap_server.logout()
        
        # 念のためソート（チャンク処理で順序が保たれているはずだが）
        emails.sort(key=lambda x: int(x['uid']), reverse=True)
        
    except Exception as e:
        logger.error(f'IMAP fetch error: {str(e)}')
    
    return emails


def _decode_header(header_str):
    """Decode email header with proper charset handling - improved version."""
    try:
        # Header オブジェクトを文字列に変換
        if hasattr(header_str, '__str__'):
            header_str_converted = str(header_str)
        else:
            header_str_converted = header_str
        
        # 既に正常な文字列の場合はそのまま返す
        if isinstance(header_str_converted, str) and all(ord(c) < 256 or ord(c) >= 0x3040 for c in header_str_converted):
            # ASCII または日本語文字を含む正常な文字列
            if '?' not in header_str_converted or '=?' not in header_str_converted:
                return header_str_converted
        
        # MIME エンコード（=?charset?encoding?...?=）をデコード
        decoded_parts = decode_header(header_str)
        decoded_str = ''
        
        for part, encoding in decoded_parts:
            if isinstance(part, bytes):
                # エンコーディングが指定されている場合
                if encoding:
                    try:
                        decoded_str += part.decode(encoding, errors='ignore')
                        continue
                    except Exception:
                        pass
                
                # エンコーディングが指定されていない、または失敗した場合
                charsets = ['utf-8', 'iso-2022-jp', 'shift_jis', 'cp932', 'euc-jp', 'iso-8859-1', 'ascii']
                decoded = False
                for cs in charsets:
                    try:
                        decoded_str += part.decode(cs, errors='ignore')
                        decoded = True
                        break
                    except Exception:
                        continue
                
                # すべて失敗した場合は replace で強制的にデコード
                if not decoded:
                    decoded_str += part.decode('utf-8', errors='replace')
            else:
                # すでに文字列の場合
                decoded_str += str(part)
        
        return decoded_str
        
    except Exception as e:
        logger.error(f"Header decode error: {str(e)}")
        return str(header_str)


def _decode_imap_folder_name(folder_bytes):
    """Decode IMAP folder name from Modified UTF-7 to Unicode."""
    try:
        if isinstance(folder_bytes, bytes):
            folder_str = folder_bytes.decode('ascii')
        else:
            folder_str = folder_bytes
        
        # Modified UTF-7 デコード
        # &- は & にデコード
        if '&' not in folder_str:
            return folder_str
        
        import base64
        result = []
        i = 0
        while i < len(folder_str):
            if folder_str[i] == '&' and i + 1 < len(folder_str):
                if folder_str[i + 1] == '-':
                    # &- は & を表す
                    result.append('&')
                    i += 2
                else:
                    # &....- の形式を探す
                    end = folder_str.find('-', i + 1)
                    if end != -1:
                        # Base64 デコード
                        b64_str = folder_str[i + 1:end]
                        try:
                            # Modified UTF-7 の Base64 は + の代わりに , を使う
                            b64_str = b64_str.replace(',', '/')
                            # パディング調整
                            padding = (4 - len(b64_str) % 4) % 4
                            b64_str += '=' * padding
                            decoded_bytes = base64.b64decode(b64_str)
                            # UTF-16 Big Endian でデコード
                            decoded_str = decoded_bytes.decode('utf-16-be')
                            result.append(decoded_str)
                            i = end + 1
                        except:
                            result.append(folder_str[i])
                            i += 1
                    else:
                        result.append(folder_str[i])
                        i += 1
            else:
                result.append(folder_str[i])
                i += 1
        
        return ''.join(result)
    except Exception as e:
        logger.error(f"IMAP folder name decode error: {str(e)}")
        return folder_bytes if isinstance(folder_bytes, str) else folder_bytes.decode('ascii', errors='ignore')


def _get_payload_decoded(part, charset=None):
    """Safely decode email part payload with charset handling."""
    try:
        payload = part.get_payload(decode=True)
        if not payload:
            return ''
        
        # charset が指定されていない場合は part から取得
        if not charset:
            charset = part.get_content_charset()
        
        # charset がまだない場合、複数の候補を試す
        if charset:
            try:
                return payload.decode(charset, errors='ignore')
            except Exception:
                pass
        
        # charset 候補リスト
        charsets = ['utf-8', 'iso-2022-jp', 'shift_jis', 'cp932', 'euc-jp', 'iso-8859-1', 'ascii']
        for cs in charsets:
            try:
                result = payload.decode(cs, errors='ignore')
                if result:
                    return result
            except:
                continue
        
        # すべて失敗した場合は replace で強制的にデコード
        return payload.decode('utf-8', errors='replace')
    except Exception as e:
        try:
            # Raw payload を返す
            raw_payload = part.get_payload()
            if isinstance(raw_payload, bytes):
                # bytes を複数の charset で試す
                charsets = ['utf-8', 'iso-2022-jp', 'shift_jis', 'cp932', 'euc-jp', 'iso-8859-1']
                for cs in charsets:
                    try:
                        return raw_payload.decode(cs, errors='ignore')
                    except:
                        continue
                return raw_payload.decode('utf-8', errors='replace')
            return str(raw_payload) if raw_payload else ''
        except:
            return ''


def _parse_email_header(header_str):
    """Parse From header to extract email address and name."""
    import re
    
    # Header オブジェクトを文字列に変換
    if hasattr(header_str, '__str__') and not isinstance(header_str, str):
        header_str = str(header_str)
    
    # None チェック
    if not header_str:
        return 'unknown@example.com', 'Unknown'
    
    # 文字列に変換してデコード
    header_str = _decode_header(header_str)
    header_str = str(header_str).strip()
    
    # Format: "Name <email@example.com>" or "email@example.com"
    match = re.match(r'(.*?)\s*<(.+?)>', header_str)
    if match:
        name = match.group(1).strip().strip('"')
        addr = match.group(2).strip()
        return addr, name
    else:
        # メールアドレスのみ
        addr = header_str.strip()
        # メールアドレスが正当な形式か簡易チェック
        if '@' in addr and '.' in addr:
            return addr, addr
        # 無効な場合はフォールバック
        return 'unknown@example.com', addr or 'Unknown'


def _parse_email_date(date_header):
    """Parse email date header to datetime."""
    from email.utils import parsedate_to_datetime
    try:
        # Header オブジェクトを文字列に変換
        if hasattr(date_header, '__str__') and not isinstance(date_header, str):
            date_header = str(date_header)
        
        return parsedate_to_datetime(date_header)
    except Exception as e:
        return timezone.now()


def _fetch_single_email_body(email_settings, folder, uid):
    """個別メールの本文のみを取得（高速化のため）"""
    import base64
    
    # Modified UTF-7エンコード関数
    def encode_mailbox_name(name):
        """IMAPのModified UTF-7エンコーディングにエンコード"""
        try:
            # ASCII文字のみの場合はそのまま返す
            if all(ord(c) < 128 for c in name):
                # ただし & は &- にエスケープ
                return name.replace('&', '&-')
            
            parts = []
            i = 0
            buffer = ''
            
            while i < len(name):
                char = name[i]
                
                # ASCII文字
                if ord(char) < 128:
                    # バッファに非ASCII文字がある場合はエンコード
                    if buffer:
                        # UTF-16 Big Endianでエンコード
                        utf16_bytes = buffer.encode('utf-16-be')
                        # Base64エンコード（Modified UTF-7では + の代わりに , を使う）
                        b64 = base64.b64encode(utf16_bytes).decode('ascii')
                        b64 = b64.rstrip('=').replace('/', ',')
                        parts.append('&' + b64 + '-')
                        buffer = ''
                    
                    # & は &- にエスケープ
                    if char == '&':
                        parts.append('&-')
                    else:
                        parts.append(char)
                else:
                    # 非ASCII文字はバッファに追加
                    buffer += char
                
                i += 1
            
            # 残りのバッファを処理
            if buffer:
                utf16_bytes = buffer.encode('utf-16-be')
                b64 = base64.b64encode(utf16_bytes).decode('ascii')
                b64 = b64.rstrip('=').replace('/', ',')
                parts.append('&' + b64 + '-')
            
            return ''.join(parts)
        except Exception as e:
            logger.warning(f'Failed to encode mailbox name {name}: {e}')
            return name
    
    try:
        # IMAP接続（タイムアウト設定）
        if email_settings.imap_use_ssl:
            imap_server = imaplib.IMAP4_SSL(email_settings.imap_host, email_settings.imap_port, timeout=8)
        else:
            imap_server = imaplib.IMAP4(email_settings.imap_host, email_settings.imap_port, timeout=8)
        
        imap_server.login(email_settings.imap_username, email_settings.imap_password)
        
        # フォルダー名をModified UTF-7にエンコード
        encoded_folder = encode_mailbox_name(folder)
        imap_server.select(encoded_folder, readonly=True)
        
        # UID で本文のみフェッチ（BODY.PEEK で既読フラグを立てない）
        status, msg_data = imap_server.uid('fetch', uid, '(BODY.PEEK[])')
        
        if status != 'OK' or not msg_data or not msg_data[0]:
            imap_server.logout()
            return '', ''
        
        msg_bytes = msg_data[0][1]
        msg = email.message_from_bytes(msg_bytes)
        
        # メール本文を取得
        body = ''
        html_body = ''
        
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                if content_type == 'text/plain' and not body:
                    body = _get_payload_decoded(part)
                elif content_type == 'text/html' and not html_body:
                    html_body = _get_payload_decoded(part)
        else:
            content_type = msg.get_content_type()
            if content_type == 'text/html':
                html_body = _get_payload_decoded(msg)
            else:
                body = _get_payload_decoded(msg)
        
        # 両方が空の場合、raw payload を試す
        if not body and not html_body:
            try:
                raw = msg.get_payload(decode=True)
                if raw:
                    for charset in ['utf-8', 'iso-2022-jp', 'shift_jis', 'cp932', 'euc-jp']:
                        try:
                            body = raw.decode(charset, errors='ignore')
                            if body:
                                break
                        except:
                            continue
            except:
                body = ''
        
        imap_server.close()
        imap_server.logout()
        
        return body, html_body
        
    except Exception as e:
        logger.error(f'Single email body fetch error: {str(e)}')
        return '', ''


@login_required(login_url='login')
def admin_mailbox(request):
    """Unified mailbox view (receive, send history, compose) (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    tab = request.GET.get('tab', 'received')  # 'received', 'sent', 'compose'
    folder = request.GET.get('folder', 'INBOX')  # IMAPフォルダー
    email_settings = EmailSettings.objects.first()
    compose_form = None
    received_emails = []
    sent_emails = []
    selected_email = None
    reply_to_email = None
    imap_folders = []
    
    # IMAPフォルダーリストを簡易版で取得（高速化のため基本フォルダーのみ）
    if email_settings and email_settings.imap_host:
        # 基本フォルダーのみ（IMAP接続を省略して高速化）
        imap_folders = [
            {'name': 'INBOX', 'encoded_name': 'INBOX', 'count': 0},
            {'name': 'Sent', 'encoded_name': 'Sent', 'count': 0},
            {'name': 'Drafts', 'encoded_name': 'Drafts', 'count': 0},
            {'name': 'Trash', 'encoded_name': 'Trash', 'count': 0},
        ]
        # オプション：詳細フォルダーリストが必要な場合のみ取得
        if request.GET.get('full_folders') == '1':
            try:
                imap_server = imaplib.IMAP4_SSL(email_settings.imap_host, email_settings.imap_port, timeout=5) if email_settings.imap_use_ssl else imaplib.IMAP4(email_settings.imap_host, email_settings.imap_port, timeout=5)
                imap_server.login(email_settings.imap_username, email_settings.imap_password)
                status, folder_list = imap_server.list()
                if status == 'OK':
                    imap_folders = []  # リセット
                    for folder_data in folder_list:
                        try:
                            folder_str = folder_data.decode('utf-8') if isinstance(folder_data, bytes) else folder_data
                            parts = folder_str.split('"')
                            if len(parts) >= 3:
                                folder_name_encoded = parts[-2]
                                folder_name = _decode_imap_folder_name(folder_name_encoded)
                                imap_folders.append({
                                    'name': folder_name,
                                    'encoded_name': folder_name_encoded,
                                    'count': 0
                                })
                        except Exception as folder_error:
                            logger.error(f"Error processing folder: {str(folder_error)}")
                            continue
                imap_server.logout()
            except Exception as e:
                logger.error(f"IMAP folder list error: {str(e)}")

    
    # Get email ID if viewing detail
    email_id = request.GET.get('email_id')
    email_type = request.GET.get('type', 'received')  # 'received' or 'sent'
    
    # Get reply-to email (IMAPから直接取得)
    reply_to_id = request.GET.get('reply_to')
    if reply_to_id and email_settings and email_settings.imap_host:
        try:
            emails = _fetch_imap_emails(email_settings, folder=folder, limit=100)
            reply_to_email = next((e for e in emails if e['uid'] == reply_to_id), None)
            if reply_to_email:
                tab = 'compose'
        except Exception as e:
            logger.error(f"Error fetching reply-to email: {str(e)}")
    
    # Handle email composition
    if request.method == 'POST' and tab == 'compose':
        compose_form = EmailComposeForm(request.POST)
        if compose_form.is_valid():
            try:
                # メールアドレスリストを作成
                to_list = [addr.strip() for addr in compose_form.cleaned_data['to_addresses'].split(',')]
                cc_list = [addr.strip() for addr in compose_form.cleaned_data.get('cc_addresses', '').split(',') if addr.strip()]
                bcc_list = [addr.strip() for addr in compose_form.cleaned_data.get('bcc_addresses', '').split(',') if addr.strip()]
                
                email_log = EmailLog.objects.create(
                    sender=request.user,
                    to_addresses=compose_form.cleaned_data['to_addresses'],
                    cc_addresses=compose_form.cleaned_data.get('cc_addresses', ''),
                    bcc_addresses=compose_form.cleaned_data.get('bcc_addresses', ''),
                    subject=compose_form.cleaned_data['subject'],
                    body=compose_form.cleaned_data['body'],
                    status=EmailLog.Status.PENDING
                )
                
                # 送信元アドレス（SMTP認証ユーザーと同一に設定）
                from_email_display = f"{email_settings.from_name} <{email_settings.smtp_username}>"
                
                # SMTP認証を明示的に実行してメール送信
                send_email_with_smtp_auth(
                    email_settings=email_settings,
                    subject=compose_form.cleaned_data['subject'],
                    body=compose_form.cleaned_data['body'],
                    from_email=from_email_display,
                    to_addresses=to_list,
                    cc_addresses=cc_list if cc_list else None,
                    bcc_addresses=bcc_list if bcc_list else None
                )
                
                email_log.status = EmailLog.Status.SENT
                email_log.sent_at = timezone.now()
                email_log.save()
                
                # 全受信者数を計算
                total_recipients = len(to_list) + len(cc_list) + len(bcc_list)
                
                try:
                    log_audit(request, AuditLog.Action.CREATE, target_type='EmailLog',
                             details={'recipients': total_recipients})
                except Exception as audit_error:
                    logger.error(f"Audit log error: {str(audit_error)}")
                
                messages.success(request, f'メールを送信しました（宛先: {total_recipients}件）')
                return redirect('admin_mailbox')
                
            except smtplib.SMTPRecipientsRefused as e:
                # 受信者が拒否された場合
                email_log.status = EmailLog.Status.FAILED
                email_log.error_message = f"受信者アドレスが拒否されました: {str(e)}"
                email_log.save()
                logger.error(f"SMTP Recipients Refused: {str(e)}")
                
                # OCN特有の問題かチェック
                is_ocn = 'ocn.ne.jp' in email_settings.smtp_host.lower()
                error_detail = str(e)
                
                if is_ocn and ('Access denied' in error_detail or '5.7.1' in error_detail):
                    messages.error(request, 
                        'メール送信に失敗しました。OCNのSMTPサーバーが外部ドメインへの送信を拒否しました。'
                        '<br><strong>対処法:</strong>'
                        '<br>1. OCNの送信認証サービス（SMTP-AUTH）が有効か確認'
                        '<br>2. 送信先がOCNドメイン以外の場合、プロバイダの送信制限を確認'
                        '<br>3. または、Gmail/Outlook等の他のSMTPサーバーを使用することを推奨します')
                else:
                    messages.error(request, f'メール送信に失敗しました。受信者アドレスがメールサーバーに拒否されました。送信元アドレス（{email_settings.from_email}）とSMTP認証アカウント（{email_settings.smtp_username}）が一致しているか確認してください。')
            except smtplib.SMTPAuthenticationError as e:
                # SMTP認証エラー
                email_log.status = EmailLog.Status.FAILED
                email_log.error_message = f"SMTP認証エラー: {str(e)}"
                email_log.save()
                logger.error(f"SMTP Authentication Error: {str(e)}")
                
                # Gmail特有の問題かチェック
                is_gmail = 'gmail.com' in email_settings.smtp_host.lower()
                
                if is_gmail:
                    messages.error(request, 
                        'SMTP認証に失敗しました。Gmailでは通常のパスワードではなく、アプリパスワードが必要です。'
                        '<br><strong>アプリパスワードの生成手順:</strong>'
                        '<br>1. Googleアカウントにログイン'
                        '<br>2. 「セキュリティ」→「2段階認証」を有効化（まだの場合）'
                        '<br>3. 「セキュリティ」→「アプリパスワード」を選択'
                        '<br>4. アプリ名を入力（例: "ポートフォリオサイト"）'
                        '<br>5. 生成された16桁のパスワードをメール設定のパスワード欄に入力'
                        '<br><br><a href="https://myaccount.google.com/apppasswords" target="_blank">アプリパスワード生成ページを開く →</a>')
                else:
                    messages.error(request, f'SMTP認証に失敗しました。ユーザー名（{email_settings.smtp_username}）とパスワードを確認してください。')
            except smtplib.SMTPServerDisconnected as e:
                # SMTP接続が切断された
                email_log.status = EmailLog.Status.FAILED
                email_log.error_message = f"SMTP接続エラー: {str(e)}"
                email_log.save()
                logger.error(f"SMTP Server Disconnected: {str(e)}")
                messages.error(request, f'メール送信に失敗しました。SMTP接続が予期せず閉じられました。TLS/SSL設定、ポート番号 (TLSは587, SSLは465が一般的)、またはファイアウォール設定を確認してください。')
            except smtplib.SMTPException as e:
                # その他のSMTPエラー
                email_log.status = EmailLog.Status.FAILED
                email_log.error_message = f"SMTPエラー: {str(e)}"
                email_log.save()
                logger.error(f"SMTP Exception: {str(e)}")
                messages.error(request, f'メール送信に失敗しました。SMTPエラー: {str(e)}')
            except Exception as e:
                # その他の一般的なエラー
                email_log.status = EmailLog.Status.FAILED
                email_log.error_message = str(e)
                email_log.save()
                logger.error(f"General Exception in email sending: {str(e)}")
                messages.error(request, f'メール送信に失敗しました: {str(e)}')
    else:
        # 返信の場合は初期値を設定
        if reply_to_email:
            initial_data = {
                'to_addresses': reply_to_email.get('from_address', ''),
                'subject': f'Re: {reply_to_email.get("subject", "")}' if not reply_to_email.get('subject', '').startswith('Re:') else reply_to_email.get('subject', ''),
                'body': f'\n\n------- 元のメッセージ -------\nFrom: {reply_to_email.get("from_name", "")} <{reply_to_email.get("from_address", "")}>\nDate: {reply_to_email.get("received_at", "")}\nSubject: {reply_to_email.get("subject", "")}\n\n{reply_to_email.get("body", "")}'
            }
            compose_form = EmailComposeForm(initial=initial_data)
        else:
            compose_form = EmailComposeForm()
    
    # Get email lists (直接IMAPから取得)
    if tab == 'received' and email_settings and email_settings.imap_host:
        # 初期表示は20件（高速化）、必要に応じて増やす
        limit = int(request.GET.get('limit', 20))
        received_emails = _fetch_imap_emails(email_settings, folder=folder, limit=limit)
        if email_id:
            # UIDで検索
            selected_email = next((e for e in received_emails if e['uid'] == email_id), None)
            # 辞書形式でアクセスできるようにクラス化
            if selected_email:
                class EmailDict(dict):
                    def __getattr__(self, key):
                        return self.get(key)
                selected_email = EmailDict(selected_email)
    elif tab == 'sent':
        sent_emails = EmailLog.objects.all().order_by('-created_at')
        if email_id:
            try:
                selected_email = EmailLog.objects.get(pk=email_id)
            except EmailLog.DoesNotExist:
                pass
    
    # Count unread emails
    unread_count = sum(1 for e in received_emails if not e.get('is_read', False)) if isinstance(received_emails, list) else 0
    total_unread_count = unread_count
    
    # フォルダー名をデコード（表示用）
    folder_display_name = _decode_imap_folder_name(folder)
    
    context = {
        'tab': tab,
        'folder': folder,
        'folder_display_name': folder_display_name,
        'imap_folders': imap_folders,
        'compose_form': compose_form,
        'received_emails': received_emails,
        'sent_emails': sent_emails,
        'selected_email': selected_email,
        'selected_email_type': email_type,
        'email_settings': email_settings,
        'unread_count': unread_count,
        'total_unread_count': total_unread_count,
        'reply_to_email': reply_to_email,
    }
    
    return render(request, 'admin/mailbox.html', context)


@login_required(login_url='login')
@require_http_methods(["POST"])
def admin_delete_received_email(request, email_id):
    """Delete a received email from IMAP server (ADMIN)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    folder = request.GET.get('folder', 'INBOX')
    
    try:
        email_settings = EmailSettings.objects.first()
        if not email_settings or not email_settings.imap_host:
            messages.error(request, 'IMAP設定が見つかりません。')
            return redirect('admin_mailbox')
        
        # IMAP接続
        imap_server = imaplib.IMAP4_SSL(email_settings.imap_host, email_settings.imap_port) if email_settings.imap_use_ssl else imaplib.IMAP4(email_settings.imap_host, email_settings.imap_port)
        imap_server.login(email_settings.imap_username, email_settings.imap_password)
        
        # フォルダーを選択
        imap_server.select(f'"{folder}"' if ' ' in folder else folder)
        
        # UIDで検索
        status, data = imap_server.uid('SEARCH', None, f'UID {email_id}')
        if status == 'OK' and data[0]:
            # 削除フラグを設定
            imap_server.uid('STORE', email_id, '+FLAGS', '(\\Deleted)')
            # 削除を実行
            imap_server.expunge()
        
        imap_server.close()
        imap_server.logout()
        
        messages.success(request, 'メールを削除しました。')
        
        try:
            log_audit(request, AuditLog.Action.DELETE, target_type='IMAPEmail', target_id=email_id, details={'folder': folder})
        except Exception as audit_error:
            logger.error(f"Audit log error: {str(audit_error)}")
    
    except Exception as e:
        messages.error(request, f'メール削除に失敗しました: {str(e)}')
        logger.error(f'Delete email error: {str(e)}')
    
    return redirect(f"{reverse('admin_mailbox')}?tab=received&folder={folder}")


@login_required(login_url='login')
def admin_get_email_body(request, uid):
    from .gmail_views import api_get_emails
    if not is_admin(request.user):
        return JsonResponse({'error': '管理者のみアクセス可能です。'}, status=403)
    
    folder = request.GET.get('folder', 'INBOX')
    
    try:
        email_settings = EmailSettings.objects.first()
        if not email_settings or not email_settings.imap_host:
            return JsonResponse({'error': 'IMAP設定が見つかりません。'}, status=400)
        
        body, html_body = _fetch_single_email_body(email_settings, folder, uid)
        
        return JsonResponse({'success': True, 'body': body, 'html_body': html_body})
    except Exception as e:
        logger.error(f'Email body fetch error: {str(e)}')
        return JsonResponse({'error': str(e)}, status=500)

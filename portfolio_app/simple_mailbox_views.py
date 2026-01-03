# Outlook-style Mailbox Views
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponseForbidden
from django.views.decorators.http import require_http_methods
from functools import wraps
import logging
import imaplib

from .models import EmailSettings
from .utils import is_admin

logger = logging.getLogger(__name__)


# API用デコレータ：未ログインならJSONで401を返す（HTMLリダイレクトではなく）
def api_login_required(view_func):
    """API エンドポイント用ログイン必須デコレータ（JSON応答）"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({
                'success': False,
                'error': 'ログインが必要です。',
                'code': 'UNAUTHORIZED'
            }, status=401)
        return view_func(request, *args, **kwargs)
    return wrapper


@login_required(login_url='login')
def simple_mailbox(request):
    """Outlook-style mailbox view (React version)."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    return render(request, 'admin/mailbox.html')


@login_required(login_url='login')
def mailbox_debug(request):
    """Debug page for React mailbox."""
    if not is_admin(request.user):
        return HttpResponseForbidden('管理者のみアクセス可能です。')
    
    return render(request, 'admin/mailbox_debug.html')


@api_login_required
@require_http_methods(['GET'])
def api_simple_get_emails(request):
    """API: Get emails with Outlook-style features."""
    if not is_admin(request.user):
        return JsonResponse({'success': False, 'error': '管理者のみアクセス可能です。'}, status=403)
    
    try:
        email_settings = EmailSettings.objects.first()
        if not email_settings or not email_settings.imap_host:
            return JsonResponse({
                'success': False,
                'error': 'メール設定がありません。先にメール設定を行ってください。'
            }, status=400)
        
        folder = request.GET.get('folder', 'INBOX')
        limit = int(request.GET.get('limit', 50))
        
        # フォルダー名の正規化（複数のパターンに対応）
        folder_map = {
            'INBOX': 'INBOX',
            'Sent': ['Sent', '[Gmail]/Sent Mail', '送信済みメール'],
            'Drafts': ['Drafts', '[Gmail]/Drafts', '下書き'],
            'Archive': ['Archive', '[Gmail]/All Mail', 'すべてのメール'],
            'Junk': ['Junk', '[Gmail]/Spam', 'スパム'],
            'Trash': ['Trash', '[Gmail]/Bin', 'ゴミ箱'],
        }
        
        actual_folder = folder
        if folder in folder_map:
            # マッピングされたフォルダーリストを取得
            folder_options = folder_map[folder]
            if isinstance(folder_options, list):
                # サーバー側でサポートされているフォルダー名を検出
                import imaplib
                try:
                    imap_conn = imaplib.IMAP4(email_settings.imap_host, email_settings.imap_port, timeout=5)
                    imap_conn.login(email_settings.imap_username, email_settings.imap_password)
                    status, mailbox_list = imap_conn.list()
                    imap_conn.logout()
                    
                    if status == 'OK':
                        mailbox_names = [m.decode().split('"')[-2] if '"' in m.decode() else m.decode().split()[-1] 
                                        for m in mailbox_list]
                        # サポートされているフォルダーを探す
                        for option in folder_options:
                            if any(option.lower() == mb.lower() for mb in mailbox_names):
                                actual_folder = next(mb for mb in mailbox_names if mb.lower() == option.lower())
                                break
                except:
                    actual_folder = folder_options[0]
            else:
                actual_folder = folder_options
        
        # IMAP接続して取得
        from .views import _fetch_imap_emails
        emails = _fetch_imap_emails(email_settings, folder=actual_folder, limit=limit)
        
        # ボディプレビューを追加
        for email in emails:
            if email.get('body'):
                preview = email['body'].replace('\n', ' ').strip()
                email['body_preview'] = preview[:100] + '...' if len(preview) > 100 else preview
            else:
                email['body_preview'] = ''
        
        logger.info(f'API returning {len(emails)} emails with UIDs: {[e.get("uid") for e in emails[:3]]}')
        
        return JsonResponse({
            'success': True,
            'emails': emails,
            'count': len(emails),
            'folder': folder
        })
        
    except Exception as e:
        logger.error(f'Outlook email fetch error: {str(e)}')
        return JsonResponse({
            'success': False,
            'error': f'メール取得エラー: {str(e)}'
        }, status=500)


@api_login_required
@require_http_methods(['GET'])
def api_simple_get_email_body(request, uid):
    """API: Get single email body."""
    logger.info(f'[EMAIL_DETAIL_API] Request received for UID: {uid}')
    if not is_admin(request.user):
        logger.warning(f'[EMAIL_DETAIL_API] Unauthorized access attempt for UID: {uid}')
        return JsonResponse({'success': False, 'error': '管理者のみアクセス可能です。'}, status=403)
    
    try:
        email_settings = EmailSettings.objects.first()
        if not email_settings:
            return JsonResponse({'success': False, 'error': 'メール設定がありません。'}, status=400)
        
        folder = request.GET.get('folder', 'INBOX')
        
        # フォルダー名の正規化
        folder_map = {
            'INBOX': 'INBOX',
            'Sent': ['Sent', '[Gmail]/Sent Mail', '送信済みメール'],
            'Drafts': ['Drafts', '[Gmail]/Drafts', '下書き'],
            'Archive': ['Archive', '[Gmail]/All Mail', 'すべてのメール'],
            'Junk': ['Junk', '[Gmail]/Spam', 'スパム'],
            'Trash': ['Trash', '[Gmail]/Bin', 'ゴミ箱'],
        }
        
        actual_folder = folder
        if folder in folder_map:
            folder_options = folder_map[folder]
            if isinstance(folder_options, list):
                import imaplib
                try:
                    imap_conn = imaplib.IMAP4(email_settings.imap_host, email_settings.imap_port, timeout=5)
                    imap_conn.login(email_settings.imap_username, email_settings.imap_password)
                    status, mailbox_list = imap_conn.list()
                    imap_conn.logout()
                    
                    if status == 'OK':
                        mailbox_names = [m.decode().split('"')[-2] if '"' in m.decode() else m.decode().split()[-1] 
                                        for m in mailbox_list]
                        for option in folder_options:
                            if any(option.lower() == mb.lower() for mb in mailbox_names):
                                actual_folder = next(mb for mb in mailbox_names if mb.lower() == option.lower())
                                break
                except:
                    actual_folder = folder_options[0]
            else:
                actual_folder = folder_options
        
        from .views import _fetch_single_email_body
        body, html_body = _fetch_single_email_body(email_settings, actual_folder, uid)
        
        return JsonResponse({
            'success': True,
            'email': {
                'uid': uid,
                'body': body or '(本文なし)',
                'html_body': html_body
            }
        })
        
    except Exception as e:
        logger.error(f'Email body fetch error: {str(e)}')
        return JsonResponse({
            'success': False,
            'error': f'本文取得エラー: {str(e)}'
        }, status=500)


@login_required(login_url='login')
@require_http_methods(['POST'])
def api_simple_send_email(request):
    """API: Send email."""
    if not is_admin(request.user):
        return JsonResponse({'success': False, 'error': '管理者のみアクセス可能です。'}, status=403)
    
    try:
        email_settings = EmailSettings.objects.first()
        if not email_settings:
            return JsonResponse({'success': False, 'error': 'メール設定がありません。'}, status=400)
        
        to = request.POST.get('to', '').strip()
        cc = request.POST.get('cc', '').strip()
        subject = request.POST.get('subject', '').strip()
        body = request.POST.get('body', '').strip()
        
        if not to or not subject:
            return JsonResponse({'success': False, 'error': '宛先と件名は必須です。'}, status=400)
        
        # SMTP送信
        from .views import send_email_with_smtp_auth
        from_display = f"{email_settings.from_name} <{email_settings.smtp_username}>"
        
        to_list = [addr.strip() for addr in to.split(',')]
        cc_list = [addr.strip() for addr in cc.split(',') if addr.strip()] if cc else None
        
        send_email_with_smtp_auth(
            email_settings=email_settings,
            subject=subject,
            body=body,
            from_email=from_display,
            to_addresses=to_list,
            cc_addresses=cc_list,
            bcc_addresses=None
        )
        
        return JsonResponse({
            'success': True,
            'message': 'メールを送信しました'
        })
        
    except Exception as e:
        logger.error(f'Email send error: {str(e)}')
        return JsonResponse({
            'success': False,
            'error': f'送信エラー: {str(e)}'
        }, status=500)


@login_required(login_url='login')
@require_http_methods(['POST'])
def api_toggle_flag(request, uid):
    """API: Toggle flag on email."""
    if not is_admin(request.user):
        return JsonResponse({'success': False, 'error': '管理者のみアクセス可能です。'}, status=403)
    
    try:
        email_settings = EmailSettings.objects.first()
        if not email_settings:
            return JsonResponse({'success': False, 'error': 'メール設定がありません。'}, status=400)
        
        folder = request.POST.get('folder', 'INBOX')
        
        # IMAP接続してフラグ切り替え
        if email_settings.imap_use_ssl:
            imap = imaplib.IMAP4_SSL(email_settings.imap_host, email_settings.imap_port, timeout=5)
        else:
            imap = imaplib.IMAP4(email_settings.imap_host, email_settings.imap_port, timeout=5)
        
        imap.login(email_settings.imap_username, email_settings.imap_password)
        imap.select(folder)
        
        # 現在のフラグ状態を取得
        status, data = imap.uid('fetch', uid, '(FLAGS)')
        if status == 'OK' and data[0]:
            flags_str = data[0].decode() if isinstance(data[0], bytes) else str(data[0])
            is_flagged = '\\Flagged' in flags_str
            
            # フラグを切り替え
            if is_flagged:
                imap.uid('store', uid, '-FLAGS', '\\Flagged')
            else:
                imap.uid('store', uid, '+FLAGS', '\\Flagged')
        
        imap.close()
        imap.logout()
        
        return JsonResponse({'success': True})
        
    except Exception as e:
        logger.error(f'Flag toggle error: {str(e)}')
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required(login_url='login')
@require_http_methods(['POST'])
def api_mark_read(request):
    """API: Mark emails as read."""
    if not is_admin(request.user):
        return JsonResponse({'success': False, 'error': '管理者のみアクセス可能です。'}, status=403)
    
    try:
        import json
        data = json.loads(request.body)
        uids = data.get('uids', [])
        
        if not uids:
            return JsonResponse({'success': False, 'error': 'UIDが指定されていません'}, status=400)
        
        email_settings = EmailSettings.objects.first()
        if not email_settings:
            return JsonResponse({'success': False, 'error': 'メール設定がありません。'}, status=400)
        
        folder = data.get('folder', 'INBOX')
        
        # IMAP接続して既読マーク
        if email_settings.imap_use_ssl:
            imap = imaplib.IMAP4_SSL(email_settings.imap_host, email_settings.imap_port, timeout=5)
        else:
            imap = imaplib.IMAP4(email_settings.imap_host, email_settings.imap_port, timeout=5)
        
        imap.login(email_settings.imap_username, email_settings.imap_password)
        imap.select(folder)
        
        for uid in uids:
            imap.uid('store', uid, '+FLAGS', '\\Seen')
        
        imap.close()
        imap.logout()
        
        return JsonResponse({'success': True, 'count': len(uids)})
        
    except Exception as e:
        logger.error(f'Mark read error: {str(e)}')
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required(login_url='login')
@require_http_methods(['POST'])
def api_mark_unread(request):
    """API: Mark emails as unread."""
    if not is_admin(request.user):
        return JsonResponse({'success': False, 'error': '管理者のみアクセス可能です。'}, status=403)
    
    try:
        import json
        data = json.loads(request.body)
        uids = data.get('uids', [])
        
        if not uids:
            return JsonResponse({'success': False, 'error': 'UIDが指定されていません'}, status=400)
        
        email_settings = EmailSettings.objects.first()
        if not email_settings:
            return JsonResponse({'success': False, 'error': 'メール設定がありません。'}, status=400)
        
        folder = data.get('folder', 'INBOX')
        
        # IMAP接続して未読マーク
        if email_settings.imap_use_ssl:
            imap = imaplib.IMAP4_SSL(email_settings.imap_host, email_settings.imap_port, timeout=5)
        else:
            imap = imaplib.IMAP4(email_settings.imap_host, email_settings.imap_port, timeout=5)
        
        imap.login(email_settings.imap_username, email_settings.imap_password)
        imap.select(folder)
        
        for uid in uids:
            imap.uid('store', uid, '-FLAGS', '\\Seen')
        
        imap.close()
        imap.logout()
        
        return JsonResponse({'success': True, 'count': len(uids)})
        
    except Exception as e:
        logger.error(f'Mark unread error: {str(e)}')
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@api_login_required
@require_http_methods(['GET'])
def api_get_mailboxes(request):
    """API: Get list of available mailboxes from IMAP server."""
    if not is_admin(request.user):
        return JsonResponse({'success': False, 'error': '管理者のみアクセス可能です。'}, status=403)
    
    try:
        email_settings = EmailSettings.objects.first()
        if not email_settings or not email_settings.imap_host:
            return JsonResponse({
                'success': False,
                'error': 'メール設定がありません。'
            }, status=400)
        
        # IMAP接続してメールボックス一覧を取得
        import imaplib
        import base64
        
        # Modified UTF-7をエンコードするヘルパー関数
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
        
        # Modified UTF-7をデコードするヘルパー関数
        def decode_mailbox_name(name):
            """IMAPのModified UTF-7エンコーディングをデコード"""
            try:
                # '&' がない場合はそのまま返す
                if '&' not in name:
                    return name
                
                parts = []
                i = 0
                while i < len(name):
                    if name[i] == '&':
                        # '&-' は '&' を表す
                        if i + 1 < len(name) and name[i + 1] == '-':
                            parts.append('&')
                            i += 2
                        else:
                            # Modified UTF-7シーケンスを探す
                            end = name.find('-', i + 1)
                            if end == -1:
                                parts.append(name[i:])
                                break
                            
                            # Base64部分を抽出
                            encoded = name[i + 1:end]
                            if encoded:
                                try:
                                    # Modified UTF-7では , の代わりに / を使用
                                    # ただし、実際には + と / が逆になっている
                                    encoded = encoded.replace(',', '/')
                                    # パディングを追加
                                    padding = (4 - len(encoded) % 4) % 4
                                    encoded += '=' * padding
                                    # Base64デコード
                                    decoded_bytes = base64.b64decode(encoded)
                                    # UTF-16 Big Endianでデコード
                                    decoded_str = decoded_bytes.decode('utf-16-be')
                                    parts.append(decoded_str)
                                except Exception as e:
                                    logger.warning(f'Failed to decode segment {encoded}: {e}')
                                    parts.append(name[i:end + 1])
                            
                            i = end + 1
                    else:
                        parts.append(name[i])
                        i += 1
                
                result = ''.join(parts)
                logger.info(f'Decoded mailbox: {name} -> {result}')
                return result
            except Exception as e:
                logger.error(f'Error decoding mailbox name {name}: {e}')
                return name
        
        timeout = 5
        if email_settings.imap_use_ssl:
            imap_conn = imaplib.IMAP4_SSL(email_settings.imap_host, email_settings.imap_port, timeout=timeout)
        else:
            imap_conn = imaplib.IMAP4(email_settings.imap_host, email_settings.imap_port, timeout=timeout)
        
        imap_conn.login(email_settings.imap_username, email_settings.imap_password)
        
        # メールボックス一覧を取得
        status, mailbox_list = imap_conn.list()
        
        if status != 'OK':
            imap_conn.logout()
            return JsonResponse({
                'success': False,
                'error': 'メールボックス一覧の取得に失敗しました。'
            }, status=500)
        
        # メールボックス名を抽出
        mailboxes = []
        mailbox_counts = {}  # 各フォルダーの未読数を保存
        
        for mailbox_data in mailbox_list:
            try:
                # バイト列をデコード
                if isinstance(mailbox_data, bytes):
                    # まずASCIIとしてデコード（Modified UTF-7はASCIIベース）
                    mailbox_str = mailbox_data.decode('ascii', errors='ignore')
                else:
                    mailbox_str = str(mailbox_data)
                
                logger.info(f'Raw mailbox data: {mailbox_str}')
                
                # フォーマット: (attributes) "delimiter" "mailbox_name"
                # 例: (\HasNoChildren) "/" "INBOX"
                # または: (\HasChildren) "/" "[Gmail]"
                
                # クォート内のメールボックス名を抽出
                import re
                # 複数のクォートがある場合は最後のものを取得
                quoted_matches = re.findall(r'"([^"]*)"', mailbox_str)
                if quoted_matches:
                    mailbox_name = quoted_matches[-1]  # 最後のクォートがメールボックス名
                else:
                    # クォートがない場合は空白で分割
                    parts = mailbox_str.split()
                    mailbox_name = parts[-1] if parts else ''
                
                if mailbox_name and mailbox_name.strip():
                    # Modified UTF-7デコード
                    decoded_name = decode_mailbox_name(mailbox_name)
                    # [Gmail]親フォルダー自体は除外（選択不可）、サブフォルダーは表示
                    if decoded_name.strip() != '[Gmail]':
                        mailboxes.append(decoded_name.strip())
                        
                        # 未読メール数を取得（\HasNoChildren 属性があるフォルダーのみ）
                        if '\\HasNoChildren' in mailbox_str or 'INBOX' in decoded_name:
                            try:
                                # Modified UTF-7にエンコード
                                encoded_folder = encode_mailbox_name(decoded_name.strip())
                                status, data = imap_conn.select(f'"{encoded_folder}"' if ' ' in encoded_folder else encoded_folder, readonly=True)
                                if status == 'OK':
                                    # 未読メールを検索
                                    status, unseen = imap_conn.search(None, 'UNSEEN')
                                    if status == 'OK' and unseen and unseen[0]:
                                        count = len(unseen[0].split())
                                        mailbox_counts[decoded_name.strip()] = count
                                    else:
                                        mailbox_counts[decoded_name.strip()] = 0
                                else:
                                    mailbox_counts[decoded_name.strip()] = 0
                            except Exception as e:
                                logger.warning(f'Failed to get count for {decoded_name}: {e}')
                                mailbox_counts[decoded_name.strip()] = 0
                        else:
                            mailbox_counts[decoded_name.strip()] = 0
            except Exception as e:
                logger.warning(f'Failed to parse mailbox: {str(e)}')
                continue
        
        imap_conn.logout()
        
        # デバッグ用ログ
        logger.info(f'Mailbox counts: {mailbox_counts}')
        
        # フロントエンド用にオブジェクト形式で返す
        mailbox_objects = [
            {
                'name': name,
                'display_name': name,  # 日本語フォルダー名の処理が必要な場合はここで変換
                'unread_count': mailbox_counts.get(name, 0)
            }
            for name in mailboxes
        ]
        
        # IMAPサーバーから取得した順番のまま返す（サーバーの並び順を尊重）
        return JsonResponse({
            'success': True,
            'mailboxes': mailbox_objects,
            'counts': mailbox_counts,  # 未読数を追加（互換性のため残す）
            'count': len(mailboxes),
            'email': email_settings.imap_username  # メールアドレスを追加
        })
        
    except Exception as e:
        logger.error(f'Get mailboxes error: {str(e)}')
        return JsonResponse({
            'success': False,
            'error': f'メールボックス取得エラー: {str(e)}'
        }, status=500)

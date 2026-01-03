from django.contrib.auth.decorators import user_passes_test
from django.http import HttpResponseForbidden
from functools import wraps
from .models import AuditLog
import json


def get_client_ip(request):
    """Get client IP address from request."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def get_user_agent(request):
    """Get user agent from request."""
    return request.META.get('HTTP_USER_AGENT', '')


def log_audit(request, action, target_type='', target_id=None, details=None, user=None):
    """Log audit action."""
    if user is None:
        user = request.user if request.user.is_authenticated else None
    
    if details is None:
        details = {}
    
    AuditLog.objects.create(
        user=user,
        action=action,
        target_type=target_type,
        target_id=target_id,
        details=details,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
    )


def is_admin(user):
    """Check if user is admin."""
    return user.is_authenticated and user.role == 'ADMIN'


def is_viewer(user):
    """Check if user is viewer."""
    return user.is_authenticated and user.role == 'VIEWER'


def require_role(role):
    """Decorator to require specific role."""
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return HttpResponseForbidden('ログインが必要です。')
            
            if request.user.role != role:
                return HttpResponseForbidden('権限がありません。')
            
            return view_func(request, *args, **kwargs)
        
        return wrapper
    return decorator


def require_admin(view_func):
    """Decorator to require admin role."""
    return require_role('ADMIN')(view_func)


def require_viewer(view_func):
    """Decorator to require viewer role."""
    return require_role('VIEWER')(view_func)

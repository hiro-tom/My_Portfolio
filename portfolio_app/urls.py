from django.urls import path
from . import views

urlpatterns = [
    # Auth URLs
    path('login', views.login_view, name='login'),
    path('logout', views.logout_view, name='logout'),
    path('password', views.password_change_view, name='password_change'),
    path('request-access', views.request_access_view, name='request_access'),
    path('forgot-password', views.forgot_password_view, name='forgot_password'),
    
    # Portfolio view
    path('', views.portfolio_view, name='portfolio_view'),
    path('attachment/<int:attachment_id>/view', views.attachment_view, name='attachment_view'),
    path('attachment/<int:attachment_id>/download', views.attachment_download, name='attachment_download'),
    
    # Admin URLs
    path('admin/', views.admin_dashboard, name='admin_dashboard'),
    
    # Admin - Profile
    path('admin/profile/edit', views.admin_profile_edit, name='admin_profile_edit'),
    
    # Admin - Summary
    path('admin/summary/edit', views.admin_summary_edit, name='admin_summary_edit'),
    
    # Admin - Skills
    path('admin/skills', views.admin_skills_list, name='admin_skills_list'),
    path('admin/skills/new', views.admin_skill_edit, name='admin_skill_new'),
    path('admin/skills/<int:skill_id>/edit', views.admin_skill_edit, name='admin_skill_edit'),
    
    # Admin - Projects
    path('admin/projects', views.admin_projects_list, name='admin_projects_list'),
    path('admin/projects/new', views.admin_project_edit, name='admin_project_new'),
    path('admin/projects/<int:project_id>/edit', views.admin_project_edit, name='admin_project_edit'),
    
    # Admin - Management
    path('admin/management', views.admin_management_list, name='admin_management_list'),
    
    # Admin - Outputs
    path('admin/outputs', views.admin_outputs_list, name='admin_outputs_list'),
    
    # Admin - Certifications
    path('admin/certifications', views.admin_certifications_list, name='admin_certifications_list'),
    
    # Admin - Attachments
    path('admin/attachments', views.admin_attachments_list, name='admin_attachments_list'),
    path('admin/attachments/new', views.admin_attachment_edit, name='admin_attachment_new'),
    path('admin/attachments/<int:attachment_id>/edit', views.admin_attachment_edit, name='admin_attachment_edit'),
    
    # Admin - Access Requests
    path('admin/access-requests', views.admin_access_requests_list, name='admin_access_requests_list'),
    path('admin/access-requests/<int:request_id>', views.admin_access_request_detail, name='admin_access_request_detail'),
    path('admin/access-requests/<int:request_id>/approve', views.admin_access_request_approve, name='admin_access_request_approve'),
    path('admin/access-requests/<int:request_id>/reject', views.admin_access_request_reject, name='admin_access_request_reject'),
    
    # Admin - Users
    path('admin/users', views.admin_users_list, name='admin_users_list'),
    path('admin/users/<int:user_id>/edit', views.admin_user_edit, name='admin_user_edit'),
    path('admin/users/<int:user_id>/delete', views.admin_user_delete, name='admin_user_delete'),
    path('admin/users/<int:user_id>/reset-password', views.admin_user_reset_password, name='admin_user_reset_password'),
    
    # Admin - Account settings
    path('admin/settings', views.admin_account_settings, name='admin_account_settings'),
    path('admin/settings/password', views.admin_change_password, name='admin_change_password'),
    path('admin/settings/email', views.admin_email_settings, name='admin_email_settings'),
    
    # Admin - Outlook-style Mailbox
    path('admin/mailbox/', views.simple_mailbox, name='admin_gmail_mailbox'),
    path('admin/mailbox/debug/', views.mailbox_debug, name='admin_mailbox_debug'),
    
    # API endpoints for Outlook-style mailbox (specific paths before generic <uid>)
    path('admin/api/outlook-emails/send', views.api_simple_send_email, name='api_outlook_send_email'),
    path('admin/api/outlook-emails/mark-read', views.api_mark_read, name='api_mark_read'),
    path('admin/api/outlook-emails/mark-unread', views.api_mark_unread, name='api_mark_unread'),
    path('admin/api/outlook-emails/<str:uid>/flag', views.api_toggle_flag, name='api_toggle_flag'),
    path('admin/api/outlook-emails/<str:uid>', views.api_simple_get_email_body, name='api_outlook_get_email_body'),
    path('admin/api/outlook-emails', views.api_simple_get_emails, name='api_outlook_get_emails'),
    path('admin/api/mailboxes', views.api_get_mailboxes, name='api_get_mailboxes'),
    
    # Admin - Audit logs
    path('admin/audit', views.admin_audit_logs, name='admin_audit_logs'),
]

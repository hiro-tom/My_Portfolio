from django.contrib import admin
from django.utils.html import format_html
from .models import (
    User, Profile, Summary, SkillCategory, Skill, Tag, Project, Management,
    Output, Certification, Attachment, AccessRequest, AuditLog
)


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('username', 'email', 'role', 'is_enabled', 'expires_at', 'is_locked')
    list_filter = ('role', 'is_enabled', 'created_at')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('基本情報', {'fields': ('username', 'email', 'first_name', 'last_name')}),
        ('ロール設定', {'fields': ('role', 'is_enabled', 'expires_at')}),
        ('ロック設定', {'fields': ('failed_count', 'locked_until')}),
        ('タイムスタンプ', {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('name', 'current_position', 'years_experience', 'is_public')
    readonly_fields = ('updated_at',)


@admin.register(Summary)
class SummaryAdmin(admin.ModelAdmin):
    list_display = ('id', 'is_public', 'updated_at')
    readonly_fields = ('updated_at',)


@admin.register(SkillCategory)
class SkillCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'display_order')
    list_editable = ('display_order',)


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'level', 'years_experience', 'is_public', 'display_order')
    list_filter = ('category', 'is_public', 'level')
    list_editable = ('display_order',)


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('name',)


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'company', 'position', 'start_date', 'is_public', 'display_order')
    list_filter = ('is_public', 'start_date')
    list_editable = ('display_order',)
    filter_horizontal = ('tags',)


@admin.register(Management)
class ManagementAdmin(admin.ModelAdmin):
    list_display = ('title', 'num_managed', 'is_public', 'display_order')
    list_editable = ('display_order',)


@admin.register(Output)
class OutputAdmin(admin.ModelAdmin):
    list_display = ('title', 'output_type', 'is_public', 'display_order')
    list_filter = ('output_type', 'is_public')
    list_editable = ('display_order',)


@admin.register(Certification)
class CertificationAdmin(admin.ModelAdmin):
    list_display = ('name', 'issuer', 'issue_date', 'is_public', 'display_order')
    list_filter = ('is_public', 'issue_date')
    list_editable = ('display_order',)


@admin.register(Attachment)
class AttachmentAdmin(admin.ModelAdmin):
    list_display = ('title', 'is_public', 'allow_download', 'expires_on', 'display_order', 'is_expired_display')
    list_filter = ('is_public', 'allow_download', 'created_at')
    list_editable = ('display_order',)
    readonly_fields = ('created_at', 'updated_at')
    
    def is_expired_display(self, obj):
        if obj.is_expired():
            return format_html('<span style="color: red;">期限切れ</span>')
        return format_html('<span style="color: green;">有効</span>')
    is_expired_display.short_description = '状態'


@admin.register(AccessRequest)
class AccessRequestAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'status', 'requested_at', 'processed_at')
    list_filter = ('status', 'requested_at')
    search_fields = ('name', 'email')
    readonly_fields = ('requested_at', 'processed_at')
    
    fieldsets = (
        ('申請情報', {'fields': ('name', 'email', 'organization', 'purpose', 'requested_at')}),
        ('処理情報', {'fields': ('status', 'processed_at', 'approved_user', 'initial_password')}),
    )


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'target_type', 'ip_address', 'created_at')
    list_filter = ('action', 'created_at', 'user')
    search_fields = ('user__username', 'ip_address')
    readonly_fields = ('user', 'action', 'target_type', 'target_id', 'details', 'ip_address', 'user_agent', 'created_at')
    
    def has_add_permission(self, request):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False

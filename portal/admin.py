from django.contrib import admin

from .eligibility import publish_drive
from .models import Student, Resume, Recruiter, Drive, Eligibility, Application, Interview, AuditLog


@admin.register(Drive)
class DriveAdmin(admin.ModelAdmin):
    list_display = ('title', 'recruiter', 'min_cgpa', 'eligible_branches', 'max_backlogs', 'is_published')
    actions = ['publish_selected']

    @admin.action(description='Publish selected drives and run eligibility check')
    def publish_selected(self, request, queryset):
        for drive in queryset:
            if drive.is_published:
                self.message_user(request, f'{drive} is already published.')
                continue
            result = publish_drive(drive, request.user)
            self.message_user(
                request, f"{drive}: {result['eligible']} of {result['total']} students eligible.")


@admin.register(Eligibility)
class EligibilityAdmin(admin.ModelAdmin):
    list_display = ('student', 'drive', 'is_eligible', 'reasons')
    list_filter = ('is_eligible', 'drive')


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'actor', 'action', 'target', 'new_value')


for model in (Student, Resume, Recruiter, Application, Interview):
    admin.site.register(model)
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, F, Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .analytics import analytics_summary
from .eligibility import publish_drive
from .matching import get_idf, match_student_to_drive
from .models import Application, AuditLog, Drive, Student

# Which status an application may move to next. 'rejected' is allowed from any open stage.
STATUS_FLOW = {
    'applied': ['shortlisted', 'rejected'],
    'shortlisted': ['interviewed', 'rejected'],
    'interviewed': ['offered', 'rejected'],
    'offered': [],
    'rejected': [],
}


def officer_required(view):
    """Only placement officers (staff users) can open the page."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            return HttpResponseForbidden('This page is for the placement office only.')
        return view(request, *args, **kwargs)
    return login_required(wrapper)


@officer_required
def officer_dashboard(request):
    drives = (Drive.objects.select_related('recruiter')
              .annotate(
                  eligible_count=Count('eligibility', filter=Q(eligibility__is_eligible=True), distinct=True),
                  applicant_count=Count('applications', distinct=True),
                  shortlisted_count=Count('applications', filter=Q(applications__status='shortlisted'), distinct=True),
              ).order_by('-id'))
    stats = {
        'students': Student.objects.count(),
        'published': Drive.objects.filter(is_published=True).count(),
        'applications': Application.objects.count(),
        'offers': Application.objects.filter(status='offered').count(),
    }
    return render(request, 'portal/officer_dashboard.html', {'drives': drives, 'stats': stats})


@officer_required
@require_POST
def officer_publish(request, drive_id):
    drive = get_object_or_404(Drive, pk=drive_id)
    if drive.is_published:
        messages.info(request, 'This drive is already published.')
    else:
        result = publish_drive(drive, request.user)
        messages.success(
            request,
            f"{drive} published. {result['eligible']} of {result['total']} students are eligible.")
    return redirect('officer_dashboard')


@officer_required
def officer_drive(request, drive_id):
    drive = get_object_or_404(Drive.objects.select_related('recruiter'), pk=drive_id)
    labels = dict(Application.STATUS)
    idf = get_idf()
    rows = []
    applications = (drive.applications.select_related('student', 'resume')
                    .order_by(F('match_score').desc(nulls_last=True), 'applied_at'))
    for app in applications:
        rows.append({
            'app': app,
            'match': match_student_to_drive(app.student, drive, app.resume, idf),
            'options': [(s, labels[s]) for s in STATUS_FLOW[app.status]],
        })
    return render(request, 'portal/officer_drive.html', {'drive': drive, 'rows': rows})


@officer_required
@require_POST
def change_status(request, application_id):
    app = get_object_or_404(
        Application.objects.select_related('student', 'drive', 'drive__recruiter'), pk=application_id)
    old = app.status
    new = request.POST.get('status', '')
    reason = request.POST.get('reason', '').strip()

    if new not in STATUS_FLOW[old]:
        messages.error(request, f'Cannot move an application from "{old}" to "{new or "nothing"}".')
    elif new == 'rejected' and not reason:
        messages.error(request, 'Please write a reason when rejecting an application.')
    else:
        app.status = new
        app.save(update_fields=['status'])
        if new == 'rejected':
            app.interviews.clear()      # free the interview slot of a rejected candidate
        AuditLog.objects.create(
            actor=request.user,
            action='Status changed',
            target=f'{app.student.roll_no} - {app.drive}',
            old_value=old,
            new_value=new,
            reason=reason,
        )
        messages.success(request, f'{app.student.full_name}: {old} -> {new}.')
    return redirect('officer_drive', drive_id=app.drive_id)


@officer_required
def officer_audit(request):
    logs = AuditLog.objects.select_related('actor')[:100]
    return render(request, 'portal/officer_audit.html', {'logs': logs})



@officer_required
@require_POST
def toggle_blind(request, drive_id):
    drive = get_object_or_404(Drive, pk=drive_id)
    drive.blind_mode = not drive.blind_mode
    drive.save(update_fields=['blind_mode'])
    AuditLog.objects.create(
        actor=request.user,
        action='Blind mode changed',
        target=str(drive),
        old_value='off' if drive.blind_mode else 'on',
        new_value='on' if drive.blind_mode else 'off',
        reason='Names, roll numbers and resumes hidden from the recruiter until the interview stage',
    )
    messages.success(request, f'Blind shortlisting is now {"ON" if drive.blind_mode else "OFF"} for {drive}.')
    return redirect('officer_drive', drive_id=drive.id)


@officer_required
def officer_analytics(request):
    return render(request, 'portal/officer_analytics.html', analytics_summary())
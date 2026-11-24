from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .matching import get_idf, match_student_to_drive, score_application
from .models import Application, Drive, Eligibility
from .whatif import whatif_hints


def get_student(user):
    return getattr(user, 'student', None)


def get_recruiter(user):
    return getattr(user, 'recruiter', None)


def student_required(view):
    """Only logged-in students can open the page. Passes the Student object to the view."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        student = get_student(request.user)
        if student is None:
            return HttpResponseForbidden('This page is for students only.')
        return view(request, student, *args, **kwargs)
    return login_required(wrapper)


@login_required
def home(request):
    """Send each user to the right dashboard for their role."""
    user = request.user
    if user.is_staff:
        return redirect('officer_dashboard')
    if get_student(user):
        return redirect('student_dashboard')
    if get_recruiter(user):
        return redirect('recruiter_home')
    return HttpResponseForbidden('Your account has no role assigned. Contact the placement office.')


@student_required
def student_dashboard(request, student):
    drives = Drive.objects.filter(is_published=True).select_related('recruiter').order_by('-published_at')
    eligibility = {e.drive_id: e for e in Eligibility.objects.filter(student=student)}
    applications = {a.drive_id: a for a in Application.objects.filter(student=student)}
    today = timezone.localdate()
    idf = get_idf()
    latest_resume = student.resumes.first()

    rows = []
    eligible_count = 0
    for d in drives:
        e = eligibility.get(d.id)
        is_eligible = e.is_eligible if e else None
        if is_eligible:
            eligible_count += 1
        rows.append({
            'drive': d,
            'eligible': is_eligible,
            'reasons': e.reasons.splitlines() if e and e.reasons else [],
            'application': applications.get(d.id),
            'closed': bool(d.deadline and d.deadline < today),
            'match': match_student_to_drive(student, d, latest_resume, idf),
        })
    open_drives = [r['drive'] for r in rows if not r['closed']]
    return render(request, 'portal/student_dashboard.html', {
        'student': student,
        'hints': whatif_hints(student, open_drives),
        'rows': rows,
        'eligible_count': eligible_count,
        'total_drives': len(rows),
        'applied_count': len(applications),
    })


@student_required
@require_POST
def apply(request, student, drive_id):
    drive = get_object_or_404(Drive, pk=drive_id, is_published=True)
    result = Eligibility.objects.filter(student=student, drive=drive).first()

    if result is None or not result.is_eligible:
        messages.error(request, 'You are not eligible for this drive, so you cannot apply.')
    elif drive.deadline and drive.deadline < timezone.localdate():
        messages.error(request, 'The deadline for this drive has passed.')
    else:
        application, created = Application.objects.get_or_create(
            student=student, drive=drive,
            defaults={'resume': student.resumes.first()})
        if created:
            score_application(application)
            messages.success(request, f'Applied to {drive.recruiter.company_name} successfully.')
        else:
            messages.info(request, 'You have already applied to this drive.')
    return redirect('student_dashboard')


@student_required
def my_applications(request, student):
    applications = (Application.objects.filter(student=student)
                    .select_related('drive', 'drive__recruiter').prefetch_related('interviews')
                    .order_by('-applied_at'))
    return render(request, 'portal/my_applications.html', {
        'student': student,
        'applications': applications,
    })



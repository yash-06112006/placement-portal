from functools import wraps

from django.contrib.auth.decorators import login_required
from django.db.models import Count, F, Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, render

from .matching import get_idf, match_student_to_drive
from .models import Drive

# A recruiter only ever sees candidates the placement office has shortlisted (or moved further).
VISIBLE_STATUSES = ['shortlisted', 'interviewed', 'offered']


def recruiter_required(view):
    """Only recruiters can open the page. Passes the Recruiter object to the view."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        recruiter = getattr(request.user, 'recruiter', None)
        if recruiter is None:
            return HttpResponseForbidden('This page is for recruiters only.')
        return view(request, recruiter, *args, **kwargs)
    return login_required(wrapper)


@recruiter_required
def recruiter_home(request, recruiter):
    drives = (recruiter.drives.filter(is_published=True)
              .annotate(candidate_count=Count(
                  'applications', filter=Q(applications__status__in=VISIBLE_STATUSES), distinct=True))
              .order_by('-published_at'))
    return render(request, 'portal/recruiter_home.html', {'recruiter': recruiter, 'drives': drives})


def _identity(drive, application):
    """Blind mode: identity stays hidden until the candidate reaches the interview stage."""
    blind = drive.blind_mode and application.status == 'shortlisted'
    name = f'Candidate #{application.id}' if blind else application.student.full_name
    return blind, name


@recruiter_required
def recruiter_drive(request, recruiter, drive_id):
    # recruiter=recruiter means a recruiter can never open another company's drive
    drive = get_object_or_404(Drive, pk=drive_id, recruiter=recruiter, is_published=True)
    candidates = (drive.applications.filter(status__in=VISIBLE_STATUSES)
                  .select_related('student', 'resume')
                  .order_by(F('match_score').desc(nulls_last=True), 'applied_at'))
    idf = get_idf()
    rows = []
    for c in candidates:
        blind, name = _identity(drive, c)
        rows.append({
            'app': c,
            'match': match_student_to_drive(c.student, drive, c.resume, idf),
            'blind': blind,
            'name': name,
            'roll': '' if blind else c.student.roll_no,
            'resume_url': c.resume.file.url if (c.resume and not blind) else '',
        })

    slots = []
    for slot in drive.interviews.order_by('start_time').prefetch_related('candidates__student'):
        slots.append({
            'interview': slot,
            'names': [_identity(drive, a)[1] for a in slot.candidates.all()],
        })
    return render(request, 'portal/recruiter_drive.html', {
        'recruiter': recruiter, 'drive': drive, 'rows': rows, 'slots': slots})
"""Interview scheduling rules: slot clashes for rooms and for students."""
from django.utils import timezone

from .models import AuditLog, Interview


def fmt(dt):
    """Show a datetime in local time, e.g. '20 Nov 10:00'."""
    return timezone.localtime(dt).strftime('%d %b %H:%M')


def find_student_clash(student, start, end):
    """An interview of this student (any drive) that overlaps start-end, or None.

    Two time ranges overlap when each one starts before the other ends. A slot that
    ends exactly when another begins does NOT count as a clash.
    """
    return (Interview.objects
            .filter(candidates__student=student, start_time__lt=end, end_time__gt=start)
            .select_related('drive__recruiter').first())


def find_venue_clash(venue, start, end):
    """An existing slot in the same room that overlaps start-end, or None."""
    venue = (venue or '').strip()
    if not venue:
        return None
    return (Interview.objects
            .filter(venue__iexact=venue, start_time__lt=end, end_time__gt=start)
            .select_related('drive__recruiter').first())


def assign_candidate(interview, application, actor):
    """Put a shortlisted candidate into a slot. Returns (ok, message)."""
    student = application.student

    if application.drive_id != interview.drive_id:
        return False, 'This candidate applied to a different drive.'
    if application.status != 'shortlisted':
        return False, (f'Only shortlisted candidates can be scheduled '
                       f'({student.full_name} is "{application.status}").')

    existing = Interview.objects.filter(drive_id=interview.drive_id, candidates=application).first()
    if existing:
        return False, (f'{student.full_name} already has a slot for this drive '
                       f'({fmt(existing.start_time)}). Remove them from it first.')

    clash = find_student_clash(student, interview.start_time, interview.end_time)
    if clash:
        return False, (f'Clash: {student.full_name} already has an interview with '
                       f'{clash.drive.recruiter.company_name} from {fmt(clash.start_time)} '
                       f'to {fmt(clash.end_time)}.')

    interview.candidates.add(application)
    AuditLog.objects.create(
        actor=actor,
        action='Candidate assigned to slot',
        target=f'{student.roll_no} - {interview.drive}',
        new_value=f'{fmt(interview.start_time)} - {fmt(interview.end_time)}',
        reason=interview.venue,
    )
    return True, f'{student.full_name} assigned to the {fmt(interview.start_time)} slot.'
from django.db import transaction
from django.utils import timezone

from .models import Drive, Student, Eligibility, AuditLog


def check_eligibility(student, drive):
    """Return (is_eligible, reasons) for one student and one drive."""
    reasons = []

    if student.cgpa < drive.min_cgpa:
        reasons.append(f'CGPA {student.cgpa} is below the required {drive.min_cgpa}')

    branches = drive.branch_list()
    if branches and student.branch not in branches:
        reasons.append(f'Branch {student.branch} is not eligible (allowed: {", ".join(branches)})')

    if student.backlogs > drive.max_backlogs:
        reasons.append(f'{student.backlogs} backlog(s) found, maximum allowed is {drive.max_backlogs}')

    return (len(reasons) == 0, reasons)


@transaction.atomic
def run_eligibility(drive):
    """Check every student against the drive and save the results."""
    Eligibility.objects.filter(drive=drive).delete()
    rows = []
    eligible_count = 0
    for student in Student.objects.all():
        ok, reasons = check_eligibility(student, drive)
        eligible_count += ok
        rows.append(Eligibility(drive=drive, student=student,
                                is_eligible=ok, reasons='\n'.join(reasons)))
    Eligibility.objects.bulk_create(rows)
    return {'total': len(rows), 'eligible': eligible_count}


@transaction.atomic
def publish_drive(drive, user=None):
    """Publish a drive, run the eligibility check, and write an audit log entry."""
    drive.is_published = True
    drive.published_at = timezone.now()
    drive.save()
    result = run_eligibility(drive)
    AuditLog.objects.create(
        actor=user,
        action='Drive published',
        target=str(drive),
        new_value=f"{result['eligible']} of {result['total']} students eligible",
        reason=f'Criteria: CGPA >= {drive.min_cgpa}, branches {drive.eligible_branches}, '
               f'max backlogs {drive.max_backlogs}',
    )
    return result



@transaction.atomic
def recheck_student(student):
    """Re-run the eligibility check for one student against every published drive."""
    for drive in Drive.objects.filter(is_published=True):
        ok, reasons = check_eligibility(student, drive)
        Eligibility.objects.update_or_create(
            drive=drive, student=student,
            defaults={'is_eligible': ok, 'reasons': '\n'.join(reasons)})
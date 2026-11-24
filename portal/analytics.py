"""Numbers for the placement office analytics page."""
from django.db.models import Avg, Count, Max, Q

from .models import BRANCHES, Application, Student

SHORTLISTED_PLUS = ['shortlisted', 'interviewed', 'offered']


def _pct(part, whole):
    return round(part * 100 / whole) if whole else 0


def headline():
    total_students = Student.objects.count()
    placed = Student.objects.filter(applications__status='offered').distinct().count()
    offers = Application.objects.filter(status='offered')
    pay = offers.filter(drive__ctc_lpa__isnull=False).aggregate(avg=Avg('drive__ctc_lpa'), top=Max('drive__ctc_lpa'))
    return {
        'total_students': total_students,
        'placed': placed,
        'rate': round(placed * 100 / total_students, 1) if total_students else 0,
        'offers': offers.count(),
        'avg_package': round(float(pay['avg']), 1) if pay['avg'] is not None else None,
        'top_package': float(pay['top']) if pay['top'] is not None else None,
    }


def funnel():
    """How many applications reached each stage, based on their current status.

    Applications that were rejected are shown separately, because the current status
    does not say at which stage they were rejected.
    """
    counts = {row['status']: row['n'] for row in Application.objects.values('status').annotate(n=Count('id'))}
    get = lambda s: counts.get(s, 0)
    total = sum(counts.values())
    reached = [
        ('Applied', total),
        ('Shortlisted', sum(get(s) for s in SHORTLISTED_PLUS)),
        ('Interviewed', get('interviewed') + get('offered')),
        ('Offered', get('offered')),
    ]
    stages = []
    previous = None
    for label, count in reached:
        stages.append({
            'label': label,
            'count': count,
            'width': _pct(count, total),
            'of_previous': None if previous is None else _pct(count, previous),
        })
        previous = count
    return {'stages': stages, 'rejected': get('rejected'), 'total': total}


def by_branch():
    labels = dict(BRANCHES)
    rows = (Student.objects.values('branch')
            .annotate(
                students=Count('id', distinct=True),
                applied=Count('id', filter=Q(applications__isnull=False), distinct=True),
                placed=Count('id', filter=Q(applications__status='offered'), distinct=True))
            .order_by('branch'))
    return [{
        'branch': r['branch'],
        'name': labels.get(r['branch'], r['branch']),
        'students': r['students'],
        'applied': r['applied'],
        'placed': r['placed'],
        'rate': _pct(r['placed'], r['students']),
    } for r in rows]


def by_company():
    rows = (Application.objects.values('drive__recruiter__company_name')
            .annotate(
                applications=Count('id'),
                shortlisted=Count('id', filter=Q(status__in=SHORTLISTED_PLUS)),
                offers=Count('id', filter=Q(status='offered')))
            .order_by('-offers', '-applications', 'drive__recruiter__company_name'))
    return [{
        'company': r['drive__recruiter__company_name'],
        'applications': r['applications'],
        'shortlisted': r['shortlisted'],
        'offers': r['offers'],
        'rate': _pct(r['offers'], r['applications']),
    } for r in rows]


def analytics_summary():
    return {'head': headline(), 'funnel': funnel(), 'branches': by_branch(), 'companies': by_company()}
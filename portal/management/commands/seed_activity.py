import random

from django.core.management.base import BaseCommand
from django.db import transaction

from portal.eligibility import publish_drive
from portal.matching import get_idf, score_application
from portal.models import Application, Drive, Eligibility, Interview

STATUSES = ['applied', 'shortlisted', 'interviewed', 'offered', 'rejected']
WEIGHTS = [35, 25, 15, 12, 13]


class Command(BaseCommand):
    help = 'Publish all drives and create demo applications so the analytics page has data'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true',
                            help='Delete ALL existing applications and interview slots first')

    @transaction.atomic
    def handle(self, *args, **opts):
        if opts['reset']:
            Interview.objects.all().delete()
            Application.objects.all().delete()
        elif Application.objects.exists():
            self.stdout.write(self.style.WARNING(
                'Applications already exist. Run: python manage.py seed_activity --reset'))
            return

        random.seed(7)
        for drive in Drive.objects.filter(is_published=False):
            publish_drive(drive)

        idf = get_idf()
        offered_students = set()
        created = 0
        eligible = (Eligibility.objects.filter(is_eligible=True, drive__is_published=True)
                    .select_related('student', 'drive').order_by('id'))
        for e in eligible:
            if random.random() > 0.55:          # not every eligible student applies
                continue
            status = random.choices(STATUSES, WEIGHTS)[0]
            if status == 'offered':
                if e.student_id in offered_students:   # one offer per student in the demo
                    status = 'interviewed'
                else:
                    offered_students.add(e.student_id)
            app = Application.objects.create(student=e.student, drive=e.drive, status=status)
            score_application(app, idf)
            created += 1

        self.stdout.write(self.style.SUCCESS(
            f'Done: {created} applications created, {len(offered_students)} students with an offer.'))
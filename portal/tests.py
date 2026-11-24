from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase

from .eligibility import check_eligibility, run_eligibility
from .models import Student, Recruiter, Drive


def make_student(n, branch='CSE', cgpa='8.00', backlogs=0):
    user = User.objects.create(username=f'stu{n}')
    return Student.objects.create(user=user, roll_no=f'R{n}', full_name=f'Student {n}',
                                  branch=branch, cgpa=Decimal(cgpa), backlogs=backlogs)


def make_drive(min_cgpa='7.50', branches='CSE,IT', max_backlogs=0):
    user = User.objects.create(username='rec1')
    rec = Recruiter.objects.create(user=user, company_name='TestCo')
    return Drive.objects.create(recruiter=rec, title='SDE', min_cgpa=Decimal(min_cgpa),
                                eligible_branches=branches, max_backlogs=max_backlogs)


class EligibilityTests(TestCase):
    def test_eligible_student_passes(self):
        ok, reasons = check_eligibility(make_student(1), make_drive())
        self.assertTrue(ok)
        self.assertEqual(reasons, [])

    def test_low_cgpa_fails_with_reason(self):
        ok, reasons = check_eligibility(make_student(1, cgpa='7.10'), make_drive())
        self.assertFalse(ok)
        self.assertEqual(len(reasons), 1)
        self.assertIn('CGPA', reasons[0])

    def test_wrong_branch_fails(self):
        ok, reasons = check_eligibility(make_student(1, branch='ME'), make_drive())
        self.assertFalse(ok)
        self.assertIn('Branch', reasons[0])

    def test_too_many_backlogs_fails(self):
        ok, reasons = check_eligibility(make_student(1, backlogs=2), make_drive(max_backlogs=1))
        self.assertFalse(ok)
        self.assertIn('backlog', reasons[0])

    def test_exact_boundary_is_eligible(self):
        ok, _ = check_eligibility(make_student(1, cgpa='7.50', backlogs=1), make_drive(max_backlogs=1))
        self.assertTrue(ok)

    def test_multiple_reasons_reported(self):
        ok, reasons = check_eligibility(make_student(1, branch='ME', cgpa='6.00', backlogs=3), make_drive())
        self.assertFalse(ok)
        self.assertEqual(len(reasons), 3)

    def test_empty_branch_list_means_all_branches(self):
        ok, _ = check_eligibility(make_student(1, branch='CE'), make_drive(branches=''))
        self.assertTrue(ok)

    def test_run_eligibility_counts_students(self):
        make_student(1)
        make_student(2, cgpa='6.00')
        make_student(3, branch='ME')
        result = run_eligibility(make_drive())
        self.assertEqual(result, {'total': 3, 'eligible': 1})
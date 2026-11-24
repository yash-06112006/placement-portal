import random
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from portal.models import Student, Recruiter, Drive

MALE = ['Rahul', 'Amit', 'Rohan', 'Vikram', 'Karan', 'Saurabh', 'Nikhil', 'Harsh', 'Ankit', 'Sumit',
        'Deepak', 'Manish', 'Abhishek', 'Varun', 'Siddharth', 'Kunal', 'Tushar', 'Gaurav', 'Mohit', 'Arjun']
FEMALE = ['Priya', 'Neha', 'Anjali', 'Sneha', 'Pooja', 'Riya', 'Kavya', 'Isha', 'Shruti', 'Divya',
          'Aditi', 'Nisha', 'Meera', 'Tanvi', 'Simran', 'Ritu', 'Swati', 'Komal', 'Payal', 'Ananya']
LAST = ['Sharma', 'Verma', 'Singh', 'Kumar', 'Gupta', 'Mishra', 'Yadav', 'Jha', 'Das', 'Roy',
        'Patel', 'Agarwal', 'Prasad', 'Sinha', 'Pandey', 'Tiwari', 'Chauhan', 'Mehta', 'Reddy', 'Nair']

SKILL_POOL = {
    'CSE': ['python', 'java', 'sql', 'django', 'react', 'javascript', 'html', 'css', 'c++', 'dsa',
            'git', 'aws', 'docker', 'linux', 'machine learning', 'spring boot', 'excel', 'communication'],
    'ECE': ['embedded c', 'microcontrollers', 'verilog', 'vlsi', 'matlab', 'python', 'c++', 'linux',
            'iot', 'excel', 'communication'],
    'ME': ['autocad', 'solidworks', 'catia', 'ansys', 'python', 'matlab', 'excel', 'communication'],
    'CE': ['autocad', 'staad pro', 'surveying', 'revit', 'python', 'excel', 'communication',
           'project management'],
}
SKILL_POOL['IT'] = SKILL_POOL['CSE']
SKILL_POOL['EEE'] = SKILL_POOL['ECE']

BRANCH_WEIGHTS = [('CSE', 35), ('IT', 20), ('ECE', 20), ('EEE', 10), ('ME', 10), ('CE', 5)]

COMPANIES = [
    ('Zenith Technologies', 'Software Engineer', 'python, django, sql, git', 'CSE,IT', 7.5, 0, 12),
    ('Nimbus Cloud Systems', 'Cloud Engineer', 'aws, docker, python, linux', 'CSE,IT,ECE', 7.0, 1, 10),
    ('DataWave Analytics', 'Data Analyst', 'python, sql, machine learning, excel', 'CSE,IT,ECE,EEE', 7.0, 1, 9),
    ('PixelCraft Labs', 'Frontend Developer', 'javascript, react, html, css', 'CSE,IT', 6.5, 2, 8),
    ('Voltaris Electronics', 'Embedded Engineer', 'embedded c, microcontrollers, verilog, python', 'ECE,EEE', 7.0, 1, 7.5),
    ('Torque Motors', 'Design Engineer', 'autocad, solidworks, catia, ansys', 'ME', 6.5, 1, 6),
    ('BuildRight Infra', 'Site Engineer', 'autocad, staad pro, surveying, revit', 'CE', 6.5, 2, 5.5),
    ('FinEdge Solutions', 'Backend Developer', 'java, sql, spring boot, git', 'CSE,IT', 8.0, 0, 18),
    ('CoreLogic Systems', 'Systems Engineer', 'c++, dsa, python, linux', 'CSE,IT,ECE', 7.5, 0, 11),
    ('BrightPath Consulting', 'Business Technology Analyst', 'python, sql, excel, communication',
     'CSE,IT,ECE,EEE,ME,CE', 6.0, 3, 6.5),
]

# Fixed demo students: (name, gender, roll_no, branch, cgpa, backlogs, skills)
DEMO_STUDENTS = [
    ('Yash Sharma', 'M', 'BTech/25102/24', 'CSE', 7.10, 1, 'python, sql, git, html, css, dsa'),
    ('Aryan Jaitawat', 'M', 'BTech/25217/24', 'CSE', 8.40, 0, 'python, django, sql, git, react, javascript, docker'),
    ('Pranay Tiwari', 'M', 'BTech/25045/24', 'IT', 6.80, 2, 'java, sql, html, css, javascript'),
]


class Command(BaseCommand):
    help = 'Create demo students, recruiters and drives'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true', help='Delete old demo data first')

    @transaction.atomic
    def handle(self, *args, **opts):
        if opts['reset']:
            User.objects.filter(username__startswith='stu').delete()
            User.objects.filter(username__startswith='recruiter').delete()

        if Student.objects.exists():
            self.stdout.write(self.style.WARNING(
                'Demo data already exists. Run: python manage.py seed_demo --reset'))
            return

        random.seed(42)
        student_pw = make_password('student123')
        recruiter_pw = make_password('recruiter123')

        def make_student(n, name, gender, roll, branch, cgpa, backlogs, skills):
            user = User.objects.create(username=f'stu{n:03d}', password=student_pw,
                                       first_name=name.split()[0])
            Student.objects.create(user=user, roll_no=roll, full_name=name, gender=gender,
                                   branch=branch, cgpa=Decimal(str(cgpa)), backlogs=backlogs,
                                   skills=skills)

        n = 0
        for name, gender, roll, branch, cgpa, backlogs, skills in DEMO_STUDENTS:
            n += 1
            make_student(n, name, gender, roll, branch, cgpa, backlogs, skills)

        branches = [b for b, _ in BRANCH_WEIGHTS]
        weights = [w for _, w in BRANCH_WEIGHTS]
        while n < 100:
            n += 1
            gender = random.choice(['M', 'F'])
            first = random.choice(MALE if gender == 'M' else FEMALE)
            name = f'{first} {random.choice(LAST)}'
            branch = random.choices(branches, weights)[0]
            cgpa = round(min(9.8, max(5.0, random.gauss(7.4, 1.0))), 2)
            backlogs = random.choices([0, 1, 2, 3, 4], [70, 15, 8, 5, 2])[0]
            pool = SKILL_POOL[branch]
            skills = ', '.join(random.sample(pool, min(len(pool), random.randint(3, 7))))
            make_student(n, name, gender, f'BTech/{25300 + n}/24', branch, cgpa, backlogs, skills)

        deadline = timezone.localdate() + timedelta(days=14)
        for i, (company, title, skills, branch_codes, min_cgpa, max_backlogs, ctc) in enumerate(COMPANIES, 1):
            user = User.objects.create(username=f'recruiter{i}', password=recruiter_pw)
            rec = Recruiter.objects.create(
                user=user, company_name=company,
                contact_email=f'hr{i}@{company.split()[0].lower()}.example.com',
                description=f'{company} is hiring for campus placements.')
            Drive.objects.create(
                recruiter=rec, title=title,
                job_description=f'{company} is looking for a {title}. Required skills: {skills}.',
                required_skills=skills, ctc_lpa=Decimal(str(ctc)),
                min_cgpa=Decimal(str(min_cgpa)), eligible_branches=branch_codes,
                max_backlogs=max_backlogs, deadline=deadline, is_published=False)

        self.stdout.write(self.style.SUCCESS(
            f'Done: {Student.objects.count()} students, {Recruiter.objects.count()} recruiters, '
            f'{Drive.objects.count()} drives.'))
        self.stdout.write('Student logins:   stu001 ... stu100  (password: student123)')
        self.stdout.write('Recruiter logins: recruiter1 ... recruiter10  (password: recruiter123)')
        self.stdout.write('stu001 = Yash (CGPA 7.10, 1 backlog), stu002 = Aryan, stu003 = Pranay')
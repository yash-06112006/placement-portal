from decimal import Decimal
from django.conf import settings
from django.db import models

BRANCHES = [
    ('CSE', 'Computer Science & Engineering'),
    ('IT', 'Information Technology'),
    ('ECE', 'Electronics & Communication'),
    ('EEE', 'Electrical & Electronics'),
    ('ME', 'Mechanical'),
    ('CE', 'Civil'),
]


class Student(models.Model):
    GENDERS = [('M', 'Male'), ('F', 'Female'), ('O', 'Other')]
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='student')
    roll_no = models.CharField(max_length=30, unique=True)
    full_name = models.CharField(max_length=100)
    gender = models.CharField(max_length=1, choices=GENDERS, blank=True)
    branch = models.CharField(max_length=10, choices=BRANCHES)
    cgpa = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('0.00'))
    backlogs = models.PositiveIntegerField(default=0)
    skills = models.TextField(blank=True, help_text='Comma-separated, e.g. python, sql, django')

    def skill_list(self):
        return [s.strip().lower() for s in self.skills.split(',') if s.strip()]

    def __str__(self):
        return f'{self.full_name} ({self.roll_no})'


class Resume(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='resumes')
    file = models.FileField(upload_to='resumes/')
    version = models.PositiveIntegerField(default=1)
    text_content = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-version']
        unique_together = ('student', 'version')

    def __str__(self):
        return f'{self.student.roll_no} - v{self.version}'


class Recruiter(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='recruiter')
    company_name = models.CharField(max_length=150)
    contact_email = models.EmailField(blank=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.company_name


class Drive(models.Model):
    recruiter = models.ForeignKey(Recruiter, on_delete=models.CASCADE, related_name='drives')
    title = models.CharField(max_length=150)
    job_description = models.TextField(blank=True)
    required_skills = models.TextField(blank=True, help_text='Comma-separated')
    ctc_lpa = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    min_cgpa = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('0.00'))
    eligible_branches = models.CharField(max_length=100, help_text='Comma-separated codes, e.g. CSE,IT')
    max_backlogs = models.PositiveIntegerField(default=0)
    deadline = models.DateField(null=True, blank=True)
    is_published = models.BooleanField(default=False)
    blind_mode = models.BooleanField(
        default=False,
        help_text='Hide candidate names, roll numbers and resumes from the recruiter until the interview stage')
    published_at = models.DateTimeField(null=True, blank=True)

    def branch_list(self):
        return [b.strip().upper() for b in self.eligible_branches.split(',') if b.strip()]

    def skill_list(self):
        return [s.strip().lower() for s in self.required_skills.split(',') if s.strip()]

    def __str__(self):
        return f'{self.recruiter.company_name} - {self.title}'


class Eligibility(models.Model):
    """Result of the eligibility check for one student and one drive."""
    drive = models.ForeignKey(Drive, on_delete=models.CASCADE, related_name='eligibility')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='eligibility')
    is_eligible = models.BooleanField(default=False)
    reasons = models.TextField(blank=True, help_text='Why not eligible, one reason per line')

    class Meta:
        unique_together = ('drive', 'student')

    def __str__(self):
        return f'{self.student.roll_no} / {self.drive_id}: {self.is_eligible}'


class Application(models.Model):
    STATUS = [
        ('applied', 'Applied'),
        ('shortlisted', 'Shortlisted'),
        ('interviewed', 'Interviewed'),
        ('offered', 'Offered'),
        ('rejected', 'Rejected'),
    ]
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='applications')
    drive = models.ForeignKey(Drive, on_delete=models.CASCADE, related_name='applications')
    resume = models.ForeignKey(Resume, on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=15, choices=STATUS, default='applied')
    match_score = models.FloatField(null=True, blank=True)
    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'drive')

    def __str__(self):
        return f'{self.student.roll_no} -> {self.drive} [{self.status}]'


class Interview(models.Model):
    drive = models.ForeignKey(Drive, on_delete=models.CASCADE, related_name='interviews')
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    venue = models.CharField(max_length=150, blank=True)
    candidates = models.ManyToManyField(Application, blank=True, related_name='interviews')

    def __str__(self):
        return f'{self.drive} @ {self.start_time:%d %b %H:%M}'


class AuditLog(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=100)
    target = models.CharField(max_length=200)
    old_value = models.CharField(max_length=200, blank=True)
    new_value = models.CharField(max_length=200, blank=True)
    reason = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f'{self.timestamp:%d %b %H:%M} {self.action} {self.target}'

    

# Whenever a student is created or changed (profile page, admin panel, anywhere):
# re-check eligibility for published drives and refresh the match scores of their applications.
# The imports are inside the function to avoid a circular import.
from django.db.models.signals import post_save  # noqa: E402
from django.dispatch import receiver  # noqa: E402


@receiver(post_save, sender=Student)
def update_on_student_save(sender, instance, **kwargs):
    from .eligibility import recheck_student
    from .matching import refresh_match_scores
    recheck_student(instance)
    refresh_match_scores(instance)
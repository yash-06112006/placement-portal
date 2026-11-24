from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .forms import ProfileForm, ResumeForm
from .models import AuditLog, Resume
from .resume_utils import extract_pdf_text
from .views import student_required


@student_required
def student_profile(request, student):
    old_academics = (student.cgpa, student.backlogs)
    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=student)
        if form.is_valid():
            student = form.save()
            if (student.cgpa, student.backlogs) != old_academics:
                AuditLog.objects.create(
                    actor=request.user,
                    action='Academic data updated',
                    target=f'{student.roll_no} - {student.full_name}',
                    old_value=f'CGPA {old_academics[0]}, backlogs {old_academics[1]}',
                    new_value=f'CGPA {student.cgpa}, backlogs {student.backlogs}',
                    reason='Updated by the student',
                )
                messages.success(request, 'Profile saved. Your eligibility for published drives was re-checked.')
            else:
                messages.success(request, 'Profile saved.')
            return redirect('student_profile')
    else:
        form = ProfileForm(instance=student)
    return render(request, 'portal/student_profile.html', {
        'student': student,
        'form': form,
        'resume_form': ResumeForm(),
        'resumes': student.resumes.all(),
    })


@student_required
@require_POST
def resume_upload(request, student):
    form = ResumeForm(request.POST, request.FILES)
    if form.is_valid():
        f = form.cleaned_data['file']
        latest = student.resumes.first()          # newest first, see Resume.Meta.ordering
        version = latest.version + 1 if latest else 1
        Resume.objects.create(student=student, file=f, version=version,
                              text_content=extract_pdf_text(f))
        messages.success(request, f'Resume uploaded as version {version}.')
    else:
        for error in form.errors.get('file', ['Please choose a PDF file.']):
            messages.error(request, error)
    return redirect('student_profile')
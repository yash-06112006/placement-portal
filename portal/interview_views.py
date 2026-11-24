from django import forms
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Application, AuditLog, Drive, Interview
from .officer_views import officer_required
from .scheduling import assign_candidate, find_venue_clash, fmt


class InterviewForm(forms.ModelForm):
    class Meta:
        model = Interview
        fields = ['start_time', 'end_time', 'venue']
        widgets = {
            'start_time': forms.DateTimeInput(
                attrs={'type': 'datetime-local', 'class': 'form-control'}, format='%Y-%m-%dT%H:%M'),
            'end_time': forms.DateTimeInput(
                attrs={'type': 'datetime-local', 'class': 'form-control'}, format='%Y-%m-%dT%H:%M'),
            'venue': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'e.g. Room 204, TPC Block'}),
        }

    def clean(self):
        data = super().clean()
        start, end = data.get('start_time'), data.get('end_time')
        if start and end and end <= start:
            self.add_error('end_time', 'The end time must be after the start time.')
        return data


def _page(request, drive, form):
    slots = list(drive.interviews.order_by('start_time').prefetch_related('candidates__student'))
    scheduled = {a.id for slot in slots for a in slot.candidates.all()}
    unscheduled = [a for a in drive.applications.filter(status='shortlisted').select_related('student')
                   if a.id not in scheduled]
    return render(request, 'portal/officer_interviews.html', {
        'drive': drive, 'form': form, 'slots': slots, 'unscheduled': unscheduled})


@officer_required
def officer_interviews(request, drive_id):
    drive = get_object_or_404(Drive.objects.select_related('recruiter'), pk=drive_id, is_published=True)
    return _page(request, drive, InterviewForm())


@officer_required
@require_POST
def interview_create(request, drive_id):
    drive = get_object_or_404(Drive.objects.select_related('recruiter'), pk=drive_id, is_published=True)
    form = InterviewForm(request.POST)
    if form.is_valid():
        slot = form.save(commit=False)
        clash = find_venue_clash(slot.venue, slot.start_time, slot.end_time)
        if clash:
            form.add_error('venue', (f'{clash.venue} is already booked by {clash.drive.recruiter.company_name} '
                                     f'from {fmt(clash.start_time)} to {fmt(clash.end_time)}.'))
        else:
            slot.drive = drive
            slot.save()
            AuditLog.objects.create(
                actor=request.user, action='Interview slot created', target=str(drive),
                new_value=f'{fmt(slot.start_time)} - {fmt(slot.end_time)}', reason=slot.venue)
            messages.success(request, f'Slot created for {fmt(slot.start_time)}.')
            return redirect('officer_interviews', drive_id=drive.id)
    return _page(request, drive, form)


@officer_required
@require_POST
def interview_assign(request, interview_id):
    slot = get_object_or_404(Interview.objects.select_related('drive__recruiter'), pk=interview_id)
    try:
        app_id = int(request.POST.get('application_id', ''))
    except ValueError:
        app_id = None
    app = Application.objects.filter(pk=app_id).select_related('student').first() if app_id else None
    if app is None:
        messages.error(request, 'Please choose a candidate.')
    else:
        ok, message = assign_candidate(slot, app, request.user)
        (messages.success if ok else messages.error)(request, message)
    return redirect('officer_interviews', drive_id=slot.drive_id)


@officer_required
@require_POST
def interview_unassign(request, interview_id):
    slot = get_object_or_404(Interview.objects.select_related('drive__recruiter'), pk=interview_id)
    app = slot.candidates.filter(pk=request.POST.get('application_id') or 0).select_related('student').first()
    if app:
        slot.candidates.remove(app)
        AuditLog.objects.create(
            actor=request.user, action='Candidate removed from slot',
            target=f'{app.student.roll_no} - {slot.drive}', old_value=f'{fmt(slot.start_time)} - {fmt(slot.end_time)}')
        messages.success(request, f'{app.student.full_name} removed from the slot.')
    return redirect('officer_interviews', drive_id=slot.drive_id)


@officer_required
@require_POST
def interview_delete(request, interview_id):
    slot = get_object_or_404(Interview.objects.select_related('drive__recruiter'), pk=interview_id)
    drive_id = slot.drive_id
    AuditLog.objects.create(
        actor=request.user, action='Interview slot deleted', target=str(slot.drive),
        old_value=f'{fmt(slot.start_time)} - {fmt(slot.end_time)}', reason=slot.venue)
    slot.delete()
    messages.success(request, 'Slot deleted.')
    return redirect('officer_interviews', drive_id=drive_id)
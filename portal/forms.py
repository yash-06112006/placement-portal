from django import forms

from .models import Student

MAX_RESUME_MB = 2


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ['full_name', 'gender', 'cgpa', 'backlogs', 'skills']
        widgets = {'skills': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = 'form-select' if isinstance(field.widget, forms.Select) else 'form-control'
            field.widget.attrs['class'] = css

    def clean_cgpa(self):
        cgpa = self.cleaned_data['cgpa']
        if cgpa < 0 or cgpa > 10:
            raise forms.ValidationError('CGPA must be between 0 and 10.')
        return cgpa

    def clean_skills(self):
        """Store skills as clean lowercase, comma-separated, without duplicates."""
        seen = []
        for skill in self.cleaned_data['skills'].split(','):
            skill = skill.strip().lower()
            if skill and skill not in seen:
                seen.append(skill)
        return ', '.join(seen)


class ResumeForm(forms.Form):
    file = forms.FileField()

    def clean_file(self):
        f = self.cleaned_data['file']
        if not f.name.lower().endswith('.pdf'):
            raise forms.ValidationError('Only PDF files are allowed.')
        if f.size > MAX_RESUME_MB * 1024 * 1024:
            raise forms.ValidationError(f'The file is too large. Maximum size is {MAX_RESUME_MB} MB.')
        head = f.read(5)
        f.seek(0)
        if head != b'%PDF-':
            raise forms.ValidationError('This file is not a valid PDF.')
        return f
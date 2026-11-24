from django.contrib.auth import views as auth_views
from django.urls import path

from . import interview_views, officer_views, profile_views, recruiter_views, views

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', auth_views.LoginView.as_view(template_name='portal/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    # Student
    path('student/', views.student_dashboard, name='student_dashboard'),
    path('student/applications/', views.my_applications, name='my_applications'),
    path('student/apply/<int:drive_id>/', views.apply, name='apply'),
    path('student/profile/', profile_views.student_profile, name='student_profile'),
    path('student/resume/upload/', profile_views.resume_upload, name='resume_upload'),

    # Placement officer
    path('officer/', officer_views.officer_dashboard, name='officer_dashboard'),
    path('officer/drive/<int:drive_id>/', officer_views.officer_drive, name='officer_drive'),
    path('officer/drive/<int:drive_id>/publish/', officer_views.officer_publish, name='officer_publish'),
    path('officer/drive/<int:drive_id>/blind/', officer_views.toggle_blind, name='toggle_blind'),
    path('officer/drive/<int:drive_id>/interviews/', interview_views.officer_interviews, name='officer_interviews'),
    path('officer/drive/<int:drive_id>/interviews/create/', interview_views.interview_create, name='interview_create'),
    path('officer/interview/<int:interview_id>/assign/', interview_views.interview_assign, name='interview_assign'),
    path('officer/interview/<int:interview_id>/unassign/', interview_views.interview_unassign, name='interview_unassign'),
    path('officer/interview/<int:interview_id>/delete/', interview_views.interview_delete, name='interview_delete'),
    path('officer/application/<int:application_id>/status/', officer_views.change_status, name='change_status'),
    path('officer/analytics/', officer_views.officer_analytics, name='officer_analytics'),
    path('officer/audit/', officer_views.officer_audit, name='officer_audit'),

    # Recruiter
    path('recruiter/', recruiter_views.recruiter_home, name='recruiter_home'),
    path('recruiter/drive/<int:drive_id>/', recruiter_views.recruiter_drive, name='recruiter_drive'),
]
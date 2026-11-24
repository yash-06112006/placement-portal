# Cloud-Based Placement and Career Management Portal with Analytics

CS24300 Project-I, B.Tech CSE (Section B), BIT Mesra.
Team: Yash Sharma, Aryan Jaitawat, Pranay Tiwari. Faculty mentor: Aruna Malik.

A web portal where students, the placement office and recruiters manage the placement cycle.

## Features

- Student profile and versioned PDF resumes
- Drive publishing with automatic eligibility check (CGPA, branch, backlogs)
- Explainable eligibility: shows why a student is not eligible, plus "what if" hints
- Resume-to-job-description match score and skill gap
- Application funnel: applied, shortlisted, interviewed, offered, rejected
- Role-based access: student, recruiter, placement officer
- Blind shortlisting mode for recruiters
- Interview slots with clash detection (student and room)
- Audit log of important changes
- Placement analytics page (funnel, branch-wise, company-wise)

## Tech stack

Python, Django 5.2, MySQL 8.0, Bootstrap 5, pypdf

## Setup (Windows)

1. Install Python 3.12 or newer (tick "Add python.exe to PATH"), Git and MySQL 8.0.
2. In MySQL Workbench run: `CREATE DATABASE placement_portal CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;`
3. In Command Prompt, run these one at a time:
   - `git clone <repository-url>`
   - `cd placement-portal`
   - `python -m venv venv`
   - `venv\Scripts\activate.bat`
   - `pip install -r requirements.txt`
   - `copy .env.example .env`
4. Open the `.env` file and put your own MySQL root password in `DB_PASSWORD`.
5. Create the tables and demo data, one at a time:
   - `python manage.py migrate`
   - `python manage.py createsuperuser`
   - `python manage.py seed_demo`
   - `python manage.py seed_activity`
   - `python manage.py runserver`
6. Open http://127.0.0.1:8000/login/

## Demo accounts

- Placement officer: the superuser you created
- Students: `stu001` to `stu100`, password `student123`
- Recruiters: `recruiter1` to `recruiter10`, password `recruiter123`

These are demo accounts for local use only.

## Run the tests

`python manage.py test portal`
"""Resume-to-job-description matching.

Score (0-100) = 70% skill coverage + 30% keyword relevance.

* Skill coverage  : how many of the drive's required skills the student has
                    (in the profile skills list OR found as a phrase in the resume text).
* Keyword relevance: a TF-IDF weighted check of how much of the job description's
                    vocabulary appears in the student's resume. Rare words in the JD count
                    more than common ones.
"""
import math
import re
from collections import Counter

from .models import Drive

SKILL_WEIGHT = 0.7
TEXT_WEIGHT = 0.3

STOPWORDS = {
    'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'for', 'from', 'has', 'have', 'in', 'is', 'it',
    'its', 'of', 'on', 'or', 'our', 'that', 'the', 'to', 'we', 'will', 'with', 'you', 'your',
    'looking', 'required', 'skills', 'experience', 'work', 'working', 'role', 'good', 'strong',
}
TOKEN_RE = re.compile(r'[a-z0-9+#.]+')


def tokenize(text):
    """Lowercase words, keeping things like c++, c# and node.js; drops stop words."""
    tokens = []
    for token in TOKEN_RE.findall((text or '').lower()):
        token = token.strip('.')
        if len(token) > 1 and token not in STOPWORDS:
            tokens.append(token)
    return tokens


def has_phrase(text, phrase):
    """True if the whole skill (e.g. 'machine learning', 'c++') appears in the text."""
    pattern = r'(?<![a-z0-9+#])' + re.escape(phrase.strip().lower()) + r'(?![a-z0-9+#])'
    return re.search(pattern, (text or '').lower()) is not None


def get_idf():
    """Build an IDF function from all job descriptions: rare words get a higher weight."""
    docs = [set(tokenize(f'{jd} {skills}'))
            for jd, skills in Drive.objects.values_list('job_description', 'required_skills')]
    n = len(docs)
    df = Counter()
    for doc in docs:
        df.update(doc)
    return lambda term: math.log((1 + n) / (1 + df.get(term, 0))) + 1


def keyword_relevance(jd_text, resume_text, idf):
    """Share (0-1) of the JD's TF-IDF weight whose words also appear in the resume."""
    jd_counts = Counter(tokenize(jd_text))
    if not jd_counts:
        return 0.0
    resume_terms = set(tokenize(resume_text))
    total = sum(count * idf(term) for term, count in jd_counts.items())
    found = sum(count * idf(term) for term, count in jd_counts.items() if term in resume_terms)
    return found / total if total else 0.0


def match_student_to_drive(student, drive, resume=None, idf=None):
    """Compare one student (and the given resume, or None) with one drive."""
    idf = idf or get_idf()
    resume_text = resume.text_content if resume else ''
    student_doc = f'{resume_text}\n{student.skills}'

    required = drive.skill_list()
    own_skills = set(student.skill_list())
    matched = [s for s in required if s in own_skills or has_phrase(student_doc, s)]
    missing = [s for s in required if s not in matched]
    coverage = len(matched) / len(required) if required else None

    relevance = keyword_relevance(f'{drive.job_description} {drive.required_skills}', student_doc, idf)
    if coverage is None:
        score = relevance
    else:
        score = SKILL_WEIGHT * coverage + TEXT_WEIGHT * relevance

    return {
        'score': round(score * 100, 1),
        'coverage': None if coverage is None else round(coverage * 100),
        'relevance': round(relevance * 100),
        'matched': matched,
        'missing': missing,
        'used_resume': bool(resume_text),
    }


def score_application(application, idf=None):
    """Calculate and store the match score for one application."""
    result = match_student_to_drive(application.student, application.drive, application.resume, idf)
    application.match_score = result['score']
    application.save(update_fields=['match_score'])
    return result


def refresh_match_scores(student):
    """Recalculate the stored scores of all of a student's applications."""
    idf = get_idf()
    for app in student.applications.select_related('drive', 'resume'):
        score_application(app, idf)
"""What-if hints: what could a student change to become eligible for more drives?"""
from copy import copy

from .eligibility import check_eligibility


def _eligible_ids(student, drives):
    return {d.id for d in drives if check_eligibility(student, d)[0]}


def _plural(n, word):
    return f'{n} {word}' + ('' if n == 1 else 's')


def _names(ids, by_id):
    return [by_id[i].recruiter.company_name for i in sorted(ids)]


def whatif_hints(student, drives):
    """Return a list of {'text': ..., 'drives': [...]} hints.

    Each hint is calculated by pretending the student's backlogs or CGPA were different and
    re-running the same eligibility check. Branch cannot be changed, so it is never hinted.
    """
    drives = list(drives)
    by_id = {d.id: d for d in drives}
    base = _eligible_ids(student, drives)
    sim = copy(student)
    hints = []
    unlocked_by_single = set()

    # 1. Clearing backlogs (one at a time)
    seen = set(base)
    for k in range(1, student.backlogs + 1):
        sim.backlogs = student.backlogs - k
        new = _eligible_ids(sim, drives) - seen
        if new:
            hints.append({
                'text': f'Clear {_plural(k, "backlog")} to unlock {_plural(len(new), "more drive")}',
                'drives': _names(new, by_id)})
            seen |= new
            unlocked_by_single |= new
    sim.backlogs = student.backlogs

    # 2. Raising CGPA (to each drive's minimum, lowest first)
    thresholds = sorted({d.min_cgpa for d in drives if student.cgpa < d.min_cgpa <= 10})
    seen = set(base)
    for target in thresholds:
        sim.cgpa = target
        new = _eligible_ids(sim, drives) - seen
        if new:
            hints.append({
                'text': f'Raise your CGPA to {target:.2f} to unlock {_plural(len(new), "more drive")}',
                'drives': _names(new, by_id)})
            seen |= new
            unlocked_by_single |= new

    # 3. Doing both, only for drives that no single change can unlock
    if student.backlogs > 0 and thresholds:
        sim.backlogs = 0
        sim.cgpa = max(student.cgpa, thresholds[-1])
        new = _eligible_ids(sim, drives) - base - unlocked_by_single
        if new:
            hints.append({
                'text': (f'Doing both (clearing all {_plural(student.backlogs, "backlog")} and reaching '
                         f'CGPA {sim.cgpa:.2f}) would unlock {_plural(len(new), "more drive")}'),
                'drives': _names(new, by_id)})
    return hints
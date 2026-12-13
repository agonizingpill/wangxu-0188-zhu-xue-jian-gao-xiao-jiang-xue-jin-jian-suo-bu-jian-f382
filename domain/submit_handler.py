"""申报封装。业务写入与关联状态变更共享一个事务。"""

from domain.submissions import SubmissionsRecord as Model
from runtime.validation import require, shape, check

TABLE = 'submissions'
COMMAND = 'submit'
TITLE = '申报封装'
INPUTS = {
    'application': 'str',
    'lookup': 'str',
    'grant_id': 'str',
    'day': 'int',
}
OUTPUTS = ['student', 'files', 'amount']


def apply(_u, body):
    shape(body, INPUTS)
    application = check('application', body['application'], str)
    lookup = check('lookup', body['lookup'], str)
    grant_id = check('grant_id', body['grant_id'], str)
    day = check('day', body['day'], int)
    one = _u.one
    rows = _u.rows
    old = _u.one(TABLE, application)
    q = one('matches', lookup)
    require(q and grant_id in q['picks'], 'not_recommended')
    student = q['student']
    g = one('grants', grant_id)
    require(g['rev'] == q['versions'][grant_id] and one('students', student)['rev'] == q['student_rev'], 'refresh_eligibility')
    require(q['day'] <= day <= g['closes'], 'window_closed')
    files = {e['file_id']: e['rev'] for e in rows('evidence') if e['student'] == student and e['student_rev'] == q['student_rev'] and e['accepted'] and (e['document'] in g['documents'])}
    require(len(files) == len(g['documents']), 'missing_evidence')
    require(not old and (not any((a['student'] == student and a['grant_id'] == grant_id for a in rows('submissions')))), 'duplicate_application')
    amount = g['yuan']
    return _u.save(TABLE, {
        'application': application,
        'lookup': lookup,
        'grant_id': grant_id,
        'day': day,
        'student': student,
        'files': files,
        'amount': amount,
    })

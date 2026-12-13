"""资助缺件检索。业务写入与关联状态变更共享一个事务。"""
import collections
from domain.matches import MatchesRecord as Model
from runtime.validation import require, shape, check

TABLE = 'matches'
COMMAND = 'find'
TITLE = '资助缺件检索'
INPUTS = {
    'lookup': 'str',
    'student': 'str',
    'day': 'int',
}
OUTPUTS = ['picks', 'pending', 'versions', 'student_rev']


def apply(_u, body):
    shape(body, INPUTS)
    lookup = check('lookup', body['lookup'], str)
    student = check('student', body['student'], str)
    day = check('day', body['day'], int)
    one = _u.one
    rows = _u.rows
    old = _u.one(TABLE, lookup)
    s = one('students', student)
    require(s and s['enrolled'] and (day >= 0), 'ineligible')
    require(not old, 'lookup_frozen')
    student_rev = s['rev']
    index = collections.defaultdict(set)
    for g in rows('grants'):
        for token in g['buckets']:
            index[token].add(g['grant_id'])
    ids = (index['major/' + s['major']] | index['major/*']) & index['grade/' + s['grade']]
    accepted = {e['document'] for e in rows('evidence') if e['student'] == student and e['accepted'] and (e['student_rev'] == student_rev)}
    pending, versions, ranking = ({}, {}, [])
    for gid in ids:
        g = one('grants', gid)
        if day <= g['closes'] and s['score'] >= g['min_score']:
            pending[gid] = sorted(set(g['documents']) - accepted)
            versions[gid] = g['rev']
            ranking.append((len(pending[gid]), -g['yuan'], gid))
    picks = [x[2] for x in sorted(ranking)]
    return _u.save(TABLE, {
        'lookup': lookup,
        'student': student,
        'day': day,
        'picks': picks,
        'pending': pending,
        'versions': versions,
        'student_rev': student_rev,
    })

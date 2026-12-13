from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_announce_outcome(self):
        self.before(0)
        result = run(self.path, 'announce', {'grant_id': 'G', 'majors': ['*'], 'grades': ['2', '3'], 'min_score': 80, 'documents': ['成绩单'], 'closes': 60, 'yuan': 4000})
        for column, expected in {'yuan': 4000}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'grants', 'G'))

    def test_grants_filter(self):
        self.before(1)
        items = query(self.path, 'grants', criteria={'grant_id': 'G'})
        self.assertEqual(1, items['total'])
        self.assertEqual('G', items['items'][0]['grant_id'])

    def test_announce_idempotent_retry(self):
        self.before(0)
        body = {'grant_id': 'G', 'majors': ['*'], 'grades': ['2', '3'], 'min_score': 80, 'documents': ['成绩单'], 'closes': 60, 'yuan': 4000}
        result = run(self.path, 'announce', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'announce', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_announce_stale_write(self):
        self.before(1)
        self.denied('announce', {'grant_id': 'G', 'majors': ['*'], 'grades': ['2', '3'], 'min_score': 80, 'documents': ['成绩单'], 'closes': 60, 'yuan': 4000}, 'outdated', expected=0)

    def test_grants_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'grants', 'G')
        versions = query(self.path, 'grants', 'G', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_grant_id(self):
        self.before(0)
        body = {'grant_id': 'G', 'majors': ['*'], 'grades': ['2', '3'], 'min_score': 80, 'documents': ['成绩单'], 'closes': 60, 'yuan': 4000}
        del body['grant_id']
        self.denied('announce', body, 'missing')

    def test_duplicate_evidence_after_1(self):
        self.before(1)
        self.denied('announce', {'grant_id': 'G', 'majors': ['水利'], 'grades': ['2'], 'min_score': 80, 'documents': ['证明', '证明'], 'closes': 55, 'yuan': 5000}, 'duplicate_evidence')

    def test_has_submissions_after_8(self):
        self.before(8)
        self.denied('announce', {'grant_id': 'G', 'majors': ['*'], 'grades': ['2'], 'min_score': 80, 'documents': ['成绩单'], 'closes': 60, 'yuan': 3000}, 'has_submissions')

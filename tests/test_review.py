from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_review_outcome(self):
        self.before(2)
        result = run(self.path, 'review', {'file_id': 'M', 'student': 'S', 'document': '成绩单', 'accepted': False, 'explanation': '缺盖章'})
        for column, expected in {'accepted': False}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'evidence', 'M'))

    def test_evidence_filter(self):
        self.before(3)
        items = query(self.path, 'evidence', criteria={'file_id': 'M'})
        self.assertEqual(1, items['total'])
        self.assertEqual('M', items['items'][0]['file_id'])

    def test_review_idempotent_retry(self):
        self.before(2)
        body = {'file_id': 'M', 'student': 'S', 'document': '成绩单', 'accepted': False, 'explanation': '缺盖章'}
        result = run(self.path, 'review', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'review', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_review_stale_write(self):
        self.before(3)
        self.denied('review', {'file_id': 'M', 'student': 'S', 'document': '成绩单', 'accepted': False, 'explanation': '缺盖章'}, 'outdated', expected=0)

    def test_evidence_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'evidence', 'M')
        versions = query(self.path, 'evidence', 'M', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_file_id(self):
        self.before(2)
        body = {'file_id': 'M', 'student': 'S', 'document': '成绩单', 'accepted': False, 'explanation': '缺盖章'}
        del body['file_id']
        self.denied('review', body, 'missing')

    def test_update_existing_file_after_3(self):
        self.before(3)
        self.denied('review', {'file_id': 'N', 'student': 'S', 'document': '成绩单', 'accepted': True, 'explanation': '盖章'}, 'update_existing_file')

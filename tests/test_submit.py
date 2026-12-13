from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_submit_outcome(self):
        self.before(7)
        result = run(self.path, 'submit', {'application': 'a', 'lookup': 'p', 'grant_id': 'G', 'day': 45})
        for column, expected in {'amount': 4000}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'submissions', 'a'))

    def test_submissions_filter(self):
        self.before(8)
        items = query(self.path, 'submissions', criteria={'application': 'a'})
        self.assertEqual(1, items['total'])
        self.assertEqual('a', items['items'][0]['application'])

    def test_submit_idempotent_retry(self):
        self.before(7)
        body = {'application': 'a', 'lookup': 'p', 'grant_id': 'G', 'day': 45}
        result = run(self.path, 'submit', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'submit', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_submit_stale_write(self):
        self.before(8)
        self.denied('submit', {'application': 'a', 'lookup': 'p', 'grant_id': 'G', 'day': 45}, 'outdated', expected=0)

    def test_submissions_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'submissions', 'a')
        versions = query(self.path, 'submissions', 'a', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_application(self):
        self.before(7)
        body = {'application': 'a', 'lookup': 'p', 'grant_id': 'G', 'day': 45}
        del body['application']
        self.denied('submit', body, 'missing')

    def test_window_closed_after_7(self):
        self.before(7)
        self.denied('submit', {'application': 'a', 'lookup': 'p', 'grant_id': 'G', 'day': 61}, 'window_closed')

    def test_not_recommended_after_12(self):
        self.before(12)
        self.denied('submit', {'application': 'd', 'lookup': 'z', 'grant_id': 'G', 'day': 49}, 'not_recommended')

    def test_missing_evidence_after_4(self):
        self.before(4)
        self.denied('submit', {'application': 'a', 'lookup': 'q', 'grant_id': 'G', 'day': 41}, 'missing_evidence')

    def test_duplicate_application_after_8(self):
        self.before(8)
        self.denied('submit', {'application': 'b', 'lookup': 'p', 'grant_id': 'G', 'day': 46}, 'duplicate_application')

    def test_refresh_eligibility_after_10(self):
        self.before(10)
        self.denied('submit', {'application': 'c', 'lookup': 'p', 'grant_id': 'G', 'day': 47}, 'refresh_eligibility')

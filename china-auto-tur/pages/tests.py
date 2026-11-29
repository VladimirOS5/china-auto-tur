from django.test import TestCase

from .models import Poll, PollOption


class PollTests(TestCase):
    def setUp(self):
        self.poll = Poll.objects.create(question="Какой тип авто выбираете?")
        self.opt1 = PollOption.objects.create(poll=self.poll, text="Электромобиль")
        self.opt2 = PollOption.objects.create(poll=self.poll, text="Гибрид")

    def test_home_renders_active_poll(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, self.poll.question)
        self.assertContains(resp, self.opt1.text)
        self.assertContains(resp, self.opt2.text)

    def test_poll_vote_success_and_percentage(self):
        resp = self.client.post("/poll/vote/", {"option_id": self.opt1.pk})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["total"], 1)
        self.opt1.refresh_from_db()
        self.assertEqual(self.opt1.votes, 1)
        opts = {o["id"]: o for o in data["options"]}
        self.assertEqual(opts[self.opt1.pk]["pct"], 100)
        self.assertEqual(opts[self.opt2.pk]["pct"], 0)

    def test_poll_duplicate_vote_blocked_in_session(self):
        self.client.post("/poll/vote/", {"option_id": self.opt1.pk})
        resp = self.client.post("/poll/vote/", {"option_id": self.opt2.pk})
        self.assertEqual(resp.status_code, 400)
        data = resp.json()
        self.assertFalse(data["ok"])
        self.opt2.refresh_from_db()
        self.assertEqual(self.opt2.votes, 0)

    def test_poll_invalid_option_returns_error(self):
        resp = self.client.post("/poll/vote/", {"option_id": "999999"})
        self.assertEqual(resp.status_code, 404)
        self.assertFalse(resp.json()["ok"])

    def test_poll_get_not_allowed(self):
        resp = self.client.get("/poll/vote/")
        self.assertEqual(resp.status_code, 405)

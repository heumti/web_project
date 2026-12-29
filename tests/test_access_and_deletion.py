"""회원 전용 화면, 숨긴 콘텐츠의 삭제 보호, 프로필 화면 회귀 테스트."""
import unittest
import test_admin_moderation as fixtures
from odysay import db
from odysay.models import (Review, TravelTalk, TravelTalkComment,
                           TripLocationmd)


class AccessAndDeletionTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.AdminModerationTests()
        self.fixture.setUp()
        self.app = self.fixture.app

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()

    def count(self, model):
        with self.app.app_context():
            return model.query.count()

    def test_guest_is_sent_to_signup_from_member_pages(self):
        for path in ('/homepage/trip_list', '/homepage/community/all',
                     '/homepage/community/detail/post/1',
                     '/homepage/trip_location/1', '/homepage/mypage/',
                     '/homepage/profile_edit'):
            with self.subTest(path=path):
                response = self.fixture.public.get(path)
                self.assertEqual(response.status_code, 302)
                self.assertIn('signup_required=1', response.headers['Location'])

    def test_guest_api_gets_json_401_but_preview_stays_open(self):
        response = self.fixture.public.get('/trip-list/places')
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.get_json()['error'], 'login_required')
        self.assertEqual(
            self.fixture.public.get('/homepage/api/places').status_code, 200)

    def test_talk_with_hidden_comment_cannot_be_deleted(self):
        self.app.config['WTF_CSRF_ENABLED'] = False
        path = '/homepage/trip_location/feature/travel-talk/delete/1'
        self.fixture.action('talk_comment', 'hide')
        response = self.fixture.owner.post(path)
        self.assertEqual(response.status_code, 409)
        # 화면이 response.json()으로 읽으므로 안내 문구도 JSON이어야 한다.
        self.assertFalse(response.get_json()['success'])
        self.assertTrue(response.get_json()['message'])
        self.assertEqual(self.count(TravelTalk), 1)
        self.assertEqual(self.count(TravelTalkComment), 1)

        self.fixture.action('talk_comment', 'restore')
        self.assertEqual(self.fixture.owner.post(path).status_code, 200)
        self.assertEqual(self.count(TravelTalk), 0)

    def test_place_with_hidden_child_cannot_be_deleted(self):
        self.app.config['WTF_CSRF_ENABLED'] = False
        path = '/homepage/trip_location/1/delete'
        for kind in ('review', 'talk', 'talk_comment'):
            with self.subTest(kind=kind):
                self.fixture.action(kind, 'hide')
                self.assertEqual(self.fixture.owner.post(path).status_code, 409)
                self.assertEqual(self.count(TripLocationmd), 1)
                self.assertEqual(self.count(Review), 1)
                self.assertEqual(self.count(TravelTalkComment), 1)
                self.fixture.action(kind, 'restore')
        self.assertEqual(self.fixture.owner.post(path).status_code, 302)
        self.assertEqual(self.count(TripLocationmd), 0)

    def test_profile_form_has_each_field_once(self):
        response = self.fixture.owner.get('/homepage/profile_edit')
        self.assertEqual(response.status_code, 200)
        for name in ('avatar', 'nickname', 'current_password', 'new_password',
                     'confirm_password'):
            with self.subTest(name=name):
                self.assertEqual(response.text.count(f'name="{name}"'), 1)


if __name__ == '__main__':
    unittest.main()

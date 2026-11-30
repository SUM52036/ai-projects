"""
接口测试脚本 - 测试自习室预约系统的API接口
测试类型：接口测试（API Testing）
测试范围：所有公开API接口
等价类划分：正常场景、边界场景、异常场景
"""

import unittest
import sys
import os
import json
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, init_data
from models import db, User, Room, Seat, Reservation, FocusSession


class TestPublicAPI(unittest.TestCase):
    """公开接口测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['WTF_CSRF_ENABLED'] = False
        with app.app_context():
            db.create_all()
            init_data()
        cls.client = app.test_client()

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    def test_health_check(self):
        """正常场景：健康检查接口"""
        response = self.client.get('/api/health')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['code'], 0)
        self.assertEqual(data['data']['status'], 'ok')
        self.assertIn('time', data['data'])

    def test_404_error(self):
        """异常场景：访问不存在的接口"""
        response = self.client.get('/api/nonexistent')
        self.assertEqual(response.status_code, 404)

    def test_login_page_get(self):
        """正常场景：访问登录页面"""
        response = self.client.get('/login')
        self.assertEqual(response.status_code, 200)

    def test_register_page_get(self):
        """正常场景：访问注册页面"""
        response = self.client.get('/register')
        self.assertEqual(response.status_code, 200)

    def test_login_success(self):
        """正常场景：登录接口 - 正确凭据"""
        response = self.client.post('/login', data={
            'username': 'student1',
            'password': '123456'
        }, follow_redirects=False)
        self.assertIn(response.status_code, [200, 302])

    def test_login_failure(self):
        """异常场景：登录接口 - 错误凭据"""
        response = self.client.post('/login', data={
            'username': 'student1',
            'password': 'wrong'
        })
        self.assertEqual(response.status_code, 200)

    def test_register_success(self):
        """正常场景：注册接口 - 正常注册"""
        response = self.client.post('/register', data={
            'username': 'apiuser001',
            'password': 'password123',
            'confirm_password': 'password123'
        }, follow_redirects=False)
        self.assertIn(response.status_code, [200, 302])

    def test_register_weak_password(self):
        """异常场景：注册接口 - 密码太短"""
        response = self.client.post('/register', data={
            'username': 'apiuser002',
            'password': '123',
            'confirm_password': '123'
        })
        self.assertEqual(response.status_code, 200)


class TestUserAPI(unittest.TestCase):
    """用户相关API接口测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['WTF_CSRF_ENABLED'] = False
        with app.app_context():
            db.create_all()
            init_data()
        cls.client = app.test_client()
        # 登录获取session
        with app.app_context():
            cls.client.post('/login', data={
                'username': 'student1',
                'password': '123456'
            })

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    def test_index_page(self):
        """正常场景：访问首页"""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)

    def test_rooms_page(self):
        """正常场景：访问自习室列表页"""
        response = self.client.get('/rooms')
        self.assertEqual(response.status_code, 200)

    def test_room_detail_page(self):
        """正常场景：访问自习室详情页"""
        with app.app_context():
            room = Room.query.first()
        response = self.client.get(f'/room/{room.id}')
        self.assertEqual(response.status_code, 200)

    def test_room_detail_not_found(self):
        """异常场景：访问不存在的自习室"""
        response = self.client.get('/room/99999')
        self.assertEqual(response.status_code, 404)

    def test_api_seats(self):
        """正常场景：获取座位API"""
        with app.app_context():
            room = Room.query.first()
        response = self.client.get(f'/api/seats/{room.id}')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['code'], 0)
        self.assertIsInstance(data['data'], list)

    def test_api_seats_nonexistent_room(self):
        """异常场景：获取不存在自习室的座位"""
        response = self.client.get('/api/seats/99999')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['code'], 0)
        self.assertEqual(data['data'], [])

    def test_reservations_page(self):
        """正常场景：访问预约列表页"""
        response = self.client.get('/reservations')
        self.assertEqual(response.status_code, 200)

    def test_profile_page(self):
        """正常场景：访问个人中心"""
        response = self.client.get('/profile')
        self.assertEqual(response.status_code, 200)

    def test_announcements_page(self):
        """正常场景：访问公告列表页"""
        response = self.client.get('/announcements')
        self.assertEqual(response.status_code, 200)

    def test_reviews_page(self):
        """正常场景：访问评价列表页"""
        response = self.client.get('/reviews')
        self.assertEqual(response.status_code, 200)

    def test_focus_sessions_page(self):
        """正常场景：访问专注记录页"""
        response = self.client.get('/focus/sessions')
        self.assertEqual(response.status_code, 200)

    def test_book_page_get(self):
        """正常场景：访问预约页面"""
        with app.app_context():
            seat = Seat.query.first()
        response = self.client.get(f'/book/{seat.id}')
        self.assertEqual(response.status_code, 200)

    def test_book_seat_success(self):
        """正常场景：预约座位"""
        with app.app_context():
            seat = Seat.query.first()
            seat_id = seat.id
        start = datetime.now() + timedelta(hours=2)
        response = self.client.post(f'/book/{seat_id}', data={
            'start_date': start.strftime('%Y-%m-%d'),
            'start_time': start.strftime('%H:%M'),
            'duration': 60
        }, follow_redirects=False)
        self.assertIn(response.status_code, [200, 302])

    def test_book_seat_past_time(self):
        """异常场景：预约过去的时间"""
        with app.app_context():
            seat = Seat.query.first()
            seat_id = seat.id
        start = datetime.now() - timedelta(hours=1)
        response = self.client.post(f'/book/{seat_id}', data={
            'start_date': start.strftime('%Y-%m-%d'),
            'start_time': start.strftime('%H:%M'),
            'duration': 60
        })
        self.assertEqual(response.status_code, 200)

    def test_book_seat_invalid_time_format(self):
        """异常场景：无效时间格式"""
        with app.app_context():
            seat = Seat.query.first()
            seat_id = seat.id
        response = self.client.post(f'/book/{seat_id}', data={
            'start_date': 'invalid-date',
            'start_time': 'invalid-time',
            'duration': 60
        })
        self.assertEqual(response.status_code, 302)

    def test_api_refresh_seats(self):
        """正常场景：刷新座位状态API"""
        response = self.client.post('/api/refresh')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['code'], 0)

    def test_api_focus_start(self):
        """正常场景：开始专注API"""
        response = self.client.post('/api/focus/start',
                                    data=json.dumps({'planned_minutes': 25}),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['code'], 0)
        self.assertEqual(data['data']['status'], 'running')

    def test_api_focus_start_min_duration(self):
        """边界场景：开始专注 - 最小时长边界"""
        response = self.client.post('/api/focus/start',
                                    data=json.dumps({'planned_minutes': 5}),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['code'], 0)

    def test_api_focus_start_invalid_duration(self):
        """异常场景：开始专注 - 无效时长"""
        response = self.client.post('/api/focus/start',
                                    data=json.dumps({'planned_minutes': 1}),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['code'], 1)

    def test_api_focus_stop(self):
        """正常场景：结束专注API"""
        # 先开始专注
        start_resp = self.client.post('/api/focus/start',
                                      data=json.dumps({'planned_minutes': 25}),
                                      content_type='application/json')
        start_data = json.loads(start_resp.data)
        session_id = start_data['data']['id']
        # 结束专注
        response = self.client.post('/api/focus/stop',
                                    data=json.dumps({'session_id': session_id}),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['code'], 0)
        self.assertEqual(data['data']['status'], 'completed')

    def test_api_focus_stop_invalid_session(self):
        """异常场景：结束不存在的专注"""
        response = self.client.post('/api/focus/stop',
                                    data=json.dumps({'session_id': 99999}),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['code'], 1)

    def test_cancel_reservation(self):
        """正常场景：取消预约"""
        # 先创建一个预约
        with app.app_context():
            seat = Seat.query.first()
            seat_id = seat.id
            user = User.query.filter_by(username='student1').first()
            start = datetime.now() + timedelta(hours=3)
            from service import ReservationService
            book_res = ReservationService.book(user.id, seat_id, start, 60)
            res_id = book_res['data']['id']
        response = self.client.post(f'/reservation/{res_id}/cancel',
                                    follow_redirects=False)
        self.assertEqual(response.status_code, 302)

    def test_logout(self):
        """正常场景：登出"""
        response = self.client.get('/logout', follow_redirects=False)
        self.assertEqual(response.status_code, 302)


class TestAdminAPI(unittest.TestCase):
    """管理员API接口测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['WTF_CSRF_ENABLED'] = False
        with app.app_context():
            db.create_all()
            init_data()
        cls.client = app.test_client()
        # 管理员登录
        with app.app_context():
            cls.client.post('/login', data={
                'username': 'admin',
                'password': 'admin123'
            })

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    def test_admin_dashboard(self):
        """正常场景：访问管理员仪表盘"""
        response = self.client.get('/admin')
        self.assertEqual(response.status_code, 200)

    def test_admin_users(self):
        """正常场景：访问用户管理页"""
        response = self.client.get('/admin/users')
        self.assertEqual(response.status_code, 200)

    def test_admin_rooms(self):
        """正常场景：访问自习室管理页"""
        response = self.client.get('/admin/rooms')
        self.assertEqual(response.status_code, 200)

    def test_admin_seats(self):
        """正常场景：访问座位管理页"""
        response = self.client.get('/admin/seats')
        self.assertEqual(response.status_code, 200)

    def test_admin_reservations(self):
        """正常场景：访问预约管理页"""
        response = self.client.get('/admin/reservations')
        self.assertEqual(response.status_code, 200)

    def test_admin_violations(self):
        """正常场景：访问违规管理页"""
        response = self.client.get('/admin/violations')
        self.assertEqual(response.status_code, 200)

    def test_admin_reviews(self):
        """正常场景：访问评价管理页"""
        response = self.client.get('/admin/reviews')
        self.assertEqual(response.status_code, 200)

    def test_admin_announcements(self):
        """正常场景：访问公告管理页"""
        response = self.client.get('/admin/announcements')
        self.assertEqual(response.status_code, 200)

    def test_admin_logs(self):
        """正常场景：访问操作日志页"""
        response = self.client.get('/admin/logs')
        self.assertEqual(response.status_code, 200)

    def test_admin_sensitive_words(self):
        """正常场景：访问敏感词管理页"""
        response = self.client.get('/admin/sensitive_words')
        self.assertEqual(response.status_code, 200)

    def test_admin_create_room(self):
        """正常场景：创建自习室"""
        response = self.client.post('/admin/room/create', data={
            'name': 'API测试自习室',
            'description': '测试描述',
            'location': '测试位置',
            'capacity': 30
        }, follow_redirects=False)
        self.assertEqual(response.status_code, 302)

    def test_admin_create_room_empty_name(self):
        """异常场景：创建自习室 - 空名称"""
        response = self.client.post('/admin/room/create', data={
            'name': '',
            'description': '测试',
            'location': '测试',
            'capacity': 10
        })
        self.assertEqual(response.status_code, 302)

    def test_admin_create_seat(self):
        """正常场景：创建座位"""
        with app.app_context():
            room = Room.query.first()
            room_id = room.id
        response = self.client.post('/admin/seat/create', data={
            'room_id': room_id,
            'seat_number': 'API-001'
        }, follow_redirects=False)
        self.assertEqual(response.status_code, 302)

    def test_admin_create_announcement(self):
        """正常场景：创建公告"""
        response = self.client.post('/admin/announcement/create', data={
            'title': 'API测试公告',
            'content': '公告内容',
            'is_pinned': 'on'
        }, follow_redirects=False)
        self.assertEqual(response.status_code, 302)

    def test_admin_create_announcement_empty(self):
        """异常场景：创建公告 - 空标题内容"""
        response = self.client.post('/admin/announcement/create', data={
            'title': '',
            'content': ''
        })
        self.assertEqual(response.status_code, 302)

    def test_admin_seat_status_api(self):
        """正常场景：更新座位状态API"""
        with app.app_context():
            seat = Seat.query.first()
            seat_id = seat.id
        response = self.client.post(f'/admin/seat/{seat_id}/status',
                                    data=json.dumps({'status': 'maintenance'}),
                                    content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['code'], 0)

    def test_admin_export_reservations(self):
        """正常场景：导出预约Excel"""
        response = self.client.get('/admin/export/reservations')
        self.assertEqual(response.status_code, 200)
        self.assertIn('application/vnd.openxmlformats', response.content_type)

    def test_admin_export_users(self):
        """正常场景：导出用户Excel"""
        response = self.client.get('/admin/export/users')
        self.assertEqual(response.status_code, 200)
        self.assertIn('application/vnd.openxmlformats', response.content_type)


class TestAuthAPI(unittest.TestCase):
    """权限控制接口测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['WTF_CSRF_ENABLED'] = False
        with app.app_context():
            db.create_all()
            init_data()
        cls.client = app.test_client()

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    def test_user_page_requires_login(self):
        """异常场景：未登录访问需要登录的页面"""
        response = self.client.get('/profile', follow_redirects=False)
        self.assertEqual(response.status_code, 302)

    def test_admin_page_requires_admin(self):
        """异常场景：普通用户访问管理员页面"""
        # 以普通用户登录
        self.client.post('/login', data={
            'username': 'student1',
            'password': '123456'
        })
        response = self.client.get('/admin', follow_redirects=False)
        self.assertEqual(response.status_code, 302)

    def test_api_requires_login(self):
        """异常场景：未登录调用需要登录的API"""
        client = app.test_client()  # 新的未登录客户端
        response = client.post('/api/focus/start',
                               data=json.dumps({'planned_minutes': 25}),
                               content_type='application/json')
        self.assertEqual(response.status_code, 302)


def run_api_tests():
    """运行所有接口测试并返回结果"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    test_classes = [
        TestPublicAPI,
        TestUserAPI,
        TestAdminAPI,
        TestAuthAPI,
    ]

    for test_class in test_classes:
        tests = loader.loadTestsFromTestCase(test_class)
        suite.addTests(tests)

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result


if __name__ == '__main__':
    result = run_api_tests()
    print(f'\n===== 接口测试结果 =====')
    print(f'总测试用例数: {result.testsRun}')
    print(f'失败数: {len(result.failures)}')
    print(f'错误数: {len(result.errors)}')
    print(f'通过率: {(result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100:.2f}%')

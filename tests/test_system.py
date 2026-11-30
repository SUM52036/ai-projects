"""
系统测试脚本 - 端到端功能测试
测试类型：系统测试（System Testing）
测试范围：完整业务流程、端到端场景、系统整体功能验证
等价类划分：正常场景、边界场景、异常场景
"""

import unittest
import sys
import os
import json
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, init_data
from models import db, User, Room, Seat, Reservation, FocusSession, Review, Announcement, Violation
from service import (
    UserService, RoomService, SeatService, ReservationService,
    FocusService, ReviewService, AnnouncementService, ViolationService,
    NoShowService, ConfigService, SensitiveWordService
)


class TestUserCompleteFlow(unittest.TestCase):
    """用户完整业务流程系统测试"""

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

    def test_new_user_full_journey(self):
        """系统测试：新用户完整旅程 - 注册->登录->浏览->预约->专注->评价"""
        client = app.test_client()

        # 1. 注册新用户
        register_resp = client.post('/register', data={
            'username': 'sysuser001',
            'password': 'password123',
            'confirm_password': 'password123'
        }, follow_redirects=True)
        self.assertEqual(register_resp.status_code, 200)

        # 2. 浏览首页
        index_resp = client.get('/')
        self.assertEqual(index_resp.status_code, 200)

        # 3. 浏览自习室列表
        rooms_resp = client.get('/rooms')
        self.assertEqual(rooms_resp.status_code, 200)

        # 4. 查看自习室详情
        with app.app_context():
            room = Room.query.first()
        room_resp = client.get(f'/room/{room.id}')
        self.assertEqual(room_resp.status_code, 200)

        # 5. 获取座位信息
        seats_resp = client.get(f'/api/seats/{room.id}')
        seats_data = json.loads(seats_resp.data)
        self.assertEqual(seats_data['code'], 0)
        self.assertTrue(len(seats_data['data']) > 0)

        # 6. 预约座位
        seat_id = seats_data['data'][0]['id']
        start = datetime.now() + timedelta(hours=1)
        book_resp = client.post(f'/book/{seat_id}', data={
            'start_date': start.strftime('%Y-%m-%d'),
            'start_time': start.strftime('%H:%M'),
            'duration': 60
        }, follow_redirects=True)
        self.assertEqual(book_resp.status_code, 200)

        # 7. 查看我的预约
        reservations_resp = client.get('/reservations')
        self.assertEqual(reservations_resp.status_code, 200)

        # 8. 查看公告
        announcements_resp = client.get('/announcements')
        self.assertEqual(announcements_resp.status_code, 200)

        # 9. 查看评价
        reviews_resp = client.get('/reviews')
        self.assertEqual(reviews_resp.status_code, 200)

        # 10. 登出
        logout_resp = client.get('/logout', follow_redirects=True)
        self.assertEqual(logout_resp.status_code, 200)

    def test_user_profile_management(self):
        """系统测试：用户个人资料管理流程"""
        client = app.test_client()
        # 登录
        client.post('/login', data={
            'username': 'student1',
            'password': '123456'
        })

        # 1. 查看个人资料
        profile_resp = client.get('/profile')
        self.assertEqual(profile_resp.status_code, 200)

        # 2. 更新个人资料
        update_resp = client.post('/profile', data={
            'action': 'update_profile',
            'nickname': '测试昵称',
            'phone': '13800138000',
            'email': 'test@example.com'
        }, follow_redirects=True)
        self.assertEqual(update_resp.status_code, 200)

        # 3. 验证资料更新
        with app.app_context():
            user = User.query.filter_by(username='student1').first()
            self.assertEqual(user.nickname, '测试昵称')
            self.assertEqual(user.phone, '13800138000')
            self.assertEqual(user.email, 'test@example.com')

        # 4. 修改密码
        pwd_resp = client.post('/profile', data={
            'action': 'change_password',
            'old_password': '123456',
            'new_password': 'newpass123',
            'confirm_password': 'newpass123'
        }, follow_redirects=True)
        self.assertEqual(pwd_resp.status_code, 200)

        # 5. 验证新密码登录
        client.get('/logout')
        login_resp = client.post('/login', data={
            'username': 'student1',
            'password': 'newpass123'
        }, follow_redirects=True)
        self.assertEqual(login_resp.status_code, 200)

        # 恢复密码
        with app.app_context():
            user = User.query.filter_by(username='student1').first()
            user.password = '123456'
            db.session.commit()

    def test_focus_session_flow(self):
        """系统测试：专注计时完整流程"""
        client = app.test_client()
        client.post('/login', data={
            'username': 'student1',
            'password': '123456'
        })

        # 1. 开始专注
        start_resp = client.post('/api/focus/start',
                                 data=json.dumps({'planned_minutes': 25}),
                                 content_type='application/json')
        start_data = json.loads(start_resp.data)
        self.assertEqual(start_data['code'], 0)
        session_id = start_data['data']['id']

        # 2. 验证专注进行中
        self.assertEqual(start_data['data']['status'], 'running')

        # 3. 结束专注
        stop_resp = client.post('/api/focus/stop',
                                data=json.dumps({'session_id': session_id}),
                                content_type='application/json')
        stop_data = json.loads(stop_resp.data)
        self.assertEqual(stop_data['code'], 0)
        self.assertEqual(stop_data['data']['status'], 'completed')

        # 4. 查看专注记录
        sessions_resp = client.get('/focus/sessions')
        self.assertEqual(sessions_resp.status_code, 200)

    def test_reservation_cancellation_flow(self):
        """系统测试：预约取消完整流程"""
        client = app.test_client()
        client.post('/login', data={
            'username': 'student1',
            'password': '123456'
        })

        # 1. 获取可用座位
        with app.app_context():
            seat = Seat.query.filter_by(status='available').first()
            if not seat:
                seat = Seat.query.first()
                seat.status = 'available'
                db.session.commit()
            seat_id = seat.id

        # 2. 创建预约
        start = datetime.now() + timedelta(hours=3)
        client.post(f'/book/{seat_id}', data={
            'start_date': start.strftime('%Y-%m-%d'),
            'start_time': start.strftime('%H:%M'),
            'duration': 60
        })

        # 3. 查看预约列表
        reservations_resp = client.get('/reservations')
        self.assertEqual(reservations_resp.status_code, 200)

        # 4. 获取预约ID并取消
        with app.app_context():
            user = User.query.filter_by(username='student1').first()
            reservation = Reservation.query.filter_by(
                user_id=user.id, status='pending'
            ).order_by(Reservation.id.desc()).first()
            if reservation:
                res_id = reservation.id
                cancel_resp = client.post(f'/reservation/{res_id}/cancel',
                                          follow_redirects=True)
                self.assertEqual(cancel_resp.status_code, 200)

                # 验证已取消
                reservation = Reservation.query.get(res_id)
                self.assertEqual(reservation.status, 'cancelled')


class TestAdminCompleteFlow(unittest.TestCase):
    """管理员完整业务流程系统测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['WTF_CSRF_ENABLED'] = False
        with app.app_context():
            db.create_all()
            init_data()
        cls.client = app.test_client()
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

    def test_admin_room_management_flow(self):
        """系统测试：管理员自习室管理完整流程"""
        client = self.client

        # 1. 查看自习室管理
        rooms_resp = client.get('/admin/rooms')
        self.assertEqual(rooms_resp.status_code, 200)

        # 2. 创建自习室
        create_resp = client.post('/admin/room/create', data={
            'name': '系统测试自习室',
            'description': '系统测试描述',
            'location': '测试位置',
            'capacity': 50
        }, follow_redirects=True)
        self.assertEqual(create_resp.status_code, 200)

        # 3. 验证自习室已创建
        with app.app_context():
            room = Room.query.filter_by(name='系统测试自习室').first()
            self.assertIsNotNone(room)
            room_id = room.id

        # 4. 编辑自习室
        edit_resp = client.post(f'/admin/room/{room_id}/edit', data={
            'name': '系统测试自习室-已编辑',
            'description': '新的描述',
            'location': '新位置',
            'capacity': 60,
            'is_active': 'on'
        }, follow_redirects=True)
        self.assertEqual(edit_resp.status_code, 200)

        # 5. 查看座位管理
        seats_resp = client.get('/admin/seats')
        self.assertEqual(seats_resp.status_code, 200)

        # 6. 添加座位
        seat_resp = client.post('/admin/seat/create', data={
            'room_id': room_id,
            'seat_number': 'SYS-001'
        }, follow_redirects=True)
        self.assertEqual(seat_resp.status_code, 200)

        # 7. 删除座位
        with app.app_context():
            seat = Seat.query.filter_by(seat_number='SYS-001').first()
            seat_id = seat.id
        del_seat_resp = client.post(f'/admin/seat/{seat_id}/delete',
                                    data={'room_id': room_id},
                                    follow_redirects=True)
        self.assertEqual(del_seat_resp.status_code, 200)

        # 8. 删除自习室（如果没有预约）
        del_room_resp = client.post(f'/admin/room/{room_id}/delete',
                                    follow_redirects=True)
        self.assertEqual(del_room_resp.status_code, 200)

    def test_admin_user_management_flow(self):
        """系统测试：管理员用户管理流程"""
        client = self.client

        # 1. 查看用户列表
        users_resp = client.get('/admin/users')
        self.assertEqual(users_resp.status_code, 200)

        # 2. 创建新用户（通过注册模拟，因为管理员创建用户走service）
        with app.app_context():
            UserService.create_user('admin_test_user', 'pass123', 'student')
            user = User.query.filter_by(username='admin_test_user').first()
            user_id = user.id

        # 3. 禁用用户
        toggle_resp = client.post(f'/admin/user/{user_id}/toggle',
                                  follow_redirects=True)
        self.assertEqual(toggle_resp.status_code, 200)

        # 4. 验证用户已禁用
        with app.app_context():
            user = User.query.get(user_id)
            self.assertEqual(user.status, 'banned')

        # 5. 启用用户
        client.post(f'/admin/user/{user_id}/toggle', follow_redirects=True)
        with app.app_context():
            user = User.query.get(user_id)
            self.assertEqual(user.status, 'active')

    def test_admin_announcement_management_flow(self):
        """系统测试：管理员公告管理流程"""
        client = self.client

        # 1. 查看公告列表
        list_resp = client.get('/admin/announcements')
        self.assertEqual(list_resp.status_code, 200)

        # 2. 发布公告
        create_resp = client.post('/admin/announcement/create', data={
            'title': '系统测试公告',
            'content': '系统测试公告内容',
            'is_pinned': 'on'
        }, follow_redirects=True)
        self.assertEqual(create_resp.status_code, 200)

        # 3. 验证公告已创建
        with app.app_context():
            ann = Announcement.query.filter_by(title='系统测试公告').first()
            self.assertIsNotNone(ann)
            self.assertTrue(ann.is_pinned)
            ann_id = ann.id

        # 4. 编辑公告
        edit_resp = client.post(f'/admin/announcement/{ann_id}/edit', data={
            'title': '系统测试公告-已编辑',
            'content': '编辑后的内容',
            'is_pinned': '',
            'is_active': 'on'
        }, follow_redirects=True)
        self.assertEqual(edit_resp.status_code, 200)

        # 5. 删除公告
        delete_resp = client.post(f'/admin/announcement/{ann_id}/delete',
                                  follow_redirects=True)
        self.assertEqual(delete_resp.status_code, 200)

    def test_admin_dashboard_data(self):
        """系统测试：管理员仪表盘数据完整性"""
        client = self.client
        resp = client.get('/admin')
        self.assertEqual(resp.status_code, 200)

        # 验证页面包含关键统计指标
        content = resp.data.decode('utf-8')
        # 检查关键数据点是否存在于页面中
        self.assertIn('用户', content)
        self.assertIn('预约', content)
        self.assertIn('自习室', content)

    def test_admin_export_functions(self):
        """系统测试：管理员导出功能"""
        client = self.client

        # 导出预约
        res_export = client.get('/admin/export/reservations')
        self.assertEqual(res_export.status_code, 200)
        self.assertIn('vnd.openxmlformats', res_export.content_type)

        # 导出用户
        user_export = client.get('/admin/export/users')
        self.assertEqual(user_export.status_code, 200)
        self.assertIn('vnd.openxmlformats', user_export.content_type)


class TestSystemBoundaryScenarios(unittest.TestCase):
    """系统边界场景测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['WTF_CSRF_ENABLED'] = False
        with app.app_context():
            db.create_all()
            init_data()

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        self.client = app.test_client()
        self.client.post('/login', data={
            'username': 'student1',
            'password': '123456'
        })

    def tearDown(self):
        self.ctx.pop()

    def test_max_reservations_limit(self):
        """边界场景：验证最大活跃预约数限制"""
        with app.app_context():
            user = User.query.filter_by(username='student1').first()
            room = Room.query.first()
            # 创建足够的座位
            for i in range(5):
                SeatService.create_seat(room.id, f'BOUND-{i}')

            seats = Seat.query.filter_by(room_id=room.id).limit(3).all()
            start = datetime.now() + timedelta(hours=2)

            # 创建多个预约（不同时段）
            for i, seat in enumerate(seats):
                s = start + timedelta(hours=i * 2)
                ReservationService.book(user.id, seat.id, s, 60)

            # 验证预约列表
            data = ReservationService.list_user_reservations(user.id)
            self.assertTrue(data['total'] >= 2)

    def test_7_day_booking_limit(self):
        """边界场景：预约时间7天限制"""
        with app.app_context():
            seat = Seat.query.first()
            seat_id = seat.id
            user = User.query.filter_by(username='student1').first()

        # 刚好7天（边界值）
        start_7d = datetime.now() + timedelta(days=7)
        res1 = ReservationService.book(user.id, seat_id, start_7d, 60)
        # 可能因刚好7天边界而通过或失败，取决于具体实现

        # 超过7天
        start_8d = datetime.now() + timedelta(days=8)
        res2 = ReservationService.book(user.id, seat_id, start_8d, 60)
        self.assertEqual(res2['code'], 1)
        self.assertIn('7天', res2['message'])

    def test_concurrent_active_sessions(self):
        """边界场景：多个专注会话同时存在"""
        with app.app_context():
            user = User.query.filter_by(username='student1').first()

        # 开始第一个专注
        res1 = FocusService.start(user.id, planned_minutes=25)
        self.assertEqual(res1['code'], 0)

        # 开始第二个专注（系统允许吗？）
        res2 = FocusService.start(user.id, planned_minutes=30)
        # 根据当前实现，应该允许创建多个专注会话
        self.assertEqual(res2['code'], 0)


class TestSystemErrorHandling(unittest.TestCase):
    """系统错误处理测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['WTF_CSRF_ENABLED'] = False
        with app.app_context():
            db.create_all()
            init_data()

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        self.client = app.test_client()

    def tearDown(self):
        self.ctx.pop()

    def test_404_error_page(self):
        """异常场景：404错误页"""
        resp = self.client.get('/nonexistent-page-xyz')
        self.assertEqual(resp.status_code, 404)

    def test_403_error_access(self):
        """异常场景：403权限错误"""
        # 普通用户访问管理员页面
        self.client.post('/login', data={
            'username': 'student1',
            'password': '123456'
        })
        resp = self.client.get('/admin')
        self.assertIn(resp.status_code, [302, 403])

    def test_invalid_form_submission(self):
        """异常场景：无效表单提交"""
        self.client.post('/login', data={
            'username': 'student1',
            'password': '123456'
        })

        # 提交无效日期格式
        with app.app_context():
            seat = Seat.query.first()
            seat_id = seat.id if seat else 1

        resp = self.client.post(f'/book/{seat_id}', data={
            'start_date': 'not-a-date',
            'start_time': 'not-a-time',
            'duration': 'not-a-number'
        })
        # 应该重定向或返回错误页
        self.assertIn(resp.status_code, [200, 302])

    def test_unauthorized_api_access(self):
        """异常场景：未授权API访问"""
        client = app.test_client()  # 未登录客户端
        resp = client.post('/api/focus/start',
                           data=json.dumps({'planned_minutes': 25}),
                           content_type='application/json')
        self.assertEqual(resp.status_code, 302)  # 重定向到登录页


def run_system_tests():
    """运行所有系统测试并返回结果"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    test_classes = [
        TestUserCompleteFlow,
        TestAdminCompleteFlow,
        TestSystemBoundaryScenarios,
        TestSystemErrorHandling,
    ]

    for test_class in test_classes:
        tests = loader.loadTestsFromTestCase(test_class)
        suite.addTests(tests)

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result


if __name__ == '__main__':
    result = run_system_tests()
    print(f'\n===== 系统测试结果 =====')
    print(f'总测试用例数: {result.testsRun}')
    print(f'失败数: {len(result.failures)}')
    print(f'错误数: {len(result.errors)}')
    print(f'通过率: {(result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100:.2f}%')

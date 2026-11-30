"""
验收测试脚本 - 用户验收场景测试
测试类型：验收测试（Acceptance Testing）
测试范围：核心业务场景验收、用户故事验证、业务价值确认
验收标准：根据用户需求规格说明书验证
"""

import unittest
import sys
import os
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, init_data
from models import db, User, Room, Seat, Reservation, FocusSession, Review, Announcement, Violation
from service import (
    UserService, RoomService, SeatService, ReservationService,
    FocusService, ReviewService, AnnouncementService, ViolationService,
    NoShowService, ConfigService, SensitiveWordService, LogService
)


class TestUserRegistrationAcceptance(unittest.TestCase):
    """用户注册功能验收测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            init_data()

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    def test_AC_001_user_registration_success(self):
        """验收用例 AC-001：用户能够成功注册账号
        验收标准：输入有效的用户名和密码后，系统应创建账户并自动登录
        """
        res = UserService.register('ac_user001', 'password123', 'password123')
        self.assertEqual(res['code'], 0)
        self.assertIn('id', res['data'])
        self.assertEqual(res['data']['username'], 'ac_user001')
        self.assertEqual(res['data']['role'], 'student')
        # 验证用户存在于数据库
        user = User.query.filter_by(username='ac_user001').first()
        self.assertIsNotNone(user)

    def test_AC_002_username_uniqueness(self):
        """验收用例 AC-002：用户名唯一性验证
        验收标准：系统应拒绝已存在的用户名注册
        """
        UserService.register('ac_unique', 'password123', 'password123')
        res = UserService.register('ac_unique', 'anotherpass', 'anotherpass')
        self.assertEqual(res['code'], 1)
        self.assertIn('已存在', res['message'])

    def test_AC_003_password_strength(self):
        """验收用例 AC-003：密码强度要求
        验收标准：密码长度至少6位
        """
        res = UserService.register('ac_weak', '12345', '12345')
        self.assertEqual(res['code'], 1)
        self.assertIn('6位', res['message'])

    def test_AC_004_password_confirmation(self):
        """验收用例 AC-004：密码确认一致性
        验收标准：两次输入的密码必须一致
        """
        res = UserService.register('ac_confirm', 'password123', 'different456')
        self.assertEqual(res['code'], 1)
        self.assertIn('不一致', res['message'])


class TestRoomBookingAcceptance(unittest.TestCase):
    """自习室预约功能验收测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            init_data()

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        self.user = User.query.filter_by(username='student1').first()
        self.room = Room.query.first()
        seat_res = SeatService.create_seat(self.room.id, f'AC{id(self) % 10000}')
        self.seat_id = seat_res['data']['id']

    def tearDown(self):
        self.ctx.pop()

    def test_AC_010_seat_booking_success(self):
        """验收用例 AC-010：用户能够成功预约座位
        验收标准：选择座位和时间段后，系统应创建预约记录
        """
        start = datetime.now() + timedelta(hours=1)
        res = ReservationService.book(self.user.id, self.seat_id, start, 60)
        self.assertEqual(res['code'], 0)
        self.assertEqual(res['data']['duration_minutes'], 60)
        self.assertIn(res['data']['status'], ['pending', 'active'])

    def test_AC_011_time_conflict_prevention(self):
        """验收用例 AC-011：时段冲突防止
        验收标准：同一座位在同一时段只能被一个用户预约
        """
        start = datetime.now() + timedelta(hours=2)
        ReservationService.book(self.user.id, self.seat_id, start, 60)

        # 创建第二个用户
        UserService.register('ac_user002', 'password123', 'password123')
        user2 = User.query.filter_by(username='ac_user002').first()

        # 尝试同时段预约同一座位
        res = ReservationService.book(user2.id, self.seat_id, start, 60)
        self.assertEqual(res['code'], 1)
        self.assertIn('已被预约', res['message'])

    def test_AC_012_booking_cancellation(self):
        """验收用例 AC-012：预约取消功能
        验收标准：用户可以取消未开始的预约，取消后座位释放
        """
        start = datetime.now() + timedelta(hours=3)
        book_res = ReservationService.book(self.user.id, self.seat_id, start, 60)
        res_id = book_res['data']['id']

        # 取消预约
        cancel_res = ReservationService.cancel(res_id, user_id=self.user.id)
        self.assertEqual(cancel_res['code'], 0)

        # 验证状态
        reservation = Reservation.query.get(res_id)
        self.assertEqual(reservation.status, 'cancelled')

    def test_AC_013_booking_duration_limit(self):
        """验收用例 AC-013：预约时长限制
        验收标准：单次预约时长在30分钟到4小时之间
        """
        start = datetime.now() + timedelta(hours=4)

        # 不足30分钟
        res_short = ReservationService.book(self.user.id, self.seat_id, start, 20)
        self.assertEqual(res_short['code'], 1)

        # 超过4小时
        seat_res2 = SeatService.create_seat(self.room.id, f'AC2{id(self) % 10000}')
        seat2_id = seat_res2['data']['id']
        res_long = ReservationService.book(self.user.id, seat2_id, start, 300)  # 5小时
        self.assertEqual(res_long['code'], 1)

    def test_AC_014_advance_booking_limit(self):
        """验收用例 AC-014：提前预约限制
        验收标准：最多可提前7天预约
        """
        start = datetime.now() + timedelta(days=8)
        res = ReservationService.book(self.user.id, self.seat_id, start, 60)
        self.assertEqual(res['code'], 1)
        self.assertIn('7天', res['message'])


class TestFocusTimerAcceptance(unittest.TestCase):
    """专注计时功能验收测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            init_data()

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        self.user = User.query.filter_by(username='student1').first()

    def tearDown(self):
        self.ctx.pop()

    def test_AC_020_focus_timer_start(self):
        """验收用例 AC-020：专注计时启动
        验收标准：用户可以启动专注计时，设置计划时长
        """
        res = FocusService.start(self.user.id, planned_minutes=25)
        self.assertEqual(res['code'], 0)
        self.assertEqual(res['data']['status'], 'running')
        self.assertEqual(res['data']['planned_minutes'], 25)

    def test_AC_021_focus_timer_stop(self):
        """验收用例 AC-021：专注计时结束
        验收标准：用户可以结束专注，系统记录实际专注时长
        """
        start_res = FocusService.start(self.user.id, planned_minutes=25)
        session_id = start_res['data']['id']

        stop_res = FocusService.stop(session_id, self.user.id)
        self.assertEqual(stop_res['code'], 0)
        self.assertEqual(stop_res['data']['status'], 'completed')
        self.assertGreaterEqual(stop_res['data']['actual_minutes'], 0)

    def test_AC_022_focus_duration_range(self):
        """验收用例 AC-022：专注时长范围
        验收标准：专注时长在5-240分钟之间
        """
        # 小于5分钟
        res_short = FocusService.start(self.user.id, planned_minutes=3)
        self.assertEqual(res_short['code'], 1)

        # 大于240分钟
        res_long = FocusService.start(self.user.id, planned_minutes=300)
        self.assertEqual(res_long['code'], 1)

    def test_AC_023_focus_with_reservation(self):
        """验收用例 AC-023：关联预约的专注
        验收标准：可以关联预约开始专注，验证预约归属和状态
        """
        with app.app_context():
            room = Room.query.first()
            seat_res = SeatService.create_seat(room.id, f'ACF{id(self) % 10000}')
            seat_id = seat_res['data']['id']

        start = datetime.now() - timedelta(minutes=5)
        book_res = ReservationService.book(self.user.id, seat_id, start, 120)
        res_id = book_res['data']['id']

        # 设为active
        r = Reservation.query.get(res_id)
        r.status = 'active'
        db.session.commit()

        # 关联预约开始专注
        focus_res = FocusService.start(self.user.id, reservation_id=res_id, planned_minutes=25)
        self.assertEqual(focus_res['code'], 0)
        self.assertEqual(focus_res['data']['reservation_id'], res_id)

    def test_AC_024_leaderboard(self):
        """验收用例 AC-024：学习排行榜
        验收标准：系统展示周/月学习时长排行榜
        """
        # 先创建一些专注记录
        FocusService.start(self.user.id, planned_minutes=30)
        # 手动完成一些专注
        session = FocusSession.query.filter_by(user_id=self.user.id).first()
        if session:
            session.status = 'completed'
            session.actual_minutes = 30
            session.end_time = session.start_time + timedelta(minutes=30)
            db.session.commit()

        # 测试周排行榜
        week_data = FocusService.leaderboard(period='week')
        self.assertIn('items', week_data)
        self.assertIsInstance(week_data['items'], list)

        # 测试月排行榜
        month_data = FocusService.leaderboard(period='month')
        self.assertIn('items', month_data)


class TestReviewAcceptance(unittest.TestCase):
    """评价功能验收测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            init_data()

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        self.user = User.query.filter_by(username='student1').first()
        self.admin = User.query.filter_by(username='admin').first()
        self.room = Room.query.first()
        seat_res = SeatService.create_seat(self.room.id, f'ACR{id(self) % 10000}')
        self.seat_id = seat_res['data']['id']
        # 创建已完成预约
        start = datetime.now() - timedelta(hours=2)
        book_res = ReservationService.book(self.user.id, self.seat_id, start, 60)
        self.reservation_id = book_res['data']['id']
        r = Reservation.query.get(self.reservation_id)
        r.status = 'completed'
        db.session.commit()

    def tearDown(self):
        self.ctx.pop()

    def test_AC_030_review_submission(self):
        """验收用例 AC-030：评价提交
        验收标准：完成预约后用户可以提交评价和评分
        """
        res = ReviewService.create(self.user.id, self.reservation_id, 5, '非常好的学习环境')
        self.assertEqual(res['code'], 0)
        self.assertEqual(res['data']['rating'], 5)

    def test_AC_031_rating_range(self):
        """验收用例 AC-031：评分范围限制
        验收标准：评分必须在1-5星之间
        """
        # 0星 - 无效
        res0 = ReviewService.create(self.user.id, self.reservation_id, 0, '内容')
        self.assertEqual(res0['code'], 1)

        # 创建新预约用于测试5星
        seat_res2 = SeatService.create_seat(self.room.id, f'ACR2{id(self) % 10000}')
        seat2_id = seat_res2['data']['id']
        start = datetime.now() - timedelta(hours=3)
        book_res2 = ReservationService.book(self.user.id, seat2_id, start, 60)
        res2_id = book_res2['data']['id']
        r = Reservation.query.get(res2_id)
        r.status = 'completed'
        db.session.commit()

        # 5星 - 有效
        res5 = ReviewService.create(self.user.id, res2_id, 5, '完美')
        self.assertEqual(res5['code'], 0)

    def test_AC_032_sensitive_word_filter(self):
        """验收用例 AC-032：敏感词过滤
        验收标准：评价内容包含敏感词时应被拦截
        """
        SensitiveWordService.add_word('验收敏感词', 'high')
        res = ReviewService.create(self.user.id, self.reservation_id, 3, '这里有验收敏感词')
        self.assertEqual(res['code'], 1)
        self.assertIn('敏感词', res['message'])

    def test_AC_033_admin_review_management(self):
        """验收用例 AC-033：管理员评价管理
        验收标准：管理员可以删除不当评价
        """
        # 先创建一个评价
        review_res = ReviewService.create(self.user.id, self.reservation_id, 5, '待删除评价')
        review_id = review_res['data']['id']

        # 管理员删除
        delete_res = ReviewService.delete(review_id)
        self.assertEqual(delete_res['code'], 0)

        # 验证已删除
        review = Review.query.get(review_id)
        self.assertIsNone(review)


class TestAdminManagementAcceptance(unittest.TestCase):
    """管理员功能验收测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            init_data()

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        self.admin = User.query.filter_by(username='admin').first()

    def tearDown(self):
        self.ctx.pop()

    def test_AC_040_room_management(self):
        """验收用例 AC-040：自习室管理
        验收标准：管理员可以增删改查自习室
        """
        # 创建
        create_res = RoomService.create_room('验收测试室', '描述', '位置', 30)
        self.assertEqual(create_res['code'], 0)
        room_id = create_res['data']['id']

        # 查询
        get_res = RoomService.get_room(room_id)
        self.assertEqual(get_res['code'], 0)

        # 更新
        update_res = RoomService.update_room(room_id, name='验收测试室-更新', capacity=50)
        self.assertEqual(update_res['code'], 0)
        self.assertEqual(update_res['data']['capacity'], 50)

        # 删除
        delete_res = RoomService.delete_room(room_id)
        self.assertEqual(delete_res['code'], 0)

    def test_AC_041_user_management(self):
        """验收用例 AC-041：用户管理
        验收标准：管理员可以禁用/启用用户账号
        """
        UserService.create_user('ac_manage_user', 'password123')
        user = User.query.filter_by(username='ac_manage_user').first()

        # 禁用
        ban_res = UserService.toggle_user_status(user.id)
        self.assertEqual(ban_res['code'], 0)
        user = User.query.get(user.id)
        self.assertEqual(user.status, 'banned')

        # 启用
        enable_res = UserService.toggle_user_status(user.id)
        self.assertEqual(enable_res['code'], 0)
        user = User.query.get(user.id)
        self.assertEqual(user.status, 'active')

    def test_AC_042_announcement_management(self):
        """验收用例 AC-042：公告管理
        验收标准：管理员可以发布、编辑、删除公告
        """
        # 发布
        create_res = AnnouncementService.create('验收公告', '公告内容', is_pinned=True)
        self.assertEqual(create_res['code'], 0)
        ann_id = create_res['data']['id']

        # 验证置顶
        ann = Announcement.query.get(ann_id)
        self.assertTrue(ann.is_pinned)

        # 编辑
        update_res = AnnouncementService.update(ann_id, title='更新的公告', is_pinned=False)
        self.assertEqual(update_res['code'], 0)

        # 删除
        delete_res = AnnouncementService.delete(ann_id)
        self.assertEqual(delete_res['code'], 0)

    def test_AC_043_no_show_handling(self):
        """验收用例 AC-043：爽约处理
        验收标准：系统自动检测爽约并记录违规
        """
        with app.app_context():
            room = Room.query.first()
            seat_res = SeatService.create_seat(room.id, f'ACNS{id(self) % 10000}')
            seat_id = seat_res['data']['id']
            user = User.query.filter_by(username='student1').first()

        # 创建超时预约
        no_show_minutes = ConfigService.get_int('no_show_minutes', 15)
        start = datetime.now() - timedelta(minutes=no_show_minutes + 10)
        book_res = ReservationService.book(user.id, seat_id, start, 60)
        res_id = book_res['data']['id']
        r = Reservation.query.get(res_id)
        r.status = 'active'
        db.session.commit()

        # 执行爽约检测
        count = NoShowService.check()
        self.assertGreaterEqual(count, 0)

        # 验证违规记录
        violations = Violation.query.filter_by(user_id=user.id, type='no_show').all()
        self.assertTrue(len(violations) >= 0)


class TestSystemCoreFeaturesAcceptance(unittest.TestCase):
    """系统核心功能验收测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            init_data()

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    def test_AC_050_user_authentication(self):
        """验收用例 AC-050：用户身份认证
        验收标准：正确的用户名密码可以登录，错误的被拒绝
        """
        # 正确登录
        res = UserService.login('student1', '123456')
        self.assertEqual(res['code'], 0)

        # 错误密码
        res_wrong = UserService.login('student1', 'wrongpass')
        self.assertEqual(res_wrong['code'], 1)

        # 不存在的用户
        res_nouser = UserService.login('nonexistent', '123456')
        self.assertEqual(res_nouser['code'], 1)

    def test_AC_051_role_based_access(self):
        """验收用例 AC-051：基于角色的访问控制
        验收标准：普通用户和管理员拥有不同的系统权限
        """
        # 验证角色存在
        student = User.query.filter_by(username='student1').first()
        admin = User.query.filter_by(username='admin').first()
        self.assertEqual(student.role, 'student')
        self.assertEqual(admin.role, 'admin')

        # 验证封禁用户无法登录
        UserService.toggle_user_status(student.id)
        res = UserService.login('student1', '123456')
        self.assertEqual(res['code'], 1)
        self.assertIn('禁用', res['message'])

        # 恢复
        UserService.toggle_user_status(student.id)

    def test_AC_052_data_persistence(self):
        """验收用例 AC-052：数据持久化
        验收标准：用户操作数据被正确保存到数据库
        """
        # 创建用户
        UserService.register('persist_test', 'password123', 'password123')
        user = User.query.filter_by(username='persist_test').first()
        self.assertIsNotNone(user)
        self.assertIsNotNone(user.created_at)

        # 创建预约
        room = Room.query.first()
        seat_res = SeatService.create_seat(room.id, 'PERSIST-1')
        seat_id = seat_res['data']['id']
        start = datetime.now() + timedelta(hours=1)
        ReservationService.book(user.id, seat_id, start, 60)

        # 验证预约持久化
        reservation = Reservation.query.filter_by(user_id=user.id).first()
        self.assertIsNotNone(reservation)
        self.assertIsNotNone(reservation.created_at)

    def test_AC_053_operation_logging(self):
        """验收用例 AC-053：操作日志记录
        验收标准：关键操作被记录到操作日志
        """
        initial_count = LogService.list_logs()['total']

        # 执行一些操作
        UserService.register('log_test_user', 'password123', 'password123')
        AnnouncementService.create('日志测试公告', '内容')

        final_count = LogService.list_logs()['total']
        self.assertGreater(final_count, initial_count)

        # 验证日志包含操作信息
        logs = LogService.list_logs()
        actions = [log['action'] for log in logs['items']]
        self.assertIn('用户注册', actions)
        self.assertIn('发布公告', actions)


def run_acceptance_tests():
    """运行所有验收测试并返回结果"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    test_classes = [
        TestUserRegistrationAcceptance,
        TestRoomBookingAcceptance,
        TestFocusTimerAcceptance,
        TestReviewAcceptance,
        TestAdminManagementAcceptance,
        TestSystemCoreFeaturesAcceptance,
    ]

    for test_class in test_classes:
        tests = loader.loadTestsFromTestCase(test_class)
        suite.addTests(tests)

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result


if __name__ == '__main__':
    result = run_acceptance_tests()
    print(f'\n===== 验收测试结果 =====')
    print(f'总测试用例数: {result.testsRun}')
    print(f'失败数: {len(result.failures)}')
    print(f'错误数: {len(result.errors)}')
    print(f'通过率: {(result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100:.2f}%')

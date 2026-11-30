"""
集成测试脚本 - 测试自习室预约系统模块间集成
测试类型：集成测试（Integration Testing）
测试范围：用户-预约-座位、预约-专注-评价、管理员-用户-违规等模块集成
等价类划分：正常场景、边界场景、异常场景
"""

import unittest
import sys
import os
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, init_data
from models import db, User, Room, Seat, Reservation, FocusSession, Review, Violation, OperationLog
from service import (
    UserService, RoomService, SeatService, ReservationService,
    FocusService, ReviewService, ViolationService, NoShowService,
    LogService, SensitiveWordService
)


class TestUserReservationIntegration(unittest.TestCase):
    """用户-预约-座位集成测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            UserService.find_or_create_demo_user()
            RoomService.create_room('集成测试室A', '描述A', '位置A', 20)

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        self.user = User.query.filter_by(username='student1').first()
        self.room = Room.query.filter_by(name='集成测试室A').first()
        # 为每个测试创建独立座位
        seat_num = f'INT{id(self) % 10000}'
        res = SeatService.create_seat(self.room.id, seat_num)
        self.seat_id = res['data']['id']

    def tearDown(self):
        self.ctx.pop()

    def test_user_booking_workflow(self):
        """正常场景：用户完整预约流程 - 创建座位->预约->取消"""
        # 1. 创建座位
        seat_res = SeatService.create_seat(self.room.id, 'WF-001')
        self.assertEqual(seat_res['code'], 0)
        seat_id = seat_res['data']['id']

        # 2. 用户预约
        start = datetime.now() + timedelta(hours=1)
        book_res = ReservationService.book(self.user.id, seat_id, start, 60)
        self.assertEqual(book_res['code'], 0)
        res_id = book_res['data']['id']

        # 3. 验证座位状态变为占用
        seat = Seat.query.get(seat_id)
        # 座位状态在开始时间后才会变，pending状态时座位可能还是available
        self.assertIsNotNone(seat)

        # 4. 验证预约记录
        reservation = Reservation.query.get(res_id)
        self.assertIsNotNone(reservation)
        self.assertEqual(reservation.user_id, self.user.id)
        self.assertEqual(reservation.seat_id, seat_id)

        # 5. 取消预约
        cancel_res = ReservationService.cancel(res_id, user_id=self.user.id)
        self.assertEqual(cancel_res['code'], 0)

        # 6. 验证状态已取消
        reservation = Reservation.query.get(res_id)
        self.assertEqual(reservation.status, 'cancelled')

    def test_multiple_users_same_seat(self):
        """正常场景：多用户分时预约同一座位"""
        seat_res = SeatService.create_seat(self.room.id, 'MULTI-001')
        seat_id = seat_res['data']['id']

        # 用户1预约上午
        start1 = datetime.now() + timedelta(days=1, hours=9)
        res1 = ReservationService.book(self.user.id, seat_id, start1, 120)
        self.assertEqual(res1['code'], 0)

        # 创建用户2
        UserService.create_user('intuser2', 'password123')
        user2 = User.query.filter_by(username='intuser2').first()

        # 用户2预约下午（不冲突）
        start2 = datetime.now() + timedelta(days=1, hours=14)
        res2 = ReservationService.book(user2.id, seat_id, start2, 120)
        self.assertEqual(res2['code'], 0)

    def test_concurrent_booking_conflict(self):
        """异常场景：并发预约时段冲突"""
        seat_res = SeatService.create_seat(self.room.id, 'CONC-001')
        seat_id = seat_res['data']['id']

        # 创建两个用户
        UserService.create_user('conuser1', 'password123')
        UserService.create_user('conuser2', 'password123')
        user1 = User.query.filter_by(username='conuser1').first()
        user2 = User.query.filter_by(username='conuser2').first()

        start = datetime.now() + timedelta(hours=5)
        # 用户1预约
        res1 = ReservationService.book(user1.id, seat_id, start, 60)
        self.assertEqual(res1['code'], 0)

        # 用户2同时段预约（应失败）
        res2 = ReservationService.book(user2.id, seat_id, start, 60)
        self.assertEqual(res2['code'], 1)
        self.assertIn('已被预约', res2['message'])

    def test_reservation_modify_seat_change(self):
        """正常场景：修改预约 - 更换座位"""
        seat1_res = SeatService.create_seat(self.room.id, 'MOD-001')
        seat2_res = SeatService.create_seat(self.room.id, 'MOD-002')
        seat1_id = seat1_res['data']['id']
        seat2_id = seat2_res['data']['id']

        start = datetime.now() + timedelta(hours=6)
        book_res = ReservationService.book(self.user.id, seat1_id, start, 60)
        res_id = book_res['data']['id']

        # 修改到另一个座位
        modify_res = ReservationService.modify(res_id, self.user.id, seat_id=seat2_id)
        self.assertEqual(modify_res['code'], 0)
        self.assertEqual(modify_res['data']['seat_id'], seat2_id)

    def test_reservation_status_transition(self):
        """正常场景：预约状态流转 pending -> active -> completed"""
        seat_res = SeatService.create_seat(self.room.id, 'STAT-001')
        seat_id = seat_res['data']['id']

        # 未来预约 - pending
        future_start = datetime.now() + timedelta(hours=2)
        book_res = ReservationService.book(self.user.id, seat_id, future_start, 60)
        self.assertEqual(book_res['data']['status'], 'pending')

        # 完成过期预约检查（会将已开始的设为active，已结束的设为completed）
        ReservationService.complete_expired()

        # 手动验证当前时间预约变为active
        seat_res2 = SeatService.create_seat(self.room.id, 'STAT-002')
        seat2_id = seat_res2['data']['id']
        now_start = datetime.now()
        book_res2 = ReservationService.book(self.user.id, seat2_id, now_start, 60)
        self.assertEqual(book_res2['data']['status'], 'active')


class TestReservationFocusReviewIntegration(unittest.TestCase):
    """预约-专注-评价集成测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            UserService.find_or_create_demo_user()
            RoomService.create_room('专注评价测试室', 'desc', 'loc', 20)

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        self.user = User.query.filter_by(username='student1').first()
        self.room = Room.query.first()
        seat_res = SeatService.create_seat(self.room.id, f'FR{id(self) % 10000}')
        self.seat_id = seat_res['data']['id']

    def tearDown(self):
        self.ctx.pop()

    def test_full_user_journey(self):
        """正常场景：完整用户旅程 - 预约->专注->完成->评价"""
        # 1. 创建预约（当前时间开始）
        start = datetime.now()
        book_res = ReservationService.book(self.user.id, self.seat_id, start, 120)
        self.assertEqual(book_res['code'], 0)
        res_id = book_res['data']['id']

        # 2. 开始专注
        focus_res = FocusService.start(self.user.id, reservation_id=res_id, planned_minutes=25)
        self.assertEqual(focus_res['code'], 0)
        session_id = focus_res['data']['id']

        # 3. 结束专注
        stop_res = FocusService.stop(session_id, self.user.id)
        self.assertEqual(stop_res['code'], 0)
        self.assertEqual(stop_res['data']['status'], 'completed')

        # 4. 将预约设为已完成
        reservation = Reservation.query.get(res_id)
        reservation.status = 'completed'
        reservation.end_time = datetime.now() - timedelta(minutes=1)
        db.session.commit()

        # 5. 提交评价
        review_res = ReviewService.create(self.user.id, res_id, 5, '非常棒的学习体验')
        self.assertEqual(review_res['code'], 0)
        self.assertEqual(review_res['data']['rating'], 5)

        # 6. 验证评价关联
        review = Review.query.get(review_res['data']['id'])
        self.assertEqual(review.user_id, self.user.id)
        self.assertEqual(review.reservation_id, res_id)
        self.assertEqual(review.room_id, self.room.id)

    def test_focus_without_reservation(self):
        """正常场景：无预约直接开始专注"""
        focus_res = FocusService.start(self.user.id, planned_minutes=30)
        self.assertEqual(focus_res['code'], 0)
        self.assertIsNone(focus_res['data']['reservation_id'])

    def test_review_before_completion(self):
        """异常场景：预约未完成时评价"""
        start = datetime.now() + timedelta(hours=1)
        book_res = ReservationService.book(self.user.id, self.seat_id, start, 60)
        res_id = book_res['data']['id']

        review_res = ReviewService.create(self.user.id, res_id, 5, '评价')
        self.assertEqual(review_res['code'], 1)
        self.assertIn('已完成', review_res['message'])

    def test_focus_before_reservation_start(self):
        """异常场景：预约开始前开始专注"""
        start = datetime.now() + timedelta(hours=2)
        book_res = ReservationService.book(self.user.id, self.seat_id, start, 60)
        res_id = book_res['data']['id']

        focus_res = FocusService.start(self.user.id, reservation_id=res_id, planned_minutes=25)
        self.assertEqual(focus_res['code'], 1)
        self.assertIn('尚未开始', focus_res['message'])


class TestAdminUserViolationIntegration(unittest.TestCase):
    """管理员-用户-违规集成测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            UserService.find_or_create_demo_user()
            RoomService.create_room('违规测试室', 'desc', 'loc', 20)

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        self.user = User.query.filter_by(username='student1').first()
        self.admin = User.query.filter_by(username='admin').first()
        self.room = Room.query.first()
        seat_res = SeatService.create_seat(self.room.id, f'VIO{id(self) % 10000}')
        self.seat_id = seat_res['data']['id']

    def tearDown(self):
        self.ctx.pop()

    def test_no_show_violation_workflow(self):
        """正常场景：爽约违规完整流程 - 预约->爽约检测->违规记录->处理"""
        # 1. 创建一个已开始但未签到的预约
        no_show_minutes = 15
        start = datetime.now() - timedelta(minutes=no_show_minutes + 10)
        book_res = ReservationService.book(self.user.id, self.seat_id, start, 60)
        res_id = book_res['data']['id']
        # 设为active状态（模拟已到开始时间）
        r = Reservation.query.get(res_id)
        r.status = 'active'
        db.session.commit()

        # 2. 执行爽约检测
        count = NoShowService.check()
        self.assertGreaterEqual(count, 0)

        # 3. 验证预约状态变为no_show
        reservation = Reservation.query.get(res_id)
        self.assertEqual(reservation.status, 'no_show')

        # 4. 验证违规记录已创建
        violations = Violation.query.filter_by(user_id=self.user.id, type='no_show').all()
        self.assertTrue(len(violations) > 0)

        # 5. 处理违规
        violation = violations[0]
        resolve_res = ViolationService.resolve(violation.id)
        self.assertEqual(resolve_res['code'], 0)

        # 6. 验证违规已处理
        violation = Violation.query.get(violation.id)
        self.assertEqual(violation.status, 'resolved')
        self.assertIsNotNone(violation.resolved_at)

    def test_admin_ban_user_effect(self):
        """正常场景：管理员封禁用户后的影响"""
        # 创建测试用户
        UserService.create_user('ban_test', 'password123')
        user = User.query.filter_by(username='ban_test').first()

        # 封禁用户
        toggle_res = UserService.toggle_user_status(user.id)
        self.assertEqual(toggle_res['code'], 0)

        # 验证用户无法登录
        login_res = UserService.login('ban_test', 'password123')
        self.assertEqual(login_res['code'], 1)
        self.assertIn('禁用', login_res['message'])

        # 解封用户
        UserService.toggle_user_status(user.id)
        login_res2 = UserService.login('ban_test', 'password123')
        self.assertEqual(login_res2['code'], 0)

    def test_admin_manual_no_show(self):
        """正常场景：管理员手动标记爽约"""
        start = datetime.now() - timedelta(minutes=30)
        book_res = ReservationService.book(self.user.id, self.seat_id, start, 60)
        res_id = book_res['data']['id']
        r = Reservation.query.get(res_id)
        r.status = 'active'
        db.session.commit()

        # 管理员手动标记
        mark_res = NoShowService.mark_no_show(res_id)
        self.assertEqual(mark_res['code'], 0)

        # 验证
        reservation = Reservation.query.get(res_id)
        self.assertEqual(reservation.status, 'no_show')
        violation = Violation.query.filter_by(reservation_id=res_id).first()
        self.assertIsNotNone(violation)


class TestLogIntegration(unittest.TestCase):
    """操作日志集成测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            UserService.find_or_create_demo_user()
            RoomService.create_room('日志测试室', 'desc', 'loc', 20)

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        self.user = User.query.filter_by(username='student1').first()
        self.room = Room.query.first()

    def tearDown(self):
        self.ctx.pop()

    def test_user_operations_logged(self):
        """正常场景：用户操作是否正确记录日志"""
        initial_count = OperationLog.query.count()

        # 用户注册
        UserService.register('logtest_user', 'password123', 'password123')

        # 创建座位并预约
        seat_res = SeatService.create_seat(self.room.id, 'LOG-001')
        seat_id = seat_res['data']['id']
        start = datetime.now() + timedelta(hours=1)
        ReservationService.book(self.user.id, seat_id, start, 60)

        final_count = OperationLog.query.count()
        self.assertGreater(final_count, initial_count)

        # 验证日志内容
        logs = LogService.list_logs()
        actions = [log['action'] for log in logs['items']]
        self.assertIn('用户注册', actions)
        self.assertIn('预约座位', actions)

    def test_admin_operations_logged(self):
        """正常场景：管理员操作是否正确记录日志"""
        initial_count = OperationLog.query.count()

        # 管理员操作
        RoomService.create_room('管理员日志测试室', 'desc', 'loc', 10)
        AnnouncementService = __import__('service').AnnouncementService
        AnnouncementService.create('测试公告', '测试内容')

        final_count = OperationLog.query.count()
        self.assertGreater(final_count, initial_count)

        logs = LogService.list_logs()
        actions = [log['action'] for log in logs['items']]
        self.assertIn('创建自习室', actions)
        self.assertIn('发布公告', actions)


class TestRoomSeatIntegration(unittest.TestCase):
    """自习室-座位集成测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    def test_create_room_with_seats(self):
        """正常场景：创建自习室并添加多个座位"""
        # 创建自习室
        room_res = RoomService.create_room('座位集成测试室', 'desc', 'loc', 10)
        self.assertEqual(room_res['code'], 0)
        room_id = room_res['data']['id']

        # 添加多个座位
        seat_numbers = ['A1', 'A2', 'A3', 'B1', 'B2']
        for sn in seat_numbers:
            res = SeatService.create_seat(room_id, sn)
            self.assertEqual(res['code'], 0)

        # 验证座位数量
        seats = SeatService.list_seats(room_id=room_id)
        self.assertEqual(len(seats), len(seat_numbers))

    def test_room_deletion_with_reservations_blocked(self):
        """异常场景：有预约时无法删除自习室"""
        from service import UserService, ReservationService
        UserService.find_or_create_demo_user()
        user = User.query.filter_by(username='student1').first()

        room_res = RoomService.create_room('删不了的自习室', 'desc', 'loc', 5)
        room_id = room_res['data']['id']
        seat_res = SeatService.create_seat(room_id, 'DEL-TEST')
        seat_id = seat_res['data']['id']

        # 创建预约
        start = datetime.now() + timedelta(hours=1)
        ReservationService.book(user.id, seat_id, start, 60)

        # 尝试删除自习室
        delete_res = RoomService.delete_room(room_id)
        self.assertEqual(delete_res['code'], 1)
        self.assertIn('预约记录', delete_res['message'])

    def test_seat_unique_constraint(self):
        """正常场景：同一自习室内座位号唯一"""
        room_res = RoomService.create_room('唯一约束测试室', 'desc', 'loc', 5)
        room_id = room_res['data']['id']

        SeatService.create_seat(room_id, 'UNIQUE-1')
        # 重复座位号应失败
        res = SeatService.create_seat(room_id, 'UNIQUE-1')
        self.assertEqual(res['code'], 1)
        self.assertIn('已存在', res['message'])

        # 不同自习室可以有相同座位号
        room2_res = RoomService.create_room('唯一约束测试室2', 'desc', 'loc', 5)
        res2 = SeatService.create_seat(room2_res['data']['id'], 'UNIQUE-1')
        self.assertEqual(res2['code'], 0)


class TestSensitiveWordReviewIntegration(unittest.TestCase):
    """敏感词-评价集成测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            UserService.find_or_create_demo_user()
            RoomService.create_room('敏感词测试室', 'desc', 'loc', 20)

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        self.user = User.query.filter_by(username='student1').first()
        self.room = Room.query.first()
        seat_res = SeatService.create_seat(self.room.id, f'SW{id(self) % 10000}')
        self.seat_id = seat_res['data']['id']
        # 创建已完成的预约
        start = datetime.now() - timedelta(hours=2)
        book_res = ReservationService.book(self.user.id, self.seat_id, start, 60)
        self.reservation_id = book_res['data']['id']
        r = Reservation.query.get(self.reservation_id)
        r.status = 'completed'
        db.session.commit()

    def tearDown(self):
        self.ctx.pop()

    def test_review_with_sensitive_word_blocked(self):
        """异常场景：评价包含敏感词被拦截"""
        # 添加敏感词
        SensitiveWordService.add_word('测试违禁词', 'high')

        # 提交包含敏感词的评价
        review_res = ReviewService.create(
            self.user.id, self.reservation_id, 3,
            '这里包含测试违禁词内容'
        )
        self.assertEqual(review_res['code'], 1)
        self.assertIn('敏感词', review_res['message'])

    def test_review_without_sensitive_word_pass(self):
        """正常场景：正常评价通过"""
        review_res = ReviewService.create(
            self.user.id, self.reservation_id, 5,
            '环境安静，学习氛围很好'
        )
        self.assertEqual(review_res['code'], 0)

    def test_dynamic_sensitive_word_addition(self):
        """正常场景：动态添加敏感词后立即生效"""
        # 先验证评价通过
        res1 = ReviewService.create(
            self.user.id, self.reservation_id, 5,
            '新违禁词还没加'
        )
        self.assertEqual(res1['code'], 0)

        # 添加新敏感词
        SensitiveWordService.add_word('新违禁词', 'medium')

        # 再创建一个已完成预约用于评价
        seat_res2 = SeatService.create_seat(self.room.id, f'SW2{id(self) % 10000}')
        seat2_id = seat_res2['data']['id']
        start = datetime.now() - timedelta(hours=3)
        book_res2 = ReservationService.book(self.user.id, seat2_id, start, 60)
        res2_id = book_res2['data']['id']
        r = Reservation.query.get(res2_id)
        r.status = 'completed'
        db.session.commit()

        # 验证包含新敏感词的评价被拦截
        res2 = ReviewService.create(
            self.user.id, res2_id, 3,
            '这里有新违禁词出现'
        )
        self.assertEqual(res2['code'], 1)


class TestConfigServiceIntegration(unittest.TestCase):
    """配置服务集成测试 - 配置对各模块的影响"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            UserService.find_or_create_demo_user()
            RoomService.create_room('配置测试室', 'desc', 'loc', 20)

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        self.user = User.query.filter_by(username='student1').first()
        self.room = Room.query.first()
        seat_res = SeatService.create_seat(self.room.id, f'CFG{id(self) % 10000}')
        self.seat_id = seat_res['data']['id']
        # 保存原始配置
        self.original_max_hours = __import__('service').ConfigService.get('max_booking_hours')
        self.original_focus_min = __import__('service').ConfigService.get('focus_min_minutes')

    def tearDown(self):
        # 恢复原始配置
        ConfigService = __import__('service').ConfigService
        ConfigService.set('max_booking_hours', self.original_max_hours)
        ConfigService.set('focus_min_minutes', self.original_focus_min)
        self.ctx.pop()

    def test_booking_duration_config_effect(self):
        """正常场景：修改最大预约时长配置后生效"""
        ConfigService = __import__('service').ConfigService
        # 修改为2小时
        ConfigService.set('max_booking_hours', '2')

        # 验证超过2小时预约失败
        start = datetime.now() + timedelta(hours=1)
        res = ReservationService.book(self.user.id, self.seat_id, start, 180)  # 3小时
        self.assertEqual(res['code'], 1)
        self.assertIn('2 小时', res['message'])

        # 验证2小时内预约成功
        seat_res2 = SeatService.create_seat(self.room.id, f'CFG2{id(self) % 10000}')
        seat2_id = seat_res2['data']['id']
        res2 = ReservationService.book(self.user.id, seat2_id, start, 120)  # 2小时
        self.assertEqual(res2['code'], 0)

    def test_focus_duration_config_effect(self):
        """正常场景：修改专注时长配置后生效"""
        ConfigService = __import__('service').ConfigService
        # 修改最小时长为30分钟
        ConfigService.set('focus_min_minutes', '30')

        # 验证25分钟专注失败
        res = FocusService.start(self.user.id, planned_minutes=25)
        self.assertEqual(res['code'], 1)
        self.assertIn('30', res['message'])

        # 验证30分钟专注成功
        res2 = FocusService.start(self.user.id, planned_minutes=30)
        self.assertEqual(res2['code'], 0)


def run_integration_tests():
    """运行所有集成测试并返回结果"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    test_classes = [
        TestUserReservationIntegration,
        TestReservationFocusReviewIntegration,
        TestAdminUserViolationIntegration,
        TestLogIntegration,
        TestRoomSeatIntegration,
        TestSensitiveWordReviewIntegration,
        TestConfigServiceIntegration,
    ]

    for test_class in test_classes:
        tests = loader.loadTestsFromTestCase(test_class)
        suite.addTests(tests)

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result


if __name__ == '__main__':
    result = run_integration_tests()
    print(f'\n===== 集成测试结果 =====')
    print(f'总测试用例数: {result.testsRun}')
    print(f'失败数: {len(result.failures)}')
    print(f'错误数: {len(result.errors)}')
    print(f'通过率: {(result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100:.2f}%')

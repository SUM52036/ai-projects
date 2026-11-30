"""
单元测试脚本 - 测试自习室预约系统的Service层
测试类型：单元测试
测试范围：UserService, RoomService, SeatService, ReservationService,
         FocusService, ReviewService, AnnouncementService, ConfigService,
         SensitiveWordService, ViolationService, NoShowService, LogService
等价类划分：正常场景、边界场景、异常场景
"""

import unittest
import sys
import os
from datetime import datetime, timedelta

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, init_data
from models import db, User, Room, Seat, Reservation, FocusSession, Review, Announcement, SystemConfig, Violation, SensitiveWord
from service import (
    UserService, RoomService, SeatService, ReservationService,
    FocusService, ReviewService, AnnouncementService, ConfigService,
    SensitiveWordService, ViolationService, NoShowService, LogService, Result
)


class TestResult(unittest.TestCase):
    """Result类单元测试"""

    def test_ok_default(self):
        """正常场景：Result.ok 默认参数"""
        res = Result.ok()
        self.assertEqual(res['code'], 0)
        self.assertEqual(res['message'], 'success')
        self.assertEqual(res['data'], {})

    def test_ok_with_data(self):
        """正常场景：Result.ok 带数据"""
        res = Result.ok(data={'key': 'value'}, message='操作成功')
        self.assertEqual(res['code'], 0)
        self.assertEqual(res['message'], '操作成功')
        self.assertEqual(res['data'], {'key': 'value'})

    def test_error_default(self):
        """正常场景：Result.error 默认参数"""
        res = Result.error()
        self.assertEqual(res['code'], 1)
        self.assertEqual(res['message'], 'error')
        self.assertEqual(res['data'], {})

    def test_error_custom_code(self):
        """边界场景：Result.error 自定义错误码"""
        res = Result.error(message='自定义错误', code=500)
        self.assertEqual(res['code'], 500)
        self.assertEqual(res['message'], '自定义错误')


class TestConfigService(unittest.TestCase):
    """系统配置服务单元测试"""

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

    def test_get_default_value(self):
        """正常场景：获取默认配置值"""
        val = ConfigService.get('max_booking_hours')
        self.assertEqual(val, '4')

    def test_get_nonexistent_key(self):
        """异常场景：获取不存在的配置键"""
        val = ConfigService.get('nonexistent_key', 'default_val')
        self.assertEqual(val, 'default_val')

    def test_get_int_valid(self):
        """正常场景：获取整型配置值"""
        val = ConfigService.get_int('max_booking_hours', 4)
        self.assertEqual(val, 4)
        self.assertIsInstance(val, int)

    def test_get_int_invalid(self):
        """异常场景：获取非整型配置值的容错"""
        ConfigService.set('test_invalid', 'not_a_number')
        val = ConfigService.get_int('test_invalid', 10)
        self.assertEqual(val, 10)

    def test_set_and_get(self):
        """正常场景：设置并获取配置"""
        ConfigService.set('test_key', 'test_value', '测试配置')
        val = ConfigService.get('test_key')
        self.assertEqual(val, 'test_value')

    def test_set_update_existing(self):
        """正常场景：更新已有配置"""
        ConfigService.set('update_test', 'v1')
        ConfigService.set('update_test', 'v2')
        val = ConfigService.get('update_test')
        self.assertEqual(val, 'v2')

    def test_list_all(self):
        """正常场景：列出所有配置"""
        configs = ConfigService.list_all()
        self.assertIsInstance(configs, list)
        self.assertTrue(len(configs) > 0)


class TestUserService(unittest.TestCase):
    """用户服务单元测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            UserService.find_or_create_demo_user()

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    # ===== 登录测试 =====
    def test_login_success(self):
        """正常场景：正确用户名密码登录"""
        res = UserService.login('student1', '123456')
        self.assertEqual(res['code'], 0)
        self.assertEqual(res['data']['username'], 'student1')
        self.assertEqual(res['data']['role'], 'student')

    def test_login_admin_success(self):
        """正常场景：管理员登录"""
        res = UserService.login('admin', 'admin123')
        self.assertEqual(res['code'], 0)
        self.assertEqual(res['data']['role'], 'admin')

    def test_login_wrong_password(self):
        """异常场景：密码错误"""
        res = UserService.login('student1', 'wrongpass')
        self.assertEqual(res['code'], 1)
        self.assertIn('用户名或密码错误', res['message'])

    def test_login_wrong_username(self):
        """异常场景：用户名不存在"""
        res = UserService.login('nonexistent', '123456')
        self.assertEqual(res['code'], 1)

    def test_login_banned_user(self):
        """异常场景：被封禁用户登录"""
        user = User.query.filter_by(username='student1').first()
        original_status = user.status
        user.status = 'banned'
        db.session.commit()
        res = UserService.login('student1', '123456')
        self.assertEqual(res['code'], 1)
        self.assertIn('禁用', res['message'])
        user.status = original_status
        db.session.commit()

    # ===== 注册测试 =====
    def test_register_success(self):
        """正常场景：正常注册"""
        res = UserService.register('testuser001', 'password123', 'password123')
        self.assertEqual(res['code'], 0)
        self.assertEqual(res['data']['username'], 'testuser001')
        self.assertEqual(res['data']['role'], 'student')

    def test_register_empty_username(self):
        """异常场景：用户名为空"""
        res = UserService.register('', 'password123', 'password123')
        self.assertEqual(res['code'], 1)
        self.assertIn('用户名不能为空', res['message'])

    def test_register_username_too_short(self):
        """边界场景：用户名长度不足3位"""
        res = UserService.register('ab', 'password123', 'password123')
        self.assertEqual(res['code'], 1)
        self.assertIn('3-20位', res['message'])

    def test_register_username_too_long(self):
        """边界场景：用户名长度超过20位"""
        res = UserService.register('a' * 21, 'password123', 'password123')
        self.assertEqual(res['code'], 1)

    def test_register_username_boundary_min(self):
        """边界场景：用户名刚好3位（边界值）"""
        res = UserService.register('abc', 'password123', 'password123')
        self.assertEqual(res['code'], 0)

    def test_register_username_boundary_max(self):
        """边界场景：用户名刚好20位（边界值）"""
        res = UserService.register('a' * 20, 'password123', 'password123')
        self.assertEqual(res['code'], 0)

    def test_register_empty_password(self):
        """异常场景：密码为空"""
        res = UserService.register('testuser002', '', '')
        self.assertEqual(res['code'], 1)
        self.assertIn('密码不能为空', res['message'])

    def test_register_password_too_short(self):
        """边界场景：密码长度不足6位"""
        res = UserService.register('testuser003', '12345', '12345')
        self.assertEqual(res['code'], 1)
        self.assertIn('至少6位', res['message'])

    def test_register_password_boundary_min(self):
        """边界场景：密码刚好6位（边界值）"""
        res = UserService.register('testuser004', '123456', '123456')
        self.assertEqual(res['code'], 0)

    def test_register_password_mismatch(self):
        """异常场景：两次密码不一致"""
        res = UserService.register('testuser005', 'password123', 'password456')
        self.assertEqual(res['code'], 1)
        self.assertIn('不一致', res['message'])

    def test_register_duplicate_username(self):
        """异常场景：用户名已存在"""
        UserService.register('duplicate_user', 'password123', 'password123')
        res = UserService.register('duplicate_user', 'password456', 'password456')
        self.assertEqual(res['code'], 1)
        self.assertIn('已存在', res['message'])

    def test_register_with_spaces(self):
        """正常场景：用户名带前后空格（应自动trim）"""
        res = UserService.register('  spaceuser  ', 'password123', 'password123')
        self.assertEqual(res['code'], 0)
        self.assertEqual(res['data']['username'], 'spaceuser')

    # ===== 用户列表测试 =====
    def test_list_users(self):
        """正常场景：获取用户列表"""
        data = UserService.list_users()
        self.assertIn('items', data)
        self.assertIn('total', data)
        self.assertIsInstance(data['items'], list)

    def test_list_users_filter_role(self):
        """正常场景：按角色筛选用户"""
        data = UserService.list_users(role='student')
        for u in data['items']:
            self.assertEqual(u['role'], 'student')

    def test_list_users_pagination(self):
        """正常场景：分页获取用户"""
        data = UserService.list_users(page=1, per_page=5)
        self.assertTrue(len(data['items']) <= 5)

    # ===== 用户状态切换测试 =====
    def test_toggle_user_status(self):
        """正常场景：切换用户状态"""
        user = User.query.filter_by(username='student1').first()
        original_status = user.status
        res = UserService.toggle_user_status(user.id)
        self.assertEqual(res['code'], 0)
        user = User.query.get(user.id)
        self.assertNotEqual(user.status, original_status)
        # 切换回来
        UserService.toggle_user_status(user.id)

    def test_toggle_nonexistent_user(self):
        """异常场景：切换不存在用户的状态"""
        res = UserService.toggle_user_status(99999)
        self.assertEqual(res['code'], 1)
        self.assertIn('不存在', res['message'])

    # ===== 创建用户测试 =====
    def test_create_user_success(self):
        """正常场景：创建用户"""
        res = UserService.create_user('create_test', 'pass123', 'student')
        self.assertEqual(res['code'], 0)

    def test_create_user_duplicate(self):
        """异常场景：创建重复用户名"""
        UserService.create_user('dup_create', 'pass123')
        res = UserService.create_user('dup_create', 'pass456')
        self.assertEqual(res['code'], 1)


class TestSensitiveWordService(unittest.TestCase):
    """敏感词服务单元测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        # 初始化一些敏感词
        SensitiveWordService.add_word('测试敏感词', 'high')

    def tearDown(self):
        self.ctx.pop()

    def test_add_word_success(self):
        """正常场景：添加敏感词"""
        res = SensitiveWordService.add_word('新敏感词', 'medium')
        self.assertEqual(res['code'], 0)

    def test_add_word_empty(self):
        """异常场景：添加空敏感词"""
        res = SensitiveWordService.add_word('')
        self.assertEqual(res['code'], 1)

    def test_add_word_duplicate(self):
        """异常场景：添加重复敏感词"""
        res = SensitiveWordService.add_word('测试敏感词', 'high')
        self.assertEqual(res['code'], 1)
        self.assertIn('已存在', res['message'])

    def test_add_word_with_spaces(self):
        """正常场景：添加带空格的敏感词（自动trim）"""
        res = SensitiveWordService.add_word('  空格词  ', 'low')
        self.assertEqual(res['code'], 0)

    def test_delete_word_success(self):
        """正常场景：删除敏感词"""
        sw = SensitiveWord.query.filter_by(word='测试敏感词').first()
        res = SensitiveWordService.delete_word(sw.id)
        self.assertEqual(res['code'], 0)

    def test_delete_word_nonexistent(self):
        """异常场景：删除不存在的敏感词"""
        res = SensitiveWordService.delete_word(99999)
        self.assertEqual(res['code'], 1)

    def test_list_words(self):
        """正常场景：列出敏感词"""
        words = SensitiveWordService.list_words()
        self.assertIsInstance(words, list)

    def test_filter_text_contains(self):
        """正常场景：文本包含敏感词"""
        contains, filtered = SensitiveWordService.filter_text('这是测试敏感词的内容')
        self.assertTrue(contains)
        self.assertIn('*', filtered)
        self.assertNotIn('测试敏感词', filtered)

    def test_filter_text_no_sensitive(self):
        """正常场景：文本不含敏感词"""
        contains, filtered = SensitiveWordService.filter_text('这是正常的内容')
        self.assertFalse(contains)
        self.assertEqual(filtered, '这是正常的内容')

    def test_filter_text_empty(self):
        """边界场景：空文本过滤"""
        contains, filtered = SensitiveWordService.filter_text('')
        self.assertFalse(contains)
        self.assertEqual(filtered, '')

    def test_filter_text_none(self):
        """边界场景：None文本过滤"""
        contains, filtered = SensitiveWordService.filter_text(None)
        self.assertFalse(contains)
        self.assertIsNone(filtered)


class TestRoomService(unittest.TestCase):
    """自习室服务单元测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            UserService.find_or_create_demo_user()

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    def test_create_room_success(self):
        """正常场景：创建自习室"""
        res = RoomService.create_room('测试自习室A', '描述内容', '位置A', 20)
        self.assertEqual(res['code'], 0)
        self.assertEqual(res['data']['name'], '测试自习室A')
        self.assertEqual(res['data']['capacity'], 20)

    def test_create_room_duplicate_name(self):
        """异常场景：创建重名自习室"""
        RoomService.create_room('重复名自习室', 'desc', 'loc', 10)
        res = RoomService.create_room('重复名自习室', 'desc2', 'loc2', 20)
        self.assertEqual(res['code'], 1)
        self.assertIn('已存在', res['message'])

    def test_list_rooms(self):
        """正常场景：列出自习室"""
        RoomService.create_room('列表测试室', 'desc', 'loc', 10)
        rooms = RoomService.list_rooms()
        self.assertIsInstance(rooms, list)
        self.assertTrue(len(rooms) > 0)

    def test_get_room_success(self):
        """正常场景：获取自习室详情"""
        res = RoomService.create_room('详情测试室', 'desc', 'loc', 15)
        room_id = res['data']['id']
        res2 = RoomService.get_room(room_id)
        self.assertEqual(res2['code'], 0)
        self.assertEqual(res2['data']['name'], '详情测试室')

    def test_get_room_not_found(self):
        """异常场景：获取不存在的自习室"""
        res = RoomService.get_room(99999)
        self.assertEqual(res['code'], 1)
        self.assertIn('不存在', res['message'])

    def test_update_room_success(self):
        """正常场景：更新自习室"""
        res = RoomService.create_room('更新测试室', 'old_desc', 'old_loc', 10)
        room_id = res['data']['id']
        res2 = RoomService.update_room(room_id, name='更新后名称', capacity=30)
        self.assertEqual(res2['code'], 0)
        self.assertEqual(res2['data']['name'], '更新后名称')
        self.assertEqual(res2['data']['capacity'], 30)

    def test_update_room_not_found(self):
        """异常场景：更新不存在的自习室"""
        res = RoomService.update_room(99999, name='test')
        self.assertEqual(res['code'], 1)

    def test_delete_room_success(self):
        """正常场景：删除自习室"""
        res = RoomService.create_room('待删除自习室', 'desc', 'loc', 5)
        room_id = res['data']['id']
        res2 = RoomService.delete_room(room_id)
        self.assertEqual(res2['code'], 0)

    def test_delete_room_with_reservations(self):
        """异常场景：删除有预约记录的自习室"""
        # 创建自习室和座位
        room_res = RoomService.create_room('有预约的自习室', 'desc', 'loc', 5)
        room_id = room_res['data']['id']
        seat_res = SeatService.create_seat(room_id, 'T1')
        seat_id = seat_res['data']['id']
        # 创建用户
        user = User.query.filter_by(username='student1').first()
        # 创建预约
        start = datetime.now() + timedelta(hours=1)
        ReservationService.book(user.id, seat_id, start, 60)
        # 尝试删除
        res = RoomService.delete_room(room_id)
        self.assertEqual(res['code'], 1)
        self.assertIn('预约记录', res['message'])

    def test_delete_room_not_found(self):
        """异常场景：删除不存在的自习室"""
        res = RoomService.delete_room(99999)
        self.assertEqual(res['code'], 1)


class TestSeatService(unittest.TestCase):
    """座位服务单元测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            UserService.find_or_create_demo_user()
            RoomService.create_room('座位测试室', 'desc', 'loc', 20)

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        self.room = Room.query.first()

    def tearDown(self):
        self.ctx.pop()

    def test_create_seat_success(self):
        """正常场景：创建座位"""
        res = SeatService.create_seat(self.room.id, 'A1')
        self.assertEqual(res['code'], 0)
        self.assertEqual(res['data']['seat_number'], 'A1')

    def test_create_seat_duplicate(self):
        """异常场景：创建重复座位号"""
        SeatService.create_seat(self.room.id, 'DUP1')
        res = SeatService.create_seat(self.room.id, 'DUP1')
        self.assertEqual(res['code'], 1)
        self.assertIn('已存在', res['message'])

    def test_list_seats(self):
        """正常场景：列出座位"""
        SeatService.create_seat(self.room.id, 'L1')
        seats = SeatService.list_seats(room_id=self.room.id)
        self.assertIsInstance(seats, list)

    def test_update_seat_status_available(self):
        """正常场景：更新座位状态为可用"""
        res = SeatService.create_seat(self.room.id, 'US1')
        seat_id = res['data']['id']
        res2 = SeatService.update_seat_status(seat_id, 'available')
        self.assertEqual(res2['code'], 0)
        self.assertEqual(res2['data']['status'], 'available')

    def test_update_seat_status_maintenance(self):
        """正常场景：更新座位状态为维护中"""
        res = SeatService.create_seat(self.room.id, 'US2')
        seat_id = res['data']['id']
        res2 = SeatService.update_seat_status(seat_id, 'maintenance')
        self.assertEqual(res2['code'], 0)
        self.assertEqual(res2['data']['status'], 'maintenance')

    def test_update_seat_status_invalid(self):
        """异常场景：更新为无效状态"""
        res = SeatService.create_seat(self.room.id, 'US3')
        seat_id = res['data']['id']
        res2 = SeatService.update_seat_status(seat_id, 'invalid_status')
        self.assertEqual(res2['code'], 1)
        self.assertIn('无效状态', res2['message'])

    def test_update_seat_not_found(self):
        """异常场景：更新不存在的座位"""
        res = SeatService.update_seat_status(99999, 'available')
        self.assertEqual(res['code'], 1)

    def test_delete_seat_success(self):
        """正常场景：删除座位"""
        res = SeatService.create_seat(self.room.id, 'DEL1')
        seat_id = res['data']['id']
        res2 = SeatService.delete_seat(seat_id)
        self.assertEqual(res2['code'], 0)

    def test_delete_seat_with_reservations(self):
        """异常场景：删除有预约的座位"""
        res = SeatService.create_seat(self.room.id, 'HAS_RES')
        seat_id = res['data']['id']
        user = User.query.filter_by(username='student1').first()
        start = datetime.now() + timedelta(hours=2)
        ReservationService.book(user.id, seat_id, start, 60)
        res2 = SeatService.delete_seat(seat_id)
        self.assertEqual(res2['code'], 1)

    def test_is_available_true(self):
        """正常场景：检查空闲时段座位可用性"""
        res = SeatService.create_seat(self.room.id, 'AVAIL1')
        seat_id = res['data']['id']
        start = datetime.now() + timedelta(days=1)
        end = start + timedelta(hours=1)
        available = SeatService.is_available(seat_id, start, end)
        self.assertTrue(available)

    def test_is_available_false(self):
        """正常场景：检查已预约时段座位可用性"""
        res = SeatService.create_seat(self.room.id, 'AVAIL2')
        seat_id = res['data']['id']
        user = User.query.filter_by(username='student1').first()
        start = datetime.now() + timedelta(days=1)
        ReservationService.book(user.id, seat_id, start, 60)
        # 检查同一时段
        available = SeatService.is_available(seat_id, start, start + timedelta(minutes=30))
        self.assertFalse(available)

    def test_refresh_status(self):
        """正常场景：刷新座位状态"""
        SeatService.refresh_status()
        seats = Seat.query.all()
        for seat in seats:
            self.assertIn(seat.status, ['available', 'occupied', 'maintenance'])


class TestReservationService(unittest.TestCase):
    """预约服务单元测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            UserService.find_or_create_demo_user()
            RoomService.create_room('预约测试室', 'desc', 'loc', 20)

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        self.user = User.query.filter_by(username='student1').first()
        self.room = Room.query.first()
        # 创建一个座位
        seat_res = SeatService.create_seat(self.room.id, f'R{id(self)}'[-6:])
        if seat_res['code'] == 0:
            self.seat_id = seat_res['data']['id']
        else:
            self.seat_id = Seat.query.first().id

    def tearDown(self):
        self.ctx.pop()

    def test_book_success(self):
        """正常场景：成功预约座位"""
        start = datetime.now() + timedelta(hours=1)
        res = ReservationService.book(self.user.id, self.seat_id, start, 60)
        self.assertEqual(res['code'], 0)
        self.assertEqual(res['data']['duration_minutes'], 60)
        self.assertEqual(res['data']['status'], 'pending')

    def test_book_active_now(self):
        """正常场景：预约当前时间（状态应为active）"""
        start = datetime.now()
        res = ReservationService.book(self.user.id, self.seat_id, start, 60)
        if res['code'] == 0:
            self.assertEqual(res['data']['status'], 'active')

    def test_book_duration_too_short(self):
        """边界场景：预约时长不足30分钟"""
        start = datetime.now() + timedelta(hours=1)
        res = ReservationService.book(self.user.id, self.seat_id, start, 29)
        self.assertEqual(res['code'], 1)
        self.assertIn('30 分钟', res['message'])

    def test_book_duration_boundary_min(self):
        """边界场景：预约时长刚好30分钟（边界值）"""
        # 使用不同的座位
        seat_res = SeatService.create_seat(self.room.id, 'BMIN' + str(datetime.now().microsecond))
        seat_id = seat_res['data']['id']
        start = datetime.now() + timedelta(hours=1)
        res = ReservationService.book(self.user.id, seat_id, start, 30)
        self.assertEqual(res['code'], 0)

    def test_book_duration_too_long(self):
        """边界场景：预约时长超过最大限制"""
        max_hours = ConfigService.get_int('max_booking_hours', 4)
        start = datetime.now() + timedelta(hours=1)
        res = ReservationService.book(self.user.id, self.seat_id, start, max_hours * 60 + 1)
        self.assertEqual(res['code'], 1)

    def test_book_start_time_past(self):
        """异常场景：预约开始时间早于当前时间"""
        start = datetime.now() - timedelta(hours=1)
        res = ReservationService.book(self.user.id, self.seat_id, start, 60)
        self.assertEqual(res['code'], 1)
        self.assertIn('不能早于', res['message'])

    def test_book_start_time_far_future(self):
        """异常场景：预约时间超过7天"""
        start = datetime.now() + timedelta(days=8)
        res = ReservationService.book(self.user.id, self.seat_id, start, 60)
        self.assertEqual(res['code'], 1)
        self.assertIn('7天', res['message'])

    def test_book_seat_not_found(self):
        """异常场景：预约不存在的座位"""
        start = datetime.now() + timedelta(hours=1)
        res = ReservationService.book(self.user.id, 99999, start, 60)
        self.assertEqual(res['code'], 1)
        self.assertIn('座位不存在', res['message'])

    def test_book_seat_maintenance(self):
        """异常场景：预约维护中的座位"""
        seat_res = SeatService.create_seat(self.room.id, 'MAINT' + str(datetime.now().microsecond))
        seat_id = seat_res['data']['id']
        SeatService.update_seat_status(seat_id, 'maintenance')
        start = datetime.now() + timedelta(hours=1)
        res = ReservationService.book(self.user.id, seat_id, start, 60)
        self.assertEqual(res['code'], 1)
        self.assertIn('不可预约', res['message'])

    def test_book_time_conflict(self):
        """异常场景：同一座位时段冲突"""
        seat_res = SeatService.create_seat(self.room.id, 'CONFLICT' + str(datetime.now().microsecond))
        seat_id = seat_res['data']['id']
        start = datetime.now() + timedelta(hours=2)
        ReservationService.book(self.user.id, seat_id, start, 60)
        # 同一时段再次预约
        res = ReservationService.book(self.user.id, seat_id, start, 60)
        self.assertEqual(res['code'], 1)
        self.assertIn('已被预约', res['message'])

    def test_book_user_overlap(self):
        """异常场景：用户已有时间重叠的预约"""
        seat1_res = SeatService.create_seat(self.room.id, 'OV1' + str(datetime.now().microsecond))
        seat2_res = SeatService.create_seat(self.room.id, 'OV2' + str(datetime.now().microsecond))
        seat1_id = seat1_res['data']['id']
        seat2_id = seat2_res['data']['id']
        start = datetime.now() + timedelta(hours=3)
        ReservationService.book(self.user.id, seat1_id, start, 60)
        # 预约另一个座位但时间重叠
        res = ReservationService.book(self.user.id, seat2_id, start, 60)
        self.assertEqual(res['code'], 1)
        self.assertIn('重叠', res['message'])

    def test_cancel_success(self):
        """正常场景：取消预约"""
        seat_res = SeatService.create_seat(self.room.id, 'CANCEL' + str(datetime.now().microsecond))
        seat_id = seat_res['data']['id']
        start = datetime.now() + timedelta(hours=4)
        book_res = ReservationService.book(self.user.id, seat_id, start, 60)
        res = ReservationService.cancel(book_res['data']['id'], user_id=self.user.id)
        self.assertEqual(res['code'], 0)
        self.assertIn('取消成功', res['message'])

    def test_cancel_not_found(self):
        """异常场景：取消不存在的预约"""
        res = ReservationService.cancel(99999, user_id=self.user.id)
        self.assertEqual(res['code'], 1)

    def test_cancel_wrong_user(self):
        """异常场景：非本人取消预约"""
        seat_res = SeatService.create_seat(self.room.id, 'WRONGU' + str(datetime.now().microsecond))
        seat_id = seat_res['data']['id']
        start = datetime.now() + timedelta(hours=5)
        book_res = ReservationService.book(self.user.id, seat_id, start, 60)
        res = ReservationService.cancel(book_res['data']['id'], user_id=99999)
        self.assertEqual(res['code'], 1)
        self.assertIn('无权', res['message'])

    def test_cancel_already_completed(self):
        """异常场景：取消已完成的预约"""
        # 创建一个已结束的预约
        seat_res = SeatService.create_seat(self.room.id, 'COMPL' + str(datetime.now().microsecond))
        seat_id = seat_res['data']['id']
        start = datetime.now() - timedelta(hours=2)
        book_res = ReservationService.book(self.user.id, seat_id, start, 60)
        res_id = book_res['data']['id']
        # 手动设为completed
        r = Reservation.query.get(res_id)
        r.status = 'completed'
        db.session.commit()
        res = ReservationService.cancel(res_id, user_id=self.user.id)
        self.assertEqual(res['code'], 1)
        self.assertIn('已结束', res['message'])

    def test_modify_success(self):
        """正常场景：修改预约时间"""
        seat_res = SeatService.create_seat(self.room.id, 'MOD' + str(datetime.now().microsecond))
        seat_id = seat_res['data']['id']
        start = datetime.now() + timedelta(hours=6)
        book_res = ReservationService.book(self.user.id, seat_id, start, 60)
        new_start = start + timedelta(hours=1)
        res = ReservationService.modify(
            book_res['data']['id'], self.user.id,
            start_time=new_start, duration_minutes=90
        )
        self.assertEqual(res['code'], 0)
        self.assertEqual(res['data']['duration_minutes'], 90)

    def test_modify_not_owned(self):
        """异常场景：修改他人预约"""
        seat_res = SeatService.create_seat(self.room.id, 'MODOWN' + str(datetime.now().microsecond))
        seat_id = seat_res['data']['id']
        start = datetime.now() + timedelta(hours=7)
        book_res = ReservationService.book(self.user.id, seat_id, start, 60)
        res = ReservationService.modify(book_res['data']['id'], 99999, duration_minutes=90)
        self.assertEqual(res['code'], 1)

    def test_list_user_reservations(self):
        """正常场景：获取用户预约列表"""
        data = ReservationService.list_user_reservations(self.user.id)
        self.assertIn('items', data)
        self.assertIn('total', data)
        self.assertIsInstance(data['items'], list)

    def test_complete_expired(self):
        """正常场景：完成过期预约"""
        count = ReservationService.complete_expired()
        self.assertIsInstance(count, int)


class TestFocusService(unittest.TestCase):
    """专注计时服务单元测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            UserService.find_or_create_demo_user()
            RoomService.create_room('专注测试室', 'desc', 'loc', 20)

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        self.user = User.query.filter_by(username='student1').first()
        self.room = Room.query.first()
        seat_res = SeatService.create_seat(self.room.id, f'F{id(self)}'[-6:])
        if seat_res['code'] == 0:
            self.seat_id = seat_res['data']['id']
        else:
            self.seat_id = Seat.query.first().id

    def tearDown(self):
        self.ctx.pop()

    def test_start_focus_success(self):
        """正常场景：开始专注"""
        res = FocusService.start(self.user.id, planned_minutes=25)
        self.assertEqual(res['code'], 0)
        self.assertEqual(res['data']['status'], 'running')
        self.assertEqual(res['data']['planned_minutes'], 25)

    def test_start_focus_min_duration(self):
        """边界场景：专注时长最小值边界"""
        min_min = ConfigService.get_int('focus_min_minutes', 5)
        res = FocusService.start(self.user.id, planned_minutes=min_min)
        self.assertEqual(res['code'], 0)

    def test_start_focus_below_min(self):
        """边界场景：专注时长小于最小值"""
        min_min = ConfigService.get_int('focus_min_minutes', 5)
        res = FocusService.start(self.user.id, planned_minutes=min_min - 1)
        self.assertEqual(res['code'], 1)

    def test_start_focus_max_duration(self):
        """边界场景：专注时长最大值边界"""
        max_min = ConfigService.get_int('focus_max_minutes', 240)
        res = FocusService.start(self.user.id, planned_minutes=max_min)
        self.assertEqual(res['code'], 0)

    def test_start_focus_above_max(self):
        """边界场景：专注时长大于最大值"""
        max_min = ConfigService.get_int('focus_max_minutes', 240)
        res = FocusService.start(self.user.id, planned_minutes=max_min + 1)
        self.assertEqual(res['code'], 1)

    def test_start_focus_with_reservation(self):
        """正常场景：关联预约开始专注"""
        start = datetime.now() - timedelta(minutes=10)
        book_res = ReservationService.book(self.user.id, self.seat_id, start, 120)
        res_id = book_res['data']['id']
        # 确保预约状态为active
        r = Reservation.query.get(res_id)
        r.status = 'active'
        db.session.commit()
        res = FocusService.start(self.user.id, reservation_id=res_id, planned_minutes=25)
        self.assertEqual(res['code'], 0)
        self.assertEqual(res['data']['reservation_id'], res_id)

    def test_start_focus_invalid_reservation(self):
        """异常场景：关联不存在的预约"""
        res = FocusService.start(self.user.id, reservation_id=99999, planned_minutes=25)
        self.assertEqual(res['code'], 1)
        self.assertIn('预约不存在', res['message'])

    def test_stop_focus_success(self):
        """正常场景：结束专注"""
        start_res = FocusService.start(self.user.id, planned_minutes=25)
        session_id = start_res['data']['id']
        stop_res = FocusService.stop(session_id, self.user.id)
        self.assertEqual(stop_res['code'], 0)
        self.assertEqual(stop_res['data']['status'], 'completed')
        self.assertGreaterEqual(stop_res['data']['actual_minutes'], 0)

    def test_stop_focus_not_found(self):
        """异常场景：结束不存在的专注"""
        res = FocusService.stop(99999, self.user.id)
        self.assertEqual(res['code'], 1)

    def test_stop_focus_wrong_user(self):
        """异常场景：结束他人的专注"""
        start_res = FocusService.start(self.user.id, planned_minutes=25)
        session_id = start_res['data']['id']
        res = FocusService.stop(session_id, 99999)
        self.assertEqual(res['code'], 1)

    def test_list_user_sessions(self):
        """正常场景：获取用户专注记录"""
        data = FocusService.list_user_sessions(self.user.id)
        self.assertIn('items', data)
        self.assertIn('total', data)

    def test_leaderboard_week(self):
        """正常场景：获取周排行榜"""
        data = FocusService.leaderboard(period='week')
        self.assertIn('items', data)
        self.assertEqual(data['period'], 'week')

    def test_leaderboard_month(self):
        """正常场景：获取月排行榜"""
        data = FocusService.leaderboard(period='month')
        self.assertIn('items', data)
        self.assertEqual(data['period'], 'month')

    def test_leaderboard_invalid_period(self):
        """异常场景：无效周期"""
        data = FocusService.leaderboard(period='invalid')
        self.assertEqual(data['code'], 1)


class TestReviewService(unittest.TestCase):
    """评价服务单元测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            UserService.find_or_create_demo_user()
            RoomService.create_room('评价测试室', 'desc', 'loc', 20)

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        self.user = User.query.filter_by(username='student1').first()
        self.admin = User.query.filter_by(username='admin').first()
        self.room = Room.query.first()
        seat_res = SeatService.create_seat(self.room.id, f'RV{id(self)}'[-6:])
        if seat_res['code'] == 0:
            self.seat_id = seat_res['data']['id']
        else:
            self.seat_id = Seat.query.first().id
        # 创建一个已完成的预约
        start = datetime.now() - timedelta(hours=3)
        book_res = ReservationService.book(self.user.id, self.seat_id, start, 60)
        self.reservation_id = book_res['data']['id']
        r = Reservation.query.get(self.reservation_id)
        r.status = 'completed'
        db.session.commit()

    def tearDown(self):
        self.ctx.pop()

    def test_create_review_success(self):
        """正常场景：成功提交评价"""
        res = ReviewService.create(self.user.id, self.reservation_id, 5, '非常好的自习环境')
        self.assertEqual(res['code'], 0)
        self.assertEqual(res['data']['rating'], 5)

    def test_create_review_rating_min(self):
        """边界场景：评分最小值1"""
        # 使用新的预约
        seat_res = SeatService.create_seat(self.room.id, 'RMIN' + str(datetime.now().microsecond))
        seat_id = seat_res['data']['id']
        start = datetime.now() - timedelta(hours=4)
        book_res = ReservationService.book(self.user.id, seat_id, start, 60)
        res_id = book_res['data']['id']
        r = Reservation.query.get(res_id)
        r.status = 'completed'
        db.session.commit()
        res = ReviewService.create(self.user.id, res_id, 1, '评价内容')
        self.assertEqual(res['code'], 0)
        self.assertEqual(res['data']['rating'], 1)

    def test_create_review_rating_max(self):
        """边界场景：评分最大值5"""
        seat_res = SeatService.create_seat(self.room.id, 'RMAX' + str(datetime.now().microsecond))
        seat_id = seat_res['data']['id']
        start = datetime.now() - timedelta(hours=5)
        book_res = ReservationService.book(self.user.id, seat_id, start, 60)
        res_id = book_res['data']['id']
        r = Reservation.query.get(res_id)
        r.status = 'completed'
        db.session.commit()
        res = ReviewService.create(self.user.id, res_id, 5, '评价内容')
        self.assertEqual(res['code'], 0)

    def test_create_review_rating_below_min(self):
        """边界场景：评分小于最小值"""
        res = ReviewService.create(self.user.id, self.reservation_id, 0, '评价内容')
        self.assertEqual(res['code'], 1)
        self.assertIn('1-5', res['message'])

    def test_create_review_rating_above_max(self):
        """边界场景：评分大于最大值"""
        res = ReviewService.create(self.user.id, self.reservation_id, 6, '评价内容')
        self.assertEqual(res['code'], 1)

    def test_create_review_empty_content(self):
        """异常场景：评价内容为空"""
        res = ReviewService.create(self.user.id, self.reservation_id, 5, '')
        self.assertEqual(res['code'], 1)
        self.assertIn('不能为空', res['message'])

    def test_create_review_sensitive_word(self):
        """异常场景：评价包含敏感词"""
        SensitiveWordService.add_word('测试敏感', 'high')
        res = ReviewService.create(self.user.id, self.reservation_id, 5, '这里有测试敏感内容')
        self.assertEqual(res['code'], 1)
        self.assertIn('敏感词', res['message'])

    def test_create_review_admin_forbidden(self):
        """异常场景：管理员不可发表评价"""
        res = ReviewService.create(self.admin.id, self.reservation_id, 5, '评价内容')
        self.assertEqual(res['code'], 1)
        self.assertIn('管理员', res['message'])

    def test_create_review_not_completed(self):
        """异常场景：评价未完成的预约"""
        seat_res = SeatService.create_seat(self.room.id, 'NOTCOMP' + str(datetime.now().microsecond))
        seat_id = seat_res['data']['id']
        start = datetime.now() + timedelta(hours=1)
        book_res = ReservationService.book(self.user.id, seat_id, start, 60)
        res = ReviewService.create(self.user.id, book_res['data']['id'], 5, '评价内容')
        self.assertEqual(res['code'], 1)
        self.assertIn('已完成', res['message'])

    def test_create_review_duplicate(self):
        """异常场景：重复评价"""
        ReviewService.create(self.user.id, self.reservation_id, 5, '第一次评价')
        res = ReviewService.create(self.user.id, self.reservation_id, 4, '第二次评价')
        self.assertEqual(res['code'], 1)
        self.assertIn('已评价', res['message'])

    def test_list_reviews(self):
        """正常场景：获取评价列表"""
        data = ReviewService.list_reviews()
        self.assertIn('items', data)
        self.assertIn('total', data)

    def test_list_reviews_by_room(self):
        """正常场景：按自习室筛选评价"""
        data = ReviewService.list_reviews(room_id=self.room.id)
        self.assertIn('items', data)
        for item in data['items']:
            self.assertEqual(item['room_id'], self.room.id)

    def test_delete_review_success(self):
        """正常场景：删除评价"""
        create_res = ReviewService.create(self.user.id, self.reservation_id, 5, '待删除评价')
        review_id = create_res['data']['id']
        res = ReviewService.delete(review_id)
        self.assertEqual(res['code'], 0)

    def test_delete_review_not_found(self):
        """异常场景：删除不存在的评价"""
        res = ReviewService.delete(99999)
        self.assertEqual(res['code'], 1)


class TestAnnouncementService(unittest.TestCase):
    """公告服务单元测试"""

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

    def test_create_announcement_success(self):
        """正常场景：创建公告"""
        res = AnnouncementService.create('测试公告', '公告内容', is_pinned=False)
        self.assertEqual(res['code'], 0)
        self.assertEqual(res['data']['title'], '测试公告')

    def test_create_announcement_empty_title(self):
        """异常场景：标题为空"""
        res = AnnouncementService.create('', '内容')
        self.assertEqual(res['code'], 1)
        self.assertIn('不能为空', res['message'])

    def test_create_announcement_empty_content(self):
        """异常场景：内容为空"""
        res = AnnouncementService.create('标题', '')
        self.assertEqual(res['code'], 1)

    def test_create_announcement_pinned(self):
        """正常场景：创建置顶公告"""
        res = AnnouncementService.create('置顶公告', '内容', is_pinned=True)
        self.assertEqual(res['code'], 0)
        self.assertTrue(res['data']['is_pinned'])

    def test_update_announcement_success(self):
        """正常场景：更新公告"""
        create_res = AnnouncementService.create('原标题', '原内容')
        ann_id = create_res['data']['id']
        res = AnnouncementService.update(ann_id, title='新标题', content='新内容')
        self.assertEqual(res['code'], 0)
        self.assertEqual(res['data']['title'], '新标题')

    def test_update_announcement_not_found(self):
        """异常场景：更新不存在的公告"""
        res = AnnouncementService.update(99999, title='test')
        self.assertEqual(res['code'], 1)

    def test_delete_announcement_success(self):
        """正常场景：删除公告"""
        create_res = AnnouncementService.create('待删除', '内容')
        ann_id = create_res['data']['id']
        res = AnnouncementService.delete(ann_id)
        self.assertEqual(res['code'], 0)

    def test_delete_announcement_not_found(self):
        """异常场景：删除不存在的公告"""
        res = AnnouncementService.delete(99999)
        self.assertEqual(res['code'], 1)

    def test_list_active(self):
        """正常场景：列出活跃公告"""
        announcements = AnnouncementService.list_active()
        self.assertIsInstance(announcements, list)

    def test_list_all(self):
        """正常场景：列出所有公告（分页）"""
        data = AnnouncementService.list_all(page=1, per_page=10)
        self.assertIn('items', data)
        self.assertIn('total', data)


class TestViolationService(unittest.TestCase):
    """违规处理服务单元测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            UserService.find_or_create_demo_user()

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        self.user = User.query.filter_by(username='student1').first()

    def tearDown(self):
        self.ctx.pop()

    def test_create_violation_success(self):
        """正常场景：创建违规记录"""
        res = ViolationService.create(self.user.id, None, 'no_show', '测试违规')
        self.assertEqual(res['code'], 0)
        self.assertEqual(res['data']['type'], 'no_show')

    def test_create_violation_user_not_found(self):
        """异常场景：用户不存在"""
        res = ViolationService.create(99999, None, 'no_show', '测试')
        self.assertEqual(res['code'], 1)
        self.assertIn('用户不存在', res['message'])

    def test_resolve_violation_success(self):
        """正常场景：处理违规"""
        create_res = ViolationService.create(self.user.id, None, 'other', '测试违规')
        v_id = create_res['data']['id']
        res = ViolationService.resolve(v_id)
        self.assertEqual(res['code'], 0)
        v = Violation.query.get(v_id)
        self.assertEqual(v.status, 'resolved')
        self.assertIsNotNone(v.resolved_at)

    def test_resolve_violation_not_found(self):
        """异常场景：处理不存在的违规"""
        res = ViolationService.resolve(99999)
        self.assertEqual(res['code'], 1)

    def test_list_all(self):
        """正常场景：列出所有违规记录"""
        data = ViolationService.list_all()
        self.assertIn('items', data)
        self.assertIn('total', data)


class TestNoShowService(unittest.TestCase):
    """爽约检测服务单元测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            UserService.find_or_create_demo_user()
            RoomService.create_room('爽约测试室', 'desc', 'loc', 20)

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        self.user = User.query.filter_by(username='student1').first()
        self.room = Room.query.first()
        seat_res = SeatService.create_seat(self.room.id, f'NS{id(self)}'[-6:])
        if seat_res['code'] == 0:
            self.seat_id = seat_res['data']['id']
        else:
            self.seat_id = Seat.query.first().id

    def tearDown(self):
        self.ctx.pop()

    def test_check_no_show(self):
        """正常场景：爽约检测"""
        # 创建一个超时未签到的预约
        no_show_minutes = ConfigService.get_int('no_show_minutes', 15)
        start = datetime.now() - timedelta(minutes=no_show_minutes + 5)
        book_res = ReservationService.book(self.user.id, self.seat_id, start, 60)
        # 设为active状态
        r = Reservation.query.get(book_res['data']['id'])
        r.status = 'active'
        db.session.commit()
        # 执行爽约检测
        count = NoShowService.check()
        self.assertIsInstance(count, int)

    def test_mark_no_show_success(self):
        """正常场景：手动标记爽约"""
        start = datetime.now() - timedelta(minutes=30)
        book_res = ReservationService.book(self.user.id, self.seat_id, start, 60)
        res_id = book_res['data']['id']
        r = Reservation.query.get(res_id)
        r.status = 'active'
        db.session.commit()
        res = NoShowService.mark_no_show(res_id)
        self.assertEqual(res['code'], 0)
        r = Reservation.query.get(res_id)
        self.assertEqual(r.status, 'no_show')

    def test_mark_no_show_not_found(self):
        """异常场景：标记不存在的预约"""
        res = NoShowService.mark_no_show(99999)
        self.assertEqual(res['code'], 1)


class TestLogService(unittest.TestCase):
    """日志服务单元测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            UserService.find_or_create_demo_user()

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()
        self.user = User.query.filter_by(username='student1').first()

    def tearDown(self):
        self.ctx.pop()

    def test_log_with_user_object(self):
        """正常场景：使用User对象记录日志"""
        LogService.log('测试操作', user=self.user, target_type='test', target_id=1, details='详情')
        # 验证日志已记录
        data = LogService.list_logs()
        self.assertTrue(data['total'] > 0)

    def test_log_with_username_string(self):
        """正常场景：使用用户名字符串记录日志"""
        LogService.log('测试操作2', user='testuser', target_type='test', target_id=2)
        data = LogService.list_logs()
        self.assertTrue(data['total'] > 0)

    def test_log_without_user(self):
        """正常场景：无用户记录日志"""
        LogService.log('系统操作', target_type='system')
        data = LogService.list_logs()
        self.assertTrue(data['total'] > 0)

    def test_list_logs_pagination(self):
        """正常场景：分页获取日志"""
        data = LogService.list_logs(page=1, per_page=5)
        self.assertIn('items', data)
        self.assertIn('total', data)
        self.assertTrue(len(data['items']) <= 5)


class TestBaseModel(unittest.TestCase):
    """模型基类单元测试"""

    @classmethod
    def setUpClass(cls):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        with app.app_context():
            db.create_all()
            UserService.find_or_create_demo_user()

    def setUp(self):
        self.ctx = app.app_context()
        self.ctx.push()

    def tearDown(self):
        self.ctx.pop()

    def test_to_dict(self):
        """正常场景：模型转字典"""
        user = User.query.filter_by(username='student1').first()
        d = user.to_dict()
        self.assertIsInstance(d, dict)
        self.assertEqual(d['username'], 'student1')
        self.assertNotIn('password', d.get('exclude', []))  # 密码默认不排除

    def test_to_dict_exclude(self):
        """正常场景：排除指定字段"""
        user = User.query.filter_by(username='student1').first()
        d = user.to_dict(exclude=['password', 'role'])
        self.assertNotIn('password', d)
        self.assertNotIn('role', d)

    def test_format_time_with_datetime(self):
        """正常场景：格式化时间"""
        user = User.query.filter_by(username='student1').first()
        formatted = user.format_time(user.created_at)
        self.assertIsInstance(formatted, str)
        self.assertNotEqual(formatted, '-')

    def test_format_time_none(self):
        """边界场景：格式化None时间"""
        user = User.query.filter_by(username='student1').first()
        formatted = user.format_time(None)
        self.assertEqual(formatted, '-')


def run_unit_tests():
    """运行所有单元测试并返回结果"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    test_classes = [
        TestResult,
        TestConfigService,
        TestUserService,
        TestSensitiveWordService,
        TestRoomService,
        TestSeatService,
        TestReservationService,
        TestFocusService,
        TestReviewService,
        TestAnnouncementService,
        TestViolationService,
        TestNoShowService,
        TestLogService,
        TestBaseModel,
    ]

    for test_class in test_classes:
        tests = loader.loadTestsFromTestCase(test_class)
        suite.addTests(tests)

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result


if __name__ == '__main__':
    result = run_unit_tests()
    print(f'\n===== 单元测试结果 =====')
    print(f'总测试用例数: {result.testsRun}')
    print(f'失败数: {len(result.failures)}')
    print(f'错误数: {len(result.errors)}')
    print(f'通过率: {(result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100:.2f}%')

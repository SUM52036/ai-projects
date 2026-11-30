from models import db, User, Room, Seat, Reservation, FocusSession, Review, Announcement, OperationLog, SystemConfig, Violation, SensitiveWord
from datetime import datetime, timedelta


class Result:
    """统一 JSON 响应结构"""
    def __init__(self, code=0, message='success', data=None):
        self.code = code
        self.message = message
        self.data = data or {}

    def to_dict(self):
        return {'code': self.code, 'message': self.message, 'data': self.data}

    @classmethod
    def ok(cls, data=None, message='success'):
        return cls(code=0, message=message, data=data).to_dict()

    @classmethod
    def error(cls, message='error', data=None, code=1):
        return cls(code=code, message=message, data=data).to_dict()


# ---------- 敏感词过滤 ----------

class SensitiveWordService:
    @staticmethod
    def add_word(word, level='medium'):
        if not word or not word.strip():
            return Result.error('敏感词不能为空')
        word = word.strip()
        if SensitiveWord.query.filter_by(word=word).first():
            return Result.error('敏感词已存在')
        sw = SensitiveWord(word=word, level=level)
        db.session.add(sw)
        db.session.commit()
        return Result.ok(message='添加成功')

    @staticmethod
    def delete_word(word_id):
        sw = SensitiveWord.query.get(word_id)
        if not sw:
            return Result.error('敏感词不存在')
        db.session.delete(sw)
        db.session.commit()
        return Result.ok(message='删除成功')

    @staticmethod
    def list_words():
        words = SensitiveWord.query.order_by(SensitiveWord.id.desc()).all()
        return [w.to_dict() for w in words]

    @staticmethod
    def filter_text(text):
        """返回 (是否包含敏感词, 过滤后文本)"""
        words = [w.word for w in SensitiveWord.query.all()]
        if not words or not text:
            return False, text
        contains = False
        filtered = text
        for w in words:
            if w in filtered:
                contains = True
                filtered = filtered.replace(w, '*' * len(w))
        return contains, filtered


# ---------- 系统配置 ----------

class ConfigService:
    DEFAULTS = {
        'max_booking_hours': '4',
        'max_active_reservations': '2',
        'no_show_minutes': '15',
        'focus_min_minutes': '5',
        'focus_max_minutes': '240',
        'system_name': '专注自习室预约系统',
        'system_notice': '请自觉遵守自习室规则，保持安静。'
    }

    @staticmethod
    def get(key, default=None):
        cfg = SystemConfig.query.filter_by(key=key).first()
        if cfg:
            return cfg.value
        return default if default is not None else ConfigService.DEFAULTS.get(key, '')

    @staticmethod
    def get_int(key, default=0):
        try:
            return int(ConfigService.get(key, str(default)))
        except ValueError:
            return default

    @staticmethod
    def set(key, value, description=''):
        cfg = SystemConfig.query.filter_by(key=key).first()
        if cfg:
            cfg.value = value
            cfg.description = description or cfg.description
        else:
            cfg = SystemConfig(key=key, value=value, description=description)
            db.session.add(cfg)
        db.session.commit()
        return Result.ok(message='保存成功')

    @staticmethod
    def list_all():
        # 合并默认与数据库
        result = []
        db_keys = {}
        for c in SystemConfig.query.all():
            db_keys[c.key] = c
        keys = set(ConfigService.DEFAULTS.keys()) | set(db_keys.keys())
        for k in sorted(keys):
            value = db_keys[k].value if k in db_keys else ConfigService.DEFAULTS[k]
            desc = db_keys[k].description if k in db_keys else ''
            result.append({'key': k, 'value': value, 'description': desc})
        return result


# ---------- 操作日志 ----------

class LogService:
    @staticmethod
    def log(action, user=None, target_type='', target_id=0, details='', ip=''):
        """记录操作日志，user 可传 User 对象或 username 字符串"""
        username = ''
        user_id = None
        if isinstance(user, User):
            user_id = user.id
            username = user.username
        elif isinstance(user, str):
            username = user
        log = OperationLog(
            user_id=user_id,
            username=username,
            action=action,
            target_type=target_type,
            target_id=target_id,
            details=details,
            ip_address=ip
        )
        db.session.add(log)
        db.session.commit()

    @staticmethod
    def list_logs(page=1, per_page=20):
        pagination = OperationLog.query.order_by(OperationLog.id.desc()).paginate(
            page=page, per_page=per_page, error_out=False)
        return {
            'items': [l.to_dict() for l in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'page': page
        }


# ---------- 用户服务 ----------

class UserService:
    @staticmethod
    def get_current_user():
        """默认返回 student1（演示用），后续可接 session 登录"""
        return User.query.filter_by(username='student1').first()

    @staticmethod
    def find_or_create_demo_user():
        user = User.query.filter_by(username='student1').first()
        if not user:
            user = User(username='student1', password='123456', role='student')
            db.session.add(user)
            db.session.commit()
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(username='admin', password='admin123', role='admin')
            db.session.add(admin)
            db.session.commit()
        return user, admin

    @staticmethod
    def login(username, password):
        user = User.query.filter_by(username=username, password=password).first()
        if not user:
            return Result.error('用户名或密码错误')
        if user.status == 'banned':
            return Result.error('账号已被禁用，请联系管理员')
        return Result.ok(data={'id': user.id, 'username': user.username, 'role': user.role})

    @staticmethod
    def list_users(role=None, status=None, page=1, per_page=20):
        query = User.query
        if role:
            query = query.filter_by(role=role)
        if status:
            query = query.filter_by(status=status)
        pagination = query.order_by(User.id.desc()).paginate(
            page=page, per_page=per_page, error_out=False)
        return {
            'items': [u.to_dict(exclude=['password']) for u in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'page': page
        }

    @staticmethod
    def toggle_user_status(user_id):
        user = User.query.get(user_id)
        if not user:
            return Result.error('用户不存在')
        user.status = 'active' if user.status == 'banned' else 'banned'
        db.session.commit()
        LogService.log('切换用户状态', user=user, target_type='user', target_id=user.id,
                      details=f'状态变更为 {user.status}')
        return Result.ok(message=f'用户已{"启用" if user.status == "active" else "禁用"}')

    @staticmethod
    def create_user(username, password, role='student'):
        if User.query.filter_by(username=username).first():
            return Result.error('用户名已存在')
        user = User(username=username, password=password, role=role)
        db.session.add(user)
        db.session.commit()
        LogService.log('创建用户', user=user, target_type='user', target_id=user.id)
        return Result.ok(message='创建成功')

    @staticmethod
    def register(username, password, confirm_password):
        if not username or not username.strip():
            return Result.error('用户名不能为空')
        if len(username.strip()) < 3 or len(username.strip()) > 20:
            return Result.error('用户名长度需在3-20位之间')
        if not password:
            return Result.error('密码不能为空')
        if len(password) < 6:
            return Result.error('密码长度至少6位')
        if password != confirm_password:
            return Result.error('两次输入的密码不一致')
        if User.query.filter_by(username=username.strip()).first():
            return Result.error('用户名已存在')
        user = User(username=username.strip(), password=password, role='student')
        db.session.add(user)
        db.session.commit()
        LogService.log('用户注册', user=user, target_type='user', target_id=user.id)
        return Result.ok(data={'id': user.id, 'username': user.username, 'role': user.role}, message='注册成功')


# ---------- 自习室与座位服务 ----------

class RoomService:
    @staticmethod
    def list_rooms(include_inactive=False):
        query = Room.query
        if not include_inactive:
            query = query.filter_by(is_active=True)
        return [r.to_dict() for r in query.order_by(Room.id.asc()).all()]

    @staticmethod
    def get_room(room_id):
        room = Room.query.get(room_id)
        if not room:
            return Result.error('自习室不存在')
        return Result.ok(data=room.to_dict())

    @staticmethod
    def create_room(name, description='', location='', capacity=0):
        if Room.query.filter_by(name=name).first():
            return Result.error('自习室名称已存在')
        room = Room(name=name, description=description, location=location, capacity=capacity)
        db.session.add(room)
        db.session.commit()
        LogService.log('创建自习室', target_type='room', target_id=room.id, details=name)
        return Result.ok(data=room.to_dict(), message='创建成功')

    @staticmethod
    def update_room(room_id, **kwargs):
        room = Room.query.get(room_id)
        if not room:
            return Result.error('自习室不存在')
        for k, v in kwargs.items():
            if hasattr(room, k):
                setattr(room, k, v)
        db.session.commit()
        LogService.log('更新自习室', target_type='room', target_id=room.id)
        return Result.ok(data=room.to_dict(), message='更新成功')

    @staticmethod
    def delete_room(room_id):
        room = Room.query.get(room_id)
        if not room:
            return Result.error('自习室不存在')
        # 检查是否有关联预约
        if Reservation.query.filter(Reservation.seat.has(room_id=room_id)).first():
            return Result.error('该自习室存在预约记录，无法删除')
        db.session.delete(room)
        db.session.commit()
        LogService.log('删除自习室', target_type='room', target_id=room_id)
        return Result.ok(message='删除成功')


class SeatService:
    @staticmethod
    def list_seats(room_id=None):
        query = Seat.query.options(db.lazyload('*'))
        if room_id:
            query = query.filter_by(room_id=room_id)
        seats = query.order_by(Seat.room_id.asc(), Seat.seat_number.asc()).all()
        seen = set()
        unique_seats = []
        for s in seats:
            key = (s.id, s.room_id, s.seat_number)
            if key not in seen:
                seen.add(key)
                unique_seats.append(s)
        return unique_seats

    @staticmethod
    def create_seat(room_id, seat_number):
        if Seat.query.filter_by(room_id=room_id, seat_number=seat_number).first():
            return Result.error('该座位号已存在')
        seat = Seat(room_id=room_id, seat_number=seat_number)
        db.session.add(seat)
        db.session.commit()
        return Result.ok(data=seat.to_dict(), message='创建成功')

    @staticmethod
    def update_seat_status(seat_id, status):
        if status not in ('available', 'occupied', 'manual_occupied', 'maintenance'):
            return Result.error('无效状态')
        seat = Seat.query.get(seat_id)
        if not seat:
            return Result.error('座位不存在')
        seat.status = status
        db.session.commit()
        return Result.ok(data=seat.to_dict(), message='状态更新成功')

    @staticmethod
    def delete_seat(seat_id):
        seat = Seat.query.get(seat_id)
        if not seat:
            return Result.error('座位不存在')
        if Reservation.query.filter_by(seat_id=seat_id).first():
            return Result.error('该座位存在预约记录，无法删除')
        db.session.delete(seat)
        db.session.commit()
        return Result.ok(message='删除成功')

    @staticmethod
    def is_available(seat_id, start_time, end_time, exclude_reservation_id=None):
        """检查座位在指定时间段是否可用"""
        query = Reservation.query.filter(
            Reservation.seat_id == seat_id,
            Reservation.status.in_(['active', 'pending']),
            Reservation.start_time < end_time,
            Reservation.end_time > start_time
        )
        if exclude_reservation_id:
            query = query.filter(Reservation.id != exclude_reservation_id)
        return query.first() is None

    @staticmethod
    def refresh_status():
        """根据当前预约刷新所有座位状态"""
        now = datetime.now()
        active_seat_ids = {r.seat_id for r in Reservation.query.filter(
            Reservation.status.in_(['active', 'pending']),
            Reservation.start_time <= now,
            Reservation.end_time > now
        ).all()}
        for seat in Seat.query.all():
            if seat.status in ('maintenance', 'manual_occupied'):
                continue
            if seat.id in active_seat_ids:
                seat.status = 'occupied'
            else:
                seat.status = 'available'
        db.session.commit()


# ---------- 预约服务 ----------

class ReservationService:
    @staticmethod
    def book(user_id, seat_id, start_time, duration_minutes):
        if duration_minutes < 30 or duration_minutes > ConfigService.get_int('max_booking_hours', 4) * 60:
            return Result.error(f'预约时长需在 30 分钟到 {ConfigService.get_int("max_booking_hours", 4)} 小时之间')
        end_time = start_time + timedelta(minutes=duration_minutes)
        now = datetime.now()
        if start_time < now - timedelta(minutes=5):
            return Result.error('开始时间不能早于当前时间')
        if start_time > now + timedelta(days=7):
            return Result.error('预约时间不能超过7天')
        # 检查座位状态
        seat = Seat.query.get(seat_id)
        if not seat:
            return Result.error('座位不存在')
        if seat.status in ('maintenance', 'manual_occupied'):
            return Result.error('座位当前不可预约')
        # 检查时段冲突
        if not SeatService.is_available(seat_id, start_time, end_time):
            return Result.error('该时段座位已被预约')
        # 检查用户是否有时间重叠的预约
        overlapping = Reservation.query.filter(
            Reservation.user_id == user_id,
            Reservation.status.in_(['active', 'pending']),
            Reservation.start_time < end_time,
            Reservation.end_time > start_time
        ).first()
        if overlapping:
            return Result.error('您已有一个时间重叠的预约，请取消后再预约')
        reservation = Reservation(
            user_id=user_id,
            seat_id=seat_id,
            start_time=start_time,
            end_time=end_time,
            duration_minutes=duration_minutes,
            status='pending' if start_time > datetime.now() else 'active'
        )
        db.session.add(reservation)
        db.session.commit()
        SeatService.refresh_status()
        user = User.query.get(user_id)
        LogService.log('预约座位', user=user, target_type='reservation', target_id=reservation.id,
                      details=f'座位 {seat.seat_number}, 时段 {start_time} ~ {end_time}')
        return Result.ok(data=reservation.to_dict(), message='预约成功')

    @staticmethod
    def cancel(reservation_id, user_id=None):
        reservation = Reservation.query.get(reservation_id)
        if not reservation:
            return Result.error('预约不存在')
        if user_id and reservation.user_id != user_id:
            return Result.error('无权操作此预约')
        if reservation.status in ('completed', 'cancelled', 'no_show'):
            return Result.error('该预约已结束')
        reservation.status = 'cancelled'
        db.session.commit()
        SeatService.refresh_status()
        user = User.query.get(user_id) if user_id else None
        LogService.log('取消预约', user=user, target_type='reservation', target_id=reservation.id)
        return Result.ok(message='取消成功')

    @staticmethod
    def complete_expired():
        """更新预约状态：待开始→进行中，已结束→已完成"""
        now = datetime.now()
        pending_reservations = Reservation.query.filter(
            Reservation.status == 'pending',
            Reservation.start_time <= now
        ).all()
        for r in pending_reservations:
            r.status = 'active'
        expired_reservations = Reservation.query.filter(
            Reservation.status.in_(['active', 'pending']),
            Reservation.end_time <= now
        ).all()
        for r in expired_reservations:
            r.status = 'completed'
        db.session.commit()
        SeatService.refresh_status()
        return len(expired_reservations)

    @staticmethod
    def modify(reservation_id, user_id, seat_id=None, start_time=None, duration_minutes=None):
        reservation = Reservation.query.get(reservation_id)
        if not reservation:
            return Result.error('预约不存在')
        if reservation.user_id != user_id:
            return Result.error('无权操作此预约')
        if reservation.status not in ('pending', 'active'):
            return Result.error('仅可修改待开始或进行中的预约')
        now = datetime.now()
        # 新参数未传则保留原值
        if seat_id is None:
            seat_id = reservation.seat_id
        if start_time is None:
            start_time = reservation.start_time
        if duration_minutes is None:
            duration_minutes = reservation.duration_minutes
        end_time = start_time + timedelta(minutes=duration_minutes)
        if start_time < now - timedelta(minutes=5):
            return Result.error('开始时间不能早于当前时间')
        if start_time > now + timedelta(days=7):
            return Result.error('预约时间不能超过7天')
        seat = Seat.query.get(seat_id)
        if not seat:
            return Result.error('座位不存在')
        if seat.status in ('maintenance', 'manual_occupied') and seat.id != reservation.seat_id:
            return Result.error('座位当前不可预约')
        # 检查时段冲突（排除自己）
        if not SeatService.is_available(seat_id, start_time, end_time, exclude_reservation_id=reservation.id):
            return Result.error('该时段座位已被预约')
        # 检查用户其他预约时间重叠（排除自己）
        overlapping = Reservation.query.filter(
            Reservation.user_id == user_id,
            Reservation.status.in_(['active', 'pending']),
            Reservation.id != reservation.id,
            Reservation.start_time < end_time,
            Reservation.end_time > start_time
        ).first()
        if overlapping:
            return Result.error('您已有一个时间重叠的预约')
        reservation.seat_id = seat_id
        reservation.start_time = start_time
        reservation.end_time = end_time
        reservation.duration_minutes = duration_minutes
        if start_time > now:
            reservation.status = 'pending'
        else:
            reservation.status = 'active'
        db.session.commit()
        SeatService.refresh_status()
        user = User.query.get(user_id)
        LogService.log('修改预约', user=user, target_type='reservation', target_id=reservation.id,
                      details=f'座位 {seat.seat_number}, 时段 {start_time} ~ {end_time}')
        return Result.ok(data=reservation.to_dict(), message='修改成功')

    @staticmethod
    def list_user_reservations(user_id, status=None, page=1, per_page=20):
        query = Reservation.query.filter_by(user_id=user_id)
        if status:
            query = query.filter_by(status=status)
        pagination = query.order_by(Reservation.start_time.desc()).paginate(
            page=page, per_page=per_page, error_out=False)
        return {'items': pagination.items, 'total': pagination.total, 'pages': pagination.pages, 'page': page}

    @staticmethod
    def list_all(status=None, page=1, per_page=20):
        query = Reservation.query
        if status:
            query = query.filter_by(status=status)
        pagination = query.order_by(Reservation.start_time.desc()).paginate(
            page=page, per_page=per_page, error_out=False)
        return {'items': pagination.items, 'total': pagination.total, 'pages': pagination.pages, 'page': page}


# ---------- 专注计时服务 ----------

class FocusService:
    @staticmethod
    def start(user_id, reservation_id=None, planned_minutes=25):
        min_min = ConfigService.get_int('focus_min_minutes', 5)
        max_min = ConfigService.get_int('focus_max_minutes', 240)
        if planned_minutes < min_min or planned_minutes > max_min:
            return Result.error(f'专注时长需在 {min_min}-{max_min} 分钟之间')
        now = datetime.now()
        # 如果关联预约，检查预约是否属于当前用户以及是否在时间窗口内
        if reservation_id:
            reservation = Reservation.query.get(reservation_id)
            if not reservation:
                return Result.error('预约不存在')
            if reservation.user_id != user_id:
                return Result.error('无权操作此预约')
            if reservation.status != 'active':
                return Result.error('预约状态异常，无法开始专注')
            if now < reservation.start_time:
                return Result.error('预约尚未开始，无法开始专注')
            if now > reservation.end_time:
                return Result.error('预约时间已过，无法开始专注')
        session = FocusSession(
            user_id=user_id,
            reservation_id=reservation_id,
            start_time=datetime.now(),
            planned_minutes=planned_minutes,
            status='running'
        )
        db.session.add(session)
        db.session.commit()
        user = User.query.get(user_id)
        LogService.log('开始专注', user=user, target_type='focus_session', target_id=session.id,
                      details=f'计划 {planned_minutes} 分钟')
        return Result.ok(data=session.to_dict(), message='专注开始')

    @staticmethod
    def stop(session_id, user_id, status='completed'):
        session = FocusSession.query.get(session_id)
        if not session or session.user_id != user_id:
            return Result.error('专注记录不存在或无权操作')
        if session.status == 'completed':
            return Result.error('专注已完成')
        session.end_time = datetime.now()
        delta = session.end_time - session.start_time
        session.actual_minutes = max(0, int(delta.total_seconds() // 60))
        session.status = status
        db.session.commit()
        user = User.query.get(user_id)
        LogService.log('结束专注', user=user, target_type='focus_session', target_id=session.id,
                      details=f'实际 {session.actual_minutes} 分钟')
        return Result.ok(data=session.to_dict(), message='专注结束')

    @staticmethod
    def _cleanup_stale_sessions(user_id=None):
        """自动结束异常残留的'进行中'专注记录（页面关闭/崩溃等）。
        超过计划时长即按计划时长结算，超过计划时长2小时的视为异常放弃。"""
        now = datetime.now()
        query = FocusSession.query.filter(FocusSession.status == 'running')
        if user_id:
            query = query.filter(FocusSession.user_id == user_id)
        stale = query.all()
        changed = False
        for s in stale:
            # 计算已运行时长
            elapsed_minutes = int((now - s.start_time).total_seconds() / 60)
            if elapsed_minutes >= s.planned_minutes:
                # 超过计划时长，按计划时长结算
                s.end_time = s.start_time + timedelta(minutes=s.planned_minutes)
                s.actual_minutes = s.planned_minutes
                s.status = 'completed'
                changed = True
        if changed:
            db.session.commit()

    @staticmethod
    def list_user_sessions(user_id, page=1, per_page=20):
        FocusService._cleanup_stale_sessions(user_id)
        pagination = FocusSession.query.filter_by(user_id=user_id).order_by(
            FocusSession.id.desc()).paginate(page=page, per_page=per_page, error_out=False)
        return {'items': [s.to_dict() for s in pagination.items],
                'total': pagination.total, 'pages': pagination.pages, 'page': page}

    @staticmethod
    def leaderboard(period='week', limit=20):
        from sqlalchemy import func
        FocusService._cleanup_stale_sessions()
        now = datetime.now()
        if period == 'week':
            start = now - timedelta(days=now.weekday())
            start = start.replace(hour=0, minute=0, second=0, microsecond=0)
        elif period == 'month':
            start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        else:
            return Result.error('无效周期')
        # 汇总每个用户的专注时长，排除管理员
        results = db.session.query(
            FocusSession.user_id,
            func.sum(FocusSession.actual_minutes).label('total_minutes'),
            func.count(FocusSession.id).label('session_count')
        ).join(User, FocusSession.user_id == User.id).filter(
            FocusSession.start_time >= start,
            FocusSession.status == 'completed',
            User.role != 'admin'
        ).group_by(FocusSession.user_id).order_by(
            func.sum(FocusSession.actual_minutes).desc()
        ).limit(limit).all()
        items = []
        rank = 1
        for user_id, total, count in results:
            user = User.query.get(user_id)
            items.append({
                'rank': rank,
                'user_id': user_id,
                'username': user.username if user else '-',
                'total_minutes': int(total or 0),
                'session_count': int(count or 0)
            })
            rank += 1
        return {'items': items, 'period': period}


# ---------- 评价服务 ----------

class ReviewService:
    @staticmethod
    def create(user_id, reservation_id, rating, content):
        user = User.query.get(user_id)
        if user and user.role == 'admin':
            return Result.error('管理员不可发表评价')
        if not (1 <= rating <= 5):
            return Result.error('评分必须在 1-5 之间')
        if not content or not content.strip():
            return Result.error('评价内容不能为空')
        reservation = Reservation.query.get(reservation_id)
        if not reservation or reservation.user_id != user_id:
            return Result.error('预约不存在或无权评价')
        if reservation.status != 'completed':
            return Result.error('仅可评价已完成的预约')
        # 检查是否已评价
        if Review.query.filter_by(reservation_id=reservation_id).first():
            return Result.error('该预约已评价')
        # 敏感词过滤
        contains, filtered = SensitiveWordService.filter_text(content)
        if contains:
            return Result.error('评价内容包含敏感词，请修改')
        review = Review(
            user_id=user_id,
            reservation_id=reservation_id,
            room_id=reservation.seat.room_id,
            rating=rating,
            content=content
        )
        db.session.add(review)
        db.session.commit()
        LogService.log('提交评价', user=user, target_type='review', target_id=review.id)
        return Result.ok(data=review.to_dict(), message='评价成功')

    @staticmethod
    def list_reviews(room_id=None, page=1, per_page=20, include_hidden=False):
        query = Review.query
        if not include_hidden:
            query = query.filter_by(is_visible=True)
        if room_id:
            query = query.filter_by(room_id=room_id)
        pagination = query.order_by(Review.id.desc()).paginate(
            page=page, per_page=per_page, error_out=False)
        items = []
        for r in pagination.items:
            item = r.to_dict()
            item['user'] = r.user.to_dict(exclude=['password']) if r.user else {}
            item['room'] = r.room.to_dict() if r.room else {}
            # 关联预约与座位信息
            seat_number = ''
            if r.reservation and r.reservation.seat:
                seat_number = r.reservation.seat.seat_number
            item['seat_number'] = seat_number
            items.append(item)
        return {'items': items, 'total': pagination.total, 'pages': pagination.pages, 'page': page}

    @staticmethod
    def delete(review_id):
        review = Review.query.get(review_id)
        if not review:
            return Result.error('评价不存在')
        db.session.delete(review)
        db.session.commit()
        LogService.log('删除评价', target_type='review', target_id=review_id)
        return Result.ok(message='删除成功')


# ---------- 公告服务 ----------

class AnnouncementService:
    @staticmethod
    def create(title, content, is_pinned=False):
        if not title or not content:
            return Result.error('标题和内容不能为空')
        ann = Announcement(title=title, content=content, is_pinned=is_pinned)
        db.session.add(ann)
        db.session.commit()
        LogService.log('发布公告', target_type='announcement', target_id=ann.id, details=title)
        return Result.ok(data=ann.to_dict(), message='发布成功')

    @staticmethod
    def update(ann_id, **kwargs):
        ann = Announcement.query.get(ann_id)
        if not ann:
            return Result.error('公告不存在')
        for k, v in kwargs.items():
            if hasattr(ann, k):
                setattr(ann, k, v)
        db.session.commit()
        return Result.ok(data=ann.to_dict(), message='更新成功')

    @staticmethod
    def delete(ann_id):
        ann = Announcement.query.get(ann_id)
        if not ann:
            return Result.error('公告不存在')
        db.session.delete(ann)
        db.session.commit()
        return Result.ok(message='删除成功')

    @staticmethod
    def list_active():
        return [a.to_dict() for a in Announcement.query.filter_by(is_active=True).order_by(
            Announcement.is_pinned.desc(), Announcement.id.desc()).all()]

    @staticmethod
    def list_all(page=1, per_page=20):
        pagination = Announcement.query.order_by(
            Announcement.is_pinned.desc(), Announcement.id.desc()).paginate(
            page=page, per_page=per_page, error_out=False)
        return {'items': [a.to_dict() for a in pagination.items],
                'total': pagination.total, 'pages': pagination.pages, 'page': page}


# ---------- 违规处理服务 ----------

class ViolationService:
    @staticmethod
    def create(user_id, reservation_id, v_type, reason=''):
        user = User.query.get(user_id)
        if not user:
            return Result.error('用户不存在')
        violation = Violation(
            user_id=user_id,
            reservation_id=reservation_id,
            type=v_type,
            reason=reason
        )
        db.session.add(violation)
        db.session.commit()
        LogService.log('新增违规', user=user, target_type='violation', target_id=violation.id,
                      details=reason)
        return Result.ok(data=violation.to_dict(), message='记录成功')

    @staticmethod
    def resolve(violation_id):
        violation = Violation.query.get(violation_id)
        if not violation:
            return Result.error('违规记录不存在')
        violation.status = 'resolved'
        violation.resolved_at = datetime.now()
        db.session.commit()
        return Result.ok(message='已处理')

    @staticmethod
    def list_all(page=1, per_page=20):
        pagination = Violation.query.order_by(Violation.id.desc()).paginate(
            page=page, per_page=per_page, error_out=False)
        items = []
        for v in pagination.items:
            item = v.to_dict()
            item['user'] = v.user.to_dict(exclude=['password']) if v.user else {}
            item['reservation'] = v.reservation.to_dict() if v.reservation else {}
            items.append(item)
        return {'items': items, 'total': pagination.total, 'pages': pagination.pages, 'page': page}


# ---------- 爽约检测 ----------

class NoShowService:
    @staticmethod
    def check():
        """检查未按时到场并标记为爽约"""
        no_show_minutes = ConfigService.get_int('no_show_minutes', 15)
        threshold = datetime.now() - timedelta(minutes=no_show_minutes)
        reservations = Reservation.query.filter(
            Reservation.status == 'active',
            Reservation.start_time <= threshold
        ).all()
        count = 0
        for r in reservations:
            # 检查是否有专注记录：如果已开始专注，则不算爽约
            has_focus = FocusSession.query.filter(
                FocusSession.reservation_id == r.id,
                FocusSession.status.in_(['running', 'completed'])
            ).first()
            if not has_focus:
                r.status = 'no_show'
                ViolationService.create(r.user_id, r.id, 'no_show',
                                        f'超过 {no_show_minutes} 分钟未开始专注，系统自动判定爽约')
                count += 1
        db.session.commit()
        SeatService.refresh_status()
        if count > 0:
            LogService.log('爽约检测', target_type='system', details=f'标记 {count} 条爽约记录')
        return count

    @staticmethod
    def mark_no_show(reservation_id):
        reservation = Reservation.query.get(reservation_id)
        if not reservation:
            return Result.error('预约不存在')
        reservation.status = 'no_show'
        db.session.commit()
        ViolationService.create(reservation.user_id, reservation.id, 'no_show', '管理员手动标记爽约')
        SeatService.refresh_status()
        return Result.ok(message='已标记为爽约')

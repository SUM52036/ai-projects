from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json

db = SQLAlchemy()


class BaseModel(db.Model):
    """公共基类，提供序列化辅助"""
    __abstract__ = True

    def to_dict(self, exclude=None):
        exclude = set(exclude or [])
        result = {}
        for c in self.__table__.columns:
            if c.name in exclude:
                continue
            value = getattr(self, c.name)
            if isinstance(value, datetime):
                result[c.name] = value.strftime('%Y-%m-%d %H:%M')
            else:
                result[c.name] = value
        return result

    def format_time(self, dt):
        """格式化时间，确保使用本地时间显示"""
        if dt is None:
            return '-'
        return dt.strftime('%Y-%m-%d %H:%M')


class User(BaseModel):
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), default='student')  # student / admin
    status = db.Column(db.String(20), default='active')  # active / banned
    created_at = db.Column(db.DateTime, default=datetime.now)
    nickname = db.Column(db.String(80), default='')
    phone = db.Column(db.String(20), default='')
    email = db.Column(db.String(120), default='')
    avatar = db.Column(db.String(200), default='')

    # 关系
    reservations = db.relationship('Reservation', backref='user', lazy=True)
    focus_sessions = db.relationship('FocusSession', backref='user', lazy=True)
    reviews = db.relationship('Review', backref='user', lazy=True)
    violations = db.relationship('Violation', backref='user', lazy=True)


class Room(BaseModel):
    __tablename__ = 'room'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, default='')
    location = db.Column(db.String(200), default='')
    capacity = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    seats = db.relationship('Seat', backref='room', lazy=True, cascade='all, delete-orphan')
    reviews = db.relationship('Review', backref='room', lazy=True)

    def available_seats_count(self):
        return Seat.query.filter_by(room_id=self.id, status='available').count()


class Seat(BaseModel):
    __tablename__ = 'seat'
    id = db.Column(db.Integer, primary_key=True)
    room_id = db.Column(db.Integer, db.ForeignKey('room.id'), nullable=False)
    seat_number = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(20), default='available')  # available / occupied / maintenance
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    reservations = db.relationship('Reservation', backref='seat', lazy=True)

    __table_args__ = (db.UniqueConstraint('room_id', 'seat_number', name='uix_room_seat'),)


class Reservation(BaseModel):
    __tablename__ = 'reservation'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    seat_id = db.Column(db.Integer, db.ForeignKey('seat.id'), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), default='active')  # pending / active / completed / cancelled / no_show
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

    focus_sessions = db.relationship('FocusSession', backref='reservation', lazy=True)
    reviews = db.relationship('Review', backref='reservation', lazy=True)
    violations = db.relationship('Violation', backref='reservation', lazy=True)

    def is_active_now(self):
        now = datetime.now()
        return self.status in ('active', 'pending') and self.start_time <= now < self.end_time

    def is_overdue(self):
        return self.status == 'active' and datetime.now() >= self.end_time


class FocusSession(BaseModel):
    __tablename__ = 'focus_session'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    reservation_id = db.Column(db.Integer, db.ForeignKey('reservation.id'), nullable=True)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=True)
    planned_minutes = db.Column(db.Integer, nullable=False)
    actual_minutes = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default='running')  # running / completed / abandoned
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)


class Review(BaseModel):
    __tablename__ = 'review'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    reservation_id = db.Column(db.Integer, db.ForeignKey('reservation.id'), nullable=False)
    room_id = db.Column(db.Integer, db.ForeignKey('room.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)  # 1-5
    content = db.Column(db.Text, nullable=False)
    is_visible = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)


class Announcement(BaseModel):
    __tablename__ = 'announcement'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    is_pinned = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)


class OperationLog(BaseModel):
    __tablename__ = 'operation_log'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    username = db.Column(db.String(80), default='')
    action = db.Column(db.String(100), nullable=False)
    target_type = db.Column(db.String(50), default='')
    target_id = db.Column(db.Integer, default=0)
    details = db.Column(db.Text, default='')
    ip_address = db.Column(db.String(50), default='')
    created_at = db.Column(db.DateTime, default=datetime.now)


class SystemConfig(BaseModel):
    __tablename__ = 'system_config'
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text, nullable=False)
    description = db.Column(db.String(255), default='')
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)


class Violation(BaseModel):
    __tablename__ = 'violation'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    reservation_id = db.Column(db.Integer, db.ForeignKey('reservation.id'), nullable=True)
    type = db.Column(db.String(50), nullable=False)  # no_show / other
    reason = db.Column(db.Text, default='')
    status = db.Column(db.String(20), default='active')  # active / resolved
    created_at = db.Column(db.DateTime, default=datetime.now)
    resolved_at = db.Column(db.DateTime, nullable=True)


class SensitiveWord(BaseModel):
    __tablename__ = 'sensitive_word'
    id = db.Column(db.Integer, primary_key=True)
    word = db.Column(db.String(100), unique=True, nullable=False)
    level = db.Column(db.String(20), default='medium')  # low / medium / high
    created_at = db.Column(db.DateTime, default=datetime.now)

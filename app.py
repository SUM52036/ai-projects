from flask import Flask
from models import db, Room, Seat, SystemConfig, SensitiveWord
from service import UserService, ConfigService, SeatService
from scheduler import NoShowScheduler
from datetime import datetime, timedelta
from sqlalchemy import text, inspect
import os
import mimetypes

# 加载本地 .env（不入库）中的配置，供本地开发读取密钥；线上平台通过环境变量注入
_env_file = os.path.join(os.path.abspath(os.path.dirname(__file__)), '.env')
if os.path.exists(_env_file):
    with open(_env_file, encoding='utf-8') as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith('#') and '=' in _line:
                _k, _v = _line.split('=', 1)
                os.environ.setdefault(_k.strip(), _v.strip().strip('"').strip("'"))

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'focus-room-secret-key')
app.debug = os.environ.get('FLASK_DEBUG', '1') == '1'
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'focus_room.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=12)
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'connect_args': {'detect_types': True, 'check_same_thread': False},
    'echo': False
}

mimetypes.add_type('font/woff', '.woff')
mimetypes.add_type('font/woff2', '.woff2')
mimetypes.add_type('application/font-woff', '.woff')
mimetypes.add_type('application/font-woff2', '.woff2')

db.init_app(app)
scheduler = NoShowScheduler(app, interval=60)


def init_data():
    with app.app_context():
        db.create_all()
        # 自动迁移：为 User 表补充新字段（SQLite 不支持 ADD COLUMN IF NOT EXISTS）
        inspector = inspect(db.engine)
        user_cols = [c['name'] for c in inspector.get_columns('user')]
        for col, col_def in [
            ('nickname', 'VARCHAR(80) DEFAULT ""'),
            ('phone', 'VARCHAR(20) DEFAULT ""'),
            ('email', 'VARCHAR(120) DEFAULT ""'),
            ('avatar', 'VARCHAR(200) DEFAULT ""'),
        ]:
            if col not in user_cols:
                db.session.execute(text(f'ALTER TABLE "user" ADD COLUMN {col} {col_def}'))
        db.session.commit()
        user, admin = UserService.find_or_create_demo_user()
        if not Room.query.first():
            r1 = Room(name='静心自习室 A', description='安静、适合深度学习', location='图书馆 3 楼', capacity=20)
            r2 = Room(name='讨论自习室 B', description='允许低声讨论', location='图书馆 4 楼', capacity=12)
            db.session.add_all([r1, r2])
            db.session.commit()
            for i in range(1, 5):
                db.session.add(Seat(room_id=r1.id, seat_number=f'A{i}'))
            for i in range(1, 5):
                db.session.add(Seat(room_id=r2.id, seat_number=f'B{i}'))
            db.session.commit()
        for k, v in ConfigService.DEFAULTS.items():
            if not SystemConfig.query.filter_by(key=k).first():
                db.session.add(SystemConfig(key=k, value=v, description='系统默认参数'))
        if not SensitiveWord.query.first():
            default_words = ['垃圾', '傻逼', '作弊', '广告', '反动', '色情']
            for w in default_words:
                db.session.add(SensitiveWord(word=w, level='high'))
        db.session.commit()
        try:
            SeatService.refresh_status()
        except Exception as e:
            print(f"[WARN] Seat status refresh failed (readonly db): {e}")


@app.context_processor
def inject_globals():
    STATUS_MAP = {
        'pending': '待开始',
        'active': '进行中',
        'completed': '已完成',
        'cancelled': '已取消',
        'no_show': '爽约',
        'running': '进行中',
        'abandoned': '已放弃',
        'available': '可用',
        'occupied': '占用',
        'maintenance': '维护中',
        'banned': '封禁',
        'resolved': '已处理'
    }

    def status_text(status):
        return STATUS_MAP.get(status, status)

    return {
        'config': ConfigService.get,
        'now': datetime.now(),
        'status_text': status_text
    }


from routes.public import register_public_routes
from routes.user import register_user_routes
from routes.admin import register_admin_routes
from routes.api import register_api_routes

register_public_routes(app)
register_user_routes(app)
register_admin_routes(app)
register_api_routes(app)


if __name__ == '__main__':
    init_data()
    scheduler.start()
    app.run(host=os.environ.get('HOST', '127.0.0.1'),
            port=int(os.environ.get('PORT', 5000)),
            debug=os.environ.get('FLASK_DEBUG', '1') == '1')

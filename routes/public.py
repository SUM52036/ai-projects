import os
from flask import request, redirect, url_for, session, flash, render_template, current_app
from sqlalchemy import func
from models import db, Room, Seat, FocusSession, Reservation, Review, Violation, User
from service import UserService, LogService, ReservationService, AnnouncementService, RoomService, ReviewService
from routes import login_required, user_required, get_client_ip, get_current_user
from datetime import datetime, timedelta


def register_public_routes(app):
    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '')
            res = UserService.login(username, password)
            if res['code'] == 0:
                session['user_id'] = res['data']['id']
                session['username'] = res['data']['username']
                session['role'] = res['data']['role']
                session.permanent = True
                LogService.log('用户登录', user=res['data']['username'], ip=get_client_ip())
                flash('登录成功', 'success')
                if res['data']['role'] == 'admin':
                    return redirect(url_for('admin_dashboard'))
                return redirect(url_for('index'))
            else:
                flash(res['message'], 'danger')
        return render_template('login.html')

    @app.route('/register', methods=['GET', 'POST'])
    def register():
        if request.method == 'POST':
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '')
            confirm_password = request.form.get('confirm_password', '')
            res = UserService.register(username, password, confirm_password)
            if res['code'] == 0:
                session['user_id'] = res['data']['id']
                session['username'] = res['data']['username']
                session['role'] = res['data']['role']
                session.permanent = True
                LogService.log('用户注册', user=res['data']['username'], ip=get_client_ip())
                flash('注册成功，欢迎使用！', 'success')
                return redirect(url_for('index'))
            else:
                flash(res['message'], 'danger')
        return render_template('register.html')

    @app.route('/logout')
    def logout():
        user = get_current_user()
        LogService.log('用户登出', user=user, ip=get_client_ip())
        session.clear()
        flash('已退出登录', 'info')
        return redirect(url_for('login'))

    @app.route('/profile', methods=['GET', 'POST'])
    @login_required
    def profile():
        user = get_current_user()
        if request.method == 'POST':
            action = request.form.get('action')
            if action == 'change_password':
                old_password = request.form.get('old_password', '')
                new_password = request.form.get('new_password', '')
                confirm_password = request.form.get('confirm_password', '')
                if user.password != old_password:
                    flash('原密码错误', 'danger')
                elif len(new_password) < 6:
                    flash('新密码长度至少6位', 'danger')
                elif new_password != confirm_password:
                    flash('两次输入的新密码不一致', 'danger')
                else:
                    user.password = new_password
                    db.session.commit()
                    flash('密码修改成功', 'success')
            elif action == 'update_profile':
                user.nickname = request.form.get('nickname', '').strip()
                user.phone = request.form.get('phone', '').strip()
                user.email = request.form.get('email', '').strip()
                db.session.commit()
                flash('资料更新成功', 'success')
            elif action == 'upload_avatar':
                file = request.files.get('avatar')
                if file and file.filename:
                    upload_dir = os.path.join(current_app.static_folder, 'images', 'avatars')
                    os.makedirs(upload_dir, exist_ok=True)
                    # 统一保存为 jpg
                    target = os.path.join(upload_dir, f'user_{user.id}.jpg')
                    file.save(target)
                    user.avatar = f'images/avatars/user_{user.id}.jpg'
                    db.session.commit()
                    flash('头像上传成功', 'success')
                else:
                    flash('请选择图片文件', 'danger')
            elif action == 'delete_review':
                review_id = request.form.get('review_id', type=int)
                if review_id:
                    review = Review.query.get(review_id)
                    if review and review.user_id == user.id:
                        db.session.delete(review)
                        db.session.commit()
                        flash('评价已删除', 'success')
                    else:
                        flash('无权操作', 'danger')
            return redirect(url_for('profile'))

        # === 统计数据 ===
        now = datetime.now()
        week_start = now - timedelta(days=now.weekday())  # 本周一
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        # 基础统计
        total_focus = FocusSession.query.filter_by(user_id=user.id, status='completed').count()
        total_minutes = db.session.query(func.sum(FocusSession.actual_minutes)).filter(
            FocusSession.user_id == user.id, FocusSession.status == 'completed'
        ).scalar() or 0
        total_reservations = Reservation.query.filter_by(user_id=user.id).count()

        # 本周/本月统计
        week_minutes = db.session.query(func.sum(FocusSession.actual_minutes)).filter(
            FocusSession.user_id == user.id, FocusSession.status == 'completed',
            FocusSession.start_time >= week_start
        ).scalar() or 0
        month_minutes = db.session.query(func.sum(FocusSession.actual_minutes)).filter(
            FocusSession.user_id == user.id, FocusSession.status == 'completed',
            FocusSession.start_time >= month_start
        ).scalar() or 0
        week_reservations = Reservation.query.filter(
            Reservation.user_id == user.id, Reservation.created_at >= week_start
        ).count()
        month_reservations = Reservation.query.filter(
            Reservation.user_id == user.id, Reservation.created_at >= month_start
        ).count()

        # 番茄钟完成数
        pomodoro_count = FocusSession.query.filter(
            FocusSession.user_id == user.id, FocusSession.status == 'completed',
            FocusSession.planned_minutes == 25
        ).count()

        # 连续学习天数
        focus_dates = db.session.query(
            func.date(FocusSession.start_time).label('d')
        ).filter(
            FocusSession.user_id == user.id, FocusSession.status == 'completed'
        ).distinct().all()
        focus_date_set = {str(r[0]) for r in focus_dates}
        streak_days = 0
        check_date = now.date()
        while str(check_date) in focus_date_set:
            streak_days += 1
            check_date -= timedelta(days=1)

        # 月度数据（最近6个月）
        monthly_data = []
        for i in range(5, -1, -1):
            m_start = (now.replace(day=1) - timedelta(days=30 * i)).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            if i == 0:
                m_end = now
            else:
                m_end = (m_start + timedelta(days=32)).replace(day=1, hour=0, minute=0, second=0, microsecond=0) - timedelta(seconds=1)
            m_minutes = db.session.query(func.sum(FocusSession.actual_minutes)).filter(
                FocusSession.user_id == user.id, FocusSession.status == 'completed',
                FocusSession.start_time >= m_start, FocusSession.start_time <= m_end
            ).scalar() or 0
            monthly_data.append({
                'label': m_start.strftime('%m月'),
                'minutes': int(m_minutes)
            })

        # 周度数据（最近4周）
        weekly_data = []
        for i in range(3, -1, -1):
            w_start = week_start - timedelta(weeks=i)
            w_end = w_start + timedelta(days=6, hours=23, minutes=59, seconds=59)
            w_minutes = db.session.query(func.sum(FocusSession.actual_minutes)).filter(
                FocusSession.user_id == user.id, FocusSession.status == 'completed',
                FocusSession.start_time >= w_start, FocusSession.start_time <= w_end
            ).scalar() or 0
            weekly_data.append({
                'label': f'第{4-i}周',
                'minutes': int(w_minutes)
            })

        # 日历热力图数据（最近84天）
        heatmap_data = {}
        for i in range(83, -1, -1):
            d = (now.date() - timedelta(days=i))
            d_str = d.strftime('%Y-%m-%d')
            d_minutes = db.session.query(func.sum(FocusSession.actual_minutes)).filter(
                FocusSession.user_id == user.id, FocusSession.status == 'completed',
                func.date(FocusSession.start_time) == d_str
            ).scalar() or 0
            heatmap_data[d_str] = int(d_minutes)

        # 预处理热力图（最近12周 = 84天，按周分组，每周7天，周一为行首）
        heatmap_weeks = []
        today_weekday = now.date().weekday()
        for w in range(11, -1, -1):
            week_days = []
            for d in range(7):
                day_idx = today_weekday - d + w * 7
                if 0 <= day_idx < 84:
                    date_obj = now.date() - timedelta(days=day_idx)
                    d_str = date_obj.strftime('%Y-%m-%d')
                    mins = heatmap_data.get(d_str, 0)
                    if mins == 0:
                        level = 0
                    elif mins < 30:
                        level = 1
                    elif mins < 60:
                        level = 2
                    elif mins < 120:
                        level = 3
                    else:
                        level = 4
                    week_days.append({'date': d_str, 'minutes': mins, 'level': level})
                elif day_idx < 0:
                    week_days.append({'date': '', 'minutes': 0, 'level': 0})
            if week_days:
                heatmap_weeks.append(week_days)

        # 违规记录
        violations = Violation.query.filter_by(user_id=user.id).order_by(Violation.created_at.desc()).all()

        # 评价记录
        reviews = Review.query.filter_by(user_id=user.id).order_by(Review.created_at.desc()).all()
        # 为每条评价关联自习室名
        review_rooms = {}
        for rv in reviews:
            room = Room.query.get(rv.room_id)
            review_rooms[rv.id] = room.name if room else '-'

        return render_template('profile.html', user=user,
                               total_focus=total_focus,
                               total_minutes=int(total_minutes),
                               total_reservations=total_reservations,
                               week_minutes=int(week_minutes),
                               month_minutes=int(month_minutes),
                               week_reservations=week_reservations,
                               month_reservations=month_reservations,
                               pomodoro_count=pomodoro_count,
                               streak_days=streak_days,
                               monthly_data=monthly_data,
                               weekly_data=weekly_data,
                               heatmap_data=heatmap_data,
                               heatmap_weeks=heatmap_weeks,
                               violations=violations,
                               reviews=reviews,
                               review_rooms=review_rooms)

    @app.route('/')
    @user_required
    def index():
        ReservationService.complete_expired()
        user = get_current_user()
        announcements = AnnouncementService.list_active()[:3]
        rooms = RoomService.list_rooms()
        for r in rooms:
            r['available'] = Room.query.get(r['id']).available_seats_count()

        # 首页数据卡片
        now = datetime.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = now - timedelta(days=now.weekday())

        today_reservations = Reservation.query.filter(
            Reservation.user_id == user.id,
            Reservation.status.in_(['active', 'pending']),
            Reservation.start_time >= today_start
        ).count()

        week_focus_minutes = db.session.query(func.sum(FocusSession.actual_minutes)).filter(
            FocusSession.user_id == user.id, FocusSession.status == 'completed',
            FocusSession.start_time >= week_start
        ).scalar() or 0

        # 热门自习室（预约最多）
        popular_room = db.session.query(
            Reservation.seat_id, func.count(Reservation.id).label('cnt')
        ).filter(Reservation.status != 'cancelled').group_by(Reservation.seat_id).order_by(func.count(Reservation.id).desc()).first()
        popular_room_name = '-'
        if popular_room:
            seat = Seat.query.get(popular_room[0])
            if seat:
                room = Room.query.get(seat.room_id)
                popular_room_name = room.name if room else '-'

        return render_template('index.html', user=user, rooms=rooms, announcements=announcements,
                               today_reservations=today_reservations,
                               week_focus_minutes=int(week_focus_minutes),
                               popular_room_name=popular_room_name)

import os
from flask import request, redirect, url_for, session, jsonify, flash, render_template, current_app
from models import User, Room, Seat, Reservation, Announcement, Violation, db
from service import (
    UserService, RoomService, SeatService, ReservationService,
    ReviewService, AnnouncementService, LogService,
    ViolationService, NoShowService, SensitiveWordService
)
from routes import admin_required
from datetime import datetime, timedelta
from sqlalchemy import func
import io
import openpyxl
from openpyxl.styles import Font, Alignment


def save_room_image(room_id, file_storage):
    """保存自习室封面图，统一命名为 room{id}.jpg"""
    if file_storage and file_storage.filename:
        img_dir = os.path.join(current_app.static_folder, 'images')
        os.makedirs(img_dir, exist_ok=True)
        ext = os.path.splitext(file_storage.filename)[1].lower()
        # 统一保存为 .jpg（实际内容按上传格式）
        target = os.path.join(img_dir, f'room{room_id}.jpg')
        file_storage.save(target)
        return True
    return False


def register_admin_routes(app):
    @app.route('/admin')
    @admin_required
    def admin_dashboard():
        today = datetime.now().date()
        total_reservations = Reservation.query.count()
        no_show_count = Reservation.query.filter_by(status='no_show').count()
        violation_rate = round((no_show_count / total_reservations * 100), 1) if total_reservations > 0 else 0

        stats = {
            'users': User.query.count(),
            'today_reservations': Reservation.query.filter(func.date(Reservation.created_at) == today).count(),
            'reservations': total_reservations,
            'violation_rate': violation_rate,
            'rooms': Room.query.count(),
            'seats': Seat.query.count(),
            'no_shows': no_show_count,
            'active_reservations': Reservation.query.filter(Reservation.status.in_(['active', 'pending'])).count(),
            'violations': Violation.query.filter_by(status='active').count(),
            'announcements': Announcement.query.count()
        }

        # 预约趋势（近7天）
        days = 7
        trend_dates = []
        trend_values = []
        for i in range(days - 1, -1, -1):
            d = today - timedelta(days=i)
            trend_dates.append(d.strftime('%m-%d'))
            cnt = Reservation.query.filter(func.date(Reservation.created_at) == d).count()
            trend_values.append(cnt)

        # 自习室预约分布
        room_dist = (
            db.session.query(Room.name, func.count(Reservation.id))
            .outerjoin(Seat, Seat.room_id == Room.id)
            .outerjoin(Reservation, Reservation.seat_id == Seat.id)
            .group_by(Room.id, Room.name)
            .all()
        )
        room_names = [r[0] for r in room_dist]
        room_counts = [r[1] for r in room_dist]

        return render_template('admin/dashboard.html', stats=stats,
                               trend_dates=trend_dates, trend_values=trend_values,
                               room_names=room_names, room_counts=room_counts)

    @app.route('/admin/users')
    @admin_required
    def admin_users():
        page = request.args.get('page', 1, type=int)
        data = UserService.list_users(page=page, per_page=15)
        return render_template('admin/users.html', users=data['items'], pagination=data)

    @app.route('/admin/user/<int:user_id>/toggle', methods=['POST'])
    @admin_required
    def admin_user_toggle(user_id):
        res = UserService.toggle_user_status(user_id)
        flash(res['message'], 'success' if res['code'] == 0 else 'danger')
        return redirect(url_for('admin_users'))

    @app.route('/admin/rooms')
    @admin_required
    def admin_rooms():
        rooms = RoomService.list_rooms(include_inactive=True)
        return render_template('admin/rooms.html', rooms=rooms)

    @app.route('/admin/room/create', methods=['POST'])
    @admin_required
    def admin_room_create():
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        location = request.form.get('location', '').strip()
        capacity = request.form.get('capacity', 0, type=int)
        res = RoomService.create_room(name, description, location, capacity)
        if res['code'] == 0:
            room_id = res['data']['id']
            save_room_image(room_id, request.files.get('image'))
        flash(res['message'], 'success' if res['code'] == 0 else 'danger')
        return redirect(url_for('admin_rooms'))

    @app.route('/admin/room/<int:room_id>/edit', methods=['POST'])
    @admin_required
    def admin_room_edit(room_id):
        res = RoomService.update_room(
            room_id,
            name=request.form.get('name', '').strip(),
            description=request.form.get('description', '').strip(),
            location=request.form.get('location', '').strip(),
            capacity=request.form.get('capacity', 0, type=int),
            is_active=request.form.get('is_active') == 'on'
        )
        if res['code'] == 0:
            save_room_image(room_id, request.files.get('image'))
        flash(res['message'], 'success' if res['code'] == 0 else 'danger')
        return redirect(url_for('admin_rooms'))

    @app.route('/admin/room/<int:room_id>/delete', methods=['POST'])
    @admin_required
    def admin_room_delete(room_id):
        res = RoomService.delete_room(room_id)
        flash(res['message'], 'success' if res['code'] == 0 else 'danger')
        return redirect(url_for('admin_rooms'))

    @app.route('/admin/seats')
    @admin_required
    def admin_seats():
        room_id = request.args.get('room_id', type=int)
        rooms = RoomService.list_rooms(include_inactive=True)
        seats = SeatService.list_seats(room_id=room_id)
        # 按自习室分组
        seats_by_room = {}
        for s in seats:
            seats_by_room.setdefault(s.room_id, []).append(s)
        return render_template('admin/seats.html', seats=seats, rooms=rooms,
                               room_id=room_id, seats_by_room=seats_by_room)

    @app.route('/admin/seat/create', methods=['POST'])
    @admin_required
    def admin_seat_create():
        room_id = request.form.get('room_id', type=int)
        seat_number = request.form.get('seat_number', '').strip()
        res = SeatService.create_seat(room_id, seat_number)
        flash(res['message'], 'success' if res['code'] == 0 else 'danger')
        return redirect(url_for('admin_seats', room_id=room_id))

    @app.route('/admin/seat/<int:seat_id>/status', methods=['POST'])
    @admin_required
    def admin_seat_status(seat_id):
        status = request.form.get('status')
        res = SeatService.update_seat_status(seat_id, status)
        return jsonify(res)

    @app.route('/admin/seat/<int:seat_id>/delete', methods=['POST'])
    @admin_required
    def admin_seat_delete(seat_id):
        room_id = request.form.get('room_id', type=int)
        res = SeatService.delete_seat(seat_id)
        flash(res['message'], 'success' if res['code'] == 0 else 'danger')
        return redirect(url_for('admin_seats', room_id=room_id))

    @app.route('/admin/reservations')
    @admin_required
    def admin_reservations():
        page = request.args.get('page', 1, type=int)
        status = request.args.get('status', '')
        data = ReservationService.list_all(status=status or None, page=page, per_page=15)
        return render_template('admin/reservations.html', reservations=data['items'], pagination=data,
                               status=status)

    @app.route('/admin/reservations_test')
    @admin_required
    def admin_reservations_test():
        try:
            page = request.args.get('page', 1, type=int)
            status = request.args.get('status', '')
            data = ReservationService.list_all(status=status or None, page=page, per_page=15)
            return '<pre>' + str(data) + '</pre>'
        except Exception as e:
            import traceback
            return '<pre>Error: ' + str(e) + '\n' + traceback.format_exc() + '</pre>'

    @app.route('/admin/reservation/<int:reservation_id>/cancel', methods=['POST'])
    @admin_required
    def admin_reservation_cancel(reservation_id):
        res = ReservationService.cancel(reservation_id)
        flash(res['message'], 'success' if res['code'] == 0 else 'danger')
        return redirect(url_for('admin_reservations'))

    @app.route('/admin/reservation/<int:reservation_id>/no_show', methods=['POST'])
    @admin_required
    def admin_reservation_no_show(reservation_id):
        res = NoShowService.mark_no_show(reservation_id)
        flash(res['message'], 'success' if res['code'] == 0 else 'danger')
        return redirect(url_for('admin_reservations'))

    @app.route('/admin/violations')
    @admin_required
    def admin_violations():
        page = request.args.get('page', 1, type=int)
        data = ViolationService.list_all(page=page, per_page=15)
        return render_template('admin/violations.html', violations=data['items'], pagination=data)

    @app.route('/admin/violation/<int:violation_id>/resolve', methods=['POST'])
    @admin_required
    def admin_violation_resolve(violation_id):
        res = ViolationService.resolve(violation_id)
        flash(res['message'], 'success' if res['code'] == 0 else 'danger')
        return redirect(url_for('admin_violations'))

    @app.route('/admin/reviews')
    @admin_required
    def admin_reviews():
        page = request.args.get('page', 1, type=int)
        room_id = request.args.get('room_id', 0, type=int)
        data = ReviewService.list_reviews(room_id=room_id or None, page=page, per_page=15, include_hidden=True)
        rooms = Room.query.order_by(Room.id.asc()).all()
        return render_template('admin/reviews.html', reviews=data['items'], pagination=data, rooms=rooms)

    @app.route('/admin/review/<int:review_id>/delete', methods=['POST'])
    @admin_required
    def admin_review_delete(review_id):
        res = ReviewService.delete(review_id)
        flash(res['message'], 'success' if res['code'] == 0 else 'danger')
        return redirect(url_for('admin_reviews'))

    @app.route('/admin/announcements')
    @admin_required
    def admin_announcements():
        page = request.args.get('page', 1, type=int)
        data = AnnouncementService.list_all(page=page, per_page=15)
        return render_template('admin/announcements.html', items=data['items'], pagination=data)

    @app.route('/admin/announcement/create', methods=['POST'])
    @admin_required
    def admin_announcement_create():
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        is_pinned = request.form.get('is_pinned') == 'on'
        res = AnnouncementService.create(title, content, is_pinned)
        flash(res['message'], 'success' if res['code'] == 0 else 'danger')
        return redirect(url_for('admin_announcements'))

    @app.route('/admin/announcement/<int:ann_id>/edit', methods=['POST'])
    @admin_required
    def admin_announcement_edit(ann_id):
        res = AnnouncementService.update(
            ann_id,
            title=request.form.get('title', '').strip(),
            content=request.form.get('content', '').strip(),
            is_pinned=request.form.get('is_pinned') == 'on',
            is_active=request.form.get('is_active') == 'on'
        )
        flash(res['message'], 'success' if res['code'] == 0 else 'danger')
        return redirect(url_for('admin_announcements'))

    @app.route('/admin/announcement/<int:ann_id>/delete', methods=['POST'])
    @admin_required
    def admin_announcement_delete(ann_id):
        res = AnnouncementService.delete(ann_id)
        flash(res['message'], 'success' if res['code'] == 0 else 'danger')
        return redirect(url_for('admin_announcements'))

    @app.route('/admin/logs')
    @admin_required
    def admin_logs():
        page = request.args.get('page', 1, type=int)
        data = LogService.list_logs(page=page, per_page=20)
        return render_template('admin/logs.html', logs=data['items'], pagination=data)

    @app.route('/admin/sensitive_words', methods=['GET', 'POST'])
    @admin_required
    def admin_sensitive_words():
        if request.method == 'POST':
            word = request.form.get('word', '').strip()
            level = request.form.get('level', 'medium')
            res = SensitiveWordService.add_word(word, level)
            flash(res['message'], 'success' if res['code'] == 0 else 'danger')
            return redirect(url_for('admin_sensitive_words'))
        words = SensitiveWordService.list_words()
        return render_template('admin/sensitive_words.html', words=words)

    @app.route('/admin/sensitive_word/<int:word_id>/delete', methods=['POST'])
    @admin_required
    def admin_sensitive_word_delete(word_id):
        res = SensitiveWordService.delete_word(word_id)
        flash(res['message'], 'success' if res['code'] == 0 else 'danger')
        return redirect(url_for('admin_sensitive_words'))

    @app.route('/admin/export/reservations')
    @admin_required
    def admin_export_reservations():
        reservations = Reservation.query.order_by(Reservation.id.desc()).all()
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = '预约记录'
        headers = ['ID', '用户', '自习室', '座位', '开始时间', '结束时间', '时长(分钟)', '状态', '创建时间']
        ws.append(headers)
        for h in ws[1]:
            h.font = Font(bold=True)
            h.alignment = Alignment(horizontal='center')
        for r in reservations:
            ws.append([
                r.id,
                r.user.username if r.user else '',
                r.seat.room.name if r.seat and r.seat.room else '',
                r.seat.seat_number if r.seat else '',
                r.start_time.strftime('%Y-%m-%d %H:%M:%S') if r.start_time else '',
                r.end_time.strftime('%Y-%m-%d %H:%M:%S') if r.end_time else '',
                r.duration_minutes,
                r.status,
                r.created_at.strftime('%Y-%m-%d %H:%M:%S') if r.created_at else ''
            ])
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        filename = f'reservations_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        return output, 200, {
            'Content-Type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'Content-Disposition': f'attachment; filename={filename}'
        }

    @app.route('/admin/export/users')
    @admin_required
    def admin_export_users():
        users = User.query.order_by(User.id.desc()).all()
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = '用户列表'
        headers = ['ID', '用户名', '角色', '状态', '创建时间']
        ws.append(headers)
        for h in ws[1]:
            h.font = Font(bold=True)
            h.alignment = Alignment(horizontal='center')
        for u in users:
            ws.append([
                u.id,
                u.username,
                u.role,
                u.status,
                u.created_at.strftime('%Y-%m-%d %H:%M:%S') if u.created_at else ''
            ])
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        filename = f'users_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        return output, 200, {
            'Content-Type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'Content-Disposition': f'attachment; filename={filename}'
        }

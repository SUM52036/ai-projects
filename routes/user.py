from flask import request, redirect, url_for, session, jsonify, flash, abort, render_template
from models import db, Room, Seat, Reservation, Review, FocusSession
from service import RoomService, SeatService, ReservationService, FocusService, ReviewService, AnnouncementService, Result
from routes import user_required, get_current_user
from datetime import datetime, timedelta


def register_user_routes(app):
    @app.route('/rooms')
    @user_required
    def rooms():
        rooms = RoomService.list_rooms()
        for r in rooms:
            r['available'] = Room.query.get(r['id']).available_seats_count()
        return render_template('rooms.html', rooms=rooms)

    @app.route('/room/<int:room_id>')
    @user_required
    def room_detail(room_id):
        ReservationService.complete_expired()
        room = Room.query.get_or_404(room_id)
        seats = Seat.query.filter_by(room_id=room_id).order_by(Seat.seat_number.asc()).all()
        SeatService.refresh_status()
        reviews_data = ReviewService.list_reviews(room_id=room_id, page=1, per_page=10)
        avg_rating = db.session.query(db.func.avg(Review.rating)).filter_by(room_id=room_id, is_visible=True).scalar()
        avg_rating = round(avg_rating, 1) if avg_rating else 0
        active_rooms = Room.query.filter_by(is_active=True).order_by(Room.name.asc()).all()
        now = datetime.now()
        return render_template('room.html', room=room, seats=seats,
                               reviews=reviews_data['items'], avg_rating=avg_rating,
                               reviews_total=reviews_data['total'], rooms=active_rooms,
                               default_date=now.strftime('%Y-%m-%d'),
                               default_start=(now + timedelta(minutes=30)).strftime('%H:%M'),
                               default_end=(now + timedelta(minutes=90)).strftime('%H:%M'))

    @app.route('/api/seats/<int:room_id>')
    @user_required
    def api_seats(room_id):
        SeatService.refresh_status()
        seats = Seat.query.filter_by(room_id=room_id).order_by(Seat.seat_number.asc()).all()
        data = []
        for s in seats:
            item = s.to_dict()
            item['current_reservation'] = None
            if s.status == 'occupied':
                r = Reservation.query.filter(
                    Reservation.seat_id == s.id,
                    Reservation.status.in_(['active', 'pending'])
                ).order_by(Reservation.start_time.desc()).first()
                if r:
                    item['current_reservation'] = r.to_dict()
            data.append(item)
        return jsonify(Result.ok(data=data))

    @app.route('/book/<int:seat_id>', methods=['GET', 'POST'])
    @user_required
    def book_seat(seat_id):
        user = get_current_user()
        seat = Seat.query.get_or_404(seat_id)
        if seat.status == 'maintenance':
            flash('座位维护中', 'danger')
            return redirect(url_for('room_detail', room_id=seat.room_id))
        if request.method == 'POST':
            start_date = request.form.get('start_date')
            start_time = request.form.get('start_time')
            duration = int(request.form.get('duration', 60))
            try:
                start = datetime.strptime(f'{start_date} {start_time}', '%Y-%m-%d %H:%M')
            except ValueError:
                flash('时间格式错误', 'danger')
                return redirect(url_for('book_seat', seat_id=seat_id))
            res = ReservationService.book(user.id, seat_id, start, duration)
            if res['code'] == 0:
                flash(res['message'], 'success')
                return redirect(url_for('reservations'))
            else:
                flash(res['message'], 'danger')
                return render_template('book.html', seat=seat,
                                       default_start=start,
                                       last_date=start_date,
                                       last_time=start_time)
        now = datetime.now().replace(second=0, microsecond=0)
        default_start = now + timedelta(minutes=30)
        max_date = (now + timedelta(days=7)).strftime('%Y-%m-%d')
        return render_template('book.html', seat=seat, default_start=default_start, max_date=max_date)

    @app.route('/reservations')
    @user_required
    def reservations():
        ReservationService.complete_expired()
        user = get_current_user()
        page = request.args.get('page', 1, type=int)
        data = ReservationService.list_user_reservations(user.id, page=page, per_page=10)
        completed_ids = [r.id for r in data['items'] if r.status == 'completed']
        reviewed_ids = set()
        if completed_ids:
            for r in Review.query.filter(Review.reservation_id.in_(completed_ids)).all():
                reviewed_ids.add(r.reservation_id)
        return render_template('reservations.html', reservations=data['items'], pagination=data,
                               reviewed_ids=reviewed_ids)

    @app.route('/reservation/<int:reservation_id>/cancel', methods=['POST'])
    @user_required
    def cancel_reservation(reservation_id):
        user = get_current_user()
        res = ReservationService.cancel(reservation_id, user_id=user.id)
        flash(res['message'], 'success' if res['code'] == 0 else 'danger')
        return redirect(url_for('reservations'))

    @app.route('/reservation/<int:reservation_id>/edit', methods=['GET', 'POST'])
    @user_required
    def edit_reservation(reservation_id):
        user = get_current_user()
        reservation = Reservation.query.get_or_404(reservation_id)
        if reservation.user_id != user.id:
            abort(403)
        if reservation.status not in ('pending', 'active'):
            flash('仅可修改待开始或进行中的预约', 'danger')
            return redirect(url_for('reservations'))
        rooms = Room.query.filter_by(is_active=True).all()
        if request.method == 'POST':
            start_date = request.form.get('start_date')
            start_time = request.form.get('start_time')
            duration = int(request.form.get('duration', 60))
            seat_id = int(request.form.get('seat_id'))
            try:
                start = datetime.strptime(f'{start_date} {start_time}', '%Y-%m-%d %H:%M')
            except ValueError:
                flash('时间格式错误', 'danger')
                return redirect(url_for('edit_reservation', reservation_id=reservation_id))
            res = ReservationService.modify(reservation_id, user.id, seat_id=seat_id,
                                            start_time=start, duration_minutes=duration)
            flash(res['message'], 'success' if res['code'] == 0 else 'danger')
            if res['code'] == 0:
                return redirect(url_for('reservations'))
        now = datetime.now().replace(second=0, microsecond=0)
        return render_template('edit_reservation.html', reservation=reservation,
                               rooms=rooms, now=now,
                               today=now.strftime('%Y-%m-%d'),
                               max_date=(now + timedelta(days=7)).strftime('%Y-%m-%d'))

    @app.route('/focus/<int:reservation_id>')
    @user_required
    def focus_page(reservation_id):
        user = get_current_user()
        reservation = Reservation.query.get_or_404(reservation_id)
        if reservation.user_id != user.id:
            abort(403)
        return render_template('focus.html', reservation=reservation)

    @app.route('/focus/sessions')
    @user_required
    def focus_sessions():
        user = get_current_user()
        page = request.args.get('page', 1, type=int)
        data = FocusService.list_user_sessions(user.id, page=page, per_page=10)
        # 学习排行榜：只取前 5 名，合并展示在专注记录页顶部（不再单独设排行榜页面）
        leaderboard_data = FocusService.leaderboard(period='week', limit=5)

        return render_template('focus_sessions.html', sessions=data['items'], pagination=data,
                               leaderboard=leaderboard_data.get('items', []))

    @app.route('/reviews')
    @user_required
    def reviews():
        page = request.args.get('page', 1, type=int)
        room_id = request.args.get('room_id', 0, type=int)
        data = ReviewService.list_reviews(room_id=room_id or None, page=page, per_page=10)
        rooms = Room.query.order_by(Room.id.asc()).all()
        return render_template('reviews.html', reviews=data['items'], pagination=data,
                               rooms=rooms, current_room=room_id)

    @app.route('/review/<int:reservation_id>', methods=['GET', 'POST'])
    @user_required
    def review_page(reservation_id):
        user = get_current_user()
        reservation = Reservation.query.get_or_404(reservation_id)
        if reservation.user_id != user.id or reservation.status != 'completed':
            abort(403)
        if request.method == 'POST':
            rating = int(request.form.get('rating', 5))
            content = request.form.get('content', '').strip()
            res = ReviewService.create(user.id, reservation_id, rating, content)
            flash(res['message'], 'success' if res['code'] == 0 else 'danger')
            if res['code'] == 0:
                return redirect(url_for('reservations'))
        return render_template('review.html', reservation=reservation)

    @app.route('/announcements')
    @user_required
    def announcements():
        page = request.args.get('page', 1, type=int)
        data = AnnouncementService.list_all(page=page, per_page=10)
        return render_template('announcements.html', items=data['items'], pagination=data)

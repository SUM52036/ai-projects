from flask import request, jsonify, render_template
from service import SeatService, ReservationService, FocusService, Result
from routes import login_required, user_required, get_current_user
from datetime import datetime
from openai import OpenAI


DEEPSEEK_MODEL = 'deepseek-v4-flash'
DEEPSEEK_BASE_URL = 'https://api.deepseek.com'


def register_api_routes(app):
    @app.route('/api/focus/start', methods=['POST'])
    @user_required
    def api_focus_start():
        user = get_current_user()
        data = request.get_json() or {}
        reservation_id = data.get('reservation_id')
        planned = data.get('planned_minutes', 25)
        res = FocusService.start(user.id, reservation_id, planned)
        return jsonify(res)

    @app.route('/api/focus/stop', methods=['POST'])
    @user_required
    def api_focus_stop():
        user = get_current_user()
        data = request.get_json() or {}
        session_id = data.get('session_id')
        res = FocusService.stop(session_id, user.id)
        return jsonify(res)

    @app.route('/api/refresh', methods=['POST'])
    @login_required
    def api_refresh_seats():
        SeatService.refresh_status()
        ReservationService.complete_expired()
        return jsonify(Result.ok(message='刷新成功'))

    @app.route('/api/health')
    def api_health():
        return jsonify(Result.ok(data={'status': 'ok', 'time': datetime.now().isoformat()}))

    @app.route('/api/ai/chat', methods=['POST'])
    @login_required
    def ai_chat():
        try:
            data = request.json
            message = data.get('message', '').strip()
            api_key = (data.get('api_key') or '').strip()
            if not message:
                return jsonify({'code': 1, 'message': '请输入问题'})
            if not api_key:
                return jsonify({'code': 2, 'message': '请先填写你的 DeepSeek API Key'})

            client = OpenAI(api_key=api_key, base_url=DEEPSEEK_BASE_URL, timeout=30, max_retries=2)
            response = client.chat.completions.create(
                model=DEEPSEEK_MODEL,
                messages=[
                    {'role': 'system', 'content': '你是一个学习助手，名字叫"学习助手"。你擅长解答各种学科的作业问题，包括数学、物理、化学、英语等。请用清晰易懂的方式回答用户的问题，提供详细的解题步骤和思路。如果用户询问关于当前系统的问题，请礼貌地拒绝，并引导用户询问学习相关的问题。\n\n输出格式要求（必须严格遵守）：\n1. 禁止使用任何 Markdown 符号，包括 #、*、**、` 等，直接用纯文本作答。\n2. 古诗、词、文言文原文：不要加任何序号，按原文每一句单独一行完整分行呈现，不加项目符号；注释、翻译、赏析也分行书写，不要编号分点。\n3. 数学、物理、化学等理科的解题步骤：可以按 "1. "、"2. "、"3. " 编号，每个步骤单独一行。\n4. 英语范文、作文、短文、对话：保持完整段落，不要拆成分点或编号条目，段落之间换行即可。\n5. 单词释义、语法要点、知识点归纳：可以分点，用 "1. "、"2. "、"3. " 编号，每点单独一行。\n6. 严禁把一个完整的句子拆成多个独立的编号条目；每个编号条目必须是完整、独立的信息点。\n7. 按内容需要换行，不要把所有内容挤在同一行。'},
                    {'role': 'user', 'content': message}
                ],
                max_tokens=2048,
                temperature=0.7
            )
            reply = response.choices[0].message.content.strip()
            return jsonify({'code': 0, 'data': {'reply': reply}})
        except Exception as e:
            text = str(e)
            if '401' in text or 'Authentication' in text or 'invalid_api_key' in text:
                return jsonify({'code': 2, 'message': 'API Key 无效或已失效，请检查后重新填写'})
            return jsonify({'code': 1, 'message': f'AI助手暂时不可用: {text}'})

    @app.errorhandler(404)
    def not_found(e):
        return render_template('error.html', code=404, message='页面不存在'), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('error.html', code=403, message='无权访问'), 403

    @app.errorhandler(500)
    def server_error(e):
        import traceback
        app.logger.error(f'500 Error: {str(e)}')
        app.logger.error(traceback.format_exc())
        return render_template('error.html', code=500, message='服务器内部错误'), 500

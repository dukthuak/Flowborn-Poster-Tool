import sys
from flask import Flask, request, jsonify
import requests
import secrets
import hashlib
from datetime import datetime, timedelta

sys.stdout.reconfigure(encoding='utf-8')
app = Flask(__name__)

TELEGRAM_BOT_TOKEN = '8975434108:AAGyBpxJksB2yvGvLX4xc-8juSaO7gvTGTE'
TELEGRAM_CHAT_ID = '8686465905'
ADMIN_PASSWORD = 'admin123'

accounts = {}
licenses = {}
used_trials = []

VIETQR_BANK_CODE = 'MB'
VIETQR_BANK_ACCOUNT = 'YOUR_ACCOUNT'
VIETQR_BANK_NAME = 'NGUYEN VAN A'
VIETQR_API_TOKEN = 'YOUR_VIETQR_TOKEN'

PLAN_AMOUNT = {
    'week': 30000,
    'month': 80000,
}


def send_telegram_message(text):
    if not TELEGRAM_BOT_TOKEN or 'YOUR_BOT_TOKEN' in TELEGRAM_BOT_TOKEN:
        print(f"[TELEGRAM] {text}")
        return False

    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {
            'chat_id': TELEGRAM_CHAT_ID,
            'text': text,
            'parse_mode': 'HTML'
        }
        response = requests.post(url, json=payload, timeout=10)
        return response.status_code == 200
    except Exception as e:
        print(f"Error sending Telegram: {e}")
        return False


def require_admin(f):
    def decorated(*args, **kwargs):
        data = request.get_json(silent=True) or {}
        password = data.get('admin_password', '')
        if not ADMIN_PASSWORD or password != ADMIN_PASSWORD:
            return jsonify({'success': False, 'message': 'Không có quyền admin'}), 401
        return f(*args, **kwargs)
    decorated.__name__ = f.__name__
    return decorated


@app.route('/api/licenses', methods=['GET'])
def get_licenses():
    return jsonify({
        'licenses': licenses,
        'accounts': accounts,
        'used_trials': used_trials,
        'web_licenses': licenses
    })


@app.route('/api/data', methods=['GET'])
def get_data():
    return jsonify({
        'licenses': licenses,
        'accounts': accounts,
        'used_trials': used_trials,
        'web_licenses': licenses
    })


@app.route('/api/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        username = data.get('username', '').lower().strip()
        password = data.get('password', '')
        display_name = data.get('display_name', '')
        plan = data.get('plan', 'week')

        if not username or not password:
            return jsonify({'success': False, 'message': 'Thiếu thông tin đăng ký'}), 400

        if len(username) < 3:
            return jsonify({'success': False, 'message': 'Tên đăng nhập phải có ít nhất 3 ký tự'}), 400

        if len(password) < 4:
            return jsonify({'success': False, 'message': 'Mật khẩu phải có ít nhất 4 ký tự'}), 400

        if username in accounts:
            return jsonify({'success': False, 'message': 'Tên đăng nhập đã tồn tại'}), 400

        password_hash = hashlib.sha256((password + '_fp_salt_' + username).encode()).hexdigest()

        accounts[username] = {
            'username': username,
            'pass': password_hash,
            'name': display_name,
            'status': 'approved',
            'created': datetime.now().strftime('%Y-%m-%d')
        }

        plan_names = {
            'trial': 'Dùng thử',
            'week': 'Tuần (30K)',
            'month': 'Tháng (80K)'
        }

        message = f"🔔 <b>Đăng ký tài khoản mới</b>\n\n"
        message += f"👤 <b>Tên đăng nhập:</b> {username}\n"
        message += f"📝 <b>Tên hiển thị:</b> {display_name or 'Không có'}\n"
        message += f"📦 <b>Gói đăng ký:</b> {plan_names.get(plan, plan)}\n"
        message += f"📅 <b>Thời gian:</b> {datetime.now().strftime('%d/%m/%Y %H:%M')}\n"
        message += f"\n✅ Tài khoản đã được kích hoạt tự động."

        send_telegram_message(message)

        return jsonify({
            'success': True,
            'message': 'Đăng ký thành công! Tài khoản đã được kích hoạt tự động.',
            'username': username
        })

    except Exception as e:
        return jsonify({'success': False, 'message': f'Lỗi: {str(e)}'}), 500


@app.route('/api/purchase', methods=['POST'])
def purchase():
    try:
        data = request.get_json()
        username = data.get('username', '').lower().strip()
        plan = data.get('plan', 'week')
        device_id = data.get('device_id', '')
        contact_info = data.get('contact_info', '')

        if not username:
            return jsonify({'success': False, 'message': 'Thiếu tên đăng nhập'}), 400

        user = accounts.get(username)
        if not user:
            return jsonify({'success': False, 'message': 'Tài khoản không tồn tại'}), 404

        key = secrets.token_hex(8)

        plan_info = {
            'week': {'days': 7, 'max': 999, 'price': '30K', 'name': 'Tuần'},
            'month': {'days': 30, 'max': 9999, 'price': '80K', 'name': 'Tháng'}
        }

        if plan not in plan_info:
            return jsonify({'success': False, 'message': 'Gói không hợp lệ'}), 400

        info = plan_info[plan]
        expires = (datetime.now() + timedelta(days=info['days'])).strftime('%Y-%m-%d')

        licenses[key] = {
            'key': key,
            'username': username,
            'plan': plan,
            'name': f'[CHO THANH TOAN] {username}',
            'max': info['max'],
            'expires': expires,
            'created': datetime.now().strftime('%Y-%m-%d')
        }

        if 'devices' not in user:
            user['devices'] = []

        if device_id and device_id not in user['devices']:
            user['devices'].append(device_id)

        licenses[key]['name'] = licenses[key]['name'].replace('[CHO THANH TOAN]', '').strip()
        licenses[key]['confirmed_at'] = datetime.now().strftime('%Y-%m-%d %H:%M')
        licenses[key]['status'] = 'active'

        message = f"💳 <b>Đã mua key</b>\n\n"
        message += f"👤 <b>Tài khoản:</b> {username}\n"
        message += f"📱 <b>Device ID:</b> {device_id or 'Kích hoạt tài khoản'}\n"
        message += f"📦 <b>Gói:</b> {info['name']} ({info['price']})\n"
        message += f"🔑 <b>Key:</b> <code>{key}</code>\n"
        message += f"📅 <b>Hết hạn:</b> {expires}\n"

        if contact_info:
            message += f"📞 <b>Liên hệ:</b> {contact_info}\n"

        message += f"\n✅ Đã kích hoạt tự động."

        send_telegram_message(message)

        return jsonify({
            'success': True,
            'message': 'Mua key thành công! License đã được kích hoạt tự động.',
            'key': key,
            'expires': expires
        })

    except Exception as e:
        return jsonify({'success': False, 'message': f'Lỗi: {str(e)}'}), 500


@app.route('/api/purchase-qr', methods=['POST'])
def purchase_qr():
    try:
        data = request.get_json()
        username = data.get('username', '').lower().strip()
        plan = data.get('plan', 'week')
        device_id = data.get('device_id', '')

        if not username:
            return jsonify({'success': False, 'message': 'Thiếu tên đăng nhập'}), 400

        user = accounts.get(username)
        if not user:
            return jsonify({'success': False, 'message': 'Tài khoản không tồn tại'}), 404

        if plan not in PLAN_AMOUNT:
            return jsonify({'success': False, 'message': 'Gói không hợp lệ'}), 400

        key = secrets.token_hex(8)
        amount = PLAN_AMOUNT[plan]
        expires = (datetime.now() + timedelta(days={'week': 7, 'month': 30}[plan])).strftime('%Y-%m-%d')

        licenses[key] = {
            'key': key,
            'username': username,
            'plan': plan,
            'name': f'[CHO THANH TOAN] {username}',
            'max': {'week': 999, 'month': 9999}[plan],
            'expires': expires,
            'created': datetime.now().strftime('%Y-%m-%d')
        }

        if 'devices' not in user:
            user['devices'] = []

        if device_id and device_id not in user['devices']:
            user['devices'].append(device_id)

        qr_url = None
        if VIETQR_API_TOKEN and 'YOUR_VIETQR_TOKEN' not in VIETQR_API_TOKEN:
            try:
                payload = {
                    'bankCode': VIETQR_BANK_CODE,
                    'bankAccount': VIETQR_BANK_ACCOUNT,
                    'userBankName': VIETQR_BANK_NAME,
                    'content': f'NAP {key[:8]}',
                    'qrType': 0,
                    'amount': amount,
                    'orderId': key,
                    'transType': 'C'
                }
                headers = {
                    'Authorization': f'Bearer {VIETQR_API_TOKEN}',
                    'Content-Type': 'application/json'
                }
                res = requests.post('https://api.vietqr.org/vqr/api/qr/generate-customer', json=payload, headers=headers, timeout=10)
                if res.status_code == 200:
                    data_qr = res.json()
                    qr_url = data_qr.get('qrLink') or data_qr.get('qrCode')
            except Exception as e:
                print(f'VietQR error: {e}')

        message = f"💳 <b>Yêu cầu mua QR</b>\n\n"
        message += f"👤 <b>Tài khoản:</b> {username}\n"
        message += f"📦 <b>Gói:</b> {plan} ({amount:,}đ)\n"
        message += f"🔑 <b>Key:</b> <code>{key}</code>\n"
        if qr_url:
            message += f"🖼️ <b>QR:</b> {qr_url}\n"
        message += f"\n⏳ Chờ thanh toán..."
        send_telegram_message(message)

        return jsonify({
            'success': True,
            'message': 'Đã tạo yêu cầu thanh toán',
            'key': key,
            'amount': amount,
            'qr_url': qr_url,
            'expires': expires
        })

    except Exception as e:
        return jsonify({'success': False, 'message': f'Lỗi: {str(e)}'}), 500


@app.route('/api/confirm-payment', methods=['POST'])
def confirm_payment_frontend():
    try:
        data = request.get_json()
        key = data.get('key', '').strip()

        if not key or key not in licenses:
            return jsonify({'success': False, 'message': 'Key không tồn tại'}), 404

        lic = licenses[key]

        if not lic.get('name', '').startswith('[CHO THANH TOAN]'):
            return jsonify({'success': False, 'message': 'Key đã được kích hoạt'}), 400

        lic['name'] = lic['name'].replace('[CHO THANH TOAN]', '').strip()
        lic['confirmed_at'] = datetime.now().strftime('%Y-%m-%d %H:%M')
        lic['status'] = 'active'

        message = f"✅ <b>Thanh toán đã xác nhận</b>\n\n"
        message += f"🔑 <b>Key:</b> <code>{key}</code>\n"
        message += f"👤 <b>Tài khoản:</b> {lic.get('username', 'N/A')}\n"
        message += f"📦 <b>Gói:</b> {lic.get('plan', 'N/A')}\n"
        message += f"📅 <b>Hạn:</b> {lic.get('expires', 'N/A')}\n"
        message += f"🕒 <b>Thời gian:</b> {datetime.now().strftime('%d/%m/%Y %H:%M')}\n"
        message += f"\n🎉 License đã được kích hoạt tự động!"

        send_telegram_message(message)

        return jsonify({
            'success': True,
            'message': 'Thanh toán đã xác nhận! License đã được kích hoạt.',
            'license': lic
        })

    except Exception as e:
        return jsonify({'success': False, 'message': f'Lỗi: {str(e)}'}), 500


@app.route('/api/check-license', methods=['POST'])
def check_license():
    try:
        data = request.get_json()
        key = data.get('key', '').strip()
        username = data.get('username', '').lower().strip()

        if not key and not username:
            return jsonify({'success': False, 'message': 'Thiếu thông tin'}), 400

        license_data = licenses.get(key)

        if not license_data and username:
            for lic in licenses.values():
                if lic.get('username') == username:
                    license_data = lic
                    break

        if not license_data:
            return jsonify({'success': False, 'message': 'Chưa có license', 'status': 'not_found'}), 404

        if license_data.get('expires'):
            exp_date = datetime.strptime(license_data['expires'], '%Y-%m-%d')
            if datetime.now() > exp_date:
                return jsonify({'success': False, 'message': 'License đã hết hạn', 'status': 'expired', 'license': license_data}), 200

        if license_data.get('name', '').startswith('[CHO THANH TOAN]'):
            return jsonify({'success': False, 'message': 'Chờ thanh toán', 'status': 'pending', 'license': license_data}), 200

        return jsonify({
            'success': True,
            'message': 'License hợp lệ',
            'status': 'active',
            'license': license_data
        })

    except Exception as e:
        return jsonify({'success': False, 'message': f'Lỗi: {str(e)}'}), 500


@app.route('/api/admin/approve', methods=['POST'])
@require_admin
def approve_account():
    try:
        data = request.get_json()
        username = data.get('username', '').lower().strip()

        if not username or username not in accounts:
            return jsonify({'success': False, 'message': 'Tài khoản không tồn tại'}), 404

        accounts[username]['status'] = 'approved'

        message = f"✅ <b>Tài khoản đã được duyệt</b>\n\n"
        message += f"👤 <b>Tên đăng nhập:</b> {username}\n"
        message += f"📅 <b>Thời gian:</b> {datetime.now().strftime('%d/%m/%Y %H:%M')}\n"
        message += f"\n🎉 Bạn có thể đăng nhập và sử dụng tool!"

        send_telegram_message(message)

        return jsonify({'success': True, 'message': 'Đã duyệt tài khoản'})

    except Exception as e:
        return jsonify({'success': False, 'message': f'Lỗi: {str(e)}'}), 500


@app.route('/api/admin/confirm-payment', methods=['POST'])
def confirm_payment():
    try:
        data = request.get_json()
        key = data.get('key', '').strip()

        if not key or key not in licenses:
            return jsonify({'success': False, 'message': 'Key không tồn tại'}), 404

        lic = licenses[key]
        lic['name'] = lic['name'].replace('[CHO THANH TOAN]', '').strip()
        lic['confirmed_at'] = datetime.now().strftime('%Y-%m-%d %H:%M')

        message = f"✅ <b>Thanh toán đã xác nhận</b>\n\n"
        message += f"🔑 <b>Key:</b> <code>{key}</code>\n"
        message += f"👤 <b>Tài khoản:</b> {lic.get('username', 'N/A')}\n"
        message += f"📅 <b>Thời gian:</b> {datetime.now().strftime('%d/%m/%Y %H:%M')}\n"
        message += f"\n🎉 License đã được kích hoạt!"

        send_telegram_message(message)

        return jsonify({'success': True, 'message': 'Đã xác nhận thanh toán', 'license': lic})

    except Exception as e:
        return jsonify({'success': False, 'message': f'Lỗi: {str(e)}'}), 500


@app.route('/api/admin/accounts', methods=['GET'])
def list_accounts():
    return jsonify({'accounts': accounts, 'licenses': licenses})


@app.route('/')
def index():
    with open('buy.html', 'r', encoding='utf-8') as f:
        return f.read()


if __name__ == '__main__':
    print("=" * 50)
    print("🚀 Flowborn Poster Tool - Backend Server")
    print("=" * 50)
    print("\n📋 Setup Telegram:")
    print("1. Create bot via @BotFather → get TOKEN")
    print("2. Get your Chat ID")
    print("3. Set environment variables:")
    print("   - TELEGRAM_BOT_TOKEN=<your_bot_token>")
    print("   - TELEGRAM_CHAT_ID=<your_chat_id>")
    print("\n🌐 Server running at: http://localhost:5000")
    print("\n📡 API Endpoints:")
    print("  POST /api/register - Đăng ký tài khoản")
    print("  POST /api/purchase - Mua key")
    print("  POST /api/confirm-payment - Xác nhận thanh toán")
    print("  POST /api/check-license - Kiểm tra license")
    print("  POST /api/admin/approve - Duyệt tài khoản")
    print("  POST /api/admin/confirm-payment - Xác nhận thanh toán")
    print("  GET  /api/admin/accounts - Xem danh sách")
    print("=" * 50)

    app.run(host='0.0.0.0', port=5000, debug=True)

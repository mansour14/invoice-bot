from flask import Flask, request, jsonify
import os
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import json
from datetime import datetime

app = Flask(__name__)

# إعدادات جوجل شيت
def add_to_sheet(sender, msg_type, content):
    try:
        # جلب المفتاح من فيرسل
        creds_json = os.environ.get('GOOGLE_CREDENTIALS')
        if not creds_json:
            print("لم يتم العثور على مفتاح جوجل")
            return False
            
        creds_dict = json.loads(creds_json)
        scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
        creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, scope)
        client = gspread.authorize(creds)
        
        # فتح الشيت
        sheet = client.open("فواتير الواتساب").sheet1
        
        now = datetime.now()
        sheet.append_row([
            now.strftime("%Y-%m-%d"),
            now.strftime("%H:%M:%S"),
            sender,
            msg_type,
            content
        ])
        return True
    except Exception as e:
        print(f"Error saving to sheet: {e}")
        return False

@app.route('/', methods=['GET'])
def home():
    return "النظام يعمل بنجاح! 🚀"

@app.route('/webhook', methods=['GET'])
def verify():
    # التحقق للواتساب
    mode = request.args.get('hub.mode')
    token = request.args.get('hub.verify_token')
    challenge = request.args.get('hub.challenge')
    my_token = os.environ.get('VERIFY_TOKEN')
    
    if mode and token and mode == 'subscribe' and token == my_token:
        return challenge, 200
    return 'Forbidden', 403

@app.route('/webhook', methods=['POST'])
def receive():
    data = request.get_json()
    try:
        entry = data['entry'][0]['changes'][0]['value']
        if 'messages' in entry:
            msg = entry['messages'][0]
            sender = msg['from']
            m_type = msg['type']
            
            content = "غير معروف"
            
            if m_type == 'text':
                content = msg['text']['body']
                add_to_sheet(sender, "نص/رقم فاتورة", content)
                
            elif m_type == 'image':
                content = f"صورة (ID: {msg['image']['id']})"
                add_to_sheet(sender, "صورة إيصال", content)
                
            elif m_type == 'document':
                content = f"ملف ({msg['document']['filename']})"
                add_to_sheet(sender, "ملف PDF", content)
                
    except Exception as e:
        print(e)
        
    return jsonify({'status': 'success'}), 200

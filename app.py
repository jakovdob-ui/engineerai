import os
import anthropic
from flask import Flask, render_template, request, jsonify, Response
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

app = Flask(__name__)
client = anthropic.Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))

OBJECTS = {
    'drone': {
        'name': 'רחפן', 'emoji': '🚁',
        'systems': ['הנעה ומדחפים', 'ניווט ו-GPS', 'תקשורת ו-RF', 'בקרת טיסה (FC)', 'סוללה וחשמל', 'מצלמה ו-Gimbal', 'מסגרת וחומרים', 'חיישנים (IMU/Barometer)', 'FPV ווידאו', 'אלגוריתמי טיסה אוטונומית']
    },
    'missile': {
        'name': 'טיל', 'emoji': '🚀',
        'systems': ['מנוע סילון/טילי', 'מערכת הנחיה', 'ראש קרבי ומטען', 'אווירודינמיקה וסנפירים', 'מבנה ועמידות', 'מערכת השקה', 'חיישני מטרה (Seeker)', 'בקרת גובה ומסלול', 'דלק ומיכלים', 'מנגנוני הפעלה']
    },
    'car': {
        'name': 'רכב', 'emoji': '🚗',
        'systems': ['מנוע בעירה/חשמלי', 'תיבת הילוכים ו-Drivetrain', 'בלימה (ABS/ESC)', 'הגה ו-Suspension', 'מערכת הקירור', 'אלקטרוניקה ו-ECU', 'בטיחות (Airbag/ADAS)', 'סוללה EV וטעינה', 'אווירודינמיקה', 'חומרים ומבנה']
    },
    'helicopter': {
        'name': 'מסוק', 'emoji': '🚁',
        'systems': ['רוטור ראשי', 'רוטור זנב', 'מנוע טורבינה', 'תיבת הילוכים (Gearbox)', 'מערכת שליטה (Cyclic/Collective)', 'הידראוליקה', 'אוויוניקה', 'מבנה ומרכב', 'מערכת דלק', 'הצלה ובטיחות']
    },
    'fighter_jet': {
        'name': 'מטוס קרב', 'emoji': '✈️',
        'systems': ['מנוע ג\'ט עם Afterburner', 'אווירודינמיקה סופרסונית', 'מכ"ם ו-Avionics', 'מערכת בקרת טיסה (FBW)', 'נשק ומכלי תחמושת', 'כוכבית לחץ וחמצן', 'הסוואה ו-Stealth', 'מערכת דלק ותדלוק', 'מצנח בלימה', 'מושב פליטה']
    },
    'submarine': {
        'name': 'צוללת', 'emoji': '🚢',
        'systems': ['הנעה (גרעינית/דיזל)', 'שיווי משקל ועומק', 'סונאר ותקשורת', 'מערכת חמצן', 'טורפדו וטילים', 'ניווט אינרציאלי', 'מבנה לחץ', 'כוח חשמלי', 'חיישנים ו-Periscope', 'מערכות חיות']
    },
    'satellite': {
        'name': 'לוויין', 'emoji': '🛰️',
        'systems': ['לוח שמש וסוללות', 'מנועי מיקום (Thruster)', 'תקשורת ואנטנות', 'מצלמות וחיישנים', 'מחשב לוגיקה (OBC)', 'ייצוב ו-ADCS', 'מבנה ותרמי', 'מסלול ומכניקה שמיימית', 'הגנה מקרינה', 'שיגור ופרידה']
    },
    'tank': {
        'name': 'טנק', 'emoji': '🪖',
        'systems': ['תותח ומערכת נשק', 'שריון ו-ERA', 'מנוע וטרנסמיסיה', 'זחלים והנעה', 'מערכת כיוון ותצפית', 'תקשורת מוצפנת', 'FCS (Fire Control)', 'מיזוג ואוורור', 'הגנה אקטיבית (APS)', 'ניווט ו-GPS מוקשח']
    },
    'rocket': {
        'name': 'רקטה/חלל', 'emoji': '🛸',
        'systems': ['מנוע רקטי ודלק', 'שלבי הפרדה', 'מבנה ועמידות לחץ', 'ניווט אינרציאלי', 'מערכת הצתה', 'מטען ו-Fairing', 'בקרת כיוון (TVC)', 'תרמי וחום כניסה', 'שחזור ונחיתה', 'בקרת קרקע']
    },
}

@app.route('/')
def index():
    return render_template('index.html', objects=OBJECTS)

@app.route('/api/explain', methods=['POST'])
def explain():
    body = request.get_json(force=True, silent=True) or {}
    obj_key = body.get('object', '')
    system = body.get('system', '')
    depth = body.get('depth', 'medium')  # basic / medium / expert

    if not obj_key or not system:
        return jsonify({'error': 'חסר אובייקט או מערכת'}), 400

    obj = OBJECTS.get(obj_key, {})
    obj_name = obj.get('name', obj_key)

    depth_map = {
        'basic': 'פשוט ומובן לאדם ללא רקע הנדסי',
        'medium': 'טכני-בינוני, כולל נוסחאות בסיסיות ומספרים',
        'expert': 'עמוק ומקצועי ברמת מהנדס, כולל נוסחאות, יחידות SI, ועקרונות פיזיקה'
    }

    prompt = f"""אתה מהנדס בכיר ומומחה לאווירונאוטיקה, הנדסת מערכות, ופיזיקה יישומית.
הסבר בעברית את מערכת "{system}" ב{obj_name} ברמה: {depth_map.get(depth, depth_map['medium'])}.

המבנה שלך:

## ⚙️ עקרון הפעולה
הסבר פיזיקלי/הנדסי בסיסי של המערכת. כולל עקרון הפעולה המרכזי.

## 🔩 רכיבים מרכזיים
רשום 4-7 רכיבים עיקריים עם תפקיד כל אחד. פורמט:
**שם רכיב** — תפקידו ואיך הוא עובד

## 📊 נתונים טכניים
תן מספרים אמיתיים: כוח, מהירות, משקל, יעילות, תדרים — כל מה שרלוונטי ליחידות SI.

## 📐 דיאגרמה
צור דיאגרמה ASCII פשוטה וברורה שמציגה את הרכיבים וחיבורים ביניהם.

## 🧠 אתגרים הנדסיים
2-3 הבעיות ההנדסיות הכי קשות במערכת זו ואיך פותרים אותן.

## 🔬 טכנולוגיות עתידיות
מה הדור הבא של הטכנולוגיה הזו? מה עובדים עליו היום?

## ❓ עובדה מפתיעה
עובדה אחת מדהימה שרוב האנשים לא יודעים על המערכת הזו.

ענה בעברית מלאה, מקצועי, מדויק."""

    def generate():
        try:
            with client.messages.stream(
                model='claude-sonnet-4-6',
                max_tokens=2000,
                messages=[{'role': 'user', 'content': prompt}]
            ) as stream:
                for text in stream.text_stream:
                    yield f"data: {text}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: שגיאה: {str(e)}\n\n"
            yield "data: [DONE]\n\n"

    return Response(generate(), mimetype='text/event-stream',
                    headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})

@app.route('/api/compare', methods=['POST'])
def compare():
    body = request.get_json(force=True, silent=True) or {}
    system = body.get('system', '')
    obj1 = body.get('obj1', '')
    obj2 = body.get('obj2', '')

    name1 = OBJECTS.get(obj1, {}).get('name', obj1)
    name2 = OBJECTS.get(obj2, {}).get('name', obj2)

    prompt = f"""השווה את מערכת "{system}" בין {name1} ל-{name2}.

## ⚖️ השוואה הנדסית: {system}

| פרמטר | {name1} | {name2} |
|-------|---------|---------|
[מלא 6-8 שורות השוואה עם נתונים טכניים אמיתיים]

## 🏆 מי מנצח ולמה?
הסבר מה הפתרון ההנדסי העדיף ובאיזה תנאים.

## 🔄 מה שניהם לומדים זה מזה?
טכנולוגיות שעברו בין התחומים.

ענה בעברית, מקצועי ותמציתי."""

    def generate():
        try:
            with client.messages.stream(
                model='claude-sonnet-4-6',
                max_tokens=1500,
                messages=[{'role': 'user', 'content': prompt}]
            ) as stream:
                for text in stream.text_stream:
                    yield f"data: {text}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: שגיאה: {str(e)}\n\n"
            yield "data: [DONE]\n\n"

    return Response(generate(), mimetype='text/event-stream',
                    headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})

@app.route('/api/quiz', methods=['POST'])
def quiz():
    body = request.get_json(force=True, silent=True) or {}
    obj_key = body.get('object', '')
    system = body.get('system', '')
    obj_name = OBJECTS.get(obj_key, {}).get('name', obj_key)

    prompt = f"""צור 3 שאלות הנדסיות מאתגרות (לא טריוויה) על מערכת "{system}" ב{obj_name}.

לכל שאלה:
**שאלה:** [שאלה הנדסית עם מספרים]
**תשובה:** [תשובה מלאה עם הסבר]
**למה זה חשוב:** [הקשר הנדסי/מעשי]

ענה בעברית."""

    try:
        msg = client.messages.create(
            model='claude-haiku-4-5-20251001',
            max_tokens=1000,
            messages=[{'role': 'user', 'content': prompt}]
        )
        return jsonify({'quiz': msg.content[0].text.strip()})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("EngineerAI: http://localhost:5006")
    app.run(debug=False, host='0.0.0.0', port=5006)

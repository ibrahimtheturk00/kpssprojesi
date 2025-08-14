from flask import Flask, render_template, request, redirect, url_for, flash
from database import init_db, get_db_connection
from datetime import date, datetime, timedelta
import feedparser
import time
import sqlite3
app = Flask(__name__)
app.secret_key = "your_secret_key"
init_db()


@app.route('/',methods=['POST','GET'])
def index():
    with get_db_connection() as conn:
        today = date.today().isoformat()
        today_record = conn.execute(
            'SELECT * FROM daily_records WHERE date = ?', (today,)
        ).fetchone()

        goals = conn.execute(
            'SELECT * FROM goals WHERE is_active = 1'
        ).fetchall()

        streak = conn.execute('SELECT * FROM streak WHERE id = 1').fetchone()

    return render_template('index.html',
                           today_record=today_record,
                           goals=goals,
                           streak=streak)


def recalculate_streaks():
    """
    Günlük kayıtları kontrol edip streakleri günceller.
    """
    with get_db_connection() as conn:
        records = conn.execute(
            'SELECT date, goals_achieved FROM daily_records WHERE goals_achieved = 1 ORDER BY date ASC'
        ).fetchall()

        if not records:
            conn.execute('UPDATE streak SET current = 0, longest = 0, last_date = NULL WHERE id = 1')
            conn.commit()
            return

        dates = [datetime.strptime(r['date'], '%Y-%m-%d').date() for r in records]
        longest_streak = 0
        current_streak = 1
        last_date = dates[0]
        max_streak_end_date = last_date

        for i in range(1, len(dates)):
            if (dates[i] - dates[i-1]).days == 1:
                current_streak += 1
                last_date = dates[i]
            else:
                if current_streak > longest_streak:
                    longest_streak = current_streak
                    max_streak_end_date = dates[i-1]
                current_streak = 1
                last_date = dates[i]

        if current_streak > longest_streak:
            longest_streak = current_streak
            max_streak_end_date = dates[-1]

        today = datetime.today().date()
        current_streak_today = 0
        check_date = today
        streak_dates_set = set(dates)

        while check_date in streak_dates_set:
            current_streak_today += 1
            check_date -= timedelta(days=1)

        conn.execute(
            'UPDATE streak SET current = ?, longest = ?, last_date = ? WHERE id = 1',
            (current_streak_today, longest_streak, max_streak_end_date.isoformat())
        )
        conn.commit()


def check_and_unlock_achievements():
    """
    Kullanıcı verilerini kontrol ederek başarımları kilidini açar.
    """
    with get_db_connection() as conn:
        c = conn.cursor()

        # Toplam kayıt sayısı
        c.execute("SELECT COUNT(*) FROM daily_records")
        total_records = c.fetchone()[0]

        # Toplam çalışma saati
        c.execute("SELECT SUM(study_hours) FROM daily_records")
        total_study_hours = c.fetchone()[0] or 0

        # Toplam çözülen soru
        c.execute("SELECT SUM(questions_solved) FROM daily_records")
        total_questions = c.fetchone()[0] or 0

        # Toplam not sayısı
        c.execute("SELECT COUNT(*) FROM daily_records WHERE notes IS NOT NULL AND notes != ''")
        total_notes = c.fetchone()[0]

        # Streak bilgisi
        streak = conn.execute('SELECT current FROM streak WHERE id = 1').fetchone()
        current_streak = streak['current'] if streak else 0

        # Başarımları kontrol et ve güncelle
        achievements = [
            ("Başlangıç Adımı", total_records >= 1),
            ("İstikrarlı Başlangıç", current_streak >= 3),
            ("Haftalık Çalışkan", current_streak >= 7),
            ("Ayın Çalışanı", total_study_hours >= 30),
            ("Soru Maratoncusu", total_questions >= 50),
            ("Soru Ustası", total_questions >= 100),
            ("3 Günlük Streak", current_streak >= 3),
            ("Haftalık Streak", current_streak >= 7),
            ("Uzun Streak", current_streak >= 30),
            ("Motivasyon Patronu", total_records >= 100),
            ("Not Tutucu", total_notes >= 1),
            ("Not Koleksiyoncusu", total_notes >= 20),
            ("10 Saatlik Maraton", total_study_hours >= 10),
            ("20 Günlük Takip", current_streak >= 20),
            ("İstikrar Ustası", current_streak >= 50)
        ]

        for name, condition in achievements:
            conn.execute(
        "UPDATE achievements SET is_unlocked = ? WHERE name = ?",
        (1 if condition else 0, name)
    )
    conn.commit()

@app.route("/pomodoro")
def pomodoro():
    return render_template("pomodoro.html")

@app.route("/start_session")
def start_session():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("INSERT INTO sessions (start_time) VALUES (?)", (datetime.now(),))
    conn.commit()
    conn.close()
    return "", 200

@app.route("/end_session")
def end_session():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("UPDATE sessions SET end_time=? WHERE end_time IS NULL", (datetime.now(),))
    conn.commit()
    conn.close()
    return "", 200
@app.route('/add_record', methods=['GET', 'POST'])
def add_record():
    goals = {'study_hours': 4.0, 'question_count': 30}

    if request.method == 'POST':
        date_str = request.form['date']
        study_hours = float(request.form['study_hours'])
        questions_solved = int(request.form['questions_solved'])
        notes = request.form['notes']
        goals_achieved = 1 if (study_hours >= goals['study_hours'] and questions_solved >= goals['question_count']) else 0

        with get_db_connection() as conn:
            conn.execute(
                'INSERT OR REPLACE INTO daily_records (date, study_hours, questions_solved, notes, goals_achieved) '
                'VALUES (?, ?, ?, ?, ?)',
                (date_str, study_hours, questions_solved, notes, goals_achieved)
            )
            conn.commit()

        # Streakleri ve başarımları güncelle
        recalculate_streaks()
        check_and_unlock_achievements()

        flash('Kayıt başarıyla eklendi ve başarımlar güncellendi!', 'success')
        return redirect(url_for('index'))

    return render_template('add_record.html',
                           goals=goals,
                           today=date.today().isoformat())


@app.route('/stats')
def stats():
    with get_db_connection() as conn:
        records = conn.execute(
            'SELECT * FROM daily_records ORDER BY date DESC LIMIT 7'
        ).fetchall()

        aylar = {
            1: 'Ocak', 2: 'Şubat', 3: 'Mart', 4: 'Nisan',
            5: 'Mayıs', 6: 'Haziran', 7: 'Temmuz', 8: 'Ağustos',
            9: 'Eylül', 10: 'Ekim', 11: 'Kasım', 12: 'Aralık'
        }

        records_with_monthname = []
        for r in records:
            dt = datetime.strptime(r['date'], '%Y-%m-%d')
            formatted_date = f"{dt.day} {aylar[dt.month]} {dt.year}"
            record_dict = dict(r)
            record_dict['formatted_date'] = formatted_date
            records_with_monthname.append(record_dict)

        monthly_stats = conn.execute(
            'SELECT strftime("%Y", date) as year, '
            'strftime("%m", date) as month_num, '
            'SUM(study_hours) as total_hours, '
            'SUM(questions_solved) as total_questions, '
            'SUM(goals_achieved) as successful_days '
            'FROM daily_records '
            'GROUP BY year, month_num '
            'ORDER BY year DESC, month_num DESC'
        ).fetchall()

        aylar_str = {
            '01': 'Ocak', '02': 'Şubat', '03': 'Mart', '04': 'Nisan',
            '05': 'Mayıs', '06': 'Haziran', '07': 'Temmuz', '08': 'Ağustos',
            '09': 'Eylül', '10': 'Ekim', '11': 'Kasım', '12': 'Aralık'
        }

        monthly_stats_with_names = []
        for m in monthly_stats:
            ay_adi = aylar_str.get(m['month_num'], 'Bilinmiyor')
            monthly_stats_with_names.append({
                'month': f"{m['year']} {ay_adi}",
                'total_hours': m['total_hours'],
                'total_questions': m['total_questions'],
                'successful_days': m['successful_days']
            })

        streak = conn.execute('SELECT current, longest FROM streak WHERE id = 1').fetchone()

    return render_template('stats.html',
                           streak=streak,
                           records=records_with_monthname,
                           monthly_stats=monthly_stats_with_names)


@app.route('/charts')
def charts():
    with get_db_connection() as conn:
        records = conn.execute(
            'SELECT date, study_hours, questions_solved FROM daily_records ORDER BY date ASC LIMIT 7'
        ).fetchall()

        dates = []
        study_hours = []
        questions_solved = []

        aylar_str = {
            '01': 'Ocak', '02': 'Şubat', '03': 'Mart', '04': 'Nisan',
            '05': 'Mayıs', '06': 'Haziran', '07': 'Temmuz', '08': 'Ağustos',
            '09': 'Eylül', '10': 'Ekim', '11': 'Kasım', '12': 'Aralık'
        }

        for r in records:
            dt = datetime.strptime(r['date'], '%Y-%m-%d')
            formatted = f"{dt.day} {aylar_str[dt.strftime('%m')]} {dt.year}"
            dates.append(formatted)
            study_hours.append(r['study_hours'])
            questions_solved.append(r['questions_solved'])

    return render_template('charts.html',
                           dates=dates,
                           study_hours=study_hours,
                           questions_solved=questions_solved)


@app.route('/kpss-haberler')
def kpss_haberler():
    rss_url = "https://news.google.com/rss/search?q=KPSS&hl=tr&gl=TR&ceid=TR:TR"
    feed = feedparser.parse(rss_url)

    haberler = []
    for entry in feed.entries:
        haberler.append({
            "title": entry.title,
            "link": entry.link,
            "published": entry.published,
            "published_parsed": entry.published_parsed
        })

    haberler.sort(key=lambda x: time.mktime(x['published_parsed']), reverse=True)
    haberler = haberler[:10]

    return render_template('kpss_haberler.html', haberler=haberler)


@app.route('/notlar')
def notlar():
    conn = get_db_connection()
    notes = conn.execute('''
        SELECT id, date, notes 
        FROM daily_records 
        WHERE notes IS NOT NULL AND notes != ''
        ORDER BY date DESC
    ''').fetchall()
    conn.close()
    return render_template('notlar.html', notes=notes)


@app.route('/notlar/sil/<int:note_id>', methods=['POST'])
def delete_note(note_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM daily_records WHERE id = ?', (note_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('notlar'))


@app.route('/notlar/duzenle/<int:note_id>', methods=['POST'])
def edit_note(note_id):
    new_text = request.form.get('notes')
    conn = get_db_connection()
    conn.execute('UPDATE daily_records SET notes = ? WHERE id = ?', (new_text, note_id))
    conn.commit()
    conn.close()
    return redirect(url_for('notlar'))


def get_achievements():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, name, description, icon, is_unlocked
        FROM achievements
    """)
    rows = cursor.fetchall()
    achievements = []
    for row in rows:
        achievements.append({
            "id": row["id"],
            "name": row["name"],
            "description": row["description"],
            "icon": row["icon"],
            "is_unlocked": bool(row["is_unlocked"])  # burada boolean yapıyoruz
        })
    conn.close()
    return achievements
@app.route('/add', methods=['GET', 'POST'])
def add():
    # Hedefler burada belirlenebilir
    goals = {'study_hours': 4.0, 'question_count': 30}

    if request.method == 'POST':
        date_str = request.form.get('date', date.today().isoformat())
        study_hours = float(request.form.get('study_hours', 0))
        questions_solved = int(request.form.get('questions', 0))
        notes = request.form.get('notes', '')

        # Hedeflerin tamamlanıp tamamlanmadığını kontrol et
        goals_achieved = 1 if (study_hours >= goals['study_hours'] and questions_solved >= goals['question_count']) else 0

        with get_db_connection() as conn:
            conn.execute(
                'INSERT OR REPLACE INTO daily_records (date, study_hours, questions_solved, notes, goals_achieved) '
                'VALUES (?, ?, ?, ?, ?)',
                (date_str, study_hours, questions_solved, notes, goals_achieved)
            )
            conn.commit()

        # Streakleri güncelle
        recalculate_streaks()
        # Başarımları kontrol et
        check_and_unlock_achievements()

        flash('Kayıt başarıyla eklendi ve başarımlar güncellendi!', 'success')
        return redirect(url_for('index'))

    # GET isteği için form göster
    return render_template('add_record.html', goals=goals, today=date.today().isoformat())

@app.route('/achievements')
def achievements_page():
    achievements_data = get_achievements()
    return render_template("achievements.html", achievements=achievements_data)


@app.route('/hakkinda')
def hakkinda():
    return render_template('hakkinda.html')


if __name__ == '__main__':
    app.run(debug=True)

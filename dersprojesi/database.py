import sqlite3

import sqlite3

def init_db():
    conn = sqlite3.connect("database.db", timeout=10)
    c = conn.cursor()

    # goals tablosu
    c.execute('''CREATE TABLE IF NOT EXISTS goals
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  target_type TEXT NOT NULL,
                  target_value REAL NOT NULL,
                  is_active INTEGER DEFAULT 1)''')

    # achievements tablosu
    c.execute('''CREATE TABLE IF NOT EXISTS achievements
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  name TEXT NOT NULL,
                  description TEXT,
                  icon TEXT,
                  is_unlocked INTEGER DEFAULT 0)''')

    # daily_records tablosu
    c.execute('''CREATE TABLE IF NOT EXISTS daily_records
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  date DATE NOT NULL UNIQUE,
                  study_hours REAL DEFAULT 0,
                  questions_solved INTEGER DEFAULT 0,
                  notes TEXT,
                  goals_achieved INTEGER DEFAULT 0)''')

    # streak tablosu
    c.execute('''CREATE TABLE IF NOT EXISTS streak
                 (id INTEGER PRIMARY KEY DEFAULT 1,
                  last_date DATE,
                  current INTEGER DEFAULT 0,
                  longest INTEGER DEFAULT 0)''')

    # Varsayılan hedefleri ekle
    c.execute("SELECT COUNT(*) FROM goals")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO goals (target_type, target_value) VALUES (?, ?)",
                  ('study_hours', 4.0))
        c.execute("INSERT INTO goals (target_type, target_value) VALUES (?, ?)",
                  ('question_count', 30))

    # Varsayılan başarımları ekle
    c.execute("SELECT COUNT(*) FROM achievements")
    if c.fetchone()[0] == 0:
        default_achievements = [
            ("Başlangıç Adımı", "İlk defa çalışma kaydı ekledin.", "bir.png"),
            ("Haftalık Çalışkan", "7 gün boyunca düzenli çalıştın.", "bes.png"),
            ("Ayın Çalışanı", "30 gün boyunca en az 1 saat çalıştın.", "alti.png"),
            ("Gece Kuşu", "Gece 22:00–02:00 arasında çalışma yaptın.", "dort.png"),
            ("Soru Maratoncusu", "50 soruyu tamamladın.", "dokuz.png"),
            ("Soru Ustası", "100 soruyu tamamladın.", "sekiz.png"),
            ("Hızlı Çözücü", "Bir günde 100’den fazla soruyu çözdün.", "oniki.png"),
            ("3 Günlük Streak", "3 gün üst üste kaydını ekledin.", "on.png"),
            ("Haftalık Streak", "7 gün üst üste çalıştın.", "onbir.png"),
            ("Motivasyon Patronu", "100 günlük toplam kaydı tamamladın.", "onalti.png"),
            ("Not Tutucu", "İlk notunu ekledin.", "onbes.png"),
            ("Not Koleksiyoncusu", "20 not ekledin.", "onyedi.png"),
            ("Erkenci Kuş", "Sabah 06:00–08:00 arasında çalışma yaptın.", "ondort.png"),
            ("Hafta Sonu Çalışanı", "Cumartesi veya Pazar çalıştın.", "ondokuz.png"),
            ("Motivasyon Yıldızı", "Hedeflerinin %100’ünü tamamladın.", "onsekiz.png"),
            ("10 Saatlik Maraton", "Toplam 10 saat çalıştın.", "yedi.png"),
            ("İstikrar Ustası", "50 gün boyunca en az 1 kayıt ekledin.", "onuc.png")
        ]
        c.executemany("INSERT INTO achievements (name, description, icon) VALUES (?, ?, ?)", default_achievements)

    # Streak kaydı başlat
    c.execute("INSERT OR IGNORE INTO streak (id) VALUES (1)")

    conn.commit()
    conn.close()


def get_db_connection():
    conn = sqlite3.connect("database.db", timeout=5)
    conn.row_factory = sqlite3.Row
    return conn

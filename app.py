#!/usr/bin/env python3
"""Bot Messenger: kasyno (wirtualne żetony) + łowienie ryb.

Uruchomienie:
    PAGE_ACCESS_TOKEN=... VERIFY_TOKEN=... python3 app.py

Webhook: GET/POST /webhook
"""
import json
import os
import random
import sqlite3
import urllib.request
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

PAGE_ACCESS_TOKEN = os.environ.get("PAGE_ACCESS_TOKEN", "")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "ambient-bot-verify")
PORT = int(os.environ.get("PORT", "8080"))
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bot.db")

FISH = [
    ("Płotka", 10, 40),
    ("Okoń", 25, 25),
    ("Leszcz", 40, 15),
    ("Szczupak", 100, 10),
    ("Sum", 250, 6),
    ("Złota ryba", 5000, 1),
]
RODS = {1: ("Zwykła wędka", 0), 2: ("Wędka pro", 500), 3: ("Wędka legenda", 2000)}


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS players (
            psid TEXT PRIMARY KEY,
            chips INTEGER NOT NULL DEFAULT 1000,
            rod INTEGER NOT NULL DEFAULT 1,
            last_bonus TEXT NOT NULL DEFAULT ''
        )"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS fish (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            psid TEXT NOT NULL,
            name TEXT NOT NULL,
            value INTEGER NOT NULL
        )"""
    )
    return conn


def player(conn, psid):
    conn.execute("INSERT OR IGNORE INTO players (psid) VALUES (?)", (psid,))
    conn.commit()
    return conn.execute(
        "SELECT chips, rod, last_bonus FROM players WHERE psid = ?", (psid,)
    ).fetchone()


def set_chips(conn, psid, chips):
    conn.execute("UPDATE players SET chips = ? WHERE psid = ?", (chips, psid))
    conn.commit()


def catch_fish(rod):
    weights = [w for _, _, w in FISH]
    if rod >= 2:
        weights[-1] += 2
        weights[-2] += 4
    if rod >= 3:
        weights[-1] += 4
        weights[-2] += 6
        weights[-3] += 6
    return random.choices(FISH, weights=weights, k=1)[0]


def handle_command(psid, text):
    conn = db()
    chips, rod, last_bonus = player(conn, psid)
    parts = text.strip().lower().split()
    if not parts:
        return "Napisz: pomoc"
    cmd = parts[0]

    if cmd in ("pomoc", "help", "start"):
        return (
            "🎣🎰 Ambient Bot\n"
            "łow — łowisz rybę\n"
            "plecak — twoje ryby\n"
            "sprzedaj — sprzedajesz ryby za żetony\n"
            "sklep — kup lepszą wędkę (sklep 2 / sklep 3)\n"
            "saldo — twoje żetony\n"
            "bonus — codzienne 500 żetonów\n"
            "slots 100 — automat\n"
            "ruletka czerwone 100 / ruletka czarne 100 / ruletka 7 100\n"
            "ranking — najbogatsi gracze"
        )

    if cmd in ("łow", "low", "łowienie"):
        name, value, _ = catch_fish(rod)
        conn.execute(
            "INSERT INTO fish (psid, name, value) VALUES (?, ?, ?)",
            (psid, name, value),
        )
        conn.commit()
        return f"🎣 Złowiłeś: {name} ({value} żetonów). Napisz „sprzedaj”, żeby sprzedać ryby."

    if cmd == "plecak":
        rows = conn.execute(
            "SELECT name, COUNT(*), SUM(value) FROM fish WHERE psid = ? GROUP BY name",
            (psid,),
        ).fetchall()
        if not rows:
            return "Plecak jest pusty. Napisz „łow”."
        lines = [f"• {name} x{count} = {total} żetonów" for name, count, total in rows]
        return "🎒 Plecak:\n" + "\n".join(lines)

    if cmd == "sprzedaj":
        total = conn.execute(
            "SELECT COALESCE(SUM(value), 0) FROM fish WHERE psid = ?", (psid,)
        ).fetchone()[0]
        if total == 0:
            return "Nie masz ryb do sprzedania. Napisz „łow”."
        conn.execute("DELETE FROM fish WHERE psid = ?", (psid,))
        set_chips(conn, psid, chips + total)
        return f"💰 Sprzedałeś ryby za {total} żetonów. Saldo: {chips + total}"

    if cmd == "sklep":
        if len(parts) < 2:
            return "🎣 Sklep:\nsklep 2 — Wędka pro, 500 żetonów\nsklep 3 — Wędka legenda, 2000 żetonów"
        try:
            level = int(parts[1])
        except ValueError:
            return "Napisz: sklep 2 albo sklep 3"
        if level not in RODS or level == 1:
            return "Napisz: sklep 2 albo sklep 3"
        name, price = RODS[level]
        if rod >= level:
            return f"Masz już wędkę na poziomie {rod}."
        if chips < price:
            return f"Za mało żetonów. {name} kosztuje {price}, masz {chips}."
        conn.execute(
            "UPDATE players SET chips = ?, rod = ? WHERE psid = ?",
            (chips - price, level, psid),
        )
        conn.commit()
        return f"✅ Kupiona: {name}. Saldo: {chips - price}"

    if cmd == "saldo":
        return f"🪙 Masz {chips} żetonów. Wędka poziom {rod}."

    if cmd == "bonus":
        today = date.today().isoformat()
        if last_bonus == today:
            return "Bonus na dziś już odebrany. Wróć jutro."
        conn.execute(
            "UPDATE players SET chips = ?, last_bonus = ? WHERE psid = ?",
            (chips + 500, today, psid),
        )
        conn.commit()
        return f"🎁 +500 żetonów. Saldo: {chips + 500}"

    if cmd == "ranking":
        rows = conn.execute(
            "SELECT psid, chips FROM players ORDER BY chips DESC LIMIT 10"
        ).fetchall()
        lines = [f"{i}. Gracz …{p[-4:]} — {c} żetonów" for i, (p, c) in enumerate(rows, 1)]
        return "🏆 Ranking:\n" + "\n".join(lines)

    if cmd in ("slots", "ruletka"):
        if len(parts) < 2:
            return f"Napisz np.: {cmd} 100" if cmd == "slots" else "Napisz np.: ruletka czerwone 100"
        try:
            bet = int(parts[-1])
        except ValueError:
            return "Stawka musi być liczbą, np. slots 100"
        if bet <= 0:
            return "Stawka musi być większa od 0."
        if bet > chips:
            return f"Za mało żetonów. Masz {chips}."

        if cmd == "slots":
            symbols = ["🍒", "🍋", "🍇", "🔔", "⭐", "💎"]
            spin = [random.choice(symbols) for _ in range(3)]
            if spin[0] == spin[1] == spin[2]:
                win = bet * (20 if spin[0] == "💎" else 10)
            elif spin[0] == spin[1] or spin[1] == spin[2] or spin[0] == spin[2]:
                win = bet * 2
            else:
                win = 0
            new_chips = chips - bet + win
            set_chips(conn, psid, new_chips)
            result = f"Wygrana: {win} żetonów" if win else "Brak wygranej"
            return f"🎰 {' | '.join(spin)}\n{result}. Saldo: {new_chips}"

        choice = parts[1]
        number = random.randint(0, 36)
        red = {1, 3, 5, 7, 9, 12, 14, 16, 18, 19, 21, 23, 25, 27, 30, 32, 34, 36}
        color = "zielone" if number == 0 else ("czerwone" if number in red else "czarne")
        if choice.isdigit():
            win = bet * 36 if int(choice) == number else 0
        elif choice in ("czerwone", "czarne"):
            win = bet * 2 if choice == color else 0
        else:
            return "Napisz: ruletka czerwone 100, ruletka czarne 100 albo ruletka 7 100"
        new_chips = chips - bet + win
        set_chips(conn, psid, new_chips)
        result = f"Wygrana: {win} żetonów" if win else "Brak wygranej"
        return f"🎡 Wypadło: {number} {color}\n{result}. Saldo: {new_chips}"

    return "Nie znam tej komendy. Napisz: pomoc"


def send_message(psid, text):
    if not PAGE_ACCESS_TOKEN:
        print(f"[brak tokenu] do {psid}: {text}")
        return
    data = json.dumps(
        {"recipient": {"id": psid}, "message": {"text": text}}
    ).encode()
    req = urllib.request.Request(
        f"https://graph.facebook.com/v21.0/me/messages?access_token={PAGE_ACCESS_TOKEN}",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    try:
        urllib.request.urlopen(req, timeout=10)
    except urllib.error.HTTPError as e:
        print("Blad wysylania do Meta:", e.code, e.read().decode(errors="ignore"))
    except Exception as e:
        print("Blad wysylania do Meta:", repr(e))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        params = parse_qs(urlparse(self.path).query)
        if (
            params.get("hub.mode") == ["subscribe"]
            and params.get("hub.verify_token") == [VERIFY_TOKEN]
        ):
            body = params.get("hub.challenge", [""])[0].encode()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(403)
            self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length) or b"{}")
        for entry in payload.get("entry", []):
            for event in entry.get("messaging", []):
                psid = event.get("sender", {}).get("id")
                text = event.get("message", {}).get("text")
                if psid and text:
                    send_message(psid, handle_command(psid, text))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"EVENT_RECEIVED")

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"Bot działa na porcie {PORT}, webhook: /webhook")
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()

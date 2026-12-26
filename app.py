#!/usr/bin/env python3
"""Bot Messenger: kasyno (wirtualne żetony) + łowienie ryb.

Uruchomienie:
    PAGE_ACCESS_TOKEN=... VERIFY_TOKEN=... python3 app.py

Webhook: GET/POST /webhook
"""
import json
import os
import random
import urllib.request
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

PAGE_ACCESS_TOKEN = os.environ.get("PAGE_ACCESS_TOKEN", "")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "ambient-bot-verify")
PORT = int(os.environ.get("PORT", "8080"))
SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
if SUPABASE_URL and not SUPABASE_URL.startswith("http"):
    SUPABASE_URL = "https://" + SUPABASE_URL
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")

FISH = [
    ("Płotka", 10, 40),
    ("Okoń", 25, 25),
    ("Leszcz", 40, 15),
    ("Szczupak", 100, 10),
    ("Sum", 250, 6),
    ("Złota ryba", 5000, 1),
]
RODS = {1: ("Zwykła wędka", 0), 2: ("Wędka pro", 500), 3: ("Wędka legenda", 2000)}


def sb(method, path, body=None):
    req = urllib.request.Request(
        f"{SUPABASE_URL}/rest/v1/{path}",
        data=json.dumps(body).encode() if body is not None else None,
        headers={
            "apikey": SUPABASE_KEY,
            "Authorization": f"Bearer {SUPABASE_KEY}",
            "Content-Type": "application/json",
            "Prefer": "return=representation,resolution=merge-duplicates",
        },
        method=method,
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        data = r.read()
        return json.loads(data) if data else []


def get_player(psid):
    rows = sb("GET", f"players?psid=eq.{psid}&select=*")
    if not rows:
        rows = sb("POST", "players", {"psid": psid})
    return rows[0]


def update_player(psid, **fields):
    sb("PATCH", f"players?psid=eq.{psid}", fields)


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
    _parts = text.strip().lower().split()
    if _parts and _parts[0] in ("pomoc", "help", "start"):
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
            "ranking — najbogatsi gracze\n"
            "praca — zarobek co godzinę\n"
            "napad — ryzykowny skok, porażka = więzienie\n"
            "wiezienie / ucieczka / wykup — gdy siedzisz\n"
            "pojedynek 100 — walka o żetony\n"
            "sklep bron / sklep pancerz — sprzęt do napadów i pojedynków"
        )
    pl = get_player(psid)
    chips, rod = pl["chips"], pl["rod"]
    last_bonus, prison_until, last_work = pl["last_bonus"], pl["prison_until"], pl["last_work"]
    weapon, armor = pl["weapon"], pl["armor"]
    parts = text.strip().lower().split()
    if not parts:
        return "Napisz: pomoc"
    cmd = parts[0]
    now = datetime.now()
    in_prison = bool(prison_until and datetime.fromisoformat(prison_until) > now)
    if in_prison and cmd not in ("pomoc","help","start","saldo","wiezienie","więzienie","ucieczka","wykup"):
        mins = int((datetime.fromisoformat(prison_until)-now).total_seconds()//60)+1
        return f"⛓️ Jesteś w więzieniu jeszcze {mins} min. Napisz: ucieczka albo wykup (300 żetonów)."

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
            "ranking — najbogatsi gracze\n"
            "praca — zarobek co godzinę\n"
            "napad — ryzykowny skok, porażka = więzienie\n"
            "wiezienie / ucieczka / wykup — gdy siedzisz\n"
            "pojedynek 100 — walka o żetony\n"
            "sklep bron / sklep pancerz — sprzęt do napadów i pojedynków"
        )

    if cmd in ("łow", "low", "łowienie"):
        name, value, _ = catch_fish(rod)
        sb("POST", "fish", {"psid": psid, "name": name, "value": value})
        return f"🎣 Złowiłeś: {name} ({value} żetonów). Napisz „sprzedaj”, żeby sprzedać ryby."

    if cmd == "plecak":
        fish_rows = sb("GET", f"fish?psid=eq.{psid}&select=name,value")
        rows = []
        for f in fish_rows:
            for i, (n, c, t) in enumerate(rows):
                if n == f["name"]:
                    rows[i] = (n, c + 1, t + f["value"])
                    break
            else:
                rows.append((f["name"], 1, f["value"]))
        if not rows:
            return "Plecak jest pusty. Napisz „łow”."
        lines = [f"• {name} x{count} = {total} żetonów" for name, count, total in rows]
        return "🎒 Plecak:\n" + "\n".join(lines)

    if cmd == "sprzedaj":
        total = sum(f["value"] for f in sb("GET", f"fish?psid=eq.{psid}&select=value"))
        if total == 0:
            return "Nie masz ryb do sprzedania. Napisz „łow”."
        sb("DELETE", f"fish?psid=eq.{psid}")
        update_player(psid, chips=chips+total)
        return f"💰 Sprzedałeś ryby za {total} żetonów. Saldo: {chips + total}"

    if cmd == "sklep":
        if len(parts) < 2:
            return "🎣 Sklep:\nsklep 2 — Wędka pro, 500\nsklep 3 — Wędka legenda, 2000\nsklep bron — broń +1, 800 (lepsze napady i pojedynki)\nsklep pancerz — pancerz +1, 600 (lepsze pojedynki)"
        if parts[1] in ("bron","broń","pancerz"):
            kind="weapon" if parts[1] in ("bron","broń") else "armor"
            price=800 if kind=="weapon" else 600
            level=weapon if kind=="weapon" else armor
            if level>=3:
                return "Masz już maksymalny poziom tego sprzętu."
            if chips<price:
                return f"Za mało żetonów. Koszt {price}, masz {chips}."
            update_player(psid, chips=chips-price, **{kind: level+1})
            return f"✅ Kupione, poziom {level+1}. Saldo: {chips-price}"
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
        update_player(psid, chips=chips-price, rod=level)
        return f"✅ Kupiona: {name}. Saldo: {chips - price}"

    if cmd == "saldo":
        return f"🪙 Masz {chips} żetonów. Wędka poziom {rod}."

    if cmd == "bonus":
        today = date.today().isoformat()
        if last_bonus == today:
            return "Bonus na dziś już odebrany. Wróć jutro."
        update_player(psid, chips=chips+500, last_bonus=today)
        return f"🎁 +500 żetonów. Saldo: {chips + 500}"

    if cmd == "praca":
        if last_work and datetime.fromisoformat(last_work) + timedelta(hours=1) > now:
            mins=int((datetime.fromisoformat(last_work)+timedelta(hours=1)-now).total_seconds()//60)+1
            return f"⏳ Praca dostępna za {mins} min."
        earn=random.randint(100,300)
        update_player(psid, chips=chips+earn, last_work=now.isoformat())
        return f"💼 Zarobiłeś {earn} żetonów. Saldo: {chips+earn}"

    if cmd == "napad":
        chance=45+weapon*10
        if random.randint(1,100)<=chance:
            loot=random.randint(200,1000)
            update_player(psid, chips=chips+loot)
            return f"🦹 Napad udany! Łup: {loot} żetonów. Saldo: {chips+loot}"
        until=(now+timedelta(minutes=10)).isoformat()
        fine=min(chips,200)
        update_player(psid, chips=chips-fine, prison_until=until)
        return f"🚨 Wpadłeś! Grzywna {fine} żetonów i 10 min więzienia. Napisz: ucieczka albo wykup."

    if cmd in ("wiezienie","więzienie"):
        if not in_prison:
            return "🕊️ Jesteś wolny."
        mins=int((datetime.fromisoformat(prison_until)-now).total_seconds()//60)+1
        return f"⛓️ Siedzisz jeszcze {mins} min. ucieczka = 30% szans, wykup = 300 żetonów."

    if cmd == "ucieczka":
        if not in_prison:
            return "Nie siedzisz w więzieniu."
        if random.randint(1,100)<=30:
            update_player(psid, prison_until="")
            return "🏃 Uciekłeś z więzienia!"
        until=(now+timedelta(minutes=15)).isoformat()
        update_player(psid, prison_until=until)
        return "🚨 Złapali Cię przy ucieczce. Kara wydłużona do 15 min."

    if cmd == "wykup":
        if not in_prison:
            return "Nie siedzisz w więzieniu."
        if chips<300:
            return f"Wykup kosztuje 300, masz {chips}."
        update_player(psid, chips=chips-300, prison_until="")
        return f"🔓 Wykupiłeś się. Saldo: {chips-300}"

    if cmd == "pojedynek":
        if len(parts)<2 or not parts[1].isdigit():
            return "Napisz np.: pojedynek 100"
        bet=int(parts[1])
        if bet<=0 or bet>chips:
            return f"Stawka musi być od 1 do {chips}."
        power=random.randint(1,100)+weapon*10+armor*5
        enemy=random.randint(1,100)
        if power>=enemy:
            update_player(psid, chips=chips+bet)
            return f"⚔️ Wygrywasz pojedynek {power} vs {enemy}! +{bet} żetonów. Saldo: {chips+bet}"
        update_player(psid, chips=chips-bet)
        return f"⚔️ Przegrywasz pojedynek {power} vs {enemy}. -{bet} żetonów. Saldo: {chips-bet}"

    if cmd == "ranking":
        rows = [(r["psid"], r["chips"]) for r in sb("GET", "players?select=psid,chips&order=chips.desc&limit=10")]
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
            update_player(psid, chips=new_chips)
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
        update_player(psid, chips=new_chips)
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
        print("Blad wysylania do Meta:", e.code, e.read().decode(errors="ignore"), flush=True)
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
                    try:
                        reply = handle_command(psid, text)
                    except Exception as e:
                        print("Blad komendy:", repr(e), flush=True)
                        reply = "⚠️ Baza chwilowo niedostępna, spróbuj za chwilę. Napisz: pomoc"
                    send_message(psid, reply)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"EVENT_RECEIVED")

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"Bot działa na porcie {PORT}, webhook: /webhook")
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()

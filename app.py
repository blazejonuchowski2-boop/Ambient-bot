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
BJ={}
BOSS={"hp":1000}
STOCK={"price":100}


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


def add_xp(psid,pl,amount):
    try:
        update_player(psid,xp=pl.get("xp",0)+amount)
    except Exception:
        pass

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
            "napad 2 — napadasz gracza nr 2 z rankingu\n"
            "wiezienie / ucieczka / wykup — gdy siedzisz\n"
            "pojedynek 100 — walka o żetony\n"
            "sklep bron / sklep pancerz — sprzęt do napadów i pojedynków\n"
            "randka — losowe spotkanie, czasem nagroda\n"
            "blackjack 100 / dobierz / stój\n"
            "kosci 100 — gra w kości z botem\n"
            "poziom / zadanie — XP i zadanie dzienne\n"
            "sklep auto / sklep dom / profil\n"
            "wyscig 100 / kolo — wyścig i koło fortuny\n"
            "sklep zwierze / zwierze — pupil\n"
            "klan NAZWA / klany\n"
            "boss / atak — wspólny boss\n"
            "gielda / kupakcje 1 / sprzedajakcje 1\n"
            "loteria / skrzynka / kopalnia / farma\n"
            "zgadnij 5 — zgadnij liczbę 1-10\n"
            "przelew 2 100 — wyślij żetony graczowi nr 2"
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
            "napad 2 — napadasz gracza nr 2 z rankingu\n"
            "wiezienie / ucieczka / wykup — gdy siedzisz\n"
            "pojedynek 100 — walka o żetony\n"
            "sklep bron / sklep pancerz — sprzęt do napadów i pojedynków\n"
            "randka — losowe spotkanie, czasem nagroda\n"
            "blackjack 100 / dobierz / stój\n"
            "kosci 100 — gra w kości z botem\n"
            "poziom / zadanie — XP i zadanie dzienne\n"
            "sklep auto / sklep dom / profil\n"
            "wyscig 100 / kolo — wyścig i koło fortuny\n"
            "sklep zwierze / zwierze — pupil\n"
            "klan NAZWA / klany\n"
            "boss / atak — wspólny boss\n"
            "gielda / kupakcje 1 / sprzedajakcje 1\n"
            "loteria / skrzynka / kopalnia / farma\n"
            "zgadnij 5 — zgadnij liczbę 1-10\n"
            "przelew 2 100 — wyślij żetony graczowi nr 2"
        )

    if cmd in ("łow", "low", "łowienie"):
        name, value, _ = catch_fish(rod)
        sb("POST", "fish", {"psid": psid, "name": name, "value": value})
        add_xp(psid,pl,10)
        try:
            today=date.today().isoformat()
            prog=pl.get("task_progress",0)+1 if pl.get("task_date")==today else 1
            update_player(psid,task_date=today,task_progress=prog)
        except Exception:
            pass
        return f"🫧 Bul bul! 🎣 Złowiłeś: {name} ({value} żetonów). Napisz „sprzedaj”, żeby sprzedać ryby."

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
            return "🎣 Sklep:\nsklep 2 — Wędka pro, 500\nsklep 3 — Wędka legenda, 2000\nsklep bron — broń +1, 800\nsklep pancerz — pancerz +1, 600\nsklep auto — Audi RS6, 5000\nsklep dom — Willa, 20000"
        if parts[1] in ("zwierze","zwierzę"):
            if pl.get("pet"): return f"Masz już pupila: {pl['pet']}"
            if chips<1000: return f"Pupil kosztuje 1000, masz {chips}."
            pet=random.choice(["Pies Rex","Kot Luna","Papuga Rio","Chomik Turbo"])
            update_player(psid,chips=chips-1000,pet=pet)
            return f"🐾 Kupiony pupil: {pet}! Saldo: {chips-1000}"
        if parts[1] in ("auto","dom"):
            kind="car" if parts[1]=="auto" else "house"
            price=5000 if kind=="car" else 20000
            item="Audi RS6" if kind=="car" else "Willa"
            if pl.get(kind):
                return f"Masz już: {pl[kind]}"
            if chips<price:
                return f"{item} kosztuje {price}, masz {chips}."
            update_player(psid,chips=chips-price,**{kind:item})
            return f"✅ Kupione: {item}! Saldo: {chips-price}"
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

    if cmd == "napad" and len(parts)>1 and parts[1].isdigit():
        rows=sb("GET","players?select=*&order=chips.desc&limit=10")
        idx=int(parts[1])-1
        if idx<0 or idx>=len(rows):
            return "Nie ma takiego gracza w rankingu. Napisz: ranking"
        target=rows[idx]
        if target["psid"]==psid:
            return "Nie możesz napaść samego siebie."
        if target["chips"]<100:
            return "Ten gracz ma za mało żetonów, nie opłaca się."
        chance=45+weapon*10-target.get("armor",0)*5
        if random.randint(1,100)<=chance:
            loot=min(target["chips"],random.randint(100,500))
            update_player(target["psid"],chips=target["chips"]-loot)
            update_player(psid,chips=chips+loot)
            send_image(target["psid"],ATTACK_IMAGE)
            send_message(target["psid"],f"🚨 Zostałeś zaatakowany! Gracz ukradł Ci {loot} żetonów.")
            return f"🦹 Napadłeś gracza nr {idx+1} i ukradłeś {loot} żetonów! Saldo: {chips+loot}"
        until=(now+timedelta(minutes=10)).isoformat()
        fine=min(chips,200)
        update_player(psid,chips=chips-fine,prison_until=until)
        return f"🚨 Gracz nr {idx+1} Cię pokonał! Grzywna {fine} i 10 min więzienia."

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

    if cmd == "loteria":
        if chips<50: return "Los kosztuje 50 żetonów."
        win=random.choice([0,0,0,50,100,250,1000,5000])
        update_player(psid,chips=chips-50+win)
        return f"🎟️ Loteria: {'wygrana '+str(win)+' żetonów!' if win else 'pusty los.'} Saldo: {chips-50+win}"
    if cmd == "skrzynka":
        if chips<300: return "Skrzynka kosztuje 300 żetonów."
        prize=random.choice([50,100,200,400,800,2000])
        update_player(psid,chips=chips-300+prize)
        return f"📦 W skrzynce było {prize} żetonów. Saldo: {chips-300+prize}"
    if cmd == "kopalnia":
        gain=random.randint(20,200); add_xp(psid,pl,5)
        update_player(psid,chips=chips+gain)
        return f"⛏️ Wykopałeś złoto warte {gain} żetonów. Saldo: {chips+gain}"
    if cmd == "farma":
        gain=random.randint(30,150); add_xp(psid,pl,5)
        update_player(psid,chips=chips+gain)
        return f"🌾 Zebrałeś plony i sprzedałeś za {gain} żetonów. Saldo: {chips+gain}"
    if cmd == "zgadnij":
        if len(parts)<2 or not parts[1].isdigit(): return "Napisz np.: zgadnij 5"
        guess=int(parts[1]); secret=random.randint(1,10)
        if guess==secret:
            update_player(psid,chips=chips+500); return f"🎯 Trafiłeś! Liczba to {secret}. +500 żetonów. Saldo: {chips+500}"
        return f"❌ Pudło. Liczba to {secret}."
    if cmd == "przelew":
        if len(parts)<3 or not parts[1].isdigit() or not parts[2].isdigit():
            return "Napisz np.: przelew 2 100"
        rows=sb("GET","players?select=*&order=chips.desc&limit=10")
        idx=int(parts[1])-1; amount=int(parts[2])
        if idx<0 or idx>=len(rows): return "Nie ma takiego gracza w rankingu."
        target=rows[idx]
        if target["psid"]==psid: return "Nie możesz przelać samemu sobie."
        if amount<=0 or amount>chips: return f"Kwota od 1 do {chips}."
        update_player(target["psid"],chips=target["chips"]+amount)
        update_player(psid,chips=chips-amount)
        send_message(target["psid"],f"💸 Dostałeś przelew {amount} żetonów!")
        return f"💸 Wysłano {amount} żetonów do gracza nr {idx+1}. Saldo: {chips-amount}"

    if cmd in ("wyscig","wyścig"):
        if len(parts)<2 or not parts[1].isdigit():
            return "Napisz np.: wyscig 100"
        bet=int(parts[1])
        if bet<=0 or bet>chips: return f"Stawka od 1 do {chips}."
        mine=random.randint(1,100)+(50 if pl.get("car") else 0); rival=random.randint(1,100)+25
        if mine>rival:
            update_player(psid,chips=chips+bet); add_xp(psid,pl,15)
            return f"🏎️ Wygrywasz wyścig {mine} vs {rival}! +{bet}. Saldo: {chips+bet}"
        update_player(psid,chips=chips-bet)
        return f"🏎️ Przegrywasz wyścig {mine} vs {rival}. -{bet}. Saldo: {chips-bet}"
    if cmd in ("kolo","koło"):
        if chips<100: return "Koło fortuny kosztuje 100 żetonów."
        prize=random.choice([0,50,100,150,200,500,1000])
        update_player(psid,chips=chips-100+prize)
        return f"🎡 Koło fortuny: wygrana {prize} żetonów. Saldo: {chips-100+prize}"
    if cmd in ("zwierze","zwierzę"):
        if not pl.get("pet"): return "Nie masz pupila. Napisz: sklep zwierze"
        bonus=random.randint(10,100); update_player(psid,chips=chips+bonus)
        return f"🐾 {pl['pet']} znalazł {bonus} żetonów! Saldo: {chips+bonus}"
    if cmd == "klan":
        if len(parts)<2: return "Napisz np.: klan Wilki"
        name=" ".join(parts[1:])[:30]
        update_player(psid,clan=name)
        return f"🛡️ Dołączyłeś do klanu {name}."
    if cmd == "klany":
        rows=sb("GET","players?select=clan,chips")
        clans={}
        for r in rows:
            if r.get("clan"): clans[r["clan"]]=clans.get(r["clan"],0)+r["chips"]
        if not clans: return "Brak klanów. Napisz: klan Wilki"
        lines=[f"{i}. {n} — {c} żetonów" for i,(n,c) in enumerate(sorted(clans.items(),key=lambda x:-x[1]),1)]
        return "🛡️ Klany:\n" + "\n".join(lines)
    if cmd == "boss":
        return f"👹 Boss ma {BOSS['hp']}/1000 HP. Napisz: atak"
    if cmd == "atak":
        dmg=random.randint(10,60)+weapon*10; BOSS["hp"]-=dmg
        if BOSS["hp"]<=0:
            BOSS["hp"]=1000; update_player(psid,chips=chips+2000); add_xp(psid,pl,100)
            return f"👹 Zadałeś {dmg} obrażeń i pokonałeś bossa! +2000 żetonów. Saldo: {chips+2000}"
        return f"⚔️ Zadałeś bossowi {dmg} obrażeń. Zostało mu {BOSS['hp']} HP."
    if cmd in ("gielda","giełda"):
        STOCK["price"]=max(10,STOCK["price"]+random.randint(-20,20))
        return f"📈 Cena akcji: {STOCK['price']} żetonów. Masz akcji: {pl.get('shares',0)}. kupakcje 1 / sprzedajakcje 1"
    if cmd in ("kupakcje","sprzedajakcje"):
        if len(parts)<2 or not parts[1].isdigit(): return f"Napisz np.: {cmd} 1"
        n=int(parts[1]); price=STOCK["price"]
        if cmd=="kupakcje":
            if chips<n*price: return f"Potrzebujesz {n*price}, masz {chips}."
            update_player(psid,chips=chips-n*price,shares=pl.get("shares",0)+n)
            return f"📈 Kupione {n} akcji po {price}. Saldo: {chips-n*price}"
        if pl.get("shares",0)<n: return f"Masz tylko {pl.get('shares',0)} akcji."
        update_player(psid,chips=chips+n*price,shares=pl.get("shares",0)-n)
        return f"📉 Sprzedane {n} akcji po {price}. Saldo: {chips+n*price}"

    if cmd == "blackjack":
        if len(parts)<2 or not parts[1].isdigit():
            return "Napisz np.: blackjack 100"
        bet=int(parts[1])
        if bet<=0 or bet>chips:
            return f"Stawka od 1 do {chips}."
        deck=[2,3,4,5,6,7,8,9,10,10,10,10,11]*4
        random.shuffle(deck)
        BJ[psid]={"bet":bet,"player":[deck.pop(),deck.pop()],"dealer":[deck.pop(),deck.pop()],"deck":deck}
        total=sum(BJ[psid]["player"])
        return f"🃏 Twoje karty: {BJ[psid]['player']} = {total}. Krupier ma {BJ[psid]['dealer'][0]} i ?. Napisz: dobierz albo stój"
    if cmd in ("dobierz","stój","stoj"):
        game=BJ.get(psid)
        if not game:
            return "Najpierw napisz: blackjack 100"
        if cmd=="dobierz":
            game["player"].append(game["deck"].pop())
            total=sum(game["player"])
            if total>21:
                del BJ[psid]; update_player(psid,chips=chips-game["bet"])
                return f"🃏 {game['player']} = {total}. Za dużo! -{game['bet']}. Saldo: {chips-game['bet']}"
            return f"🃏 Twoje karty: {game['player']} = {total}. dobierz albo stój"
        while sum(game["dealer"])<17:
            game["dealer"].append(game["deck"].pop())
        pt,dt=sum(game["player"]),sum(game["dealer"]); bet=game["bet"]; del BJ[psid]
        if dt>21 or pt>dt:
            update_player(psid,chips=chips+bet); add_xp(psid,pl,20)
            return f"🃏 Ty {pt}, krupier {dt}. Wygrywasz +{bet}! Saldo: {chips+bet}"
        if pt==dt:
            return f"🃏 Ty {pt}, krupier {dt}. Remis, stawka wraca."
        update_player(psid,chips=chips-bet)
        return f"🃏 Ty {pt}, krupier {dt}. Przegrywasz -{bet}. Saldo: {chips-bet}"
    if cmd in ("kosci","kości"):
        if len(parts)<2 or not parts[1].isdigit():
            return "Napisz np.: kosci 100"
        bet=int(parts[1])
        if bet<=0 or bet>chips:
            return f"Stawka od 1 do {chips}."
        mine=random.randint(1,6)+random.randint(1,6); bot=random.randint(1,6)+random.randint(1,6)
        if mine>bot:
            update_player(psid,chips=chips+bet); return f"🎲 Ty {mine}, bot {bot}. +{bet}! Saldo: {chips+bet}"
        if mine==bot:
            return f"🎲 Ty {mine}, bot {bot}. Remis."
        update_player(psid,chips=chips-bet); return f"🎲 Ty {mine}, bot {bot}. -{bet}. Saldo: {chips-bet}"
    if cmd == "poziom":
        xp=pl.get("xp",0); lvl=xp//100+1
        return f"⭐ Poziom {lvl}, XP {xp}. Do następnego poziomu brakuje {100-xp%100} XP."
    if cmd == "zadanie":
        today=date.today().isoformat()
        prog=pl.get("task_progress",0) if pl.get("task_date")==today else 0
        if prog>=5:
            if pl.get("task_claimed")==today:
                return "✅ Zadanie dzienne odebrane. Wróć jutro."
            try: update_player(psid,chips=chips+500,task_claimed=today)
            except Exception: update_player(psid,chips=chips+500)
            return f"🎁 Zadanie wykonane! +500 żetonów. Saldo: {chips+500}"
        return f"🎯 Zadanie dzienne: złów 5 ryb. Masz {prog}/5. Nagroda 500 żetonów."
    if cmd == "profil":
        return f"👤 Profil\n🪙 {chips} żetonów\n⭐ Poziom {pl.get('xp',0)//100+1} (XP {pl.get('xp',0)})\n🎣 Wędka {rod}\n⚔️ Broń {weapon}, pancerz {armor}\n🚗 Auto: {pl.get('car') or 'brak'}\n🏠 Dom: {pl.get('house') or 'brak'}\n🐾 Pupil: {pl.get('pet') or 'brak'}\n🛡️ Klan: {pl.get('clan') or 'brak'}"
    if cmd == "randka":
        events=[
            ("☕ Poszliście na kawę. Miła rozmowa, bez nagrody.",0),
            ("🎬 Kino i popcorn. Dostałeś napiwek od obsługi.",50),
            ("🎣 Randka nad wodą. Złowiła złotą rybę i oddała Ci część zysku!",300),
            ("🍕 Pizza na pół. Płacisz za oboje.",-80),
            ("🌹 Spacer o zachodzie słońca. Znalazłeś portfel z żetonami.",150),
            ("🎰 Randka w kasynie. Ona wygrywa i dzieli się wygraną!",200),
        ]
        send_image(psid,RANDKA_IMAGE)
        text,delta=random.choice(events)
        delta=max(delta,-chips)
        update_player(psid,chips=chips+delta)
        return f"{text}\nSaldo: {chips+delta}"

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


ATTACK_IMAGE="https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/atak.png"
RANDKA_IMAGE="https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/randka.png"
EVENT_IMAGES={
 "łow":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/lowienie.png","low":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/lowienie.png","plecak":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/lowienie.png","sprzedaj":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/lowienie.png",
 "slots":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/kasyno.png","ruletka":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/kasyno.png","blackjack":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/kasyno.png","kosci":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/kasyno.png","loteria":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/kasyno.png","skrzynka":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/kasyno.png","kolo":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/kasyno.png","zgadnij":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/kasyno.png",
 "praca":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/wiezienie.png","wiezienie":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/wiezienie.png","więzienie":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/wiezienie.png","ucieczka":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/wiezienie.png","wykup":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/wiezienie.png","napad":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/atak.png","pojedynek":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/atak.png","atak":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/atak.png","boss":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/wyscig.png",
 "wyscig":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/wyscig.png","wyścig":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/wyscig.png","kopalnia":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/wyscig.png","farma":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/wyscig.png","gielda":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/kasyno.png","giełda":"https://raw.githubusercontent.com/blazejonuchowski2-boop/Ambient-bot/main/kasyno.png",
}

def send_image(psid,url):
    if not PAGE_ACCESS_TOKEN:
        return
    data=json.dumps({"recipient":{"id":psid},"message":{"attachment":{"type":"image","payload":{"url":url,"is_reusable":True}}}}).encode()
    req=urllib.request.Request(f"https://graph.facebook.com/v21.0/me/messages?access_token={PAGE_ACCESS_TOKEN}",data=data,headers={"Content-Type":"application/json"})
    try:
        urllib.request.urlopen(req,timeout=10)
    except Exception as e:
        print("Blad obrazka:",repr(e),flush=True)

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
                    print("Wiadomosc:", text, flush=True)
                    send_message(psid, reply)
                    _cmd=text.strip().lower().split()[0] if text.strip() else ""
                    if _cmd in EVENT_IMAGES:
                        send_image(psid, EVENT_IMAGES[_cmd])
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"EVENT_RECEIVED")

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"Bot działa na porcie {PORT}, webhook: /webhook")
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()

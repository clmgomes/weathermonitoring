"""Monitor experimental de risco de granizo. Usa só a biblioteca padrão."""
import json, math, os, smtplib, statistics, time, urllib.parse, urllib.request
from email.message import EmailMessage

MODELOS = ["ecmwf_ifs025", "gfs_seamless", "icon_seamless"]
VARS = ("cape,precipitation,weather_code,wind_speed_10m,wind_direction_10m,"
        "wind_speed_500hPa,wind_direction_500hPa,temperature_500hPa,freezing_level_height")
env = lambda k, d="": os.environ.get(k) or d
lim = lambda x: max(0.0, min(1.0, x))

def buscar(modelo, lat, lon):
    q = urllib.parse.urlencode(dict(latitude=lat, longitude=lon, hourly=VARS, models=modelo,
        wind_speed_unit="kn", forecast_hours=6, timezone="auto"))
    with urllib.request.urlopen("https://api.open-meteo.com/v1/forecast?" + q, timeout=30) as r:
        return json.load(r)["hourly"]

def calcular(h, i):
    g = lambda k: h[k][i] if k in h else None
    cape, v1, d1, v2, d2 = [g(k) for k in ("cape", "wind_speed_10m", "wind_direction_10m",
                                           "wind_speed_500hPa", "wind_direction_500hPa")]
    if None in (cape, v1, d1, v2, d2):
        return None
    xy = lambda v, d: (v * math.sin(math.radians(d)), v * math.cos(math.radians(d)))
    cis = math.dist(xy(v1, d1), xy(v2, d2))
    itens = [(lim((cape - 300) / 2200), .45), (lim((cis - 15) / 30), .3)]
    t, z = g("temperature_500hPa"), g("freezing_level_height")
    if t is not None:
        itens.append((lim((-6 - t) / 10), .15))
    if z is not None:
        itens.append((lim((5000 - z) / 1200), .1))
    base = sum(v * p for v, p in itens) / sum(p for _, p in itens)
    if cape < 100:
        base *= .2
    chuva, wc = g("precipitation") or 0, g("weather_code") or 0
    gatilho = 1 if chuva >= 1 or wc >= 95 else .75 if chuva > .1 else .45
    return 1 + 9 * base * gatilho

def whatsapp(texto):
    q = urllib.parse.urlencode(dict(phone=env("WHATS_PHONE"), text=texto, apikey=env("WHATS_APIKEY")))
    r = urllib.request.urlopen("https://api.callmebot.com/whatsapp.php?" + q, timeout=30).read().decode(errors="ignore")
    for segredo in (env("WHATS_APIKEY"), env("WHATS_PHONE").lstrip("+")):
        r = r.replace(segredo, "***") if segredo else r
    print("CallMeBot:", r[:400])
    if "ERROR" in r or "invalid" in r.lower():
        raise RuntimeError("CallMeBot recusou")

def email(texto):
    m = EmailMessage()
    m["Subject"], m["From"], m["To"] = "Alerta de granizo", env("EMAIL_USER"), env("EMAIL_TO")
    m.set_content(texto)
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as s:
        s.starttls()
        s.login(env("EMAIL_USER"), env("EMAIL_PASS"))
        s.send_message(m)

def enviar(texto):
    canais = [f for chave, f in (("WHATS_APIKEY", whatsapp), ("EMAIL_PASS", email)) if env(chave)]
    if not canais:
        raise SystemExit("Nenhum canal de aviso configurado.")
    ok = 0
    for f in canais:
        try:
            f(texto); ok += 1
        except Exception as e:  # não imprime detalhes para não expor segredos no log
            print(f"Falha em {f.__name__}: {type(e).__name__}")
    if not ok:
        raise SystemExit("Nenhum aviso foi enviado.")

def main():
    if env("TESTE") == "true":
        return enviar("Teste do monitor de granizo.")
    lat, lon = env("LAT"), env("LON")
    if not (lat and lon):
        raise SystemExit("Defina os segredos LAT e LON.")
    dados = []
    for m in MODELOS:
        try:
            dados.append(buscar(m, lat, lon))
        except Exception as e:
            print(f"{m}: {type(e).__name__}")
    horas = []
    for i, hora in enumerate(dados[0]["time"] if dados else []):
        notas = [n for h in dados if (n := calcular(h, i)) is not None]
        if notas:
            horas.append((round(statistics.median(notas)), hora, len(notas)))
    if not horas:
        raise SystemExit("Sem dados dos modelos.")
    nota, hora, qtd = max(horas, key=lambda x: x[0])
    print(f"Pico: {nota}/10 ({qtd} modelos)")
    try:
        with open("estado.json") as f:
            ant = json.load(f)
    except (OSError, ValueError):
        ant = {"nota": 0, "quando": 0}
    if nota < int(env("LIMITE", "6")):
        return
    # repete só se o risco subir ou após 6 horas
    if nota <= ant["nota"] and time.time() - ant["quando"] < 6 * 3600:
        return
    enviar(f"Risco de granizo {nota}/10 por volta de {hora.replace('T', ' ')} (hora local). "
           f"{qtd} modelos. Índice experimental: confira INMET e radar.")
    with open("estado.json", "w") as f:
        json.dump({"nota": nota, "quando": time.time()}, f)

main()

import json, os, re, urllib.request, urllib.parse

# Pagine Wikipedia con le tabelle dei record
PAGINE = {
    "Atletica (primati mondiali)": "World records in athletics",
    "Nuoto (primati mondiali)": "List of world records in swimming",
}
SNAPSHOT = "snapshots/records.json"
TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

def scarica_tabella(titolo):
    url = ("https://en.wikipedia.org/w/api.php?action=parse&page="
           + urllib.parse.quote(titolo) + "&prop=text&format=json")
    req = urllib.request.Request(url, headers={"User-Agent": "RecordAlert/1.0"})
    dati = json.load(urllib.request.urlopen(req))
    html = dati["parse"]["text"]["*"]

    righe = []
    for tr in re.findall(r"<tr.*?</tr>", html, re.S):
        celle = [re.sub(r"<[^>]+>", "", c).strip()
                 for c in re.findall(r"<t[dh].*?</t[dh]>", tr, re.S)]
        celle = [c for c in celle if c]
        if len(celle) >= 2:
            righe.append(" | ".join(celle[:6]))
    return righe

def invia_telegram(testo):
    testo = testo[:4000]
    url = "https://api.telegram.org/bot%s/sendMessage" % TOKEN
    dati = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": testo}).encode()
    urllib.request.urlopen(urllib.request.Request(url, data=dati))

def main():
    attuale = {}
    for nome, pagina in PAGINE.items():
        attuale[nome] = scarica_tabella(pagina)

    vecchio = {}
    if os.path.exists(SNAPSHOT):
        with open(SNAPSHOT) as f:
            vecchio = json.load(f)

    if vecchio:
        for nome, righe in attuale.items():
            precedenti = set(vecchio.get(nome, []))
            nuovi = [r for r in righe if r not in precedenti]
            spariti = [r for r in precedenti if r not in set(righe)]
            cambiamenti = nuovi + spariti
            for r in cambiamenti[:10]:
                invia_telegram(f"🏆 Possibile nuovo record ({nome}):\n{r}")

    os.makedirs(os.path.dirname(SNAPSHOT), exist_ok=True)
    with open(SNAPSHOT, "w") as f:
        json.dump(attuale, f, indent=1)

    # Snapshot pubblico che l'app legge
    feed = []
    for nome, righe in attuale.items():
        for r in righe:
            feed.append({"cat": nome, "riga": r})
    with open("snapshots/feed.json", "w") as f:
        json.dump(feed, f)

main()

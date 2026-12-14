
import os
import json
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

BOT_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

def get_json(url):
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "CryptoRadarAI/1.0"}
        )
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode())
    except Exception as e:
        print("Source indisponible:", str(e))
        return None

def get_news(query):
    try:
        url = (
            "https://news.google.com/rss/search?q="
            + urllib.parse.quote(query)
            + "&hl=fr&gl=FR&ceid=FR:fr"
        )
        req = urllib.request.Request(
            url, headers={"User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=20) as r:
            root = ET.fromstring(r.read())

        results = []
        for item in root.findall(".//item")[:4]:
            title = item.findtext("title", "")
            link = item.findtext("link", "")
            if title:
                results.append((title, link))
        return results
    except Exception:
        return []

def get_trending():
    data = get_json(
        "https://api.coingecko.com/api/v3/search/trending"
    )
    if not data:
        return []

    results = []
    for item in data.get("coins", [])[:7]:
        coin = item.get("item", {})
        results.append(
            coin.get("name", "Inconnu")
            + " (" + coin.get("symbol", "?").upper() + ")"
        )
    return results

def get_market_signals():
    data = get_json(
        "https://api.binance.com/api/v3/ticker/24hr"
    )
    if not isinstance(data, list):
        return []

    coins = [
        c for c in data
        if c.get("symbol", "").endswith("USDT")
        and float(c.get("quoteVolume", 0) or 0) > 5_000_000
    ]

    coins.sort(
        key=lambda c: float(c.get("priceChangePercent", 0)),
        reverse=True
    )

    results = []
    for c in coins[:7]:
        change = float(c.get("priceChangePercent", 0))
        volume = float(c.get("quoteVolume", 0))
        results.append(
            f"{c['symbol']} : {change:+.2f}% / "
            f"Volume {volume / 1_000_000:.1f} M$"
        )
    return results

def format_news(title, items):
    text = f"\n<b>{title}</b>\n"
    if not items:
        return text + "Aucune information trouvée.\n"

    for item in items[:4]:
        if isinstance(item, tuple):
            name, link = item
            text += f'• <a href="{link}">{name}</a>\n'
        else:
            text += f"• {item}\n"
    return text

def send_telegram(message):
    if not BOT_TOKEN or not CHAT_ID:
        raise RuntimeError("Secrets Telegram manquants")

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = urllib.parse.urlencode({
        "chat_id": CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": "true"
    }).encode()

    req = urllib.request.Request(url, data=payload)
    with urllib.request.urlopen(req, timeout=20) as r:
        result = json.loads(r.read().decode())
        if not result.get("ok"):
            raise RuntimeError("Envoi Telegram impossible")

def main():
    now = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")

    report = (
        "🤖 <b>CRYPTORADAR AI</b>\n"
        f"📅 {now}\n"
        "━━━━━━━━━━━━━━━━━━\n"
    )

    report += format_news("🔥 Cryptos tendances", get_trending())
    report += format_news("📈 Signaux de marché Binance", get_market_signals())

    report += format_news(
        "🚀 Nouveaux listings",
        get_news('"Binance" listing new token')
    )

    report += format_news(
        "🪂 Airdrops",
        get_news('crypto airdrop new campaign')
    )

    report += format_news(
        "🎮 Jeux et applications rémunérateurs",
        get_news('crypto games play to earn rewards withdrawal')
    )

    report += format_news(
        "🛡️ Risques et arnaques",
        get_news('crypto scam warning rug pull fraud')
    )

    report += (
        "\n<b>⚠️ Vérifications importantes</b>\n"
        "• Les actualités ne prouvent pas qu'un projet est fiable.\n"
        "• Les retraits doivent être testés et documentés.\n"
        "• Les signaux de hausse ne garantissent aucun bénéfice.\n"
        "• Ne verse jamais d'argent pour débloquer un retrait.\n"
        "\n<i>Rapport automatique – aucune transaction exécutée.</i>"
    )

    send_telegram(report)
    print("Rapport envoyé avec succès.")

if __name__ == "__main__":
    main()

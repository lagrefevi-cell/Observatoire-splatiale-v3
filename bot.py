import os
import json
import html
import re
import requests
import feedparser

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

FEEDS = [
    "https://www.nasa.gov/feed/",
    "https://www.esa.int/rssfeed/TopNews",
]

SEEN_FILE = "seen.json"

KEYWORDS = [
    "astronomy", "space", "universe", "galaxy", "star",
    "supernova", "black hole", "nebula", "exoplanet",
    "planet", "asteroid", "comet", "telescope",
    "neutron star", "pulsar", "cosmos", "milky way"
]

def clean_text(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def load_seen():
    if os.path.exists(SEEN_FILE):
        with open(SEEN_FILE, "r", encoding="utf-8") as file:
            return set(json.load(file))
    return set()


def save_seen(seen):
    with open(SEEN_FILE, "w", encoding="utf-8") as file:
        json.dump(sorted(seen), file, ensure_ascii=False, indent=2)
        

def get_articles():
    articles = []

    for feed_url in FEEDS:
        try:
            response = requests.get(
                feed_url,
                timeout=20,
                headers={"User-Agent": "Mozilla/5.0"}
            )
            response.raise_for_status()

            feed = feedparser.parse(response.content)

            for entry in feed.entries:
                title = clean_text(entry.get("title", "Sans titre"))
                summary = clean_text(
                    entry.get("summary", entry.get("description", ""))
                )
                link = entry.get("link", "")
                article_id = entry.get("id") or link or title

                content = (title + " " + summary).lower()

                if any(word in content for word in KEYWORDS):
                    articles.append({
                        "id": article_id,
                        "title": title,
                        "summary": summary[:500],
                        "link": link
                    })

        except Exception as error:
            print(f"Flux indisponible : {feed_url} — {error}")

    return articles

def send_telegram(message):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"

    response = requests.post(
        url,
        data={
            "chat_id": CHAT_ID,
            "text": message,
            "disable_web_page_preview": False,
        },
        timeout=20,
    )

    try:
        data = response.json()
    except ValueError:
        raise RuntimeError(
            f"Réponse Telegram invalide : HTTP {response.status_code}"
        )

    if not response.ok or not data.get("ok"):
        raise RuntimeError(
            f"Telegram refuse le message : HTTP {response.status_code} — "
            f"{data.get('description', 'Erreur inconnue')}"
        )

def main():
    seen = load_seen()
    first_run = not os.path.exists(SEEN_FILE)

    articles = get_articles()

    unique = {}
    for article in articles:
        unique[article["id"]] = article

    articles = list(unique.values())

    if first_run:
        selected = articles[:3]
        seen.update(article["id"] for article in articles)
    else:
        selected = [
            article for article in articles
            if article["id"] not in seen
        ][:5]

    for article in selected:
        message = (
            "🌌 NOUVELLE ACTUALITÉ SPATIALE\n\n"
            f"🔭 {article['title']}\n\n"
            f"{article['summary']}\n\n"
            f"🔗 Lire l'article : {article['link']}"
        )

        send_telegram(message)
        print(f"Message envoyé : {article['title']}")

    save_seen(seen)
    print("Vérification terminée.")


if __name__ == "__main__":
    main()

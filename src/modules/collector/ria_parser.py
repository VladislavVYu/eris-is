import csv
import os
import requests
from bs4 import BeautifulSoup
from datetime import datetime

from src.db import SessionLocal
from src.db.models import Mention
from src.modules.analytics.sentiment import score_text

RIA_RSS = "https://ria.ru/export/rss2/archive/index.xml"
KEYWORDS = ["связь", "вышка", "демонтаж", "отключение", "телеком",
            "билайн", "оператор связи", "социальная ответственность",
            "базовая станция"]
CSV_FALLBACK = "data/samples/mentions_ria.csv"


def _parse_rss(limit=50):
    headers = {"User-Agent": "Mozilla/5.0 (Eris Pilot)"}
    resp = requests.get(RIA_RSS, headers=headers, timeout=15)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.content, "xml")
    items = soup.find_all("item")
    results = []
    for item in items:
        title = (item.title.text or "").strip() if item.title else ""
        link = (item.link.text or "").strip() if item.link else ""
        pub = (item.pubDate.text or "").strip() if item.pubDate else ""
        desc = (item.description.text or "").strip() if item.description else ""
        text = f"{title}. {desc}".strip()
        if any(kw.lower() in text.lower() for kw in KEYWORDS):
            results.append({"published_at": pub, "url": link, "title": title, "text": text})
        if len(results) >= limit:
            break
    return results


def _load_csv(path=CSV_FALLBACK):
    if not os.path.exists(path):
        return []
    results = []
    with open(path, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            results.append({
                "published_at": row.get("published_at", ""),
                "url": row.get("url", ""),
                "title": row.get("title", ""),
                "text": row.get("text", ""),
            })
    return results


def _parse_date(s):
    if not s:
        return None
    for fmt in ("%a, %d %b %Y %H:%M:%S %z", "%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def collect_ria_mentions(limit=50, fallback_to_csv=True):
    items, source = None, "ria_rss"
    try:
        items = _parse_rss(limit=limit)
    except Exception as e:
        print(f"[RIA] Online fetch failed: {e}")
        if fallback_to_csv:
            items = _load_csv()
            source = "csv_fallback"
    if not items:
        return {"loaded": 0, "source": source}

    session = SessionLocal()
    loaded = 0
    try:
        for it in items:
            url = it["url"]
            if not url:
                continue
            if session.query(Mention).filter(Mention.url == url).first():
                continue
            text = it["text"]
            m = Mention(
                source_type="ria", source_name="РИА Новости",
                url=url, published_at=_parse_date(it["published_at"]),
                text_content={"title": it["title"], "text": text},
                sentiment_score=score_text(text),
            )
            session.add(m)
            loaded += 1
        session.commit()
    finally:
        session.close()
    return {"loaded": loaded, "source": source}

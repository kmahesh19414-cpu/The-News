import concurrent.futures
import datetime
import email.utils
import hashlib
import html
import json
import os
import re
import ssl
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

CATEGORIES = [
    "All",
    "Alwar",
    "Rajasthan",
    "National",
    "Geography",
    "Politics",
    "Technology",
    "Economy",
    "Sports",
    "World",
]

BLOCKED_KEYWORDS = [
    "बॉलीवुड", "अभिनेता", "अभिनेत्री", "सेंसर बोर्ड", "फिल्म", "बॉक्स ऑफिस",
    "रियलिटी शो", "बिग बॉस", "राशिफल", "ज्योतिष", "कुंडली", "पंचांग", "तलाक", "लव लाइफ",
    "अफेयर", "बिकिनी", "वायरल वीडियो", "सीरियल", "ट्रेलर", "टीजर", "हनीमून",
    "रेप", "कत्ल", "खुदकुशी", "मर्डर", "हत्याकांड", "बलात्कार", "सुसाइड",
    "सट्टा", "मटका", "ड्रीम11", "फैंटेसी टीम", "बेस्ट ऑफर", "बंपर छूट",
    "स्मार्टफोन", "गेमिंग", "वीडियो गेम", "जीटीए", "पबजी", "फ्री फायर",
    "रिचार्ज", "प्रीपेड", "पोस्टपेड", "ब्रॉडबैंड", "एयरफाइबर", "स्मार्ट टीवी",
    "ईयरबड्स", "स्मार्टवॉच", "आईफोन", "वनप्लस", "रेडमी", "रियलमी", "वीवो", "ओप्पो",
    "bollywood", "bigg boss", "box office", "celebrity", "actress", "actor",
    "horoscope", "astrology", "zodiac", "panchang", "trailer", "teaser", "gossip",
    "viral video", "reality show", "tv serial", "divorce", "dating",
    "wedding pics", "fashion week", "bikini", "murder", "rape", "suicide",
    "satta", "matka", "dream11", "fantasy team", "betting tips",
    "movie review", "ott release", "gta 6", "video game", "playstation",
    "samsung galaxy", "iphone", "oneplus", "redmi", "realme", "recharge plan",
    "prepaid plan", "smart tv", "earbuds", "smartwatch", "unboxing", "sale offer",
]

ALWAR_KEYWORDS = [
    "अलवर", "भिवाड़ी", "नीमराणा", "बहरोड़", "तिजारा", "सरिस्का", "रामगढ़",
    "खैरथल", "राजगढ़", "थानागाजी", "मुंडावर", "बानसूर", "कठूमर", "लक्ष्मणगढ़",
    "किशनगढ़ बास", "कोटकासिम", "टपूकड़ा", "मालाखेड़ा", "उमरैण", "बाला किला",
    "सिलीसेढ़", "गोविंदगढ़", "रैणी", "शाहजहांपुर", "नौगांवा", "बड़ौदामेव",
    "alwar", "bhiwadi", "neemrana", "behror", "tijara", "sariska", "ramgarh",
    "khairthal", "rajgarh", "thanagazi", "mundawar", "bansur", "kathumar",
    "laxmangarh", "kishangarh bas", "kotkasim", "tapukara", "malakhera",
    "bala qila", "siliserh", "govindgarh", "shahjahanpur",
]

RAJASTHAN_KEYWORDS = [
    "राजस्थान", "जयपुर", "जोधपुर", "उदयपुर", "कोटा", "अजमेर", "बीकानेर",
    "भरतपुर", "सीकर", "झुंझुनू", "दौसा", "करौली", "सवाई माधोपुर", "भीलवाड़ा",
    "पाली", "नागौर", "चूरू", "हनुमानगढ़", "श्रीगंगानगर", "बाड़मेर", "जैसलमेर",
    "भजनलाल शर्मा", "राजस्थान सरकार", "जयपुर हाईकोर्ट", "आरपीएससी", "रीट",
    "rajasthan", "jaipur", "jodhpur", "udaipur", "kota", "ajmer", "bikaner",
    "bharatpur", "sikar", "jhunjhunu", "dausa", "bhilwara", "jaisalmer",
    "bhajanlal sharma", "rajasthan government", "rpsc", "rajasthan high court",
]

GEO_KEYWORDS = [
    "भूगोल", "नदी", "पर्वत", "हिमालय", "अरावली", "जलवायु", "मानसून", "चक्रवात", "भूकंप",
    "ज्वालामुखी", "ग्लेशियर", "पर्यावरण", "वन्यजीव", "राष्ट्रीय उद्यान", "महासागर",
    "प्रदूषण", "वायु गुणवत्ता", "बाढ़", "सूखा", "मौसम विभाग", "रामसर", "जैव विविधता",
    "geography", "river", "mountain", "himalaya", "aravalli", "climate", "monsoon", "cyclone",
    "earthquake", "volcano", "glacier", "environment", "wildlife", "national park",
    "ocean", "forest", "biodiversity", "wetland", "ramsar", "weather", "pollution", "aqi",
]

POLITY_KEYWORDS = [
    "संविधान", "सुप्रीम कोर्ट", "उच्च न्यायालय", "हाईकोर्ट", "संसद", "लोकसभा",
    "राज्यसभा", "विधेयक", "अधिनियम", "राष्ट्रपति", "प्रधानमंत्री", "चुनाव आयोग",
    "राज्यपाल", "सरकारी योजना", "मंत्रालय", "कैबिनेट", "नीति आयोग", "अनुच्छेद",
    "केंद्र सरकार", "संशोधन", "कानून", "अध्यादेश",
    "constitution", "supreme court", "high court", "parliament", "lok sabha",
    "rajya sabha", "bill", "act", "president", "prime minister", "election commission",
    "governor", "scheme", "yojana", "ministry", "cabinet", "niti aayog", "amendment",
    "judiciary", "policy", "governance",
]

SCITECH_KEYWORDS = [
    "इसरो", "नासा", "अंतरिक्ष", "उपग्रह", "रॉकेट", "मिसाइल", "डीआरडीओ", "टेलीस्कोप",
    "वैज्ञानिक", "विज्ञान", "कृत्रिम बुद्धिमत्ता", "सैटेलाइट", "चंद्रयान", "गगनयान",
    "रक्षा", "नौसेना", "वायुसेना", "थलसेना", "परमाणु", "सौर ऊर्जा", "सेमीकंडक्टर",
    "isro", "nasa", "space", "satellite", "rocket", "missile", "drdo", "telescope",
    "science", "scientist", "quantum", "artificial intelligence", "spacecraft",
    "defence", "defense", "navy", "air force", "nuclear", "solar", "renewable",
    "vaccine", "semiconductor", "cyber", "orbit",
]

ECONOMY_KEYWORDS = [
    "आरबीआई", "रिजर्व बैंक", "बजट", "जीडीपी", "मुद्रास्फीति", "महंगाई", "अर्थव्यवस्था",
    "निर्यात", "आयात", "जीएसटी", "आयकर", "रेपो रेट", "व्यापार", "निवेश", "शेयर बाजार",
    "विश्व बैंक", "आईएमएफ", "यूपीआई", "रुपया", "सेबी", "बैंकिंग", "सेंसेक्स", "निफ्टी",
    "rbi", "reserve bank", "budget", "gdp", "inflation", "economy", "economic",
    "export", "import", "gst", "income tax", "repo rate", "trade", "investment",
    "world bank", "imf", "upi", "rupee", "fiscal", "sebi", "monetary", "banking",
]

WORLD_KEYWORDS = [
    "संयुक्त राष्ट्र", "यूनेस्को", "जी20", "ब्रिक्स", "नाटो", "शिखर सम्मेलन",
    "द्विपक्षीय", "संधि", "विदेश नीति", "अंतरराष्ट्रीय", "विदेश मंत्री", "अमेरिका",
    "चीन", "रूस", "यूरोप", "जापान", "इजरायल", "ईरान", "यूक्रेन", "क्वाड",
    "united nations", "unesco", "g20", "g7", "brics", "nato", "quad", "asean",
    "summit", "treaty", "bilateral", "diplomatic", "foreign", "global",
    "international", "geopolitics", "ukraine", "russia", "china", "europe",
]

SPORTS_KEYWORDS = [
    "पुरस्कार", "नोबेल", "भारत रत्न", "पद्मश्री", "पद्म भूषण", "ओलंपिक",
    "एशियाई खेल", "विश्व कप", "चैंपियन", "स्वर्ण पदक", "खेल रत्न", "अर्जुन पुरस्कार",
    "शतरंज", "एथलेटिक्स", "हॉकी", "बैडमिंटन", "क्रिकेट", "बीसीसीआई", "आईसीसी", "फीफा",
    "award", "nobel", "bharat ratna", "padma", "olympic", "asian games", "world cup",
    "championship", "gold medal", "chess", "athletics", "hockey", "badminton",
    "cricket", "fifa", "icc", "trophy", "tournament",
]

IMG_PATTERN = re.compile(r'<img[^>]+(?:src|data-src)=["\']([^"\']+)["\']', re.IGNORECASE)
OG_IMG_PATTERNS = [
    re.compile(r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\'][^>]+content=["\']([^"\']+)["\']', re.IGNORECASE),
    re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\']', re.IGNORECASE),
]
TAG_PATTERN = re.compile(r"<[^>]+>")
SCRIPT_STYLE_PATTERN = re.compile(r"<(script|style)[^>]*>[\s\S]*?</\1>", re.IGNORECASE)
URL_PATTERN = re.compile(r"https?://\S+")
SPACE_PATTERN = re.compile(r"\s+")
TOKEN_SPLIT = re.compile(r"[^\w\u0900-\u097F]+")


def load_previous_news(path: str = "news.json") -> dict:
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def google_news_url(query: str, is_hindi: bool, days: int = 3) -> str:
    encoded = urllib.parse.quote_plus(f"{query} when:{days}d")
    if is_hindi:
        return f"https://news.google.com/rss/search?q={encoded}&hl=hi&gl=IN&ceid=IN:hi"
    return f"https://news.google.com/rss/search?q={encoded}&hl=en-IN&gl=IN&ceid=IN:en"


def get_feeds(category: str, is_hindi: bool):
    if is_hindi:
        mapping = {
            "Alwar": [
                ("Alwar Live", google_news_url("अलवर समाचार OR अलवर जिला OR अलवर शहर", True, days=7)),
                ("Alwar Local", google_news_url("अलवर OR सरिस्का OR भिवाड़ी OR नीमराणा OR बहरोड़ OR तिजारा OR खैरथल", True, days=7)),
                ("Alwar Portals", google_news_url("अलवर site:patrika.com OR site:bhaskar.com OR site:amarujala.com OR site:livehindustan.com OR site:news18.com", True, days=7)),
                ("Amar Ujala RJ", "https://www.amarujala.com/rss/rajasthan.xml"),
                ("Zee Rajasthan", "https://zeenews.india.com/hindi/india/rajasthan.xml"),
            ],
            "Rajasthan": [
                ("Amar Ujala RJ", "https://www.amarujala.com/rss/rajasthan.xml"),
                ("Zee Rajasthan", "https://zeenews.india.com/hindi/india/rajasthan.xml"),
                ("Rajasthan Live", google_news_url("राजस्थान समाचार OR जयपुर OR अलवर OR राजस्थान सरकार", True, days=4)),
                ("Rajasthan Jobs & Schemes", google_news_url("राजस्थान योजना OR RPSC OR जयपुर हाईकोर्ट OR राजस्थान मौसम", True, days=5)),
            ],
            "National": [
                ("NDTV India", "https://feeds.feedburner.com/ndtvkhabar-india"),
                ("Navbharat", "https://navbharattimes.indiatimes.com/rssfeeds/1564454.cms"),
                ("Amar Ujala", "https://www.amarujala.com/rss/india-news.xml"),
                ("BBC Hindi", "https://feeds.bbci.co.uk/hindi/rss.xml"),
            ],
            "Geography": [
                ("Zee Science", "https://zeenews.india.com/hindi/science.xml"),
                ("BBC Hindi", "https://feeds.bbci.co.uk/hindi/rss.xml"),
                ("Amar Ujala", "https://www.amarujala.com/rss/india-news.xml"),
                ("Geo Fresh", google_news_url("भूगोल OR पर्यावरण OR जलवायु OR मानसून OR भूकंप OR सरिस्का भारत", True, days=4)),
            ],
            "Politics": [
                ("NDTV India", "https://feeds.feedburner.com/ndtvkhabar-india"),
                ("Zee India", "https://zeenews.india.com/hindi/india.xml"),
                ("Navbharat", "https://navbharattimes.indiatimes.com/rssfeeds/1564454.cms"),
                ("Polity Fresh", google_news_url("सुप्रीम कोर्ट OR संसद OR संविधान OR सरकारी योजना", True, days=4)),
            ],
            "Technology": [
                ("Zee Science", "https://zeenews.india.com/hindi/science.xml"),
                ("Amar Ujala Tech", "https://www.amarujala.com/rss/technology.xml"),
                ("Navbharat Tech", "https://navbharattimes.indiatimes.com/rssfeeds/18285060.cms"),
                ("Sci Fresh", google_news_url("इसरो OR नासा OR अंतरिक्ष OR डीआरडीओ OR विज्ञान", True, days=4)),
            ],
            "Economy": [
                ("NDTV Business", "https://feeds.feedburner.com/ndtvkhabar-business"),
                ("Navbharat Biz", "https://navbharattimes.indiatimes.com/rssfeeds/2279786.cms"),
                ("Amar Ujala Biz", "https://www.amarujala.com/rss/business.xml"),
                ("Zee Business", "https://zeenews.india.com/hindi/business.xml"),
            ],
            "Sports": [
                ("NDTV Sports", "https://feeds.feedburner.com/ndtvkhabar-sports"),
                ("Navbharat Sports", "https://navbharattimes.indiatimes.com/rssfeeds/2279790.cms"),
                ("Amar Ujala Sports", "https://www.amarujala.com/rss/sports.xml"),
                ("Zee Sports", "https://zeenews.india.com/hindi/sports.xml"),
            ],
            "World": [
                ("NDTV World", "https://feeds.feedburner.com/ndtvkhabar-world"),
                ("Navbharat World", "https://navbharattimes.indiatimes.com/rssfeeds/2279801.cms"),
                ("Amar Ujala World", "https://www.amarujala.com/rss/world.xml"),
                ("Zee World", "https://zeenews.india.com/hindi/world.xml"),
            ],
        }
        return mapping.get(
            category,
            [
                ("Alwar Live", google_news_url("अलवर समाचार OR अलवर जिला OR अलवर शहर", True, days=7)),
                ("Amar Ujala RJ", "https://www.amarujala.com/rss/rajasthan.xml"),
                ("NDTV India", "https://feeds.feedburner.com/ndtvkhabar-india"),
                ("NDTV World", "https://feeds.feedburner.com/ndtvkhabar-world"),
                ("NDTV Business", "https://feeds.feedburner.com/ndtvkhabar-business"),
                ("BBC Hindi", "https://feeds.bbci.co.uk/hindi/rss.xml"),
                ("Navbharat", "https://navbharattimes.indiatimes.com/rssfeeds/1564454.cms"),
            ],
        )
    else:
        mapping = {
            "Alwar": [
                ("Alwar News", google_news_url("Alwar OR \"Alwar Rajasthan\" OR \"Alwar district\"", False, days=7)),
                ("Alwar NCR & Sariska", google_news_url("Sariska OR Bhiwadi OR Neemrana OR Behror OR Tijara OR Khairthal Rajasthan", False, days=7)),
                ("The Hindu RJ", "https://www.thehindu.com/news/national/rajasthan/feeder/default.rss"),
            ],
            "Rajasthan": [
                ("The Hindu RJ", "https://www.thehindu.com/news/national/rajasthan/feeder/default.rss"),
                ("Rajasthan Live", google_news_url("Rajasthan news OR Jaipur OR Alwar OR \"Rajasthan government\"", False, days=4)),
            ],
            "National": [
                ("The Hindu", "https://www.thehindu.com/news/national/feeder/default.rss"),
                ("NDTV India", "https://feeds.feedburner.com/ndtvnews-india-news"),
            ],
            "Geography": [
                ("The Hindu Env", "https://www.thehindu.com/sci-tech/energy-and-environment/feeder/default.rss"),
                ("BBC Env & Sci", "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml"),
            ],
            "Politics": [
                ("The Hindu", "https://www.thehindu.com/news/national/feeder/default.rss"),
                ("NDTV India", "https://feeds.feedburner.com/ndtvnews-india-news"),
            ],
            "Technology": [
                ("The Hindu Sci", "https://www.thehindu.com/sci-tech/science/feeder/default.rss"),
                ("BBC Science", "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml"),
                ("The Hindu Tech", "https://www.thehindu.com/sci-tech/technology/feeder/default.rss"),
            ],
            "Economy": [
                ("The Hindu Econ", "https://www.thehindu.com/business/Economy/feeder/default.rss"),
                ("NDTV Profit", "https://feeds.feedburner.com/ndtvprofit-latest"),
            ],
            "Sports": [
                ("The Hindu Sport", "https://www.thehindu.com/sport/feeder/default.rss"),
                ("NDTV Sports", "https://feeds.feedburner.com/ndtvsports-latest"),
            ],
            "World": [
                ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml"),
                ("The Hindu World", "https://www.thehindu.com/news/international/feeder/default.rss"),
                ("NDTV World", "https://feeds.feedburner.com/ndtvnews-world-news"),
            ],
        }
        return mapping.get(
            category,
            [
                ("Alwar News", google_news_url("Alwar OR \"Alwar Rajasthan\" OR \"Alwar district\"", False, days=7)),
                ("The Hindu RJ", "https://www.thehindu.com/news/national/rajasthan/feeder/default.rss"),
                ("The Hindu", "https://www.thehindu.com/news/national/feeder/default.rss"),
                ("The Hindu Env", "https://www.thehindu.com/sci-tech/energy-and-environment/feeder/default.rss"),
                ("The Hindu Econ", "https://www.thehindu.com/business/Economy/feeder/default.rss"),
                ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml"),
            ],
        )


def clean_html(raw: str) -> str:
    if not raw:
        return ""
    text = SCRIPT_STYLE_PATTERN.sub(" ", raw)
    for _ in range(2):
        text = html.unescape(text)
        text = TAG_PATTERN.sub(" ", text)
    text = text.replace("\u00a0", " ")
    text = URL_PATTERN.sub(" ", text)
    text = SPACE_PATTERN.sub(" ", text).strip()

    for marker in ["यह भी पढ़ें", "ये भी पढ़ें", "Read Also", "Also Read", "Must Read", "Read more"]:
        idx = text.lower().find(marker.lower())
        if idx > 25:
            text = text[:idx].strip()

    if len(text) > 360:
        cut = text[:360]
        last_end = max(cut.rfind("।"), cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
        text = (cut[: last_end + 1] if last_end > 120 else cut.rsplit(" ", 1)[0] + "...").strip()
    return text


def normalize_image(url: str) -> str:
    if not url:
        return ""
    url = html.unescape(url.strip())
    if url.startswith("//"):
        url = "https:" + url
    if not url.startswith("http"):
        return ""
    low = url.lower()
    bad_markers = ("favicon", "1x1", "pixel", "spacer", "placeholder", "default_logo", "google.com/images")
    if any(b in low for b in bad_markers):
        return ""
    if "ichef.bbci.co.uk" in low and "/240/" in url:
        url = url.replace("/240/", "/800/")
    return url


def fetch_og_image(article_url: str) -> str:
    if not article_url or not article_url.startswith("http"):
        return ""
    if "news.google.com" in article_url.lower():
        return ""
    try:
        req = urllib.request.Request(
            article_url,
            headers={
                "User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/124.0 Mobile Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,*/*",
            },
        )
        ctx = ssl.create_default_context()
        with urllib.request.urlopen(req, timeout=5, context=ctx) as resp:
            ctype = (resp.headers.get("Content-Type") or "").lower()
            if "html" not in ctype and "xml" not in ctype:
                return ""
            chunk = resp.read(65536).decode("utf-8", errors="ignore")
        for pat in OG_IMG_PATTERNS:
            m = pat.search(chunk)
            if m:
                img = normalize_image(m.group(1))
                if img:
                    return img
    except Exception:
        pass
    return ""


def has_devanagari(text: str) -> bool:
    return sum(1 for ch in text if "\u0900" <= ch <= "\u097F") >= 3


def parse_pub_ms(date_str: str) -> int:
    now_ms = int(time.time() * 1000)
    if not date_str:
        return now_ms
    date_str = date_str.strip()
    try:
        dt = email.utils.parsedate_to_datetime(date_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return int(dt.timestamp() * 1000)
    except Exception:
        pass
    try:
        dt = datetime.datetime.fromisoformat(date_str.replace("Z", "+00:00"))
        return int(dt.timestamp() * 1000)
    except Exception:
        return now_ms


def local_tag(tag: str) -> str:
    return tag.split("}")[-1].lower() if tag else ""


def title_tokens(title: str) -> set:
    return {w for w in TOKEN_SPLIT.split(title.lower()) if len(w) >= 2}


def is_duplicate_title(tokens: set, seen_token_sets: list) -> bool:
    if not tokens:
        return False
    for prev in seen_token_sets:
        if not prev:
            continue
        inter = len(tokens & prev)
        if inter == 0:
            continue
        smaller = min(len(tokens), len(prev))
        union = len(tokens | prev)
        if (inter / union) >= 0.54 or (smaller >= 4 and (inter / smaller) >= 0.72):
            return True
    return False


def fetch_rss(url: str, source_name: str, category: str):
    items = []
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/124.0 Mobile Safari/537.36",
                "Accept": "application/rss+xml, application/xml, text/xml, */*",
            },
        )
        ctx = ssl.create_default_context()
        with urllib.request.urlopen(req, timeout=11, context=ctx) as resp:
            raw_xml = resp.read()
        root = ET.fromstring(raw_xml)
    except Exception:
        return items

    for elem in root.iter():
        if local_tag(elem.tag) not in ("item", "entry"):
            continue
        if len(items) >= 24:
            break

        title = ""
        desc = ""
        link = ""
        image_url = ""
        pub_date = ""
        item_source = source_name

        for child in elem:
            t = local_tag(child.tag)
            txt = (child.text or "").strip()

            if t == "title" and not title:
                title = txt
            elif t == "source" and txt:
                item_source = clean_html(txt) or item_source
            elif t in ("description", "summary", "encoded"):
                if not image_url and txt:
                    m = IMG_PATTERN.search(html.unescape(txt))
                    if m:
                        image_url = m.group(1)
                cleaned = clean_html(txt)
                if not desc or (len(cleaned) > len(desc) and len(desc) < 45):
                    desc = cleaned
            elif t == "link" and not link:
                href = child.attrib.get("href", "").strip()
                link = href if href else txt
            elif t in ("pubdate", "published", "updated", "date") and not pub_date:
                pub_date = txt
            elif t in ("storyimage", "fullimage", "thumbimage", "image_url") and not image_url:
                if txt.startswith("http"):
                    image_url = txt
            elif t in ("content", "thumbnail", "enclosure", "image") and not image_url:
                u = child.attrib.get("url", "").strip()
                tp = child.attrib.get("type", "").strip().lower()
                if u.startswith("http") and (
                    not tp
                    or tp.startswith("image")
                    or any(ext in u.lower() for ext in (".jpg", ".jpeg", ".png", ".webp", "ichef.bbci"))
                ):
                    image_url = u

        clean_title = clean_html(title)
        if not clean_title:
            continue

        dash_idx = clean_title.rfind(" - ")
        if dash_idx > 18:
            pub = clean_title[dash_idx + 3 :].strip()
            if 2 <= len(pub) <= 34:
                item_source = pub
                clean_title = clean_title[:dash_idx].strip()

        if desc.lower() == clean_title.lower() or (
            len(desc) <= len(clean_title) + 18 and desc.lower().startswith(clean_title[:24].lower())
        ):
            desc = ""

        pub_ms = parse_pub_ms(pub_date)
        uid = hashlib.md5((link or clean_title).encode("utf-8")).hexdigest()[:12]
        items.append(
            {
                "id": uid,
                "title": clean_title,
                "description": desc,
                "link": link,
                "imageUrl": normalize_image(image_url),
                "pubTimeMs": pub_ms,
                "source": item_source,
                "category": category,
                "examTag": "",
                "isLive": False,
            }
        )
    return items


def count_hits(title: str, desc: str, keywords) -> int:
    hits = 0
    for kw in keywords:
        if kw in title:
            hits += 3
        elif kw in desc:
            hits += 1
    return hits


def detect_exam_tag(item: dict, category: str, is_hindi: bool) -> str:
    t = item["title"].lower()
    d = item["description"].lower()

    if count_hits(t, d, ALWAR_KEYWORDS) >= 1:
        return "अलवर विशेष" if is_hindi else "Alwar Local"
    if category == "Rajasthan" or count_hits(t, d, RAJASTHAN_KEYWORDS) >= 2:
        return "राजस्थान" if is_hindi else "Rajasthan"

    scores = [
        ("GEO", count_hits(t, d, GEO_KEYWORDS)),
        ("SCI", count_hits(t, d, SCITECH_KEYWORDS)),
        ("ECON", count_hits(t, d, ECONOMY_KEYWORDS)),
        ("POL", count_hits(t, d, POLITY_KEYWORDS)),
        ("WORLD", count_hits(t, d, WORLD_KEYWORDS)),
        ("SPORT", count_hits(t, d, SPORTS_KEYWORDS)),
    ]
    top_key, top_val = max(scores, key=lambda x: x[1])
    if top_val >= 2:
        labels = {
            "GEO": ("Geography & Env", "भूगोल व पर्यावरण"),
            "SCI": ("Sci & Space", "विज्ञान व अंतरिक्ष"),
            "ECON": ("Economy", "अर्थव्यवस्था"),
            "POL": ("Polity & Schemes", "राजव्यवस्था"),
            "WORLD": ("International", "अंतरराष्ट्रीय"),
            "SPORT": ("Sports & Awards", "खेल व पुरस्कार"),
        }
        return labels[top_key][1] if is_hindi else labels[top_key][0]

    fallback = {
        "Alwar": ("Alwar Local", "अलवर विशेष"),
        "Rajasthan": ("Rajasthan", "राजस्थान"),
        "Geography": ("Geography & Env", "भूगोल व पर्यावरण"),
        "Economy": ("Economy", "अर्थव्यवस्था"),
        "Sports": ("Sports & Awards", "खेल व पुरस्कार"),
        "World": ("International", "अंतरराष्ट्रीय"),
        "Technology": ("Sci & Tech", "विज्ञान व तकनीक"),
        "Politics": ("Polity", "राजव्यवस्था"),
        "National": ("National", "राष्ट्रीय"),
    }
    en, hi = fallback.get(category, ("Current Affairs", "करेंट अफेयर्स"))
    return hi if is_hindi else en


def compute_score(item: dict, category: str, now_ms: int) -> int:
    t = item["title"].lower()
    d = item["description"].lower()
    score = 34 if item["imageUrl"].startswith("http") else 0
    if len(item["description"]) >= 65:
        score += 10

    age_hrs = max(0, (now_ms - item["pubTimeMs"]) // 3600000)
    if age_hrs <= 6:
        score += 30
    elif age_hrs <= 18:
        score += 24
    elif age_hrs <= 36:
        score += 16
    elif age_hrs <= 72:
        score += 9
    elif age_hrs <= 120:
        score += 4

    alwar_hits = count_hits(t, d, ALWAR_KEYWORDS)
    raj_hits = count_hits(t, d, RAJASTHAN_KEYWORDS)

    if category == "Alwar":
        score += alwar_hits * 18
        score += raj_hits * 3
    elif category == "Rajasthan":
        score += alwar_hits * 10
        score += raj_hits * 10
    elif category == "All":
        score += alwar_hits * 8
        score += raj_hits * 4

    score += count_hits(t, d, GEO_KEYWORDS) * (5 if category == "Geography" else 2)
    score += count_hits(t, d, POLITY_KEYWORDS) * (5 if category in ("Politics", "National") else 2)
    score += count_hits(t, d, SCITECH_KEYWORDS) * (5 if category == "Technology" else 2)
    score += count_hits(t, d, ECONOMY_KEYWORDS) * (5 if category == "Economy" else 2)
    score += count_hits(t, d, WORLD_KEYWORDS) * (5 if category == "World" else 2)
    score += count_hits(t, d, SPORTS_KEYWORDS) * (5 if category == "Sports" else 2)
    return score


def build_category(category: str, is_hindi: bool, feed_cache: dict, prev_items=None):
    now_ms = int(time.time() * 1000)
    prev_items = prev_items or []

    # Alwar keeps older stories up to 15 days and strictly sorts newest-to-oldest
    if category == "Alwar":
        max_age_ms = 15 * 24 * 60 * 60 * 1000
        prev_img_by_link = {
            p.get("link", ""): p.get("imageUrl", "")
            for p in prev_items
            if p.get("link") and p.get("imageUrl")
        }

        pool = []
        for source_name, url in get_feeds(category, is_hindi):
            for raw_item in feed_cache.get((url, source_name), []):
                item = dict(raw_item)
                if not item.get("imageUrl") and item.get("link") in prev_img_by_link:
                    item["imageUrl"] = prev_img_by_link[item["link"]]
                pool.append(item)

        for old_item in prev_items:
            if isinstance(old_item, dict) and old_item.get("title"):
                pool.append(dict(old_item))

        valid = []
        for item in pool:
            title = (item.get("title") or "").strip()
            desc = (item.get("description") or "").strip()
            if not title:
                continue
            combo = f"{title} {desc}".lower()
            if any(b in combo for b in BLOCKED_KEYWORDS):
                continue
            if is_hindi and not has_devanagari(title):
                continue
            pub_ms = int(item.get("pubTimeMs") or 0)
            if pub_ms > 0 and (now_ms - pub_ms) > max_age_ms:
                continue
            if count_hits(title.lower(), desc.lower(), ALWAR_KEYWORDS) == 0:
                continue

            item["title"] = title
            item["description"] = desc
            item["pubTimeMs"] = pub_ms if pub_ms > 0 else now_ms
            item["imageUrl"] = normalize_image(item.get("imageUrl", ""))
            item["category"] = "Alwar"
            item["examTag"] = detect_exam_tag(item, "Alwar", is_hindi)
            item["isLive"] = False
            valid.append(item)

        # Prefer image-backed & richer copy when deduplicating identical stories
        valid.sort(
            key=lambda it: (
                1 if it["imageUrl"].startswith("http") else 0,
                len(it["description"]),
                it["pubTimeMs"],
            ),
            reverse=True,
        )

        unique = []
        seen_ids = set()
        seen_exact = set()
        seen_tokens = []
        for item in valid:
            uid = item.get("id") or hashlib.md5((item.get("link") or item["title"]).encode("utf-8")).hexdigest()[:12]
            item["id"] = uid
            short_key = item["title"].lower()[:46]
            if uid in seen_ids or short_key in seen_exact:
                continue
            toks = title_tokens(item["title"])
            if is_duplicate_title(toks, seen_tokens):
                continue
            seen_ids.add(uid)
            seen_exact.add(short_key)
            seen_tokens.append(toks)
            unique.append(item)

        # Final order: STRICTLY newest on top, oldest at bottom
        unique.sort(key=lambda it: it["pubTimeMs"], reverse=True)
        result = unique[:60]
        for idx in range(min(2, len(result))):
            result[idx]["isLive"] = True
        return result

    # Standard categories
    max_age_ms = (7 if category == "Rajasthan" else 5) * 24 * 60 * 60 * 1000
    candidates = []

    for source_name, url in get_feeds(category, is_hindi):
        for raw_item in feed_cache.get((url, source_name), []):
            combo = f"{raw_item['title']} {raw_item['description']}".lower()
            if any(b in combo for b in BLOCKED_KEYWORDS):
                continue
            if is_hindi and not has_devanagari(raw_item["title"]):
                continue
            if raw_item["pubTimeMs"] > 0 and (now_ms - raw_item["pubTimeMs"]) > max_age_ms:
                continue

            item = dict(raw_item)
            item["category"] = category
            item["examTag"] = detect_exam_tag(item, category, is_hindi)
            item["isLive"] = False
            candidates.append((compute_score(item, category, now_ms), item))

    candidates.sort(key=lambda x: (x[0], x[1]["pubTimeMs"]), reverse=True)

    result = []
    seen_exact = set()
    seen_tokens = []
    for _, item in candidates:
        short_key = item["title"].lower()[:46]
        if short_key in seen_exact:
            continue
        toks = title_tokens(item["title"])
        if is_duplicate_title(toks, seen_tokens):
            continue
        seen_exact.add(short_key)
        seen_tokens.append(toks)
        result.append(item)
        if len(result) >= 28:
            break

    for idx in range(min(2, len(result))):
        result[idx]["isLive"] = True
    return result


def build_balanced_all(lang_map: dict, is_hindi: bool):
    picks = []
    seen_ids = set()
    seen_tokens = []

    quotas = [
        ("Alwar", 7),
        ("Rajasthan", 5),
        ("National", 6),
        ("Politics", 3),
        ("Economy", 3),
        ("Technology", 3),
        ("Geography", 2),
        ("Sports", 3),
        ("World", 4),
    ]

    for cat, limit in quotas:
        added = 0
        for art in lang_map.get(cat, []):
            if art["id"] in seen_ids:
                continue
            toks = title_tokens(art["title"])
            if is_duplicate_title(toks, seen_tokens):
                continue
            seen_ids.add(art["id"])
            seen_tokens.append(toks)
            copy_art = dict(art)
            copy_art["category"] = cat
            copy_art["isLive"] = False
            picks.append(copy_art)
            added += 1
            if added >= limit:
                break

    picks.sort(key=lambda a: (1 if a["category"] == "Alwar" else 0, a["pubTimeMs"]), reverse=True)
    final_all = picks[:32]
    for idx in range(min(2, len(final_all))):
        final_all[idx]["isLive"] = True
    return final_all


def enrich_missing_images(payload: dict):
    targets = []
    seen_links = set()
    for lang in ("hi", "en"):
        for cat in ("Alwar", "Rajasthan", "National", "Politics", "Economy", "Technology", "World", "Sports"):
            limit = 15 if cat == "Alwar" else 8
            for item in payload[lang].get(cat, [])[:limit]:
                link = item.get("link", "")
                if not item.get("imageUrl") and link.startswith("http") and "news.google.com" not in link.lower():
                    if link not in seen_links:
                        seen_links.add(link)
                        targets.append(link)
                if len(targets) >= 28:
                    break

    if not targets:
        return

    found = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        fmap = {pool.submit(fetch_og_image, u): u for u in targets}
        for fut in concurrent.futures.as_completed(fmap):
            u = fmap[fut]
            try:
                img = fut.result()
                if img:
                    found[u] = img
            except Exception:
                pass

    if not found:
        return

    for lang in ("hi", "en"):
        for items in payload[lang].values():
            for item in items:
                if not item.get("imageUrl") and item.get("link") in found:
                    item["imageUrl"] = found[item["link"]]


def main():
    prev_data = load_previous_news("news.json")

    unique_tasks = {}
    for is_hindi in (False, True):
        for cat in CATEGORIES:
            if cat == "All":
                continue
            for source_name, url in get_feeds(cat, is_hindi):
                unique_tasks[(url, source_name)] = cat

    feed_cache = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=14) as pool:
        future_map = {
            pool.submit(fetch_rss, url, src, cat): (url, src)
            for (url, src), cat in unique_tasks.items()
        }
        for fut in concurrent.futures.as_completed(future_map):
            key = future_map[fut]
            try:
                feed_cache[key] = fut.result()
            except Exception:
                feed_cache[key] = []

    prev_en = prev_data.get("en", {}) if isinstance(prev_data.get("en"), dict) else {}
    prev_hi = prev_data.get("hi", {}) if isinstance(prev_data.get("hi"), dict) else {}

    en_map = {
        cat: build_category(cat, False, feed_cache, prev_en.get(cat, []))
        for cat in CATEGORIES if cat != "All"
    }
    hi_map = {
        cat: build_category(cat, True, feed_cache, prev_hi.get(cat, []))
        for cat in CATEGORIES if cat != "All"
    }

    en_map["All"] = build_balanced_all(en_map, False)
    hi_map["All"] = build_balanced_all(hi_map, True)

    now_utc = datetime.datetime.now(datetime.timezone.utc)
    payload = {
        "updatedAt": now_utc.strftime("%Y-%m-%d %H:%M UTC"),
        "updatedMs": int(now_utc.timestamp() * 1000),
        "en": {cat: en_map[cat] for cat in CATEGORIES},
        "hi": {cat: hi_map[cat] for cat in CATEGORIES},
    }

    enrich_missing_images(payload)

    with open("news.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(
        f"news.json updated: HI Alwar={len(payload['hi']['Alwar'])}, "
        f"HI Raj={len(payload['hi']['Rajasthan'])}, EN Alwar={len(payload['en']['Alwar'])}"
    )


if __name__ == "__main__":
    main()

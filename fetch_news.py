import base64
import concurrent.futures
import email.utils
import gzip
import hashlib
import html
import json
import os
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

OUTPUT_FILE = "news.json"
USER_AGENT = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36"
)

SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE

# ---------------------------------------------------------------------------
# RSS FEEDS CONFIGURATION (Hindi + English, Alwar & Rajasthan Priority)
# ---------------------------------------------------------------------------
FEEDS = {
    "hi": {
        "Alwar": [
            "https://news.google.com/rss/search?q=%E0%A4%85%E0%A4%B2%E0%A4%B5%E0%A4%B0+when:7d&hl=hi&gl=IN&ceid=IN:hi",
            "https://news.google.com/rss/search?q=%E0%A4%85%E0%A4%B2%E0%A4%B5%E0%A4%B0+%E0%A4%A6%E0%A5%88%E0%A4%A8%E0%A4%BF%E0%A4%95+%E0%A4%AD%E0%A4%BE%E0%A4%B8%E0%A5%8D%E0%A4%95%E0%A4%B0+when:7d&hl=hi&gl=IN&ceid=IN:hi",
            "https://news.google.com/rss/search?q=%E0%A4%AD%E0%A4%BF%E0%A4%B5%E0%A4%BE%E0%A4%A1%E0%A4%BC%E0%A5%80+OR+%E0%A4%AC%E0%A4%B9%E0%A4%B0%E0%A5%8B%E0%A4%A1%E0%A4%BC+OR+%E0%A4%A8%E0%A5%80%E0%A4%AE%E0%A4%B0%E0%A4%BE%E0%A4%A3%E0%A4%BE+OR+%E0%A4%B8%E0%A4%B0%E0%A4%BF%E0%A4%B8%E0%A5%8D%E0%A4%95%E0%A4%BE+when:7d&hl=hi&gl=IN&ceid=IN:hi",
            "https://news.google.com/rss/search?q=%E0%A4%96%E0%A5%88%E0%A4%B0%E0%A4%A5%E0%A4%B2+%E0%A4%A4%E0%A4%BF%E0%A4%9C%E0%A4%BE%E0%A4%B0%E0%A4%BE+OR+%E0%A4%B0%E0%A4%BE%E0%A4%AE%E0%A4%97%E0%A4%A2%E0%A4%BC+%E0%A4%85%E0%A4%B2%E0%A4%B5%E0%A4%B0+when:7d&hl=hi&gl=IN&ceid=IN:hi",
        ],
        "Rajasthan": [
            "https://hindi.news18.com/commonfeeds/v1/hin/rss/rajasthan.xml",
            "https://www.amarujala.com/rss/rajasthan.xml",
            "https://news.google.com/rss/search?q=%E0%A4%B0%E0%A4%BE%E0%A4%9C%E0%A4%B8%E0%A5%8D%E0%A4%A5%E0%A4%BE%E0%A4%A8+%E0%A4%A8%E0%A5%8D%E0%A4%AF%E0%A5%82%E0%A4%9C+when:3d&hl=hi&gl=IN&ceid=IN:hi",
        ],
        "National": [
            "https://feeds.feedburner.com/ndtvkhabar-latest",
            "https://hindi.news18.com/commonfeeds/v1/hin/rss/nation.xml",
            "https://www.amarujala.com/rss/india-news.xml",
            "https://feeds.bbci.co.uk/hindi/rss.xml",
        ],
        "World": [
            "https://www.amarujala.com/rss/world.xml",
            "https://hindi.news18.com/commonfeeds/v1/hin/rss/world.xml",
        ],
        "Economy": [
            "https://www.amarujala.com/rss/business.xml",
            "https://hindi.news18.com/commonfeeds/v1/hin/rss/business.xml",
        ],
        "Sports": [
            "https://www.amarujala.com/rss/sports.xml",
            "https://hindi.news18.com/commonfeeds/v1/hin/rss/sports.xml",
        ],
        "Technology": [
            "https://www.amarujala.com/rss/technology.xml",
            "https://hindi.news18.com/commonfeeds/v1/hin/rss/tech.xml",
        ],
        "Entertainment": [
            "https://www.amarujala.com/rss/entertainment.xml",
        ],
    },
    "en": {
        "Alwar": [
            "https://news.google.com/rss/search?q=Alwar+Rajasthan+when:7d&hl=en-IN&gl=IN&ceid=IN:en",
            "https://news.google.com/rss/search?q=Bhiwadi+OR+Neemrana+OR+Sariska+OR+Behror+OR+Khairthal+when:7d&hl=en-IN&gl=IN&ceid=IN:en",
        ],
        "Rajasthan": [
            "https://news.google.com/rss/search?q=Rajasthan+news+when:3d&hl=en-IN&gl=IN&ceid=IN:en",
            "https://timesofindia.indiatimes.com/rssfeeds/3012544.cms",
        ],
        "National": [
            "https://feeds.feedburner.com/ndtvnews-india-news",
            "https://www.thehindu.com/news/national/feeder/default.rss",
            "https://indianexpress.com/section/india/feed/",
        ],
        "World": [
            "https://feeds.bbci.co.uk/news/world/rss.xml",
            "https://www.thehindu.com/news/international/feeder/default.rss",
        ],
        "Economy": [
            "https://www.livemint.com/rss/economy",
            "https://feeds.feedburner.com/ndtvprofit-latest",
        ],
        "Technology": [
            "https://feeds.feedburner.com/gadgets360-latest",
            "https://www.thehindu.com/sci-tech/technology/feeder/default.rss",
        ],
        "Sports": [
            "https://feeds.feedburner.com/ndtvsports-latest",
            "https://www.thehindu.com/sport/feeder/default.rss",
        ],
        "Science": [
            "https://www.thehindu.com/sci-tech/science/feeder/default.rss",
        ],
    },
}

ALWAR_KEYWORDS = [
    "अलवर", "भिवाड़ी", "नीमराणा", "बहरोड़", "तिजारा", "सरिस्का", "रामगढ़",
    "खैरथल", "राजगढ़", "थानागाजी", "मुंडावर", "बानसूर", "कठूमर", "लक्ष्मणगढ़",
    "किशनगढ़ बास", "कोटकासिम", "टपूकड़ा", "मालाखेड़ा", "सिलीसेढ़", "गोविंदगढ़",
    "alwar", "bhiwadi", "neemrana", "behror", "tijara", "sariska", "ramgarh",
    "khairthal", "rajgarh", "thanagazi", "mundawar", "bansur", "kathumar",
    "laxmangarh", "kishangarh bas", "kotkasim", "tapukara", "malakhera", "siliserh",
]

# Phrases that indicate paywall/lock banners, app promos, or unrelated widgets
JUNK_PHRASES = [
    "पढ़ें पूरी खबर दैनिक भास्कर ऐप पर",
    "दैनिक भास्कर ऐप पर पढ़ें",
    "दैनिक भास्कर ऐप डाउनलोड",
    "भास्कर ऐप डाउनलोड",
    "पूरी खबर पढ़ने के लिए",
    "खबरें और भी हैं",
    "ये भी पढ़ें",
    "यह भी पढ़ें",
    "ये भी पढ़ें",
    "यह भी पढ़ें",
    "और पढ़ें",
    "ताजा खबरों के लिए",
    "व्हाट्सएप चैनल",
    "टेलीग्राम चैनल",
    "गूगल न्यूज़ पर",
    "ऐप डाउनलोड करें",
    "सब्सक्राइब करें",
    "डिस्क्लेमर",
    "अस्वीकरण",
    "कॉपीराइट",
    "फॉलो करें",
    "इमेज कैप्शन",
    "इमेज स्रोत",
    "also read",
    "read also",
    "must read",
    "click here",
    "download the app",
    "download app",
    "subscribe to",
    "all rights reserved",
    "copyright ©",
    "follow us on",
    "join our whatsapp",
    "join whatsapp",
    "google news",
    "privacy policy",
    "terms of use",
    "cookie policy",
    "advertisement",
    "disclaimer:",
    "image source,",
    "image caption,",
    "skip to content",
]

BAD_IMAGE_TOKENS = [
    "favicon", "logo", "sprite", "icon", "avatar", "author", "profile",
    "1x1", "pixel", "blank", "placeholder", "spacer", "loader", "spinner",
    "badge", "emoji", "whatsapp", "facebook", "twitter", "instagram", "youtube",
    "telegram", "share", "play-store", "app-store", "google-news", "doubleclick",
    "googlesyndication", "ads/", "/ads", "adservice", "tracking", "scorecard",
    "grey-placeholder", "default-img", "no-image", "newsletter", "subscribe",
    "lh3.googleusercontent.com/J6_coFbogxhRI9iM864NL_liGXvsQp2AupsKei7z0cNNfDvGUmWUy20nuUhkREQyrpY4bEeIBuc",
    "gstatic.com",
]

UNRELATED_JSON_KEYS = {
    "related", "relatedstories", "relatednews", "morenews", "recommendations",
    "recommended", "trending", "popular", "latestnews", "sidebar", "footer",
    "header", "navigation", "menu", "nextstory", "prevstory", "alsosee",
    "morefrom", "topstories", "breakingnews", "playlist", "upnext",
}

TITLE_STOP_WORDS = {
    "the", "and", "for", "with", "from", "that", "this", "into", "over", "after",
    "news", "breaking", "live", "update", "updates", "india", "hindi", "alwar", "rajasthan",
    "और", "के", "की", "का", "में", "से", "को", "पर", "ने", "है", "हैं", "था", "थी", "थे",
    "लिए", "किया", "कहा", "हुआ", "हुई", "रहा", "रही", "नहीं", "अब", "तक", "बाद", "साथ",
    "एक", "दो", "तीन", "इस", "उस", "भी", "ही", "तो", "या", "कि", "गया", "गई", "गए", "अलवर", "न्यूज़",
}

# Precompiled regexes
LD_JSON_RE = re.compile(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>([\s\S]*?)</script>', re.I)
NEXT_DATA_RE = re.compile(r'<script[^>]*id=["\']__NEXT_DATA__["\'][^>]*>([\s\S]*?)</script>', re.I)
ARTICLE_TAG_RE = re.compile(r'<article\b[^>]*>([\s\S]*?)</article>', re.I)
MAIN_TAG_RE = re.compile(r'<main\b[^>]*>([\s\S]*?)</main>', re.I)
NOISE_BLOCK_RE = re.compile(
    r'<(script|style|noscript|header|footer|nav|aside|form|svg|iframe|button|figcaption)\b[^>]*>[\s\S]*?</\1>',
    re.I,
)
P_TAG_RE = re.compile(r'<p\b[^>]*>([\s\S]*?)</p>', re.I)
IMG_TAG_RE = re.compile(r'<img\b[^>]*>', re.I)
IMG_ATTR_RES = [
    re.compile(r'\bdata-src=["\']([^"\']+)["\']', re.I),
    re.compile(r'\bdata-original=["\']([^"\']+)["\']', re.I),
    re.compile(r'\bdata-lazy-src=["\']([^"\']+)["\']', re.I),
    re.compile(r'\bdata-img-src=["\']([^"\']+)["\']', re.I),
    re.compile(r'\bsrc=["\']([^"\']+)["\']', re.I),
]
WIDTH_RE = re.compile(r'\bwidth=["\']?(\d+)', re.I)
HEIGHT_RE = re.compile(r'\bheight=["\']?(\d+)', re.I)
OG_IMG_RES = [
    re.compile(r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\'][^>]+content=["\']([^"\']+)["\']', re.I),
    re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\']', re.I),
]
OG_VIDEO_RES = [
    re.compile(r'<meta[^>]+(?:property|name)=["\'](?:og:video:secure_url|og:video:url|og:video)["\'][^>]+content=["\']([^"\']+)["\']', re.I),
    re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\'](?:og:video:secure_url|og:video:url|og:video)["\']', re.I),
]
VIDEO_SRC_RE = re.compile(r'(?:src|data-src|contentUrl)["\']?\s*[:=]\s*["\'](https?://[^"\'\s<>]+?(?:\.mp4|\.m3u8)(?:\?[^"\'\s<>]*)?)["\']', re.I)
TAG_STRIP_RE = re.compile(r'<[^>]+>')
URL_RE = re.compile(r'https?://\S+')
DEVANAGARI_RE = re.compile(r'[\u0900-\u097F]')


# ---------------------------------------------------------------------------
# HTTP HELPERS
# ---------------------------------------------------------------------------
def http_get(url, timeout=10, headers=None, max_bytes=450_000):
    hdrs = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "hi-IN,hi;q=0.9,en-IN;q=0.8,en;q=0.7",
        "Accept-Encoding": "gzip",
    }
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
        final_url = resp.geturl()
        raw = resp.read(max_bytes)
        enc = (resp.headers.get("Content-Encoding") or "").lower()
        if "gzip" in enc:
            try:
                raw = gzip.decompress(raw)
            except Exception:
                pass
        return final_url, raw.decode("utf-8", errors="ignore")


def http_post(url, data_bytes, timeout=10, headers=None):
    hdrs = {
        "User-Agent": USER_AGENT,
        "Accept-Encoding": "gzip",
    }
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data_bytes, headers=hdrs, method="POST")
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
        raw = resp.read(300_000)
        enc = (resp.headers.get("Content-Encoding") or "").lower()
        if "gzip" in enc:
            try:
                raw = gzip.decompress(raw)
            except Exception:
                pass
        return raw.decode("utf-8", errors="ignore")


# ---------------------------------------------------------------------------
# GOOGLE NEWS URL RESOLVER (Base64 + Modern batchexecute)
# ---------------------------------------------------------------------------
def resolve_google_news_url(url):
    if not url or "news.google.com" not in url:
        return url

    # Extract article token from /rss/articles/<token> or /articles/<token>
    m = re.search(r'/(?:rss/)?articles/([^/?]+)', url)
    if not m:
        return url
    token = m.group(1)

    # Method 1: Fast legacy base64 protobuf decode
    try:
        padded = token + "=" * (-len(token) % 4)
        decoded = base64.urlsafe_b64decode(padded)
        text = decoded.decode("latin-1", errors="ignore")
        url_match = re.search(r'https?://[^\x00-\x20\x7f-\xff"\'<>]+', text)
        if url_match:
            cand = url_match.group(0)
            if "news.google.com" not in cand and "AU_yqL" not in cand:
                return cand
    except Exception:
        pass

    # Method 2: Modern Google News batchexecute decode
    try:
        page_url = f"https://news.google.com/articles/{token}?hl=hi&gl=IN&ceid=IN:hi"
        final_u, page_html = http_get(page_url, timeout=8, max_bytes=250_000)
        if final_u and "news.google.com" not in final_u and "consent.google." not in final_u:
            return final_u

        sg_m = re.search(r'data-n-a-sg="([^"]+)"', page_html)
        ts_m = re.search(r'data-n-a-ts="([^"]+)"', page_html)
        if sg_m and ts_m:
            sg = sg_m.group(1)
            ts = int(ts_m.group(1))
            inner_payload = [
                "garturlreq",
                [
                    ["X", "X", ["X", "X"], None, None, 1, 1, "IN:hi", None, 1, None, None, None, None, None, 0, 1],
                    "X", "X", 1, [1, 1, 1], 1, 1, None, 0, 0, None, 0,
                ],
                token,
                ts,
                sg,
            ]
            f_req = json.dumps([[["Fbv4je", json.dumps(inner_payload), None, "generic"]]])
            body = urllib.parse.urlencode({"f.req": f_req}).encode("utf-8")
            resp_txt = http_post(
                "https://news.google.com/_/DotsSplashUi/data/batchexecute",
                body,
                timeout=8,
                headers={
                    "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
                    "Referer": "https://news.google.com/",
                },
            )
            for line in resp_txt.splitlines():
                line = line.strip()
                if not line.startswith("["):
                    continue
                try:
                    outer = json.loads(line)
                    for entry in outer:
                        if isinstance(entry, list) and len(entry) >= 3 and entry[0] == "wrb.fr" and entry[2]:
                            inner_res = json.loads(entry[2])
                            if isinstance(inner_res, list) and len(inner_res) >= 2 and isinstance(inner_res[1], str):
                                resolved = inner_res[1].strip()
                                if resolved.startswith("http") and "news.google.com" not in resolved:
                                    return resolved
                except Exception:
                    continue
    except Exception:
        pass

    return url


# ---------------------------------------------------------------------------
# TEXT, IMAGE & VIDEO CLEANING / EXTRACTION
# ---------------------------------------------------------------------------
def clean_text(raw):
    if not raw:
        return ""
    s = html.unescape(str(raw))
    s = TAG_STRIP_RE.sub(" ", s)
    s = html.unescape(s)
    s = s.replace("\u00A0", " ")
    s = URL_RE.sub(" ", s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s


def is_junk_text(line, title=""):
    low = line.lower().strip()
    if not low or len(low) < 18:
        return True
    for phrase in JUNK_PHRASES:
        if phrase in low:
            return True
    t_low = title.lower().strip()
    if len(t_low) >= 18 and (low == t_low or low.startswith(t_low[:36])):
        return True
    return False


def is_relevant_text(candidate, title, summary=""):
    if not candidate or len(candidate) < 80:
        return False

    # Hindi headline must contain Hindi text (prevents English wrong-article leakage)
    if DEVANAGARI_RE.search(title):
        dev = len(DEVANAGARI_RE.findall(candidate))
        lat = len(re.findall(r'[A-Za-z]', candidate))
        total = dev + lat
        if total > 30 and (dev * 100 // total) < 28:
            return False

    ref_tokens = [
        w for w in re.split(r'[^\w\u0900-\u097F]+', f"{title} {summary}".lower())
        if len(w) >= 3 and w not in TITLE_STOP_WORDS
    ]
    ref_tokens = list(dict.fromkeys(ref_tokens))[:14]
    if len(ref_tokens) >= 3:
        cand_low = candidate.lower()
        hits = sum(1 for tok in ref_tokens if tok in cand_low)
        req = 2 if len(ref_tokens) >= 6 else 1
        if hits < req:
            return False
    return True


def format_paragraphs(raw_text, title=""):
    if not raw_text:
        return ""
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n").strip()
    blocks = [
        re.sub(r'\s+', ' ', b).strip()
        for b in re.split(r'\n{2,}', text)
    ]
    blocks = [b for b in blocks if len(b) >= 24 and not is_junk_text(b, title)]
    if len(blocks) >= 2:
        return "\n\n".join(blocks[:14])

    single = re.sub(r'\s+', ' ', text).strip()
    sentences = [
        s.strip() for s in re.split(r'(?<=[।.!?])\s+', single)
        if len(s.strip()) >= 12 and not is_junk_text(s, title)
    ]
    if len(sentences) <= 3:
        return " ".join(sentences) if sentences else ""

    out = []
    cur = []
    cur_len = 0
    total_len = 0
    for sent in sentences:
        cur.append(sent)
        cur_len += len(sent)
        total_len += len(sent)
        if len(cur) >= 3 or cur_len >= 280:
            out.append(" ".join(cur).strip())
            cur = []
            cur_len = 0
        if total_len >= 4000 or len(out) >= 13:
            break
    if cur and len(out) < 14:
        out.append(" ".join(cur).strip())
    return "\n\n".join(out)


def is_valid_image_url(u):
    if not u:
        return False
    u = u.strip()
    if not u.startswith(("http://", "https://")):
        return False
    low = u.lower()
    if low.endswith((".svg", ".gif")) or ".svg?" in low or ".gif?" in low:
        return False
    for tok in BAD_IMAGE_TOKENS:
        if tok in low:
            return False
    return True


def is_valid_video_url(u):
    if not u:
        return False
    u = u.strip()
    if not u.startswith(("http://", "https://")):
        return False
    low = u.lower()
    if not (".mp4" in low or ".m3u8" in low):
        return False
    for bad in ("doubleclick", "googlesyndication", "/ads", "adservice", "promo", "teaser-logo"):
        if bad in low:
            return False
    return True


def normalize_url(raw_u, base_url):
    if not raw_u:
        return ""
    u = html.unescape(raw_u.strip())
    if u.startswith("data:"):
        return ""
    if u.startswith("//"):
        u = "https:" + u
    elif not u.startswith(("http://", "https://")):
        try:
            u = urllib.parse.urljoin(base_url, u)
        except Exception:
            return ""
    return u


def extract_from_next_data(page_html, base_url, title):
    """
    Extracts clean free text, photos, and main video from Next.js sites
    like Dainik Bhaskar (bhaskar.com), strictly ignoring related-news blocks.
    """
    m = NEXT_DATA_RE.search(page_html)
    if not m:
        return "", [], ""

    try:
        data = json.loads(m.group(1))
    except Exception:
        return "", [], ""

    paragraphs = []
    images = []
    videos = []
    seen_p = set()
    seen_img = set()

    def walk(node, depth=0):
        if depth > 14 or len(paragraphs) >= 16:
            return
        if isinstance(node, dict):
            # Look for explicit story body / paragraph / media fields
            for k, v in node.items():
                kl = k.lower()
                if kl in UNRELATED_JSON_KEYS:
                    continue

                if isinstance(v, str):
                    if kl in ("body", "articlebody", "storybody", "content", "text", "para", "paragraph", "description", "shortdesc"):
                        txt = clean_text(v)
                        if len(txt) >= 35 and not is_junk_text(txt, title):
                            key = txt.lower()[:55]
                            if key not in seen_p:
                                seen_p.add(key)
                                paragraphs.append(txt)
                    elif kl in ("videourl", "video_url", "hlsurl", "mp4url", "streamurl", "mediaurl", "contenturl"):
                        vu = normalize_url(v, base_url)
                        if is_valid_video_url(vu) and vu not in videos:
                            videos.append(vu)
                    elif kl in ("image", "imageurl", "img", "imgurl", "media", "url", "src", "poster", "thumbnail"):
                        iu = normalize_url(v, base_url)
                        if is_valid_video_url(iu) and iu not in videos:
                            videos.append(iu)
                        elif is_valid_image_url(iu):
                            dk = iu.lower().split("?")[0]
                            if dk not in seen_img and len(images) < 5:
                                seen_img.add(dk)
                                images.append(iu)
                elif isinstance(v, (dict, list)):
                    walk(v, depth + 1)
        elif isinstance(node, list):
            for item in node[:28]:
                walk(item, depth + 1)

    # Start from pageProps if present so navigation/layout noise is skipped
    start = data.get("props", {}).get("pageProps", data) if isinstance(data, dict) else data
    walk(start, 0)

    joined = "\n\n".join(paragraphs[:14])
    video_url = videos[0] if videos else ""
    return joined, images, video_url


def extract_json_ld(page_html, base_url, title):
    bodies = []
    images = []
    videos = []

    def walk_ld(node):
        if isinstance(node, dict):
            typ = str(node.get("@type", "")).lower()
            if "videoobject" in typ:
                cu = normalize_url(node.get("contentUrl", ""), base_url)
                if is_valid_video_url(cu):
                    videos.append(cu)
            body = node.get("articleBody")
            if isinstance(body, str) and len(body.strip()) >= 140:
                hl = node.get("headline") or node.get("name") or ""
                bodies.append((clean_text(hl), clean_text(body)))
            img_field = node.get("image")
            if isinstance(img_field, str):
                u = normalize_url(img_field, base_url)
                if is_valid_image_url(u):
                    images.append(u)
            elif isinstance(img_field, dict):
                u = normalize_url(img_field.get("url", ""), base_url)
                if is_valid_image_url(u):
                    images.append(u)
            elif isinstance(img_field, list):
                for item in img_field[:5]:
                    if isinstance(item, str):
                        u = normalize_url(item, base_url)
                        if is_valid_image_url(u):
                            images.append(u)
                    elif isinstance(item, dict):
                        u = normalize_url(item.get("url", ""), base_url)
                        if is_valid_image_url(u):
                            images.append(u)
            for v in node.values():
                if isinstance(v, (dict, list)):
                    walk_ld(v)
        elif isinstance(node, list):
            for item in node:
                walk_ld(item)

    for m in LD_JSON_RE.findAll(page_html) if hasattr(LD_JSON_RE, "findAll") else LD_JSON_RE.finditer(page_html):
        raw = m.group(1).strip()
        if not raw:
            continue
        try:
            walk_ld(json.loads(raw))
        except Exception:
            continue

    best_body = ""
    if bodies:
        ref_tokens = [
            w for w in re.split(r'[^\w\u0900-\u097F]+', title.lower())
            if len(w) >= 3 and w not in TITLE_STOP_WORDS
        ]
        scored = []
        for hl, bd in bodies:
            if not is_relevant_text(bd, title):
                continue
            comb = f"{hl} {bd}".lower()
            ov = sum(1 for tok in ref_tokens if tok in comb)
            scored.append((ov * 1000 + min(len(bd), 4000), bd))
        if scored:
            scored.sort(key=lambda x: x[0], reverse=True)
            best_body = format_paragraphs(scored[0][1], title)

    return best_body, images, (videos[0] if videos else "")


def extract_page_media_and_text(final_url, page_html, title, fallback_summary, existing_img):
    if not page_html:
        imgs = [existing_img] if is_valid_image_url(existing_img) else []
        return fallback_summary, imgs, ""

    images = []
    seen_img = set()

    def add_img(u):
        if len(images) >= 5:
            return
        nu = normalize_url(u, final_url)
        if not is_valid_image_url(nu):
            return
        dk = nu.lower().split("?")[0].split("://", 1)[-1]
        if dk not in seen_img:
            seen_img.add(dk)
            images.append(nu)

    if is_valid_image_url(existing_img):
        add_img(existing_img)

    # 1. og:image / twitter:image
    head_part = page_html[:50_000]
    for rx in OG_IMG_RES:
        m = rx.search(head_part)
        if m:
            add_img(m.group(1))

    # 2. JSON-LD
    ld_text, ld_imgs, ld_video = extract_json_ld(page_html, final_url, title)
    for u in ld_imgs:
        add_img(u)

    # 3. __NEXT_DATA__ (especially great for Dainik Bhaskar)
    next_text, next_imgs, next_video = extract_from_next_data(page_html, final_url, title)
    for u in next_imgs:
        add_img(u)

    # 4. <article> / <main> HTML paragraphs and inline photos
    stripped = NOISE_BLOCK_RE.sub(" ", page_html)
    art_m = ARTICLE_TAG_RE.search(stripped)
    main_m = MAIN_TAG_RE.search(stripped)
    primary_scope = (art_m.group(1) if art_m else None) or (main_m.group(1) if main_m else None) or stripped

    html_paras = []
    seen_p = set()
    for pm in P_TAG_RE.finditer(primary_scope):
        txt = clean_text(pm.group(1))
        if len(txt) < 36 or is_junk_text(txt, title):
            continue
        k = txt.lower()[:55]
        if k in seen_p:
            continue
        seen_p.add(k)
        html_paras.append(txt)
        if len(html_paras) >= 15:
            break
    html_text = "\n\n".join(html_paras)

    # Inline images strictly inside <article> / <main>
    img_scope = (art_m.group(1) if art_m else None) or (main_m.group(1) if main_m else None) or ""
    if img_scope:
        for im in IMG_TAG_RE.finditer(img_scope):
            if len(images) >= 5:
                break
            tag = im.group(0)
            wm = WIDTH_RE.search(tag)
            hm = HEIGHT_RE.search(tag)
            if (wm and int(wm.group(1)) < 180) or (hm and int(hm.group(1)) < 110):
                continue
            for arx in IMG_ATTR_RES:
                am = arx.search(tag)
                if am and not am.group(1).strip().startswith("data:"):
                    add_img(am.group(1))
                    break

    # 5. Main story direct video (.mp4 / .m3u8)
    video_url = ld_video or next_video
    if not video_url:
        for vrx in OG_VIDEO_RES:
            vm = vrx.search(head_part)
            if vm:
                cand = normalize_url(vm.group(1), final_url)
                if is_valid_video_url(cand):
                    video_url = cand
                    break
    if not video_url and img_scope:
        vm = VIDEO_SRC_RE.search(img_scope)
        if vm:
            cand = normalize_url(vm.group(1), final_url)
            if is_valid_video_url(cand):
                video_url = cand

    # 6. Pick the cleanest, longest relevant full text
    candidates = [t for t in (ld_text, html_text, format_paragraphs(next_text, title)) if t and is_relevant_text(t, title, fallback_summary)]
    best_text = max(candidates, key=len) if candidates else fallback_summary
    if len(best_text) < len(fallback_summary):
        best_text = fallback_summary

    return best_text, images, video_url


def enrich_article(article):
    """
    Resolves Google News links and extracts real image(s), clean fullText, and main videoUrl.
    """
    url = article.get("link", "").strip()
    if not url or not url.startswith("http"):
        return article

    try:
        resolved_url = resolve_google_news_url(url)
        if resolved_url and "news.google.com" not in resolved_url:
            article["link"] = resolved_url
        else:
            return article

        final_url, page_html = http_get(article["link"], timeout=9, max_bytes=420_000)
        if not final_url or "news.google.com" in final_url or "consent.google." in final_url:
            return article

        article["link"] = final_url
        full_text, images, video_url = extract_page_media_and_text(
            final_url=final_url,
            page_html=page_html,
            title=article.get("title", ""),
            fallback_summary=article.get("description", ""),
            existing_img=article.get("imageUrl", ""),
        )

        if images:
            article["imageUrl"] = images[0]
            article["images"] = images
        if full_text and len(full_text) > len(article.get("fullText", "")):
            article["fullText"] = full_text
            # Keep short clean description for 2-column grid cards
            if not article.get("description") or len(article["description"]) < 45:
                first_para = full_text.split("\n\n")[0]
                article["description"] = first_para[:260].strip()
        if video_url:
            article["videoUrl"] = video_url
    except Exception:
        pass

    return article


# ---------------------------------------------------------------------------
# RSS FETCHING & PARSING
# ---------------------------------------------------------------------------
def parse_pub_time_ms(pub_str):
    if not pub_str:
        return int(time.time() * 1000)
    try:
        dt = email.utils.parsedate_to_datetime(pub_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return int(dt.timestamp() * 1000)
    except Exception:
        pass
    try:
        dt = datetime.fromisoformat(pub_str.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return int(dt.timestamp() * 1000)
    except Exception:
        return int(time.time() * 1000)


def extract_rss_image(item_el, raw_desc):
    # media:content / media:thumbnail / enclosure
    for child in item_el:
        tag = child.tag.lower()
        if tag.endswith("content") or tag.endswith("thumbnail") or tag.endswith("enclosure"):
            u = child.attrib.get("url") or child.attrib.get("href") or ""
            if is_valid_image_url(u):
                return u.strip()
    if raw_desc:
        m = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', raw_desc, re.I)
        if m and is_valid_image_url(m.group(1)):
            return html.unescape(m.group(1).strip())
    return ""


def fetch_rss_feed(feed_url, category):
    items = []
    try:
        _, xml_text = http_get(feed_url, timeout=12, max_bytes=750_000)
        root = ET.fromstring(xml_text.encode("utf-8", errors="ignore"))
    except Exception:
        return items

    channel_title = ""
    ch = root.find("channel")
    if ch is not None and ch.find("title") is not None and ch.find("title").text:
        channel_title = clean_text(ch.find("title").text)

    rss_items = root.findall(".//item")
    if not rss_items:
        # Atom fallback
        rss_items = root.findall(".//{http://www.w3.org/2005/Atom}entry")

    for el in rss_items[:28]:
        def get_tag(name):
            node = el.find(name)
            if node is None:
                node = el.find(f"{{http://www.w3.org/2005/Atom}}{name}")
            return (node.text or "").strip() if node is not None else ""

        raw_title = clean_text(get_tag("title"))
        if not raw_title or len(raw_title) < 8:
            continue

        link = get_tag("link")
        if not link:
            ln = el.find("{http://www.w3.org/2005/Atom}link")
            if ln is not None:
                link = ln.attrib.get("href", "").strip()
        if not link:
            continue

        source = ""
        src_el = el.find("source")
        if src_el is not None and src_el.text:
            source = clean_text(src_el.text)

        # Clean Google News "Headline - Publisher Name" format
        title = raw_title
        if " - " in raw_title and ("news.google.com" in feed_url or not source):
            parts = raw_title.rsplit(" - ", 1)
            if len(parts[1]) <= 42 and len(parts[0]) >= 12:
                title = parts[0].strip()
                if not source:
                    source = parts[1].strip()
        if not source:
            source = channel_title.split("|")[0].split("-")[0].strip() or "The News"

        raw_desc = get_tag("description") or get_tag("summary")
        desc = clean_text(raw_desc)
        # Drop useless Google News description that merely repeats title + source
        if desc.lower().startswith(title.lower()[:35]) and len(desc) <= len(title) + 55:
            desc = ""

        pub_raw = get_tag("pubDate") or get_tag("published") or get_tag("updated")
        pub_ms = parse_pub_time_ms(pub_raw)
        img_url = extract_rss_image(el, raw_desc)

        uid_seed = link if "news.google.com" not in link else f"{title.lower()[:60]}|{source.lower()}"
        art_id = hashlib.md5(uid_seed.encode("utf-8", errors="ignore")).hexdigest()[:16]

        items.append({
            "id": art_id,
            "title": title,
            "description": desc,
            "fullText": "",
            "category": category,
            "source": source,
            "link": link,
            "imageUrl": img_url,
            "images": [img_url] if img_url else [],
            "videoUrl": "",
            "pubTimeMs": pub_ms,
            "date": pub_raw,
        })

    return items


# ---------------------------------------------------------------------------
# MERGE, ARCHIVE & DEDUPLICATION
# ---------------------------------------------------------------------------
def is_alwar_item(art):
    if art.get("category", "").lower() == "alwar":
        return True
    blob = f"{art.get('title', '')} {art.get('description', '')}".lower()
    return any(kw in blob for kw in ALWAR_KEYWORDS)


def load_existing_json():
    if not os.path.exists(OUTPUT_FILE):
        return {}
    try:
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def dedup_and_sort(items, max_items=40, max_age_days=7):
    now_ms = int(time.time() * 1000)
    max_age_ms = max_age_days * 24 * 60 * 60 * 1000

    # Prefer items that already have resolved URLs, images, and fullText when deduplicating
    ranked = sorted(
        items,
        key=lambda a: (
            1 if a.get("link") and "news.google.com" not in a.get("link", "") else 0,
            1 if is_valid_image_url(a.get("imageUrl", "")) else 0,
            len(a.get("fullText", "")),
            a.get("pubTimeMs", 0),
        ),
        reverse=True,
    )

    unique = []
    seen_ids = set()
    seen_titles = set()
    for art in ranked:
        title = (art.get("title") or "").strip()
        if not title:
            continue
        pub_ms = int(art.get("pubTimeMs") or 0)
        if pub_ms > 0 and (now_ms - pub_ms) > max_age_ms:
            continue

        aid = art.get("id") or ""
        t_key = re.sub(r'\W+', '', title.lower())[:42]
        if aid in seen_ids or (t_key and t_key in seen_titles):
            continue
        seen_ids.add(aid)
        if t_key:
            seen_titles.add(t_key)
        unique.append(art)

    # Strictly latest on top, oldest at bottom
    unique.sort(key=lambda a: int(a.get("pubTimeMs") or 0), reverse=True)
    return unique[:max_items]


def main():
    existing = load_existing_json()
    output = {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "hi": {},
        "en": {},
    }

    # 1. Fetch all RSS feeds in parallel
    tasks = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        for lang, cat_map in FEEDS.items():
            for cat, urls in cat_map.items():
                for u in urls:
                    tasks.append((lang, cat, pool.submit(fetch_rss_feed, u, cat)))

        raw_by_lang = {"hi": {}, "en": {}}
        for lang, cat, fut in tasks:
            try:
                fetched = fut.result()
            except Exception:
                fetched = []
            raw_by_lang[lang].setdefault(cat, []).extend(fetched)

    # 2. Merge existing 15-day Alwar archive + collect Rajasthan/other Alwar matches
    for lang in ("hi", "en"):
        old_alwar = existing.get(lang, {}).get("Alwar", [])
        if isinstance(old_alwar, list):
            raw_by_lang[lang].setdefault("Alwar", []).extend(old_alwar)

        # Also copy any Alwar-related story found in Rajasthan feed into Alwar section
        for art in list(raw_by_lang[lang].get("Rajasthan", [])):
            if is_alwar_item(art):
                copy_art = dict(art)
                copy_art["category"] = "Alwar"
                raw_by_lang[lang]["Alwar"].append(copy_art)

        # Deduplicate & sort every category
        for cat, items in raw_by_lang[lang].items():
            if cat == "Alwar":
                output[lang][cat] = dedup_and_sort(items, max_items=60, max_age_days=15)
            else:
                output[lang][cat] = dedup_and_sort(items, max_items=30, max_age_days=5)

    # 3. Enrich articles (resolve Google News URLs + fetch photos, fullText & videos)
    to_enrich = []
    for lang in ("hi", "en"):
        # Priority 1: Alwar stories needing resolution / photo / fullText
        for art in output[lang].get("Alwar", [])[:40]:
            needs = (
                "news.google.com" in art.get("link", "")
                or not is_valid_image_url(art.get("imageUrl", ""))
                or len(art.get("fullText", "")) < 180
            )
            if needs:
                to_enrich.append(art)

        # Priority 2: Top stories from Rajasthan, National, World & other sections
        for cat in ("Rajasthan", "National", "World", "Economy", "Technology", "Sports", "Science", "Entertainment"):
            limit = 16 if cat in ("Rajasthan", "National", "World") else 10
            for art in output[lang].get(cat, [])[:limit]:
                needs = (
                    "news.google.com" in art.get("link", "")
                    or not is_valid_image_url(art.get("imageUrl", ""))
                    or len(art.get("fullText", "")) < 180
                )
                if needs:
                    to_enrich.append(art)

    # Cap total network enrichments per run so GitHub Actions stays super fast (~45-75s)
    to_enrich = to_enrich[:160]
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        futs = [pool.submit(enrich_article, art) for art in to_enrich]
        for f in concurrent.futures.as_completed(futs):
            try:
                f.result()
            except Exception:
                pass

    # Re-sort Alwar strictly latest-to-oldest after enrichment
    for lang in ("hi", "en"):
        if "Alwar" in output[lang]:
            output[lang]["Alwar"] = dedup_and_sort(output[lang]["Alwar"], max_items=60, max_age_days=15)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(
        f"Done! HI Alwar={len(output['hi'].get('Alwar', []))}, "
        f"EN Alwar={len(output['en'].get('Alwar', []))}, "
        f"Enriched={len(to_enrich)}"
    )


if __name__ == "__main__":
    main()

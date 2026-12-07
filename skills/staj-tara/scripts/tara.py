"""Youthall, anbean KAMPÜS, Coderspace ve Techcareer'daki başvurusu açık ilan ve etkinlikleri JSON olarak döker.

Yalnız standart kütüphane. Hiçbir yere giriş yapmaz, başvuru göndermez.

  python tara.py tara            -> açık ilan + etkinlik listesi (JSON, stdout)
  python tara.py tara --kaydet   -> aynısı, ayrıca görülenleri durum.json'a yazar
  python tara.py detay URL...    -> ilan sayfalarının şart bölümünü düz metin basar
  python tara.py isaretle URL... -> elle okunan gönderiler için yeni/eski basar ve kaydeder
"""
import json
import os
import re
import sys
import urllib.request
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path

YOUTHALL = "https://www.youthall.com"
ANBEAN = "https://anbeankampus.co"
CODERSPACE = "https://coderspace.io"
TECHCAREER = "https://www.techcareer.net"
CODERSPACE_KATEGORI = {"bootcamp", "hackathon", "hiring-challenge", "meet-up",
                       "yetenek-programi", "web3"}
# Kullanıcı verisi skill klasörünün dışında durur: güncellemede silinmez, git'e girmez.
VERI = Path(os.environ.get("STAJ_TARA_DATA_DIR") or Path.home() / ".staj-tara")
DURUM = VERI / "durum.json"
AYLAR = ["ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz",
         "ağustos", "eylül", "ekim", "kasım", "aralık"]
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "source", "track", "wbr"}


class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.items = tag, attrs, parent, []

    def text(self):
        if self.tag in ("script", "style"):
            return ""
        raw = " ".join(i if isinstance(i, str) else i.text() for i in self.items)
        return " ".join(raw.split())

    def walk(self):
        yield self
        for i in self.items:
            if isinstance(i, Node):
                yield from i.walk()


class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = self.cur = Node("root", {}, None)

    def handle_starttag(self, tag, attrs):
        node = Node(tag, {k: v or "" for k, v in attrs}, self.cur)
        self.cur.items.append(node)
        if tag not in VOID:
            self.cur = node

    def handle_startendtag(self, tag, attrs):
        self.cur.items.append(Node(tag, dict(attrs), self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n.parent and n.tag != tag:
            n = n.parent
        if n.parent:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.items.append(data)


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (staj-tara)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        tree = Tree()
        tree.feed(r.read().decode("utf-8", "replace"))
        return tree.root


def tr_lower(s):
    return s.replace("İ", "i").replace("I", "ı").lower()


def parse_date(text, today):
    """'15.12.2026' ya da yılsız '04 Aralık' biçimini date'e çevirir."""
    m = re.search(r"(\d{2})\.(\d{2})\.(\d{4})", text)
    if m:
        return date(int(m[3]), int(m[2]), int(m[1]))
    m = re.search(r"(\d{1,2})\s+(" + "|".join(AYLAR) + ")", tr_lower(text))
    if not m:
        return None
    d = date(today.year, AYLAR.index(m[2]) + 1, int(m[1]))
    # Yıl yazmıyor: 4 aydan eski görünen tarih gelecek yıla aittir.
    return d.replace(year=d.year + 1) if d < today - timedelta(days=120) else d


def paged(base, extract, limit=12):
    seen = {}
    for page in range(1, limit + 1):
        found = extract(get(f"{base}?page={page}"))
        new = {k: v for k, v in found.items() if k not in seen}
        if not new:
            break
        seen.update(new)
    return seen


def youthall_jobs(root):
    out = {}
    for n in root.walk():
        href = n.attrs.get("href", "").replace(YOUTHALL, "")
        if n.tag == "a" and re.fullmatch(r"/(tr|en)/[^/]+/[^/]+_\d+/?", href):
            text = n.text()
            if re.search(r"\d{2}\.\d{2}\.\d{4}", text):
                out[YOUTHALL + href] = text
    return out


def youthall_events(root):
    out = {}
    for n in root.walk():
        href = n.attrs.get("href", "").replace(YOUTHALL, "")
        if n.tag == "a" and re.fullmatch(r"/tr/etkinlikler/[^/?]+/", href):
            text = n.text()
            if re.search(r"Son Başvuru|Bilet satışı", text):
                out[YOUTHALL + href] = text
    return out


def anbean_cards(root):
    out = {}
    for n in root.walk():
        m = re.search(r"location\.href=['\"]([^'\"]+)", n.attrs.get("onclick", ""))
        href = m[1] if m else (n.attrs.get("href", "") if n.tag == "a" else "")
        if not href.startswith("/") or href.startswith("/blog"):
            continue
        text = n.text()
        if re.search(r"Son Başvuru|Son Kayıt", text) and len(text) < 600:
            out[ANBEAN + href] = text
    return out


def techcareer_events(root):
    out = {}
    for n in root.walk():
        href = n.attrs.get("href", "")
        if n.tag == "a" and "Son Başvuru" in n.text():
            out[href if href.startswith("http") else TECHCAREER + href] = n.text()
    return out


def to_items(cards, today):
    items = []
    for url, text in cards.items():
        if re.search(r"Tamamlandı|Sona Erdi", text):
            continue
        m = re.search(r"(?:Son Başvuru|Son Kayıt|Bilet satışı)\s*:?\s*(.*)", text)
        deadline = parse_date(m[1] if m else text, today)
        if deadline and deadline < today:
            continue
        items.append({"son_basvuru": deadline.isoformat() if deadline else None,
                      "metin": text[:220], "url": url})
    return sorted(items, key=lambda x: x["son_basvuru"] or "9999")


def coderspace(today, limit=25):
    """Coderspace etkinlik/yetenek programı sayfaları. Liste yeniden eskiye dizilidir;
    son başvuru tarihi yalnız detay sayfasında yazar."""
    months = {**{a: i + 1 for i, a in enumerate(AYLAR)},
              **{a: i + 1 for i, a in enumerate(
                  ["january", "february", "march", "april", "may", "june", "july",
                   "august", "september", "october", "november", "december"])}}
    month_re = "|".join(months)
    cards = {}
    for n in get(f"{CODERSPACE}/etkinlikler/").walk():
        href = n.attrs.get("href", "")
        m = re.fullmatch(r"/etkinlikler/([^/?#]+)/", href)
        if n.tag == "a" and m and m[1] not in CODERSPACE_KATEGORI:
            cards[href] = cards.get(href, "") or n.text()
    items = []
    for href, card in list(cards.items())[:limit]:
        url = CODERSPACE + href
        text = get(url).text()
        m = re.search(r"(?:son başvuru tarihi|application deadline)\s*(\d{1,2})\s+("
                      + month_re + r")\s+(\d{4})", tr_lower(text))
        deadline = date(int(m[3]), months[m[2]], int(m[1])) if m else None
        if deadline and deadline < today:
            continue
        if not deadline:
            old = re.search(r"(" + "|".join(AYLAR) + r")\s+(\d{4})", tr_lower(card))
            if "Başvurular Tamamlandı" in text or (
                    old and (int(old[2]), AYLAR.index(old[1]) + 1) < (today.year, today.month)):
                continue
        title = card or href.strip("/").split("/")[-1].replace("-", " ")
        items.append({"son_basvuru": deadline.isoformat() if deadline else None,
                      "metin": title[:220], "url": url})
    if not cards:
        raise ValueError("hiç kart bulunamadı, site yapısı değişmiş olabilir")
    return sorted(items, key=lambda x: x["son_basvuru"] or "9999")


def kaydet_durum(durum):
    VERI.mkdir(parents=True, exist_ok=True)
    DURUM.write_text(json.dumps(durum, ensure_ascii=False, indent=1), "utf-8")


def tara(kaydet):
    today = date.today()
    sources = {
        # İki dil de taranır: bazı ilanlar yalnız İngilizce listede.
        "youthall_ilan": [(f"{YOUTHALL}/tr/is-ilanlari/", youthall_jobs),
                          (f"{YOUTHALL}/en/jobs/", youthall_jobs)],
        "youthall_etkinlik": [(f"{YOUTHALL}/tr/etkinlikler/tumu", youthall_events)],
        "anbean_ilan": [(f"{ANBEAN}/ilanlar/", anbean_cards)],
        "anbean_etkinlik": [(f"{ANBEAN}/etkinlikler/", anbean_cards)],
        "techcareer_etkinlik": [(f"{TECHCAREER}/events", techcareer_events)],
    }
    old = json.loads(DURUM.read_text("utf-8")) if DURUM.exists() else {}
    result = {"tarih": today.isoformat(), "uyarilar": []}
    for name, urls in sources.items():
        cards = {}
        for base, extract in urls:
            try:
                found = paged(base, extract)
            except Exception as e:  # bir kaynak düşse de diğerleri raporlanır
                result["uyarilar"].append(f"{base}: {type(e).__name__}: {e}")
                continue
            if not found:
                result["uyarilar"].append(f"{base}: hiç kart bulunamadı, site yapısı değişmiş olabilir")
            cards.update(found)
        items = to_items(cards, today)
        for it in items:
            it["yeni"] = it["url"] not in old
        result[name] = items
    try:
        items = coderspace(today)
    except Exception as e:
        result["uyarilar"].append(f"{CODERSPACE}: {type(e).__name__}: {e}")
        items = []
    for it in items:
        it["yeni"] = it["url"] not in old
    result["coderspace"] = items
    if kaydet:
        for name in [*sources, "coderspace"]:
            for it in result[name]:
                old.setdefault(it["url"], today.isoformat())
        kaydet_durum(old)
    print(json.dumps(result, ensure_ascii=False, indent=1))


def isaretle(urls):
    """Tarayıcıdan elle okunan kaynaklar için: yeni mi diye basar ve görüldü yazar."""
    old = json.loads(DURUM.read_text("utf-8")) if DURUM.exists() else {}
    for url in urls:
        url = url.split("?")[0]
        print("eski" if url in old else "yeni", url)
        old.setdefault(url, date.today().isoformat())
    kaydet_durum(old)


def detay(urls):
    for url in urls:
        if not url.startswith(tuple(s + "/" for s in (YOUTHALL, ANBEAN, CODERSPACE, TECHCAREER))):
            print(f"### {url}\natlandı: yalnız Youthall, anbean, Coderspace ve Techcareer adresleri")
            continue
        try:
            root = get(url)
        except Exception as e:
            print(f"### {url}\nokunamadı: {e}")
            continue
        text = root.text()
        m = re.search(r"Job Qualifications|Qualifications|Requirements|Who Can Apply|Who can|"
                      r"Kimler|Aranan|Nitelik|neler bekliyoruz|sınıf", text)
        start = max(0, m.start() - 300) if m else 0
        print(f"### {url}\n{text[start:start + 1600]}\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    if args[:1] == ["tara"]:
        tara("--kaydet" in args)
    elif args[:1] == ["isaretle"] and args[1:]:
        isaretle(args[1:])
    elif args[:1] == ["detay"] and args[1:]:
        detay(args[1:])
    else:
        print(__doc__)
        sys.exit(2)

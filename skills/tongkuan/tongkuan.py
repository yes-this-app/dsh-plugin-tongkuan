"""Read public YesThis catalogs or create a drink plan, quiz or word search offline. Python 3.9+."""
import argparse
import gzip
import io
import zlib
import html
import base64
import json
import re
import sys
import urllib.request
from urllib.parse import quote

SITE = "https://tongkuan.app"
PATHS = {"play": "/play/agent.json", "prompt": "/prompts.json", "work": "/tasks.json", "task": "/tasks.json",
         "tool": "/resources.json", "overlay": "/catalog/resources.json"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Unexpected catalog redirect")


def read_public(url, limit):
    request = urllib.request.Request(url, headers={
        "User-Agent": "YesThis-Skill/1.1", "Accept-Encoding": "gzip"
    })
    with urllib.request.build_opener(NoRedirect()).open(request, timeout=15) as response:
        encoding = response.headers.get("Content-Encoding", "identity").strip().lower()
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Response too large")
    if encoding == "gzip":
        try:
            with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
                data = stream.read(limit + 1)
        except (EOFError, OSError, zlib.error) as error:
            raise ValueError("Invalid gzip response") from error
        if len(data) > limit:
            raise ValueError("Decoded response too large")
    elif encoding != "identity":
        raise ValueError("Unexpected response encoding")
    return data


def fetch(kind):
    data = read_public(SITE + PATHS[kind], 4_000_000)
    return json.loads(data)


def drink(raw, lang):
    """Build a local plan URL. A shared fragment is readable by recipients."""
    name = raw.strip()
    if (lang not in ("en", "zh") or not name or len(name.encode("utf-16-le")) > 128
            or re.search(r"[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]", raw)):
        raise ValueError("Invalid drink name")
    return SITE + ("/en" if lang == "en" else "") + "/works/drink-launch/#drink1=" + quote(name, safe="")


def words(raw, lang):
    """Build a reproducible ws1 link without sending the list to a service."""
    if len(raw) > 96 or not re.fullmatch(r"[A-Za-z ,，、\t\r\n]+", raw):
        raise ValueError("Expected English words")
    items = re.split(r"[ ,，、\t\r\n]+", raw.strip().upper())
    if not 2 <= len(items) <= 6 or len(set(items)) != len(items) or not all(
        2 <= len(word) <= 8 for word in items
    ):
        raise ValueError("Expected 2 to 6 distinct words of 2 to 8 letters")
    return SITE + ("/en" if lang == "en" else "") + "/agents/#ws1=00000003." + ".".join(items)


def quiz(raw, lang):
    lines = [line.strip() for line in raw.splitlines() if line.strip()]
    text = "\n".join(lines)
    def size(s):
        return len(s.encode("utf-16-le")) // 2
    if len(lines) != 16 or size(text) > 1400 or len(text.encode()) > 2100 or size(lines[0]) > 60:
        raise ValueError("Expected 16 lines within the quiz limits")
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\u202a-\u202e\u2066-\u2069]", text):
        raise ValueError("Control characters are not supported")
    for i in (1, 6, 11):
        choices = lines[i+1:i+4]
        values = [s.removeprefix("*").strip() for s in choices]
        if (sum(s.startswith("*") for s in choices) != 1 or len(set(values)) != 3
                or not all(values) or max(map(size, values)) > 70
                or size(lines[i]) > 130 or size(lines[i+4]) > 180):
            raise ValueError("Check question " + str(1 + (i-1)//5))
    code = base64.urlsafe_b64encode(text.encode()).decode().rstrip("=")
    return SITE + ("/en/" if lang == "en" else "/") + "challenge/#q1=" + code


def play(query, lang):
    """Generate planet links locally, or match a public experiment brief."""
    key = query.strip().casefold()
    if not key or lang not in ("en", "zh"):
        raise ValueError("Invalid topic or language")
    base = SITE + ("/en" if lang == "en" else "") + "/play/"
    for planet, name in (("earth","地球"), ("mars","火星"), ("moon","月球")):
        if key in (planet, name):
            return [{"planet": planet, "challenge": base + "#guess-" + planet,
                     "experiment": base + "#" + planet}]
    locales = fetch("play")["locales"]
    aliases = {1050:"投篮 篮球 basketball", 1029:"逆风 风向 crosswind",
               1022:"造桥 建桥 搭桥 bridge", 1033:"坡道 轨道 ramp",
               1049:"机器狗 步态 robot", 1044:"飞行 视差 parallax"}
    terms = {}
    for code in ("zh", "en"):
        for item in locales[code]["briefs"]:
            terms.setdefault(item["id"], []).extend([item["question"], item["prompt"]])
    rows = locales[lang]["briefs"]
    matches = []
    for row in rows:
        text = " ".join(terms[row["id"]] + [aliases.get(row["id"], "")]).casefold()
        if key == str(row["id"]) or (not key.isdecimal() and all(w in text for w in key.split())):
            matches.append(row)
    return matches[:3]


def candidates(kind, lang, host):
    data = fetch(kind)
    if kind == "tool":
        overlay = fetch("overlay")
        if overlay["schema"] != 1 or not isinstance(overlay["hidden"], list) or not isinstance(overlay["items"], list):
            raise ValueError("Invalid resource feed")
        hidden = set(overlay["hidden"])
        data = [x for x in data if x["url"] not in hidden] + overlay["items"]
    elif kind in ("work", "task"):
        data = data[kind+"s"]
    for item in data:
        if kind == "tool":
            hosts = item.get("hosts") or [item["agent"]]
            if host and host.casefold() not in [x.casefold() for x in hosts]:
                continue
            result = dict(name=item.get("zhName") if lang=="zh" else item["name"],
                          purpose=item[lang], url=item["url"], hosts=hosts, type=item["type"],
                          notice=item.get("notice", {}).get(lang))
            terms = [item["name"], item.get("zhName"), item["group"], item["zh"], item["en"], item["type"]]
        elif kind == "work":
            guide = item["guideEn" if lang=="en" else "guide"]
            result = dict(id=item["id"], title=item["title"][lang], author=item["author"], url=SITE+guide)
            terms = [item["id"], *item["title"].values(), item["author"], item.get("model")]
        else:
            local = item[lang]
            result = dict(id=item["id"], **local)
            if kind == "task":
                result["page"] = SITE + ("/en/" if lang=="en" else "/")
            terms = [item["id"], item["zh"]["title"], item["en"]["title"], local.get("prompt")]
        yield [str(t).casefold() for t in terms if t], result


COLLECTIONS = (
    (("饮料上新", "饮品上新", "饮料广告", "饮品广告", "drink launch", "beverage launch", "drink ad"), (15, 138, 57)),
    (("电影宣传", "电影宣发", "film pitch", "pitch a film", "movie campaign"), (53, 401, 68)),
    (("互动贺卡", "节日贺卡", "interactive greeting", "interactive card"), (1084, 1079, 1085)),
)


def extract_brief(page, lang):
    heading = "制作要点" if lang == "zh" else "How to make it"
    body = page.partition('<div id="guide">')[2].partition('</div>')[0]
    raw = body.partition('<h2>'+heading+'</h2><p>')[2]
    text, end, _ = raw.partition('</p>')
    if not end or not text.strip() or '<' in text or len(text) > 16000:
        raise ValueError("Missing public brief")
    return html.unescape(text).strip()


def brief(query, lang):
    rows = search("work", query, lang)
    if not rows:
        return []
    row = rows[0]
    ident = row["id"]
    if type(ident) is not int or not 0 < ident < 1000000:
        raise ValueError("Invalid work ID")
    url = SITE + ("/en" if lang=="en" else "") + "/works/" + str(ident) + "/"
    if row["url"] != url:
        raise ValueError("Unexpected guide address")
    data = read_public(url, 512000)
    return [dict(row, reference_brief=extract_brief(data.decode("utf-8"), lang))]


def search(kind, query, lang, host=None):
    if kind == "brief":
        return brief(query, lang)
    if kind == "play":
        return play(query, lang)
    q = query.strip().casefold()
    if not q:
        raise ValueError("Enter a topic or ID")
    if kind == "work":
        for aliases, ids in COLLECTIONS:
            if any(q == key or (not key.isascii() and key in q) or
                   (key.isascii() and re.search(r"\b"+re.escape(key)+r"s?\b", q)) for key in aliases):
                found = {row["id"]:row for _,row in candidates(kind, lang, host) if row["id"] in ids}
                order = [i for i in ids if i in found]
                if order:
                    link = SITE + ("/en" if lang=="en" else "") + "/works/#picks=" + ",".join(map(str, order))
                    return [dict(found[i], collection=link) for i in order]
                return []
    matches = []
    for terms, result in candidates(kind, lang, host):
        if q in terms:
            rank = 0
        elif kind=="work" and q.isdecimal():
            continue
        elif any(q in t for t in terms):
            rank = 1
        elif all(any(word in t for t in terms) for word in q.split()):
            rank = 2
        else:
            continue
        matches.append((rank, result))
    return [row for _,row in sorted(matches, key=lambda x:x[0])[:3]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("work","brief","prompt","task","tool","quiz","play","words","drink"))
    parser.add_argument("query", nargs="?")
    parser.add_argument("--lang", choices=("zh","en"), default="en")
    parser.add_argument("--host")
    args = parser.parse_args()
    if args.host and args.kind != "tool":
        parser.error("--host applies only to tools")
    try:
        if args.kind == "drink":
            print(drink(args.query or "", args.lang))
        elif args.kind == "words":
            if not args.query:
                parser.error("Pass a comma-separated word list")
            print(words(args.query, args.lang))
        elif args.kind == "quiz":
            if args.query is not None:
                parser.error("Pass quiz text through stdin")
            raw = sys.stdin.buffer.read(8193)
            if len(raw)>8192:
                raise ValueError("Input too long")
            print(quiz(raw.decode("utf-8"), args.lang))
        else:
            if not args.query:
                parser.error("Enter a query")
            print(json.dumps(search(args.kind,args.query,args.lang,args.host), ensure_ascii=False))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        if args.kind == "drink":
            parser.exit(1, "Use a public drink name up to 64 UTF-16 units without control characters.\n")
        if args.kind == "words":
            parser.exit(1, "Use 2 to 6 distinct English words of 2 to 8 letters each.\n")
        parser.exit(1, "Quiz input invalid. Check the format.\n" if args.kind=="quiz" else
                    "Catalog unavailable or incompatible. Check https://tongkuan.app/agents/\n")


if __name__ == "__main__":
    main()

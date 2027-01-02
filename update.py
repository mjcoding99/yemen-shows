#!/usr/bin/env python3
"""Builds a static Stremio/Nuvio add-on that links Yemeni series to the episodes
their own TV channels publish on YouTube. Standard library only.

config.json   hand-kept: channels and known shows
data/db.json  what has been found so far (kept if a source is down)
docs/         the add-on itself, served by GitHub Pages
"""
import datetime as dt, hashlib, json, os, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOCS, DB = ROOT / "docs", ROOT / "data" / "db.json"
NOW = dt.datetime.now(dt.timezone.utc)
MIN_SECONDS = 7 * 60
SKIP = re.compile(r"ملخص|تسريب|كواليس|شيل[ةه]|مقطع|مقاطع|برومو|إعلان|اعلان|تشويق|لقطات|مقتطفات|أغني|اغني|أغاني|اغاني|اجمل|أجمل|برنامج|برامج|كرتون|لقاء|نشرة|مسلسلات|فيلم|بث مباشر")
UNITS = {"اول": 1, "اولي": 1, "حادي": 1, "حاديه": 1, "واحد": 1, "واحده": 1, "ثاني": 2, "ثانيه": 2, "ثالث": 3, "ثالثه": 3,
         "رابع": 4, "رابعه": 4, "خامس": 5, "خامسه": 5, "سادس": 6, "سادسه": 6, "سابع": 7, "سابعه": 7,
         "ثامن": 8, "ثامنه": 8, "تاسع": 9, "تاسعه": 9, "عاشر": 10, "عاشره": 10}
PARSER = 2  # raise this to re-read every playlist after changing how titles are read
PARTS = {"الاول": 1, "الثاني": 2, "الثالث": 3, "الرابع": 4, "الخامس": 5, "السادس": 6}


def norm(s):
    s = (s or "").translate(str.maketrans("٠١٢٣٤٥٦٧٨٩إأآٱىة", "0123456789اااايه"))
    s = re.sub(r"[\u064b-\u065f\u0640\u200e\u200f]", "", s)
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s|]", " ", s)).strip()


def key(s):
    return norm(s).replace(" ", "").replace("|", "")


def episode_no(title):
    """Number in digits ('الحلقة 05') or in words ('الحلقة الثامنة والعشرون' -> 28)."""
    t = norm(title)
    if re.search(r"الجزء \S+ من الحل", t):
        return None
    m = re.search(r"(?:الحل[قف]ه|حلقه)\s*(?:رقم\s*)?0*(\d{1,3})(?![\d])", t)
    if m:
        return int(m.group(1))
    m = re.search(r"الحل[قف]ه\s+(.+)", t)
    if not m:
        return None
    words = re.sub(r"\bو\s+", "و", re.sub(r"[\dA-Za-z]+", " ", m.group(1))).split()
    if not words:
        return None
    first = re.sub(r"^ال", "", words[0])
    tens = {"عشرون": 20, "عشرين": 20, "ثلاثون": 30, "ثلاثين": 30}
    if first in tens:
        return tens[first]
    n = UNITS.get(first)
    if n is None:
        return None
    nxt = words[1] if len(words) > 1 else ""
    if re.fullmatch(r"(?:ال)?عشره?", nxt):
        return n + 10
    return n + tens.get(re.sub(r"^وال", "", nxt), 0) if nxt.startswith("وال") else n


def year_of(title):
    m = re.search(r"\b(20[12]\d)(?:م)?\b", norm(title)) or re.search(r"(20[12]\d)", norm(title))
    if m:
        return int(m.group(1))
    m = re.search(r"(14[3-5]\d)", norm(title))
    return {1445: 2024, 1446: 2025, 1447: 2026, 1448: 2027, 1449: 2028}.get(int(m.group(1))) if m else None


def show_name(title):
    """'مسلسل دروب المرجلة 3 | الحلقة 5 ...' -> ('دروب المرجلة', 3 or None)"""
    t = re.split(r"[|\-–/]|الحلق[ةه]|رمضان|بطول[ةه]", re.sub(r"^\s*(?:ال)?مسلسل\s*\|?\s*", "", title.strip()))[0]
    t = re.sub(r"\b20[12]\d\b م?", "", t).strip(" :#")
    season = None
    m = re.search(r"\s(?:ال(?:جزء|موسم)\s+(\S+)|ج\s*(\d)|(\d))\s*$", t)
    if m:
        raw = m.group(1) or m.group(2) or m.group(3)
        season = int(raw) if raw.isdigit() else PARTS.get(norm(raw))
        if season:
            t = t[:m.start()].strip()
    return t, season


def seconds(s):
    n = 0
    for p in (s or "0").split(":"):
        n = n * 60 + int(p)
    return n


# ---------------------------------------------------------------- sources
def http(url, body=None, tries=3):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None, headers={
        "Content-Type": "application/json", "Accept-Language": "ar", "User-Agent": "Mozilla/5.0 (yemen-shows add-on)"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:
            err = e
            time.sleep(2 * (i + 1))
    # never print the address: TMDB addresses carry the key
    raise RuntimeError(f"{urllib.parse.urlsplit(url).netloc}: {type(err).__name__} {getattr(err, 'code', '')}")


def walk(x):
    if isinstance(x, dict):
        yield x
        for k, v in x.items():
            if k != "header":
                yield from walk(v)
    elif isinstance(x, list):
        for v in x:
            yield from walk(v)


def youtube(browse_id, params=None, pages=1, lang=("ar", "YE")):
    """Items of a YouTube page as [id, title, badge text]."""
    ctx = {"client": {"clientName": "WEB", "clientVersion": f"2.{NOW:%Y%m%d}.00.00", "hl": lang[0], "gl": lang[1]}}
    body = {"context": ctx, "browseId": browse_id, **({"params": params} if params else {})}
    out, seen = [], set()
    for _ in range(pages):
        token = None
        for n in walk(http("https://www.youtube.com/youtubei/v1/browse?prettyPrint=false", body)):
            if "lockupViewModel" in n:
                l = n["lockupViewModel"]
                badge = re.search(r'"text": "(\d+:[\d:]+)"', json.dumps(l.get("contentImage", {}), ensure_ascii=False))
                item = [l.get("contentId"), l.get("metadata", {}).get("lockupMetadataViewModel", {}).get("title", {}).get("content"),
                        badge and badge.group(1)]
            elif "playlistVideoRenderer" in n:
                v = n["playlistVideoRenderer"]
                item = [v.get("videoId"), "".join(r.get("text", "") for r in v.get("title", {}).get("runs", [])),
                        v.get("lengthText", {}).get("simpleText")]
            else:
                if "continuationItemRenderer" in n:
                    m = re.search(r'"token": "([^"]+)"', json.dumps(n["continuationItemRenderer"]))
                    token = m.group(1) if m else token
                continue
            if item[0] and item[1] and item[0] not in seen:
                seen.add(item[0])
                out.append(item)
        if not token:
            break
        body = {"context": ctx, "continuation": token}
    return out


def tmdb(path, **q):
    k = os.environ.get("TMDB_API_KEY", "").strip()
    if not k:
        raise RuntimeError("TMDB_API_KEY is not set")
    return http(f"https://api.themoviedb.org/3/{path}?" + urllib.parse.urlencode({"api_key": k, **q}))


# ---------------------------------------------------------------- database
def find_show(db, name):
    return db["shows"].get(key(name))


def ensure_show(db, name, tmdb_id=None):
    s = db["shows"].setdefault(key(name), {"name": name, "seasons": {}})
    if tmdb_id:
        s["tmdb"] = tmdb_id
    return s


def put(season, ep, vid, title, secs, src):
    """Longest full-length video wins, so clips never replace an episode."""
    old = season["episodes"].get(str(ep))
    if old and old["yt"] != vid and old["secs"] >= secs:
        return
    season["episodes"][str(ep)] = {"yt": vid, "title": title, "secs": secs, "src": src}


def season_of(show, n, year=None, channel=None):
    s = show["seasons"].setdefault(str(n), {"episodes": {}})
    if year:
        s["year"] = year
    if channel:
        s["channel"] = channel
    return s


def good(title, badge):
    return not SKIP.search(title) and seconds(badge) >= MIN_SECONDS


def read_playlist(season, pid):
    fresh = {"episodes": {}}
    for vid, title, badge in youtube("VL" + pid, pages=4):
        ep = episode_no(title)
        if ep and good(title, badge):
            put(fresh, ep, vid, title, seconds(badge), pid)
    if not fresh["episodes"]:
        return 0
    keep = {e: v for e, v in season["episodes"].items() if v["src"] != pid}
    season["episodes"] = {**keep, **fresh["episodes"]}
    return len(fresh["episodes"])


def main():
    cfg = json.loads((ROOT / "config.json").read_text("utf8"))
    db = json.loads(DB.read_text("utf8")) if DB.exists() else {"shows": {}, "playlists": {}}
    log, errors = [], []
    if db.get("parser") != PARSER:
        db["parser"], db["read"] = PARSER, []
        for show in db["shows"].values():
            for season in show["seasons"].values():
                season["episodes"] = {e: v for e, v in season["episodes"].items() if v["src"] == "config"}

    def attempt(label, fn):
        try:
            return fn()
        except Exception as e:
            errors.append(f"{label}: {e}")

    for pid in cfg.get("ignore_playlists", []):
        k, n = db["playlists"].pop(pid, (None, None))
        if k in db["shows"]:
            db["shows"][k]["seasons"].pop(str(n), None)
    for c in cfg["shows"]:
        show = ensure_show(db, c["name"], c.get("tmdb"))
        for s in c["seasons"]:
            season = season_of(show, s["n"], s.get("year"))
            db["playlists"][s["playlist"]] = [key(c["name"]), s["n"]]
            for ep, vid in s.get("extra", {}).items():
                season["episodes"].setdefault(ep, {"yt": vid, "title": f"الحلقة {ep}", "secs": MIN_SECONDS, "src": "config"})

    by_hand = {(key(c["name"]), s["n"]) for c in cfg["shows"] for s in c["seasons"]}

    # New series playlists on the channels
    for cid, cname in cfg["channels"].items():
        for pid, title, _ in attempt(f"playlists {cname}", lambda: youtube(cid, "EglwbGF5bGlzdHPyBgQKAkIA")) or []:
            if pid in db["playlists"] or pid in cfg.get("ignore_playlists", []) or not pid.startswith("PL") or "مسلسل" not in title or SKIP.search(title):
                continue
            name, n = show_name(title)
            if len(key(name)) < 3:
                continue
            season = season_of(ensure_show(db, name), n or 1, year_of(title), cname)
            db["playlists"][pid] = [key(name), n or 1]
            log.append(f"new playlist: {name} ({n or 1})")

    # Episodes: recent seasons every time, older ones weekly
    weekly = NOW.weekday() == 6 and NOW.hour < 12
    for pid, (k, n) in db["playlists"].items():
        show = db["shows"].get(k)
        season = season_of(show, n)
        if season["episodes"] and season.get("year", 0) < NOW.year - 1 and not weekly and pid in db.get("read", []):
            continue
        got = attempt(f"playlist {show['name']} {n}", lambda: read_playlist(season, pid))
        if got:
            db["read"] = sorted({*db.get("read", []), pid})
        elif got == 0:
            log.append(f"no numbered episodes in playlist: {show['name']} {n}")

    # TMDB: Yemeni shows and their ids
    def yemeni():
        out, page = [], 1
        while True:
            r = tmdb("discover/tv", with_origin_country="YE", language="ar", sort_by="first_air_date.desc", page=page)
            out += r["results"]
            if page >= min(r["total_pages"], 25):
                return out
            page += 1
    listed = attempt("TMDB list", yemeni) or []
    by_name = {}
    for r in listed:
        for nm in {r.get("name"), r.get("original_name")}:
            by_name.setdefault(key(nm), r)

    # Newest uploads: catches episodes before they reach a playlist
    for cid, cname in cfg["channels"].items():
        for vid, title, badge in attempt(f"uploads {cname}", lambda: youtube("VLUU" + cid[2:])) or []:
            ep = episode_no(title)
            if not ep or not good(title, badge):
                continue
            name, n = show_name(title)
            show, hit = find_show(db, name), by_name.get(key(name))
            if not show:
                recent = hit and (hit.get("first_air_date") or "") >= str(NOW.date() - dt.timedelta(days=150))
                if len(key(name)) < 3 or not (re.match(r"\s*(?:ال)?مسلسل", title) or recent):
                    continue
                show = ensure_show(db, name, hit and hit["id"])
                log.append(f"new show: {name}")
            y = year_of(title)
            if not n:
                n = next((int(k) for k, s in show["seasons"].items() if y and s.get("year") == y), None) or \
                    (1 if len(show["seasons"]) < 2 else None)
            if n:
                season = season_of(show, n, channel=cname)
                # a season first seen in the newest uploads is this year's, even if the title doesn't say so
                if not season.get("year") and (key(show["name"]), n) not in by_hand:
                    season["year"] = y or NOW.year
                put(season, ep, vid, title, seconds(badge), "uploads")

    for s in db["shows"].values():
        hit = by_name.get(key(s["name"]))
        if hit and not s.get("tmdb"):
            s["tmdb"] = hit["id"]
            log.append(f"matched on TMDB: {s['name']}")
        if s.get("tmdb") and (not s.get("info") or weekly or max((v.get("year", 0) for v in s["seasons"].values()), default=0) >= NOW.year):
            d = attempt(f"TMDB {s['name']}", lambda: tmdb(f"tv/{s['tmdb']}", language="ar", append_to_response="external_ids"))
            if d:
                s["info"] = {"overview": d.get("overview"), "poster": d.get("poster_path"), "backdrop": d.get("backdrop_path"),
                             "first": d.get("first_air_date"), "genres": [g["name"] for g in d.get("genres", [])],
                             "imdb": (d.get("external_ids") or {}).get("imdb_id")}

    missing = [f"{r['name']} ({(r.get('first_air_date') or '?')[:4]})" for r in listed if not any(x.get("tmdb") == r["id"] and any(v["episodes"] for v in x["seasons"].values()) for x in db["shows"].values())]
    DB.parent.mkdir(exist_ok=True)
    DB.write_text(json.dumps(db, ensure_ascii=False, indent=1, sort_keys=True) + "\n", "utf8")
    build(db, cfg)
    report = {"shows": {s["name"]: {n: len(v["episodes"]) for n, v in sorted(s["seasons"].items())} for s in db["shows"].values()},
              "tmdb_listed": len(listed), "on_tmdb_without_video": missing, "log": log, "errors": errors}
    (ROOT / "data" / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", "utf8")
    print(json.dumps(report, ensure_ascii=False, indent=1))
    # every YouTube source failing is worth a red mark; existing links stay up
    return 1 if sum(e.startswith("playlist") for e in errors) > 20 else 0


# ---------------------------------------------------------------- add-on files
def build(db, cfg):
    files = {}

    def emit(path, obj):
        files[path + ".json"] = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))

    previews = []
    imdb_ids = []
    for k, s in db["shows"].items():
        seasons = {int(n): v for n, v in s["seasons"].items() if v["episodes"]}
        if not seasons:
            continue
        info = s.get("info") or {}
        main_id = f"tmdb:{s['tmdb']}" if s.get("tmdb") else "yemen:" + hashlib.sha1(k.encode()).hexdigest()[:10]
        ids = [main_id] + ([info["imdb"]] if info.get("imdb") else [])
        imdb_ids += ids[1:]
        years = [v["year"] for v in seasons.values() if v.get("year")]
        first_year = min(years + ([int(info["first"][:4])] if info.get("first") else []), default=None)
        last_year = max(years, default=first_year or 0)
        newest = seasons[max(seasons)]["episodes"]
        thumb = f"https://i.ytimg.com/vi/{newest[min(newest, key=int)]['yt']}/hqdefault.jpg"
        img = "https://image.tmdb.org/t/p/"
        base = {"id": main_id, "type": "series", "name": s["name"],
                "poster": f"{img}w500{info['poster']}" if info.get("poster") else thumb,
                "posterShape": "poster", "description": info.get("overview") or f"مسلسل يمني. الحلقات من القنوات الرسمية على يوتيوب.",
                **({"releaseInfo": str(first_year) if first_year == last_year else f"{first_year}-{last_year}"} if first_year else {}),
                **({"genres": info["genres"]} if info.get("genres") else {})}
        previews.append((last_year, sum(len(v["episodes"]) for v in seasons.values()), base))
        for i in ids:
            videos = []
            for n, v in sorted(seasons.items()):
                for e, x in sorted(v["episodes"].items(), key=lambda p: int(p[0])):
                    vid = f"{i}:{n}:{e}"
                    y = v.get("year") or first_year or 2020
                    videos.append({"id": vid, "title": f"الحلقة {e}", "season": n, "episode": int(e),
                                   "released": f"{y}-01-01T12:00:00.000Z",
                                   "thumbnail": f"https://i.ytimg.com/vi/{x['yt']}/hqdefault.jpg"})
                    mins = x["secs"] // 60
                    desc = x["title"] + (f"\n{mins} دقيقة" if x["src"] != "config" else "") + f"\n{v.get('channel') or 'يوتيوب'}"
                    emit(f"stream/series/{vid}", {"streams": [
                        {"name": "YouTube", "description": desc, "title": desc, "ytId": x["yt"], "behaviorHints": {"bingeGroup": "yemen-youtube"}}]})
            # Samsung and LG apps can't play ytId streams, but their trailer player can play any YouTube video
            trailers = [{"type": "Episode", "source": x["yt"], "ytId": x["yt"], "title": title, "name": title, "thumbnail": f"https://i.ytimg.com/vi/{x['yt']}/hqdefault.jpg"}
                        for n, v in sorted(seasons.items(), reverse=True) for e, x in sorted(v["episodes"].items(), key=lambda p: int(p[0]))
                        for title in [f"الحلقة {e}" if len(seasons) == 1 else f"الموسم {n} · الحلقة {e}"]]
            emit(f"meta/series/{i}", {"meta": {**base, "id": i, "background": f"{img}w1280{info['backdrop']}" if info.get("backdrop") else thumb,
                                               "country": "Yemen", "videos": videos, "trailers": trailers,
                                               "trailerStreams": [{"title": t["title"], "name": t["title"], "ytId": t["ytId"]} for t in trailers]}})
    previews.sort(key=lambda p: (-p[0], -p[1]))
    latest = previews[0][0] if previews else 0
    emit("catalog/series/yemen-latest", {"metas": [p[2] for p in previews if p[0] == latest]})
    emit("catalog/series/yemen-all", {"metas": [p[2] for p in previews]})
    import movies  # here, because movies.py and kids.py import this file
    extra = movies.build(emit)
    prefixes = ["yemen:", "tmdb:"] + sorted(imdb_ids)
    emit("manifest", {
        "id": "com.mjcoding99.yemenshows", "version": "1.6.0", "name": "Yemen Shows",
        "description": "Yemeni series, linked to the episodes their channels publish on YouTube.",
        "logo": "https://flagcdn.com/w320/ye.png", "types": ["series", "movie"],
        "resources": ["catalog", {"name": "meta", "types": ["series"], "idPrefixes": prefixes},
                      {"name": "stream", "types": ["series"], "idPrefixes": prefixes}],
        "catalogs": [{"type": "series", "id": "yemen-latest", "name": "Yemeni Ramadan"},
                     {"type": "series", "id": "yemen-all", "name": "Yemeni Shows"},
                     # Help Me Choose's questions (ask.py): listed here because this add-on is first, so they top the Search results
                     *({"type": t, "id": "ask", "name": "Help Me Choose", "extra": [{"name": "search", "isRequired": True}],
                        "extraSupported": ["search"], "extraRequired": ["search"]} for t in ("movie", "series")), *extra],
        "behaviorHints": {"configurable": False}})
    files[".nojekyll"] = ""
    files["index.html"] = ("<!doctype html><meta charset=utf-8><title>Yemen Shows</title><body style='font:16px system-ui;max-width:40em;margin:3em auto'>"
                           f"<h1>Yemen Shows</h1><p>Add this address in Nuvio:</p><code>{cfg['base_url']}/manifest.json</code>")
    if len(files) < 20 and (DOCS / "manifest.json").exists():
        return
    for old in [p for p in DOCS.rglob("*") if p.is_file() and p.relative_to(DOCS).parts[0] not in ("pick", "kids", "tiles") and p.parent.name != "ask" and str(p.relative_to(DOCS)) not in files]:
        old.unlink()
    for rel, text in files.items():
        p = DOCS / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists() or p.read_text("utf8") != text:
            p.write_text(text, "utf8")


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Builds "Kids": YouTube channels made for children (Arabic and English) and age-rated movies and shows.

Nothing gets in by keyword: channels are listed by hand, and movies and shows must carry a US
children's rating on TMDB. Search only finds titles that passed the same checks: every answer is a file made here.
"""
import datetime as dt, json, re, sys, unicodedata
from concurrent.futures import ThreadPoolExecutor

import update as u
from pick import write

OUT, DB = u.DOCS / "kids", u.ROOT / "data" / "kids.json"
IMG, VERSION = "https://image.tmdb.org/t/p/", 6
# slug: (channel id, name, about)
ARABIC = {
    "kalamkids": ("UCdr_45nR1o2P4ycckLh1xOQ", "Kalam Kids", "تعلم الكلام بالعربي للصغار"),
    "belarabi": ("UCKXgG9_UMJrIR3L0_Cjva3Q", "Kids bel Arabi", "تعليم النطق للأطفال"),
    "zakaria": ("UCtlcIZVBdFPSAtCoNZsTusg", "تعلم مع زكريا", "حروف وأرقام وألوان"),
    "toyor": ("UCozAuGJZ5MPoijz8IE_1Gtw", "طيور الجنة", "أناشيد وأغاني للأطفال"),
    "toyorbaby": ("UCHAbNxkU837UAkZ-OPtdUUw", "طيور بيبي", "أغاني كرتون للصغار"),
    "adam": ("UC2mcPN2YDX31oaLnfZScx_g", "آدم ومشمش", "أغاني تعليمية بالعربية الفصحى"),
    "ahlansimsim": ("UC48pfslXOUx-PZTLQxZjS4g", "أهلا سمسم", "شارع سمسم بالعربي"),
    "cocomelon-ar": ("UCpcZREaNdYfSzpbQmo3IiZA", "كوكوميلون بالعربي", "أغاني للأطفال"),
    "peppa-ar": ("UCdj8zNhAGnSjM8nBM07XRJw", "بيبا بيج بالعربي", "مغامرات بيبا وعائلتها"),
    "masha-ar": ("UCpm9UA5N0Y9Kv1FJNtnNlJA", "ماشا والدب", "مغامرات ماشا بالعربي"),
    "osratouna": ("UCWIdqSQekeGmUWlSFeCiEnA", "قناة أسرتنا", "أغاني ورسوم للأطفال"),
    "karameesh": ("UCZ7V5FSAdPkRjPf64pPx9-Q", "كراميش", "أناشيد للأطفال"),
    "luna": ("UCTp6f61AxWIn3Ugj9bsY1Pw", "لونا", "أغاني كرتون للصغار"),
    "blippi-ar": ("UCu7WS26vJdvMwHajtXoijSQ", "بليبي بالعربي", "يستكشف ويتعلم"),
    "pocoyo-ar": ("UCMBAwg9aNrF8mKqiDnLL4Kg", "بوكويو", "بوكويو وأصدقاؤه"),
    "majid": ("UCrvTAKeiHkB-ZTKxVBtk48A", "ماجد", "كرتون ماجد"),
    "jad": ("UCZB2j3NJnZPTVnQqW0paFiA", "جاد وليلى", "كرتون لبناني للصغار"),
    "bluey-ar": ("UCm0El674XYsAp0nAB2pHrRg", "بلوي بالعربي", "مغامرات بلوي وعائلتها"),
    "pawpatrol-ar": ("UC5ruI1MG8tQS0mvVBdzX-9w", "باو باترول بالعربي", "دوريات المخلب"),
    "fixies-ar": ("UCAfwGn6Xq-TscvdChnPrktQ", "ذا فيكسيز بالعربي", "كيف تعمل الأشياء"),
    "huroof": ("UCvr9YT7AwMTxKDqou3e_OUQ", "زاد الحروف", "تعليم الحروف والقراءة")}
ISLAMIC = {
    "omarhana-ar": ("UCr3XqrfFHRy25Dcrm7RVD0w", "عمر وهناء", "أناشيد ورسوم إسلامية"),
    "omarhana": ("UC178EmfQAV3OT-UpuO6WUMg", "Omar & Hana (English)", "Islamic songs and cartoons in English"),
    "zaky": ("UC5vfWTTPnKdFp-8s0KbqJhw", "Zaky and Friends", "One4kids: Islamic cartoons and songs in English"),
    "dawood": ("UClzEuix0DYhYTAgb1_kONpQ", "قناة داوود", "تعليم القرآن والحروف للأطفال"),
    "hudhud": ("UC6IHxUdmpNoFQJkJRA77UpA", "هدهد", "أناشيد للأطفال"),
    "yehia": ("UCqoYwemiLyHtlupuEa2lWLg", "مغامرات يحيى وكنوز", "كرتون عن التاريخ والقيم"),
    "muallim": ("UCsciiPEQCUN-uos-crZAsPg", "المصحف المعلم", "حفظ قصار السور للأطفال")}
ENGLISH = {
    "msrachel": ("UCG2CL6EUjG8TVT1Tpl9nJdg", "Ms Rachel", "First words, songs and learning for babies and toddlers"),
    "cocomelon": ("UCbCmjCuTUZos6Inko4u57UQ", "CoComelon", "Nursery rhymes and sing-alongs"),
    "supersimple": ("UCLsooMJoIpl_7ux2jvdPB-Q", "Super Simple Songs", "Calm, simple songs"),
    "sesame": ("UCoookXUzPciGrEZEXmh4Jjg", "Sesame Street", "Elmo, Cookie Monster and friends"),
    "bluey": ("UCVzLLZkDuFGAE2BGdBuBNBg", "Bluey", "Bluey, Bingo and the family"),
    "peppa": ("UCAOtE1V7Ots4DjM8JLlrYgg", "Peppa Pig", "Peppa and her family"),
    "heybear": ("UCtf9cFBJkHVAf2qMqF01xYg", "Hey Bear Sensory", "Bright shapes and music for babies"),
    "pocoyo": ("UC34mvxbzl-tk5AXpFaQksWg", "Pocoyo", "Pocoyo and his friends"),
    "numberblocks": ("UCPlwvN0w4qFSP1FllALB92w", "Numberblocks", "Learn to count"),
    "alphablocks": ("UC_qs3c0ehDvZkbiEbOj6Drg", "Alphablocks", "Learn letters and sounds"),
    "blippi": ("UC5PYHgAzJ1wLEidB58SK6Xw", "Blippi", "Explore and learn"),
    "littlebabybum": ("UCKAqou7V9FAWXpZd9xtOg3Q", "Little Baby Bum", "Nursery rhymes"),
    "masha": ("UCu59yAFE8fM0sVNTipR4edw", "Masha and the Bear", "Masha's adventures"),
    "pbskids": ("UCrNnk0wFBnCS1awGjq_ijGQ", "PBS KIDS", "Daniel Tiger, Elmo and other learning shows"),
    "george": ("UCu7IDy0y-ZA0qaG51wrQY6w", "Curious George", "A curious little monkey"),
    "pawpatrol": ("UCSVSJ1OCSv5ClFgKFTHIDew", "PAW Patrol", "Rescue pups"),
    "thomas": ("UC0qrcKuayvbMtPj-WXNFylA", "Thomas & Friends", "Trains on Sodor")}
# Playlists the channels made themselves. slug: (name, about, playlists)
BEDTIME = {
    "sleep-adam": ("تهويدات آدم ومشمش", "أغاني هادئة قبل النوم", ["PLrSBSFHjB6e38VAmwnZVy9xMp80vW0NR9"]),
    "sleep-pocoyo-ar": ("حواديت بوكويو قبل النوم", "قصص هادئة بالعربي", ["PLM-3NKff82OBpxelflipQLTLbkcM617S-", "PLM-3NKff82OCjXZjp3T_CwK7F9XC4WO4P"]),
    "sleep-quran": ("قصار السور قبل النوم", "المصحف المعلم للأطفال", ["UULPsciiPEQCUN-uos-crZAsPg"]),
    "sleep-supersimple": ("Super Simple Lullabies", "Calm songs for falling asleep", ["PLdkj6XH8GYPTOoIkfvhzIoaYccAhxB-Lf", "PLdkj6XH8GYPQjrlk0Jwr2QtmBNOFSl6sG"]),
    "sleep-cocomelon": ("CoComelon Bedtime", "Sleepy songs and winding down", ["PLT1rvk7Trkw4xhf8RoM8uVgfeVOLx2mzO", "PLT1rvk7Trkw61XTxvuIJW3DJxg70is1G6"]),
    "sleep-heybear": ("Hey Bear Bedtime", "Slow shapes and soft music for babies", ["PLNT83Pmw8EuLQ_rH2buFSBBLCvIGoZMNV", "PLNT83Pmw8EuJt36S1wUiT-EdbQzVyGgNn"]),
    "sleep-littlebabybum": ("Little Baby Bum Sleepy Time", "Lullabies", ["PL0VE_cI7-AYTinPK76z-C97SlltQ-fl6G", "PL0VE_cI7-AYT7C1qLO6BXxQif985XMY62"]),
    "sleep-bluey": ("Bluey Bedtime Stories", "Storytime with the Heelers", ["PLbtUQWldWkKgtpjTES3tXrANadccjASxh"]),
    "sleep-sesame": ("Goodnight, World!", "Sesame Street's bedtime podcast", ["PL8TioFHubWFuXGttoMKHqAfw4Z1HoXCRg"]),
    "sleep-numberblocks": ("Numberblocks Bedtime Stories", "Bedtime stories", ["PL9swKX1PviEpFlFL9RrW1jRxn0j33n8BX"])}
RAMADAN = {
    "ramadan-omarhana": ("Omar & Hana Ramadan (English)", "Ramadan songs and stories", ["PLw37Cz21Cob3Rn9iqlmc44fHL2SAz4i7C", "PLw37Cz21Cob3d-3c8FFCowdcPdgQtMuGY"]),
    "ramadan-ahlansimsim": ("رمضان مع أهلا سمسم", "ليالي رمضان في حي أهلا سمسم", ["PLc4t1-K0nthtHQJRUTVVgfzTMyng-FPS0", "PLc4t1-K0nthvxQ14Hac6V_UJYvEE3yk_2"]),
    "ramadan-adam": ("رمضان مع آدم ومشمش", "قصص رمضان بالفصحى", ["PLrSBSFHjB6e1U0eM_Q6XxoMzFUiMU7wFN"]),
    "ramadan-toyor": ("رمضانيات طيور الجنة", "أناشيد رمضان", ["PLSFPRCYhKyLkj9Gb2KlPG23pDTUQb9w1P", "PLSFPRCYhKyLlrZNNdhMwToG6BKdu1v77y", "PLSFPRCYhKyLms9X7pXgLeA_rZnDN81qmw"]),
    "ramadan-belarabi": ("رمضان مع Kids bel Arabi", "رمضان للصغار", ["PLoLve4OWGe757HzAKFrqnphOeyKHdxaAP"]),
    "ramadan-karameesh": ("رمضان كراميش", "أناشيد رمضان", ["PLx5rBXTJ-_zoMnU5SeYn6HNa3h9u1s9Rz"]),
    "ramadan-zaky": ("Ramadan with Zaky", "Ramadan reminders in English", ["PLVhRNB9aLU4ip4uRr02mACvZckz45eVuI", "PL57B7C8C7309D11C2"])}
LONG = 15 * 60  # the Samsung app stops after every video, so the long ones come first
HAND = json.loads((u.ROOT / "data" / "kids_arabic.json").read_text("utf8"))
# Live channels: cards only. The ids belong to the live TV add-on already in this household's setup, which answers for them.
LIVE = json.loads((u.ROOT / "data" / "kids_live.json").read_text("utf8"))
SKIP = re.compile(r"trailer|teaser|unboxing|🔴|\blive\b|24/7|بث مباشر|halloween|scary|horror|zombie|هالوين|رعب|مخيف", re.I)

# Rated for children, but spooky, violent or not clearly for kids
LEAVE_OUT = {"ParaNorman", "Coraline", "The Boxtrolls", "Kubo and the Two Strings", "Guillermo del Toro's Pinocchio", "Gremlins", "The Witches", "Return to Oz", "Watership Down", "Labyrinth", "Hocus Pocus", "Casper", "Monster House",
             "The Nightmare Before Christmas", "Frankenweenie", "The Black Cauldron", "A Christmas Carol", "Diary of a Wimpy Kid", "Rango", "Hotel Transylvania",
             "The Hunchback of Notre Dame", "The Hunchback of Notre Dame II", "Aaahh!!! Real Monsters", "Coyote vs. Acme", "All Dogs Go to Heaven", "Mars Needs Moms",
             "Transformers: Animated", "James and the Giant Peach", "Atlantis: The Lost Empire", "Rise of the Guardians", "Lightyear", "Fantastic Mr. Fox",
             "قطعة 13", "إبن الشركة", "ممكن لحظة", "Farhat The Black Skorpion", "تونس 2050", "شديد وتمام", "الأزهر"}


def videos(uploads, limit, lang, keep=None, longest=3 * 3600):
    found = [v for v in u.youtube("VL" + uploads, pages=3, lang=lang) if 90 <= u.seconds(v[2]) <= longest and not SKIP.search(v[1]) and (not keep or keep(v))]
    return sorted(found[:limit * 2], key=lambda v: u.seconds(v[2]) < LONG)[:limit]


def channel(slug, cid, old, lang=None, **how):
    """Most watched first, then the newest. UULP and UULF are YouTube's own lists without Shorts."""
    out = {}
    for season, prefix, n in (("1", "UULP", 50), ("2", "UULF", 30)):
        try:
            got = videos(prefix + cid[2:], n, lang or (("ar", "YE") if slug not in ENGLISH and slug not in ("omarhana", "zaky") else ("en", "US")), **how)
        except Exception as e:
            print(slug, prefix, e)
            got = []
        out[season] = got or old.get("videos", {}).get(season, [])
    logo = old.get("logo")
    if not logo:
        page = json.dumps(u.http("https://www.youtube.com/youtubei/v1/browse?prettyPrint=false", {
            "browseId": cid, "context": {"client": {"clientName": "WEB", "clientVersion": f"2.{u.NOW:%Y%m%d}.00.00", "hl": "en", "gl": "US"}}}))
        m = re.search(r'https://yt3\.(?:googleusercontent|ggpht)\.com/[\w/-]+(?==s\d+-c)', page)
        logo = m and m.group(0) + "=s600-c-k-c0x00ffffff-no-rj"
    return {"videos": out, "logo": logo}


def playlists(slug, pids, old):
    """One list out of a channel's own playlists, long videos first."""
    found = {}
    for pid in pids:
        try:
            found |= {v[0]: v for v in videos(pid, 60, ("ar", "YE") if re.search(r"[\u0600-\u06ff]", {**BEDTIME, **RAMADAN}[slug][0]) else ("en", "US"))}
        except Exception as e:
            print(slug, pid, e)
    return {"videos": {"1": sorted(found.values(), key=lambda v: u.seconds(v[2]) < LONG)[:60] or old.get("videos", {}).get("1", [])}}


def dubbed(kind, allowed):
    """Arabic-dubbed titles, as ids collected once by hand, that also carry a US children's rating."""
    def number(i):
        if i.startswith("tmdb:"):
            return int(i[5:])
        try:
            return next((x["id"] for x in u.tmdb(f"find/{i}", external_source="imdb_id")[f"{kind}_results"]), None)
        except Exception:
            return None
    with ThreadPoolExecutor(8) as ex:
        ids = [i for i in ex.map(number, HAND[kind]) if i]
    fit = lambda d: rated(d, allowed) and {16, 10751, 10762} & {g["id"] for g in d["genres"]} and not {27, 80} & {g["id"] for g in d["genres"]} and d["vote_count"] >= 15
    return titles(kind, 0, lambda d: fit(d) and d.get("poster_path"), "ar", ids=ids)[:150]


def titles(kind, pages, ok, lang="en-US", ids=(), **q):
    """TMDB titles that pass `ok(details)`."""
    ids = list(ids)
    for page in range(1, pages + 1):
        r = u.tmdb(f"discover/{kind}", page=page, language=lang, include_adult="false", sort_by="popularity.desc", **q)
        ids += [x["id"] for x in r["results"] if x.get("poster_path")]
        if page >= r["total_pages"]:
            break

    def one(i):
        try:
            return u.tmdb(f"{kind}/{i}", language=lang, append_to_response="external_ids," + ("release_dates" if kind == "movie" else "content_ratings"))
        except Exception:
            return None
    with ThreadPoolExecutor(8) as ex:
        found = [d for d in ex.map(one, dict.fromkeys(ids)) if d and ok(d) and not LEAVE_OUT & {d.get(k) for k in ("title", "name", "original_title", "original_name")}]
    if not pages:
        found.sort(key=lambda d: -d["popularity"])
    return [{"id": (d.get("external_ids") or {}).get("imdb_id") or f"tmdb:{d['id']}", "type": "movie" if kind == "movie" else "series",
             "name": d.get("title") or d.get("name"), "poster": f"{IMG}w500{d['poster_path']}", "posterShape": "poster",
             "releaseInfo": (d.get("release_date") or d.get("first_air_date") or "")[:4], "description": d.get("overview") or "",
             "genres": [g["name"] for g in d["genres"]],
             "aka": sorted({d.get(k) for k in ("original_title", "original_name") if d.get(k)})} for d in found]


def rated(d, allowed):
    if "release_dates" in d:
        r = {x["certification"] for c in d["release_dates"]["results"] if c["iso_3166_1"] == "US" for x in c["release_dates"] if x["certification"]}
    else:
        r = {c["rating"] for c in d["content_ratings"]["results"] if c["iso_3166_1"] == "US" and c["rating"]}
    return bool(r) and r <= set(allowed)


def lists():
    today = str(u.NOW.date() - dt.timedelta(days=60))
    movie = {"certification_country": "US", "primary_release_date.lte": today}
    genre = lambda d: {g["id"] for g in d["genres"]}
    g, pg = lambda d: rated(d, ["G"]), lambda d: rated(d, ["G", "PG"])
    return {
        "movies-dubbed": dubbed("movie", ["G", "PG"]),
        "shows-dubbed": dubbed("tv", ["TV-Y", "TV-G"]),
        "islamic": HAND["islamic"],
        "movies-little": titles("movie", 5, g, with_genres="16", certification="G", with_original_language="en", **{"vote_count.gte": 150}, **movie),
        "shows-little": titles("tv", 8, lambda d: rated(d, ["TV-Y"]), with_genres="10762", with_original_language="en", **{"vote_count.gte": 8}),
        "movies-disney": titles("movie", 5, pg, with_genres="16", with_companies="2|3|6125", **{"certification.lte": "PG", "vote_count.gte": 300}, **movie),
        "movies-family": titles("movie", 5, lambda d: pg(d) and not genre(d) & {27, 53, 80, 10749, 10752}, with_genres="16,10751", with_original_language="en",
                                **{"certification.lte": "PG", "vote_count.gte": 500, "vote_average.gte": 6.3}, **movie),
        "shows-family": titles("tv", 8, lambda d: rated(d, ["TV-Y", "TV-G"]) and 16 in genre(d), with_genres="16,10751", with_original_language="en", **{"vote_count.gte": 30}),
        # not shown as rows, only found by searching
        "find-movies": titles("movie", 30, lambda d: pg(d) and 10751 in genre(d) and not genre(d) & {27, 53, 80, 10749, 10752}, with_genres="10751", **{"certification.lte": "PG", "vote_count.gte": 120, **movie}),
        "find-shows": titles("tv", 20, lambda d: rated(d, ["TV-Y", "TV-G"]) and genre(d) & {16, 10751, 10762}, with_genres="16|10751|10762", **{"vote_count.gte": 10}),
        "shows-arabic": titles("tv", 3, lambda d: {10762, 16} & genre(d) and not genre(d) & {80, 9648, 10768} and not rated(d, ["TV-14", "TV-MA"]), "ar",
                               with_genres="10762", with_original_language="ar")}


ROWS = [("series", "ramadan", "رمضان · Ramadan"), ("series", "channels-ar", "قنوات الأطفال"), ("tv", "live-ar", "بث مباشر · Live Arabic TV"), ("tv", "live-en", "Live Kids TV"), ("series", "channels-islamic", "قنوات إسلامية · Islamic Channels"), ("series", "channels-en", "Kids Channels"), ("series", "bedtime", "وقت النوم · Bedtime"), ("series", "shows-little", "Little Ones Shows"),
        ("movie", "movies-dubbed", "أفلام مدبلجة بالعربي"),
        ("movie", "movies-little", "Little Ones Movies"), ("series", "shows-dubbed", "كرتون مدبلج بالعربي"), ("series", "islamic", "كرتون إسلامي"),
        ("series", "shows-arabic", "كرتون عربي"), ("movie", "movies-disney", "Disney and Pixar"),
        ("series", "shows-family", "Cartoons"), ("movie", "movies-family", "Family Movies")]


def show(emit, i, name, about, ch, names):
    """Writes one show made of YouTube videos and returns its card."""
    seasons, eps, trailers = ch.get("videos", {}), [], []
    if not any(seasons.values()):
        return None
    first = next(v[0][0] for v in seasons.values() if v)
    base = {"id": i, "type": "series", "name": name, "description": about, "posterShape": "square" if ch.get("logo") else "landscape",
            "poster": ch.get("logo") or f"https://i.ytimg.com/vi/{first}/hqdefault.jpg"}
    for n, vids in sorted(seasons.items()):
        for e, (yt, title, _) in enumerate(vids, 1):
            thumb = f"https://i.ytimg.com/vi/{yt}/hqdefault.jpg"
            # the video is part of the id, so a resume point stays with it when the order changes
            vid = f"{i}:{yt}:{n}"
            eps.append({"id": vid, "title": title, "season": int(n), "episode": e, "released": "2020-01-01T12:00:00.000Z", "thumbnail": thumb})
            emit(f"stream/series/{vid}", {"streams": [{"name": "YouTube", "title": title, "description": title, "ytId": yt, "behaviorHints": {"bingeGroup": i}}]})
            if yt not in {t["ytId"] for t in trailers}:
                trailers.append({"type": names[int(n) - 1], "source": yt, "ytId": yt, "title": title, "name": title, "thumbnail": thumb})
    emit(f"meta/series/{i}", {"meta": {**base, "background": f"https://i.ytimg.com/vi/{first}/maxresdefault.jpg", "videos": eps, "trailers": trailers,
                                       "trailerStreams": [{"title": t["title"], "name": t["title"], "ytId": t["ytId"]} for t in trailers]}})
    return base


def spellings(name):
    """The ways somebody may type a title: without accents or punctuation, and without the Arabic article."""
    flat = "".join(c for c in unicodedata.normalize("NFKD", name) if not unicodedata.combining(c))
    flat = flat.translate(str.maketrans("أإآٱىة", "ااااية".replace("ة", "ه")))
    out = {name, flat}
    for n in (name, flat):
        out |= {re.sub(r"[^\w\s]", "", n), re.sub(r"[^\w\s]", " ", n)}
    return {re.sub(r"\s+", " ", n).strip().lower() for n in out}


def find(cards):
    """{typed text: cards}, for every beginning of a title or of a word in it."""
    hits = {}
    for rank, (card, names) in enumerate(cards):
        for name in {s for n in names for s in spellings(n)}:
            words = name.split()
            for i in range(len(words)):
                for tail in {" ".join(words[i:]), re.sub(r"^ال(?=\w{3})", "", " ".join(words[i:]))}:
                    for l in range(2, min(len(tail), 60) + 1):
                        if l <= 12 or i == 0 and (l <= 20 or l == len(tail) or tail[l] == " "):
                            score = (i > 0, rank)
                            at = hits.setdefault(tail[:l].strip(), {})
                            at[card["id"]] = min(at.get(card["id"], ((9,), None)), (score, card), key=lambda x: x[0])
    return {q: [c for _, c in sorted(v.values(), key=lambda x: x[0])[:24]] for q, v in hits.items() if len(q) > 1}


def ramadan_near():
    """From six weeks before Ramadan until a week after it."""
    from movies import RAMADAN as dates
    d = lambda s, n: str(dt.date.fromisoformat(s) + dt.timedelta(days=n))
    return any(d(a, -42) <= str(u.NOW.date()) <= d(b, 7) for a, b in dates.values())


def build(db):
    files, rows = {}, {**db["lists"], **LIVE}

    def emit(path, obj):
        files[path + ".json"] = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))

    ar, en = ("الأكثر مشاهدة", "الجديد"), ("Most watched", "New")
    for row, group, names in (("ramadan", RAMADAN if ramadan_near() else {}, ("رمضان",)), ("channels-ar", ARABIC, ar), ("channels-islamic", ISLAMIC, ar),
                              ("channels-en", ENGLISH, en), ("bedtime", BEDTIME, ("Bedtime",))):
        cards = [show(emit, f"kids:{slug}", x[-2] if row not in ("ramadan", "bedtime") else x[0], x[-1] if row not in ("ramadan", "bedtime") else x[1],
                      db["channels"].get(slug) or {}, names) for slug, x in group.items()]
        rows[row] = [c for c in cards if c]
    have = [r for r in ROWS if rows.get(r[1])]
    for kind, cid, _ in have:
        emit(f"catalog/{kind}/{cid}", {"metas": [{k: v for k, v in t.items() if k != "aka"} for t in rows[cid]]})
    extra = [("series", "find-shows"), ("movie", "find-movies")]
    answers = {}
    for kind in ("movie", "series"):
        found = {}
        for k, c in [(k, c) for k, c, _ in have] + extra:
            for t in rows.get(c, []) if k == kind or k == "tv" and kind == "series" else []:
                card = {x: t[x] for x in ("id", "type", "name", "poster", "posterShape", "releaseInfo") if t.get(x)}
                found.setdefault(t["id"], (card, set()))[1].update({t["name"], *t.get("aka", [])})
        for q, cards in find(list(found.values())).items():
            for typed in {q, q[0].upper() + q[1:], " ".join(w[0].upper() + w[1:] for w in q.split(" ") if w)}:
                if "/" not in typed:
                    answers.setdefault(typed, {})[kind] = cards
    # an empty answer where only the other kind has one: Nuvio shows an error box for a missing file
    for typed, kinds in answers.items():
        for kind in ("movie", "series"):
            emit(f"catalog/{kind}/find/search={typed}", {"metas": kinds.get(kind, [])})
    res = [{"name": n, "types": ["series"], "idPrefixes": ["kids:"]} for n in ("meta", "stream")]
    emit("manifest", {"id": "com.mjcoding99.kids", "version": "1.5.0", "name": "Kids", "description": "Arabic and English channels, cartoons and movies for children.",
                      "logo": "https://cdn.jsdelivr.net/gh/twitter/twemoji@14.0.2/assets/72x72/1f9f8.png", "types": ["series", "movie", "tv"],
                      "resources": ["catalog", *res], "catalogs": [*({"type": k, "id": c, "name": n} for k, c, n in have),
                                                              *({"type": t, "id": "find", "name": "Kids", "extra": [{"name": "search", "isRequired": True}],
                                                                 "extraSupported": ["search"], "extraRequired": ["search"]} for t in ("series", "movie"))]})
    write(OUT, files, "**/*.json")
    return {c: len(rows[c]) for _, c, _ in have}


def main():
    db = json.loads(DB.read_text("utf8")) if DB.exists() else {}
    today = str(u.NOW.date())
    if db.get("version") != VERSION:
        db = {"version": VERSION, "channels": db.get("channels", {}), "lists": db.get("lists", {}), "listed": db.get("listed")}
    if db.get("day") != today:
        for slug, (cid, *_) in {**ARABIC, **ISLAMIC, **ENGLISH}.items():
            try:
                db["channels"][slug] = channel(slug, cid, db["channels"].get(slug, {}))
            except Exception as e:
                print("kept", slug, e)
        for slug, (_, _, pids) in {**BEDTIME, **RAMADAN}.items():
            db["channels"][slug] = playlists(slug, pids, db["channels"].get(slug, {}))
        db["day"] = today
    if "find-movies" not in db["lists"] or u.NOW.weekday() == 0 and db.get("listed") != today:
        try:
            db["lists"], db["listed"] = lists(), today
        except Exception as e:
            print("kept the old lists:", e)
    DB.write_text(json.dumps(db, ensure_ascii=False, separators=(",", ":")) + "\n", "utf8")
    print("KIDS", build(db))
    for k, v in db["lists"].items():
        print("KIDS", k, [t["name"] for t in v])
    for k, v in db["channels"].items():
        print("KIDS", k, bool(v.get("logo")), {n: len(x) for n, x in v["videos"].items()}, [x[1][:45] + " " + str(x[2]) for x in v["videos"]["1"][:4]])


if __name__ == "__main__":
    sys.exit(main())

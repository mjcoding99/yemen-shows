#!/usr/bin/env python3
"""Movie series, movie nights, Arabic classics, award winners and Ramadan rows for the Yemen Shows add-on.

This only fills data/movies.json; update.py turns it into add-on files. Every row is one catalog whose
"genre" filter is required: Nuvio keeps those off Home but offers them in folders and in Discover.
"""
import datetime as dt, json, random, re, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

import kids
import update as u

DB, VERSION, MORE = u.ROOT / "data" / "movies.json", 1, 60
TODAY = u.NOW.date()
EXPLICIT = re.compile(r"^(Fifty Shades|American Pie|Nymphomaniac|Kids$|Blue Is the Warmest|Blue Velvet|sex, lies|Wild at Heart|Basic Instinct|After [WE]|عصفور السطح)")
OUT_NOW = str(TODAY - dt.timedelta(days=30))  # a film needs a few weeks before it has links
ARABIC = re.compile(r"[\u0600-\u06ff]")

# name: TMDB collections, plus films TMDB keeps outside them
SERIES = {
    "Fast and Furious": ([9485], [384018]), "Mission Impossible": ([87359], []), "John Wick": ([404609], [541671]), "James Bond": ([645], []),
    "Bourne": ([31562], []), "Die Hard": ([1570], []), "Rush Hour": ([90863], []), "Bad Boys": ([14890], []), "Taken": ([135483], []),
    "The Equalizer": ([523855], []), "Marvel": ([], []), "The Dark Knight": ([263], []), "Spider-Man": ([556, 125574, 531241], []),
    "Spider-Verse": ([573436], []), "X-Men": ([748, 453993], []), "Harry Potter": ([1241], []), "Lord of the Rings": ([119, 121938], []),
    "Star Wars": ([10], [330459, 348350, 1228710]), "Jurassic Park": ([328], []), "Planet of the Apes": ([173710], []), "The Matrix": ([2344], []),
    "Dune": ([726871], []), "Pirates of the Caribbean": ([295], []), "The Hunger Games": ([131635, 1701563], []), "Ocean's": ([304], []),
    "Now You See Me": ([382685], []), "The Godfather": ([230], []), "Knives Out": ([722971], []), "Rocky and Creed": ([1575, 553717], []),
    "ولاد رزق": ([629064], [362739, 620371, 629040]), "الفيل الأزرق": ([599668], [289510, 599672]), "الجزيرة": ([466185], [58476, 300810]),
    "عمر وسلمى": ([], [57405, 57407, 103427]),
    "Toy Story": ([10194], []), "Shrek": ([2150], []), "Ice Age": ([8354], []), "Despicable Me and Minions": ([86066, 544669], []),
    "How to Train Your Dragon": ([89137], []), "Kung Fu Panda": ([77816], []), "Cars": ([87118], []), "Home Alone": ([9888], []),
    "The Terminator": ([528], []), "Avatar": ([87096], []), "Indiana Jones": ([84], []), "Back to the Future": ([264], []), "Transformers": ([8650], [])}
# TV shows that belong to a series; Marvel's come from TMDB by themselves
SHOWS = {
    "Star Wars": [("The Mandalorian", 2019), ("The Book of Boba Fett", 2021), ("Obi-Wan Kenobi", 2022), ("Andor", 2022), ("Ahsoka", 2023), ("The Acolyte", 2024), ("Star Wars: Skeleton Crew", 2024),
                  ("Star Wars: The Clone Wars", 2008), ("Star Wars Rebels", 2014), ("Star Wars: The Bad Batch", 2021), ("Star Wars: Visions", 2021), ("Star Wars: Tales of the Jedi", 2022)],
    "Lord of the Rings": [("The Lord of the Rings: The Rings of Power", 2022)], "John Wick": [("The Continental: From the World of John Wick", 2023)], "Dune": [("Dune: Prophecy", 2024)],
    "Harry Potter": [("Harry Potter", 2026), ("Harry Potter", 2027)], "Jurassic Park": [("Jurassic World Camp Cretaceous", 2020), ("Jurassic World: Chaos Theory", 2024)], "Fast and Furious": [("Fast & Furious Spy Racers", 2019)],
    "The Terminator": [("Terminator: The Sarah Connor Chronicles", 2008), ("Terminator Zero", 2024)], "X-Men": [("X-Men '97", 2024), ("X-Men", 1992), ("The Gifted", 2017)],
    "Spider-Man": [("Your Friendly Neighborhood Spider-Man", 2025), ("The Spectacular Spider-Man", 2008), ("Spider-Man", 1994)], "Bourne": [("Treadstone", 2019)], "Taken": [("Taken", 2017)],
    "The Equalizer": [("The Equalizer", 2021), ("The Equalizer", 1985)], "Mission Impossible": [("Mission: Impossible", 1966), ("Mission: Impossible", 1988)], "The Dark Knight": [],
    "Indiana Jones": [("The Young Indiana Jones Chronicles", 1992)], "Cars": [("Cars on the Road", 2022)], "Toy Story": [("Forky Asks a Question", 2019)], "Shrek": [("The Adventures of Puss in Boots", 2015)],
    "How to Train Your Dragon": [("DreamWorks Dragons", 2012), ("Dragons: Race to the Edge", 2015)], "Kung Fu Panda": [("Kung Fu Panda: Legends of Awesomeness", 2011), ("Kung Fu Panda: The Dragon Knight", 2022)],
    "Ice Age": [("Ice Age: Scrat Tales", 2022)], "Back to the Future": [("Back to the Future", 1991)], "Transformers": [("Transformers: Prime", 2010), ("Transformers: EarthSpark", 2022)]}
# When the story happens rather than when it came out; films not named here go at the end
STORY = {
    "Marvel": ["Captain America: The First Avenger", "Captain Marvel", "Iron Man", "Iron Man 2", "The Incredible Hulk", "Thor", "The Avengers", "Thor: The Dark World", "Iron Man 3", "Captain America: The Winter Soldier",
               "Guardians of the Galaxy", "Guardians of the Galaxy Vol. 2", "Avengers: Age of Ultron", "Ant-Man", "Captain America: Civil War", "Black Widow", "Black Panther", "Spider-Man: Homecoming", "Doctor Strange",
               "Thor: Ragnarok", "Ant-Man and the Wasp", "Avengers: Infinity War", "Avengers: Endgame", "Shang-Chi and the Legend of the Ten Rings", "Spider-Man: Far From Home", "Spider-Man: No Way Home", "Eternals",
               "Doctor Strange in the Multiverse of Madness", "Black Panther: Wakanda Forever", "Thor: Love and Thunder", "Werewolf by Night", "Ant-Man and the Wasp: Quantumania", "Guardians of the Galaxy Vol. 3", "The Marvels",
               "Deadpool & Wolverine", "Captain America: Brave New World", "Thunderbolts*", "The Fantastic 4: First Steps"],
    "Star Wars": ["Star Wars: Episode I - The Phantom Menace", "Star Wars: Episode II - Attack of the Clones", "Star Wars: Episode III - Revenge of the Sith", "Solo: A Star Wars Story", "Rogue One: A Star Wars Story", "Star Wars",
                  "The Empire Strikes Back", "Return of the Jedi", "The Mandalorian and Grogu", "Star Wars: The Force Awakens", "Star Wars: The Last Jedi", "Star Wars: The Rise of Skywalker"]}
# Wikidata ids; winners are added there within days of the ceremony
AWARDS = {"Oscars Best Picture": "Q102427", "Oscars Best Animated": "Q106800", "Oscars Best International": "Q105304", "Cannes Palme d'Or": "Q179808"}
RAMADAN = {2026: ("2026-02-18", "2026-03-19"), 2027: ("2027-02-08", "2027-03-09"), 2028: ("2028-01-28", "2028-02-25"),
           2029: ("2029-01-16", "2029-02-13"), 2030: ("2030-01-05", "2030-02-03")}
QURAN = {
    "alafasy": ("UCmMcOjsVehVlEOteyrhjI2Q", "مشاري العفاسي"), "ghamdi": ("UCL8fnPgqDPPBbUphwdv99og", "سعد الغامدي"),
    "abdulbasit": ("UCt2q-yViX-xRLjt3Si81EFQ", "عبد الباسط عبد الصمد"), "muaiqly": ("UCIiZpxs209kndl6lr34vBPw", "ماهر المعيقلي"),
    "dosari": ("UCCoB7Hf8gjQzpAyzhvx7Ktg", "ياسر الدوسري"), "omar": ("UCvv7gvo7ZtNd0FTUGNdKs1w", "Omar Hisham Al Arabi")}
# TMDB's numbers for the services in the US, and (tab, movie genre, show genre)
SERVICES = {"netflix": ("Netflix", 8), "disney": ("Disney+", 337), "prime": ("Prime Video", 9), "apple": ("Apple TV+", 350), "max": ("HBO Max", 1899)}
GENRES = [("Comedy", "35", "35"), ("Action", "28", "10759"), ("Drama", "18", "18"), ("Crime and Thriller", "53|80", "80"), ("Family", "10751", "10751")]
ACTORS = ["Adam Sandler", "Denzel Washington", "Tom Cruise", "Leonardo DiCaprio", "Will Smith", "Tom Hanks", "Jason Statham", "Dwayne Johnson", "Keanu Reeves", "Brad Pitt", "Jackie Chan", "Kevin Hart",
          "Jim Carrey", "Robert Downey Jr.", "Morgan Freeman", "Ryan Reynolds", "Matt Damon", "Liam Neeson", "Christian Bale", "Samuel L. Jackson",
          "عادل إمام", "أحمد حلمي", "محمد هنيدي", "أحمد السقا", "كريم عبد العزيز", "أحمد عز", "محمد رمضان", "محمد سعد", "أمير كرارة", "منى زكي", "ياسمين عبدالعزيز", "يحيى الفخراني"]
# mood: (TMDB filters, keyword names). Any one of the keywords is enough.
MOODS = {
    "Feel-Good": ({"with_genres": "35|10751|18", "without_genres": "99,27,53,80,10752,16"}, ["feel good", "uplifting", "inspirational", "heartwarming", "inspiring", "hopeful", "cheerful", "underdog"]),
    "Laugh Out Loud": ({"with_genres": "35", "without_genres": "99,18,27,10749,16", "vote_average.gte": 6.5}, []),
    "Mind-Bending": ({"with_genres": "878|9648|53", "without_genres": "99,16", "vote_average.gte": 6.6}, ["time loop", "parallel universe", "alternate reality", "simulated reality", "nonlinear timeline", "dream world", "memory loss", "surreal", "mind bending", "time travel", "identity crisis", "split personality"]),
    "Edge of Your Seat": ({"with_genres": "53", "without_genres": "99,27,35,16"}, ["suspense", "suspenseful", "survival", "hostage", "race against time", "kidnapping", "escape", "intense", "on the run", "hijacking"]),
    "Keep You Guessing": ({"with_genres": "9648", "without_genres": "99,16,27", "vote_average.gte": 6.6}, ["whodunit", "murder mystery", "plot twist", "investigation", "detective", "murder investigation", "conspiracy", "private detective", "missing person"]),
    "Turn Off Your Brain": ({"with_genres": "28,35", "without_genres": "99,18,16", "vote_average.gte": 6}, []),
    "Dark and Gritty": ({"with_genres": "80", "without_genres": "99,35,16", "vote_average.gte": 7}, ["neo-noir", "serial killer", "revenge", "corruption", "gangster", "organized crime", "drug cartel", "hitman", "vigilante", "gritty"]),
    "Epic": ({"with_genres": "12|14|36|878|10752", "without_genres": "99,16,35", "with_runtime.gte": 135, "vote_average.gte": 7.2, "vote_count.gte": 3000}, []),
    "Tearjerkers": ({"with_genres": "18", "without_genres": "99,16,27,28", "vote_average.gte": 7}, ["tearjerker", "grief", "terminal illness", "loss of loved one", "cancer", "tragedy", "dying and death", "sad", "death of loved one", "emotional"]),
    "Date Night": ({"with_genres": "10749", "without_genres": "99,16,27,53,80,10752", "vote_average.gte": 6.5}, ["romcom", "romantic comedy", "falling in love", "love", "romance", "wedding", "love at first sight", "romantic"]),
    "Nostalgia": ({"with_genres": "35|12|10751|878", "without_genres": "99,27,80", "primary_release_date.gte": "1980-01-01", "primary_release_date.lte": "1999-12-31", "vote_average.gte": 6.8}, []),
    "Spooky": ({"with_genres": "27", "without_genres": "99,35,16", "vote_average.gte": 6.4}, []),
    "Arabic Laughs": ({"with_genres": "35", "with_original_language": "ar", "language": "ar", "without_genres": "99"}, []),
    "Arabic Romance": ({"with_genres": "10749", "with_original_language": "ar", "language": "ar", "without_genres": "99"}, []),
    "Arabic Suspense": ({"with_genres": "28|53|80|9648", "with_original_language": "ar", "language": "ar", "without_genres": "99,35"}, [])}
RECITAL = re.compile(r"سور[ةه]|قر[آا]ن|تلاو|جزء|ختم|رقية|أذكار|surah?h?|quran|juz", re.I)


def film(d):
    return {"id": (d.get("external_ids") or {}).get("imdb_id") or d.get("imdb_id") or f"tmdb:{d['id']}", "type": "movie" if "title" in d else "series",
            "name": d.get("title") or d.get("name"), "poster": f"{kids.IMG}w500{d['poster_path']}", "posterShape": "poster",
            **({"background": f"{kids.IMG}w1280{d['backdrop_path']}"} if d.get("backdrop_path") else {}),
            "releaseInfo": (d.get("release_date") or d.get("first_air_date") or "")[:4], "description": d.get("overview") or "",
            "genres": [g["name"] for g in d["genres"]]}


def details(ids, kind="movie", lang="en-US"):
    def one(i):
        try:
            return u.tmdb(f"{kind}/{i}", language=lang, append_to_response="external_ids")
        except Exception:
            return None
    with ThreadPoolExecutor(8) as ex:
        return [d for d in ex.map(one, dict.fromkeys(ids)) if d and d.get("poster_path") and not EXPLICIT.search(d.get("title") or "")]


def discover(pages, kind="movie", **q):
    out = []
    for page in range(1, pages + 1):
        r = u.tmdb(f"discover/{kind}", page=page, include_adult="false", **{"language": "en-US", "sort_by": "vote_count.desc", **q})
        out += r["results"]
        if page >= r["total_pages"]:
            break
    return out


def in_order(ids, lang="en-US"):
    """Released feature films, oldest first."""
    found = [d for d in details(ids, lang=lang) if "" < (d.get("release_date") or "") <= OUT_NOW and (d.get("runtime") or 0) >= 55]
    return [film(d) for d in sorted(found, key=lambda d: d["release_date"])]


def parts(cid):
    return u.tmdb(f"collection/{cid}", language="en-US")["parts"]


def previews(found, db, kind):
    """Cards straight from a discover list; only the IMDb id needs a lookup, once per title."""
    found = [x for x in {x["id"]: x for x in found}.values() if x.get("poster_path") and not EXPLICIT.search(x.get("title") or "")]
    known = db.setdefault("imdb", {})
    key = lambda x: f"{kind}{x['id']}"

    def one(x):
        try:
            return key(x), u.tmdb(f"{kind}/{x['id']}/external_ids").get("imdb_id") or ""
        except Exception:
            return key(x), None
    with ThreadPoolExecutor(16) as ex:
        known.update({k: v for k, v in ex.map(one, [x for x in found if key(x) not in known]) if v is not None})
    return [{**film({**x, "genres": []}), "id": known.get(key(x)) or f"tmdb:{x['id']}"} for x in found]


def by_genre(db):
    out = {}
    for slug, (_, provider) in SERVICES.items():
        for kind, col, votes in (("movie", 1, 100), ("tv", 2, 20)):
            out[f"{slug}.{kind}"] = {g[0]: previews(discover(3, kind, sort_by="popularity.desc", with_genres=g[col], watch_region="US", with_watch_providers=provider,
                                                             **{"vote_count.gte": votes, "without_genres": "99" if kind == "movie" else "99,10763,10764,10767"}), db, kind) for g in GENRES}
    for kind, date in (("movie", "primary_release_date"), ("tv", "first_air_date")):
        out[f"decades.{kind}"] = {f"{y}s": previews(discover(5, kind, **{"sort_by": "popularity.desc", "vote_count.gte": 50, "without_genres": "99,10763,10764,10767", f"{date}.gte": f"{y}-01-01",
                                                                         f"{date}.lte": min(f"{y + 9}-12-31", OUT_NOW)}), db, kind) for y in range(2020, 1949, -10)}
    out["tv-genres.tv"] = {n: previews(discover(5, "tv", sort_by="popularity.desc", with_genres=g, **{"vote_count.gte": 50}), db, "tv") for n, g in (("Action and Adventure", "10759"), ("Sci-Fi and Fantasy", "10765"))}
    out["yemen-tmdb.tv"] = {"All Yemeni Shows": previews(discover(8, "tv", sort_by="first_air_date.desc", with_origin_country="YE", language="ar"), db, "tv")}
    out["yemen-tmdb.movie"] = {"Yemeni Movies": previews(discover(5, sort_by="popularity.desc", with_origin_country="YE", language="ar"), db, "movie")}
    return out


def moods(db):
    words = db.setdefault("words", {})
    out = {}
    for mood, (q, names) in MOODS.items():
        for n in names:
            if n not in words:
                words[n] = next((k["id"] for k in u.tmdb("search/keyword", query=n)["results"] if k["name"].lower() == n), 0)
        ids = [str(words[n]) for n in names if words.get(n)]
        arabic = q.get("with_original_language") == "ar"
        found = discover(8, **{"with_original_language": "en", "vote_count.gte": 4 if arabic else 1200, "vote_average.gte": 6 if arabic else 6.8, "primary_release_date.lte": OUT_NOW,
                               **({"primary_release_date.gte": "1985-01-01"} if arabic else {}), **q, **({"with_keywords": "|".join(ids)} if ids else {})})
        pick = set(shuffled(found))
        out[mood] = previews([x for x in found if x["id"] in pick], db, "movie")
        random.Random(f"{mood}{TODAY.isocalendar()[:2]}").shuffle(out[mood])
    return out


def actors(db):
    """Films (and shows) each actor is known for, the most seen first."""
    out = {"movie": {}, "tv": {}}
    for name in ACTORS:
        arabic = bool(ARABIC.search(name))
        lang = "ar" if arabic else "en-US"
        try:
            who = db.setdefault("people", {}).get(name)
            if not who:
                hits = [x for x in u.tmdb("search/person", query=name, language=lang)["results"] if x.get("known_for_department") == "Acting"]
                who = max(hits, key=lambda x: x["popularity"])["id"]
                db["people"][name] = who
            for kind, votes in (("movie", 3 if arabic else 300), ("tv", 1 if arabic else 100)):
                cast = [x for x in u.tmdb(f"person/{who}/{kind}_credits", language=lang)["cast"]
                        if x.get("vote_count", 0) >= votes and not {99, 10763, 10764, 10767} & set(x["genre_ids"]) and not re.search(r"\b(self|himself|herself|uncredited|archive)\b|نفسه", x.get("character") or "", re.I)
                        and "" < (x.get("release_date") or x.get("first_air_date") or "") <= OUT_NOW and (kind == "movie" or x.get("episode_count", 0) >= (5 if arabic else 3))]
                cast.sort(key=lambda x: -x["vote_count"])
                out[kind][name] = previews(cast[:60], db, kind)
        except Exception as e:
            print("actor", name, repr(e)[:120])
    return out


def series(db):
    out = {}
    for name, (cols, extra) in SERIES.items():
        try:
            ids = [p["id"] for c in cols for p in parts(c) if (p.get("vote_count") or 0) >= (0 if ARABIC.search(name) else 50)] + extra
            if name == "Marvel":
                ids = [x["id"] for x in discover(5, with_keywords="180547", **{"vote_count.gte": 300, "primary_release_date.gte": "2008-04-01"})]
            got = in_order(ids, "ar" if ARABIC.search(name) else "en-US")
        except Exception as e:
            print("kept", name, e)
            got = []
        out[name] = got if len(got) >= len(db["series"].get(name, [])) - 1 and got else db["series"].get(name, [])
    return out


def shows(db):
    def one(name, year):
        try:
            hits = u.tmdb("search/tv", query=name, first_air_date_year=year, language="en-US")["results"]
        except Exception:
            return None
        return next((x["id"] for x in hits if u.key(x["name"]) == u.key(name)), hits[0]["id"] if hits and u.key(name) in u.key(hits[0]["name"]) else None)
    out = {}
    for name, wanted in {"Marvel": None, **SHOWS}.items():
        ids = [x["id"] for x in discover(3, "tv", with_keywords="180547", without_genres="99,10767", **{"vote_count.gte": 100})] if wanted is None else [one(*w) for w in wanted]
        found = [d for d in details([i for i in ids if i], "tv") if "" < (d.get("first_air_date") or "") <= str(TODAY)]
        out[name] = [film(d) for d in sorted(found, key=lambda d: d["first_air_date"])]
    return {k: v for k, v in out.items() if v}


def art(db):
    """Poster, background and title logo for every series tile."""
    out = {}
    for name, (cols, _) in SERIES.items():
        films = db["series"].get(name) or []
        cid = cols[0] if cols else 86311 if name == "Marvel" else None
        lang = "ar" if ARABIC.search(name) else "en"
        col = {}
        if cid:
            try:
                col = u.tmdb(f"collection/{cid}", language=lang)
            except Exception:
                pass
        logo, back = None, col.get("backdrop_path")
        for f in films[:3]:
            try:
                i = next((x for x in u.tmdb(f"find/{f['id']}", external_source="imdb_id")["movie_results"]), None)
                back = back or (i or {}).get("backdrop_path")
                logos = u.tmdb(f"movie/{i['id']}/images", include_image_language=lang)["logos"] if i else []
                if logos:
                    logo = logos[0]["file_path"]
                    break
            except Exception:
                continue
        out[name] = {"poster": col.get("poster_path") or (films[0]["poster"].rsplit("/", 1)[-1] if films else None), "back": back, "logo": logo, "own": bool(col.get("poster_path"))}
        for k in ("poster",):
            if out[name][k] and not out[name][k].startswith("/"):
                out[name][k] = "/" + out[name][k]
    return out


def more(db):
    """Series nobody listed by hand: three released, well-liked films that TMDB keeps together."""
    ours = {c for cols, _ in SERIES.values() for c in cols} | {131292, 131295, 131296, 284433, 422834, 86311, 529892, 448150, 618529, 544669, 623911}
    films = discover(40, with_original_language="en", **{"vote_count.gte": 800, "primary_release_date.lte": OUT_NOW})
    films += discover(8, sort_by="popularity.desc", with_original_language="en", **{"vote_count.gte": 300, "primary_release_date.lte": OUT_NOW,
                                                                                "primary_release_date.gte": str(TODAY - dt.timedelta(days=900))})
    known = db.setdefault("member", {})
    new = [i for i in dict.fromkeys(str(x["id"]) for x in films) if i not in known]

    def belongs(i):
        try:
            return i, (u.tmdb(f"movie/{i}").get("belongs_to_collection") or {}).get("id")
        except Exception:
            return i, "?"
    with ThreadPoolExecutor(8) as ex:
        known.update({i: c for i, c in ex.map(belongs, new) if c != "?"})
    found = []
    for c in {known.get(str(x["id"])) for x in films} - ours - {None}:
        try:
            col = u.tmdb(f"collection/{c}", language="en-US")
        except Exception:
            continue
        ps = [p for p in col["parts"] if "" < (p.get("release_date") or "") <= OUT_NOW and p.get("vote_count", 0) >= 200 and not p.get("adult") and 99 not in p["genre_ids"]]
        votes = sum(p["vote_count"] for p in ps)
        if len(ps) >= 3 and sum(p["vote_average"] * p["vote_count"] for p in ps) / votes >= 6.2:
            found.append((votes, re.sub(r"\s*(\(.*?\))?\s*Collection$", "", col["name"]).replace("&", "and").replace(":", "").replace("/", " ").strip(), [p["id"] for p in ps]))
    out = {}
    for _, name, ids in sorted(found, reverse=True)[:MORE]:
        got = in_order(ids)
        if len(got) >= 3 and name not in SERIES and not EXPLICIT.search(name):
            out[name] = got
    return out


def shuffled(found, n=60):
    """A different pick of the good ones every week."""
    found = list({x["id"]: x for x in found if x.get("poster_path")}.values())
    random.Random(f"{TODAY.isocalendar()[:2]}").shuffle(found)
    return [x["id"] for x in found[:n]]


def movie_night():
    base = {"with_runtime.gte": 75, "with_runtime.lte": 119, "primary_release_date.lte": OUT_NOW, "without_genres": "99,16"}
    en = {**base, "with_original_language": "en", "vote_count.gte": 2500, "vote_average.gte": 7}
    kinds = {"Top Picks": {**en, "vote_count.gte": 5000, "vote_average.gte": 7.3}, "Comedy": {**en, "with_genres": "35", "vote_average.gte": 6.7}, "Action": {**en, "with_genres": "28", "vote_average.gte": 6.7},
             "Thriller": {**en, "with_genres": "53", "without_genres": "99,16,27"}, "Mystery": {**en, "with_genres": "9648", "without_genres": "99,16,27", "vote_average.gte": 6.7},
             "Under 90 Minutes": {**en, "with_runtime.lte": 89, "vote_count.gte": 1200, "vote_average.gte": 6.7},
             "Arabic": {**base, "with_original_language": "ar", "vote_count.gte": 8, "vote_average.gte": 6.3, "primary_release_date.gte": "1995-01-01", "language": "ar"}}
    return {k: [film(d) for d in details(shuffled(discover(6, **q)), lang="ar" if k == "Arabic" else "en-US")] for k, q in kinds.items()}


def family_night():
    fit = lambda d: kids.rated(d, ["G", "PG"]) and not {27, 53, 80, 10749, 10752} & {g["id"] for g in d["genres"]}
    q = {"with_original_language": "en", "certification_country": "US", "certification.lte": "PG", "with_genres": "10751", "vote_average.gte": 6.8}
    get = lambda **x: kids.titles("movie", 0, fit, ids=shuffled(discover(8, **{**q, **x}), 90))[:60]
    dubbed = json.loads(kids.DB.read_text("utf8"))["lists"]["movies-dubbed"] if kids.DB.exists() else []
    return {"Everyone": get(**{"vote_count.gte": 1500, "primary_release_date.lte": OUT_NOW}),
            "New": kids.titles("movie", 0, fit, ids=[x["id"] for x in discover(3, **{**q, "vote_average.gte": 6, "vote_count.gte": 60, "sort_by": "primary_release_date.desc", "primary_release_date.lte": OUT_NOW,
                                                                                    "primary_release_date.gte": str(TODAY - dt.timedelta(days=730))})]),
            "Arabic Dubbed": dubbed[:100]}


def classics():
    out, best = {}, []
    for d in range(1940, 2000, 10):
        found = [x for x in discover(4, with_original_language="ar", language="ar", without_genres="99", **{"with_runtime.gte": 60, "vote_count.gte": 3, "vote_average.gte": 6.5,
                 "primary_release_date.gte": f"{d}-01-01", "primary_release_date.lte": f"{d + 9}-12-31"}) if x.get("poster_path")]
        best += found
        out[f"{d}s"] = [film(x) for x in details([x["id"] for x in found[:50]], lang="ar")]
    # votes are few, so a handful of 10s shouldn't beat a well-known film
    best.sort(key=lambda x: -(x["vote_average"] * x["vote_count"] + 6.5 * 15) / (x["vote_count"] + 15))
    return {"Best": [film(x) for x in details([x["id"] for x in best if x["vote_count"] >= 8][:60], lang="ar")], **{k: v for k, v in out.items() if v}}


def winners(qid):
    q = f'SELECT ?i ?t ?l WHERE {{ wd:{qid} rdfs:label ?l. FILTER(lang(?l)="en") ?f p:P166 ?s; wdt:P345 ?i. ?s ps:P166 wd:{qid}; pq:P585 ?t. }}'
    req = urllib.request.Request("https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(q), headers={"User-Agent": "yemen-shows add-on (github.com/mjcoding99/yemen-shows)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        rows = json.load(r)["results"]["bindings"]
    print("AWARD", qid, rows[0]["l"]["value"] if rows else None)
    when = {}
    for x in rows:  # people who won for the film are listed too, with nm ids
        if x["i"]["value"].startswith("tt"):
            when[x["i"]["value"]] = max(x["t"]["value"], when.get(x["i"]["value"], ""))

    def number(i):
        try:
            return next((x["id"] for x in u.tmdb(f"find/{i}", external_source="imdb_id")["movie_results"]), None)
        except Exception:
            return None
    with ThreadPoolExecutor(8) as ex:
        return [film(d) for d in details([i for i in ex.map(number, sorted(when, key=when.get, reverse=True)) if i])]


def ramadan_year(ahead=60):
    """The Ramadan that is on or coming up, or else the last one."""
    return max((y for y, (a, _) in RAMADAN.items() if str(TODAY + dt.timedelta(days=ahead)) >= a), default=min(RAMADAN))


def ramadan_shows(year):
    a, b = (dt.date.fromisoformat(x) for x in RAMADAN[year])
    found = discover(8, "tv", language="ar", with_original_language="ar", sort_by="popularity.desc", without_genres="99,10762,10763,10764,10767",
                     **{"first_air_date.gte": str(a - dt.timedelta(days=5)), "first_air_date.lte": str(b)})
    return [film(d) for d in details([x["id"] for x in found if x.get("poster_path")][:100], "tv", "ar")]


def reciters(old):
    out = {}
    for slug, (cid, _) in QURAN.items():
        was = old.get(slug, {})
        ch = kids.channel(slug, cid, was, keep=lambda v: RECITAL.search(v[1]) and u.seconds(v[2]) >= 240, longest=6 * 3600, lang=("ar", "YE"))
        out[slug] = ch if any(ch["videos"].values()) else was
    return out


def main():
    db = json.loads(DB.read_text("utf8")) if DB.exists() else {}
    if db.get("version") != VERSION:
        db = {"version": VERSION, "series": {}, "more": {}, "lists": {}, "quran": {}, "member": db.get("member", {})}
    day, week = str(TODAY), "%d-%d" % TODAY.isocalendar()[:2]
    failed = []

    def attempt(label, fn, keep):
        try:
            got = fn()
            if got:
                return got
        except Exception as e:
            print("kept", label, repr(e)[:200])
        failed.append(label)
        return keep

    if db.get("day") != day or not set(SERIES) <= set(db["series"]):
        db["series"] = attempt("series", lambda: series(db), db["series"])
        y = ramadan_year()
        db["lists"]["ramadan"] = {"Arab Series": attempt("ramadan", lambda: ramadan_shows(y), db["lists"].get("ramadan", {}).get("Arab Series", [])),
                                  "Last Ramadan": attempt("last ramadan", lambda: ramadan_shows(y - 1), db["lists"].get("ramadan", {}).get("Last Ramadan", [])) if y - 1 in RAMADAN else []}
        db["quran"] = attempt("quran", lambda: reciters(db["quran"]), db["quran"])
        db["day"] = day
    if db.get("week") != week or not {"art", "shows", "moods", "actors"} <= set(db):
        for label, fn in (("browse", lambda: by_genre(db)), ("movie-night", movie_night), ("family-night", family_night), ("classics", classics)):
            db["lists"][label] = attempt(label, fn, db["lists"].get(label, {}))
        for label, fn in (("moods", moods), ("actors", actors)):
            db[label] = attempt(label, lambda: fn(db), db.get(label, {}))
        db["lists"]["awards"] = {k: attempt(k, lambda: winners(q), db["lists"].get("awards", {}).get(k, [])) for k, q in AWARDS.items()}
        db["shows"] = attempt("shows", lambda: shows(db), db.get("shows", {}))
        db["art"] = attempt("art", lambda: art(db), db.get("art", {}))
        db["more"] = attempt("more", lambda: more(db), db["more"])
        db["week"] = None if failed else week
    DB.write_text(json.dumps(db, ensure_ascii=False, separators=(",", ":")) + "\n", "utf8")
    for k, v in {**db["series"], **{"+ " + k: v for k, v in db["more"].items()}}.items():
        print("MOVIES", k, [(t["name"], t["releaseInfo"]) for t in v])
    for c, opts in db["lists"].pop("browse", {}).items():
        print("BROWSE", c, {k: (len(v), [t["name"] for t in v[:4]]) for k, v in opts.items()})
    for c, opts in db["lists"].items():
        for k, v in opts.items():
            print("MOVIES", c, "/", k, len(v), [t["name"] for t in v][:60])
    for k, v in db.get("shows", {}).items():
        print("TV", k, [(t["name"], t["releaseInfo"]) for t in v])
    for k, v in db.get("moods", {}).items():
        print("MOOD", k, len(v), [t["name"] for t in v[:14]])
    for kind, lists in db.get("actors", {}).items():
        for k, v in lists.items():
            print("ACTOR", kind, k, db["people"].get(k), len(v), [t["name"] for t in v[:7]])
    print("WORDS", {k: v for k, v in db.get("words", {}).items() if not v})
    print("ART", {k: [bool(v["poster"]), v["own"], bool(v["back"]), bool(v["logo"])] for k, v in db.get("art", {}).items() if not (v["own"] and v["back"] and v["logo"])})
    for k, v in db["quran"].items():
        print("MOVIES quran", k, bool(v.get("logo")), {n: [x[1][:60] + " " + str(x[2]) for x in y[:6]] for n, y in v["videos"].items()})
    return 0


ROWS = [("movie", "movie-series", "Movie Series"), ("series", "movie-series", "TV Series"), ("movie", "movie-night", "Movie Night"), ("movie", "family-night", "Family Night"),
        ("movie", "classics", "Arabic Classics"), ("movie", "awards", "Award Winners"), ("series", "ramadan", "Ramadan"), ("movie", "moods", "Mood"), ("movie", "actors", "Movies"), ("series", "actors", "Shows")]


def build(emit):
    """Called by update.py: writes the rows with `emit` and returns their manifest entries."""
    if not DB.exists():
        return []
    db = json.loads(DB.read_text("utf8"))
    lists = {k: dict(v) for k, v in db["lists"].items() if k != "browse"}
    browse = db["lists"].get("browse", {})
    lists["movie-series"] = {"More Series": [t for v in db["more"].values() for t in v], **db["series"], **db["more"]}
    reciters = []
    for slug, (_, name) in QURAN.items():
        ch = db["quran"].get(slug) or {"videos": {}}
        base = kids.show(emit, f"yemen:quran-{slug}", name, "تلاوات من القناة على يوتيوب", ch, ("الأكثر مشاهدة", "الجديد"))
        if base:
            reciters.append(base)
    lists.setdefault("ramadan", {})["Quran"] = reciters
    entries = []
    names = {**{k: v[0] for k, v in SERVICES.items()}, "decades": "Decades", "tv-genres": "TV Genres", "yemen-tmdb": "Yemen"}
    for name, order in STORY.items():
        films = db["series"].get(name, [])
        lists["movie-series"][f"{name} Story Order"] = sorted(films, key=lambda t: order.index(t["name"]) if t["name"] in order else len(order))
    lists["moods"] = db.get("moods", {})
    people = {(kind, "actors"): db.get("actors", {}).get(k, {}) for kind, k in (("movie", "movie"), ("series", "tv"))}
    rows = [(kind, cid, name, people[kind, cid] if cid == "actors" else db.get("shows", {}) if (kind, cid) == ("series", "movie-series") else lists.get(cid, {})) for kind, cid, name in ROWS]
    rows += [("movie" if k.endswith(".movie") else "series", k.split(".")[0], names[k.split(".")[0]], v) for k, v in browse.items()]
    for kind, cid, name, opts in rows:
        opts = {k: v for k, v in opts.items() if v}
        if not opts:
            continue
        for k, v in opts.items():
            emit(f"catalog/{kind}/{cid}/genre={k}", {"metas": list({t["id"]: t for t in v}.values())})
        emit(f"catalog/{kind}/{cid}", {"metas": next(iter(opts.values()))})
        entries.append({"type": kind, "id": cid, "name": name, "extra": [{"name": "genre", "isRequired": True, "options": list(opts)}],
                        "extraSupported": ["genre"], "extraRequired": ["genre"], "genres": list(opts)})
    return entries


if __name__ == "__main__":
    sys.exit(main())

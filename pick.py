#!/usr/bin/env python3
"""Builds "Help Me Choose": an add-on with a few random picks for every kind of title.

Each folder in Nuvio (English Movies, Arabic Shows...) is one catalog, and each kind
(Comedy, Heist...) is one of its filters. Plain catalogs work in every Nuvio app.
"Ask Me Questions" asks instead: on a web page (web/play.html), or inside the TV and
phone apps with nuvio:// links, which the desktop app can't open.
"""
import datetime as dt, json, random, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor

import update as u

OUT, POOL = u.DOCS / "pick", u.ROOT / "data" / "pick.json"
BASE = json.loads((u.ROOT / "config.json").read_text("utf8"))["base_url"] + "/pick"
VERSION, KEEP, FEWEST, MAX_AGE = 2, 25, 6, dt.timedelta(days=7)
IMG = "https://image.tmdb.org/t/p/"

# key: (button, movie filter, show filter). "kw:" looks a TMDB keyword up by name.
KINDS = {
    "comedy": ("😂 Comedy", "35", "35"),
    "action": ("💥 Action", "28", "10759"),
    "heist": ("💰 Heist", "kw:heist", "kw:heist"),
    "crime": ("🕵️ Crime", "80", "80"),
    "thriller": ("😰 Thriller", "53", "kw:thriller"),
    "mystery": ("🔎 Mystery", "9648", "9648"),
    "horror": ("👻 Horror", "27", "kw:horror"),
    "scifi": ("🚀 Sci-Fi", "878", "10765"),
    "fantasy": ("🧙 Fantasy", "14", "kw:magic"),
    "adventure": ("🗺️ Adventure", "12", None),
    "romance": ("❤️ Romance", "10749", "kw:romance"),
    "drama": ("🎭 Drama", "18", "18"),
    "truestory": ("📖 True Story", "kw:based on true story", "kw:based on true story"),
    "history": ("🏛️ History and War", "36|10752", "10768"),
    "superhero": ("🦸 Superhero", "kw:superhero", "kw:superhero"),
    "sports": ("🏆 Sports", "kw:sports", "kw:sports"),
    "documentary": ("🎥 Documentary", "99", "99"),
    "family": ("👨‍👩‍👧 Family and Kids", "10751", "10751|10762"),
    "any": ("🎲 Surprise Me", "", ""),
}
ANIMATED = ["comedy", "action", "adventure", "fantasy", "scifi", "superhero", "family", "anime", "any"]


def discover(kind, lang, animated, key, keywords):
    if key == "anime":
        lang, flt = "ja", ""
    else:
        flt = KINDS[key][1 if kind == "movie" else 2]
    if flt is None:
        return []
    with_g, without = (["16"] if animated else []), ([] if animated else ["16"])
    q = {"with_original_language": lang, "language": "ar" if lang == "ar" else "en-US", "include_adult": "false"}
    if flt.startswith("kw:"):
        if not keywords.get(flt[3:]):
            return []
        q["with_keywords"] = keywords[flt[3:]]
    elif flt:
        with_g.append(flt)
    if key not in ("documentary", "truestory"):
        without.append("99")
    if kind == "series":
        without += ["10763", "10764", "10767"]  # news, reality, talk
    if key not in ("family", "any") and not animated and kind == "series":
        without.append("10762")  # kids
    # TMDB reads "," as and, "|" as or; it can't mix them, so the animated part is checked below
    q["with_genres"] = with_g[-1] if with_g and "|" in with_g[-1] else ",".join(with_g)
    q["without_genres"] = ",".join(without)
    cutoff = str(u.NOW.date() - dt.timedelta(days=90))
    q["primary_release_date.lte" if kind == "movie" else "first_air_date.lte"] = cutoff
    votes, score = {("movie", "ar"): (4, 5.5), ("series", "ar"): (1, 5), ("movie", "ja"): (200, 7), ("series", "ja"): (200, 7.5)}.get(
        (kind, lang), (400, 6.4) if kind == "movie" else (150, 7))
    q |= {"vote_count.gte": votes, "vote_average.gte": score, "sort_by": "popularity.desc"}
    found = []
    for page in (1, 2, 3):
        r = u.tmdb("discover/" + ("movie" if kind == "movie" else "tv"), page=page, **q)
        found += [x for x in r["results"] if x.get("poster_path") and (not animated or 16 in x["genre_ids"])]
        if page >= r["total_pages"] or len(found) >= KEEP * 2:
            break
    return found


def details(job):
    kind, tid, lang = job
    try:
        d = u.tmdb(f"{'movie' if kind == 'movie' else 'tv'}/{tid}", language=lang, append_to_response="external_ids")
    except Exception:
        return job, None
    return job, {"id": (d.get("external_ids") or {}).get("imdb_id") or d.get("imdb_id") or f"tmdb:{tid}", "type": kind,
                 "name": d.get("title") or d.get("name"), "year": (d.get("release_date") or d.get("first_air_date") or "")[:4],
                 "about": d.get("overview") or "", "poster": d.get("poster_path"), "back": d.get("backdrop_path"),
                 "score": round(d.get("vote_average") or 0, 1), "mins": d.get("runtime") or 0,
                 "seasons": d.get("number_of_seasons") or 0, "genres": [g["name"] for g in d.get("genres", [])]}


def make_pool():
    keywords = {}
    for row in KINDS.values():
        for f in row[1:]:
            if f and f.startswith("kw:") and f[3:] not in keywords:
                hits = u.tmdb("search/keyword", query=f[3:])["results"]
                keywords[f[3:]] = next((h["id"] for h in hits if h["name"].lower() == f[3:]), None)
    lists, jobs = {}, set()
    for kind in ("movie", "series"):
        for lang in ("en", "ar"):
            for look in ("live", "animated"):
                for key in (ANIMATED if look == "animated" else KINDS):
                    # TMDB only has a few obscure shorts for Arabic animated movies
                    if lang == "ar" and (key == "anime" or (kind, look) == ("movie", "animated")):
                        continue
                    found = discover(kind, lang, look == "animated", key, keywords)[:KEEP]
                    if len(found) >= FEWEST:
                        ids = [(kind, x["id"], "ar" if lang == "ar" else "en-US") for x in found]
                        lists[f"{kind}.{lang}.{look}.{key}"] = ids
                        jobs |= set(ids)
    with ThreadPoolExecutor(8) as ex:
        info = dict(ex.map(details, sorted(jobs)))
    pool = {}
    for leaf, ids in lists.items():
        titles = [info[i] for i in ids if info.get(i) and info[i]["name"]]
        random.shuffle(titles)
        if len(titles) >= FEWEST:
            pool[leaf] = titles
    return {"version": VERSION, "made": str(u.NOW.date()), "lists": pool}


FOLDERS = {  # catalog: (name, type, lists it uses)
    "en-movies": ("English Movies", "movie", "movie.en.live"),
    "en-shows": ("English Shows", "series", "series.en.live"),
    "ar-movies": ("Arabic Movies", "movie", "movie.ar.live"),
    "ar-shows": ("Arabic Shows", "series", "series.ar.live"),
    "animated-movies": ("Animated Movies", "movie", "movie.en.animated"),
    "animated-shows": ("Animated Shows", "series", "series.en.animated"),
}
PICKS = 3


def page_link(pid, kind="movie"):
    return "nuvio://meta?" + urllib.parse.urlencode({"type": kind, "id": pid})


def button(label, url, note=""):
    return {"name": label, "title": note, "description": note, "externalUrl": url}


def questions(emit, lists):
    """Questions as pages inside Nuvio, for the TV and phone apps. Returns the first one."""
    def page(pid, name, about, buttons, **more):
        meta = {"id": pid, "type": "movie", "name": name, "description": about,
                "poster": f"{BASE}/poster.png", "background": f"{BASE}/back.png", **more}
        emit(f"meta/movie/{pid}", {"meta": meta})
        emit(f"stream/movie/{pid}", {"streams": buttons})
        return meta

    def has(prefix):
        return any(k.startswith(prefix) for k in lists)

    def only_look(prefix):
        """'.live' when there is nothing to ask about animation, else ''."""
        looks = [k for k in ("live", "animated") if has(f"{prefix}.{k}.")]
        return "." + looks[0] if len(looks) == 1 else ""

    how = "Press Play, then choose your answer."
    start = page("pick:start", "Ask Me Questions", "Answer a few quick questions and get one thing to watch. Press Play to start.",
                 [button("💻 On a computer: start here", f"{BASE}/play/", "Opens the questions in your browser"),
                  button("🎬 On TV or phone: I want a movie", page_link("pick:movie")),
                  button("📺 On TV or phone: I want a show", page_link("pick:series"))])
    for kind, noun in (("movie", "movie"), ("series", "show")):
        page(f"pick:{kind}", "Arabic or English?", f"You chose a {noun}. {how}",
             [button(t, page_link(f"pick:{kind}.{l}" + only_look(f"{kind}.{l}"))) for l, t in (("ar", "🌙 Arabic"), ("en", "🔤 English")) if has(f"{kind}.{l}.")])
        for lang, lname in (("ar", "Arabic"), ("en", "English")):
            looks = [(k, t) for k, t in (("live", "🎥 Live Action"), ("animated", "🎨 Animated")) if has(f"{kind}.{lang}.{k}.")]
            if len(looks) > 1:
                page(f"pick:{kind}.{lang}", "Animated or live action?", f"{lname} {noun}. {how}",
                     [button(t, page_link(f"pick:{kind}.{lang}.{k}")) for k, t in looks])
            for look, _ in looks:
                branch = f"{kind}.{lang}.{look}"
                choices = []
                for key in [*KINDS, "anime"]:
                    titles = lists.get(f"{branch}.{key}")
                    if titles:
                        label = "🍥 Anime" if key == "anime" else KINDS[key][0]
                        choices.append(button(label, page_link(f"pick:{branch}.{key}.{random.randrange(len(titles))}")))
                page(f"pick:{branch}", "What kind?", f"{lname} {'animated ' if look == 'animated' else ''}{noun}. {how}", choices)
                for key in [*KINDS, "anime"]:
                    titles = lists.get(f"{branch}.{key}") or []
                    for i, t in enumerate(titles):
                        facts = [f"{t['seasons']} season" + "s" * (t["seasons"] != 1) if t["seasons"] else "", f"{t['mins']} min" if t["mins"] else "",
                                 f"★ {t['score']}" if t["score"] else ""]
                        about = "Your pick! Press Play to open it or get a different one.\n" + " · ".join(f for f in facts if f) + "\n\n" + t["about"]
                        page(f"pick:{branch}.{key}.{i}", t["name"], about, [
                            button(f"▶️ Watch {t['name']}", page_link(t["id"], t["type"]), "Opens its page"),
                            button("🔄 Pick another", page_link(f"pick:{branch}.{key}.{(i + 1) % len(titles)}")),
                            button("🎭 Change the kind", page_link(f"pick:{branch}")),
                            button("↩️ Start over", page_link("pick:start"))],
                            releaseInfo=t["year"], genres=t["genres"], poster=f"{IMG}w500{t['poster']}",
                            background=f"{IMG}w1280{t['back']}" if t["back"] else f"{BASE}/back.png")
    return start


def label(key):
    return "Anime" if key == "anime" else KINDS[key][0].split(" ", 1)[1]


def preview(t):
    facts = [f"{t['seasons']} season" + "s" * (t["seasons"] != 1) if t["seasons"] else "", f"{t['mins']} min" if t["mins"] else ""]
    return {"id": t["id"], "type": t["type"], "name": t["name"], "poster": f"{IMG}w500{t['poster']}", "posterShape": "poster",
            "releaseInfo": t["year"], "genres": t["genres"], "description": " · ".join([f for f in facts if f] + ([t["about"]] if t["about"] else [])),
            **({"imdbRating": str(t["score"])} if t["score"] else {}), **({"background": f"{IMG}w1280{t['back']}"} if t["back"] else {})}


# TMDB genre names (English and Arabic) -> kinds the quiz can ask about
GENRES = {
    "comedy": "Comedy|كوميديا", "action": "Action|Action & Adventure|حركة|حركة ومغامرة", "adventure": "Adventure|Action & Adventure|مغامرة|حركة ومغامرة",
    "crime": "Crime|جريمة", "thriller": "Thriller|إثارة", "mystery": "Mystery|غموض", "horror": "Horror|رعب", "romance": "Romance|رومنسية",
    "scifi": "Science Fiction|Sci-Fi & Fantasy|خيال علمي|خيال علمي وفانتازيا", "fantasy": "Fantasy|فانتازيا", "drama": "Drama|دراما",
    "history": "War|History|War & Politics|حرب|تاريخ|حرب وسياسة", "documentary": "Documentary|وثائقي", "family": "Family|Kids|عائلي|أطفال"}


def quiz_data(lists):
    """Every title once, with the kinds it belongs to, for the web page."""
    out = {}
    for leaf, titles in lists.items():
        kind, lang, look, key = leaf.split(".")
        for t in titles:
            x = out.setdefault(t["id"], {
                "id": t["id"], "t": "m" if kind == "movie" else "s", "n": t["name"], "y": int(t["year"] or 0), "m": t["mins"], "s": t["seasons"],
                "r": t["score"], "p": t["poster"], "b": t["back"], "d": t["about"][:330], "l": lang, "a": int(look == "animated"),
                "k": {k for k, names in GENRES.items() if set(names.split("|")) & set(t["genres"])}})
            if key != "any":
                x["k"].add(key)
    return [{**x, "k": sorted(x["k"])} for x in out.values()]


def build(pool):
    files, lists, catalogs = {}, pool["lists"], []

    def emit(path, obj):
        files[path + ".json"] = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))

    for cid, (_, kind, prefix) in FOLDERS.items():
        # "Surprise Me" first: it's the quickest way out of not deciding
        options = {label(k): lists[f"{prefix}.{k}"] for k in ["any", *[k for k in KINDS if k != "any"], "anime"] if f"{prefix}.{k}" in lists}
        if cid == "animated-shows" and "series.ar.animated.any" in lists:
            options["Arabic"] = lists["series.ar.animated.any"]
        shown = set()
        for opt, titles in options.items():
            fresh = [t for t in titles if t["id"] not in shown]
            chosen = random.sample(fresh if len(fresh) >= PICKS else titles, PICKS)
            shown |= {t["id"] for t in chosen}
            emit(f"catalog/{kind}/{cid}/genre={opt}", {"metas": [preview(t) for t in chosen]})
        if options:
            catalogs.append({"type": kind, "id": cid, "name": "Pick",  # Nuvio shows "Pick · Heist" on the tab
                              "extra": [{"name": "genre", "isRequired": True, "options": list(options)}],
                             "extraSupported": ["genre"], "extraRequired": ["genre"]})
    start = questions(emit, lists)
    emit("catalog/movie/questions/genre=Start", {"metas": [{k: start[k] for k in ("id", "type", "name", "poster", "description")}]})
    catalogs.append({"type": "movie", "id": "questions", "name": "Questions", "extra": [{"name": "genre", "isRequired": True, "options": ["Start"]}],
                     "extraSupported": ["genre"], "extraRequired": ["genre"]})
    emit("play/titles", quiz_data(lists))
    files["play/index.html"] = (u.ROOT / "web" / "play.html").read_text("utf8")
    res = [{"name": n, "types": ["movie"], "idPrefixes": ["pick:"]} for n in ("meta", "stream")]
    emit("manifest", {"id": "com.mjcoding99.helpmechoose", "version": "3.0.0", "name": "Help Me Choose",
                      "description": "Can't decide? Pick a kind and get three random things to watch.", "logo": f"{BASE}/poster.png",
                      "types": ["movie", "series"], "resources": ["catalog", *res], "catalogs": catalogs})
    for p in OUT.rglob("*.json"):
        if str(p.relative_to(OUT)) not in files:
            p.unlink()
    for rel, text in files.items():
        p = OUT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists() or p.read_text("utf8") != text:
            p.write_text(text, "utf8")
    return files


def main():
    pool = json.loads(POOL.read_text("utf8")) if POOL.exists() else None
    if not pool or pool.get("version") != VERSION or u.NOW.date() - dt.date.fromisoformat(pool["made"]) >= MAX_AGE:
        try:
            pool = make_pool()
            POOL.write_text(json.dumps(pool, ensure_ascii=False, separators=(",", ":")) + "\n", "utf8")
        except Exception as e:
            print("kept the old lists:", e)
            if not pool:
                return 1
    build(pool)
    print({k: len(v) for k, v in pool["lists"].items()})


if __name__ == "__main__":
    sys.exit(main())

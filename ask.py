"""Yes/no questions answered in Nuvio's own Search, which every Nuvio app has.

Searching qq shows the first question. Each answer adds a y or an n, and the results
become the next question (qqy, qqyn...) until they are the picks. Every step is a
plain file, so nothing has to remember the answers. pick.py calls build().
"""
import json, random

import pick, update as u

START, PICKS, SETS = "qq", 4, 4
ASK = f"{pick.BASE}/ask"
THIS_YEAR = u.NOW.year
# id: (question, what Y means, what N means, test)
FIRST = {
    "type": ("Want a movie?", "Yes", "No, a show", lambda t: t["t"] == "m"),
    "lang": ("Should it be Arabic?", "Yes", "No, English", lambda t: t["l"] == "ar"),
    "kids": ("Are kids watching too?", "Yes", "No", None),
    "anim": ("Want it animated?", "Yes", "No", lambda t: t["a"]),
    "new": ("From the last 10 years?", "Yes", "No, older", lambda t: t["y"] >= THIS_YEAR - 10)}
# id: (question, how eagerly to ask it)
MOODS = {
    "comedy": ("Want to laugh?", 1.6), "action": ("In the mood for action?", 1.3), "heist": ("How about a heist?", 1.8), "crime": ("Want a crime story?", 1),
    "thriller": ("Something tense?", 1), "mystery": ("Want a mystery?", 1), "horror": ("Want to be scared?", 1.4), "scifi": ("Sci-fi tonight?", 1),
    "fantasy": ("Magic and fantasy?", 1), "adventure": ("Up for an adventure?", 1), "romance": ("Want a love story?", 1.3), "truestory": ("Want a true story?", 1.2),
    "history": ("History or war?", 1), "superhero": ("Superheroes?", 1.2), "sports": ("Something about sports?", 1), "documentary": ("Want a documentary?", .9),
    "drama": ("Ready for a serious drama?", .6), "anime": ("How about anime?", 1.5)}
QUESTIONS = {**{k: v[:3] for k, v in FIRST.items()}, **{k: (v[0], "Yes", "No") for k, v in MOODS.items()}}


def split(titles, qid):
    """(titles left after yes, titles left after no)"""
    if qid == "kids":  # "no" rules nothing out
        return [t for t in titles if "family" in t["k"] and not {"horror", "thriller", "crime"} & set(t["k"])], titles
    test = FIRST[qid][3] if qid in FIRST else lambda t: qid in t["k"]
    return [t for t in titles if test(t)], [t for t in titles if not test(t)]


def next_question(titles, asked, yes):
    def fair(qid):
        return qid not in asked and all(len(side) >= PICKS for side in split(titles, qid))
    for qid in ("type", "lang", "kids", "anim"):
        if fair(qid):
            return qid
    if yes < 2 and sum(q in MOODS for q in asked) < 4 and len(titles) > PICKS * 2:
        best = [(min(map(len, split(titles, q))) * MOODS[q][1], q) for q in MOODS if fair(q)]
        if best:
            return max(best)[1]
    return "new" if fair("new") else None


def card(cid, name, about):
    return {"id": f"pick:ask-{cid}", "type": "movie", "name": name, "poster": f"{ASK}/{cid}.png", "posterShape": "poster", "description": about}


def show(t):
    return {"id": t["id"], "type": "movie" if t["t"] == "m" else "series", "name": t["n"], "poster": f"{pick.IMG}w500{t['p']}", "posterShape": "poster",
            "releaseInfo": str(t["y"] or ""), "description": t["d"], **({"imdbRating": str(t["r"])} if t["r"] else {})}


def build(titles, seed):
    """{path: text} for every step, every question card and the picks."""
    dice, files, cards = random.Random(seed), {}, {}

    def emit(kind, code, metas):
        text = json.dumps({"metas": metas}, ensure_ascii=False, separators=(",", ":"))
        for typed in (code, code.capitalize()):  # phone keyboards start with a capital
            files[f"catalog/{kind}/ask/search={typed}.json"] = text

    def step(code, left, asked, yes):
        qid = next_question(left, asked, yes)
        if qid:
            text, y, n = QUESTIONS[qid]
            emit("movie", code, [cards.setdefault(qid, card(qid, f"{text} Y = {y}, N = {n}", "Stay in Search. Add a Y or an N to what you typed to answer."))])
            a, b = split(left, qid)
            step(code + "y", a, asked + [qid], yes + (qid in MOODS))
            step(code + "n", b, asked + [qid], yes)
            return
        order = dice.sample(left, len(left))
        for i in range(SETS):
            some = order[i * PICKS:(i + 1) * PICKS]
            if not some:
                break
            more = [cards.setdefault("more", card("more", "None of these? Add an N", "Stay in Search and add an N to what you typed to see different picks."))]
            if i + 1 == SETS or not order[(i + 1) * PICKS:]:
                more = []
            for kind, flag in (("series", "s"), ("movie", "m")):
                found = [show(t) for t in some if t["t"] == flag]
                if found or (more and kind == "movie"):
                    emit(kind, code + "n" * i, found + (more if kind == "movie" else []))

    step(START, titles, [], 0)
    for c in cards.values():
        files[f"meta/movie/{c['id']}.json"] = json.dumps({"meta": {**c, "background": f"{pick.BASE}/back.png"}}, ensure_ascii=False, separators=(",", ":"))
    return files

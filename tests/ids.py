"""What TMDB says about the ids of every show we link (run by hand)."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import update as u
for s in json.loads(u.DB.read_text("utf8"))["shows"].values():
    if s.get("tmdb"):
        d = u.tmdb(f"tv/{s['tmdb']}", append_to_response="external_ids,videos,credits,recommendations")
        print("IDS", s["tmdb"], s["name"], d["external_ids"].get("imdb_id"), "videos", len(d["videos"]["results"]), "cast", len(d["credits"]["cast"]), "recs", len(d["recommendations"]["results"]))

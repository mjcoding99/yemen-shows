"""Looks up YouTube channels by name (run by hand, results in the log)."""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import update as u
CTX = {"client": {"clientName": "WEB", "clientVersion": f"2.{u.NOW:%Y%m%d}.00.00", "hl": "en", "gl": "US"}}
for q in sys.argv[1].split("|"):
    print("CH ##", q)
    n = 0
    for x in u.walk(u.http("https://www.youtube.com/youtubei/v1/search?prettyPrint=false", {"context": CTX, "query": q, "params": "EgIQAg=="})):
        c = isinstance(x, dict) and x.get("channelRenderer")
        if c:
            s = json.dumps(c, ensure_ascii=False)
            print("CH", c["channelId"], c["title"]["simpleText"], "|", *re.findall(r'"simpleText": "([^"]*(?:subscribers|@)[^"]*)"', s)[:2], "| verified" if "VERIFIED" in s else "")
            n += 1
            if n == 3:
                break

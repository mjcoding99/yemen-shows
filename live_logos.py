"""Square tiles for the live channel rows. Logos come in every shape and on see-through
backgrounds, so each one is fitted onto a white square once and served from this site."""
import io, json, pathlib, time, urllib.request
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "docs" / "tiles" / "live"
OUT.mkdir(parents=True, exist_ok=True)
for key, url in json.loads((ROOT / "data" / "live_logos.json").read_text("utf8")).items():
    dest = OUT / f"{key}.webp"
    if dest.exists():
        continue
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (yemen-shows tiles)"})
            im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=30).read())).convert("RGBA")
            im = im.crop(im.getchannel("A").getbbox())
            k = min(432 / im.width, 432 / im.height)
            im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
            tile = Image.new("RGBA", (512, 512), "white")
            tile.alpha_composite(im, ((512 - im.width) // 2, (512 - im.height) // 2))
            tile.convert("RGB").save(dest, quality=88)
            print("made", key)
            break
        except Exception as e:
            print("failed", key, type(e).__name__, e)
            time.sleep(5)

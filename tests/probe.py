import json, pathlib, re, sys, urllib.request, urllib.parse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import update as u, kids as k
CTX={"client":{"clientName":"WEB","clientVersion":f"2.{u.NOW:%Y%m%d}.00.00","hl":"en","gl":"US"}}
def safe(f):
    try: f()
    except Exception as e: print("ERR",repr(e)[:150])
def chans(q):
    print("CH ##",q); n=0
    for x in u.walk(u.http("https://www.youtube.com/youtubei/v1/search?prettyPrint=false",{"context":CTX,"query":q,"params":"EgIQAg=="})):
        c=x.get("channelRenderer")
        if c:
            s=json.dumps(c,ensure_ascii=False)
            print("CH",c["channelId"],c["title"]["simpleText"],"|",*re.findall(r'"simpleText": "([^"]*(?:subscribers|@)[^"]*)"',s)[:2],"| verified" if "VERIFIED" in s else ""); n+=1
            if n==4: break
for q in ["Jad w Laila جاد وليلى كرتون","مشاري العفاسي","القرآن الكريم سعد الغامدي","عبدالباسط عبدالصمد القناة الرسمية","ماهر المعيقلي القرآن","ياسر الدوسري القرآن","Quran recitation for sleep calm","قناة القرآن الكريم مكة بث","Omar Hisham Al Arabi","كرتون سبيستون","براعم قناة","كرتون الأنبياء للأطفال قصص","قصص الحيوان في القرآن","قصص أطفال قبل النوم","ذا فيكسيز بالعربي","بلوي بالعربي Bluey Arabic","باو باترول بالعربي","نمبربلوكس بالعربي","سراج قناة كرتون","Super Simple Bedtime lullaby","Moonbug bedtime","بكار كرتون رمضان","كرتون رمضان للأطفال"]: safe(lambda:chans(q))
R=re.compile(r"رمضان|ramadan",re.I); B=re.compile(r"bedtime|sleep|lullab|calm|good ?night|relax|wind ?down|نوم|تهويد|هادئ",re.I)
for slug,(cid,name,_) in {**k.ARABIC,**k.ISLAMIC,**k.ENGLISH}.items():
    def f():
        for pid,t,b in u.youtube(cid,"EglwbGF5bGlzdHPyBgQKAkIA",pages=5,lang=("en","US")):
            if R.search(t or "") or B.search(t or ""): print("PL",slug,pid,t,b)
    safe(f)
def wd():
    for q in ["Q102427","Q106291","Q105304","Q179808"]:
        s='SELECT ?l ?i ?t WHERE { wd:%s rdfs:label ?l. FILTER(lang(?l)="en") ?f p:P166 ?s. ?s ps:P166 wd:%s. ?f wdt:P345 ?i. OPTIONAL{?s pq:P585 ?t} }'%(q,q)
        r=json.load(urllib.request.urlopen(urllib.request.Request("https://query.wikidata.org/sparql?format=json&query="+urllib.parse.quote(s),headers={"User-Agent":"yemen-shows add-on (github.com/mjcoding99/yemen-shows)"}),timeout=60))["results"]["bindings"]
        print("WD",q,len(r),r[0]["l"]["value"] if r else "", sorted({(x.get("t",{}).get("value","")[:4],x["i"]["value"]) for x in r})[-5:])
safe(wd)
NAMES="""Fast & Furious|Mission: Impossible|John Wick|James Bond|Bourne|Die Hard|Rush Hour|Bad Boys|Taken|The Equalizer|The Dark Knight|Spider-Man|Spider-Man: Spider-Verse|The Amazing Spider-Man|X-Men|The Wolverine|Deadpool|The Avengers|Iron Man|Captain America|Thor|Guardians of the Galaxy|Ant-Man|Harry Potter|The Lord of the Rings|The Hobbit|Star Wars|Jurassic Park|Planet of the Apes|The Matrix|Dune|Pirates of the Caribbean|The Hunger Games|Ocean's|Now You See Me|The Godfather|Knives Out|Rocky|Creed|Toy Story|Shrek|Ice Age|Despicable Me|Minions|How to Train Your Dragon|Kung Fu Panda|Cars|Home Alone|الفيل الأزرق|ولاد رزق|الجزيرة|Blue Elephant|Sons of Rizk"""
for n in NAMES.split("|"):
    safe(lambda:print("CO",n,[(x["id"],x["name"]) for x in u.tmdb("search/collection",query=n,language="en-US")["results"][:5]]))
for a,b in (("2027-01-25","2027-03-10"),("2026-02-10","2026-03-20")):
    def f():
        r=u.tmdb("discover/tv",language="ar",with_original_language="ar",sort_by="popularity.desc",**{"first_air_date.gte":a,"first_air_date.lte":b}); print("RM",a,r["total_results"],[(x["id"],x["name"],x.get("first_air_date"),x.get("origin_country"),bool(x.get("poster_path"))) for x in r["results"]])
    safe(f)
for d in range(1940,2000,10):
    def f():
        r=u.tmdb("discover/movie",language="ar",with_original_language="ar",sort_by="vote_count.desc",**{"primary_release_date.gte":f"{d}-01-01","primary_release_date.lte":f"{d+9}-12-31"}); print("AC",d,r["total_results"],[(x["title"],x["vote_count"],x["vote_average"]) for x in r["results"][:20]])
    safe(f)
for n in ["ولاد رزق","الفيل الأزرق","الجزيرة","الباشا تلميذ","عمر وسلمى","كيرة والجن","أبو علي","حرب كرموز","هيبتا","بوحة"]:
    safe(lambda:print("MV",n,[(x["id"],x["title"],x.get("release_date")) for x in u.tmdb("search/movie",query=n,language="ar")["results"][:5]]))

import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import update as u

T = [("مسلسل دروب المرجلة 3 | الحلقة 29 التاسعة والعشرين | صلاح الوافي | رمضان 1447هـ 2026م", "دروب المرجلة", 3, 29, 2026),
     ("مسلسل دروب المرجلة | الحلقة  29 | صلاح الوافي | 4K | رمضان 2024م 1445هـ", "دروب المرجلة", None, 29, 2024),
     ("لصوص العمارة | الحلقة 01  | صلاح الوافي سالي حمادة", "لصوص العمارة", None, 1, None),
     ("عيال صالح | الحلقة 01 | شبح الديون | 4K", "عيال صالح", None, 1, None),
     ("الزوجة السابعة | الحلقة 20 العشرين والأخيرة | رمضان 1447ه", "الزوجة السابعة", None, 20, 2026),
     ("مسلسل عيال قحطان | بطولة الفنان قاسم عمر | الحلقة الاولى 4K", "عيال قحطان", None, 1, None),
     ("مسلسل غربة البن - الجزء الثاني | الحلقة ٥", "غربة البن", None, 5, None),
     ("مسلسل غربة البن الجزء الثاني | الحلقة 12", "غربة البن", 2, 12, None)]


def test_titles():
    for t, name, season, ep, year in T:
        assert u.show_name(t) == (name, season), (t, u.show_name(t))
        assert u.episode_no(t) == ep, t
        assert u.year_of(t) == year, (t, u.year_of(t))


def test_clips_are_skipped():
    for t in ["شيلة / حنين قلبي", "مسلسل دروب المرجلة 3 | ملخص الحلقة 29", "تسريب من الحلقة القادمة"]:
        assert not u.good(t, "40:00")
    assert not u.good("مسلسل دروب المرجلة 3 | الحلقة 2", "4:20")


def test_same_name_spelled_differently():
    assert u.key("دروب المرجلة") == u.key("دروب المرجله") and u.key("أبواب مغلقة") == u.key("ابواب مغلقه")


if __name__ == "__main__":
    for f in [test_titles, test_clips_are_skipped, test_same_name_spelled_differently]:
        f()
    print("ok")

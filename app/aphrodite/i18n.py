"""Arayüz metinleri: İngilizce (varsayılan, yedek) ve Türkçe. `tr(anahtar)`; eksik anahtar İngilizceye, o da yoksa anahtarın kendisine düşer."""
from __future__ import annotations

LANGS = ("en", "tr")
DEFAULT_LANG = "en"
_lang = DEFAULT_LANG

STRINGS: dict[str, dict[str, str]] = {
    "en": {
        # durum paneli
        "bar.hunger": "Hunger", "bar.thirst": "Thirst", "bar.energy": "Energy", "bar.mood": "Mood", "bar.toilet": "Toilet", "bar.claws": "Claws",
        "btn.food": "Give food", "btn.water": "Give water", "btn.litter": "Clean litter",
        "tip.minimize": "Minimize to edge", "tip.tuck": "Tuck back into the edge", "tip.restore": "Restore panel", "tip.close": "Close",
        "tip.lang.en": "English", "tip.lang.tr": "Türkçe",
        "retro.title": "AFRODIT      DAY {n}", "retro.hunt": "HUNT", "retro.totals": "FOOD {m}  WATER {d}  LITTER {l}",
        "diary.title": "Afrodit's day",
        "mood.happy": "Happy", "mood.calm": "Calm", "mood.dull": "Gloomy",
        "badge.day": "Day {n}", "badge.hunter": "Hunter ×{n}", "badge.full": "Full", "badge.clean": "Clean", "badge.lively": "Lively",
        # anı defteri
        "diary.hunted.one": "hunted {n} time", "diary.hunted.other": "hunted {n} times",
        "diary.ate.one": "ate {n} time", "diary.ate.other": "ate {n} times",
        "diary.drank.one": "drank {n} time", "diary.drank.other": "drank {n} times",
        "diary.litter.one": "used the litter box {n} time", "diary.litter.other": "used the litter box {n} times",
        "diary.today": "Today she {parts}.", "diary.quiet": "A quiet day so far.",
        "diary.very_thirsty": "She looks very thirsty.", "diary.thirsty": "She looks a little thirsty.", "diary.hungry": "She is hungry.",
        "diary.toilet": "She wants to use the litter box.", "diary.sleepy": "She is sleepy.", "diary.good_mood": "She is in a good mood.",
        "diary.calm": "She looks calm.", "diary.now": "Right now she is {activity}.", "diary.days": "Day {n} together.",
        # etkinlik cümleleri
        "act.walk": "walking", "act.stand": "standing", "act.sit": "sitting", "act.loaf": "loafing", "act.sit_corner": "sitting in the corner",
        "act.loaf_front": "watching you", "act.kneading": "kneading", "act.run": "running", "act.eat": "eating", "act.drink": "drinking",
        "act.sleep": "sleeping", "act.sleep_curl": "curled up asleep", "act.sleep_front": "sleeping", "act.stalk": "stalking",
        "act.crouch": "lying in ambush", "act.pounce": "pouncing", "act.pounced": "caught her prey", "act.hunt": "hunting",
        "act.pet": "being petted", "act.litter": "in the litter box", "act.litter_up": "in the litter box", "act.litter_hood": "inside the litter box",
        "act.relaxing": "relaxing",
        "act.sp.sit_wait_bowl": "waiting by the empty bowl", "act.sp.wall_scratch": "sharpening her claws", "act.sp.walk_to_run": "starting to run",
        # tepsi menüsü
        "tray.status": "Status", "tray.game_food": "Give food…", "tray.game_water": "Give water…", "tray.game_litter": "Clean litter…",
        "tray.quick": "Quick fill", "tray.fill_all": "Fill all", "tray.food": "Food", "tray.water": "Water", "tray.litter_clean": "Clean litter",
        "tray.bowl_color": "Bowl color", "tray.litter_box": "Litter box", "tray.panel_style": "Panel style",
        "tray.panel_min": "Panel: tuck into edge (minimal)", "tray.showcase": "Show all animations", "tray.showcase_stop": "Stop showcase",
        "tray.hide": "Hide", "tray.show": "Show", "tray.sleep": "Put to sleep", "tray.wake": "Wake up", "tray.autostart": "Start on login", "tray.quit": "Quit",
        "tray.tip_showcase": "Afrodit showcase {n}/{total}: {name} ({group})",
        "theme.retro": "Retro game", "theme.diary": "Diary", "theme.card": "Character card",
    },
    "tr": {
        "bar.hunger": "Açlık", "bar.thirst": "Susuzluk", "bar.energy": "Enerji", "bar.mood": "Keyif", "bar.toilet": "Tuvalet", "bar.claws": "Tırnak",
        "btn.food": "Mama ver", "btn.water": "Su ver", "btn.litter": "Kumu temizle",
        "tip.minimize": "Kenara küçült", "tip.tuck": "Kenara geri yasla", "tip.restore": "Paneli geri getir", "tip.close": "Kapat",
        "tip.lang.en": "English", "tip.lang.tr": "Türkçe",
        "retro.title": "AFRODİT      GÜN {n}", "retro.hunt": "AV", "retro.totals": "MAMA {m}  SU {d}  KUM {l}",
        "diary.title": "Afrodit'in günü",
        "mood.happy": "Neşeli", "mood.calm": "Sakin", "mood.dull": "Keyifsiz",
        "badge.day": "{n}. gün", "badge.hunter": "Avcı ×{n}", "badge.full": "Tok", "badge.clean": "Temiz", "badge.lively": "Hareketli",
        "diary.hunted.one": "{n} kez avlandı", "diary.hunted.other": "{n} kez avlandı",
        "diary.ate.one": "{n} kez yemek yedi", "diary.ate.other": "{n} kez yemek yedi",
        "diary.drank.one": "{n} kez su içti", "diary.drank.other": "{n} kez su içti",
        "diary.litter.one": "{n} kez kum kabını kullandı", "diary.litter.other": "{n} kez kum kabını kullandı",
        "diary.today": "Bugün {parts}.", "diary.quiet": "Şimdilik sakin bir gün.",
        "diary.very_thirsty": "Çok susamış görünüyor.", "diary.thirsty": "Biraz susamış görünüyor.", "diary.hungry": "Acıkmış.",
        "diary.toilet": "Kum kabına gitmek istiyor.", "diary.sleepy": "Uykusu var.", "diary.good_mood": "Keyfi yerinde.",
        "diary.calm": "Sakin görünüyor.", "diary.now": "Şu an {activity}.", "diary.days": "Birlikte {n}. gün.",
        "act.walk": "yürüyor", "act.stand": "ayakta duruyor", "act.sit": "oturuyor", "act.loaf": "ekmek gibi yatıyor", "act.sit_corner": "köşede oturuyor",
        "act.loaf_front": "seni izliyor", "act.kneading": "yoğuruyor", "act.run": "koşuyor", "act.eat": "yemek yiyor", "act.drink": "su içiyor",
        "act.sleep": "uyuyor", "act.sleep_curl": "kıvrılıp uyuyor", "act.sleep_front": "uyuyor", "act.stalk": "sinsice yaklaşıyor",
        "act.crouch": "pusuda", "act.pounce": "atılıyor", "act.pounced": "avını yakaladı", "act.hunt": "avlanıyor",
        "act.pet": "seviliyor", "act.litter": "kum kabında", "act.litter_up": "kum kabında", "act.litter_hood": "kapalı kum kabının içinde",
        "act.relaxing": "dinleniyor",
        "act.sp.sit_wait_bowl": "boş mama kabının başında bekliyor", "act.sp.wall_scratch": "tırnaklarını bileyliyor", "act.sp.walk_to_run": "koşmaya başlıyor",
        "tray.status": "Durum", "tray.game_food": "Mama ver…", "tray.game_water": "Su ver…", "tray.game_litter": "Kumu temizle…",
        "tray.quick": "Hızlı doldur", "tray.fill_all": "Hepsini doldur", "tray.food": "Mama", "tray.water": "Su", "tray.litter_clean": "Kumu temizle",
        "tray.bowl_color": "Kap rengi", "tray.litter_box": "Kum kabı", "tray.panel_style": "Panel stili",
        "tray.panel_min": "Panel: kenara yasla (minimal)", "tray.showcase": "Tüm hareketleri göster", "tray.showcase_stop": "Gösteriyi durdur",
        "tray.hide": "Gizle", "tray.show": "Göster", "tray.sleep": "Uyut", "tray.wake": "Uyandır", "tray.autostart": "Oturum açılınca başlat", "tray.quit": "Çık",
        "tray.tip_showcase": "Afrodit gösterisi {n}/{total}: {name} ({group})",
        "theme.retro": "Retro oyun", "theme.diary": "Günlük", "theme.card": "Karakter kartı",
    },
}


def set_lang(lang: str) -> str:
    """Dili ayarlar (bilinmeyen dil varsayılana düşer); ayarlanan dili döner."""
    global _lang
    _lang = lang if lang in LANGS else DEFAULT_LANG
    return _lang


def get_lang() -> str:
    return _lang


def tr(key: str, **fmt) -> str:
    s = STRINGS.get(_lang, {}).get(key) or STRINGS[DEFAULT_LANG].get(key) or key
    return s.format(**fmt) if fmt else s


def trn(key: str, n: int) -> str:
    """Çoğul: `key.one` (n == 1) ya da `key.other`."""
    return tr(f"{key}.{'one' if n == 1 else 'other'}", n=n)


def upper(s: str) -> str:
    """Büyük harfe çevirme; Türkçede i → İ, ı → I."""
    return s.replace("i", "İ").replace("ı", "I").upper() if _lang == "tr" else s.upper()

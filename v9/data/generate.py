"""Synthetic V9 benchmark: five input fields, separate labels and a separate audit trail.

Two phases. First, episodes of sender behaviour produce time slots (who, when,
where, what kind). Slots are sorted, numbered by arrival (seq) and split by time
70/10/10/10. Second, text is written for each slot from a family that belongs
to the slot's split, so no sentence skeleton is shared between splits.
Everything is driven by one seeded random generator: same arguments, same bytes.
"""
from collections import Counter
from hashlib import sha256
import json
import math
import random
import re
import unicodedata

from . import bank

SPLITS = ("train", "calibration", "validation", "test")
CUTS = (70, 80, 90)
START = 1767200400  # 2026-01-01 00:00 Asia/Ho_Chi_Minh
BOX = (105.78, 105.90, 20.98, 21.08)
CATEGORY_WEIGHTS = {1: .10, 2: .08, 3: .14, 4: .10, 5: .12, 6: .07, 7: .20, 8: .08, 9: .11}
NIGHT = {3, 7}
INPUT_FIELDS = ("text", "timestamp", "longitude", "latitude", "userid")
LABEL_FIELDS = ("is_spam", "category", "categories_extra", "spam_type")
AUDIT_FIELDS = ("seq", "split", "persona", "episode", "family", "establishment")

# name, weight, expected legitimate messages, expected spam messages per episode
EPISODES = (
    ("citizen", .62, 1.0, 0.0),
    ("group", .05, 5.5, 0.0),
    ("repeat", .03, 8.0, 0.0),
    ("tester", .04, 0.0, 1.0),
    ("advertiser", .03, 0.0, 1.0),
    ("spammer", .03, 3.8, 5.7),
    ("bot", .01, 0.0, 30.0),
)

ABBREVIATIONS = {"không": ["ko", "k", "hok"], "được": ["dc", "đc"], "người": ["ng"],
                 "quá": ["wa", "qá"], "giờ": ["h"], "với": ["vs"], "đêm": ["đem"],
                 "bị": ["bi"], "rồi": ["r"], "đề nghị": ["dn", "đề nghi"]}


def _plain(s):
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in s if not unicodedata.combining(c))


def _split_of(key):
    h = int(sha256(repr(key).encode()).hexdigest(), 16) % 100
    return next((i for i, c in enumerate(CUTS) if h < c), 3)


def _uid(seed, k):
    return sha256(f"v9:{seed}:{k}".encode()).hexdigest()[:20]


class _Gen:
    def __init__(self, n, seed, spam_rate, days):
        if n < 200:
            raise ValueError("cần ít nhất 200 tin")
        if not 0 < spam_rate < 0.9:
            raise ValueError("spam_rate phải trong (0, 0.9)")
        self.rng = random.Random(seed)
        self.seed, self.n, self.days = seed, n, days
        legit = sum(w * l for _, w, l, s in EPISODES)
        spam = sum(w * s for _, w, l, s in EPISODES)
        factor = spam_rate * legit / ((1 - spam_rate) * spam)
        # Spam-carrying episodes are scaled to reach the requested message share.
        self.episodes = [(name, w * (factor if s else 1)) for name, w, l, s in EPISODES]
        self.users = 0
        self.homes = {}
        self.pool = [self.user() for _ in range(max(50, n // 3))]
        cats = list(CATEGORY_WEIGHTS)
        self.shops = []
        for k in range(max(60, n // 40)):
            # Two establishments per group first, so small samples cover all nine.
            c = cats[k % 9] if k < 18 else self.rng.choices(cats, [CATEGORY_WEIGHTS[k] for k in cats])[0]
            self.shops.append((c, self.rng.choice(bank.ESTABLISHMENTS[c]), self.point()))
        self.by_cat = {c: [i for i, s in enumerate(self.shops) if s[0] == c] for c in cats}
        self.slots = []

    def point(self):
        r = self.rng
        return round(r.uniform(*BOX[:2]), 6), round(r.uniform(*BOX[2:]), 6)

    def user(self):
        self.users += 1
        uid = _uid(self.seed, self.users)
        self.homes[uid] = self.point()
        return uid

    def near(self, p, sigma=0.0008):
        return round(p[0] + self.rng.gauss(0, sigma), 6), round(p[1] + self.rng.gauss(0, sigma), 6)

    def where(self, uid, shop):
        r = self.rng
        if r.random() < .15:
            return None
        return self.near(self.shops[shop][2]) if r.random() < .7 else self.near(self.homes[uid], .0003)

    def when(self, cat, day=None):
        r = self.rng
        day = r.randrange(self.days) if day is None else day
        if cat in NIGHT and r.random() < .8:
            hour = r.choice([21, 22, 22, 23, 23, 24, 24, 25, 26])
        elif cat is None:
            hour = r.randrange(24)
        else:
            hour = r.randint(7, 21)
        return START + day * 86400 + hour * 3600 + r.randrange(3600)

    def add(self, ts, uid, persona, episode, kind, shop=None, point=None, group=None):
        cat = self.shops[shop][0] if shop is not None and kind in ("legit", "PRANK", "copy") else None
        self.slots.append(dict(ts=ts, uid=uid, persona=persona, episode=episode, kind=kind,
                               shop=shop, cat=cat, point=point, group=group, order=len(self.slots)))

    def shop(self, cats=None):
        r = self.rng
        if cats:
            return r.choice([i for c in cats for i in self.by_cat[c]] or range(len(self.shops)))
        return r.randrange(len(self.shops))

    def episode(self, k):
        r = self.rng
        name = r.choices([e for e, _ in self.episodes], [w for _, w in self.episodes])[0]
        if name == "citizen":
            uid, s = r.choice(self.pool), self.shop()
            self.add(self.when(self.shops[s][0]), uid, name, k, "legit", s, self.where(uid, s))
        elif name == "group":
            s = self.shop()
            t0 = self.when(self.shops[s][0])
            for uid in r.sample(self.pool, r.randint(3, 8)):
                self.add(t0 + r.randrange(3600), uid, name, k, "legit", s, self.where(uid, s))
        elif name == "repeat":
            uid, s = self.user(), self.shop(NIGHT)
            for day in sorted(r.sample(range(self.days), min(self.days, r.randint(4, 12)))):
                self.add(self.when(self.shops[s][0], day), uid, name, k, "legit", s, self.where(uid, s))
        elif name == "tester":
            uid = r.choice(self.pool)
            self.add(self.when(None), uid, name, k, "NONSENSE", point=self.where(uid, self.shop()))
        elif name == "advertiser":
            uid = self.user()
            self.add(self.when(None), uid, name, k, "ADVERTISING", point=self.near(self.homes[uid], .003))
        elif name == "spammer":
            uid, day = self.user(), r.randrange(self.days)
            for _ in range(r.randint(4, 15)):
                d = min(self.days - 1, day + r.randrange(7))
                if r.random() < .4:
                    s = self.shop()
                    self.add(self.when(self.shops[s][0], d), uid, name, k, "legit", s, self.where(uid, s))
                else:
                    kind = r.choices(["ADVERTISING", "PRANK", "HARASSMENT", "NONSENSE"], [4, 3, 2, 1])[0]
                    s = self.shop() if kind == "PRANK" else None
                    self.add(self.when(None, d), uid, name, k, kind, s, self.near(self.homes[uid], .002))
        else:
            mode = r.choices(["fixed", "per_burst", "per_message"], [60, 25, 15])[0]
            uid = self.user()
            fixed = None if r.random() < .4 else self.point()
            for b in range(r.randint(1, 3)):
                if mode == "per_burst" and b:
                    uid = self.user()
                copy = r.random() < .5
                s = self.shop() if copy else None
                t = self.when(None)
                for _ in range(r.randint(5, 25)):
                    if mode == "per_message":
                        uid = self.user()
                    self.add(t, uid, name, k, "copy" if copy else "FLOOD", s, fixed, group=(k, b))
                    t += r.choice([0, 0, 1, 1, 2, 3, 5, 8])

    def run(self):
        k = 0
        while len(self.slots) < self.n:
            self.episode(k)
            k += 1
        self.slots.sort(key=lambda s: (s["ts"], s["order"]))
        n = len(self.slots)
        ts = [s["ts"] for s in self.slots]
        cuts = []
        for c in CUTS:
            j = n * c // 100
            while 0 < j < n and ts[j - 1] == ts[j]:
                j -= 1
            cuts.append(j)
        for i, slot in enumerate(self.slots):
            slot["seq"] = i
            slot["split"] = sum(i >= j for j in cuts)
        self.families = self.index_families()
        return self.write()

    def index_families(self):
        fam = {}
        for c, types in bank.ESTABLISHMENTS.items():
            for e in types:
                for b in range(len(bank.BEHAVIOURS[c])):
                    for st in range(len(bank.STRUCTURES)):
                        key = ("report", c, b, e, st)
                        fam.setdefault((c, e, _split_of(key)), []).append(key)
        return fam

    def fill(self, template, **kw):
        r = self.rng
        s = r.choice(bank.STREETS)
        values = dict(n=r.randint(1, 200), m=r.randint(1, 60), s=s, h=r.choice([21, 22, 23, 1, 2]),
                      phone="09" + "".join(str(r.randrange(10)) for _ in range(8)),
                      k=r.randint(1, 9), name=r.choice(bank.NAMES))
        values.update(kw)
        if "{place}" in template and "place" not in kw:
            values["place"] = r.choice(bank.PLACES).format(**values)
        if "{place2}" in template:
            values["place2"] = r.choice(bank.PLACES).format(**values).split(" ", 1)[-1]
        return template.format(**values)

    def report(self, slot):
        """Legitimate-looking report text, its family, and an optional extra category."""
        r = self.rng
        c, e, _ = self.shops[slot["shop"]]
        split = slot["split"]
        if r.random() < .12 and _split_of(("short", c, e)) == split:
            return self.fill(bank.SHORT[c], est=e), ("short", c, e), ""
        keys = self.families.get((c, e, split)) or [k for sp in range(4) for k in self.families.get((c, e, sp), [])]
        key = r.choice(keys)
        _, _, b, _, st = key
        beh, extra = bank.BEHAVIOURS[c][b], ""
        pairs = [x for p, x in bank.EXTRA_PAIRS if p == c]
        if pairs and r.random() < .15:
            x = r.choice(pairs)
            beh += " và " + r.choice(bank.BEHAVIOURS[x])
            extra = str(x)
        text = self.fill(bank.STRUCTURES[st], op=r.choice(bank.OPENERS), est=e, beh=beh,
                         time=self.fill(r.choice(bank.TIMES)), cl=r.choice(bank.CLOSERS))
        return text, key, extra

    def spam_text(self, kind, slot):
        r = self.rng
        if kind == "ADVERTISING":
            pool = [i for i in range(len(bank.ADVERTISING)) if _split_of(("ad", i)) == slot["split"]]
            i = r.choice(pool or range(len(bank.ADVERTISING)))
            return self.fill(bank.ADVERTISING[i]), ("ad", i)
        if kind == "NONSENSE":
            i = r.randrange(len(bank.NONSENSE))
            return self.fill(bank.NONSENSE[i]), ("nonsense", i)
        if kind == "HARASSMENT":
            i = r.randrange(len(bank.HARASSMENT))
            return self.fill(bank.HARASSMENT[i]), ("harassment", i)
        c, e, _ = self.shops[slot["shop"]]
        options = [i for i, (pc, _) in enumerate(bank.PRANK) if pc == c] or range(len(bank.PRANK))
        i = r.choice(options)
        slot["cat"] = bank.PRANK[i][0]
        return self.fill(bank.PRANK[i][1], est=e), ("prank", i)

    def noise(self, text):
        r = self.rng
        if r.random() < .3:
            for word, subs in ABBREVIATIONS.items():
                if word in text and r.random() < .6:
                    text = re.sub(rf"\b{word}\b", r.choice(subs), text)
        if r.random() < .25:
            text = _plain(text)
        if r.random() < .08 and len(text) > 8:
            i = r.randrange(len(text) - 1)
            text = text[:i] + text[i + 1] + text[i] + text[i + 2:]
        if r.random() < .3:
            text = text.lower()
        elif r.random() < .02:
            text = text.upper()
        text = re.sub(r"\s+([.,])", r"\1", " ".join(text.split()))
        return re.sub(r"^[,.:]\s*", "", text).strip(" ,") or text

    def write(self):
        inputs, labels, audit = [], [], []
        floods = {}
        for slot in self.slots:
            kind, extra = slot["kind"], ""
            if slot["group"] is not None:
                if slot["group"] not in floods:
                    floods[slot["group"]] = (self.report(slot)[:2] if kind == "copy"
                                             else self.spam_text("ADVERTISING", slot))
                text, family = floods[slot["group"]]
                if self.rng.random() < .3:  # small edits defeat exact matching
                    text = re.sub(r"\d+", lambda m: str(self.rng.randint(1, 200)), text, count=1)
                spam_type = "FLOOD"
            elif kind == "legit":
                text, family, extra = self.report(slot)
                text, spam_type = self.noise(text), ""
            else:
                text, family = self.spam_text(kind, slot)
                if kind != "NONSENSE":
                    text = self.noise(text)
                spam_type = kind
            p = slot["point"]
            inputs.append(dict(text=text, timestamp=slot["ts"],
                               longitude="" if p is None else p[0], latitude="" if p is None else p[1],
                               userid=slot["uid"]))
            labels.append(dict(is_spam=int(bool(spam_type)), category=slot["cat"] or "",
                               categories_extra=extra if not spam_type else "", spam_type=spam_type))
            audit.append(dict(seq=slot["seq"], split=SPLITS[slot["split"]], persona=slot["persona"],
                              episode=slot["episode"], family="|".join(map(str, family)),
                              establishment="" if slot["shop"] is None else slot["shop"]))
        return inputs, labels, audit


def generate(n=120_000, seed=20261215, spam_rate=0.15, days=90):
    """Return (inputs, labels, audit) lists of dicts, ordered by arrival."""
    return _Gen(n, seed, spam_rate, days).run()


def checksum(items, fields):
    h = sha256()
    for item in items:
        h.update(json.dumps([item[f] for f in fields], ensure_ascii=False).encode())
    return h.hexdigest()


def summary(inputs, labels, audit):
    """Counts per split and a check that no family crosses splits."""
    stats = {}
    for split in SPLITS:
        idx = [i for i, a in enumerate(audit) if a["split"] == split]
        stats[split] = dict(
            n=len(idx), spam=sum(labels[i]["is_spam"] for i in idx),
            users=len({inputs[i]["userid"] for i in idx}),
            missing_gps=sum(inputs[i]["latitude"] == "" for i in idx),
            categories={str(k): v for k, v in sorted(Counter(
                labels[i]["category"] for i in idx if labels[i]["category"] != "").items())},
            spam_types=dict(sorted(Counter(labels[i]["spam_type"] for i in idx if labels[i]["spam_type"]).items())),
            personas=dict(sorted(Counter(audit[i]["persona"] for i in idx).items())))
    splits_of = {}
    for a, lab in zip(audit, labels):
        if not a["family"].startswith(("nonsense", "harassment", "prank")):
            splits_of.setdefault(a["family"], set()).add(a["split"])
    shared = sorted(f for f, s in splits_of.items() if len(s) > 1)
    return dict(n=len(inputs), spam=sum(l["is_spam"] for l in labels),
                users=len({r["userid"] for r in inputs}), splits=stats,
                families=len(splits_of), families_shared_across_splits=len(shared),
                first_timestamp=inputs[0]["timestamp"], last_timestamp=inputs[-1]["timestamp"],
                sha256=dict(inputs=checksum(inputs, INPUT_FIELDS), labels=checksum(labels, LABEL_FIELDS)))

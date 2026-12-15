"""Transparent sender alerts. Rules read the sender profile plus the current report.

Thresholds are starting values for synthetic data and must be tuned on real
traffic. Alerts suggest actions to a human; they never drop a report.
"""

LEVELS = ("NONE", "WATCH", "WARN", "BLOCK_SUGGESTED")

# (level, window, field, minimum count including the current report, reason)
RULES = (
    ("WATCH", "1s", "total", 2, "{n} tin trong 1 giây"),
    ("WATCH", "1h", "total", 5, "{n} tin trong 1 giờ"),
    ("WATCH", "24h", "suspected_spam", 2, "{n} tin bị nghi rác trong 24 giờ"),
    ("WARN", "1m", "total", 5, "{n} tin trong 1 phút"),
    ("WARN", "1h", "total", 10, "{n} tin trong 1 giờ"),
    ("WARN", "1h", "suspected_spam", 3, "{n} tin bị nghi rác trong 1 giờ"),
    ("BLOCK_SUGGESTED", "1h", "total", 20, "{n} tin trong 1 giờ"),
    ("BLOCK_SUGGESTED", "24h", "suspected_spam", 10, "{n} tin bị nghi rác trong 24 giờ"),
)
# Share of suspected reports in 24 h, counted only with enough reports.
SHARE = ("WARN", 4, 0.5)


def alert(profile, current_suspected, rules=RULES, share=SHARE):
    """Return {"level", "reasons"}; counts in reasons include the current report."""
    level, reasons = 0, []
    extra = {"total": 1, "suspected_spam": int(bool(current_suspected))}
    for name, window, field, minimum, text in rules:
        n = profile[window][field] + extra[field]
        if n >= minimum:
            level = max(level, LEVELS.index(name))
            reasons.append((LEVELS.index(name), text.format(n=n)))
    if share:
        name, minimum, ratio = share
        total = profile["24h"]["total"] + 1
        bad = profile["24h"]["suspected_spam"] + extra["suspected_spam"]
        if total >= minimum and bad / total >= ratio:
            level = max(level, LEVELS.index(name))
            reasons.append((LEVELS.index(name), f"{bad}/{total} tin trong 24 giờ bị nghi rác"))
    # Strongest reasons first, one line per distinct message.
    ordered = [r for _, r in sorted(reasons, key=lambda x: -x[0])]
    return {"level": LEVELS[level], "reasons": list(dict.fromkeys(ordered))}

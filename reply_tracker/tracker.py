#!/usr/bin/env python3
"""Outreach reply tracker. Standard library only.

  python tracker.py status [--today YYYY-MM-DD] [--days N]   report + what needs action
  python tracker.py followups [--days N]                      write follow-up drafts to followups/
  python tracker.py backup                                    copy outreach.json to backups/ with a timestamp
  python tracker.py fallback-send FILE.txt                    send via Resend (DRY RUN unless --live)

Statuses: no_reply, replied, auto_reply, bounced, followed_up, closed.
Nothing is ever sent unless fallback-send is run with --live.
"""
import argparse, datetime as dt, json, os, shutil, sys, urllib.request
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE / "outreach.json"
FOLLOW_UP_DAYS = 5


def load():
    return json.loads(DATA.read_text())


def today(arg):
    return dt.date.fromisoformat(arg) if arg else dt.date.today()


def classify(row, now, days):
    age = (now - dt.date.fromisoformat(row["sent"])).days
    s = row["status"]
    if s == "bounced":
        return "FIX ADDRESS / try another contact"
    if s in ("replied", "closed", "followed_up"):
        return "ok"
    if s == "auto_reply":
        return "FOLLOW UP (after out-of-office ends)" if age >= days else "wait"
    return "FOLLOW UP" if age >= days else "wait"


def cmd_status(a):
    now, rows = today(a.today), load()
    counts = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
        print(f'{r["company"]:<24} {r["status"]:<10} {(now - dt.date.fromisoformat(r["sent"])).days:>3}d  {classify(r, now, a.days)}')
    print("\n" + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))


def draft(row):
    return (f"To: {row['email']}\nSubject: Re: {row['subject']}\n\n"
            f"Hello {row['company']} team,\n\n"
            "Following up on my note from a few days ago. I know inboxes fill up, so a one-line "
            "answer is plenty: is reducing manual RFQ clarification work something worth a short call?\n\n"
            "If not the right time, or I have the wrong contact, just say so and I will not follow up again.\n\n"
            "Best regards,\nDevesh K R\nThe Cryptic Controller\n")


def cmd_followups(a):
    now, out = today(a.today), HERE / "followups"
    out.mkdir(exist_ok=True)
    n = 0
    for r in load():
        if classify(r, now, a.days).startswith("FOLLOW UP"):
            slug = r["company"].lower().replace(" ", "-").replace("&", "and")
            (out / f"{slug}.txt").write_text(draft(r))
            n += 1
    print(f"wrote {n} draft(s) to {out} (review before sending)")


def cmd_backup(_):
    dest = HERE / "backups"
    dest.mkdir(exist_ok=True)
    name = dest / f"outreach-{dt.datetime.now():%Y%m%d-%H%M%S}.json"
    shutil.copy(DATA, name)
    print("saved", name)


def cmd_fallback(a):
    lines = Path(a.file).read_text().split("\n", 3)
    to, subject = lines[0].removeprefix("To: "), lines[1].removeprefix("Subject: ")
    body = lines[3] if len(lines) > 3 else ""
    key = os.environ.get("RESEND_API_KEY")
    sender = os.environ.get("RESEND_FROM")
    if not a.live:
        print(f"[dry run] would send to {to!r} subject {subject!r} ({len(body)} chars). Use --live to send.")
        return
    if not key or not sender:
        sys.exit("set RESEND_API_KEY and RESEND_FROM (a verified Resend sender) first")
    req = urllib.request.Request(
        "https://api.resend.com/emails",
        data=json.dumps({"from": sender, "to": [to], "subject": subject, "text": body}).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    print(urllib.request.urlopen(req).read().decode())


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sub = p.add_subparsers(dest="cmd", required=True)
for name, fn in (("status", cmd_status), ("followups", cmd_followups)):
    s = sub.add_parser(name)
    s.add_argument("--today")
    s.add_argument("--days", type=int, default=FOLLOW_UP_DAYS)
    s.set_defaults(fn=fn)
sub.add_parser("backup").set_defaults(fn=cmd_backup)
f = sub.add_parser("fallback-send")
f.add_argument("file")
f.add_argument("--live", action="store_true")
f.set_defaults(fn=cmd_fallback)
a = p.parse_args()
a.fn(a)

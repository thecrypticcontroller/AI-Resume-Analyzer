# Backup plan: outreach replies (as of 2026-12-02)

## Where things stand
17 cold emails sent (Nov 25-29). **0 real replies yet.**
- 3 bounced: APC (`componentsourcing@`), Cornerstone (`info@`) both blocked by Microsoft 365 (550 5.4.1); Pinscale (`support@`) does not exist.
- 1 auto-reply: H&H, back in office Nov 30, so a real reply is still possible.
- 13 silent. Day 7 is the normal follow-up point.

## If replies don't come
1. **Day 5-7: one short follow-up** (`python reply_tracker/tracker.py followups`). Review every draft, then send from Gmail yourself. One follow-up only; stop after that.
2. **Bounces: do not resend to the same address.** Find a named contact (LinkedIn, company site) and use that. Microsoft 365 "access denied" often means the mailbox only accepts internal or allow-listed mail, so a generic `info@` is unlikely to ever work.
3. **Fallback channel:** if Gmail-sent mail looks like it's landing in spam (no replies at all across 13 sends), send through Resend from a verified domain with SPF/DKIM/DMARC. `tracker.py fallback-send FILE` does this, dry-run by default, `--live` plus `RESEND_API_KEY` and `RESEND_FROM` to really send.
4. **Switch channel after 2 touches:** LinkedIn message or phone to the same company.
5. **Backup of sent mail:** run `tracker.py backup` after each batch, and periodically export the Gmail Sent label (Google Takeout) so threads aren't lost.

## Risk checklist
- Gmail free account sending ~17 cold emails/week is fine; do not exceed about 50/day.
- Keep it opt-out friendly: every follow-up says how to stop.
- Don't resend to bounced or opted-out addresses (hurts sender reputation).
- Update `outreach.json` statuses whenever a reply, bounce or opt-out arrives.

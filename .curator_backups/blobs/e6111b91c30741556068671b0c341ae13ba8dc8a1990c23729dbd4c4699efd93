# iCal Sync Options for Notion -> iOS Calendar

## Native Limitation
Notion API has **no iCal feed for databases**. Notion Calendar app connects external calendars (Google/iCloud/Outlook) but doesn't expose database tasks as iCal.

## Option 1: notiontocalendar.com (Recommended, 5-min setup)

**Free tier**: 30 events, 6-hour refresh (Apple schedule)

**Steps**:
1. Login notiontocalendar.com with Notion account
2. Grant access to "task management" database
3. Select `Timeline` (date property) as event date
4. Copy private `.ics` URL (e.g., `https://notiontocalendar.com/ical/xyz.ics`)
5. iPhone: Calendar → Calendars → Add Calendar → Subscribe → paste URL → iCloud

**Result**: Tasks with Timeline appear in iOS Calendar read-only, auto-refresh

## Option 2: Cloudflare Worker + CalDAV (Near real-time)

**Architecture**: Notion webhook → Cloudflare Worker → iCloud CalDAV

**Requires**: 
- iCloud CalDAV URL (iCloud.com → Calendar → Share → CalDAV)
- Cloudflare account

**Result**: Dedicated "Notion" calendar in iCloud, ~1 min sync, two-way not supported (iCloud edits overwritten)

## Option 3: 2sync / Make / n8n (Two-way, overkill for read-only)

Use if need Google Calendar two-way sync.

## Comparison

| Feature | notiontocalendar.com | Cloudflare Worker + CalDAV | 2sync/Make |
|---------|---------------------|---------------------------|------------|
| Setup time | 5 min | 30-60 min | 15-30 min |
| Refresh rate | ~6 hours | ~1 min | Configurable |
| Cost | Free (30 events) | Free (CF Workers) | Freemium |
| Two-way | No | No (iCloud overwrites) | Yes |
| Maintenance | Zero | Low (Worker logs) | Medium |

## Recommendation

Start with **notiontocalendar.com** — matches FotMob workflow, zero maintenance, free tier sufficient for personal use. Upgrade to Cloudflare Worker only if 6-hour delay becomes problematic.
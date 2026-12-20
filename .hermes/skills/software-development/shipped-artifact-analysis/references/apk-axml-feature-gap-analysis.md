# Zero-Tooling APK Binary XML (`AXML`) & `resources.arsc` Feature-Gap Analysis

When `aapt`, `apktool`, or `apksigner` are unavailable on a headless Linux VM, Android binary XML (`res/xml/*.xml`, `res/layout/*.xml`) and compiled resource tables (`resources.arsc`) can be parsed directly from the APK ZIP stream using Python's standard library (`zipfile` + `re`) to inventory an application's complete feature matrix and UI architecture without executing or decompiling the APK.

## 1. Extracting `AXML` String Pools (`res/xml/*` & `res/layout/*`)

Android binary XML stores element names, attribute names, custom view classes, and preference keys in UTF-16LE and UTF-8 string pools near the header of each `.xml` entry:

```python
import re, zipfile

def dump_axml_strings(data: bytes) -> list[str]:
    utf16 = [m.group(0).decode("utf-16le", "ignore") for m in re.finditer(rb"(?:[\x20-\x7e]\x00){3,}", data)]
    utf8 = [m.group(0).decode("utf-8", "ignore") for m in re.finditer(rb"[\x20-\x7e]{4,}", data)]
    seen = []
    for s in utf16 + utf8:
        if s not in seen and not s.startswith((
            "http://schemas", "androidx.", "com.google.", "android.widget.", "android.view."
        )):
            seen.append(s)
    return seen

with zipfile.ZipFile("target.apk", "r") as z:
    layouts = sorted(
        n for n in z.namelist()
        if n.startswith("res/layout/")
        and not n.startswith(("res/layout/abc_", "res/layout/mtrl_", "res/layout/m3_", "res/layout/design_", "res/layout/notification_"))
    )
    xmls = sorted(n for n in z.namelist() if n.startswith("res/xml/"))
    for target in xmls + layouts:
        print(target, dump_axml_strings(z.read(target)))
```

What this reveals immediately:
- **Preference hierarchies (`res/xml/settings*.xml`):** `SwitchPreference`, `ListPreference`, custom `StepperPreference`, `ColorWidgetPreference`, and exact setting row keys (`row_auto_change`, `prs_calc_asr`, `sectionTranslation`).
- **Custom UI components & third-party widgets (`res/layout/*.xml`):** Custom classes (`SegmentView`, `KhatmahProgressView`, `CalendarWeekdayView`, `PrayerTrackerButton`, `MPAndroidChart` `BarChart`), bottom sheets (`sheet_*.xml`), and homescreen widgets (`widget_*.xml`).

## 2. Filtering `resources.arsc` for Feature & UX Strings

To map user-facing features and micro-interactions from `resources.arsc` without dumping noise:

```python
with zipfile.ZipFile("target.apk", "r") as z:
    arsc = z.read("resources.arsc")
    strs = [m.group(0).decode("utf-8", "ignore") for m in re.finditer(rb"[A-Za-z0-9 ,.\-:/()\x27]{4,80}", arsc)]
    keywords = ("tracker", "reminder", "bookmark", "search", "share", "audio", "recit", "tafsir", "font", "color")
    seen = set()
    for s in strs:
        sl = s.lower().strip()
        if any(k in sl for k in keywords) and not any(
            x in sl for x in ("http", "com.", "android", "res/", "drawable/", "layout/", "anim/", "color/", "style/", "id/")
        ):
            if sl not in seen and len(s.strip()) > 4:
                seen.add(sl)
                print(s.strip())
```

## 3. Product Feature-Gap Comparison Protocol

Before reporting "missing features" from a reference APK:
1. Inspect the target product's active plan (`docs/plan/*.md`), operational snapshot (`NOW/<id>.md`), and actual feature/domain tree (`apps/client/src/features/*`, `packages/domain/src/*`).
2. Exclude capabilities already implemented or already locked in the active revision plan.
3. Group remaining gaps by product domain (e.g., Core Reader/Content, Engine/Scheduler, Habit Trackers, Bundled Offline Datasets & Smart Reminders) and rank which items fit the target product's core positioning without bloating scope.

# Batch Vision Audit & Dense Typography Verification Guard

## Context & Pitfall
When running automated visual QA across multi-route web apps (e.g. mobile/desktop prototypes vs production builds), two failure patterns frequently occur:

1. **Empty Turn Failure on Batch `vision_analyze`**:
   Calling `vision_analyze` on multiple screenshots concurrently (e.g. 4+ images) injects multiple large base64 payloads into the conversation context simultaneously. If the subsequent turn returns an empty or whitespace-only response, the harness halts with:
   `"You just executed tool calls but returned an empty response. Please process the tool results above and continue with the task."`
   **Rule**: Always synthesize and output observations for all inspected images in the immediate response following batch vision results. Never emit an empty turn.

2. **Dense Typography & Harakat Collisions**:
   In applications with complex multi-layer diacritics (e.g., Uthmani Quranic script), standard browser text rendering with line heights around `1.5` to `2.0` leads to severe visual overlap between bottom harakat of the upper line and top harakat of the lower line.
   **Rule**: Enforce `line-height >= 2.45` on Arabic mushaf canvases. Verify rosette verse numbers do not break line baseline or clip edge margins.

3. **In-Flow Translation & Fixed Capsule Navigation**:
   - Secondary text (translations, tafsir) must remain in-flow below the primary paper element, rather than floating or overlapping viewport docks.
   - For bottom capsule navigation docks (4-tab or 5-tab), verify the dock remains rendered, fixed, and unobstructed across all nested subroutes (`/reader`, `/schedule`, `/quran`, `/account`).

4. **Mobile Flex Header Isolation**:
   Utility class name collisions (such as `.hero` or `.brand` sharing global style tokens) can cause mobile headers to collapse or stack vertically instead of maintaining a clean horizontal flex row (`justify-content: space-between`).
   Always isolate route root classes (e.g., `.landing-root .hero`) to prevent global token collisions.

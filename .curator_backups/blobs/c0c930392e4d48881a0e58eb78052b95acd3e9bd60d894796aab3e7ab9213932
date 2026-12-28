# Voice/Messy Input Project Alias Resolution

Pattern observed: User voice-to-text or shorthand input may not match exact project IDs in INDEX.

## Example from Session 2026-11-15

- User said: "lu mabar" (voice/shorthand)
- Actual project ID: `lumabar-open` (alias: Lumabar Open)
- User correction: "baca lagi jancok, lumabar, bukan lu mabar"
- Search for "lu mabar" → 0 results
- Search for "lumabar" → found session `20261109_140503_19721a76`

## Resolution Workflow

When user input doesn't match exact project ID/alias:

1. **Try fuzzy/partial search first** — search INDEX keys and aliases with substring match
2. **Search session history** — use `session_search` with user's term; voice often preserves phonetic core
3. **Ask for clarification only if multiple matches** — don't ask "did you mean X?" for single clear match
4. **Apply correction immediately** — once corrected ("lumabar, bukan lu mabar"), use corrected term for all subsequent ops

## Common Voice-to-Text Mappings (Indonesian context)

| User says / types | Likely project |
|-------------------|----------------|
| "lu mabar" | `lumabar-open` |
| "cano pi" / "kanopi" | `canoPi-desktop` |
| "sketsa" / "sketchbook" | `sketchbook-universe` |
| "khatmin" / "khatamine" | `khatmine` |
| "fovene" / "fovin" | `fovene-moments-astro` |

## Integration with INDEX Lookup

In cold-start protocol (§3), after reading INDEX:
- Build a phonetic/substring alias map from `Alias/nama yang dikenali` column
- On user project mention, check exact match → substring match → phonetic map → session_search fallback
- Cache corrected mapping for session duration

## Pitfall

**Don't search only exact term.** "lu mabar" exact search returns nothing. Substring "lumabar" in aliases returns the project. Always try partial/phonetic before declaring "not found".
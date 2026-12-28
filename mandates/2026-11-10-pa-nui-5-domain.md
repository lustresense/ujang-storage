# Mandat: Eksekusi 5 Domain NUI PA Sketchbook Universe (PRJ2-S06, 10 Nov 2026)

## Perintah Owner (verbatim)
Lanjut eksekusi PA Sketchbook Universe dari PRJ2-S05.
Buka dan ikuti seluruh spesifikasi teknis di ~/.hermes/plans/REVISI-NUI-PA-2026-11-10.md.
Worktree WSL: /home/user_06/projects/sketchbook-ujang-claude-base branch ujang-monorepo via SSH port 2222.
Eksekusi 5 domain:
Input & Hand Tracking (fingerCount 1-5 & pose di hand-gesture.ts, thumb-tracker.ts).
Onboarding & Tutorial (default no 1 StudentRulerSelector, NUI pinch WalkPlayground, layout brochure, bookmark finger 1-3).
Routing Canvas (/canvas1, /canvas2, /canvas3 di route-guard.ts, useRouteSync, app/canvas[1-3]).
Canvas & Stiker (stiker di atas kanvas, Lempar thumb confirm, Gambar lagi 5 jari confirm, transisi Awwwards sinematik).
Gameplay & Recovery (kemudi sudut speedometer mode cam, geser objek pinch, rotate 90 deg 5 jari + swap collider KAPLAY, recovery jurang 1-2-3 jari FailOverlay).
Verifikasi build & test di WSL, lalu deploy ke dev.momominum.tech.

## Base
- Repo: /home/user_06/projects/sketchbook-ujang-claude-base, branch ujang-monorepo, base 0dc2c7d.
- Worktree per domain: /home/user_06/projects/sbk-wt/<domain> branch ujang/nui-<domain>.
- Live dev: sketchbook-dev.service (next dev 127.0.0.1:5555) dari worktree utama; tunnel sketchbook-dev -> dev.momominum.tech.

## Tasks
- nui-a-input: HandGestureState + pose/fingerCount/pointerAngle, useGestureHold + GestureHoldRing shared.
- nui-c-routing: /canvas1..3 route + URL sync phase drawing.
- nui-b-onboarding (after A): ruler default 1 + hasInteracted + handle + pinch; WalkPlayground pinch; computeLayout + closeTimeline; bookmark finger icons + fingerCount select + copy Momo.
- nui-d-canvas (after A): stamp di atas kanvas, Lempar thumb ring, Gambar lagi hi5 ring, throw transition, pinch-only ink gate.
- nui-e-gameplay (after A): speedometer angular steering cam, pinch ring geser, rotate hi5 + collider swap, FailOverlay 1-2-3 jari, PlacementControls thumb/hi5, skip EnterWorldPopup.

## Kriteria selesai
Semua task merge ke ujang-monorepo; di worktree utama `npx tsc --noEmit`, `npx vitest run`, `npm run build` exit 0; dev.momominum.tech melayani commit baru (origin 5555 + public HTTP 200 untuk /, /canvas1, /level1).

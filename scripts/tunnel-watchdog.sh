#!/usr/bin/env bash
# tunnel-watchdog.sh — cek judul domain tunnel; stdout hanya saat ADA MASALAH (silent kalau aman)
m=$(curl -sf -m 10 https://moments.lustresense.me | grep -o '<title>[^<]*</title>' | head -1)
k=$(curl -sf -m 10 https://khatmine.lustresense.me | grep -o '<title>[^<]*</title>' | head -1)
ok_m="<title>Moments · by fovenelab</title>"
ok_k="<title>Khatmine - Khatam Planner</title>"
bad=0
if [[ "$m" != "$ok_m" ]]; then
  echo "TUNNEL GUARD: moments.lustresense.me SALAH. Judul: ${m:-MATI/TIDAK TERJANGKAU} (harusnya Fovene Moments)"
  bad=1
fi
if [[ "$k" != "$ok_k" ]]; then
  echo "TUNNEL GUARD: khatmine.lustresense.me SALAH. Judul: ${k:-MATI/TIDAK TERJANGKAU} (harusnya Khatmine)"
  bad=1
fi
exit 0

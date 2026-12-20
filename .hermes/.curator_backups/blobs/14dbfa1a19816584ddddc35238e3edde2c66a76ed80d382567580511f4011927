# Anti-Slop Mobile & UI Interaction Discipline

Petunjuk praktis untuk mencegah cacat UI, "gabisa dipencet", dan visual slop pada antarmuka web dan mobile (mengadopsi aturan `miqdadbadjuber/anti-slop`):

## 1. Zero Emoji as UI Icons
- **Aturan:** Dilarang keras memakai karakter emoji (`📍`, `🔍`, `📖`, `★`, `☆`, `🕋`, `✕`, dsb.) sebagai icon tombol, navigasi, badge, atau indikator status.
- **Alasan:** Emoji di-render berbeda-beda di iOS, Android, macOS, dan Windows; merusak baseline `line-height`; memberi kesan produk AI amatir/slop; dan tidak bisa diatur stroke/fill warnanya mengikuti tema.
- **Solusi:** Selalu gunakan vector SVG icons resmi (misal `lucide-preact`, Lucide, Feather, atau komponen SVG custom). Berikan ukuran terstandar (`18px`, `20px`, `24px`), `strokeWidth={2}`, dan `currentColor`.

## 2. Hitbox & "Gabisa Dipencet" Prevention
- **Minimum 44x44px Tap Target:** Setiap tombol, link, tab, atau toggle interaktif wajib memiliki area sentuh minimal 44x44px di layar sentuh mobile.
- **Inline Text Clickability:** Jangan menaruh event `onClick` langsung pada `<span>` inline di dalam teks arab dengan `text-align: justify`. Di browser mobile (WebKit Safari/Chrome), line-box teks yang terpotong baris sering kehilangan hitbox sentuhnya. Bungkus ayat atau gunakan `display: inline-block; padding: 4px; touch-action: manipulation; cursor: pointer;`.
- **Z-Index Layering & Backdrop Leak:** Pastikan modal, bottom sheet, atau menu pop-up memiliki z-index yang terstratifikasi rapi dan overlay scrim yang menutup sempurna tanpa menelan event klik tombol lain.

## 3. Fullscreen & Immersive Mode Isolation
- Halaman fokus (seperti Mushaf Reader Al-Qur'an, canvas gambar, game stage) wajib mengisolasi diri dari shell layout global (`AppHeader`, `BottomTabBar`, footer profile).
- Jangan biarkan navbar desktop atau tabbar mobile melayang di atas konten bacaan atau berebut z-index di pojok bawah.
- Gunakan tombol floating AssistiveTouch minimalis untuk membuka pengaturan tanpa merusak fokus tampilan.

## 4. Mobile Viewport Reflow (Bukan Sekadar Desktop yang Dikecilkan)
- Mobile layout adalah layout yang berbeda: kolom harus re-stack menjadi satu kolom, ukuran font menyesuaikan `clamp()`, dan container tidak boleh memiliki `min-width` tetap yang melebihi lebar layar HP (360px–390px).
- Pasang `width: 100%; max-width: 100vw; overflow-x: hidden;` pada root layout untuk mencegah scale-out bug di iOS Safari.

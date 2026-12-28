# UI Object Outline vs. Internal Divider & Safe Portal Discipline

Lessons and proven patterns for modern mobile web applications:

## 1. Object Outline vs. Garis Pembatas Antar Elemen (Internal Divider Discipline)
- **Problem & Misconception:** Saat diberi instruksi "kurangi stroke/border", agen sering salah paham: antara menghapus semua border (sehingga list dan tabel kehilangan pemisah baris dan melayang tanpa hierarki), atau malah tetap membungkus setiap tombol dan modal sheet dengan bingkai kotak (object outline) yang kaku dan berbau AI slop.
- **Aturan Tegas:**
  - **Object Outline (DIHAPUS):** Garis bingkai luar yang mengelilingi objek mandiri.
    - Modal sheet: `border: 0 !important;` (gunakan ambient shadow `box-shadow: 0 16px 48px rgba(0,0,0,0.16)`).
    - Tombol close `X` dan ikon header: hilangkan border kotak (`border: 0 !important; background: transparent !important;`), jadikan clean circular/borderless touch target.
    - Tombol aksi di dalam modal: hilangkan outline stroke kaku (`border: 0 !important;`).
  - **Garis Pembatas Antar Elemen (DIPERTAHANKAN):** Garis pemisah horizontal (`border-bottom: 1px solid var(--border)`) di dalam satu container.
    - Divider pemisah antar baris opsi di settings panel.
    - Divider pemisah antar sesi di jadwal salat / accordion card.
    - Garis pembatas ini penting untuk membedakan item dan menyusun ritme vertikal; JANGAN PERNAH DIHAPUS.

## 2. Headless Unit Test Safe Portal Pattern
- **Problem:** Menggunakan `createPortal(..., document.body)` langsung pada komponen React/Preact akan melempar crash pada headless test runner (seperti Bun test atau SSR):
  `TypeError: undefined is not an object (evaluating 'document.body')`.
- **Solusi Wajib:** Bungkus dengan guard DOM availability:
  ```tsx
  const renderPortal = (children: React.ReactNode) => {
    if (typeof document !== "undefined" && document.body) {
      return createPortal(children, document.body);
    }
    return children;
  };
  ```

## 3. Single-Row Collapsed Item Discipline (No Action Height Jump)
- **Problem:** Menaruh tombol teks (misal "Urungkan" / "Undo") di bawah judul saat card collapse membuat tinggi card bertambah menjadi dua baris dan melompat-lompat (*layout shift*).
- **Solusi:**
  - Saat card dalam kondisi **collapse (tertutup)**: pasang action berupa **ikon inline kecil** (misal icon `rotate` / undo 16px) di dalam baris header yang sama (`.session-collapse`), sehingga tinggi card tetap rapi 1 baris.
  - Saat card dalam kondisi **expanded (terbuka)**: otomatis sembunyikan ikon inline tersebut karena detail card yang terbuka sudah menyediakan tombol aksi lengkap (misal tombol "Batalkan").

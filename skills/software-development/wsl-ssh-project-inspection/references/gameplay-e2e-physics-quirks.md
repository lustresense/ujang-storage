# Gameplay E2E Physics, React Placement Race, & NaN Movement Quirks

## 1. Game Engine & Physics Input Sanitization (The `NaN` Movement Bug)
- **Gejala:** Test harness mengirim input gerakan, tetapi karakter stickman tiba-tiba meledak / hilang dari canvas, koordinat telemetri mencatat `Final playerX: NaN`, dan game mendeteksi `Jatuh ke jurang!`.
- **Root Cause:**
  - Di controller game (seperti KAPLAY):
    ```ts
    player.move((Number(input.right) - Number(input.left)) * speed, 0);
    ```
  - Jika test harness mengirim input parsial seperti `{ right: true }`, properti `input.left` bernilai `undefined`.
  - Di JavaScript: `Number(undefined) === NaN`.
  - Akibatnya: `(1 - NaN) * 200 === NaN`. Fungsi `player.move(NaN, 0)` seketika mengkorupsi koordinat pemain menjadi `NaN`.
- **Solusi Definitif:**
  - Selalu sanitasi objek input dengan Boolean eksplisit sebelum kalkulasi matematika:
    ```ts
    input = {
      left: Boolean(i?.left),
      right: Boolean(i?.right),
      jump: Boolean(i?.jump),
    };
    ```
  - Di physics loop: `(Number(Boolean(input.right)) - Number(Boolean(input.left))) * speed`.
  - Di test harness: selalu kirim tuple lengkap `{ right: true, left: false, jump: false }`.

## 2. React State vs Physics Engine Placement Race
- **Gejala:** Objek yang dikonfirmasi selalu jatuh di koordinat default lama (misal `y = 320` atau `x = 92.57`), mengabaikan posisi drag atau `setPlacement(x, y)` yang sudah dipanggil.
- **Root Cause:**
  - Komponen React `GameStage.tsx` mengelola koordinat via `useState(position, placementY)`.
  - Handler tombol `btn-confirm-placement` membaca langsung dari closure `useState`:
    `onClick={() => controller.commitPlacementAt(position, placementY)}`.
  - Jika test harness menggeser objek lewat direct controller call atau canvas dataset tanpa re-render React state, nilai yang di-commit adalah nilai state lama yang stale.
- **Solusi Definitif:**
  - Expose helper sinkronisasi langsung ke React state handler:
    ```ts
    (window as any).__skbMovePlacement = (x: number, y: number) => movePlacement(x, y);
    ```
  - Pada handler `onClick`, baca koordinat final dari dataset canvas aktif terlebih dahulu:
    ```ts
    const finalX = Number(canvas.current?.dataset.objectX ?? position);
    const finalY = Number(canvas.current?.dataset.objectY ?? placementY);
    ```

## 3. KAPLAY Engine State Transition Guards (`phase !== 'placing'`)
- **Gejala:** Pemanggilan `setPlacement(x, y)` atau `commitPlacementAt(x, y)` mengembalikan `false`.
- **Root Cause:**
  - Saat objek dimunculkan ("Wujudkan Objek"), KAPLAY menjalankan animasi jatuh (`k.tween(..., 0.4s)`).
  - Selama animasi berlangsung, status game masih `"falling"`.
  - Fungsi `setPlacement` memiliki guard: `if (phase !== "placing") return false;`.
  - Pemanggilan instan dari test harness sebelum animasi 0.4s selesai akan selalu ditolak.
- **Solusi Definitif:**
  - Test harness Playwright harus secara eksplisit menunggu fase placing sebelum memindahkan objek:
    ```js
    await page.waitForFunction(() => {
      const c = document.querySelector("[data-testid=game-canvas]");
      return c && c.dataset.phase === "placing";
    }, { timeout: 15000 });
    ```

## 4. Pola Input Lompat Adaptif Melintasi Jurang (Adaptive Jump Polling)
- **Gejala:** Menahan `jump: true` terus-menerus sejak awal spawn menyebabkan karakter melompat-lompat di tebing awal, lalu memasuki fase parabola turun (*descent*) tepat di bibir jurang, sehingga gagal menjangkau jembatan.
- **Solusi:**
  - Gunakan polling loop 100ms membaca `dataset.playerX`:
    - `playerX < 210`: jalan datar `{ right: true, jump: false }`.
    - `210 <= playerX <= 260`: lompat ke jembatan `{ right: true, jump: true }`.
    - `260 < playerX < 430`: jalan di atas jembatan `{ right: true, jump: false }`.
    - `430 <= playerX <= 480`: lompat ke tebing seberang `{ right: true, jump: true }`.
    - `playerX > 480`: jalan ke tiang bendera finish `{ right: true, jump: false }`.

## 5. Aturan Orkestrasi & Konfigurasi Konkurensi Subagent
- **Default Paralel:** Jalankan subagent secara paralel (hingga batas `max_concurrent_children: 8`) untuk semua task yang independen dengan file lease terisolasi.
- **Serial Selektif:** Hanya serialkan task yang memiliki dependensi sekuensial ketat (misal integrasi shared seams).
- **Parent Zero Terminal:** Untuk pengerjaan source project di WSL, orchestrator mematuhi **ZERO TERMINAL / ZERO SSH**. Seluruh investigasi, build, test, dan edit didelegasikan ke subagent.
- **Konfigurasi Hermes:** Naikkan limit konkurensi via CLI resmi:
  `hermes config set delegation.max_concurrent_children 8`
  (jangan gunakan tool file patch pada `~/.hermes/config.yaml`).

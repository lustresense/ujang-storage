# Preview Tunnel Communication & Port Mismatch Handoff

When preparing a web preview for an Owner or stakeholder on remote/mobile devices (e.g. Safari on iPhone) where local ports cannot be reached directly:

## The Trap
Asking for permission or confirmation by citing bare port numbers (e.g. "Ganti tunnel dari 5555 ke 5567?").
To the user, internal dev ports are meaningless noise. This triggers confusion ("buat apa? gapaham. kenapa 5555?").

## The Protocol
Always explain the situation in 3 user-centric layers:

1. **Current Reality (What they see now):**
   Explain which version the public URL (e.g., `dev.momominum.tech`) is currently attached to (e.g., "masih mengarah ke server versi lama/canonical").

2. **The Target (What they want to test):**
   Explain that the new build/integration is running in an isolated sandbox that can only be reached locally on the PC, not directly over the mobile network.

3. **The Simple Choice (Functional effect, not network plumbing):**
   Frame the action by its outcome: "Arahkan domain dev sementara ke versi baru agar bisa dites dari HP, lalu kembalikan setelah selesai."
   Mention the consequence plainly: "Sementara versi lama tidak tampil di domain dev selama pengujian."

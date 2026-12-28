# AI Provider Dashboard & Direct Connection Architecture

Reverse-engineered and synthesized from analysis of AI router/provider management interfaces (e.g. 9Router) for adaptation into single-platform desktop clients (e.g. canoPi Tauri/Rust).

## 1. UI/UX Paradigm: Providers Dashboard
Instead of exposing low-level proxy URLs or asking users to manually mint gateway API keys, modern coding assistant shells present a clean, categorized dashboard:

### A. Categorized Grid Layout
- **OAuth Providers:** Services authenticated via OAuth 2.0 / Device Code / Browser flows (e.g., GitHub Copilot, Cursor IDE, Claude Code, Google / Antigravity).
- **Free Tier Providers:** Zero-friction or subsidized providers (e.g., OpenCode Free, NVIDIA NIM, OpenRouter free models).
- **API Key / Custom Providers:** Direct BYOK (Bring Your Own Key) for proprietary endpoints (OpenAI, Anthropic, DeepSeek, custom OpenAI-compatible).

### B. Real-Time Status & Health Tracking
Each provider card displays:
- **Provider Identity:** Icon, display name, category tag.
- **Connection Badge:** Explicit visual states:
  - `Connected` (green) — active session/token verified.
  - `Ready` (neutral/blue) — available for immediate use without further configuration.
  - `Error / 429` (red/amber) — rate-limited, expired token, or connection failure with a 1-click `Retry` / `Re-authenticate` action.
  - `Not Connected` — initial onboarding state.
- **Model Counter / Discovery:** Indicator of available models under that account (e.g., `6 Connected`).
- **Global Actions:** Header-level `Test All` button to concurrently probe active connections and `Search Providers` to quickly filter options.

## 2. Backend Connection Architecture (No Intermediate Gateway)

### A. Direct Account-to-Engine Binding
In a standalone desktop application, the router runs internally in the client/engine process rather than as an external proxy server:
1. **OAuth / Token Persistence:**
   - Completed logins store credentials (`accessToken`, `refreshToken`, `copilotToken`, `apiKey`, and `expiresAt`) in a secure local database (e.g., SQLite or encrypted OS keychain).
2. **Dynamic Model Discovery:**
   - When querying models (`/api/providers/[id]/models`), the engine attaches the stored account token directly to upstream provider requests via native headers or query parameters.
3. **Execution Routing:**
   - The coding agent (e.g., cnp-engine / OMP) receives model requests and routes them directly to the chosen upstream provider adapter using the stored credentials.
   - **No Gateway Key Conversion:** The application never converts connected OAuth sessions into dummy `localhost:port` proxy keys. The client is the direct consumer of the provider APIs.

# Parallel Delegation and Code Quality Rules

## 1. Parallel Fan-Out (Owner Principle)
- **Motto:** "Semakin cepat semakin ok, tapi tetap sesuai dependensi".
- When refactoring or fixing multiple decoupled domains, **never serialize into a single subagent**.
- Fan out in parallel batches using `delegate_task(tasks=[...])` (up to 8 concurrent children).
- **Rule of Isolation:** 1 writer per domain/file group to ensure zero race conditions or AST collisions:
  - Worker 1: State / Context / Types
  - Worker 2: Routing / Page Composition
  - Worker 3: Feature Modules (e.g. Quran/Reader)
  - Worker 4: Navigation Shell / Shared UI
- **Model:** Standardize on model `worker` (9Router) for parallel implementation workers.

## 2. Anti-Pattern: Minified / Single-Line JSX
- **Symptom:** Rushed subagents compress components into a single line (`export const C: React.FC = () => <div>...</div>;`).
- **Impact:** Severely penalized in code review and QA audits; impossible to maintain or review diffs.
- **Mandate:** Explicitly instruct all delegated workers: "Format code as standard multi-line React/TypeScript with clean indentation, proper interfaces, and explicit props. Never output minified single-line components."

## 3. React 18/19 State Updater Purity
- **Rule:** `setState((prev) => ...)` callbacks must remain 100% pure state projections.
- **Pitfall:** Calling asynchronous functions, network I/O, or persistent sync hooks (`saveProfileSync`, `syncProgressSync`) inside `setState` callbacks triggers duplicate requests in React StrictMode and concurrent rendering.
- **Pattern:** Update state cleanly first, then dispatch network/storage side-effects outside the updater.

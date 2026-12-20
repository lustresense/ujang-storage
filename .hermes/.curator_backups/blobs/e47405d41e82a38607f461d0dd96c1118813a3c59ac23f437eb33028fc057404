# Field Lessons: Web Delivery Acceptance

## Consent gate acceptance
A consent checkbox and a submit button are separate controls unless user explicitly specifies otherwise. Validate initial disabled visual state, enabled visual state after checkbox, no side effect on checkbox click, and navigation only after submit click. Do not infer behavior from DOM text or CSS alone; exercise the rendered flow.

## Route acceptance
A path returning HTTP 200 may still load the wrong view or only an alias. Verify the precise requested path, page content/initial state, refresh persistence, in-app history updates, and Back/Forward behavior independently.

## Performance claims
GPU provider availability is not proof of GPU execution; GPU execution is not proof that the whole workflow is fast. End-to-end work includes liveness, repeated image capture/encoding, request transfer, decode, inference, voting/database operations, and rendering. Use correlated timing across browser and server and repeated representative runs. Never assert sub-second latency or payload reduction without measurements.

## Deployment evidence
Source changes, passing tests, files copied into a live container, fresh served assets, and a successfully exercised browser interaction are distinct evidence levels. State exactly which level was verified. Avoid announcing completion if the acceptance behavior remains untested.

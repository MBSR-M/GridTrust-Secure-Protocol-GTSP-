# GridTrust Protocol Lab — Product Requirements and Architecture

**Draft 0.1 — planning document.** GTSP Lab is a simulated protocol laboratory for education, evaluation, and design. The existing GTSP/VERGE packages and the Lab prototype are not a standard, an independently assessed product, a network security certification, or evidence that real devices are secure. This document separates intended requirements from implemented behavior; use the Lab README and tested code for the current runnable scope. All network attacks in the prototype must be simulated in memory and must never target external hosts.

**Prototype snapshot:** the intended local slice has a browser canvas for modeled meter, gateway and trust nodes, configuration, saving/loading, modeled runs, replay/capability/revocation outcomes, a trace and export. A FastAPI backend uses a fresh per-launch local access token and SQLite scenario storage. Its session and state are for a local single-user demonstration; they are not production identity or tenant isolation. The simulator does not perform an actual GTSP handshake, encryption, signature, hardware attestation or external network attack. Consult the implementation and test results for the verified feature set.

## 1. Product vision

Enable someone to construct a small protocol scenario, understand its trust decisions, change one condition, run it again, and export the resulting evidence. The first use case is a smart meter, gateway, and trust authority exchanging a simulated reading. The long-term objective combines visual topology, inspectable message transitions, constrained attack simulation, automated tests, and energy-device models. A simulation result is an assertion by the simulator, not proof of the security or correctness of GTSP, the user's device, a network, a meter reading, or an operational system.

## 2. Target users

| Persona | Need | Typical success |
| --- | --- | --- |
| Meter / IoT engineer | See device onboarding and read flow | Configure a representative meter and reproduce a diagnostic scenario. |
| Security engineer | Understand authorization, replay, and revocation | Introduce a failure and inspect the exact modeled decision and residual risk. |
| QA / interoperability engineer | Repeat a scenario and capture evidence | Compare expected and actual results and export a versioned report. |
| Developer / protocol architect | Experiment with schemas and adapters | Run a deterministic scenario, inspect events, then compare with an independent implementation. |
| Utility architect / evaluator | Assess integration and operational boundaries | Follow a five-minute lab and identify which outcomes are simulated. |
| Learner / trainer | Understand causal relationships | Change a single control and see why a decision changes without exposing real systems. |

Accessibility, role boundaries, and commercial demand must be checked with representative users, including keyboard-only and assistive-technology users. No user persona requires access to production credentials.

## 3. Commercial value proposition

Proposed value: shorten the time needed to explore a protocol flow, explain a failure, and reproduce test evidence. Validate it with users and paid, isolated pilots; no time savings, revenue, certification value, or security superiority is assumed. Start with a locally runnable lab and an open protocol interface. Future paid capabilities may include collaboration, support, private hosting, advanced test execution, and independently governed conformance services. Conformance findings must identify the tested profile, version, implementation, and limitations.

## 4. Main user journeys

1. **Guided first run:** open a local workspace → load a smart-meter scenario → inspect meter, gateway, and trust node → run a modeled exchange → inspect events and response → replay a message → see the modeled replay decision → export a report. Target: understandable within five minutes without knowledge of the internals.
2. **Build and test:** create a lab → add nodes → connect sender and receiver → edit a capability or state → validate the scenario → execute → inspect events and assertions → save and reload the scenario. An invalid topology is explained before execution.
3. **Investigate:** select an event → inspect the source, destination, operation, sequence, modeled protection and authorization result → inject a supported in-memory fault → compare expected with observed simulator output. Mask sensitive values and label all synthetic data.
4. **Engineer handoff:** export a versioned JSON scenario and report → run it in a compatible test runner → attach artifacts to a review. Advanced CI, team sharing, human approval, and real-device workflows remain future work.

## 5. Feature catalogue

The table describes product direction. Only behavior verified against current code and tests may be described as implemented.

| Area | Initial target | Later product direction |
| --- | --- | --- |
| Topology | Visual nodes, select, move, link, edit; local seeded example | Large-graph performance, groups, minimap, multi-select, undo/redo, keyboard linking. |
| Devices | Meter, gateway and trust authority with synthetic data | IoT/industrial/charger/cloud devices, behavioral profiles, time series and CSV. |
| Trust | Modeled identity, capability, device state and policy | Real CA lifecycle, approved key stores, revocation distribution and attestation verification. |
| Protocol | Explicit synthetic session and message events, no network or actual cryptography | Reviewed adapter to the existing TLS implementation and independent implementations, with non-production credentials. |
| Security replay | Deterministic in-memory replay and denial scenarios | Invalid credentials, tampering, reorder, partition, malformed frames, restart and recovery model. |
| Evidence | Events and a machine-readable report with simulated labeling | Rich inspector, anchored audit evidence where actually implemented, exports and independently reviewed trace schema. |
| Scenarios | Create/edit/save/load a bounded local graph and run state | Version history, scenario-as-code, diff, sharing, approval and migration. |
| Performance | Display only measured or explicitly simulated values | Repeatable benchmark runner, real machine metrics, comparative reports and documented methodology. |
| Teams / business | Local single-user prototype | Tenants, SSO/MFA, RBAC, usage, billing, retention, SLA and vendor integration. |

Future palette: smart meter, IoT sensor, industrial controller, EV charger, gateway, cloud service and mobile device; CA, KMS, HSM, policy engine, identity provider and attestation service; TCP, UDP, serial, RS-485, cellular and Wi-Fi link profiles, latency and loss injectors, attack simulators, and protocol/audit/metrics monitors. These are labels for planned simulation components unless backed by an implemented engine. Future link settings include address/port as inert labels, MTU, throughput, delay, jitter, loss, duplication, reordering, retries, timeout, message limits, authentication, operation scope, session lifetime and offline queue behavior. The local simulator must never use a supplied address as an external target.

Use explicit node states such as unknown, discovered, provisioning, authenticating, trusted, restricted, quarantined, revoked, compromised, offline and retired, and link states such as unconfigured, configured, connecting, authenticated, encrypted, degraded, blocked and failed. In a model these are **simulated** state names, not evidence of actual authentication or encryption. Node detail may show ID, model, firmware claim, status, activity and alert count when those facts exist; avoid an unexplained composite security score.

## 6. MVP definition

**Requested MVP:** login; lab creation; interactive canvas; meter, gateway, and authority creation; links; configuration; simulated handshake, protected command, message inspector and event console; replay simulation; scenario save/load; test results; and report export. Login requires an actual identity and session boundary; a browser label or simulated role is not authentication. An offline, local-only research prototype may defer login only if that gap is visible and deployment is restricted accordingly. A synthetic message's “encrypted” display must not imply actual encryption or ciphertext exists.

MVP non-goals are production key management, real external attack traffic, real meters, real firmware operations, hardware attestation, genuine secure receipts, billing, team tenancy, HSM integration and safety certification. Test private material, if ever added, must be generated per experiment and never confused with production keys.

## 7. Future feature roadmap

- **Next:** improve canvas accessibility and editing, complete create-device wizard and validation, expand attack and device-behavior models, and version scenario schemas and reports. Add reproducible traces and server/client unit tests.
- **Version 2:** introduce a sandboxed adapter to the existing GTSP reference endpoint, with explicit separation between synthetic and actual traffic; implement durable projects, import validation, background test jobs, controlled debug views, structured events and comprehensive conformance vectors. Validate independently before claiming interoperability.
- **Enterprise:** separately design identity/SSO/MFA, roles, tenant-isolated storage, audit retention, HSM/KMS integration, regional deployment, backup/restore, monitoring, admin controls, and customer support. Require threat modeling, independent security assessment, data-protection and legal review.
- **Certification ecosystem:** public profiles, independent implementation and harness, governance, transparent badge scope, appeals and renewal. A simulator report is not an accredited certification.

## 8. UI layout

### Screen map

`Workspace` → `Lab Canvas` → `Node / Link Inspector` → `Run and Event Console` → `Message Inspector / Results` → `Report`. Future branches: `Trust Center`, `Scenario Library`, `Test Runner`, `Performance Lab`, and `Organization Administration`.

### Desktop wireframe

```text
┌ GTSP LAB ─ Lab name ─────────────────────── Save  Validate  Run  Export ┐
│ Palette             │ Protocol Lab Canvas           │ Inspector         │
│ Devices             │                               │ selected node     │
│ Trust               │     [Meter] ─── [Gateway]    │ state / policy    │
│ Simulation          │          [Authority]          │ controls          │
│ Monitoring          │                               │                   │
├─────────────────────┴───────────────────────────────┴───────────────────┤
│ Events  |  Messages  |  Decisions  |  Tests            SIMULATED       │
└─────────────────────────────────────────────────────────────────────────┘
```

On narrow screens, collapse the inspector and palette into accessible drawers while keeping run state and the simulation label visible. Status uses text and icon as well as color. Every control needs a discernible name, keyboard focus, and error or empty state. This is a wireframe, not a claim that every screen exists.

**Component inventory:** app shell, command bar, node palette, canvas, node/link cards, inspector form, trust/status badge, event rows, tabs, run feedback, modal/confirm dialog, empty/error/loading states, export action, help and simulation banner. **Design system:** use consistent spacing and typography, legible contrast, visible focus, restrained motion with reduced-motion support, semantic status labels, and non-color indicators. Validate contrast and keyboard flows against WCAG, including zoom, reflow and screen-reader announcements.

## 9. Canvas interaction design

Pointer users add nodes from the palette and drag nodes on a bounded workspace; connecting nodes requires choosing two endpoints and a supported virtual link. Keyboard users need an equivalent add/select/connect/move workflow with focus order, accessible names, and announcements. Selection updates the inspector; link edits validate source, destination, supported type and incompatible states. Drag and keyboard actions modify local scenario state, with explicit save status. Pan/zoom, snap-to-grid, minimap, grouping, multi-selection, fullscreen, undo and redo are goals only when implemented and tested. Destructive reset/delete actions require a clear confirmation and an explanation of unsaved changes.

## 10. Device creation flow

Target a six-step wizard: (1) name/type/manufacturer/model/serial/location/tenant, (2) CPU/memory/storage/OS/network and optional hardware profiles, (3) identity method, certificate source and simulated key lifetime, (4) operation capabilities, (5) synthetic behavior and failure rates, (6) review with risk and create. In the initial simulator, identity, certificate, secure-element and attestation settings are data or modeled states; do not call them actual hardware security. Require unique IDs, bounded text and typed values. Prevent uploading production private keys. Incremental basic node creation can precede the full wizard, but the UI must say which settings are merely modeled.

## 11. Trust Center

The proposed trust view displays authority → issuer → device relationships, credential lifetime and state, policy scope, capability issuance and a timeline. Proposed actions include simulated issue, revoke and quarantine; modeling a state change is distinct from revoking a real certificate, disconnecting a real session, or asserting device compromise. Future real operations require authenticated, authorized administrators, issuer separation, proof of possession, immutable audit, policy versioning, and freshness-aware propagation. Multi-party approval for dangerous actions requires independent approvers and exact-intent binding. No current simulator state proves hardware origin or secure boot.

## 12. Communication simulator

A scenario chooses valid source, target, modeled operation, parameters, capability, timeout and expected outcome. The simulation evaluates explicit preconditions and emits ordered, correlated stages such as command creation, modeled session check, authorization decision, modeled delivery, synthetic response and replay decision. Simulation labels must appear in messages and reports; no event may state “encrypted,” “signed,” or “verified” as a real cryptographic fact unless an actual supported engine has performed and reported that operation. A command must not call an arbitrary host or device; simulation is local and cannot trigger physical actuation. Pausing or stepping is future work unless explicitly implemented.

## 13. Message Inspector

The target inspector presents a friendly narrative, structured envelope and raw encoded view. Where supported, show message/run/correlation IDs, sender and receiver, sequence, operation, size, timestamps, outcome and modeled authentication/authorization/replay decisions. Report cryptographic suite, tag and signature status only when actually produced by a real cryptographic engine; otherwise show “simulated / unavailable.” Mask payloads by default where sensitive. A later controlled debug mode must use explicit permissions and isolated test keys, never production private keys. Traces should be bounded, schema-versioned, accessible and exportable.

## 14. Attack Simulation

Initially model defensive replay rejection and explicitly distinguish expected from actual simulator output. Future scenarios may model tamper, duplication/reorder, incorrect identity, invalid or expired credential, revoked device, downgrade, sequence/epoch mismatch, malformed/oversized messages, flooding, delay/partition, restart, power loss and firmware rollback. Each scenario should show objective, injected state/event, expected and actual decision, detection evidence, limitations and mitigation. No synthetic attack result is proof of how the real protocol behaves. Arbitrary payload execution, outbound traffic, external target addresses, raw packets and production device credentials are outside scope.

## 15. Scenario Builder

A versioned scenario contains a name, description, IDs, nodes, links, configuration/policy references, command, supported injected condition and expected assertions. Imports must validate schema version, total size, node/link count, text bounds, IDs and endpoint references before use. Never load code from a scenario or execute arbitrary expressions. Save/load should preserve user work and notify on errors. Future features include templates, duplicate, history, comparison, team sharing, scenario-as-code, immutable revisions, and migration across schemas.

**Example:** A gateway requests `meter.read` from a meter over a virtual link with a modeled grant. The model returns a synthetic reading, logs the stated decisions, then marks a replay as rejected according to the modeled rule. This is not a live meter exchange, real authentication, or a cryptographic receipt.

## 16. Test Runner

Assertions must have a name, scenario/run ID, expected and actual value, status, evidence reference and duration or logical ordering. The runner should report incomplete or unsupported checks as such, not as passes. A replay test checks that the modeled duplicate is refused; capability tests exercise an allowed or denied modeled grant. Future categories include real TLS/authorization tests, key rotation, recovery, adversarial packets, fuzzing, performance, device restart, firmware, independent interoperability and side-channel review. Future exports include JSON, CSV, Markdown, HTML, PDF and JUnit XML. Results must declare engine, version, environment and whether a test is simulated.

## 17. Performance Lab

Future measurements include handshake/message latency distributions, throughput, CPU, peak memory, byte counts, packet loss, retry rate, error rate, queues and device availability. Label invented or modeled latency and cost as synthetic; do not call it a benchmark. Comparisons such as TCP/UDP, LAN/cellular and strong/constrained profiles require real implementations, controlled hardware and link conditions. Include warmup, sample size, percentiles, clock source, repeatability, measurement error, resource cost and environment. No numbers establish production capacity without target-hardware tests.

## 18. Architecture

For the local prototype use a bounded browser UI and Python/FastAPI simulator with a clearly defined scenario/run interface; keep the simulator separate from the existing GTSP device protocol and the separate control-plane demonstration. Local persistence should store only synthetic scenario data and never real credentials. The browser must not turn user input into HTML or executable script without safe encoding.

Target production architecture: React/TypeScript and an accessible graph library, structured API client, state store, schema validation, lazy-loaded inspectors and an optional Monaco editor; Python async API and workers; PostgreSQL with tenant-scoped constraints and policies; Redis only for justified ephemeral coordination; object storage for reports; WebSockets for authorized progress; an adapter interface for a real protocol engine; vetted cryptography libraries; isolated test workers; metrics and OpenTelemetry; containers and orchestration. Use independent pools, admission controls and resource quotas. Avoid using Redis as the only source of authoritative audit or transaction state. The choice of frontend framework, deployment manifests or integrations is a recommendation, not an implementation claim.

**WebSocket target event:** `{schema_version, tenant_id, lab_id, run_id, sequence, timestamp, kind, simulation, correlation_id, payload}`. A validated session subscribes only to authorized lab/run IDs; payloads exclude secrets, messages are bounded and replay/gap recovery uses durable event cursors. Define backpressure, cancellation, reconnect, retention and duplicate delivery. Until implemented, polling or local rendering must not be called live WebSocket streaming.

## 19. Data model

Future persistent model, not a claim that the prototype creates all tables. Every row carrying customer information has a tenant owner; cross-tenant joins and foreign keys must be rejected, and client-selected tenant IDs do not establish authority.

| Entity | Essential fields / relationship |
| --- | --- |
| `Tenant`, `Organization`, `User` | tenant ID, region, status; organization and user belong to tenant; identity provider subject and scoped roles. |
| `Lab`, `Scenario` | tenant and owner, name, version, description, timestamps, immutable revision/hash and retention classification. |
| `Device`, `DeviceIdentity` | lab/device ID, type, display and modeled hardware; public fingerprint/issuer/key version or synthetic identity state; never store plaintext production private keys. |
| `Certificate`, `Capability`, `Policy` | issuer, subject, audience, scope, validity/revocation status and policy version; map synthetic and actual material separately. |
| `Link`, `Session`, `Message`, `Command` | endpoint IDs and profile; session and message sequence/correlation; request digest, status, outcome and simulation marker. |
| `AuditEvent`, `SecurityEvent` | actor, tenant/lab/run, timestamp, action, result, reference/hash and sensitivity classification; prevent silent deletion or modification where evidence claims require it. |
| `TestRun`, `TestResult`, `PerformanceRun` | scenario revision, engine version, conditions, measured/simulated marker, assertion, result and evidence; bounded resource usage. |
| `Subscription`, `UsageRecord`, `Report` | tenant, entitlement and billing-period version; deduplicated usage; report artifact reference, retention and provenance. |
| `APIKey`, `Webhook` | hashed key ID, scope, expiry/revocation; endpoint, tenant, signing-key reference, delivery state and bounded retry. |

Index tenant/lab/revision, tenant/device identity, run/event sequence, and tenant/usage period according to real query plans; use uniqueness constraints and optimistic versions. Encrypt transport and sensitive data at rest with keys separated by tenant where required; define rotation, authorization, backup, deletion/legal hold and auditable retention. An audit hash chain without externally protected checkpoints cannot detect deletion of the unanchored tail.

## 20. API specification

**Target contracts, subject to implementation:** version under `/api/v1`; all requests authenticate and derive tenant/role server-side in a multiuser deployment. `POST /labs` creates a lab; `GET /labs/{id}` fetches it; `PUT /labs/{id}/scenario` validates and saves a version; `POST /labs/{id}/runs` starts a bounded run; `GET /runs/{id}/events` returns cursor-based events; `GET /runs/{id}/report` exports results; `POST /runs/{id}/cancel` requests cancellation; `GET /health` returns non-sensitive health. Mutations include an idempotency key and optimistic scenario version in production. Use structured validation errors without echoing secrets, enforce maximum sizes and depth before expensive parsing, return authorized errors without exposing another tenant's existence, and document pagination/rate limits. Exact prototype routes and behavior are defined by its source and README, not by this target contract.

Future scenario-as-code integration: a CLI or SDK can validate, create, run, query and export through the same API, with machine-readable exit codes and JUnit artifact production; CI integrations must use scoped short-lived credentials and isolated workers. Do not execute arbitrary commands supplied in an imported scenario.

The local prototype's API uses `GET /api/session`, `POST /api/login`, `POST /api/logout`, `GET` and `POST /api/labs`, `GET` and `PUT /api/labs/{id}`, and `POST /api/run`. It does not implement the production target contracts above. The launcher binds to loopback and uses a newly generated login token. These local controls are not a production authentication or authorization system.

## 21. Python SDK structure

Target `gtsp_lab_sdk`: typed client models, credentials-provider interface, lab/scenario CRUD, run/cancel, event iteration, result/report export and structured exceptions. Inject an HTTP client, handle connection timeouts and retries conservatively, and never log tokens. A separate simulator engine exposes immutable scenario input and deterministic event/result output, independent from HTTP and the UI. A future adapter can use the existing `verge` client/server only behind an explicit simulator/real-session selector and test-key policy. SDK, CLI and CI integration are planned interfaces until implemented.

## 22. Security model

Boundaries: browser input is untrusted; simulation data is synthetic; the Lab backend is separate from the control plane and protocol peers; real hardware, remote networks and production private keys are out of scope. Bind a local demo to loopback only, use CSRF/origin and resource protections appropriate to its deployment, protect persisted files, and avoid insecure default credentials. Loopback alone is not a multiuser authentication or authorization boundary. A future deployed service requires TLS, strong identity and MFA, RBAC, tenant isolation at API/storage/cache/event-stream layers, scoped service accounts, resource quotas, signed build provenance, dependency scanning, incident response, key custody and independent penetration testing.

Model and test malicious scenario imports, stored XSS, arbitrary outbound connections, unauthorized cross-tenant reads, leaked secrets in traces, duplicate/reordered events, resource exhaustion, job cancellation, audit tampering and unsafe actions. Never claim simulated replay rejection protects real traffic. If the data store or authorization service is unavailable, fail safely and surface a clear failure; never silently grant access. Actual audit, cryptographic verification and device integration require separate proof and controls.

Future roles and minimum intended privileges: **Viewer** reads authorized redacted labs; **Developer** edits topology and command schemas; **Tester** runs approved simulations and exports test results; **Security Analyst** inspects sensitive modeled traces and security outcomes; **Protocol Administrator** manages approved protocol profiles and their versions; **Tenant Administrator** administers only their organization's membership and policy; **Auditor** reads and exports the permitted evidence without editing it; **Platform Administrator** operates the service under auditable, time-bounded authorization. Real access checks must occur on the server for create/edit, credentials, payload viewing, attack runs, exports, tenant administration, destructive actions and high-risk approvals; hiding a button is not authorization. A local prototype's shared token is not this RBAC model.

## 23. Commercial packaging

Plans are configurable hypotheses, not existing entitlements or promised pricing. **Free:** local evaluation and basic scenarios. **Developer:** larger lab limits, advanced inspection and API support. **Professional:** team collaboration, private scenarios, automation and integrations. **Enterprise:** SSO/RBAC, private hosting, tenant isolation, retention, HSM integration and contractual support. Validate costs, willingness to pay, security expectations and partner terms before setting prices. Never paywall essential security fixes or imply a commercial plan alone confers certification.

## 24. Acceptance criteria

- A new user can identify that all topology, keys, messages, attacks and readings are simulated.
- Meter, gateway and authority can be added and edited; links must not reference missing endpoints; validation reports actionable errors.
- A supported scenario produces a deterministic ordered set of modeled outcomes; unsupported features are marked unavailable rather than reported as success.
- A replay scenario records the original event, duplicate attempt and modeled decision; reports include simulation scope and outcome, never a claim of real security validation.
- A saved scenario can be restored without executing code or connecting to external endpoints; malformed/oversized input is rejected.
- Tests cover validation, scenario storage, normal and rejected operations, replay, invalid requests and the API boundary. User actions have loading, error and empty states and keyboard access where implemented.
- No private production keys, real attack traffic, production credentials or unsafe physical actuation are used.
- A production launch additionally requires independent crypto, code, accessibility, multi-tenant isolation and penetration reviews; real-domain validation, backup/restore, reproducible builds, incident response and applicable certifications.

## 25. Implementation plan

1. Inventory and protect the existing GTSP checkout and user data; define simulator-only trust boundaries and local run instructions.
2. Deliver a working bounded topology editor, seeded meter scenario, local persistence, deterministic modeled decisions, replay, event inspector and report. Document missing requested MVP items, especially login and any non-implemented actions.
3. Add unit and integration tests for the actual engine and API; verify the interface with keyboard and browser checks and test both valid and adversarial scenarios.
4. Freeze a versioned scenario schema and engine interface; model additional device and security cases, import/export and meaningful results without implying real cryptography.
5. Build independent protocol adapters, reproducible conformance vectors and fault injection in an isolated environment; commission independent security review before real integrations.
6. Introduce multiuser architecture, SSO, tenant isolation, operations, retention and support only after a separate security and privacy design and demonstrable customer need.

## 26. Working prototype code

See the repository Lab implementation and its README for current setup, APIs, limits and tested flows. This document is the target product requirements and design; it does not certify implementation of login, actual secure handshakes, true encrypted messages, real audit receipts, network-level attacks, enterprise services or safety controls. The existing GTSP protocol proof of concept remains a separate component. Any future connection between the two must explicitly declare which events are synthetic and which come from a verified real engine.

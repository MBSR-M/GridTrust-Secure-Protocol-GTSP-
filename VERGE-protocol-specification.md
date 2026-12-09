# VERGE: Verified Energy and Resilient Gateway Exchange

**Draft target design, version 0.1; not a standard.** Fields, messages and advanced features below are proposals, not claims about the prototype. The prototype is narrower: mutual TLS 1.3, bounded TCP framing, strict canonical JSON, connection-scoped sequences, issuer-signed Ed25519 capabilities with expiry and sender/receiver/operation scope, in-memory revocation and audit, and a read-only demo. Target CBOR and other extensions are future work. Consult the implementation README and tests for exact behavior. Independent cryptographic, implementation, safety, legal and interoperability review is required.

## 1. Executive summary

VERGE proposes a security and application framework for meters, gateways, chargers and industrial devices. A standard mutually authenticated TLS 1.3 channel protects the initial stream; local policy authorizes operations. The target adds scoped commands and events, durable duplicate control, verifiable evidence and domain semantics. Hardware identity, attestation, offline grants, transactions, signed receipts, groups, update management and non-stream profiles are design extensions. Signed measurement evidence does not prove a sensor reading physically correct, and an unavailable network cannot guarantee delivery.

## 2. Protocol name and design goals

**VERGE** means Verified Energy and Resilient Gateway Exchange. A meter and gateway are the initial pair; independent domain schemas serve EV chargers and industrial controllers. Authenticated peers exchange commands, responses and asynchronous events. A gateway serves multiple devices in separate sessions; cloud access is not mandatory in the data path.

Illustrative targets: Device A is a Linux meter or gateway with 128 MiB RAM, persistent storage and secure element; B is an industrial gateway with 512 MiB RAM, protected storage and TPM. These are assumptions, not measured minimums. MCU ports need native TLS and separate resource assessment; CPython is not assumed to run on ESP32. Both need secure randomness. Missing secure clocks, monotonic counters, secure boot or protected keys limit security claims.

Goals include mutual authentication, confidentiality and integrity against network attackers, per-operation least privilege, bounded resources, safe failures, recoverable workflows and qualified audit evidence. Functional goals cover readings, events, diagnostics and managed configuration. Long-term compatibility needs negotiated versions, deterministic decoding, interoperability profiles and conformance tests. Availability is bounded by connectivity, storage and safety constraints.

## 3. Innovation summary

These are proposed combinations, **not claims of invention or novelty**. TLS, capabilities, receipts, transaction journals, hash chains and attestation are established ideas. Prior-art and patent review is needed before novelty, patentability or freedom-to-operate claims.

| Candidate mechanism | Problem and mechanism | Benefit | Costs and weaknesses | Validation |
|---|---|---|---|---|
| Measurement evidence bundle | Sign meter ID, channel, interval, value hash, sequence and firmware evidence reference. | Origin and modification detection; reconciliation. | False sensor readings, compromised keys or runtime attacks remain possible; signature/storage cost. | Change fields, replay records, inject sensor faults. |
| Risk-bound capabilities | Signed subject/audience/operation/resource limits and expiry; optional independent approval. | Limits stolen grants and documents intent. | Revocation, trusted time and authority compromise remain difficult. | Negative authorization and revocation tests. |
| Crash-aware command journal | Persist intent digest and state before effects; reconcile restart via device-specific readback. | Suppresses duplicates and makes recovery explicit. | No generic exactly-once physical effect; storage wear. | Cut power at every transition. |
| Signed receipt and audit checkpoint | Sign request/result digests and counter; chain events and anchor head externally. | Detects edits and supports evidence exchange. | Compromised key can forge later records; unanchored tail can be truncated. | Modify, splice and truncate records. |
| Explicit transport profiles | Domain contracts run over named reviewed security profiles; gateway trust is declared. | Makes different guarantees explicit. | Each profile needs separate security and interoperability work. | Cross-profile, downgrade and compromise tests. |
| Risk escalation | Verified signals increase approvals/logging without lowering cryptographic baseline. | Raises cost of abnormal behavior. | False positives and induced denial of service. | Fault injection and recovery drills. |

Existing protocols provide many similar mechanisms; no unique differentiation claim is supportable without detailed study. Performance must be measured.

## 4. Assumptions and scope

Assume authorized enrollment roots, secure randomness, correctly configured TLS libraries, registry and policy services, and safe device-specific controls. Physical protection must match deployment risk; software cannot guarantee protection when an attacker controls the CPU or firmware. Identity confidentiality against observers, gateways or traffic analysis is not guaranteed. Compromise of an authority, library or endpoint can invalidate security claims.

**Profiles.** Target `VERGE-TLS-STREAM-1` uses a reliable byte stream with end-to-end TLS 1.3 mutual certificate authentication. TCP over Ethernet, Wi-Fi or cellular is a bearer, not a different security profile. Serial or RS-485 requires specified stream adaptation, addressing, arbitration and resource controls before TLS can run; this is unimplemented. UDP needs a separate reviewed DTLS 1.3 profile; Bluetooth needs its own adaptation. Future store-and-forward requires end-to-end signed/encrypted objects, bounded persistence, freshness and rekey rules. A TLS-terminating relay is a trusted endpoint and sees plaintext. No plaintext fallback.

A meter profile must define IDs, channels, register semantics, units, scale, intervals, quality flags, time basis and errors. Separate charger and industrial profiles need their own objects, alarms, version negotiation and conformance criteria. Secure transport alone does not replace DLMS/COSEM or OCPP and their domain ecosystems.

## 5. Threat model

Attackers may observe, delay, block, replay, reorder, duplicate, inject and modify traffic, or control a gateway, credential, endpoint or physical device. Controls depend on correct implementation and key management.

| Threat | Attack path | Control | Residual risk | Detection | Recovery |
|---|---|---|---|---|---|
| Eavesdropping | Record traffic | TLS confidentiality | Timing and endpoint leakage | Passive capture may be undetectable | Limit metadata; rotate exposed keys |
| Active MITM | Alter handshake or stream | TLS transcript, certificate and identity binding | Compromised CA or endpoint | TLS alerts and identity mismatch | Quarantine and replace trust material |
| Replay / injection / duplicate | Repeat traffic or command | TLS, durable command IDs and grant freshness | Journal rollback or loss | Duplicate and conflict counters | Restore trusted state, investigate |
| Reordering / deletion / delay | Manipulate traffic | Stream ordering, deadlines and checkpoints | Attacker can block all traffic | Gap and timeout alerts | Retry safely, reconcile |
| Impersonation / clone | Copy key/certificate | Hardware key protection and optional attestation | Extracted secrets remain cloneable | Concurrent use, location anomalies | Revoke and reprovision |
| Compromised gateway | Alter or suppress data | Signed evidence and limited authority | Drops or misuse of authorized access | Receipt/audit discrepancy | Isolate, rotate and reassign |
| Insider / stolen credential | Misuse valid access | Least privilege, independent approval, revocation | Abuse before detection; offline delay | Audit and anomaly review | Suspend grants, investigate |
| Physical compromise | Probe hardware or alter firmware | Secure boot, protected keys, locked debug | Sensor manipulation or hardware attacks | Tamper and firmware alerts | Inspect and replace |
| Downgrade | Suppress strong options | TLS/profile minimum policy and transcript binding | Misconfiguration or compromised endpoint | Unsupported version alarms | Repair configuration, fail closed |
| Denial of service | Flood handshake/queues | Quotas, deadlines, bounded allocations | Link saturation and CPU costs remain | Queue and rate alerts | Upstream filtering, fail safe |
| Rogue update / supply chain | Install malicious or old image | Signed manifest, monotonic version, secure boot | Compromised signer or approved vulnerable image | Signature/version/boot alerts | Halt rollout, revoke signer |
| Partial key compromise | Read active session keys | Ephemeral DH and session rotation | KeyUpdate cannot heal active compromise | Endpoint compromise evidence | Clean endpoint, fresh authentication, replace stolen identity |
| Traffic analysis | Correlate size/timing | Minimize metadata, optional batching | Link-layer metadata remains visible | Often undetectable | Adjust routing and batching |
| Compromised peer | Authorized harmful action | Scope, independent approval, interlocks | Collusion and permitted data access | Behavior and policy alerts | Revoke, quarantine, inspect |

## 6. Security objectives

The target is mutual authentication, integrity, confidentiality, per-operation authorization, replay suppression, secure version negotiation and bounded input handling. It denies unknown critical types, malformed inputs, exhausted budgets, invalid grants and unsafe execution. Application acknowledgements and idempotency are distinct from TLS record protection. TLS early data is disabled because it is replayable. Baseline session resumption is disabled; any future resumption profile must mandate fresh DH, bind resumed sessions to prior authenticated identities and current policy, and check revocation before work.

Key rotation separately covers TLS traffic keys, device certificates, capability-signing keys and firmware-signing keys. TLS KeyUpdate is not post-compromise recovery. Recovery after theft requires removing the adversary and issuing uncompromised authenticated credentials; a fresh exchange cannot securely identify a peer whose identity key remains stolen. Unauthenticated network messages cannot reset identity.

A protected RTC or authenticated time plus monotonic rollback protection is needed for real-world expiry. A secured counter-bounded grant cannot establish elapsed time while powered off without a trustworthy clock. Refuse operations needing trusted time or fresh revocation when dependencies fail; do not silently interpret counters as timestamps.

## 7. Architecture

```mermaid
flowchart LR
 A[Device A domain] --> AP[Policy and capabilities]
 AP --> AM[Messages, journal and audit]
 AM --> AF[Bounded application framing]
 AF --> AT[TLS 1.3 mutual authentication]
 AT --> LINK[Approved bearer]
 LINK --> BT[TLS 1.3 mutual authentication]
 BT --> BF[Bounded application framing]
 BF --> BM[Messages, journal and audit]
 BM --> BP[Policy and capabilities]
 BP --> B[Device B domain]
 TRUST[Enrollment and policy services] -. lifecycle .-> AP
 TRUST -. lifecycle .-> BP
```

| Layer | Purpose / target format | States and errors | Security, size and compatibility |
|---|---|---|---|
| 1 Transport | TCP stream; future adapters use separate profiles | Connect, drain, close; bounded timeouts | No plaintext fallback; version each adapter |
| 2 Framing | Four-byte unsigned big-endian length then one CBOR object inside TLS | Reject zero or above 65,536 before allocation; partial EOF closes | Frame cap 65,536 bytes; no application fragmentation in baseline |
| 3 Session | TLS 1.3 and X.509 mutual auth | Connect, verify, negotiate, ready; failure closes | TLS record limits belong to TLS; ALPN and minimum policy select profile |
| 4 Protection | TLS-protected frames; separately specified signed objects | Verify TLS before parsing | No custom AEAD or nonce in baseline; same frame cap |
| 5 Authorization | Authority-signed capability and receiver policy | Verify issuer, subject, audience, scope, limits, freshness and revocation | Deny closed; grant and signature sizes bounded |
| 6 Reliability | Per-direction sequence, command ID and durable journal | Accept, execute, report, reconcile or fail safe | Bounded state; no generic exactly-once physical effect |
| 7 Domain | Versioned command, response and event schemas | Validate registered handler; reject unsupported | Domain ranges and units; incompatible major versions rejected |
| 8 Audit | Hash-linked events and optional signed checkpoints | Append, export; alert on failure | Confidential fields protected, retention and access defined |

All target fields and limits require implementation and test vectors. Prototype JSON behavior differs.

## 8. Protocol state machine

```mermaid
stateDiagram-v2
 [*] --> UNPROVISIONED
 UNPROVISIONED --> ENROLLED: authorized enrollment
 ENROLLED --> CONNECTING: peer permitted
 CONNECTING --> AUTHENTICATED: mutual TLS succeeds
 AUTHENTICATED --> NEGOTIATING: identity mapped
 NEGOTIATING --> READY: profile and limits accepted
 READY --> DRAINING: close or renewal
 DRAINING --> ENROLLED: inflight resolved or unknown
 CONNECTING --> ENROLLED: transient transport failure
 AUTHENTICATED --> QUARANTINED: identity or policy failure
 NEGOTIATING --> QUARANTINED: security violation
 READY --> QUARANTINED: revocation or unsafe state
 QUARANTINED --> ENROLLED: authorized recovery
 ENROLLED --> RETIRED: controlled decommission
 RETIRED --> [*]
```

Certificate changes, critical attestation failure, rolled-back persistent state or a lost credential store are not silently retried as ordinary transport errors. The local safety controller chooses the physical safe state. In-flight commands with uncertain outcome are marked `UNKNOWN` and reconciled by application-specific readback or human intervention.

## 9. Handshake design

Use [TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446.html), superseded by [RFC 9846](https://www.rfc-editor.org/rfc/rfc9846.html), without inventing an exchange. Require TLS 1.3, an approved ephemeral X25519 or approved curve group, approved suite, certificate validation and trusted issuers. Target ALPN `verge/1` binds application profile to TLS negotiation. Both peers independently map the validated peer certificate SAN or registered public-key fingerprint to expected device ID and authorized role. A certificate from a trusted CA alone does not authorize any device. Verify validity and revocation per explicit freshness policy.

```mermaid
sequenceDiagram
 participant A as Initiator A
 participant B as Responder B
 A->>B: ClientHello: TLS 1.3, suites, key share, ALPN
 B->>A: ServerHello: selected version, suite and key share
 B->>A: EncryptedExtensions, CertificateRequest, Certificate, CertificateVerify, Finished
 A->>B: Certificate, CertificateVerify, Finished
 Note over A,B: Verify certificates, transcript, identities and Finished
 A->>B: Protected HELLO: application versions, limits, random connection ID
 B->>A: Protected HELLO_ACK: selected version, limits, random connection ID
 Note over A,B: Verify policy; authorize commands before execution
```

The TLS RFC defines exact serialization and operations: ephemeral DH, HKDF-derived handshake and traffic secrets, transcript-signed CertificateVerify and Finished MAC. TLS provides transcript binding and key confirmation; peer identity mapping is additionally required to prevent misbinding or unknown-key-share. Client and server roles are distinct to prevent reflection confusion. Application negotiation occurs only after TLS completion and is protected by TLS. Random 128-bit connection IDs are diagnostics, not credentials. Both sides must permit the selected application version, limits and domain profile. A compromised or weakly configured endpoint defeats these protections.

Illustrative deployment tuning: 10 s handshake deadline, 5 s framed-read deadline and 30 s protected negotiation deadline; close on expiry. Retry transient failures with full-jitter exponential backoff starting at 1 s, capped at 60 s and bounded by a total attempt budget. Do not retry identity, authentication or policy failures without correction. Suggested starting session maximum 24 h and idle timeout 10 min, subject to deployment review. Tickets and early data are disabled in the target baseline. Fresh authenticated handshakes do not repair an actively compromised endpoint or trust root.

## 10. Message format

**Target only; prototype uses canonical JSON.** Deterministic CBOR is preferred over JSON for compactness and strict binary data. MessagePack and Protobuf require an exact canonicalization and duplicate/unknown-field profile. A custom binary codec increases parser-review burden. Use [RFC 8949 core deterministic encoding](https://www.rfc-editor.org/rfc/rfc8949.html) with a decoder that detects duplicate keys before materializing a map. Prohibit indefinite-length items, tags and floats; require shortest integer/length encodings, integer map keys and strict types. Encode decimal quantities as integer mantissa and scale. Reject noncanonical encodings, duplicate keys, depth >8, strings or byte strings >32,768 bytes, collections >128 entries, trailing data and invalid UTF-8. Enforce 65,536-byte frame cap before allocation. Unknown keys below 128 are critical and rejected; keys at or above 128 are ignorable only if registered semantics cannot alter security or command meaning. Unknown message types never execute.

CBOR specifies integer encoding; `bstr(n)` is exactly n octets. Device IDs are registry-assigned `bstr(16)`; session IDs are random connection-local `bstr(16)`, not keys. A per-direction uint64 sequence starts at 0 and never wraps. Command IDs are persisted random `bstr(16)` values reused for retries. Physical timestamps are optional, must carry confidence and are not replay state. TLS record tags and key epochs are internal to TLS.

| Key | Field | Required / type / max | Purpose |
|---|---|---|---|
| 0 | version | required uint, 1 | Wire profile |
| 1 | type | required registered uint | HELLO, HELLO_ACK, COMMAND, RESULT, EVENT, ERROR, ACK |
| 2 | sender | required bstr(16) | Must match authenticated peer |
| 3 | receiver | required bstr(16) | Must match local identity |
| 4 | session_id | required bstr(16) after negotiation | Connection binding |
| 5 | sequence | required uint64 | Per-direction sequence |
| 6 | correlation_id | optional bstr(16) | Correlates replies |
| 7 | command_id | required for command/result bstr(16) | Stable idempotency ID |
| 8 | body | required bounded map | Strict type-specific payload |
| 9 | capability | required for commands; signed object <=8192 bytes | Authorization grant |
| 10 | logical_freshness | optional nonnegative integer | Trusted counter reference, not elapsed time |
| 11 | expires_at | optional UTC seconds integer | Only valid with trusted time and skew policy |
| 12 | previous_audit_hash | optional bstr(32) | Audit linkage, not authorization |
| 13 | priority | optional uint 0–3 | Scheduling hint; cannot bypass policy |
| 14 | error_code | required on ERROR, registered uint | Bounded failure code |
| 15 | signature | optional bounded bstr | Only for separately specified signed-object profile |

Fragmentation is excluded; large firmware requires a separate reviewed chunk/manifest profile. The outer length defines payload size. TLS supplies tags and epochs; a future signed profile must define exact canonical protected bytes, algorithm and signature input.

```text
{0: 1, 1: COMMAND, 2: h'<sender 16 bytes>', 3: h'<receiver 16 bytes>',
 4: h'<session 16 bytes>', 5: 0, 6: h'<correlation 16 bytes>',
 7: h'<command 16 bytes>', 8: {0: 'meter.read', 1: 1, 2: {0: 1}},
 9: h'<signed capability>'}
```

```python
message = {0: 1, 1: 2, 2: sender_id, 3: receiver_id,
           4: session_id, 5: 0, 6: correlation_id,
           7: command_id, 8: {0: 'meter.read', 1: 1, 2: {0: 1}},
           9: signed_capability}
```

Validation order: TLS authenticates; bound frame length; decode with duplicate/canonical/resource checks; validate type and fields; compare identities/session/sequence; validate command schema; verify grant and local policy; check safety; durably register ID and execute. Reject malformed input without echoing secrets or payloads. A signature verifies the exact bytes defined by its reviewed signed-object profile; re-encoding after duplicate keys were already lost is insufficient.

## 11. Cryptographic design

TLS 1.3 performs ECDHE (X25519 or approved P-256), transcript hashing and HKDF-SHA-256/384. Example suites include TLS_AES_128_GCM_SHA256, TLS_AES_256_GCM_SHA384 and TLS_CHACHA20_POLY1305_SHA256 where permitted. Certificates may use Ed25519 or approved ECDSA. No bespoke per-message ratchet, nonce construction, cipher, hash or signing primitive is proposed. TLS KeyUpdate bounds key use but is not fresh-DH recovery. Fresh full mutual TLS with uncompromised identity, a cleaned endpoint and fresh ephemeral secrets is the recovery target. Managed runtimes cannot guarantee complete memory zeroization.

| Identity / key option | Benefit | Limitation |
|---|---|---|
| X.509 certificate | Established TLS and lifecycle support | CA, validation, revocation and time operations |
| Raw public key | Small trust data and explicit pinning | Rotation and fleet enrollment complexity; future profile |
| High-entropy per-device PSK | Small constrained footprint | Symmetric secret distribution and impersonation risk; never use a password directly |
| Manufacturing key | Bootstrap provenance | Factory compromise and ownership transfer; narrowly scope |
| Secure element / TPM | Restricts key export, may attest | Hardware-dependent; cannot prove correct sensors |
| HSM | Protects fleet signing authorities | Operational complexity and availability |
| Password-derived key | Familiar for humans | Unsuitable as sole machine identity; use established PAKE if needed for human onboarding |

Hybrid/post-quantum options require standardized TLS support, policy and measured cost; do not invent combinations. Hardware security and algorithms need deployment-specific certification review.

## 12. Identity and trust lifecycle

1. **Manufacture:** generate a per-device hardware-protected key where available; record model, hardware revision, factory credential and provenance without logging secrets.
2. **Provision:** authenticated bootstrap, proof of possession, inventory and enrollment policy establish ownership and operational trust anchors. Zero-touch means unattended authorized enrollment, not bypassed inventory checks.
3. **Register:** unique device ID maps to key/certificate, model, roles, permitted peers, lifecycle and key version. ID is a registry identifier, not proof of hardware identity.
4. **Connect:** both sides validate chain, signature, algorithms, usage, validity, expected identity, revocation freshness and role. TLS proves possession. Identity changes trigger policy, not silent trust.
5. **Maintain:** issue least-privilege grants; track firmware evidence separately. Rotate session, device, capability and firmware-signing keys independently with controlled overlap.
6. **Renew/revoke:** authenticate issuance and proof of possession; publish signed policy or bounded-freshness CRL/OCSP. Offline peers cannot learn immediate revocation; high-risk actions need a defined fail-closed freshness policy.
7. **Quarantine/recover:** stop new commands, alert, preserve evidence, investigate and re-enable only through an authorized channel. Stolen identity keys require replacement rooted in trust outside the attacker's control.
8. **Retire/replace:** revoke credentials and grants, remove registry access, archive evidence and erase accessible secrets. Replacement has a new identity; retain historical continuity without asserting it is the same physical device.
9. **Clone detection:** analyze concurrent connections, location, attestation and counters. No method above proves unclonability or prevents sequential use of a copied software key.

Trust expiry requires trusted time or independently protected counter policy. If all persistent state can roll back and no protected counter or external service exists, rollback protection cannot be guaranteed.

## 13. Capability-based authorization

The future signed grant contains issuer/key ID, subject, receiver/audience, resource, command/version, parameter constraints, risk ceiling, unique grant ID, validity or monotonic range, delegation policy and signature. Exact COSE schema and signature context need separate normative specification and review. A valid authority signature never overrides local safety, interlocks, rate limits or approvals.

Before every operation verify issuer signature and trust; subject equals authenticated peer; audience equals the local device; delegation chain, revocation freshness and validity are acceptable; operation, resource, parameters and approval evidence satisfy both grant and local policy. Deny unknown security-relevant claims. Delegation defaults off; future delegation must attenuate scope and lifetime, cap chain depth and propagate revocation.

Offline grants require subject/audience/scope binding, trustworthy time or protected counter bounds, revocation-cache maximum staleness, expiry and later reconciliation. A disconnected device cannot learn a newly revoked grant or establish elapsed time without trusted input. High-risk operations remain unavailable when freshness requirements cannot be met; revocation cannot undo past execution.

## 14. Command model

Each command schema binds name/version, sender/receiver, required capability, resource and parameter schema, expiry, stable command ID, correlation ID, risk class, approval requirements, expected result and audit classification. Dispatch through an explicit registry, validate size and ranges, and fail safely. Classes are read-only, operational, configuration-changing, security-sensitive, safety-critical, firmware-related and destructive. The safety authority determines device-specific actions.

| Class / example | Controls |
|---|---|
| Read-only: `meter.read`, `meter.read.events` | Limited grant, rate and privacy limits |
| Operational/configuration: `meter.configure` | Schema/range checks, preconditions, journal and result |
| Safety/security: credential changes, disconnect | Independent approvals bound to exact intent, local interlocks |
| Firmware/destructive: `firmware.update` | Separate signer, signed manifest, staged rollout, authorized recovery |

Two-person approval requires independent holders and signatures over the exact device, request digest, scope and expiry. Two signatures from one compromised authority do not provide independence. Repeating a confirmation over one channel does not create an independent channel. Cancellation is best effort: return `CANCELLED`, `TOO_LATE` or `UNKNOWN` according to the operation boundary.

Transactions use durable `PREPARED → COMMITTED` or `PREPARED → ABORTED` states, input digest and device-specific recovery. A timeout does not prove abort; physical action may be irreversible. Rollback requires a safe, defined compensating action. Multi-device atomicity needs a separately specified coordinator and may block during partitions. Firmware is a future profile: signed manifest and image hash, protected monotonic security version, recoverable installation, verified reboot and staged rollout. An authorized newer manifest can permit an older vetted image while maintaining the manifest security sequence, per [RFC 9124](https://www.rfc-editor.org/rfc/rfc9124.html).

A future signed receipt contains signer device ID, command ID and request digest, outcome and response digest, protected receipt counter, optional trustworthy timestamp and uncertainty, firmware reference, signing key ID and signature. A normative signature input is required. A receipt proves the signer asserted a result, not physical completion. Hashes may expose correlations and need access and retention rules.

A future measurement evidence bundle signs device/channel, value, units/scale, interval and time confidence, sequence, firmware evidence reference and quality flags. The gateway verifies registration, signature, schema, acceptable evidence, interval and sequence, and records receipt/completeness. Fresh attestation must be explicitly bound to the measurement; a firmware version string is not proof of the producing code. Even verified attestation cannot prove sensor correctness or trusted time.

## 15. Reliability model

TCP/TLS deliver ordered bytes while connected; partial reads, lost connections and uncertain effects remain application concerns. Target delivery is **at least once while retries remain permitted**, with durable duplicate suppression; delivery is not guaranteed. Require exact next sequence per direction within a stream session. Scope durable journal entries to authenticated sender/receiver and command ID: identical ID and digest returns prior result or pending/unknown; identical ID with different digest is a security conflict. Persist before side effects and retain beyond retry and grant validity windows. Define disk-full, wear, retention and rollback policy.

Retries use bounded full-jitter exponential backoff and command-specific safety. UDP/store-and-forward profiles need separately specified authenticated windows, replay persistence, ordering, expiry and retransmission. Delayed commands expire only if trusted time supports it. Restart establishes a fresh authenticated connection, restores protected journal and reconciles pending operations before retry. Partial or corrupt frames close the connection; reject oversized inputs before allocation. Unsupported operations have no side effects.

Key rotation drains sessions, reconnects and preserves command IDs; emergency revocation closes according to policy. Firmware updates quiesce unsafe operations and persist state for verified reboot/recovery. Future store-and-forward needs end-to-end protection to the intended recipient, bounded queues, duplicate handling, expiry and key/revocation procedures. A TLS-terminating relay is not end-to-end secure.

Group communication is a distinct future profile. A shared symmetric group key permits members to impersonate each other; individual sender authenticity needs per-sender signatures or another reviewed mechanism, plus receiver-specific authorization. Join/leave, compromise, rekey, epoch/replay persistence and confidentiality must be specified. Baseline uses separate per-device channels.

Discovery is optional and non-authoritative: broadcast a random or rotating service hint without certificate, serial or readings, rate-limit, and require authenticated enrollment/TLS before trust. Link addresses or timing may still enable correlation. Privacy-preserving telemetry minimizes fields, retention and access; encrypted aggregation needs its own threat model and cryptographic design. Ordinary TLS is not encrypted aggregation.

## 16. Error model

Internal structured errors use stable codes and correlation IDs without logging keys, grants, raw sensitive parameters or payloads. Before authentication close silently or report generic failure; afterward return bounded errors only when appropriate. Rate-limit error generation and logging. Device-specific safety behavior requires review.

| Condition | Immediate action / state | Error and audit | Retry / recovery | Safety impact |
|---|---|---|---|---|
| Authentication/key failure | Close; no commands, quarantine suspicious identity | `AUTH_FAILED`, security event | Correct trust; no downgrade | Enter device-defined safe state |
| Authorization/expiry failure | Deny without effects | `FORBIDDEN` or `EXPIRED`, policy decision | Valid grant and trusted freshness needed | Sensitive action not performed |
| Link unavailable | Mark uncertain commands | `UNAVAILABLE`, journal event | Bounded retry and reconciliation | Independent local interlocks continue |
| Sequence/state inconsistency | Reject/close; quarantine on rollback | `STATE_CONFLICT`, replay alert | Authenticated recovery; do not casually reset counters | Prevent ambiguous repeated action |
| Attestation invalid/stale | Block operations needing evidence | `ATTESTATION_FAILED`, evidence reference | Review verifier policy, firmware and roots | Local behavior follows safety case |
| Critical command interrupted | Mark `UNKNOWN`; do not assume rollback | `OUTCOME_UNKNOWN`, durable event | Readback or human intervention | Physical state may be unsafe |
| Security anomaly | Policy-based limits/approval or quarantine | `SECURITY_EVENT`, rule and device | Review, remediate, authorized re-enable | Guard against attacker-triggered unsafe shutdown |
| Credential store unavailable | Refuse new auth/authorization | `CREDENTIAL_UNAVAILABLE` | Restore protected store or authorized recovery | Independent local safety policy applies |
| Malformed/oversized frame | Close, discard bounded input | Generic failure, safe audit | Correct peer; repeated violations trigger limits | No actuator input |
| Audit storage full | Prevent actions requiring durable evidence; alarm | `AUDIT_UNAVAILABLE` | Securely export/restore storage | Availability may decrease; safety has priority |

Observability includes auth failures, replay/sequence rejection, capability denial, unexpected firmware, command failures, message rates, peer changes, downgrade attempts, resets, latency and retries. Secure metrics and logs, control access and cardinality, and never emit private keys or raw credentials.


## 17. Python package architecture

The runnable reference package accompanies this specification in `securelink/`. Read its README for its actual APIs, dependencies, running instructions, implemented controls and explicit exclusions. The target architecture separates transport adapters, framing, identity, TLS session setup, capability verification, commands, recovery, audit and domain schemas. Interfaces should be dependency-injected; async I/O should use bounded queues, timeouts and clean shutdown. Parsing and policy failures should map to stable public errors, while private diagnostic logs omit tokens, keys and sensitive payloads. The reference is a security experiment, not a complete implementation of this specification or a certified product.

## 18. Core Python implementation

Complete source for the implemented prototype is in the accompanying `securelink/` directory. It is deliberately limited to the controls stated in its README; the pseudocode and target mechanisms in this document do not imply implementation. TLS 1.3 and its vetted library implementation provide session key agreement, confidentiality and integrity. No claim is made that Python, its TLS provider, or the code itself has been independently audited. Before deployment, resolve the gaps and testing gates in sections 20–28.

## 19. Client and server examples

Executable usage and credential generation instructions are supplied in `securelink/README.md` and the example scripts where present. Keep device credentials separate from application capabilities. A deployment must use independently provisioned credentials and trust anchors, strict peer identity binding, revocation and least-privilege policy. Do not reuse test keys. For embedded devices that cannot run Python, build an independently tested implementation against a frozen interoperability profile; Python is a reference endpoint, not a requirement for firmware.

A full SDK should expose `register_device`, `authenticate_peer`, `establish_session`, `send_message`, `receive_message`, `execute_command`, `issue_capability`, `revoke_capability`, `rotate_keys`, `close_session`, `resume_session`, `verify_attestation`, and `export_audit_log`. These are target API requirements, not a claim that the prototype provides all of them. Offline mode requires provisioned offline authority and trusted monotonic state; a test mode must never be selectable by an unauthenticated peer.

## 20. Test strategy

Establish a traceable requirements-to-tests matrix and record software versions, certificates, policy and reproducible seeds. Test independently implemented peers with positive and malformed vectors, maximum boundaries and cross-version behavior. The following are acceptance targets, not assertions that the prototype already passes them:

| Area | Required evidence |
|---|---|
| Identity and TLS | Reject wrong trust anchor, wrong device identity, expired/revoked certificate, role mismatch, version downgrade and failed key confirmation; test session ticket policy. |
| Framing and codec | Property-based round trips and noncanonical encodings, duplicate fields, unknown critical fields, invalid UTF-8, integer overflow, truncation, oversized frame, fragmented and partial reads; fuzz under CPU/memory limits. |
| Authorization | Deny wrong audience, issuer, subject, operation, scope, parameters, expiry, revocation epoch, approval binding and stale attestation; prove authority cannot be broadened by delegation. |
| Messages | Reject corrupted authentication tag, wrong destination, replay, duplicate, old epoch, invalid sequence and sequence jumps; reorder within configured window and test out-of-window handling. |
| Reliability | Inject loss, duplication, reordering, partial writes, reconnect, split brain, stale store-and-forward messages, crashes and power cuts at each durable state transition. Test uncertain physical outcomes rather than assuming exactly-once. |
| Rotation and recovery | Exercise fresh handshake/rekey, new/old epochs, reordering across transition, replayed or stolen session tickets, certificate replacement, compromise and restoration under documented trust assumptions. |
| Offline and firmware | Test clock rollback, depleted freshness budgets, stale revocation, power loss during each update stage, invalid signature, wrong model, security-version rollback and both update slots failing. |
| Measurement and audit | Mutate measurement, interval, units, sequence and firmware claim; delete, reorder or truncate audit events; simulate unexported tail and storage exhaustion. |
| Operations and resilience | Load, soak, gateway/device capacity, rate limits, resource exhaustion, failed secure element, network partitions, operator approvals and incident exercises. |
| Assurance | Static analysis, dependency and secret scans, mutation tests, timing and side-channel review, third-party penetration test, formal modeling, hardware testing and domain-specific safety certification. |

Required pytest scenarios: replay rejection, tampered payload rejection, wrong-device rejection, expired capability rejection, sequence violation, key rotation, resumption, duplication, reordering and device restart. Only report scenarios backed by actual runnable tests as passed. Use public test keys, never deployment credentials. Test the certificate and authorization failure paths with real TLS endpoints. Timing measurements can identify regressions; they do not prove absence of side channels.

## 21. Formal security analysis

These are conditional design goals, not proven claims. The protocol inherits TLS 1.3 security only if its peer authentication, configuration, credential validation and library are correct. A formal model is required for application-layer authorization, receipt and recovery semantics.

| Property / claim | Assumptions and mechanism | Failure condition and residual risk | Verification |
|---|---|---|---|
| Confidentiality and integrity | TLS 1.3 AEAD, correct endpoint binding and fresh ephemeral key agreement | Endpoint compromise, leak of plaintext or traffic metadata; future quantum adversary against classical exchange | TLS configuration tests, endpoint review and formal composition analysis |
| Mutual identity and no unknown-key-share/reflection | Certificate validation, peer role and expected identity binding on both ends; TLS transcript-bound handshake | Misissued trust anchor, misbinding in application configuration, stolen credential | Negative identity and role tests; trace correspondence in formal model |
| Forward secrecy | Ephemeral TLS exchange and erased session secrets; resumption follows approved policy | Compromised active endpoint, retained session secrets, unsafe resumption | Verify cipher settings and key lifecycle; compromise model |
| Replay and freshness | Session record sequencing and application message ID plus durable state when needed | State rollback, stale authorization, two replicas without shared deduplication | Restart and rollback fault injection, inject duplicates |
| Authorization | Signed capability issuer, verified subject/audience, scope and policy | Issuer compromise or overbroad authority; authorized compromised peer can misuse allowed rights | Negative tests, policy review, model delegation |
| Safe recovery | Persist and reconcile transaction intent and result with physical device | Actuator changes before durable receipt, unobservable external effect | Crash at each step and inspect actual actuator |
| Post-compromise recovery | A later fresh authenticated exchange after adversary access ends, healthy entropy and uncompromised identity/trust | Continued endpoint control or stolen long-term signing credential; deterministic symmetric ratchet alone cannot heal | Simulated compromise and credential replacement exercises |
| Availability and metadata privacy | Bounds, admission control, network protections; minimize identifiers | Physical jamming, link exhaustion, timing/size correlation, compromised gateway | Load and adversarial traffic analysis |

A high-level Tamarin/ProVerif model should abstract TLS as an authenticated confidential channel with explicit events `Begin(A,B,session,policy_hash)`, `Accept(A,B,session,policy_hash)`, `Authorize(issuer,subject,audience,operation,command_id)` and `Execute(device,command_id,request_hash)`; prove injective agreement with matching identities and policy, no unauthorized execution, secrecy under stated compromise events, and at-most-once logical acceptance assuming durable nonrollbackable storage. Explicitly model credential theft, capability revocation, state rollback, reconnect and compromise timing. Do not infer physical exactly-once execution from a symbolic protocol proof. Include a separate compositional justification or model the selected TLS handshake in enough detail to validate the abstraction; the outline is not a completed proof.

## 22. Performance analysis

No measured device performance is available; do not present throughput or fleet size as facts. Latency depends on link RTT, TLS negotiation and certificate verification, payload size, cryptographic accelerator, CPU load and connection reuse. A full TLS 1.3 handshake typically takes one network round trip before client application data; connection setup and certificate parsing add costs, and mutual authentication may affect application timing. Measure on the actual implementation. Per-frame overhead in the prototype must be calculated from the actual encoding, TLS records and transport headers; padding and certificates change it. Gateway capacity requires joint CPU, memory, file descriptors, queue and bandwidth measurement with operating headroom.

Benchmark: (1) Raspberry Pi-class Linux meter gateway, (2) ESP32-class native implementation with measured RAM/flash and energy, not CPython assumptions, (3) industrial gateway across representative concurrent devices, (4) cloud-hosted Python service, (5) cellular under variable RTT/loss and metered bytes, (6) RS-485 via its eventual dedicated profile with baud rate, half-duplex turnaround and contention. Report median/p95/p99 handshake and operation latency, goodput, retransmits, CPU, peak RAM, flash, storage writes, battery/energy per useful transaction, concurrent sessions and failure recovery. Capture warm/cold operation, realistic payloads, session lifetime and loss rates. Capacity and low-bandwidth viability remain unknown until measured.

## 23. Operational lifecycle

- **Onboarding:** Manufacture or inject a non-exportable per-device key, bind identity to inventory and ownership, verify certificate chain and boot state where supported, register under an explicit site policy. Zero touch still requires a trusted enrollment authority and authorization to join; reject unknown or duplicate identity claims.
- **Renewal and rotation:** Monitor expiry and clock uncertainty; perform authenticated overlap and validate replacement credential and identity. Audit key-version changes. Use emergency revocation for lost credentials; do not merely wait for periodic session rekey.
- **Revocation/quarantine:** Distribute signed, versioned revocation information with a maximum staleness policy. Bound offline privileges and quarantine devices that cannot satisfy policy. Existing sessions must be terminated or reauthorized on security events.
- **Replacement/retirement:** Revoke old identities and capabilities, preserve chain-of-custody and audit, securely erase or destroy credentials, link replacement to inventory without inheriting the old private key.
- **Updates:** Validate signed, device-model-specific manifests and monotonic security version; stage, verify, boot and attest, then commit health state. Preserve a safe recovery image subject to rollback policy. Encryption is optional and does not substitute for signature verification. Test power failure at every transition.
- **Incident response:** Detect abnormal authentication, replay, sequence gaps, identity changes, capability abuse, untrusted firmware, downgrade, reset storms, excessive rates, invalid epochs and audit discontinuities. Rate-limit and quarantine according to safety policy, preserve evidence, revoke and replace compromised credentials, restore trusted firmware and review neighboring devices.
- **Backup and disaster recovery:** Back up policy, inventories, revocation state and audit anchors with encryption and restricted recovery; avoid exporting hardware private keys. Protect durable counters from rollback. Test recovery, including cases with unavailable key authority or audit storage.
- **Migration:** Publish versioned profiles and conformance vectors, negotiate under authenticated downgrade floors, deploy in stages, monitor errors and remove obsolete versions on a published deadline.

## 24. Prior-art comparison

Features in the target design compose well-known primitives and patterns; no originality, patentability or freedom-to-operate claim follows. The matrix is qualitative and profiles/deployments vary. See linked primary specifications below. “App” means the feature requires application-specific machinery or an external profile.

| Feature | VERGE target | TLS 1.3 | Noise | OSCORE | DLMS/COSEM | OCPP | OPC UA |
|---|---|---|---|---|---|---|---|
| Mutual identity and secure channel | TLS mTLS for stream; other profiles pending | Yes, client auth optional | Pattern-dependent | End-to-end object security with shared security context | Security suites/profile-dependent | TLS/security profile-dependent | Secure channels and application certificates/profile-dependent |
| Replay control | Session plus application durable IDs | Record sequencing per connection; application retries need app logic | Pattern/transport-dependent | Replay window | Security-suite counters/profile | App/profile dependent | Secure-channel sequence and app semantics |
| Scoped, expiring command grants | Target capability issuer and device policy | App | App | ACE can supply authorization | Access control/profile dependent | Roles/security profile and app behavior | Roles and permissions |
| Signed durable command receipt and chain | Target optional independent receipt and checkpoint | App | App | App | App/profile dependent | App | App |
| Meter/charger semantic model | Planned separate profiles | App | App | App | Meter domain | EV charging domain | Information models, including industry companion specs |
| Offline lifecycle and rollback recovery | Target with bounded stale trust and hardware support | App | App | App | Implementation/profile dependent | Implementation dependent | Implementation dependent |

EDHOC is a constrained authenticated key exchange; CoAP plus OSCORE protects application messages end to end; DTLS secures datagrams; QUIC combines encrypted transport and multiplexed reliability; MQTT over TLS adds a brokered publish/subscribe model. Matter combines device commissioning and application profiles. WireGuard secures IP packets, and SPIFFE/SPIRE concerns workload identity; neither supplies VERGE domain semantics by itself. ACE addresses constrained authorization. Secure SCADA ecosystems include IEC 62351 and IEC 62443; evaluate their specific profiles and existing systems before selecting a new protocol. These comparisons are starting points, not exhaustive claims about products or standards. Search patents and prior academic/standards work with counsel before naming any potentially patentable combination; nothing here establishes novelty or legal rights.


### Standards alignment and primary sources

The following are design cross-references, not certification or proof of compliance. ISO/IEC 27001 and 27002 inform organizational security management, access control, incident response and supplier controls; IEC 62443 informs zones, conduits, component/system requirements and lifecycle; NIST CSF 2.0 informs governance, identification, protection, detection, response and recovery. NIST SP 800-57 informs key lifecycle and cryptoperiods; SP 800-63 primarily concerns digital identity and authenticators for people, so applicability to device-only identity needs careful tailoring; SP 800-207 informs resource-specific, continuously evaluated zero-trust access. Secure boot and measured boot need platform-specific root of trust and rollback protection. Data minimization and retention depend on jurisdiction and deployment. Assess the exact editions and clauses with an accredited assessor.

Primary prior art and background: [TLS 1.3 RFC 9846](https://www.rfc-editor.org/info/rfc9846/) (obsoletes RFC 8446; reject early-data commands due to replay risk); [EDHOC RFC 9528](https://www.rfc-editor.org/rfc/rfc9528.html); [OSCORE RFC 8613](https://www.rfc-editor.org/rfc/rfc8613.html); [ACE OAuth RFC 9200](https://www.rfc-editor.org/rfc/rfc9200.html); [BRSKI onboarding RFC 8995](https://www.rfc-editor.org/rfc/rfc8995.html); [Noise framework](https://noiseprotocol.org/noise.html); [Group OSCORE RFC 10021](https://www.rfc-editor.org/rfc/rfc10021.html); [firmware update architecture RFC 9019](https://www.rfc-editor.org/rfc/rfc9019.html); [NIST SP 800-193](https://csrc.nist.gov/pubs/sp/800/193/final); [OPC UA Security Model](https://reference.opcfoundation.org/specs/OPC-10000-2/full); [OCPP security operations guide](https://openchargealliance.org/wp-content/uploads/2026/01/ocpp_security_operations_guide-2.pdf); [DLMS Green Book excerpts](https://dlms.com/wp-content/uploads/2025/06/Excerpts-DLMS-Green-Book-Ed-12-v1.0.pdf); [WireGuard protocol](https://www.wireguard.com/protocol/); [SPIFFE concepts](https://spiffe.io/docs/latest/spiffe-about/spiffe-concepts/). The security and identity features in these sources are existing prior art. [HPKE RFC 9180](https://www.rfc-editor.org/rfc/rfc9180.html) supplies a useful hybrid public-key encryption construction, but does not by itself specify this protocol's bidirectional authenticated channel, replay handling or authorization.

## 25. Risks and limitations

The design adds application-specific interoperability and attack surface. A new protocol incurs implementation, operations, certification and migration costs, and established standards may be preferable. No formal proof, independent cryptographic review, penetration test, hardware validation, safety certification or multi-vendor interoperability testing is asserted. Availability cannot be guaranteed over a hostile network. Time, revocation, storage rollback, issuer or device compromise constrain offline security. A signed reading proves only possession of a signing key and integrity of the claimed data; it does not prove sensor accuracy, physical origin or trustworthy firmware at the measurement time. A single compromised group member can forge messages authenticated solely by a shared group key. Transaction rollback may be physically impossible. All high-risk actions require independent local safety interlocks.

## 26. Implementation roadmap

1. Freeze threat model, two endpoint profiles, domain needs, safety constraints, trust model and public wire version; evaluate existing TLS/EDHOC/OSCORE solutions first.
2. V1: mutual authenticated TLS stream profile, bounded canonical messages, operation authorization, replay control, commands/events, retry semantics, audit and usable Python SDK; demonstrate in a controlled test deployment.
3. Add durable deduplication, signed receipts, verifiable measurement records and anchored audits; fault-inject every persistence boundary.
4. Add production device provisioning, PKI lifecycle, revocation and attestation integration with real hardware; independent security assessment.
5. Add firmware/update and constrained offline profiles, hardware monotonic state, explicit approvals and safe transaction recovery. Validate device safety.
6. Specify datagram/serial/BLE/store-and-forward and group communication as separate security and interoperability profiles; implement only after profile-level review.
7. Publish spec and test vectors; commission independent formal analysis, fuzzing and pen testing; run multivendor plugfests and applicable certification.

This order is a risk-informed proposal. Features described as future work must not be marketed as implemented.

## 27. Proof-of-concept plan

Create a test CA and two uniquely named endpoint certificates in an isolated lab; provision an expected peer identity and limited test capabilities. Bring up the reference server and client and test a read operation. Exercise wrong peer, expired or overbroad permission, tampered data, duplicate sequence and disconnection. Capture structured audit logs with secrets redacted. Repeat under packet delay/loss and process restart, recording what is actually implemented and what cannot be recovered. Add a mock meter and an independent native endpoint only after freezing schemas and vectors. Treat every key and certificate in a demonstration as test-only. Success means a documented reproducible set of passing tests and a list of missing controls, not production readiness.

## 28. Production-readiness checklist

- [ ] Requirements, domain semantics, threat model, safety integrity and operational ownership approved.
- [ ] Cryptographic design and protocol composition independently reviewed; formal properties modeled with assumptions and counterexamples resolved.
- [ ] Production-grade identity, certificate validation, peer binding, device lifecycle, rotation, revocation and recovery tested.
- [ ] Authorization issuer, policy, expiry, delegation, revocation and offline bounds independently tested.
- [ ] Robust framing, schemas, unknown field rules, size/depth limits and interoperability vectors implemented and fuzzed.
- [ ] Persistent replay/deduplication and rollback-resistant state validated under crashes, restoration and split-brain.
- [ ] Safety interlocks, transaction boundaries and uncertain physical outcomes handled and certified as applicable.
- [ ] Real hardware roots, measured boot, firmware update, secure storage and physical tamper requirements validated.
- [ ] Signed receipts, measurement semantics and audit anchoring independently verified where required.
- [ ] Dependency scanning, supply-chain review, static analysis, property/fuzz, load/soak and independent penetration tests passed.
- [ ] Performance, power and capacity measured on target hardware and links, including worst-case failures.
- [ ] Legal, patent, export-control, privacy and certification review completed; interoperability plugfest passed.
- [ ] Alerts, monitoring, incident response, recovery, decommissioning and migration rehearsed.

## 29. Open design decisions

Select the initial meter/charger domain and exact operations, units and numerical precision; device CPU/RAM and trusted hardware; issuer topology and root ownership; offline revocation and clock tolerances; physical safety authority and approval model; durability and recovery guarantees; transport-specific MTUs and latency; privacy and data retention; group membership/rekey design; certificate and algorithm policy including approved alternatives and post-quantum transition; regulatory jurisdiction, certification target and test budgets. These choices directly affect wire format and guarantees and must be fixed before interoperable release.

## 30. Suggested protocol specification document

Publish a version-controlled normative specification with conformance language and profile identifiers: (1) scope and terminology, (2) mandatory-to-implement algorithms and trust roots, (3) wire grammar, limits and canonical encoding, (4) state-machine diagrams and normative error transitions, (5) security binding and authorization semantics, (6) transport and domain profiles, (7) provisioning/revocation/clock and storage requirements, (8) transactional and failure safety rules, (9) privacy and audit requirements, (10) extensibility and downgrade policy, (11) test vectors, interoperability suite and version registry, (12) security considerations and threat model, and (13) change control, errata and certification process. Any formal verification model must specify the exact version and profile it covers. Open issues are explicitly marked; only independently reviewed and implemented behavior becomes normative.

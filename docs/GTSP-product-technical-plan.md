# GTSP product and technical plan

**Draft for review; not a published standard.** GTSP is the product/project name. The existing `VERGE-protocol-specification.md` describes an earlier protocol proposal and `securelink` holds an educational prototype. This plan develops that proposal under GTSP; it does not claim wire compatibility or production readiness. Consult component READMEs and tests for actual behavior. No independent cryptographic review, formal proof, safety certification, or multi-vendor interoperability assessment has been completed.

## 1. Executive summary

GTSP is a proposed secure device-to-device ecosystem: a language-neutral protocol and profiles; Python and later embedded SDKs; a gateway; an optional control plane; trust, audit and monitoring services; and interoperability tooling. The first commercial hypothesis is that a utility or AMI operator will pay to improve gateway-to-meter authentication and credential visibility while retaining existing meters. Validate that hypothesis through interviews and a bounded read-only pilot before investing in broad replacement of industry standards.

The baseline uses established mutual TLS 1.3, approved cryptographic primitives and explicit authorization. Advanced capabilities are design targets, not current functionality. The existing protocol prototype supports TLS 1.3 over TCP, signed scoped capabilities, strict JSON, connection-scoped sequence checks, a simulated read and in-memory audit. A gateway adapter demonstrates a read through that protocol; a separate local control-plane demo provides tenant-filtered registration, a quarantine status flag, and mutable audit/usage records. The control-plane demo is not connected to devices or the gateway. It does not provide durable replay protection, lifecycle PKI, offline authorization, firmware updates, attestation or a production control plane. A signed measurement cannot by itself prove sensor accuracy, truthful time or trustworthy firmware. Network unavailability, endpoint compromise and physical effects remain outside simple protocol guarantees.

## 2. GTSP product vision

**What it replaces:** a particular proprietary session, ad hoc authentication scheme or manual credential workflow only after a reviewed feature, security, safety and regulatory mapping. GTSP does not inherently replace a physical network, metering data model or backend business process.

**What it complements:** map DLMS/COSEM meter objects through a gateway without changing billing semantics; bridge OCPP to a charge-point management system; use MQTT/TLS for event distribution, CoAP/OSCORE for constrained endpoints, or OPC UA/Modbus through explicit adapters. This is an integration pattern, not a claim that existing protocols are less secure. A terminating adapter is a trust boundary and sees plaintext; it cannot represent unsigned legacy readings as meter-signed.

**What not to replace initially:** certified metrology, legal-for-trade billing, protection relays, independent local interlocks, regulation-mandated protocols or critical HES/MDM/OCPP semantics. Migration sequence: inventory systems and regulations; map read-only values/units; deploy a simulator and isolated gateway; compare shadow reads with authoritative systems; test failure/rollback; run a restricted pilot; expand only after approval. Identify data ownership, authority and liability before cutover.

### Product packaging hypothesis

All products are targets. Free means a proposed community offering, subject to license review. Paid support must not make security fixes unavailable to supported community users.

| Product | Features / buyer / deployment | Dependencies and API | Free vs paid / upgrade | Trust boundary and operations |
|---|---|---|---|---|
| GTSP Core | Wire profile, secure sessions; OEM; firmware or on-prem | TLS, codec, identity store; protocol messages | Free specification/reference; paid hardening/support | Device keys and runtime; patch and compatibility lifecycle |
| Python SDK | Typed async commands/events; HES developer; service | Core and TLS; connect/execute/events | Free basic SDK; paid SLA | Process sees plaintext and secrets; update and secure storage |
| Device SDK | Embedded firmware ports; OEM; device | Native TLS, entropy, secure storage; device APIs | Reference/tests free; paid supported OEM ports | Hardware/bootloader and memory safety; long-term support |
| Gateway | Adapter, routing and queues; utility; edge VM/appliance | Core, driver, local durable state; gateway API | Basic bridge free; enterprise HA/adapters paid | Trusted terminating bridge; host hardening, backpressure and audit |
| Control Plane | Registry/policies/fleet; security team; SaaS/private | Database, identity provider, trust service; REST | Local demo free; paid fleet subscription | Tenant isolation, admin privilege; on-call, backups, incident response |
| Certificate/Key Manager | Enrollment, renewal, revocation; security; managed/private | Customer PKI/HSM/KMS; lifecycle API | External CA integration free; orchestration/managed service paid | Issuers and key custody; split duties and monitored rotation |
| Audit/Compliance | Evidence, export, retention; risk team; SaaS/on-prem | Event store, checkpoint keys; query/export API | Basic logs free; anchored retention/reporting paid | Restrict evidence access; monitor anchors and restore |
| Security Monitor | Detections/SIEM feed; SOC; managed/private | Telemetry and rules; alert/event APIs | Metrics free; managed detection paid | Alerts cannot bypass interlocks; false-positive and response process |
| Certification Toolkit | Vectors/harness; vendors; local/lab | Frozen profiles, test CLI and reports | Public vectors; paid independent testing/renewal | Protect vendor information; narrowly scope certification claims |
| Enterprise Support | SLA, training, incident escalation; procurement; service | Supported releases and support portal | Community docs; paid support contract | Approved access, limited secret sharing, staffing and data residency |

## 3. Protocol architecture

Separate transport, security, authorization and domain semantics. Candidate baseline `GTSP-TLS-STREAM-1` uses TLS 1.3 mutual authentication over TCP on Ethernet, Wi-Fi or cellular; define a versioned application profile and no plaintext fallback. UDP needs an independently reviewed DTLS profile. Serial/RS-485 require specified framing, addressing, arbitration, flow control and loss handling. BLE and store-and-forward need distinct profiles and end-to-end identity designs. Media are not automatically cryptographic profiles.

```mermaid
flowchart LR
 Meter[Meter domain] --> SDK[Device SDK and policy]
 SDK --> TLS[Authenticated secure session]
 TLS --> Net[Transport adapter]
 Net --> Gateway[Gateway and vendor adapters]
 Gateway --> HES[HES / MDM / IoT systems]
 Gateway -. lifecycle / audit .-> CP[Optional control plane]
 CP --> Trust[PKI and trust services]
 CP --> SOC[Monitoring and SIEM]
```

The target deterministic CBOR profile needs explicit size/depth bounds, canonical encoding, strict critical-field handling and conformance vectors. Include version, type, authenticated sender/receiver, session ID, directional sequence, command ID, correlation ID, body, capability reference and optional freshness/receipt. Bind device IDs to the authenticated peer. Bound lengths before allocation and reject unknown critical fields. Require ordered sequences on a TLS connection; durable command IDs and a journal handle retries across connections. TLS record integrity alone does not prevent replay across sessions. Define exact TLS policy, ALPN, schemas, identity mapping, timeout and error semantics before interoperable release. The existing Python-specific JSON prototype is not the target CBOR profile.

## 4. Security architecture

Use maintained TLS and cryptographic libraries; never invent a cipher or key exchange. TLS 1.3 provides a confidential authenticated channel with ephemeral key agreement when configured accordingly. Verify expected identity and role, certificate chain, profile and version floor; certificate validity alone is not operation authorization. Disable early data for commands. Enforce signed scoped capabilities and local policy per operation; protect against resource exhaustion before costly work.

An offline/protected tenant root authorizes separate operational issuers for device certificates, capabilities, firmware and audit checkpoints. Manufacturing identity supports enrollment; operational identity identifies an active participant; separate recovery authority enables restoration. Use TPM, secure element, HSM or KMS where supported, retaining public metadata or handles rather than plaintext keys in the control plane. Raw keys and high-entropy PSKs need separately reviewed profiles; passwords are not device keys. Avoid escrow of non-exportable device private keys by default. Break glass requires named, time-limited, independently approved and audited authority, never a universal backdoor.

Lifecycle: manufacture unique key and record provenance; authorize ownership and provision; register device; authenticate expected peer; issue and renew certificates with proof of possession; rotate with bounded overlap; distribute revocation; suspend/quarantine; recover from a separate trust authority after removing attacker control; replace under a new identity with an audited inventory link; retire and destroy accessible secrets. Expiration requires trustworthy time. Disconnected devices cannot learn immediate revocation; limit offline scope and freshness, and deny actions requiring unavailable freshness. Logical counters provide ordering only if persistent and rollback protected; they do not establish elapsed time. TLS key update alone does not heal a compromised current state; fresh authenticated exchange after cleanup and replacement of stolen long-term credentials are needed.

Secure boot and attestation require a trusted verifier, nonce-bound evidence and approved measurements. They do not prove sensor accuracy. Firmware updates need separately signed model-specific manifests, protected monotonic security versions, verified boot and power-loss-tested recovery. Transport encryption does not substitute for signature validation.

## 5. Advanced feature catalogue

Each item below is a target unless explicitly called prototype behavior. Production use requires a reviewed normative profile, implementation and evidence.

| Capability | Target mechanism and boundary | Status/dependency |
|---|---|---|
| Mutual auth, hardware identity, provisioning | TLS mTLS, expected peer, protected per-device key, inventory-authorized zero-touch enrollment | Prototype mTLS only; hardware provisioning needs PKI and OEM process |
| Forward secrecy, key ratchet, recovery | Ephemeral exchange, bounded TLS key lifetime and key update; new trusted full exchange after compromise removal | Prototype TLS sessions; KeyUpdate is not self-healing recovery |
| Capability/attribute policies | Signed issuer/subject/audience/operation/resource grant plus local ABAC, constraints, expiry and revocation | Prototype scoped grant and in-memory revocation only |
| Attestation, secure boot, firmware identity/update | Nonce-bound evidence and trusted verifier; signed manifest, image hash, verified boot and anti-rollback | Future secure hardware and verifier; test power-loss recovery |
| Replay and sequence windows | Session sequence plus durable command IDs; authenticated datagram windows in a separate profile | Prototype per-connection sequence only; no durable replay state |
| Receipts and audit | Signed command digest/result/counter and externally anchored audit-chain checkpoints | Prototype chain is unsigned, memory-only and unanchored |
| Transaction, prepare/commit/rollback | Durable PREPARED, COMMITTED, ABORTED, UNKNOWN and device-specific reconciliation | Future; irreversible physical effects cannot generally roll back |
| Offline/store-forward | Scoped signed objects, protected expiry/counters, bounded queues, deduplication and revocation freshness | Future trusted time/storage; stale revocation remains |
| Secure groups | Reviewed membership, epoch, sender signatures, replay state and individual authorization | Future; shared key alone cannot identify individual sender |
| Multi-party approval/adaptive security | Independent signatures over exact device, intent digest, scope and expiry; risks increase checks, never lower baseline | Future policy and approval infrastructure; induced lockouts possible |
| Rate limiting/DoS/privacy | Bounded parsing/queues, admission controls, privacy-minimized IDs, retention and optional aggregation | Future production limits; jamming and traffic analysis remain |
| Determinism/schema and protocol version | Canonical CBOR, profile negotiation after TLS, critical-field rejection, test vectors | Future; prototype uses Python-specific deterministic JSON |
| Transports/discovery | Separate TCP, UDP/DTLS, serial, RS-485, Wi-Fi, cellular and relay profiles; non-authoritative rotating discovery hints | TCP prototype only; other profiles need review, MTU and arbitration testing |
| Time/diagnostics/configuration | Authenticated time with uncertainty/rollback protection; counters for ordering; scoped diagnostic/configuration schemas | Future trusted time, policy and safety requirements |
| Quarantine/reset/replacement/retirement | Deny protected work, alert and enter local safe state; reset operational keys through separate enrollment authority | Local API stores a quarantine flag only; no enforcement. Reset/replacement/retirement require future hardware lifecycle and safety review |
| Fleet policy and regional tenancy | Versioned signed policies, tenant-isolated identities/data/keys and regional placement | Future production control plane, customer ownership and ops |
| Observability/integration | Structured security events, audit export, Prometheus/OTel, SIEM, signed webhooks, REST | Future reliable pipelines, auth and retention; audit completeness requires durable anchors |
| Admin roles, SSO/MFA | Federated identity, MFA, scoped RBAC, separate duties, short-lived credentials and admin audit | Future IdP and access review; SSO does not replace service identity |
| HA, backup and DR | Tested regional replication, encrypted backups, agreed RPO/RTO and safe journal reconciliation | Future; restored snapshots may roll back counters or duplicate physical actions |

## 6. Smart-meter and energy features

Define a versioned energy domain profile separately from transport, preserving existing vendor identifiers and authoritative systems. The first pilot is read-only. A data object includes tenant/site/device, meter/channel, quantity, fixed-point value/scale, unit, capture time with uncertainty, source sequence, quality, schema version and provenance. Domain experts must define time zones, DST, register rollover, corrections and retention. Avoid ambiguous floating-point billing calculations.

| Domain | Proposed operations and validation |
|---|---|
| Instantaneous/on-demand | Voltage, current, active/reactive power, power factor, frequency and energy; phase, unit and quality required. Validate schema and flag implausible values without silently changing them. |
| Load profile/block load | Retrieve bounded time ranges using continuation cursors; detect missing, duplicate and corrected intervals and meter clock discontinuities. |
| Billing | Export meter registers, tariff periods and corrections from certified systems. GTSP is not the legal metrology or billing authority. |
| Events | Retrieve power failure/restoration, tamper, network and diagnostic events using IDs and cursors; account for gaps and delayed delivery. |
| Operations | Scoped remote configuration, diagnostics, authenticated time updates, firmware, replacement and decommissioning, with device-specific interlocks and approvals. |
| Quality and provenance | Check freshness, ranges, units, source/adapter and counter gaps; label unsigned legacy data as adapter-observed. |

**Measurement trust chain:** meter signs a domain-separated canonical reading, device/channel, value/units, interval, sequence, time/uncertainty and evidence reference; gateway verifies registered key, signature, schema, freshness and policy; independently verifies fresh attestation bound to the measurement where available; signs a receipt over the digest and its asserted receipt time; anchors audit checkpoints and reconciles missing counters. A receipt proves that a gateway signed an assertion, not indefinite storage. A firmware version string alone proves nothing; binding actual measured execution to each reading is nontrivial. Trusted time needs a protected source; otherwise report ordering and uncertainty. Signatures detect modification and demonstrate key possession under trust assumptions; a compromised sensor, firmware or key can still produce false readings.

## 7. Gateway architecture

Separate transport endpoint, peer identity mapping, policy verifier, command dispatcher, DLMS/OCPP/Modbus adapters, bounded queue, durable journal, audit spool, observability and HES/MDM connectors. Isolate vendor parsing. Keep keys in a secure store or hardware where available. Signed meter evidence may survive a relay; unsigned legacy readings must be identified as adapter-observed. A TLS-terminating gateway sees plaintext and is a trust boundary.

Locally enforce authorized peers and allow offline operation only under cached policy and freshness limits. Use protected journal/idempotency, bounded storage, backpressure and safe reconnect. Queue overflow or stale policy denies operations needing unavailable guarantees. Local device interlocks govern physical safety. Bound concurrency and privileges, monitor lag/clock health, and reconcile protected state after replacement; snapshot rollback can re-enable replay. The simulator and gateway adapter in the repository remain experimental and are not a production gateway.

## 8. Cloud control-plane architecture

Start with a regional single-tenant customer environment; add multi-tenancy only after isolation validation. Logical services include tenant/organization and SSO/RBAC; registry/sites/groups; credential lifecycle; policy/capability management; firmware catalog/campaigns; audit/export and event ingestion; alerts and health; metered usage/subscriptions; API credentials and webhooks. Control-plane intent cannot silently override device-local safety.

Every request authenticates a principal, derives authorized tenant context server-side, checks role/scope, applies policy and records an administrative audit. Scope SQL, cache, objects, telemetry and encryption keys to tenants; database row-level security is defense in depth. Separate tenant key custody and enforce region across database, objects, logs, backups and subprocessors. For mutations use idempotency key plus persisted request hash/outcome; enforce optimistic versioning for updates. Secrets and raw grants are not logged. Endpoints below are **target contracts, not a claim of implementation**:

| Endpoint under `/v1/tenants/{tenant}` | Input → result | Authorization/side effect |
|---|---|---|
| `POST /devices` | ownership proof, public credential, site/model → ID/status | Enrollment role; reject duplicate identity conflicts |
| `POST /devices/{id}/credentials` | CSR/proof of possession → issuance job | Issuer role and separately controlled CA; no private key upload |
| `POST /policies` | versioned policy → immutable ID/version | Policy admin; reject unsafe or invalid rules |
| `POST /capabilities` | subject/audience/operation/resource/constraints/expiry → signed grant | Issuer role and tenant key; local safety still applies |
| `POST /devices/{id}/quarantine` | reason/state → audit and intended state | Security role; device acknowledgement distinct from cloud intent |
| `POST /firmware-campaigns` | approved manifest/cohort/rollout → campaign | Release role, approvals, anti-rollback and staged feedback |
| `GET /audit` | bounded filter/cursor → authorized records | Audit-reader role and retention-aware access |
| `GET /usage` | billing period/dimensions → usage | Billing role; report deduplication and correction semantics |
| `POST /subscriptions` | plan/entitlements → version/status | Billing admin; subscription cannot bypass safety or security controls |
| `POST /users`, `POST /sites` | user role or site → versioned resource | Tenant admin; SSO/MFA and least privilege |

Webhooks carry immutable event ID, tenant and schema version; sign exact body, retry with bounded backoff and document duplicates. Subscribers verify signatures and deduplicate. Scope/hash/rotate/revoke API keys. Interactive administrators use an approved IdP and MFA. Metering and billing are separate from authorization and device safety; define graceful behavior during subscription outages.

## 9. Python monorepo design

Target monorepo: `gtsp/protocol`, `crypto`, `identity`, `authorization`, `capabilities`, `sessions`, `transport`, `commands`, `reliability`, `audit`, `device_sdk`, `gateway`, `control_plane`, `admin_api`, `billing`, `observability`, `cli`; plus `docs`, `examples`, `tests`, `fuzz`, `deployments`. Exchange typed interfaces rather than global state; inject crypto, repositories, policies, time and transports. Cancellation after a write may leave the outcome unknown. Python 3.10+ is a target for backend/SDK; constrained devices need a native SDK or feasibility study, not an assumed CPython port.

Target technologies: `asyncio`, dataclasses/Pydantic, maintained `cryptography` and system TLS, vetted deterministic CBOR with strict profile tests, FastAPI routing, SQLAlchemy/PostgreSQL for transactionally consistent registry and journal. Use Redis only for justified transient queues or rate limits, never as the sole source of truth for irreversible actions or security counters. Add structured redacted logging, Prometheus, OpenTelemetry, least-privilege deployments, dependency locks and SBOMs. Apply pytest, Hypothesis, Ruff, MyPy, Bandit and Semgrep in CI. Docker and Kubernetes files are not themselves evidence of secure deployment.

Current code is exploratory. Prototype files, local-only stores, simulated devices and API scaffolds are not a production registry, secure gateway or HA service. Mature components through threat modeling, durable storage, concurrency/tenant tests, restore drills, independent review and staged deployment.

## 10. API and SDK design

SDK goal, **not currently available**:

```python
async with GTSPDevice.connect(
    endpoint="gateway.example.com:4433",
    identity=device_identity,
    credential_store=credential_store,
    policy=local_policy,
) as peer:
    reading = await peer.execute(
        command="meter.read.instantaneous",
        parameters={"channels": ["voltage", "current", "power"]},
        capability=signed_capability,  # issued credential, not a permission string
        idempotency_key=request_id,
        timeout=10.0,
    )
```

Expose typed authentication, authorization, replay, transport and outcome-unknown errors, cancellation and explicit close. A timeout after a mutating command must not imply failure or trigger a blind retry. `issue_capability`, `revoke_capability`, `register_device`, `rotate_credential`, `quarantine`, `get_audit`, `start_firmware_campaign` and `verify_attestation` belong to appropriately authorized components. CLI management uses the same API and machine-readable redacted errors; webhook delivery follows the signed idempotent contract above.

Language-neutral interoperability depends on frozen profiles and vectors, not Python behavior. Consider TypeScript control-plane client, Go gateway/operations client and embedded C implementation after memory-safety and hardware review. Each needs independent conformance, algorithm support and compatibility testing. The existing `VergeClient` API differs from this target.

## 11. Data model

Use opaque IDs, immutable creation records, optimistic versions and tenant-scoped foreign keys. A client-supplied tenant ID is not authorization.

| Entity | Core fields and invariant |
|---|---|
| Tenant, organization, site | Tenant ID, region, status, owner, policy and retention; site belongs to tenant. |
| Principal and role | Identity-provider subject, tenant, role/scope and expiry; separate duties. |
| Device and credential | Device ID, tenant, model/site, state, public-key fingerprint, issuer, version, validity and revocation; no plaintext private key in registry. |
| Policy and capability | Immutable policy version/hash; issuer, subject, audience, operation/resource, constraints, grant ID, validity and revocation. |
| Session and command | Device pair, profile/version and state; command ID, request digest, policy version, journal state/outcome and retention. |
| Measurement/event | Device/channel, type, fixed-point value/unit, interval/time confidence, quality, source sequence and evidence hash; track corrections. |
| Firmware/campaign | Signed manifest digest, model, security version, image hash, approval, cohort, rollout stage and device results. |
| Audit/alert | Actor, tenant, device, action, outcome, correlation ID, event digest/checkpoint; alert rule and investigation status. |
| Subscription/usage | Tenant plan/version, feature entitlement, period, deduplicated event, metering rule and billing export. |

Use durable idempotency key `(tenant, authenticated subject, target device, command_id)` with request digest. An identical retry returns stored result or `UNKNOWN`; different digest is a conflict. Database and physical actuator generally cannot share a transaction: effect between durable states requires readback or human recovery. Retention and privacy policies must handle deletion of personal telemetry and authorized minimal audit records.

## 12. Deployment architecture

A utility pilot can run a hardened gateway and single-tenant control-plane test environment in the customer's region. Segment field, gateway, HES and management networks; no public inbound management port by default. Put signing in customer HSM/KMS or approved managed boundary, use per-service identities, encrypt transport/storage, protect secrets outside images and use SSO/MFA. Offline operation is limited to stated policy and freshness.

Managed deployment needs explicit region selection, tenant isolation and key separation, tested multi-zone consistency, encrypted immutable backups, tested restoration, incident notification, subprocessors, contractual RPO/RTO and customer access rules. Multi-region failover may roll back counters or duplicate actions: fencing, journal reconciliation and external anchors are prerequisites. Horizontal scaling requires partition ownership or strongly consistent command state and bounded queues. Validate non-root containers, image signatures, admission controls, resource limits, read-only filesystem and network policies; none alone confers certification.

## 13. Security threat model

Threats include malicious networks, cloned identities, compromised gateways/peers, administrators, supply-chain compromise, stolen keys, replay and downgrade, tenant isolation failure, rogue updates and state rollback. Expand into attack trees and device-specific safety cases.

| Threat / path | Prevent/detect | Residual risk / recovery |
|---|---|---|
| MITM/injection/replay/downgrade | mTLS, strict profile, peer binding, local authorization, durable IDs and version floor | Stolen CA or endpoint defeats assumptions; isolate, revoke, replace and reconcile. |
| Compromised device or copied key | Hardware protection, attestation, scoped permissions and behavior alerts | Authorized peer can lie or misuse allowed access; quarantine and independent recovery. |
| Compromised gateway | Restricted credentials, process isolation and signed meter evidence | Terminating gateway sees plaintext and can suppress/delay; isolate and verify downstream evidence. |
| Stale offline revocation or clock | Bounded grants, protected time/counters and fail-closed sensitive operations | Immediate revocation is impossible while disconnected; manage operational safety consequences. |
| Stolen administrator/insider | SSO/MFA, separate duties, narrow break-glass, immutable audit | Collusion or compromised IdP remains; revoke, investigate and recover independently. |
| Cross-tenant disclosure | Per-layer authorization, DB constraints/RLS, separate keys and penetration tests | Shared runtime is a boundary; isolate tenant, rotate and respond. |
| Rogue firmware/supply chain | Separate firmware signer, validated manifest/version, secure build and dependency review | Compromised signer or approved vulnerable code; halt, revoke and recover. |
| Resource exhaustion | Quotas, bounded inputs, admission controls and segmented networks | Saturation and attacker-triggered lockout persist; filter and allow approved recovery. |
| Restored snapshot/split brain | Protected counters, journal, fencing and external checkpoints | If all trusted state rolls back, history cannot be reconstructed reliably; halt sensitive actions. |

Protected properties depend on valid peer credentials, correct authorization, secure key custody and trusted components. Channel encryption does not hide all metadata, guarantee availability or prove physical sensor truth. Document physical controls, operator access and key lifecycle per deployment and revisit the model after trust-boundary changes.

## 14. Testing and certification plan

Create traceable requirements and record exact profile/version, system under test, dependencies and evidence. No prototype test proves production security or certification.

1. **Engineering:** unit/integration tests for identities, TLS, authorization and schemas; property tests for canonical parsing/state machines; network loss, duplicates, reordering and truncation; tenant isolation, idempotency conflicts, receipt/audit corruption. Automate static checks, dependency/secret scans, SBOM and provenance on each release.
2. **Safety/resilience:** inject power failure at every journal and update boundary, test actuator readback and uncertain outcomes, clock rollback, restored backups, split brain, CA outage, corrupt credentials, full disks and network loss. Measure load/endurance on supported hardware and links. Validate emergency behavior with the customer's safety authority.
3. **Security:** threat modeling; Tamarin or ProVerif model for identity agreement, secrecy under specified compromise, authorization and replay, including counterexamples; coverage-guided parser/state fuzzing; independent cryptographic/architecture review, penetration testing and hardware side-channel review. Models do not prove implementation correctness. Maintain disclosure/advisory and CVE-coordination processes, supported-version policy and annual assessment; start a bug bounty only with adequate triage capability.
4. **Interoperability:** publish normative schemas, positive/negative vectors, profile registry and compatibility policy; test two independent implementations and real OEM hardware across reconnect, expiry and faults. Reports identify versions, roles, capabilities and transports. A read-only harness does not certify firmware safety or regulation.
5. **Certification:** obtain applicable metrology, industrial safety and cybersecurity advice; engage accredited labs as required. Create independently governed conformance tests, repeatable harness, appeals and renewal retesting. Distinguish conformance, security assessment and regulatory certification; claim no ISO/IEC or IEC certification without assessment by the appropriate body.

Pilot gate: agreed scope and data handling, identity custody, isolated test credentials, threat model, rollback and incident contacts, read-only operations, tested recovery and evidence-backed go/no-go. Production rollout requires critical findings resolved and residual risks accepted by the customer.


## 15. Competitive comparison

These comparisons describe the proposed product direction, not proven advantages. Profiles and implementations vary. VERGE is the draft protocol in the existing repository; GTSP is the commercial project name. Actual code consists of a narrow read-only TCP/TLS educational prototype, a gateway adapter, and a disconnected local control-plane demonstration. Nothing is certified or production-ready. In particular, existing industry standards already support features that GTSP proposes. [DLMS companion profiles](https://www.dlms.com/generic-companion-profiles/) define data, technical and security requirements for metering, while [OCPP 2.0.1](https://openchargealliance.org/protocols/open-charge-point-protocol/) includes device management, transaction handling and security. Refer to each implementation and edition for an actual selection.

| System | Security / identity / authorization | Offline, audit, firmware, key lifecycle, reliability | Meter, EV, gateway and cloud / commercial implications |
|---|---|---|---|
| GTSP target | Mutual authentication and scoped grants planned, actual demo uses TLS mTLS and signed capability | Roadmap: durable replay, offline, anchored audit, firmware and lifecycle; not yet implemented | Target profiles, gateway and control plane; no certified domain profile; migration and certification costly |
| DLMS/COSEM | Mature security suites, device access control; configuration matters | Meter profiles and implementations define controls, logs, update and reliability | Strong meter model and ecosystem; cloud tenancy and commercial terms depend on supplier; integrate first |
| OCPP | Version/security-profile dependent authentication and TLS | Device management, security events, firmware workflows available in applicable profiles | EV/CSMS model and certification ecosystem; cloud/tenancy depends on provider; preserve OCPP semantics |
| MQTT + TLS | TLS identity optional; broker access control and topic authorization | QoS and retained messages vary; end-to-end audit, offline semantics and firmware require application | Brokered integration, no meter/EV model built in; mature infrastructure; GTSP gateway may complement |
| CoAP + OSCORE | Object-level end-to-end security and replay controls; ACE may authorize | Constrained and intermittent designs supported by profiles; lifecycle and firmware need integration | Useful constrained baseline; domain/cloud requirements external; profile testing required |
| OPC UA | Secure-channel and certificate/role options with security modes | Audit, lifecycle and update vary by implementation and companion specification | Industrial information models and substantial vendor ecosystem; retain installed flows and information models |
| Modbus TCP | Base protocol does not itself supply strong authentication or encryption; protected variants/segmentation needed | Application/infrastructure supplies lifecycle, audit, replay and recovery | Broad industrial base, simple integration; legacy adapters require containment; no native cloud tenancy |
| TLS 1.3 / DTLS 1.3 | Proven secure-channel mechanisms; authentication and policies depend on deployment | Channel replay protection differs from durable command replay; applications supply audit and firmware | Foundation, not a domain model or SaaS; lowest-risk approach is layering on existing libraries |
| QUIC | TLS-based encrypted transport and stream reliability; application auth and permissions remain external | Handles network transport recovery; durable command audit and firmware are application-level | Suitable where available; implementation effort, licensing and fleet support depend on product |
| Matter | Commissioning, secure device communication and application profiles are defined by ecosystem | Lifecycle and updates depend on device/profile; investigate exact capabilities and roles | Strong building/home ecosystem, not a utility billing data model; membership and certification apply |
| WireGuard | Authenticated encrypted IP tunnel | Network replay and key lifecycle, not per-command authorization, audit, firmware or delivery | Gateway network protection; complements domain protocols; no device-domain/cloud product built in |
| Proprietary IoT | Security, identity and scope vary materially | Offline, audit, lifecycle and support vary by vendor | Potential integration friction and lock-in; gateway adapter and contractual transition may reduce migration cost |

Do not replace regulatory meter data models, billing validation, safety interlocks, certified OCPP endpoints or existing operating workflows in an initial pilot. GTSP may initially replace a bespoke gateway-to-service security envelope only where endpoints, control, risk and contract allow; it complements DLMS, OCPP, MQTT, Modbus and CoAP through explicit adapter and trust boundaries. TLS termination at a gateway exposes data to that gateway. Evaluate migration using measured operating cost, security posture, integration and conformance; no blanket security superiority claim. OCPP version and security features are documented by [Open Charge Alliance](https://openchargealliance.org/wp-content/uploads/2024/01/new_in_ocpp_201-v10.pdf); DLMS qualification already distinguishes core compliance and profile compatibility ([DLMS UA](https://www.dlms.com/qualification/)).

## 16. Revenue models

Margin, cost, sales difficulty and churn assessments below are directional hypotheses, not revenue forecasts. Gross margin is `(revenue − directly attributable delivery and support cost) / revenue`; allocate engineering and certification overhead separately. Price discovery and customer evidence are mandatory before publishing a rate card.

| Model | Pricing logic and customer value | Main costs and margin potential | Sales difficulty, scale, churn and launch |
|---|---|---|---|
| Open core + paid enterprise | Free interoperable spec/core, paid operational features and SLAs; removes evaluation friction | Maintenance, security fixes, support; software can have high incremental margin once support is standardized | Medium sales; broad distribution; conversion and fork risk; start only after license/security governance |
| Per-device annual | Annual active managed device bands and contracted minimum; simple fleet budgeting | Registry, crypto, service and support per device; margin depends on density and telemetry | Procurement/volume negotiation; scalable; device-count contraction creates churn; after pilot |
| Per-gateway annual | Annual supported gateway instance/site with device allowance and capacity ceiling | Edge support, OTA fleet, integration; relatively predictable, but site visits hurt margin | Medium enterprise sales, moderate scale; renewal depends on operational value; early commercial option |
| Per-message | Bundled included traffic plus documented metered overage; align high-volume usage and cost | Ingestion, storage, egress and billing accuracy; variable gross margin | Difficult for critical operations when cost uncertain; high-volume scalable; risk if message spikes; use optional after measurement |
| Lifetime embedded | One-time per device or production batch plus separate support/security-update term; OEM accounting | Long-lived vulnerability remediation, hardware support and field liability; unknown tail can erase margin | Long OEM negotiations; high scale, low recurring renewal but exposure; delay until costs/contract defined |
| SaaS | Per active device + fixed tenant/platform fee + documented capacity/retention overages | Cloud, HSM/KMS, security, SRE, backups, compliance and customer success; margin improves with utilization | Security/data residency due diligence, SaaS competition and churn; after secure beta |
| Enterprise subscription | Annual committed tier, instance/device allowances and support service level | SRE, customer success, account management and compliance; contract margin depends on custom commitments | Long sales and procurement; scalable if standardized, lower churn if integrated; post-pilot |
| Services | Fixed milestone price or capped time-and-materials for integration, migration, assessment and training | Skilled people, delivery, travel and warranty; utilization determines margin | Easier to sell a focused pilot, low software scale; project churn; start first with explicit scope |
| Certification | Fee per model, profile and test cycle plus annual listing/update review; transparent independent governance | Lab time, test maintenance, appeals, impartiality and liability; moderate margin without conflicts | Hard until independent adopters exist; initial low scale and recurring fee sensitivity; later |
| Managed security | Fixed tenant service + device/key operations + optional response retainer | HSM/KMS, analysts, on-call and breach exposure; margin depends on automation and bounded SLA | High trust/liability and long sales; limited early scale; medium-to-high churn when value unclear; after external review |

Feature boundaries should preserve interoperable and secure basic usage. Paid modules could include fleet policy, delegated administration, advanced audit search, HA and managed operations; do not withhold essential fixes, secure defaults or a publicly documented protocol. Terms must distinguish a vendor conformance badge from independent cybersecurity or regulatory certification.


### Proposed product packaging

All entries are product proposals, not current deliverables. The existing protocol and gateway prototypes and local control-plane demo have only the features listed in their respective READMEs. Pricing and upgrade triggers are hypotheses to validate; dependencies and security boundaries require implementation and assessment before sale.

| Product / customer | Features; deployment; dependencies; API | Free vs paid / pricing / upgrade | Security boundary and operations |
|---|---|---|---|
| GTSP Core / implementers | Public stream profile, codec and conformance vectors; embedded or on-prem; relies on vetted TLS and registry policy; wire/profile APIs | Free Apache-licensed core; separately owned enterprise additions may be paid; upgrade by support/service needs | TLS peer, credential validation and host isolation; publish fixes, version support and vulnerability notices |
| Python SDK / HES integrators | Async device clients, typed commands and examples; customer Python process; core and cryptography library; `connect`, `execute`, receive and close | Existing core remains Apache 2.0; optional separately licensed enterprise SDK modules/support by contract; upgrade for supported integrations | Runs with application privileges; protect keys, validate schemas, patch dependencies, report compatibility |
| Device SDK / meter and gateway OEMs | Portable native client, transport adapters and hardware-key interfaces; device/embedded; target MCU, RTOS and TLS; C-facing device/session APIs | Evaluation simulator free; separately licensed OEM SDK/support via device/batch or subscription if ownership allows; move on production rights | Device firmware and hardware trust boundary; toolchain, secure boot, memory budgets and OTA support |
| Gateway / utilities and integrators | Adapter, routing, bounded queues, policy and telemetry; edge VM/container; device SDK, durable store and legacy protocol adapters; local management API | Community reference where available; enterprise gateway per instance/site, capacity and support term; upgrade for support/HA | TLS endpoint terminates trust and can see plaintext; OS hardening, patching, log protection, secure remote access |
| Control Plane / fleet operators | Registry, tenant, grouping, policy, configuration and role management; SaaS or dedicated install; DB, identity provider and secure key services; REST tenant/device/policy APIs | Synthetic sandbox free; tenant/device subscription, contracted enterprise options; upgrade for production fleet, HA or residency | Tenant isolation and service authorization; backup, SRE, DR and access reviews |
| Certificate and Key Manager / security operations | Enrollment, issuance workflow, rotation, revocation and HSM/KMS integration; dedicated service/cloud; CA/HSM and inventory; certificate lifecycle API | Test CA tooling free; production tenant/device and key-operation fees; upgrade for managed lifecycle | CA/HSM and issuer administration are high-trust boundaries; quorum, audit, recovery, revocation and key custody contracts |
| Audit and Compliance Platform / security and compliance teams | Search, retention, anchored exports and reports; SaaS/on-prem; trusted audit pipeline and retention store; audit search/export API | Basic local event export in free core when implemented; paid retention/reporting subscription; upgrade for longer retention and evidence workflows | Audit integrity, authorization, confidentiality and storage anchors; monitor truncation, verify backups and support legal holds |
| Security Monitor / SOC and OT security | Rules, anomaly alerts, quarantine workflow and SIEM export; tenant service/on-prem; authenticated event source and policy engine; event, alert and case API | Basic logs free; paid rules/monitoring and response service; upgrade for 24/7 support | Observability is sensitive; isolate tenants, reduce false positives, prevent automatic unsafe shutdown, define incident SLAs |
| Certification Toolkit / device vendors and labs | Profile vectors, simulator and conformance reports; offline lab; frozen spec, test reference endpoints; CLI and results schema | Public vectors where licensed; optional paid lab assessment and listing per model/profile/version; upgrade for independent testing | Test tool/lab authority separate from vendor consulting; reproducibility, appeals, no implied cybersecurity certification |
| Enterprise Support / operators and OEMs | Support, training, migration and incident escalation; remote or on-site; contracted scope and product compatibility; ticket/escalation interfaces | Community issue tracker free; annual tier or capped professional services; upgrade for defined response coverage | Human access, least privilege and customer consent; customer-owned incident decisions and documented service responsibilities |


## 17. Pricing framework

Illustrative **assumptions, not market quotes**: a customer pays a fixed annual platform amount `P`, annual active-device amount `D × n`, optional gateway amount `G × g`, metered overage `O × max(0, m − allowance)`, and contracted service amount `S`. Annual recurring revenue is `P + Dn + Gg + overage + S`, excluding one-time pilot/integration, taxes and credits. Define an active device as a unique registered device observed during the monthly billing window; specify decommission/replacement grace, duplicate prevention, partial-year adjustments, offline reporting and dispute reconciliation in the contract. Do not charge repeatedly for transport retries unless agreed.

For a **hypothetical** negotiation: `P=$12,000/year`, `D=$1.20/device-year`, `n=10,000`, `G=$200/gateway-year`, `g=10`, `S=$5,000/year`, and zero overage yield $31,000 recurring annually; illustrative costs of $13,000 give 58.1% gross margin before unallocated overhead. A separately scoped $18,000 one-time pilot is not recurring revenue. These invented values test the formula, not willingness to pay. Vary device count, support hours, HSM calls, audit retention, data egress, deployment model and customer acquisition cost; use sensitivity ranges and calculate cost-to-serve by customer before offering a quote.

| Packaging | Initial proposed entitlement and upgrade trigger | Charging mechanism |
|---|---|---|
| Community/core | Open draft specification, basic SDK and locally runnable simulator without SLA | Free; preserve secure baseline and conformance |
| Starter | One tenant, capped noncritical test fleet, standard retention, business-hours support | Fixed platform fee with cap; move to Professional for production scale or integration |
| Professional | Multi-site fleet, API, operational reports, integrations and defined support response | Platform plus gateways/devices; move to Enterprise for HA, controls and contractual needs |
| Enterprise | Private deployment option, HA, advanced admin/audit and negotiated support | Annual commitment with clear entitlement/overage; security review required |
| Critical infrastructure | Dedicated region/tenant option, resilience and security obligations, custom assurance | Individually scoped contract; no implicit regulatory approval |

Time-boxed free sandbox uses synthetic data and no production security claim. Paid pilots cover people and direct costs with clear success gates, a conversion credit only if negotiated, no automatic production license, and measurable exit. Validate regional taxes, currency, data and procurement constraints with finance and counsel.

## 18. Target customers

The table gives plausible hypotheses, not observed demand, guaranteed sales cycles or fleet sizes. The range of opportunity is operational contract size, not a forecast; validate each with interviews and procurement data. Sales cycles and deployment sizes below are *planning ranges*, with named customer validation required.

| Market / priority | Problem → proposed solution | Buyer / technical decision-maker / budget owner | Integration and security requirement | Hypothesized sales cycle; fleet; revenue; barrier |
|---|---|---|---|---|
| Utilities / 1 | Meter-gateway fleet governance → evidence and policy across sites | AMI director / OT security architect / utility IT-OT executive | Existing HES/MDM, DLMS, outage and billing boundaries; isolation and audit | 9–24 months; 10k–millions meters; enterprise subscription + services; safety, procurement and regulation |
| Meter manufacturers / 1 | Diverse secure integration → OEM SDK and conformance profile | Product VP / firmware security lead / product engineering | Existing DLMS stack, manufacturing PKI, resource-constrained firmware | 6–18 months; 10k–millions units; OEM + support; BOM, certification and firmware changes |
| HES/MDM vendors / 1 | Heterogeneous fleet adapters → gateway integration and evidence API | Platform product director / integration architect / platform P&L | Meter data correctness, existing interfaces and DLMS profile | 6–15 months; 10k–millions; per-gateway / embedded partnership; incumbency and liability |
| AMI integrators / 1 | Project-specific device integration → repeatable deployment | Delivery director / systems architect / project P&L | Multi-vendor data mapping, support contracts, OT security | 6–18 months; 10k–millions; project + support; supplier coordination |
| EV charger manufacturers / 2 | Fleet security and evidence → OCPP-preserving gateway/service | Product VP / charger software architect / engineering | OCPP/CSMS interoperability, signing and charger safety | 6–18 months; 1k–100k chargers; OEM/subscription; certification and crowded market |
| Industrial automation / 2 | Secure legacy edge links → constrained policy gateway | OT operations lead / ICS security architect / operations | OPC UA/Modbus adapters, zones and operational availability | 6–18 months; tens–thousands of sites; gateway + services; downtime and vendor lock-in |
| Solar and battery storage / 2 | Diverse DER telemetry and policy → edge aggregation | DER product director / controls engineer / DER operations | Inverter/BESS protocols and safety limits, local control | 4–12 months; hundreds–100k sites; gateway + SaaS; safety and heterogeneous OEM APIs |
| Building management / 3 | Multi-vendor site security → edge adapter and audit | Facilities owner / BMS integrator / facilities or energy | BACnet/Modbus/OPC compatibility, local availability | 3–12 months; tens–thousands of sites; site subscription; price sensitivity and installer channel |
| Telecom / edge gateways / 2 | Managed secure edge → fleet integration with hardware roots | Edge product director / gateway architect / telecom product | Carrier networks, device management, secure elements and data locality | 6–18 months; 1k–100k gateways; OEM + platform; platform competition and margins |
| Critical infrastructure / 3 | Trusted operations → controlled deployment and evidence | Infrastructure CISO / OT security architect / operator | Air-gapped operations, safety case, sovereign deployment, independent tests | 12–36 months; tens–thousands sites; enterprise/managed services; assurance and liability |
| IoT platform vendors / 2 | Device security lifecycle → SDK and integration API | Platform PM / platform architect / platform GM | Tenant isolation, APIs, credential lifecycle and scale | 4–12 months; 10k–millions devices; OEM / platform fee; existing competing security features |
| Government / public sector / 3 | Supplier interoperability and auditable control → documented profiles | Agency procurement lead / enterprise security architect / agency program owner | Tender, accessibility, data residency, certification and integration | 12–36 months; project-specific fleet; tender + support; procurement duration and assurance |

## 19. Go-to-market plan

**Beachhead ICP:** a utility or AMI integrator operating a heterogeneous smart-meter gateway fleet with measurable manual credential rotation, integration, or audit burden, a willing security sponsor, nonproduction access and a named procurement path. Buyer personas: AMI product owner (reliability and integration), OT security lead (risk reduction and control), HES architect (correct data and compatibility), finance/procurement (cost and support), and the meter/gateway OEM (integration and certification).

**Value proposition to test:** a vendor-neutral gateway integration and security lifecycle workflow may reduce manual onboarding or evidence-gathering effort while retaining existing DLMS systems. Establish baseline effort and failure rates before claiming improvement. Initial sales sequence: 15–25 discovery interviews, 3–5 technical qualification sessions, a scoped paid lab pilot, independently reviewed security controls, then a limited field pilot with a customer-owned safety plan. Numbers are execution targets, not funnel predictions.

Offer a synthetic free sandbox with a conversion review; do not connect unapproved critical devices or actual customer keys. A pilot contract defines roles, acceptance, minimum controls, rollback, data retention, IP, incident response, service boundaries and cost caps. Before enterprise deployment, complete vendor security questionnaires, deployment architecture, business continuity and clear escalation contacts. Channel strategy pairs gateway OEMs and AMI integrators with a documented interface, margin and support responsibility; avoid dependence on a single reseller. Meter OEM sales emphasize signed SDK compatibility and certification without asking customers to abandon DLMS. Customer success tracks onboarding time, successful credential rotation, incident response exercise, audit completeness, retained site/device counts, support cost and renewal health. Review at 30/60/90 days, agree remediation, renew only on measured outcomes and expand by sites or modules with explicit authorization.

## 20. Partner ecosystem

Publish versioned specifications, SDK docs, deterministic vectors, open issue tracking, sample integrations and a synthetic sandbox. Third-party onboarding: agree partner terms and identity; register product/version/profile and SBOM; run self-tests; submit artifacts to a conformance lab; verify against independent implementations and negative vectors; fix failures; receive a time-bounded profile/version badge; retest for material changes or security advisories. Grant no badge until the program and independent governance exist. Set appeals, public certificate status, expiry and revocation, trademark-use policy, test confidentiality and clear separation between commercial consulting and conformance decisions. Certification does not guarantee security or legal compliance.

Offer reference gateway integrations, meter simulators, APIs and test devices; later provide a marketplace with signed artifact metadata, security review, licensing, vulnerability response, publisher support obligations and dispute handling. Establish an open-source security disclosure and patch process before inviting vendors. Free core and paid enterprise must use the same normative protocol; extensions require an openly registered namespace and must not silently weaken security.

## 21. Licensing and IP strategy

The current repository contains an Apache 2.0 license. Preserve it for existing released material and verify file-level provenance and third-party dependencies. Do not suggest retroactively revoking rights already granted under that license; legal counsel must review any future licensing, rights ownership and contribution policy. Recommend a permissively licensed protocol spec and core to encourage interoperability, with separately owned enterprise software, hosted services and support under commercial terms. Have counsel choose whether to license specifications separately under suitable terms including contributor and necessary patent rights. Apache 2.0 offers an explicit contributor patent grant subject to its terms; MIT is simpler but does not contain the same express patent clause. [Apache 2.0 text](https://opensource.org/license/apache-2.0). Neither license clears third-party patents or trademarks, and legal advice is required.

Dual licensing requires rights ownership or sufficient contributor grants; assess a CLA versus Developer Certificate of Origin, privacy, community friction, dependency licenses and SBOM before adopting one. Do not promise future relicensing rights that contributions cannot support. Register and defend the GTSP trademark only after availability search and counsel review; a separate certification mark or licensed badge requires published eligibility, quality control, authorized version/profile scope and withdrawal terms. Patent counsel should evaluate prior art, freedom to operate, novelty and defensive-publication timing before disclosures; this document makes no patentability claim.

OEM and partner contracts specify scope, redistribution, update/support duration, security obligations, liability, audit rights and certification use. Cloud terms specify data ownership, processor/subprocessor roles, residency, retention, export/deletion, backup, incident notice, key custody, business continuity, service levels and termination; customer audit rights must protect other tenants. Define escrow only for keys/data appropriate to the use case: do not escrow device private identities or signing keys by default; recovery procedures must not give operators unauthorized signing ability. Legal and export-control review depends on jurisdictions and deployment.

## 22. Product roadmap

Effort estimates are *person-weeks of engineering* for a small qualified team, not calendar promises; work overlaps, excludes external vendor procurement/fees, and assumes an existing narrow prototype. Independent review and customer work add time and expense.

| Phase | Objective / deliverable | Indicative effort, dependencies and key risk | Validation, exit criteria and revenue opportunity |
|---|---|---|---|
| 0 Research | Prior-art, customer discovery, threat boundaries | 4–8; access to customers/counsel; unproven demand | Document competing alternatives, 15 interviews and decision to proceed; discovery consulting |
| 1 Specification | Freeze one stream profile, schemas and vectors | 8–16; threat model and profile owners; ambiguity | Independent peer review and deterministic positive/negative vectors; funded design workshop |
| 2 Python PoC | Harden bounded implementation and tests | 8–16; profile, PKI test lab; prototype mistaken for product | Explicit implemented-control matrix, threat tests and reproducible demo; paid lab engagement |
| 3 Two-device interop | Independent endpoints and conformance fixture | 8–20; two implementers, hardware; drift and resource limits | Cross-implementation vectors and fault tests; OEM feasibility study |
| 4 Gateway + SDK | Limited DLMS adapter, command semantics, telemetry and SDK | 16–32; customer systems, rights, meter model; adapter trust | Lab acceptance and safe restart/duplicate testing; integration services |
| 5 Security review | Independent crypto, code, deployment and fuzzing review | 6–12 plus remediation; firm and threat model; high findings | Critical/high findings closed or accepted by customer, retest and formal scope; paid assurance only where independent |
| 6 Pilot | Noncritical customer-owned lab then limited field | 12–24; customer approvals, controls, operational runbook | Baseline vs agreed outcomes, safety rollback, incident drill, signed acceptance; paid pilot |
| 7 SaaS/control plane | Tenant isolation, registry, policy, observability and billing | 24–48; security architecture, SRE and support; cross-tenant failure | Isolation, recovery, load, access controls and security review; subscription after beta |
| 8 Enterprise | HA, key management, SSO, residency, contracts | 20–40; demand, infrastructure, compliance obligations | Measured RTO/RPO, tested failover and contractual SLA; enterprise subscription |
| 9 Certification | Publish conformance and governance, independent lab | 16–32; stable spec and multiple vendors; conflict of interest | Two independent implementations, transparent tests, appeals and review; fee after program exists |
| 10 Commercial launch | Support, sales, legal, operations and onboarding | 12–24; prior gates, paying reference customer; support overload | Operations rehearsal, incident exercise, terms, pricing validation and authorized release; recurring contracts |

No phase becomes production-ready by passing a single test suite. Schedule safety review, legal procurement, data privacy, independent assurance and interoperability separately.

## 23. Pilot proposal

All four pilots are potential separately contracted engagements, not available certified products. Joint terms: 8–12 weeks, synthetic or authorized non-billing data, named sponsor and safety authority, a written security assessment, cost and change-control limits, independently provisioned lab certificates, incident response and rollback, human approval for any operational command, no firmware or relay actuation during the initial read-only scope, and data export/deletion upon exit. Baseline measures before integration; the customer approves acceptance thresholds. Sample commercial structure: paid milestone-based fixed fee covering staff and direct infrastructure, optional credit toward a first subscription; quote only after discovery.

| Pilot | Scope and integration | Deliverables and measurable success criteria | Conversion path |
|---|---|---|---|
| Utility | One lab gateway, representative DLMS meter types, read-only data path to existing HES/MDM | Mapping report; compare reading values, units and interval against HES sample; record onboarding/rotation effort, missing and duplicate events, and audit gaps; customer-approved tolerances | Paid field-extension proposal after OT security and safety approval |
| Meter manufacturer | One meter model or simulator and secure-element lab; preserve DLMS implementation | SDK feasibility, identity enrollment sequence, independent client/server vectors, measured CPU/RAM and negative auth tests | OEM integration license and support after target-hardware review |
| Gateway vendor | One gateway model running an adapter and test device; use customer's approved deployment process | Package, integration/runbook, fault/restart tests, measured resource use and trust-boundary report | Per-gateway subscription or OEM agreement, subject to interoperability validation |
| EV charger company | Simulator or lab charger with existing OCPP and CSMS, no electrical control | Read-only event/telemetry mapping and compatibility report; compare messages and response behavior, test identity and disconnect | Separate field evaluation and commercial terms only after OCPP/safety verification |

Define signed-off numerical acceptance baselines jointly rather than assert invented improvements. Mandatory gates: zero unexplained data mismatches in agreed test corpus, documented results for deliberately expired/wrong credentials and replay, no unauthorized actuation, known limitations and security findings documented, and customer can restore original configuration. No live rollout until unresolved risk is accepted by the customer and applicable safety authority.

## 24. Key risks

- **Product/market:** unclear willingness to pay or existing gateway/security features may remove differentiation; test with paid pilots, alternatives and total cost of ownership.
- **Protocol and deployment:** new profile, parser, TLS misconfiguration, compromised authority and hard-to-patch edge fleet create risk; adopt existing standards, threat model, independent review and minimize new primitives.
- **Safety and correctness:** a genuine signature does not prove measurement accuracy or safe physical actuation; meter calibration, secure time, attestation binding and local independent interlocks remain necessary.
- **Operational:** offline revocation, persistent replay, failure recovery, key handling, tenancy, availability and data retention need engineering and fault tests; do not claim guarantees before implemented.
- **Commercial and legal:** long sales, price pressure, vendor lock-in, patent/trademark, licensing and regulatory issues require counsel and discovery; contract limits and audit rights need agreement.
- **Trust and certification:** self-certification does not equal independent security or regulatory compliance; establish governance, independent tests, transparency and conflict management.

## 25. Open decisions

Select the first meter models, geographic market and buyer; who owns control plane and enrollment roots; exact data model mapping and accepted error rates; hardware identity support and fallback; external standards/profile dependencies; TLS/DTLS and serialization choices; offline time/revocation tolerance; what is offered open source versus commercial under the *existing* license; deployment residency and key custody; reliability/availability targets; security review and budget; pilot pricing, cost-to-serve and success thresholds; applicable regulatory and certification paths. Resolve with named owners and dated decisions, not assumption.

## 26. First 90-day execution plan

| Days | Outcomes | Concrete work and evidence | Gate |
|---|---|---|---|
| 1–15 | Define a focused utility-gateway problem and baseline | Assign product/security/engineering leads; review existing repo and license; inventory current code versus claims; map legacy meter/HES flow; draft threat model; schedule 15–25 buyer and partner interviews | Sponsor approves target user, forbidden actuation and bounded research budget |
| 16–30 | Establish demand and architecture options | Interview utility, OEM, gateway and HES buyers; quantify their own onboarding/audit burden; evaluate DLMS/TLS, existing gateway vendor and ACE/OSCORE alternatives; assemble prior-art and legal questions; draft architecture and pilot scope | At least two qualified sponsors confirm a concrete problem and agree to discuss a paid lab pilot; otherwise revise or stop |
| 31–60 | Produce reviewable technical slice | Freeze read-only protocol profile and data mapping; implement/verify only agreed scope, conformance vectors, lab PKI, duplicate and failure tests, initial operations runbook; seek independent security review; price direct labor and cloud cost | Independent implementer can run tests; no unresolved critical issue; sponsor accepts test plan and data boundaries |
| 61–90 | Demonstrate measurable pilot readiness | Run controlled synthetic/end-to-end meter simulator demo and customer lab discovery; compare baseline data accuracy and operator effort; draft contracts, security checklist, owner/runbook, support and incident exercise | Signed paid pilot with agreed success/exit criteria and budget, or explicitly stop/re-scope; no production claim |

Track weekly: customer interviews, qualified paid-pilot intent, reproducibility, failed security tests, unresolved high risks, engineering cost, demonstration success, review coverage and named decisions. Record counterevidence and stop investing if customers do not value the proposed differentiation.

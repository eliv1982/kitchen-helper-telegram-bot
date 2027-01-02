# Garden G1.1 — RG-1 Reference Model R3.4 ↔ Requirements ↔ Findings

**Status:** `RG-1 REFERENCE MODEL R3.4 — READY FOR INDEPENDENT VALIDATION`.
`RG-1 OPEN. RG-2 NOT AUTHORIZED.` Coverage here is **reference-model/checker/
vector evidence**, not audit closure and not RG-3.

- Baseline `main` @ `44d0838b15e278f6ca1347bac775ba89eceec0ca`; prospective
  migration `0016` not created; normative documents not modified.
- Owner/Teya decisions **Q1–Q17** applied; registry:
  [`Q1_Q17_DECISIONS_REGISTRY.md`](Q1_Q17_DECISIONS_REGISTRY.md).
- Historical R1–R5 statuses for RG1-01–RG1-35 are preserved as recorded and are
  not re-adjudicated. RG1-36–RG1-44 are the current-stage findings.

## 1. Coverage legend

**M** executable model/scenario · **O** independent mandatory oracle · **C**
catalogue/validation/server static check · **B** bounded exploration /
full-event/rule-uniqueness check · **P** isolated PostgreSQL 16 vectors ·
**D** documentation/traceability · **N/A** outside this artifact (UX/browser/
migration/two-connection races/RG-5/deferred doc sync).

## 2. Model ↔ normative requirements

| Requirement | R2 model/checker element | Evidence |
|---|---|---|
| `SC-DISP-01`…`SC-DISP-05`, `SC-API-02`, `SC-API-06`, `SC-API-07`, `SC-ERR-01`/`02`, `SC-BODY-03`, `SC-DEL-01` | Single dispatcher `step` → E1–E5; closed outcome classes; single draft-effect gate; rule-candidate guards | 23 scenarios; 24 oracle cases; C; B |
| `SC-DISP-06` Session S01–S12; `SC-AUTH-01`/`02` | Session states; quarantine/restore/clear; separate generation/bootstrap epochs; S08 revalidation without clear; S09 clear-all; S10 invalid confirmation; S11 restore/T19 annul; S12 | Oracle logout/S08 cases; scenarios `r2_logout_*`; exhaustive properties (12,828 active + 649 revalidating states); B |
| `SC-DISP-07` Draft D01–D19; RG1-37/Q11/Q12 | Draft content revision; result effects only through `pending_draft` → single `_apply_draft_effect_once` keyed by draft_id + `op_id` + binding + content revision | `r2_draft_late_*`, `r2_draft_single_gate_*`; oracle `O_DRAFT_FOREIGN_PRESERVED`; negative control 5 |
| `SC-DISP-08` Creation T01–T30; recovery `SC-REC-01`/`02` | Creation states; distinct `request_id`/`op_id`; T10/T11/T17/T18/T19/T20/T25/T26/T27; T02 recovery; single draft gate; lookup replacement/redelivery | `r2_create*`, `r2_lookup_replaced_request_and_redelivery`, `r2_f5_recovery...`; oracle cases; negative control 6 |
| `SC-DISP-09` Batch Mutation M01–M15; `SC-TX-01`…`03` | One active batch context/reconciliation; explicit `POST_PATCH`/`POST_REVIEW`/`POST_DELETE`; conflict auto GET; M04/M05/M12/M13; deferred per-batch contexts; catalog counter refresh | `r2_http_classes_...` (DELETE effect), `r2_finish_...q5`, `r2_skip_...q6`, `r2_nonrev_discard_...q6_q7`, `r2_reconcile_*`; oracle delete/finish/skip; negative controls 2/7 |
| `SC-DISP-10` Revision R01–R24; `SC-REV-01`…`03` (Q8–Q10) | Fixed pass snapshot/versions/`pass_year`; separate pass progress (`pass_checked_items`, `pass_skipped`, `pass_pos`, `pass_revisit_mode`) vs `catalog_counter`; R23 repeated/backward year; R24 external; R25 same-pass return-to-skipped with fresh version reconcile; R01 error explicit transition | `r2_revision_start_bfcache_and_year...`, `r2_catalog_vs_pass_counters...`, `r2_return_to_skipped...q10`, `r2_r24_...`; oracle Q8–Q10; negative control 1/2 |
| `SC-DISP-11`, `SC-API-02/06/07`, `SC-ERR-01/02`, `SC-DEL-01` (Q1/Q2/Q15/Q16) | `ERROR_CATALOG`, `REFUSALS` (invalid_query all routes), `classify_http`, `VALIDATION_ORDER`, `first_validation_error`; DELETE catalogue exact oracle | `check_http_catalog`; scenarios Q1/Q16; negative control 4 |
| `SC-LOGOUT-01`…`03` (AD-02, Q3/Q4/Q13/Q17) | Logout start quarantine; one-shot `LOGOUT` request; S09/S10/S11/S12; server FOR UPDATE / 0 retry / Set-Cookie ban; independent same-user sessions S1/S2 distinct bindings; capture before/after admission | Oracle logout/S09/S10/S11/S12; scenarios `r2_logout_*`; server checks; properties |
| `SC-IDEM-01`…`03`, `SC-CANON-01`, table D | `resolve_uncertain_commit`, `lookup_status`; terminal key_reused/deleted; replay/lookup identity | C; oracle terminal/redelivery; P V44–V49 |
| `SC-DB-01`…`05`, `SC-MIG-01`…`03` (Q14) | Hardened vector runner/catalog | **P:** 52/52 defined normative IDs PASS; N01–N03 supplementary PASS; 16 undefined historical IDs excluded; migration/ACL/backup NOT RUN |
| `SC-TXT-*`, `SC-REM-*`, `SC-EXP-*`, `SC-CARD-01`, `SC-VER-01` | PostgreSQL CHECK portions via P; domain text/UX/expiry-derivation behavior not reimplemented in automaton model | P; remainder **N/A** (spec/API/UI stages) |
| `SC-SCOPE-01`…`03` | Artifact isolation; no production imports/CI/existing-file edits | Git state; no app/runtime scan |
| `AC-D01`…`AC-D21`, `UXR-*` | Covered only by mappings above/scenarios; UX strings, browser, migration, races not executed | No gate closure claimed |

## 3. Findings matrix RG1-01–RG1-44 (R3 artifact coverage)

R5 historical statuses are preserved. New stage rows 36–44 are current findings.
"Artifact coverage" is not an independent audit verdict.

| ID | Historical / stage status | Theme | R3 evidence | Coverage | Residual notes |
|---|---|---|---|---|---|
| RG1-01 | R5 CLOSED | Calendar CHECK | P V01–V14, V51 PASS; full-row rollback V51 | P | Not RG-3 |
| RG1-02 | R5 CLOSED | `session_binding` vectors/logout binding | C binding vectors; oracle/scenarios Q3/Q17; server logout cases | M,O,C,B | Browser not run |
| RG1-03 | R5 CLOSED | Single recovery key/guards/F5/T02 | Scenarios `r2_f5_recovery...`, `r2_preserved...`; oracle `O_F5_RECOVERY` | M,O,B | Abstract recovery slot |
| RG1-04 | R5 PARTIAL | 500/transport/not_found/table D | Oracle create/uncertain; table D C; scenarios | M,O,C,B | No real network fault |
| RG1-05 | R5 CLOSED | Consistent replay/lookup | Table D C; P V44–V47; oracle redelivery | C,P,O | Two-connection race NOT RUN |
| RG1-06 | R5 CLOSED | Conditional version/max/stale | Oracle exhausted/delete max; scenario; V35; server C | M,O,C,P | Two-connection race NOT RUN |
| RG1-07 | R5 REOPENED | Catalogue/priority/Cc/query-before-JSON | C catalogue/order Q1/Q2/Q15/Q16; Q1 bootstrap S06; negative control 4 | C,M,O | Cc/field_errors/raw JSON parser not implemented |
| RG1-08 | R5 PARTIAL | PG types/CHECK/classes | P V15–V43, V49, N01; V36/V38 strict class+SQLSTATE | P | SQLite excluded AD-04 |
| RG1-09 | R5 PARTIAL | Auth/logout/locking/BFCache | Session/outage oracle; server lock/retry; exhaustive properties; ready-card preservation | M,O,C,B | Real PG/browser NOT RUN |
| RG1-10 | R5 PARTIAL | Revision queue/snapshot/year/lifecycle | Q8–Q10 scenarios/oracle; R24; separate counters; review counter refresh | M,O,B | Deep BFS states witnessed by oracle/scenarios |
| RG1-11 | R5 CLOSED | Downgrade/RG-5 | Not executed | **N/A** | Explicitly NOT RUN |
| RG1-12 | R5 CLOSED | «Закончились» UI/focus | Not modeled | **N/A** | Future UX/DOM/browser |
| RG1-13 | R5 PARTIAL | History/traceability/registry | This matrix, Q registry, report; no existing docs edited | D | Sync deferred RG1-43 |
| RG1-14 | R5 REOPENED | Valid 503 single class | C exact single class; oracle Q15; scenario fresh/retry | C,M,O | Wording sync later |
| RG1-15 | R5 CLOSED | Live session recheck FOR SHARE | Server C FOR SHARE vs FOR UPDATE; model quarantine; properties | C,M,O,B | DB lock race NOT RUN |
| RG1-16 | R5 CLOSED | fingerprint+ledger_id, point-in-time lookup | Table D C; oracle terminal/redelivery | C,O | No PG race |
| RG1-17 | R5 CLOSED | BFCache pendingIntent | Quarantine/restore; scenarios; oracle ready-card preservation | M,O,B | No browser |
| RG1-18 | R5 CLOSED | READ COMMITTED/new LEFT JOIN | Server C; table D | C | Two-connection PG NOT RUN |
| RG1-19 | R5 PARTIAL | PG type vectors/NUL split | P V24–V38, V49, P01; V36/V38 strict | P | SQLite excluded |
| RG1-20 | R5 CLOSED | `unreviewed_since`/counter/year | Q9/Q10; oracle; R04/R23; counters separated | M,O,B | — |
| RG1-21 | R5 CLOSED | Focus after «Закончились» | Not modeled | **N/A** | Future UX |
| RG1-22 | R5 CLOSED | echo-GST S01/S06 | E2/dispatcher; scenarios; oracle bootstrap | M,O,C,B | Abstract headers |
| RG1-23 | R5 REOPENED | Retry after fresh not_found | T10–T21/T25–T27; invariant; oracle retry gate; scenario redelivery | M,O,B | — |
| RG1-24 | R5 PARTIAL | Isolated quarantine/S06/clear rules | Quarantine/restore helpers; exhaustive properties; oracle S08/S10/S11; deferred preserved/cleared | M,O,B | Abstract |
| RG1-25 | R5 PARTIAL | Revision conflict/reconciliation/interruption | Q5–Q7 deferred contexts; ready preservation; oracle/scenarios | M,O,B | — |
| RG1-26 | R5 PARTIAL | Exact PG SQL/types/classes | Hardened catalog P 52/52 defined PASS; complete recipes; V44 fingerprint; full-row rollback | P | V50/P02–P16 excluded per Q14 |
| RG1-27 | R5 PARTIAL | E1–E5/closed classes/no blanket 5xx | Dispatcher; C; full raw event checks 1,560,982; rule uniqueness | M,C,O,B | Bounded, not proof |
| RG1-28 | R5 CLOSED | DELETE body/order/204 | C validation order; oracle DELETE send/no credit | C,M,O | Raw HTTP parser not modeled |
| RG1-29 | R5 CLOSED | Combined PATCH/stale/continuity | Scenario edit conflict; matrix | M,D | Docs sync deferred |
| RG1-30 | R5 PARTIAL | Audit history/severity/matrix | Preserved statuses; matrices | D | Not re-adjudicated |
| RG1-31 | R5 PARTIAL | Dispatcher completeness/separate automata | Rule-candidate uniqueness; 14,162 states depth6; 0 violations; witness 38/38 state values | M,O,B | Bounded, not proof |
| RG1-32 | R5 CLOSED | Unconfirmed bootstrap hidden; S08 no clear | Oracle/scenarios; properties | M,O,B | — |
| RG1-33 | R5 NEW BLOCKER | Garden logout binding/Set-Cookie/cookie swap | Q3/Q4/Q13/Q17; oracle S09–S12; server independent sessions; properties | M,O,C,B | Real browser NOT RUN |
| RG1-34 | R5 NEW MAJOR | Mandatory revision-queue | Route C; R01–R03/R23/R25; oracle/scenarios | M,O,C,B | Sync later |
| RG1-35 | R5 NEW MAJOR | SQLite UUID N/A | N/A under AD-04; supplementary N01 invalid uuid → 22P02 | P,D | Historical preserved |
| **RG1-36** | NEW | Single HTTP classification/terminal 409/503/invalid_query/order; R3 captured-route E1/E3 | Q1/Q2/Q15/Q16; C exact catalogue + bootstrap precheck; captured request route only; scenario `r3_e1_e3_*`; oracle `O_R3_E1_E3*`; neg control 4 | C,M,O,B | Bootstrap order fixed flags→query→cookie_auth (compatible with Foundation) |
| **RG1-37** | NEW | Draft ownership/late A vs new B/single effect | Q11/Q12 single gate keyed by draft_id+op_id+binding+content rev; single executable-rule registry; scenarios; oracle; neg control 5 | M,O,B | — |
| **RG1-38** | NEW | Unified reconciliation context; finish/skip/interruption; ready card; R3 wrong-batch/deferred-current/repeated-skip | Q5–Q7; per-batch deferred; wrong-batch command rejected; deferred current resumed inside active pass; repeated skip → summary; scenarios `r3_reconcile_*`, `r3_deferred_*`, `r3_repeated_skip_*`; oracle R3; properties | M,O,B | Fresh reconcile required per deferred/revisited batch |
| **RG1-39** | NEW | Start interruption/year/counters/R24/R25; R3 replacement/refresh/repeated skip | Q8–Q10; mandatory counter/list refresh replaces prior request id; year forward/back replaces counter + unreviewed list; scenarios `r3_counter_*`, `r3_external_and_year_*`, `r3_repeated_skip_*`, `r3_deferred_*`; oracle R3 | M,O,B | — |
| **RG1-40** | NEW | Logout start quarantine/clear/cookie distinctions/FOR SHARE vs FOR UPDATE/no retry/Set-Cookie; R3 deep 10-step S11 | Q3/Q4/Q13/Q17; oracle; scenarios; server checks; exhaustive properties; explicit 10-step S11 scenario/oracle (`r3_deep_ten_step_s11_audit_trace`, `O_S11_DEEP_TRACE`) | M,O,C,B | Server-level Set-Cookie; no real browser/PG race |
| **RG1-41** | NEW | Reproducible PG vectors/reconcile missing IDs/hardened oracles; R3 V36/V38 ENGINE ban, users rollback | Q14; 52 defined PASS, 3 supplementary PASS, 16 excluded; V36/V38 psycopg class+SQLSTATE + observed SQLAlchemy class (no ENGINE-*); V44 fingerprint; full-row rollback incl. `users`; complete recipes | P,C,D | V50/P02–P16 excluded |
| **RG1-42** | NEW | ORM-guard immutability | Not performed per instruction | **N/A** | Future doc sync |
| **RG1-43** | NEW | Semantic references/scenarios sync | Not performed | **N/A** | Future doc sync |
| **RG1-44** | NEW | DEP-01–DEP-05 stage classification | Not performed | **N/A** | Future doc sync |

## 3.1. R3 targeted corrections evidence

| R3 requirement | Implementation / evidence |
|---|---|
| Single executable rule set used by dispatcher & checker; competing branch & normative mismatch detection | `LOCAL_RULES` (guard+action) in model; `_dispatch_local` and `transition_violations` use same `applicable_local_rules`; `garden_rg1_rules.py` thin re-export; negative controls 1 and 1b on real model |
| Counter replacement / wrong-batch reconcile / deferred current resume / repeated skip / external-year refresh / version range / R16 DELETE / captured-route E1-E3 / 10-step S11 | New scenarios `r3_*` (9), oracle cases `O_R3_*` + `O_S11_DEEP_TRACE` (9), plus explicit invariants; all PASS |
| Bootstrap order flags→query→cookie_auth | `bootstrap_precheck`, S06 vs S05 executable scenario/oracle, HTTP checks; no Foundation GF-02/GF-03 conflict |
| V36/V38 ENGINE-RuntimeError not accepted; V51/P17 users rollback | Vector runner strict observed class; full snapshot includes `users`; 55/55 PASS in isolated PG 16.15 |

## 3.2. R3.1 targeted corrections evidence

| R3 audit defect | Fix / evidence |
|---|---|
| R24/R25 deferred operation identity/type/payload; PATCH not converted to REVIEW; actual version; explicit retry | `DeferredContext`/`ReconContext`/`Capture` carry `op_id` and `payload`; R24/R25/direct resume preserve PATCH identity/type/payload; explicit repeat uses actual version and preserved identity; scenarios `r31_r24_*`, `r31_r25_*`, `r31_direct_*`; oracle `O_R31_R24_*`, `O_R31_R25_*`, `O_R31_DIRECT_*` |
| YEAR_CHANGED during revalidation/logout quarantine | `counter_refresh_pending` + `list_refresh_pending`; no requests in quarantine; same-binding S03/S11 issue fresh revision-queue + current-filter list (new ids/year); old responses ignored; active pass year untouched; new binding clears obligations; scenario `r31_year_change_during_quarantine_*`; oracle `O_R31_YEAR_QUARANTINE_OBLIGATIONS` |
| Card version admissibility before CONFIRMED_SUCCESS | `classify_http` validates card version 1..2147483647 before success; 0/2147483648 → `UNREADABLE_OR_INFRASTRUCTURE`, no ready/write; 2147483647 valid; scenario `r31_invalid_card_*`; oracle `O_R31_INVALID_CARD_CLASSIFICATION`; HTTP catalogue checks |

## 3.3. R3.2 root-cause remediation evidence

| R3.2 requirement | Implementation / evidence |
|---|---|
| Immutable `OperationContext` fields `binding,batch_id,op_id,op,payload,draft_id,draft_rev`, formed at initial send, preserved across `DeferredContext`/`ReconContext`/`Capture` | Frozen dataclass; propagation through batch state, deferred/recon, BATCH and RECONCILE captures; state invariants `_operation_issues`/`invariant_violations`; transition continuity invariants in `transition_violations`; scenario `r32_operation_context_first_and_subsequent_pass_items`; oracle `O_R32_NEXT_PASS_CONTEXT_LIFECYCLE` |
| Repeat updates only `request_id` and current `expected_version`; original operation ownership unchanged; old operation never binds to new draft | `_local_retry_batch` reuses exact `ctx.operation`; retry continuity invariant; explicit new op only for new operation/R16 DELETE or pure-check deferred resume; scenario `r32_old_operation_not_bound_to_new_draft_same_batch`; oracle `O_R32_NEW_DRAFT_NEVER_REBOUND` |
| Audit all creation/restoration points incl. `_next_pass_state`, R24, R25, direct resume | Propagation verified in first/subsequent pass item scenarios; R24/R25/direct scenarios and oracle cases strengthened to assert `ctx.operation`, deferred/batch operation and capture equality |
| One strict integer-type + range 1..2147483647 check rejecting bool/float/string/null; invalid card never success/ready/retry | `valid_version` in `garden_rg1_http.py` used by classifier, submit/retry/reconcile handlers and invariant; scenario `r32_strict_version_types_expected_and_card`; oracle `O_R32_STRICT_VERSION_TYPES`; HTTP catalogue checks |
| Verify operation identity/draft ownership over whole lifecycle independent of branch | State invariants on all BFS states + 371 unique scenario/oracle witness states; transition continuity across every transition; negative controls `operation_rebound_on_retry` and `operation_context_capture_divergence` (10/10 detected) |
| Required regressions: deferred operation on first/subsequent pass items; new draft same batch after deferred PATCH; R24, R25, direct resume; boundary/invalid version types | Scenarios `r32_*` (3), `r31_*` (5); oracle `O_R32_*` (3), `O_R31_*` (5); all PASS at depth 5 |

## 3.4. R3.3 targeted corrections evidence

| R3.3 requirement | Implementation / evidence |
|---|---|
| R07 BATCH/RECONCILE capture draft_id/draft_content_rev directly from OperationContext; independent duplicates excluded | `_alloc_req` derives fields exclusively from `operation` and raises on explicit draft fields; all call sites cleaned; `capture_matches` compares capture draft fields; invariants check capture/operation equality; scenario `r33_r07_*`; oracle `O_R33_R07_CAPTURE_OWNERSHIP`; negative control `r07_capture_draft_divergence` |
| `valid_version` for all normative version fields incl. nested cards and queue items before E4; invalid LOOKUP found preserves intent/recovery; invalid REV_START creates no pass | `valid_queue_versions`; `classify_http` checks LOOKUP found nested card, revision_queue and list item Batch versions before success; handler defenses preserve intent/draft/recovery and never open pass/update counter/apply list; scenarios `r33_lookup_*`, `r33_revision_queue_*`; oracle `O_R33_RESPONSE_VERSION_VALIDATION`; HTTP catalogue; transition invariants; negative controls `invalid_lookup_found_completes_intent`, `invalid_rev_start_creates_pass` |
| Checker distinguishes strict repeat from separately confirmed R16 DELETE (new OperationContext + actual version), repeat invariants not weakened | `transition_violations` splits retry branch by `ev.op == DELETE` vs prior op; repeat requires exact reused context; R16 DELETE requires new op_id/DELETE/payload/binding/batch/no draft/actual valid version and capture equality; scenario `r33_retry_repeat_vs_r16_separate_delete`; oracle `O_R33_RETRY_REPEAT_VS_R16_DELETE`; checker normative checks `repeat_preserves_context`, `r16_delete_new_context_actual_version`; negative control `r16_delete_reused_context_or_stale_version` |

## 3.5. R3.4 SC-DEL-01 outgoing DELETE invariant evidence

| R3.4 requirement | Implementation / evidence |
|---|---|
| Body strictly 0 bytes; expected_version exclusively in query; previous PATCH payload not inherited | `valid_delete_wire(payload, expected)` in HTTP module; common `_alloc_req` enforces operation DELETE payload empty, capture payload empty, valid query expected, RECONCILE DELETE operation payload empty; handlers construct DELETE payload explicitly `""`; checker state/transition invariants verify every BATCH DELETE capture/operation/state and `POST_DELETE` |
| Non-empty payload command rejected without request and without losing reconciliation context | Guards + handler defenses on SUBMIT_BATCH DELETE (rev/non-rev), DELETE_EXHAUSTED, repeat DELETE, R16 DELETE; `REJECT` with unchanged state and recon intact; checker transition invariant requires REJECT/no request/state change; event alphabet includes `"{}"` payload commands |
| Counterexample R16 payload="{}", positive empty DELETE, negative control | Scenarios `r34_r16_delete_nonempty_payload_rejected_preserves_recon`, `r34_sc_del_01_all_delete_branches_and_common_mechanism`; oracle `O_R34_SC_DEL_01_DELETE`; negative control `delete_sc_del_01_payload_violation` (15/15 controls) |

## 4. Remaining questions / residual notes

No blocking unresolved question remains for reference-model R3.4. Residual notes:

1. Q1 does not literally state query-vs-cookie order on GET `/session`; model
   uses `flags → query → cookie_auth` (invalid query returns `invalid_query`;
   bootstrap treats invalid bootstrap as S06, never `signed_out`).
2. UI presentation of per-batch deferred contexts (catalog/card indicators and
   controls) is not part of this reference model; it belongs to later UX/doc
   synchronization with fresh-reconcile enforcement preserved.
3. Q14 makes V50/P02–P16 permanently excluded historical gaps for this catalog;
   N01–N03 stay supplementary.
4. RG1-42/RG1-43/RG1-44 and normative document synchronization are deferred.
5. Real two-connection PostgreSQL races, browser/BFCache runtime, migration and
   RG-5 rehearsal remain future gates.

## 5. Gate statement

**RG-1 REFERENCE MODEL R3.4 — READY FOR INDEPENDENT VALIDATION.**
**RG-1 OPEN. RG-2 NOT AUTHORIZED.**

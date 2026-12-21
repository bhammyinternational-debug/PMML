# PMML Project Plan

## 1. Scope and constraints

This document captures the requirements review for the Pakistan Markazi Muslim League (PMML) organizational management application, plus the open decisions that must be resolved before build.

Important encoding notes (from the pasted prompt): restore real characters — "／" becomes "/", "＠" becomes "@", and the stray "－" (hyphen) inside words (e.g. after "ultra") is deleted so the word is joined.

## 2. Technical limitations identified

- The available environment appears to be a Windows host with no pre-provisioned project scaffold; no existing codebase was found in the workspace.
- No external database, auth provider, or hosting platform is provisioned, so the stack (frontend, backend, database) must be chosen.
- Some Phase 2 features (voice/video calling, push notifications on a desktop-only stack) may require platform capability limits; the spec says to state limitations explicitly rather than present non-working features as complete.
- Future phases (PDF import, OCR, block code database, voter record lookup, CNIC-based search, advanced voter data processing) are explicitly out of scope.

## 3. Proposed database structure (relational, e.g. PostgreSQL/MySQL)

Core tables:

- users (id, auth credentials, role, status, created_at)
- roles / role_permissions
- members (unique member id: membership_number, profile data)
- member_categories (configurable: Office Holders, Workers, Responsible Persons, Salaried Employees (optional, activatable))
- geographic_units (hierarchy: Central Organization -> Province -> Division -> District -> Tehsil -> Union Council -> Ward -> Sector; parent_id self-reference; editable/deactivatable; historical records preserved)
- departments (created by Central Admin; each has heads/assistants per hierarchy level)
- assignments (member_id, department_id, role, start/end dates, status history)
- membership_status_history (member, previous status, new status, reason, timestamp, responsible admin)
- announcements (content, type: text/image/audio/video/document, scope, pinned, read receipts, delivery status)
- groups and group messages (text, voice, image, video, document; reactions, replies, forwards, mentions, pins, delete permissions)
- audit_logs (action, actor, timestamp, details)
- files (storage backend: local disk or object storage)

## 4. Role and permission model (backend-enforced)

Roles: Central Admin, Provincial Admin, Divisional Admin, District Leadership, Tehsil Leadership, UC Leadership, Ward Leadership, Department Head, Department Assistant, other authorized users.

Access rules:
- Central Admin: entire organization.
- Each admin sees/operates only within their assigned geographic and departmental scope (enforced in API/service layer, not just UI).
- Department Head: only their own department within authorized scope.
- Department Assistant: only explicitly granted functions.
- Freeze/unfreeze: only District Leadership and higher; lower-level users may submit a request.
- Main PMML leadership at each level can view/manage the main organization and all departments within its authorized jurisdiction.

## 5. Geographic and departmental access model

- Every member and assignment is linked to a geographic unit chain (province, division, district, tehsil, UC, ward, sector).
- Authorization checks: user scope ∩ member scope ∩ unit scope. All queries filter by scope; no hardcoded number of levels.

## 6. Open decisions requiring administrator configuration

- Stack: frontend framework, backend framework, database engine, hosting.
- Whether salaried employee category is enabled; its eligibility, job fields, salary visibility rules.
- Definition of "ذمہ داران" (Responsible Persons) — configurable description, eligibility, permissions.
- Member categories defaults (Office Holders, Workers are given as examples).
- Freeze/unfreeze request workflow: who can approve, approval chain.
- Group rules: mandatory vs optional groups, category/department/scope selection for groups.
- File storage backend choice.
- Language: primary Urdu with English fallback.

## 7. Build phases

Phase 1 (core): authentication, central admin panel, hierarchy, RBAC, member registration, profiles, categories, departments, assignments, freeze/unfreeze, dashboards, search.
Phase 2 (communication): announcements, notifications, internal group messaging, media attachments, group administration.
Out of scope (per spec): PDF import, OCR, block code database, voter record lookup, CNIC-based voter search, advanced voter data processing.

## 8. Next step

I need your decisions on the open items (stack, salaried category, etc.) before scaffolding the project.

> Historická plánovací RTM. Skutečný stav při ukončení, přijaté vady a chybějící SLICE-6 jsou v [REQUIREMENTS-STATUS.md](REQUIREMENTS-STATUS.md). Názvy komponent/testů níže jsou plánované, nikoli automaticky ověřené skutečné soubory.

# Matice trasovatelnosti požadavků (Requirements Traceability Matrix - RTM)

Tento dokument mapuje všechny uživatelské příběhy (`US-F1.1` až `US-F9.2`) a všech **36 operací** (HTTP metoda + cesta) napříč **27 různými URL cestami** ze zmrazeného kontraktu `specs/openAPI.yaml` na implementační vertikální řezy (`SLICE-1` až `SLICE-6`), backendové moduly, frontendové komponenty a testovací sady.

---

## 1. Matice mapování uživatelských příběhů

| ID příběhu | Název / Popis | Vertikální řez | Backend modul | Frontend komponenta | Testovací sada (Pytest / Vitest) |
|---|---|---|---|---|---|
| **US-F1.1** | Přihlášení přes skautIS (simulace) | SLICE-1 | `auth.py` | `LoginView.tsx` | `test_auth.py` |
| **US-F1.2** | Odhlášení a ochrana stránek | SLICE-1 | `auth.py`, middleware | `ProtectedRoute.tsx` | `test_auth.py` |
| **US-F2.1** | Registrace na akci (4 kategorie) | SLICE-2 | `registrations.py` | `RegistrationForm.tsx` | `test_registrations.py` |
| **US-F2.2** | Jedna registrace na osobu a akci | SLICE-2 | `registrations.py` | `RegistrationForm.tsx` | `test_registrations.py` |
| **US-F2.3** | Časové okno registrace | SLICE-1, SLICE-2 | `events.py`, `registrations.py` | `EventDetail.tsx` | `test_events.py` |
| **US-F2.4** | Úprava vlastních údajů | SLICE-2 | `registrations.py` | `ProfileEdit.tsx` | `test_registrations.py` |
| **US-F2.5** | Kapacita akce | SLICE-1, SLICE-2 | `events.py`, `registrations.py` | `EventDetail.tsx` | `test_concurrency.py` |
| **US-F3.1** | Přidělení unikátního kódu (8 znaků) | SLICE-2 | `registrations.py` | `ProfileView.tsx` | `test_registrations.py` |
| **US-F3.2** | Zobrazení kódu | SLICE-2 | `registrations.py` | `ProfileView.tsx` | `test_registrations.py` |
| **US-F4.1** | Založení skupiny (kód 6 znaků) | SLICE-3 | `groups.py` | `GroupCreate.tsx` | `test_groups.py` |
| **US-F4.2** | Připojení do skupiny kódem | SLICE-3 | `groups.py` | `GroupJoin.tsx` | `test_groups.py` |
| **US-F4.3** | Správa členů skupiny (odebrání) | SLICE-3 | `groups.py` | `GroupDetail.tsx` | `test_groups.py` |
| **US-F4.4** | Nastavení skupin pořadatelem | SLICE-3 | `events.py`, `groups.py` | `EventSettings.tsx` | `test_groups.py` |
| **US-F5.1** | Nezletilý vyžaduje skupinu (awaiting_group) | SLICE-3 | `registrations.py`, `groups.py` | `RegistrationForm.tsx` | `test_minors.py` |
| **US-F5.2** | Vedoucí skupiny musí být plnoletý | SLICE-3 | `groups.py`, `registrations.py` | `GroupCreate.tsx` | `test_minors.py` |
| **US-F6.1** | Přístup k údajům podle kategorií (RBAC) | SLICE-4 | `rbac.py`, `registrations.py` | `ParticipantDetail.tsx` | `test_rbac.py` |
| **US-F6.2** | Přiřazení rolí pořadatelem | SLICE-4 | `registrations.py` | `TeamManagement.tsx` | `test_rbac.py` |
| **US-F7.1** | Vytvoření a úprava programu | SLICE-5 | `programs.py` | `ProgramEditor.tsx` | `test_programs.py` |
| **US-F7.2** | Veřejný přehled programů | SLICE-5 | `programs.py` | `PublicPrograms.tsx` | `test_programs.py` |
| **US-F7.3** | Přihlášení / odhlášení na program | SLICE-5 | `programs.py` | `ProgramDetail.tsx` | `test_programs.py` |
| **US-F7.4** | Žádné přečerpání kapacity při náporu | SLICE-5 | `programs.py` | `ProgramDetail.tsx` | `test_concurrency.py` |
| **US-F7.5** | Můj harmonogram | SLICE-5 | `programs.py` | `ScheduleView.tsx` | `test_programs.py` |
| **US-F7.6** | Přehled obsazenosti programů | SLICE-5 | `programs.py` | `OccupancyOverview.tsx` | `test_programs.py` |
| **US-F8.1** | Založení akce administrátorem | SLICE-1 | `events.py` | `AdminEventCreate.tsx` | `test_events.py` |
| **US-F8.2** | Přehled účastníků a skupin (filtry, q) | SLICE-4 | `registrations.py`, `groups.py` | `ParticipantsTable.tsx` | `test_admin.py` |
| **US-F8.3** | Detail účastníka | SLICE-4 | `registrations.py` | `ParticipantModal.tsx` | `test_admin.py` |
| **US-F8.4** | Export s výběrem sloupců (UTF-8 CSV) | SLICE-6 | `exports.py` | `ExportWizard.tsx` | `test_exports.py` |
| **US-F9.1** | Záznam operací v historii (Audit log) | SLICE-6 | `audit.py` | *background* | `test_audit.py` |
| **US-F9.2** | Prohlížení historie | SLICE-6 | `audit.py` | `AuditLogView.tsx` | `test_audit.py` |

---

## 2. Kompletní matice pokrytí 36 OpenAPI operací (27 cest)

| Operace (Metoda + Cesta) | Popis / Účel | Vertikální řez |
|---|---|---|
| `POST /auth/logout` | Odhlášení uživatele | SLICE-1 |
| `GET /auth/me` | Zjištění aktuálního uživatele a registrací | SLICE-1 |
| `GET /auth/skautis-mock/persons` | Seznam osob v simulačním SkautISu | SLICE-1 |
| `POST /auth/skautis-mock/login` | Přihlášení testovací osobou (simulace) | SLICE-1 |
| `GET /events` | Seznam akcí | SLICE-1 |
| `POST /events` | Založení akce administrátorem | SLICE-1 |
| `GET /events/{eventId}` | Detail akce | SLICE-1 |
| `PATCH /events/{eventId}` | Úprava akce | SLICE-1 |
| `POST /events/{eventId}/registrations` | Registrace na akci | SLICE-2 |
| `GET /events/{eventId}/registrations` | Přehled registrací pro organizátory/zdravotníky | SLICE-4 |
| `GET /events/{eventId}/registrations/me` | Vlastní registrace | SLICE-2 |
| `PATCH /events/{eventId}/registrations/me` | Úprava vlastních údajů | SLICE-2 |
| `GET /events/{eventId}/registrations/me/schedule` | Můj harmonogram | SLICE-5 |
| `GET /events/{eventId}/registrations/{registrationId}` | Detail registrace s RBAC kontrolou | SLICE-4 |
| `PUT /events/{eventId}/registrations/{registrationId}/roles` | Změna rolí účastníka | SLICE-4 |
| `POST /events/{eventId}/groups` | Založení skupiny vedoucím | SLICE-3 |
| `GET /events/{eventId}/groups` | Seznam skupin | SLICE-3 / SLICE-4 |
| `POST /events/{eventId}/groups/join` | Připojení do skupiny kódem | SLICE-3 |
| `GET /events/{eventId}/groups/{groupId}` | Detail skupiny a členové | SLICE-3 |
| `DELETE /events/{eventId}/groups/{groupId}/members/{registrationId}` | Odebrání člena ze skupiny | SLICE-3 |
| `GET /events/{eventId}/programs` | Seznam programů akce | SLICE-5 |
| `POST /events/{eventId}/programs` | Vytvoření programu | SLICE-5 |
| `GET /events/{eventId}/programs/occupancy` | Obsazenost programů | SLICE-5 |
| `GET /events/{eventId}/programs/{programId}` | Detail programu | SLICE-5 |
| `PATCH /events/{eventId}/programs/{programId}` | Úprava programu | SLICE-5 |
| `DELETE /events/{eventId}/programs/{programId}` | Smazání programu | SLICE-5 |
| `POST /events/{eventId}/programs/{programId}/signups` | Přihlášení na program | SLICE-5 |
| `GET /events/{eventId}/programs/{programId}/signups` | Seznam přihlášených na program | SLICE-5 |
| `DELETE /events/{eventId}/programs/{programId}/signups/me` | Odhlášení z programu | SLICE-5 |
| `GET /events/{eventId}/exports/columns` | Seznam sloupců pro export | SLICE-6 |
| `POST /events/{eventId}/exports` | Provedení exportu do CSV | SLICE-6 |
| `GET /events/{eventId}/audit-log` | Prohlížení historie operací | SLICE-6 |
| `GET /health` | Health check endpoint | SLICE-1 |
| `POST /test/reset` | Testovací podpora - reset dat | SLICE-1 |
| `POST /test/login-as` | Testovací podpora - přihlášení jako role | SLICE-1 |
| `POST /test/bulk-users` | Testovací podpora - hromadné vytvoření osob | SLICE-1 |

Tímto je zajištěno 100 % pokrytí všech 36 operací napříč 27 URL cestami ze zmrazeného OpenAPI kontraktu bez jakýchkoliv vymýšlených nebo duplicitních endpointů.

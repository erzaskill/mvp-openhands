# Matice trasovatelnosti požadavků (Requirements Traceability Matrix - RTM)

Tento dokument mapuje všechny uživatelské příběhy (`US-F1.1` až `US-F9.2`) a API endpointy na implementační vertikální řezy (`SLICE-1` až `SLICE-6`), backendové moduly, frontendové komponenty a testovací sady.

| ID příběhu / API | Název / Popis | Vertikální řez | Backend modul | Frontend komponenta | Testovací sada (Pytest / Vitest) |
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

## Přehled pokrytí OpenAPI Endpointů

Všech 24 endpointů definovaných v `specs/openAPI.yaml` je mapováno a pokryto v příslušných vertikálních řezech SLICE-1 až SLICE-6 a testovacími endpointy při `APP_ENV=test`.

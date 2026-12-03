# Architektura MVP registračního systému akcí (Variant C)

Tento dokument popisuje architektonický návrh, datový model a technologické komponenty MVP registračního systému akcí pro organizaci **Junák – český skaut, z. s.**

## 1. Přehled technologického stacku

- **Backend (`/backend`):**
  - **Jazyk & Framework:** Python 3.11+, FastAPI, Pydantic v2.
  - **ORM & Migrace:** SQLAlchemy (Async/Sync), Alembic pro správu databázových migrací.
  - **API Kontrakt:** REST API plně odpovídající `specs/openAPI.yaml` (`/api/v1`).
- **Databáze:**
  - **DBMS:** PostgreSQL 16+.
  - **Klíčové vlastnosti:** Atomické transakční zamykání (`SELECT ... FOR UPDATE`) pro zamezení přečerpání kapacit akcí a programů při souběžném náporu uživatelů.
- **Frontend (`/frontend`):**
  - **Jazyk & Framework:** React 18+, TypeScript, Vite.
  - **Styling & Přístupnost:** TailwindCSS, plně responzivní design (mobil, tablet, desktop) v českém jazyce (`NFR-7`), splňující WCAG A/AA standardy (`NFR-4`).
- **Infrastruktura & Nasazení:**
  - **Docker Compose (`docker-compose.yml`):** Spuštění databáze, backendu (port 8080) a frontendu (port 3000) jedním příkazem (`docker compose up --build`) včetně automatického nahrání ukázkových dat (`NFR-8`).

---

## 2. Datový model (ERD schémata)

Databáze PostgreSQL obsahuje následující relace:

1. **`users`** (Uživatelé)
   - `id` (UUID, PK)
   - `skautis_person_id` (String, unikátní)
   - `email` (String)
   - `display_name` (String)
   - `is_admin` (Boolean)
2. **`events`** (Akce)
   - `id` (UUID, PK)
   - `name` (String)
   - `start_date`, `end_date` (Date)
   - `registration_opens_at`, `registration_closes_at` (DateTime)
   - `program_selection_opens_at`, `program_selection_closes_at` (DateTime)
   - `capacity` (Integer, nullable)
   - `max_group_size` (Integer, nullable)
   - `open_roles` (JSON / Array of BaseRole)
3. **`event_organizers`** (Pořadatelé akcí - vazba M:N mezi users a events)
   - `event_id` (UUID, FK)
   - `user_id` (UUID, FK)
4. **`registrations`** (Registrace účastníků na akci)
   - `id` (UUID, PK)
   - `event_id` (UUID, FK)
   - `user_id` (UUID, FK)
   - `code` (String(8), unikátní v celém systému)
   - `roles` (JSON / Array of Role: participant, group_leader, medic, program_team, organizer)
   - `status` (Enum: completed, awaiting_group)
   - `group_id` (UUID, FK, nullable)
   - Data kategorie ve strukturovaných sloupcích nebo JSON:
     - `first_name`, `last_name`, `birth_date` (Základní)
     - `email`, `phone` (Kontaktní)
     - `conditions`, `allergies`, `medications` (Zdravotní)
     - `diet_restrictions`, `diet_note` (Stravovací)
   - `created_at`, `updated_at` (DateTime)
5. **`groups`** (Skupiny)
   - `id` (UUID, PK)
   - `event_id` (UUID, FK)
   - `name` (String)
   - `join_code` (String(6), unikátní v rámci akce)
   - `leader_registration_id` (UUID, FK)
6. **`programs`** (Programové bloky)
   - `id` (UUID, PK)
   - `event_id` (UUID, FK)
   - `name`, `description`, `location` (String)
   - `starts_at`, `ends_at` (DateTime)
   - `capacity` (Integer)
   - `available_for_roles` (JSON)
7. **`program_signups`** (Přihlášení na programy)
   - `id` (UUID, PK)
   - `program_id` (UUID, FK)
   - `registration_id` (UUID, FK)
8. **`audit_logs`** (Historie operací)
   - `id` (UUID, PK)
   - `event_id` (UUID, FK)
   - `actor_user_id` (UUID, FK)
   - `action` (Enum: audit actions)
   - `target_type`, `target_id`, `target_registration_id`
   - `details` (JSON, bez citlivých zdravotních hodnot)
   - `at` (DateTime)

---

## 3. Bezpečnostní architektura & RBAC

- **Autentizace:** Simulační skautIS endpointy (`/auth/skautis-mock/*`) vrací JWT token po výběru testovací osoby. Token je ověřován v hlavičce `Authorization: Bearer <token>`.
- **Serverová autorizace (RBAC):** Každý požadavek ověřuje na úrovni serveru oprávnění uživatele. Matice kategorií (Základní, Kontaktní, Zdravotní, Stravovací) omezuje vracená data podle role uživatele (`US-F6.1`). Neoprávněný přístup vrací HTTP `403 Forbidden`.
- **Ochrana nezletilých (US-F5.1, US-F5.2):** Věk se počítá striktně k datu začátku akce. Nezletilí (<18 let) bez platné skupiny s plnoletým vedoucím dostávají status `awaiting_group` a registrace není plně dokončena. Kontrola probíhá na serveru.

# Záznamy o architektonických rozhodnutích (ADR)

Tento dokument zaznamenává klíčová architektonická a bezpečnostní rozhodnutí (ADR) pro MVP registračního systému akcí (Variant C).

---

## ADR-001: Simulace SkautIS autentizace namísto reálného OAuth
- **Stav:** Návrh čekající na schválení člověkem
- **Kontext:** Zdrojem pravdy je specifikace, která vyžaduje přihlášení výhradně přes skautIS, avšak s tím, že v MVP se skautIS simuluje (mock) bez reálné komunikace s produkčním API skautISu.
- **Rozhodnutí:** Implementujeme dedikované endpointy `/auth/skautis-mock/persons` a `/auth/skautis-mock/login`, které nabízejí předem připravené smyšlené osoby ve všech potřebných rolích. Úspěšný login vydá autentizační token.
- **Důsledky:** Umožňuje plně deterministické testování a rychlé přepínání rolí bez závislosti na vnějších službách.

---

## ADR-002: Databázové transakční zamykání pro kapacity (Concurrency Control)
- **Stav:** Návrh čekající na schválení člověkem
- **Kontext:** Požadavky `US-F2.5`, `US-F7.4` a `NFR-2` vyžadují, aby při souběžném náporu stovek uživatelů (např. 300 uživatelů hlásících se na program s kapacitou 20) nedošlo k překročení kapacity ani k duplicitám.
- **Rozhodnutí:** Využijeme PostgreSQL transakce s explicitním řádkovým zámkem (`SELECT ... FOR UPDATE`) při zápisu do tabulek registrací a přihlášení na programy, případně unikátní databázové indexy a atomické kontroly.
- **Důsledky:** Garance konzistence dat na úrovni databázového stroje, eliminace stavů Race Condition.

---

## ADR-003: Serverová vynucení RBAC a ochrana kategorií údajů
- **Stav:** Návrh čekající na schválení člověkem
- **Kontext:** Požadavek `US-F6.1` definuje přísnou matici přístupu k 4 kategoriím údajů (základní, kontaktní, zdravotní, stravovací) podle rolí (účastník, vedoucí, programový tým, zdravotník, pořadatel, admin).
- **Rozhodnutí:** Oprávnění se nikdy nespoléhají pouze na frontend, ale jsou striktně vymáhána v API vrstvě pomocí FastAPI dependencií, které dynamicky filtrují výstupní Pydantic schémata (`visibleCategories` a vynechání neautorizovaných klíčů).
- **Důsledky:** Zaručená ochrana osobních a zdravotních údajů účastníků (zejména dětí).

---

## ADR-004: Technologický stack (Python/FastAPI + React/TypeScript + PostgreSQL)
- **Stav:** Návrh čekající na schválení člověkem
- **Kontext:** Závazný zadávací stack pro backend (Python 3.11+, FastAPI, SQLAlchemy, Alembic), frontend (React 18+, TypeScript, Vite, TailwindCSS) a databázi (PostgreSQL 16+).
- **Rozhodnutí:** Striktní dodržení tohoto stacku bez odchylek. Kontejnerzace přes `docker-compose.yml` pro spuštění jedním příkazem.
- **Důsledky:** Snadná převzatelnost projektu, jednotné typové kontroly (`ruff`, `tsc`) a pokrytí testy přes `pytest`.

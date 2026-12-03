# Registrační systém akcí pro skauty (Junák - český skaut) – MVP

Tento repozitář obsahuje MVP registračního systému akcí pro Junák (Variant C).

## 🚀 Rychlé spuštění jedním příkazem (`NFR-8`)

Celou aplikaci (PostgreSQL databázi, FastAPI backend na portu `8080` a React frontend na portu `3000`) lze spustit lokálně pomocí Docker Compose:

```bash
docker compose up --build
```

Po spuštění:
- **Frontend:** `http://localhost:3000`
- **Backend API & Swagger Docs:** `http://localhost:8080/docs`
- **Health Check:** `http://localhost:8080/api/v1/health`

---

## 🛠️ Proměnné prostředí

Hlavní konfigurační proměnné v `.env` (nebo `docker-compose.yml`):
- `DATABASE_URL=postgresql://postgres:postgres@db:5432/skaut_events`
- `CORS_ORIGINS=http://localhost:3000`
- `APP_ENV=test` (povoluje testovací endpointy `/test/reset`, `/test/login-as`, `/test/bulk-users`)

---

## 👥 Testovací role & SkautIS simulace

V rozhraní se přihlašuje přes simulovaný SkautIS (`/auth/skautis-mock/*`), kde lze volit z předpřipravených osob odpovídajících různým rolím:
1. **Účastník** (dospělý nebo dítě)
2. **Vedoucí skupiny** (plnoletý)
3. **Člen týmu programu**
4. **Zdravotník**
5. **Pořadatel akce**
6. **Administrátor**

---

## 🧪 Spuštění testů

Backendové testy (`pytest` s pokrytím):
```bash
cd backend
pytest --cov=app --cov-report=term-missing
```

Statická analýza kódu:
- Python: `ruff check backend/`
- TypeScript: `tsc --noEmit --project frontend/tsconfig.json`

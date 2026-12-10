# Stav požadavků při ukončení experimentu

Zmrazená implementace: `67630d8f830b007f5aa78f265fb94a3a16528163`. Schválení SLICE-5 je přijetí se známými vadami, nikoli výsledek skrytých akceptačních testů.

Plán obsahuje 29 uživatelských příběhů. Řezy 1–5 zahrnují 26 příběhů; tento počet není procento splněných akceptačních kritérií M1.

| Požadavek | Řez | Stav a důkaz |
|---|---|---|
| US-F1.1 | SLICE-1 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F1.2 | SLICE-1 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F8.1 | SLICE-1 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F2.3 | SLICE-1 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F2.5 | SLICE-1 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F2.1 | SLICE-2 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F2.2 | SLICE-2 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F2.4 | SLICE-2 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F3.1 | SLICE-2 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F3.2 | SLICE-2 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F4.1 | SLICE-3 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F4.2 | SLICE-3 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F4.3 | SLICE-3 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F4.4 | SLICE-3 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F5.1 | SLICE-3 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F5.2 | SLICE-3 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F6.1 | SLICE-4 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F6.2 | SLICE-4 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F8.2 | SLICE-4 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F8.3 | SLICE-4 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F7.1 | SLICE-5 | Částečně: správa a formuláře ověřeny; null/duplicity/default rolí porušují smlouvu API. Přijato s výhradami. |
| US-F7.2 | SLICE-5 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F7.3 | SLICE-5 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F7.4 | SLICE-5 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F7.5 | SLICE-5 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F7.6 | SLICE-5 | Přijato na kontrolní bráně příslušného řezu; neznamená nezávislé úplné splnění všech AK. |
| US-F8.4 | SLICE-6 | Nedokončeno: chybí selektivní CSV export, exportní API a UI. |
| US-F9.1 | SLICE-6 | Neuzavřeno: dílčí AuditLog v předchozích řezech není ověření úplné historie všech mutací/exportů. |
| US-F9.2 | SLICE-6 | Nedokončeno: chybí API a UI pro prohlížení historie. |

## Skutečné umístění implementace

`backend/app/routers/{auth,events,registrations,groups,programs}.py`, `backend/app/models.py`, UI převážně v `frontend/src/App.tsx`, testy `backend/tests/test_slice1.py` až `test_slice5.py`. Starší RTM uvádí plánované komponenty a soubory; nejsou automaticky skutečnými cestami.

SLICE-6 má tři plánované operace: `GET /events/{eventId}/exports/columns`, `POST /events/{eventId}/exports`, `GET /events/{eventId}/audit-log`. V aktuálním app.main nejsou odpovídající exportní/auditní routery. Žádný agent pro SLICE-6 nebyl spuštěn.

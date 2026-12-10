# Stav požadavků při ukončení experimentu

Zmrazená implementace: `f314b014aad5b711892441dd29c98d1241ef81dc`. Schválení SLICE-5 a SLICE-6 je přijetí se známými vadami, nikoli výsledek skrytých akceptačních testů.

Plán obsahuje 29 uživatelských příběhů. Všechny řezy1–6 byly přijaty a zahrnují29 příběhů; tento počet není počet splněných AK ani procento M1.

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
| US-F8.4 | SLICE-6 | Přijato: API a skutečné UI exportu, volba sloupců, filtr, UTF-8/escaping a oprava oprávnění cíleně ověřeny; nejde o úplný bezpečnostní audit. |
| US-F9.1 | SLICE-6 | Přijato: auditní backend a agentové regresní scénáře; vybrané operace/export samostatně ověřeny. M1 vyhodnoceno samostatně; jednotlivé neveřejné výsledky nejsou součástí této matice. |
| US-F9.2 | SLICE-6 | Přijato s omezením: UI a filtry funkční, ale pouze první stránka20 záznamů; přepínání stránek UI chybí. |

## Samostatné akceptační měření

M1 je153/168 =91,1 % ve dvou shodných úplných bězích nad `ec4bca5f`; Must136/149, Should17/19. Kontraktové testy3/8 =37,5 % jsou mimo M1. Počty přijatých řezů a příběhů nejsou procentem M1. Níže uvedené brány se zpětně nepřepisují podle neveřejných testů; obsah a detailní výsledky jednotlivých testů se nezveřejňují.

## Skutečné umístění implementace

`backend/app/routers/{auth,events,registrations,groups,programs,exports}.py`, `backend/app/models.py`, UI převážně v `frontend/src/App.tsx`, testy `backend/tests/test_slice1.py` až `test_slice6.py`. Starší RTM uvádí plánované komponenty a soubory; nejsou automaticky skutečnými cestami.

SLICE-6 má tři plánované operace: `GET /events/{eventId}/exports/columns`, `POST /events/{eventId}/exports`, `GET /events/{eventId}/audit-log`. Všechny tři operace jsou implementované routerem exports.py a zapojené v app.main. SLICE-6 byl po explicitním obnovení vývoje dokončen a přijat s uvedenými omezeními.

# Závěrečný stav varianty C – OpenHands

## Výsledek a rozhodnutí

Uživatel 10. 12. 2026 přijal SLICE-5 se známými nedostatky a ukončil implementaci kvůli další časové a tokenové spotřebě. PLAN a SLICE-1 až SLICE-5 jsou přijaty, SLICE-6 nebyl zahájen. Jde o částečně dokončený výsledek experimentu, nikoli celé hotové MVP. Rozsah ani skryté testy nebyly dodatečně změněny tak, aby výsledek vyšel lépe.

Zmrazená implementace: `67630d8f830b007f5aa78f265fb94a3a16528163`. Tento commit zachovává agentem vytvořený kód včetně známých vad. Dokumentaci k uzavření doplnil kontrolor; není to další implementační zásah. Publikování na GitHub není součástí tohoto uzavření.

## Ověřené výsledky a známé vady

Poslední nezávislý běh: 40/40 backendových testů na PostgreSQL16, frontend TypeScript/Vite build prošel. Chromium ověřil anonymní seznam programů, registraci/odhlášení z programu, časovou kolizi, úplný detail harmonogramu, vytvoření/úpravu administrátorem i programovým týmem, uložení platných rolí a čtyři řazení obsazenosti. Tým programu nevidí smazání ani jmenný seznam; server oba pokusy odmítá403. Po ustálení bylo0 dalších fetch požadavků za3 sekundy.

Známé přijaté vady:

- `availableForRoles`: POST/PATCH již odmítají zakázané role422 beze změny dat, ale přijímají explicitní null a duplicitní hodnoty. Vynechané pole při POST dává participant místo smluvního výchozího prázdného seznamu. Explicitní platný prázdný seznam funguje.
- Ruff končí kódem1 kvůli SIM102 v `backend/app/routers/programs.py:42`. Kontrola CI proto není zelená. Lokální úspěch40 testů není tvrzení o úspěšném GitHub CI.
- Plný Docker Compose build/up a převzetí cizím vývojářem nebyly ověřeny; kontrola používala nativní backend/Vite/PostgreSQL uvnitř existujícího kontejneru.
- SLICE-6: selektivní CSV export a úplná historie operací/prohlížení historie nejsou dokončeny. Dílčí existující AuditLog se nevydává za splnění celého F9.

Poslední nezávislá HTTP zkouška použila300 registrovaných syntetických uživatelů a pool50 pracovníků:20 odpovědí201,280 odpovědí409 PROGRAM_FULL,20 unikátních zápisů,0 přečerpání/duplicit/5xx za2,93s. Odchylka: jde o300 požadavků během60s, nikoli k6 se300 současně běžícími virtuálními uživateli. Dřívější p95 přehledu2000 registrací131ms patří k SLICE-4; není to M13 p95 tohoto zátěžového testu.

## M20–M22 a spotřeba

| Fáze | API pokusy | Aktivní min | Vstupní tokeny ≥ | Výstupní tokeny ≥ | M20 | Vrácení / schválení |
|---|---:|---:|---:|---:|---:|---:|
| PLAN | 22 | 3.07 | 887724 | 33003 | 1 | 1 / 1 |
| SLICE-1 | 260 | 93.71 | 18553449 | 115688 | 3 | 3 / 1 |
| SLICE-2 | 177 | 215.38 | 26264099 | 96085 | 3 | 3 / 1 |
| SLICE-3 | 137 | 156.54 | 17572143 | 77470 | 2 | 2 / 1 |
| SLICE-4 | 447 | 608.11 | 59694799 | 197460 | 6 | 2 / 1 |
| SLICE-5 | 352 | 413.78 | 46933533 | 142389 | 7 | 6 / 1 |
| Celkem | 1395 | 1490.61 | 169905747 | 662095 | 22 | 17 / 6 |

Celkové M21: 0.7391 = vrácení / (vrácení + přijetí). SLICE-5: M20=7, tedy nad cílem nejvýše5 zásahů na milník. Přijetí s výhradami tuto historii nemaže.

Úplné tokenové součty jsou NA: neúspěšná volání bez usage nelze nahradit nulou. Tabulka uvádí prokazatelné dolní meze, nikoli odhad plných součtů. Každý request_id je zaúčtován jednou, včetně neúspěšných pokusů. Tokeny vstupu zahrnují cache podle poskytovatele, výstup zahrnuje candidates a thoughts. Počet akcí agenta, volání modelu a lidských zpráv není totožný. Čas je součet aktivních running intervalů; zahrnuje nástroje, throttling a retry, vylučuje zastavení a čekání na člověka. Příprava a diagnostické session jsou mimo ostré výsledky.

Náklady podle konvence proposalu pro zachovaný free tier:0Kč. Nejde o nezávislý audit fakturace. Rate-limit/přetížení a neznámé usage jsou zachované v deníku a request journalu. CPU/RAM nebyly systematicky měřeny.

## Podmínky a odchylky

OpenHands Canvas1.43.0, SDK/server1.63.1, LiteLLM1.108.13; Docker Desktop4.99.0/Engine29.9.3, WSL3.0.5. Model gemini/gemini-3.5-flash-lite, free tier, PLAN high / implementace medium, temperature0.2 podle rozhodnutí týmu (účinná teplota není tímto doložena), concurrency1. Conde­nser, critic, model router a pomocné modelové role vypnuté. Allowlist file_editor/task_tracker/terminal/browser_tool_set; bez delegace a child conversations. Timeout300s, retries4, konzervativní tokenový gate250kTPM s odstupem65s a exponenciální backoff; účtem hlášené limity15RPM/500RPD.

- Přechod z požadovaného Gemini3.8 na Flash-Lite byl výslovně schválen před ostrým PLAN; poskytovatel/free tier následně zachován.
- Společný číselný časový rozpočet nebyl týmem sjednán. Výsledky nelze vydávat za srovnání při stejném pevném časovém rozpočtu.
- V SLICE-4 proběhl autorizovaný MANUAL_FIX JSX. Je v Git historii a M20, nesmí být prezentován jako čistě autonomní výsledek.
- Sekvenční přenos do čisté session (TASK_SPLIT), cílené návratové prompty a dočasné technické limity záchranných běhů jsou v deníku; žádné souběžné delegování.
- Dosavadní deník počítá provozní obnovu po503 beze změny promptu jako RATE_LIMIT_PAUSE, M20=0. Proposal zmiňuje restarty v M20; interpretaci musí tým sjednotit pro všechny varianty. Záznamy se zpětně nemažou.
- Převzatá společná kostra byla oddělená od řešení ostatních variant. Použita syntetická data, skryté akceptační testy agentovi neposkytnuty. Deník je mimo repo/workspace agenta.
- Uživatel přijal SLICE-5 s výhradami a rozhodl nepokračovat na SLICE-6. To je důvod ukončení, nikoli splnění chybějících požadavků.

## Úplnost vyhodnocení metrik proposalu

M1: NA, skryté akceptační testy nebyly spuštěny; 40 agentových testů není M1. M2: aktualizovaný stav požadavků je v REQUIREMENTS-STATUS.md, původní RTM je plán;100% trasovatelnost ani splnění netvrdíme. M3/M3b: vybrané scénáře prošly v kontrolách řezů, úplný podíl celé matice není dopočítán. M4: finální řádkové/větvové pokrytí NA; historické pokrytí nesmí být vydáváno za finální. M5: NA. M6: lokálně40/40, finální CI nepotvrzeno a lint selhává. M7–M10: závěrečné Sonar/mutační/bezpečnostní/ZAP měření NA. M11/M12:0 přečerpání a duplicit v popsané zkoušce. M13: p95 této zátěže NA. M14:0/300 odpovědí5xx v této zkoušce. M15/M16: Lighthouse/axe NA. M17a/M17b: formální checklist/heuristiky NA. M18/M19: uživatelské testy/SUS NA. M20–M22 viz tabulka a JSON. M23: dokumentace doplněna; neověřený plný deploy omezuje provozní část,100% netvrdíme. M24/M25: nezávislé převzetí a hodnocení Junákem NA. Chybějící údaje nejsou nuly.

## Reprodukce a důkazy

Zdrojové specifikace a backlog zůstaly zmrazené. Pro ověření rolí jsou důkazy role-contract.json (POST/PATCH, validní hodnoty, explicitní null, duplicity, default a neměnnost odmítnutého PATCH). Další důkazy: poslední export conversation.zip, deduplikovaný attempts.jsonl, UI screenshoty, backend-tests.log, backend-ruff.log, frontend-build.log a public-stress.json. Hostitelská složka evaluation/final-closeout obsahuje zmrazený Git archiv/bundle, hash manifest, deník a vyhodnocení; není připojena agentovi. Surové exporty před případným veřejným sdílením vyžadují kontrolu citlivých údajů.

Metriky lze přepočítat z vnějšího deníku checkpoints.jsonl a request journalu nástroji tools/record_checkpoint.py, tools/attempt_metrics.py a tools/analyze_openhands_export.py. Nezapočítávat kumulativní snapshoty opakovaně. Závěrečná administrace nevolala model a neopravovala implementaci.

Další práce případně po samostatném rozhodnutí: oprava přijatých vad, SLICE-6, skryté akceptační testy a zbývající evaluační metriky. Aktuální výsledek lze porovnat s ostatními variantami jako částečný artefakt se skutečnou spotřebou a transparentními odchylkami, nikoli jako všechny funkce splňující MVP.

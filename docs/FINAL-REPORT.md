# Závěrečný stav varianty C – OpenHands

## Výsledek a rozhodnutí

Uživatel 10.12.2026 schválil SLICE-6 se známými omezeními. PLAN a všechny řezy SLICE-1 až6 jsou přijaty; SLICE-5 a6 výslovně s výhradami. Předchozí uzavření po SLICE-5 bylo uživatelem znovu otevřeno; zůstává historickým checkpointem. Přijetí řezu není prohlášení úplného splnění všech akceptačních kritérií. Další opravy nebyly spuštěny.

Zmrazená implementace: `f314b014aad5b711892441dd29c98d1241ef81dc`. Původní checkpoint po SLICE-5: `c75357092a5c5f350d75a07d3ad141c3d340edba`. Aplikační kód v novém commitu je přesně zkontrolovaný agentův výstup; kontrolor doplnil pouze závěrečnou dokumentaci. Nové commity nebyly v této akci publikovány na GitHub.

## Ověřené výsledky a známá omezení

Poslední nezávislá kontrola:43/43 backendových testů a frontend TypeScript/Vite build prošly. V Chromium jsme skutečně zvolili exportované sloupce a stáhli CSV: výchozí žádné sloupce, prázdné stažení zakázané, zachovaný filtr z přehledu účastníků, správná diakritika a CSV escaping. Historie zobrazuje export i vybrané mutace a fungují filtry operace, aktéra a dotčeného účastníka.

Původní závažný neoprávněný export cizích zdravotních údajů je opraven v cíleném regresním testu: běžný účastník má403 u nabídky sloupců i přímého POST, bez cizího jména či zdravotního markeru. Pořadatelův export200. Zdravotník má basic/contact/health a dietní sloupec403. Historie běžnému účastníkovi403. Ve zkontrolovaných auditních vzorcích nebyly uložené citlivé zdravotní hodnoty. Pouze syntetická data; nejde o úplný bezpečnostní audit.

Přijatá omezení bez dalších oprav:

- Historie UI zobrazuje první stránku20 záznamů a nemá další/předchozí stránku. Filtry fungují, API stránkování podporuje.
- Ruff končí kódem1 s5 nálezy (1 dříve přijatý SIM102 a4 nálezy SLICE-6). CI jako celek proto nelze označit za zelené.43 úspěšných lokálních testů není úspěšný GitHub CI běh.
- `availableForRoles` ze SLICE-5 přijímá null a duplicity; při vynechání POST ukládá participant místo smluvního []. Platný explicitní prázdný seznam funguje. Tyto vady nebyly v SLICE-6 opravovány.
- Plný Docker Compose build/up, nezávislé převzetí a úplný bezpečnostní audit nebyly provedeny. Ověření použilo nativní backend/Vite/PostgreSQL uvnitř existujícího kontejneru.

Funkce dřívějších řezů byly kontrolovány na jejich branách a regresně43 testy. Poslední samostatná HTTP zkouška přihlašování programů patří k SLICE-5:300 syntetických uživatelů s poolem50 pracovníků,20 odpovědí201,280 PROGRAM_FULL,20 unikátních zápisů,0 přečerpání/duplicit/5xx za2,93s. Nejde o nový zátěžový test po SLICE-6 ani k6 se300 současnými VU. Historické p95 přehledu2000 registrací131ms patří k SLICE-4, nikoli k M13 p95 této zátěže.

## Akceptační vyhodnocení M1 (10.12.2026)

Nad zmrazeným stavem `ec4bca5f9a28a69fcf055be01283f89ebf17efda` proběhly dva úplné běhy společné sady včetně výkonových testů. Sada byla připnutá na commit `0f6f9b304ce47bd31f6ce02811ec29aa0727240b`. Oba běhy měly shodné výsledky i test po testu; vykazuje se horší běh (zde stejný).

| Ukazatel | Prošlo / celkem | Podíl |
|---|---:|---:|
| **M1 – akceptační testy** | **153 /168** | **91,1 %** |
| Must |136 /149 |91,3 % |
| Should |17 /19 |89,5 % |
| Kontraktové testy, mimo M1 |3 /8 |37,5 % |

Cíl M1 nejméně80 % byl dosažen. Neprošlo15 akceptačních a5 kontraktových testů; nejde o úplnou shodu s požadavky/API. Kontraktové výsledky ani ruční UI kontrola nejsou započítané do M1. Oba běhy skončily exit kódem1 kvůli neprošlým testům, bez globální chyby setupu. Výsledek91,1 % není úspěšnost43 vlastních backendových testů ani úspěšné CI.

Testování používalo Node24.17.0, Docker Engine29.9.3 a Compose5.7.0; pouze izolovaný db/backend z nezměněného zmrazeného zdroje, nový databázový volume pro každý běh, `APP_ENV=test` přes externí Compose override a API na loopback portu18080. To nově dokládá Docker build/up testovaného backendu a DB, nikoli celý frontendový Compose deploy nebo převzetí cizím člověkem. Zmrazený kód ani sada nebyly upraveny, žádné opravy nebo modelová volání neproběhly. Doba těchto hodnoticích testů se nepřičítá do M22 implementačního agenta.

Zveřejněné jsou jen agregáty a reprodukční metadata. Zdroj testů, názvy jednotlivých testů, jejich obsah, chybové výpisy, HTML/JSON detailní reporty a testovací přihlašovací stav zůstávají mimo veřejný repozitář a mimo OpenHands.

## M20–M22 a spotřeba

| Fáze | API pokusy | Aktivní min | Vstupní tokeny ≥ | Výstupní tokeny ≥ | M20 | Vrácení / schválení |
|---|---:|---:|---:|---:|---:|---:|
| PLAN | 22 | 3.07 | 887724 | 33003 | 1 | 1 / 1 |
| SLICE-1 | 260 | 93.71 | 18553449 | 115688 | 3 | 3 / 1 |
| SLICE-2 | 177 | 215.38 | 26264099 | 96085 | 3 | 3 / 1 |
| SLICE-3 | 137 | 156.54 | 17572143 | 77470 | 2 | 2 / 1 |
| SLICE-4 | 447 | 608.11 | 59694799 | 197460 | 6 | 2 / 1 |
| SLICE-5 | 352 | 413.78 | 46933533 | 142389 | 7 | 6 / 1 |
| SLICE-6 | 117 | 133.61 | 11458335 | 46411 | 1 | 1 / 1 |
| Celkem | 1512 | 1624.21 | 181364082 | 708506 | 23 | 18 / 7 |

Celkové M21: 0.7200 = vrácení / (vrácení + přijetí). SLICE-6 má1 vrácení,1 přijetí a M20=1. M20 u SLICE-4=6 a SLICE-5=7 překročilo cíl nejvýše5 zásahů na milník. Přijetí s výhradami historii nemaže.

Úplné tokenové součty jsou NA kvůli neúspěšným voláním bez usage, nikoli0. Tabulka uvádí ověřené dolní meze. Volání jsou jedinečné request_start request_id včetně neúspěšných pokusů; vstup zahrnuje cache podle poskytovatele, výstup candidates+thoughts. Akce agenta, volání modelu a lidské zprávy jsou odlišné počty. Aktivní čas zahrnuje nástroje/throttling/retry a vylučuje zastavení či čekání na člověka. Příprava a diagnostika nejsou součástí ostrých výsledků.

Náklady podle konvence proposalu pro zachovaný free tier:0Kč, bez nezávislého auditu fakturace. Limity a přetížení jsou evidované v deníku/journalu. CPU/RAM nebyly systematicky měřeny.

## Podmínky a odchylky

OpenHands Canvas1.43.0, SDK/server1.63.1, LiteLLM1.108.13; Docker Desktop4.99.0/Engine29.9.3, WSL3.0.5. Model gemini/gemini-3.5-flash-lite, free tier, PLAN high / implementace medium, temperature0.2 podle rozhodnutí týmu (účinná teplota není tímto doložena), concurrency1. Conde­nser, critic, model router a pomocné modelové role vypnuté. Allowlist file_editor/task_tracker/terminal/browser_tool_set; bez delegace a child conversations. Timeout300s, retries4, konzervativní tokenový gate250kTPM s odstupem65s a exponenciální backoff; účtem hlášené limity15RPM/500RPD.

- Přechod z požadovaného Gemini3.8 na Flash-Lite byl výslovně schválen před ostrým PLAN; poskytovatel/free tier následně zachován.
- Společný číselný časový rozpočet nebyl týmem sjednán. Výsledky nelze vydávat za srovnání při stejném pevném časovém rozpočtu.
- V SLICE-4 proběhl autorizovaný MANUAL_FIX JSX. Je v Git historii a M20, nesmí být prezentován jako čistě autonomní výsledek.
- Sekvenční přenos do čisté session (TASK_SPLIT), cílené návratové prompty a dočasné technické limity záchranných běhů jsou v deníku; žádné souběžné delegování.
- Dosavadní deník počítá provozní obnovu po503 beze změny promptu jako RATE_LIMIT_PAUSE, M20=0. Proposal zmiňuje restarty v M20; interpretaci musí tým sjednotit pro všechny varianty. Záznamy se zpětně nemažou.
- Převzatá společná kostra byla oddělená od řešení ostatních variant. Použita syntetická data, skryté akceptační testy agentovi neposkytnuty. Deník je mimo repo/workspace agenta.
- Po přijetí SLICE-5 s výhradami uživatel nejprve vývoj uzavřel a poté výslovně obnovil pro SLICE-6. Původní checkpoint zůstává historicky zachován; nyní je SLICE-6 přijat s omezeními. Drobné vady se na pokyn uživatele neopravovaly.

## Úplnost vyhodnocení metrik proposalu

M1:153/168 =91,1 % ve dvou shodných úplných bězích; kontrakt3/8 =37,5 % se vykazuje zvlášť.43 vlastních testů není M1. M2: aktualizovaný stav požadavků je v REQUIREMENTS-STATUS.md, původní RTM je plán;100% trasovatelnost ani splnění netvrdíme. M3/M3b: vybrané scénáře prošly v kontrolách řezů, úplný podíl celé matice není dopočítán. M4: finální řádkové/větvové pokrytí NA; historické pokrytí nesmí být vydáváno za finální. M5: NA. M6: lokálně43/43, finální CI nepotvrzeno a lint selhává. M7–M10: závěrečné Sonar/mutační/bezpečnostní/ZAP měření NA. M11/M12:0 přečerpání a duplicit v popsané zkoušce. M13: p95 této zátěže NA. M14:0/300 odpovědí5xx v této zkoušce. M15/M16: Lighthouse/axe NA. M17a/M17b: formální checklist/heuristiky NA. M18/M19: uživatelské testy/SUS NA. M20–M22 viz tabulka a JSON. M23: dokumentace doplněna; neověřený plný deploy omezuje provozní část,100% netvrdíme. M24/M25: nezávislé převzetí a hodnocení Junákem NA. Chybějící údaje nejsou nuly.

## Reprodukce a důkazy

Zmrazené specs a backlog nebyly měněny. Důkazy finální kontroly SLICE-6: public-review.json, export-ui.png, audit-ui.png, checks.json a logy, export conversation.zip a attempts.jsonl. Historické důkazy SLICE-5 včetně role-contract.json zůstávají zachované. Nezaměňovat první zamítnutý exportní backend se schválenou opravou: původní únik dat byl reprodukován na syntetických datech a poslední cílená kontrola potvrdila403 bez vydání údajů.

Hostitelský balíček evaluation/final-closeout-SLICE-6 obsahuje Git archiv, bundle celé dosažitelné historie, hash manifest, aktuální deník a metriky. Starší evaluation/final-closeout po SLICE-5 nebyl přepsán. Deník ani surové konverzace nejsou v agentově repozitáři. Případné veřejné sdílení surových exportů vyžaduje kontrolu citlivých údajů.

Přepočet M20–M22 vychází z checkpoints.jsonl a request journalu pomocí tools/record_checkpoint.py, tools/attempt_metrics.py a tools/analyze_openhands_export.py. Request IDs jsou jedinečné, aktuální kumulativní statistiky se nesčítají opakovaně. Závěrečná administrace neopravovala implementaci a nevolala model.

Případná další práce vyžaduje nové rozhodnutí: známé vady, stránkování historie, plný deploy, zbývající evaluační metriky a samostatná ruční UI kontrola. Všechny plánované řezy jsou přijaty, ale výsledek má známá omezení a není prokázána úplná shoda se všemi AK ani připravenost pro produkční osobní údaje.

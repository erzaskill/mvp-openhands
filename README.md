# mvp-openhands – varianta C, zmrazený výsledek

Stav k10.12.2026: PLAN a všechny řezy SLICE-1 až6 přijaty, SLICE-5 a6 **se známými omezeními**. Další opravy neběží. Nejde o potvrzení úplné shody se všemi AK ani produkční připravenosti.

- [Závěrečná zpráva, metriky a omezení](docs/FINAL-REPORT.md)
- [Stav požadavků](docs/REQUIREMENTS-STATUS.md)
- [Strojově čitelné metriky](docs/metrics-summary.json)

Poslední kontrola:43 backendových testů a frontend build prošly. Exportní oprávnění a UI exportu/historie ověřeny. Ruff má5 nálezů; historie UI ukazuje prvních20 záznamů bez přepínání stránek; známé vady validace rolí SLICE-5 zůstávají. Plný Compose build/up nebyl nezávisle ověřen.

## Akceptační výsledky

**M1:153/168 =91,1 %** ve dvou úplných shodných bězích nad zmrazeným commitem `ec4bca5f`. Cíl ≥80 % dosažen. Must136/149 (91,3 %), Should17/19 (89,5 %). **Kontraktové testy:3/8 =37,5 %**, mimo M1.15 akceptačních a5 kontraktových testů neprošlo; výsledek neznamená plnou shodu ani zelené CI. [Metodika a podmínky měření](docs/FINAL-REPORT.md#akceptační-vyhodnocení-m1-10122026). Zveřejněny pouze agregáty, bez obsahu skrytých testů.

## Předávací balíček pro tým

[Předávací balíček varianty C (ZIP)](handoff/variant-c-2026-12-10.zip?raw=true) obsahuje shrnutí, závěrečnou zprávu, metriky, přehled důkazů a známých omezení. Bez krátké zprávy pro tým a bez surových konverzací. Balíček vznikl před měřením M1; aktuální výsledky jsou v dokumentaci výše. Popisuje zmrazený výsledek na commitu `ec4bca5f9a28a69fcf055be01283f89ebf17efda`.

## Archiv přípravy prostředí

Následující text je historický záznam přípravy; věty o nezahájeném experimentu a neimplementovaném MVP popisují tehdejší stav, nikoli současnost. Aktuální závazný stav je ve zprávě výše.

## Příprava podle nové metodiky k 1. 12. 2026

Finální hostitelská procedura je připravená, ale její přepojení/restart a build
musí ještě proběhnout mimo sandbox Codexu. **Dokud neexistuje úspěšný
`evaluation/preparation-finalization.json` na hostiteli, příprava není uzavřená
a ostrý PLAN se nespouští.** Dosavadní úspěšné zkoušky níže používaly původní
prázdný workspace; nejsou ostrým experimentem.

Finální zmrazená politika: jeden model `gemini/gemini-3.5-flash-lite`,
**PLAN high / SLICE medium**, teplota 0.2 (Google ji ignoruje), souběžnost 1,
condenser/critic/router/autotitle/security LLM vypnuté. Bez celkového časového
limitu dle výslovného rozhodnutí uživatele; společný číselný rozpočet tým zatím
neurčil. Zůstává výchozí technická pojistka SDK 500 iterací na běh a timeout
300 s na API pokus. Nezaměňovat s dřívější diagnostikou 20 iterací / 45 s.

- **Aktuální rozhodnutí uživatele:** všechny budoucí fáze (PLAN i řezy) používají
  `gemini/gemini-3.5-flash-lite` místo původního rozdělení mezi dva modely.
  Důvodem jsou opakované chyby 503 modelu 3.8 i u dotazu pouze na odpověď OK.
  Změna je schválenou odchylkou od dosavadní konfigurace; ostrý běh ještě nezačal.
  Aktivní LLM profil i agentův profil `default` byly přepnuty a načtením zpět ověřeny.
  Stejný API klíč/projekt, beze změny fakturace. Úspěšný smoke test Flash-Lite
  odpověděl `OK` za 2,42 s. [Důkaz](evidence/lite-smoke-result-2026-12-01.json).
  Původní diagnostika: teplota 0.2, reasoning low, stream false, retries 0,
  timeout 45 s, souběžnost nástrojů 1; delegování a pomocné modelové role vypnuté.
  Nyní je navíc aktivní request throttling a SDK backoff, viz samostatná část níže.
  Krátký timeout je diagnostický, před ostrým během ještě sladit limity a M22.
  Staré session jsou historické důkazy a ponechávají svůj původní model.
  Následně prošla i read-only zkouška původního workspace `/projects/variant-c`
  na větvi `variant-c` za 9,72 s: terminál skončil s kódem 0, Git byl čistý,
  model vypsal výsledky a skončil. Žádné child session ani delegovací nástroje.
  [Vyhodnocení exportu](evidence/lite-repo-metrics-2026-12-01.json).
  Tato zkouška ještě neověřuje připojení nové společné kostry do workspace.
- Lokálně převzata společná kostra `backend/`, `frontend/`, `specs/`, `docs/`
  a CI z přesného commitu `3aa3fb2f92be7a38236ff3262c85363320e9e7a9`
  repozitáře `h0ldemslav/mvp-langgraph`. Bez orchestrátoru, plánů či řešení varianty B.
  Původ souborů: [manifest](evidence/shared-skeleton-2026-12-01.json).
- Backend: Ruff prošel; jediný výchozí test `/health` prošel na Windows/Python 3.14.6.
  Těchto 100 % pokrytí se týká pouze výchozích 12 příkazů, nikoli hotového MVP.
- Frontend: závislosti nainstalovány z lockfile, TypeScript kontrola prošla.
  Celý `npm test` je zatím blokován zákazem čtení nadřazeného adresáře pro esbuild
  v sandboxu; sestavení proto není potvrzené. Společný zdroj kvůli tomu neměněn.
- Původně uživatel schválil PLAN na `gemini/gemini-3.8-flash` a řezy na
  `gemini/gemini-3.5-flash-lite`, vždy Free tier. Nastavení `temperature=0.2`
  zachovat podle metodiky na výslovný pokyn uživatele. Google uvádí, že tyto
  modely parametr ignorují; odeslaná hodnota tedy nedokládá účinnou teplotu 0.2.
  [Dokumentace Googlu](https://aistudio.google.com/docs/whats-new-gemini-3.6).
- Oba LLM profily jsou uložené v OpenHands s `temperature=0.2`. Podporu
  Flash-Lite nyní potvrdil skutečný smoke test; konkrétní limity účtu pro tento
  model je ještě nutné doložit z AI Studia. Aktivní profil používá reasoning `low`.
- Kontrola obnoveného serveru 1.63.1 potvrdila všechny čtyři dřívější session
  a uložený allowlist nástrojů. Nová přípravná session 1. 12. opět skončila
  chybou 503 (přetížení poskytovatele), bez akce agenta. Bez dalšího opakování.
  [Vyhodnocení exportu](evidence/trial-metrics-2026-12-01.json) znovu potvrzuje
  nepřítomnost delegovacích nástrojů, prázdné klientské nástroje a žádnou
  provedenou delegaci. Počty tokenů a všech API pokusů při chybě nelze doložit.
- Změny jsou lokální; nejsou zatím publikované ani připojené jako agentův workspace.
  Ostrý PLAN ani implementace nezačaly. Deník zásahů musí zůstat mimo tento
  repozitář a mimo kontejner/workspace agenta.

## Dříve ověřený stav (22.–23. 11. 2026)

- Docker Desktop 4.99.0 / Engine 29.9.3, WSL 3.0.5.0, Windows x64.
- OpenHands Agent Canvas 1.43.0; agent-server a SDK 1.63.1; LiteLLM 1.108.13.
- Model `gemini/gemini-3.8-flash` přes Google AI Studio, Free tier.
- Limity projektu: 5 RPM, 250 000 TPM, 20 RPD. Při zkoušce nastalo přetížení
  HTTP 503 a později potvrzené vyčerpání denního limitu HTTP 429.
- Pracovní repozitář je samostatný lokální Git repozitář na větvi `variant-c`.
  Git byl ověřený jako čistý z Windows i kontejneru. Vývoj MVP ještě nezačal.
- Zákaz vestavěných delegovacích nástrojů je ověřený přes API, po otevření UI
  i na skutečném exportu. Založení session musí probíhat přiloženým launcherem.
- Zachování uložených tří session a 21 původních souborů událostí po restartu
  bylo ověřeno 23. 11. Úspěšné dokončení celé read-only session nadále zbývá.

Číselné důkazy bez klíčů a obsahu konverzací: [evidence](evidence/setup-2026-11-22.json).

## Oddělení od ostatních variant

Tento repozitář je vyhrazený variantě C. Zatím obsahuje pouze konfiguraci přípravy, nikoli implementaci MVP.
Do kontejneru připojit pouze samostatný repozitář varianty C, nikdy kořen tohoto
společného školního repozitáře, řešení jiných variant, deník hodnotitele nebo skryté testy.
Surové exporty, provozní stav a klíče uchovávat mimo agentův workspace i veřejný Git.
Další vývoj a zveřejnění implementace varianty C se nastaví zvlášť před ostrým během.

## Spuštění prostředí na Windows

Vyžaduje Docker Desktop s běžícím Linux enginem, Git a pro skripty Python 3.10+
(ověřeno na hostitelském Pythonu 3.14.6; bez externích Python závislostí).

V **cmd**, z této složky, předej skutečnou cestu k již připravenému samostatnému
repozitáři varianty C, např.:

```cmd
Start-OpenHands-C.cmd "C:\projects\variant-c-workspace"
```

Skript nic neinstaluje a existující kontejner nepřepisuje. Připojí zadaný
repozitář do `/projects/variant-c`, port pouze na `127.0.0.1:8000` a trvalý
svazek `openhands-c-state` do `/home/openhands/.openhands`. Používá digest
ověřeného obrazu 1.43.0, nikoli `latest`. Nový týmový počítač musí pracovní
repozitář nejprve připravit podle společně schválené struktury v metodice.

Existující zastavený kontejner lze z **cmd**, v libovolném adresáři, obnovit:

```cmd
docker start openhands-c-setup
```

Otevři `http://localhost:8000/canvas`. Nastav OpenHands jako agenta a LLM profil
`gemini-3.5-flash-lite` s Custom Model `gemini/gemini-3.5-flash-lite`; Base URL ponech
prázdné. Klíč zadávej jen do lokálního formuláře, nikdy do commitu ani chatu.

V profilu `default` vyber přesně `file_editor`, `task_tracker`, `terminal`
a `browser_tool_set`. `task_tool_set` a `switch_llm` musí být vypnuté,
Model Router Off, souběžnost nástrojů 1. Pro krátkou zkoušku byly vypnuté
Condenser a Critic. Jejich finální nastavení sladit pro všechny varianty.

Při problému Gitu s vlastnictvím povol pouze konkrétní workspace uvnitř
kontejneru, z **cmd** v libovolném adresáři:

```cmd
docker exec openhands-c-setup git config --global --add safe.directory /projects/variant-c
```

Pokud `git diff` ukazuje pouze změny módů souborů `100644`/`100755` způsobené
Windows bind mountem, nastav lokálně v tomto pracovním repozitáři
`git config --local core.fileMode false`. Nezaměňovat za skutečné změny obsahu.

## Vytvoření session bez delegování

Samotné vypnutí `task_tool_set` nestačí. Canvas 1.43.0 přidává nezávisle
klientský nástroj `launch_child_conversation`. Launcher používá podporované
`POST /api/conversations` s `client_tools: []`, `agent_definitions: []`,
vypnutým automatickým názvem a bez úvodní zprávy. Nemění oficiální Docker obraz.

V **cmd**, z této složky:

```cmd
python tools\create_single_agent_trial.py --output local\trial-proof-01.json
```

Otevři URL vypsanou skriptem, případně použij `localhost` místo `127.0.0.1`.
Nové session nevytvářej standardním tlačítkem UI: delegovací nástroj by se vrátil.
Po změně verze nebo nastavení znovu ověř skutečné nástroje session/exportu.
Vyloučení delegovacích nástrojů není OS-level zákaz všech možných procesů
nebo síťových požadavků přes terminál.

Pro diagnostiku dlouhého čekání je připravený režim:

```cmd
python tools\create_single_agent_trial.py --fail-fast --output local\diagnostic-proof-01.json
```

Launcher nyní vždy materializuje profil a spouští explicitní `agent_settings`, protože
SDK při `agent_profile_id` vynucuje streamování. Režim `--fail-fast` nastaví `stream=false`,
`num_retries=0`, `timeout=45 s`, `stream_idle_timeout=30 s`; zachová model
i uložené `reasoning_effort`. Původní verze ve skutečném testu zobrazila denní limit za 3,53 s.
Klíč používá pouze v paměti a v autentizovaném localhost API, důkazový soubor
jej neobsahuje. Existující důkazový soubor nepřepisuje; zvol nové jméno.

Nově lze pro přípravnou zkoušku výslovně vybrat `--llm-profile gemini-3.5-flash-lite`
a `--workspace /projects/...`; profil musí již existovat a přesně odpovídat modelu.
Launcher požaduje a kontroluje `temperature=0.2`. Tato úprava prošla kontrolou
syntaxe a CLI; integrační ověření proti běžícímu serveru ještě zbývá.
Parametr se může u poskytovatele ignorovat, viz poznámka výše. Launcher zatím
zůstává přípravným nástrojem s limitem 20 iterací, není finální konfigurací ostrého PLAN.

Oba režimy jsou pouze příprava: `max_iterations=20`, bez autotitle a LLM
security analyzátoru. Krátký timeout může přerušit i legitimní delší odpověď.
Před ostrým během sladit tyto odchylky, pravidla potvrzování a rozpočty s týmem.
Žádný z těchto příkazů sám neodesílá úvodní zprávu modelu.

## Finální request throttling a exponenciální backoff

Uživatel doložil pro svůj Free tier Flash-Lite **15 RPM a 500 RPD**. Brána
`tools/gemini_request_gate.py` běží uvnitř stávajícího kontejneru pouze na
`127.0.0.1:8108`. Profil nadále používá LiteLLM `gemini/` a stejný Google AI
Studio projekt/klíč; pouze jeho `base_url` míří na lokální bránu. Brána předává
požadavky výhradně původnímu Google API, pro schválený model, bez streamování.
Nejde o dalšího agenta ani o modelový router, fallback nebo placenou službu.

- Mezi začátky skutečných upstream pokusů bude nejméně **5,1 s** (nejvýše 12
  v libovolné klouzavé minutě). Platí společně pro session používající tuto bránu,
  včetně pokusů opakovaných SDK; souběžnost nástrojů zůstává 1.
  Tempo 12 RPM odpovídá metodice a nechává rezervu pod limitem účtu 15 RPM.
  Tato úprava nahrazuje původní bránu 15 RPM při finálním restartu.
- Opakování řídí pouze SDK 1.63.1: `num_retries=4` v této konkrétní verzi
  znamená **nejvýše čtyři pokusy celkem**, tedy tři opakování. Ověřeno na
  nainstalovaném kódu a simulované chybě 429 bez modelových volání.
  `retry_multiplier=8`, `retry_min_wait=8`, `retry_max_wait=64` dávají čekání
  **8, 16, 32 s**. Delší `Retry-After` se respektuje; nad 64 s SDK ukončí
  opakování místo předčasného dalšího pokusu. SDK opakuje i další své přechodné
  síťové/serverové chyby. Pro ostrý běh je timeout **300 s na pokus**, nikoli
  na celý cyklus včetně backoffu; celý cyklus může trvat déle.
- Po 500 pokusech brány v jednom kalendářním dni `America/Los_Angeles` další
  volání zastaví lokální pojistka. Při rozpoznané denní kvótě poskytovatele
  se pojistka aktivuje hned, zapíše `RATE_LIMIT_PAUSE` a SDK už neopakuje.
  Brána přidává k denní chybě marker `insufficient_quota`, protože samotné
  Google `RequestsPerDay` SDK 1.63.1 nerozpoznávalo. Stav i počítadlo přetrvají
  restart procesu; poškozený stav se nesmí tiše vynulovat.
- Lokální počítadlo nezahrnuje spotřebu před nasazením ani přímá volání jiných
  klientů. Projektovou kvótu všech klientů společně nadále vynucuje Google.
  Ostatní klienti by neměli během experimentu používat stejný projekt.
  **TPM není nastaveno:** konkrétní limit tokenů účtu zatím nebyl doložen.
- Dřívější session mají vlastní snapshot konfigurace a bránu zpětně nezískají.
  Pro další práci založit session aktuálním launcherem. `--fail-fast` záměrně
  vypíná SDK opakování pro diagnostiku, ale zachovává bránu/pacing.

V **CMD**, z kořene tohoto repozitáře, jednorázově po spuštění OpenHands:

```cmd
python tools\ensure_request_gate.py --configure --output local\gate-config-01.json
python tools\create_single_agent_trial.py --output local\trial-with-backoff-01.json
```

Tyto příkazy neposílají modelu úvodní zprávu. Launcher kontroluje a podle potřeby
obnoví bránu před vytvořením session. Hostitelský `Restore-OpenHands.cmd` ji
obnovuje po startu kontejneru. Pokud brána neběží, profil nemá přímý fallback.
Při změně zdrojového kódu či konfliktu na portu instalátor odmítne přepsat
běžící službu; upravené verze je nutné znovu zkontrolovat a nasadit řízeně.

Provozní stav a redigovaný žurnál jsou mimo workspace v trvalém svazku:

```text
/home/openhands/.openhands/request-gate/state.json
/home/openhands/.openhands/request-gate/attempts.jsonl
```

Žurnál obsahuje `request_start`, `request_end`, `throttle_wait`,
`RATE_LIMIT_PAUSE`, náhodné ID pokusu, ID session, status HTTP a dostupná surová
`usageMetadata` Googlu. **Neobsahuje klíče, prompty ani odpovědi.** Pro M22
počítat unikátní ID `request_start`; nesčítat start a konec jako dva pokusy.
Start bez konce znamená nedoložený výsledek; chybějící usage zůstává nedostupné.
Žurnál je kumulativní: na checkpointu deduplikovat ID a vykázat pouze přírůstek.
Surové tokenové statistiky nesčítat podruhé se statistikami stejného volání v ZIPu.
Deník lidských zásahů je samostatný hostitelský soubor mimo kontejner/workspace.

Export na hostitele mimo agentův repozitář, **CMD**, pracovní adresář kořen repa:

```cmd
python tools\export_request_journal.py --output C:\private-runs\request-attempts-checkpoint-01.jsonl
```

Export kontroluje délku a SHA-256 a odmítne přepsat existující checkpoint.
Bylo ověřeno pět offline testů brány, offline test backoffu na skutečném SDK
a úspěšná read-only session přes bránu. Dvě skutečná modelová volání skončila
HTTP 200; rozestup začátků byl **4,1066 s** u původní konfigurace 15 RPM,
včetně zaznamenaného čekání brány. Finální interval 5,1 s ověřuje pět offline
testů a po restartu ještě musí projít skutečný read-only běh.
Neověřovalo se úmyslným vyčerpáním skutečné kvóty poskytovatele.

Zdroje: [Gemini rate limits](https://aistudio.google.com/docs/rate-limits),
[SDK 1.63.1 retry mixin](https://github.com/OpenHands/software-agent-sdk/blob/v1.63.1/openhands-sdk/openhands/sdk/llm/utils/retry_mixin.py).

## Export a metriky

Ověřený postup v UI: tři tečky u názvu konverzace → **Download conversation data**.
Stažený ZIP obsahuje `base_state.json`, `meta.json`, JSON události v `events/`
a zvláštní protokol terminálu `bash_events/`. Export uložit mimo agentův workspace.
Obsah exportu nepublikovat bez kontroly: může obsahovat tajné údaje.

V **cmd**, z této složky:

```cmd
python tools\analyze_openhands_export.py "C:\private-runs\conversation.zip" --output local\summary-01.json
```

Skript nic nerozbaluje do souborového systému a nevypisuje prompty ani klíče.

| Veličina | Ověřený zdroj / omezení |
| --- | --- |
| Akce agenta | Počet `ActionEvent`; není to počet shell příkazů ani modelových volání. |
| Lidské zprávy | `MessageEvent` se `source=user`; doplnit oddělené InterruptEvent/PauseEvent. |
| M20 | Klasifikace v deníku milníků podle společné metodiky, nikoli prostý počet zpráv. Přípravu nezapočítávat do ostrého běhu. |
| Zaznamenané odpovědi modelu | Unikátní `response_id` v `base_state.stats.usage_to_metrics.*.token_usages`; neobsahuje nutně všechny neúspěšné pokusy. |
| Tokeny | Jeden konečný snapshot `accumulated_token_usage` pro každé usage ID. Nepřičítat k němu kumulativní snapshoty z událostí. Reasoning tokeny automaticky nepřičítat podruhé. |
| Čas | Rozsah timestampů a odděleně intervaly `execution_status=running`; není to čistý čas generování. |
| Náklady | `accumulated_cost` je reportovaná hodnota, nikoli účtenka poskytovatele; na Free tieru může ukazovat ceníkový odhad. |
| Limity/chyby | Chybové události a deník. Dva chybové záznamy nejsou automaticky dva API pokusy. |

Nezjištěné hodnoty zůstávají `null`, nikoli nula. Nulové interní čítače po
přerušeném požadavku nedokládají nulovou spotřebu poskytovatele.

### Přírůstkové vyhodnocení a deník mimo workspace

`attempt_metrics.py` počítá unikátní `request_start.request_id` pro konkrétní
session, nikoli zprávy nebo chybové události. Vstup je `promptTokenCount`
(cache už je zahrnutá), výstup je `candidatesTokenCount + thoughtsTokenCount`.
To bylo na skutečném exportu porovnáno s SDK: **2 volání, 22 830 vstupních a
374 výstupních tokenů**, z toho 208 reasoning a 8 105 cachovaných vstupních.
Reasoning ani cache se ke konečným počtům SDK znovu nepřičítají.
Chyba bez doložené usage vede k `null` v JSON / `NA` v CSV a k samostatnému
doloženému dolnímu odhadu; nikdy se nezamění za nulu.

```cmd
python tools\analyze_openhands_export.py C:\private-runs\conversation.zip --phase PLAN --attempt-journal C:\private-runs\attempts.jsonl --output C:\private-runs\PLAN-metrics.json
python tools\record_checkpoint.py --initialize --log-dir C:\private-runs\logs
```

Pět offline testů měření ověřuje tokeny, neúplná data, přírůstky, opakovaný
checkpoint a ochranu před přepsáním ručně upraveného deníku. Autoritativní
`checkpoints.jsonl` uchovává již vykázaná ID pokusů a aktivní čas z trajektorie;
`intervention-log.csv` se z něj reprodukovatelně odvozuje. Náhodné dvojí
spuštění stejného checkpointu záznam nezdvojí. CSV neupravovat souběžně ručně;
existující odlišné úpravy skript odmítne přepsat.

Příklad po **výslovném lidském schválení** plánu (CMD, kořen repozitáře):

```cmd
python tools\record_checkpoint.py --log-dir C:\private-runs\logs --proof C:\private-runs\PLAN-proof.json --event MILESTONE_APPROVED --description "Plan schvalen clovekem" --action approve --git-commit HASH --export C:\private-runs\conversation.zip --journal C:\private-runs\attempts.jsonl
```

M20 a M21 určuje výslovný typ události podle metodiky. Automatická analýza
nepovažuje každou lidskou zprávu za zásah a nikdy sama neschválí výstup.
Aktivní čas je součet uzavřených intervalů `execution_status=running`; pauzy
na člověka či přes noc se nepřičítají. Po nové session (další SLICE) začíná
její kumulativní čítač od nuly, deník ale zůstává společný pro variantu C.

## Poslední hostitelská kontrola před PLAN

Na připraveném počítači je mimo agentův repozitář `Finalize-OpenHands-Preparation.cmd`.
Ověří čistý zmrazený commit a build frontendu, zachová původní image i stavový
svazek a přepojí pouze tento samostatný repozitář na `/projects/variant-c`.
Podsložka `specs/` bude samostatný read-only mount. Starý kontejner zůstane
zastavený pro rollback, žádné svazky se nemažou. Deník ani centrální repo se
nepřipojují a hostitelský Docker socket není agentovi zpřístupněn.

Procedura porovná hashe uložených session/událostí/profilů/žurnálu před a po
restartu a ověří zachování klíče, nový mount, allowlist a export skutečné
read-only zkoušky. Publikuje připravený baseline do veřejného repa normálním
fast-forward pushem. Připraví **prázdnou** session PLAN (high, 500 iterací,
300 s/pokus), ale nepošle jí žádný prompt. Výsledek a podklad pro Planner
uloží mimo agentův workspace. Tento krok ze sandboxu blokuje přístup k Docker API.

Samostatný `Start-PLAN.cmd` lze spustit až po úspěšné proceduře. Před prvním
voláním zapíše `MILESTONE_START`, odešle zmrazený neutrální PLAN prompt a
monitoruje jediného agenta bez celkového časového limitu. Po dokončení uloží
ZIP, žurnál a metriky mimo workspace a čeká na lidskou kontrolu; nikdy sám
neprovede `MILESTONE_APPROVED` ani nezahájí implementaci. `--resume` znamená
pokračování stejné session beze změny promptu po provozní pauze.

Výsledné MVP a jeho `docker compose up --build` se na kontrolní bráně ověřují
na hostiteli. Agent má Docker CLI, ale záměrně nemá přístup k hostitelskému
enginu ani ostatním repozitářům. Tato provozní vlastnost je zaznamenaná; před
implementačními řezy je nutné mít dostupnou také testovací PostgreSQL infrastrukturu.

## Co ještě dokončit před uzavřením Planner úkolu

1. Read-only test původního workspace již prošel na Flash-Lite 1. 12.; připojit
   a následně ověřit nový repozitář se společnou kostrou.
2. Zopakovat kontrolu persistence po aplikaci finální konfigurace; původní stav
   prošel kontrolou restartu 23. 11.
3. Logování pokusů a přírůstkové M22 jsou připravené a otestované; po přepojení
   ještě potvrdit finální read-only export proti žurnálu.
4. Finální konfigurace a odchylky jsou zaznamenané výše; hostitelská procedura
   musí prokázat jejich aplikaci a připravit prázdnou PLAN session.
5. Publikovat baseline a předat automaticky vytvořený podklad do Planneru.
   Do úspěšného výsledku hostitelské procedury neznačit přípravu za hotovou.

## Zdroje

- [OpenHands 1.43.0 – Docker](https://github.com/OpenHands/OpenHands/blob/v1.43.0/README.md)
- [Registrace klientských nástrojů v Canvasu](https://github.com/OpenHands/OpenHands/blob/v1.43.0/src/api/agent-server-adapter.ts#L1167)
- Běžící lokální API: `http://localhost:8000/openapi.json` (ověřeno s agent-server 1.63.1).
- [LiteLLM Gemini](https://docs.litellm.ai/docs/providers/gemini)
- [Gemini limity a reset denní kvóty](https://aistudio.google.com/docs/rate-limits)

Společné podklady a metodika: [semester-project](https://github.com/h0ldemslav/artificial-intelligence-course-pef-mendelu/tree/main/semester-project).

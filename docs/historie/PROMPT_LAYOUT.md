> **Historický dokument — není zdroj pravdy.** Zachovává zadání nebo plán z doby vzniku; cesty a příkazy v něm mohou být zastaralé. Aktuální stav: [ARCHITEKTURA.md](../ARCHITEKTURA.md), [PRACOVNI_POSTUP.md](../PRACOVNI_POSTUP.md).

# Prompt: Přestavba rozvržení 3D vizualizace (simulace je hlavní, žádné scrollování)

> Použití: vlož celý text do nové relace Claude Code v kořeni projektu.
> Navazuje na `PROMPT_DESIGN.md`. Ten řešil vzhled prvků, tento řeší **uspořádání celé stránky**.
> Stav k 10. 11. 2026, po dokončení 3D scény (viz `PLAN_3D_MENZA.md`).

## 1. Role
Jsi senior produktový designér a frontend vývojář se zkušeností s datově orientovanými
aplikacemi (mapy, dashboardy, přehrávače). Úkolem je přestavět **rozložení** vizualizace
MENDELU X tak, aby se chovala jako **aplikace**, ne jako dlouhá stránka.
Vzhled prvků (tokeny, tlačítka, karty) už existuje; měníš jejich **umístění, seskupení
a chování**. Čísla, simulace a význam metrik se nemění.

## 2. Problém (slovy uživatele)
„Single page je strašně nepřehledná. Simulace má být prostě hlavní a informace z ní
nemají být pod ní. To scrollování je nepohodlné."

Dnes (`viz/menza-3d-template.html`) je to jeden sloupec shora dolů:

1. hlavička (monogram X, název, štítek „ILUSTRAČNÍ PARAMETRY"),
2. přepínač pohledů (Budova X · Schody a fronta · Výdejna · Menza v řezu · Shora),
3. čítače front, **scéna (canvas)**, legenda, poznámka k přesnosti,
4. přehrávač (čas, přehrát, rychlost, časová osa),
5. **šest karet s metrikami** (průměrné čekání, P95, zaplatilo, odmítnuto, max. fronty),
6. rozpad čekání podle stanovišť,
7. **nastavení scénáře** (konec výuky, provozní den, pokladny, místa na tácy, odmítání),
8. rozbalovací „Natočení a přiblížení" a „Podklady a hranice modelu".

Důsledek: při změně pokladen nebo rozvrhu je scéna mimo obrazovku. Výsledek vidíš až po
scrollu, a když ho vidíš, nevidíš scénu. Přehrávač a metriky se při sledování nevejdou
do jednoho pohledu s modelem.

## 3. Cílové rozvržení

**Princip:** scéna je vždy vidět a zabírá většinu plochy. Všechno ostatní je **kolem ní
nebo přes ni** (HUD, dock, boční panel). **Svisle se nescrolluje.** Pokud se něco nevejde,
scrolluje se jen uvnitř panelu.

### Desktop / široký kontejner (≥ 900 px)
```
┌──────────────────────────────────────────────────────────────┬────────────┐
│ [X] Výdejna X · ILUSTRAČNÍ         [Budova|Schody|Výdejna|Řez|Shora] │ Výsledky   │
│                                                              │ Scénář     │
│                    S C É N A  (canvas)                       │ Podklady   │
│   HUD vlevo nahoře: čas 11:24 · fronta tácy 37 · schody 18   │            │
│                      · k platbě 20 · odmítnuto 107           │  (panel,   │
│                                                              │  záložky)  │
│                        legenda (vlevo dole)                  │            │
├──────────────────────────────────────────────────────────────┤            │
│ ▶  10:55 ━━━━●━━━━━━━━━━━━ 15:03   [3 min/s ▾]  mini graf front │            │
└──────────────────────────────────────────────────────────────┴────────────┘
```
- **Scéna** vyplní celou výšku okna/kontejneru minus dock; levý a horní okraj bez zbytečných mezer.
- **Přepínač pohledů** jako segmentovaný ovladač přes scénu (nahoře uprostřed nebo vpravo nahoře), ne řádek tlačítek nad ní.
- **HUD s živými čísly** (čas, fronta na tácy, na schodech, k platbě, odmítnuto) je přes scénu v rohu, malý, čitelný, poloprůhledný s dostatečným kontrastem. Mění se s přehráváním.
- **Dock dole:** přehrát/pauza, čas `hh:mm:ss`, časová osa, rychlost, a pokud se vejde, **mini graf front** (nahrazuje velký graf pod scénou). Vždy viditelný.
- **Pravý panel** (cca 300–360 px, sbalitelný tlačítkem na hranu) se **třemi záložkami**:
  1. **Výsledky** – šest karet (průměr, P95, zaplatilo, odmítnuto, max. fronty) a rozpad čekání podle stanovišť; ukazatel cíle 3 a 5 min. Karty jsou kompaktní (číslo + jednotka + popisek), ne velké bloky.
  2. **Scénář** – konec výuky, provozní den, pokladny (1–5, 3+S), místa na tácy, odmítání. Změna se projeví hned ve scéně a ve Výsledcích. U každého ovládacího prvku stručný popisek (např. „Projekt obsahuje 2 pokladní moduly").
  3. **Podklady** – hranice modelu, zdroje, popis přesnosti okolí, nápověda ke kameře (tažení = otáčení, Shift + tažení nebo pravé tlačítko = posun, kolečko = zoom ke kurzoru), posuvníky natočení a přiblížení.
- Při sbaleném panelu se scéna roztáhne; stav panelu a vybraná záložka se ukládají (`widgetState`).

### Střední šířka (600–900 px)
Panel jako **překryv zprava** (přes scénu, zavíratelný), jinak stejné jako desktop.

### Telefon (< 600 px, včetně 320 px)
- Scéna nahoře, **cca 55–60 % výšky**, pod ní **spodní panel (bottom sheet)** se dvěma stavy: *sbalený* (jen přehrávač + 3 klíčová čísla) a *rozbalený* (záložky Výsledky / Scénář / Podklady, výška cca 60 %). Přepíná se tlačítkem/úchytem, ne scrollem stránky.
- Přepínač pohledů jako horizontálně posuvná řada nebo menu „Pohled ▾" nad scénou.
- Přehrávač zůstává přilepený (vždy viditelný).
- Kameru na dotyku ovládají posuvníky v záložce Podklady; navíc zvaž dotykové gesto (jeden prst = otáčení, dva = zoom/posun), **pouze pokud nekoliduje se scrollem hostitele**.

### Výška a vložení do chatu
Fragment běží **jednak jako vložený widget v chatu, jednak jako samostatná stránka**
(`viz/standalone-template.html`, `viz/generate_previews.py`). Nespoléhej na `100vh`
bez záložního řešení:
- Kořen `#menza-spatial` dostane výšku `100%` kontejneru; v samostatné stránce nastav kontejner na `100dvh`.
- V chatu (neznámá výška hostitele) použij pevný poměr/rozsah výšky: `height: clamp(520px, 78vh, 820px)`; rozložení se řídí **container queries** (`container-type: size/inline-size`), ne media queries podle okna.
- Žádný vnořený svislý scroll mimo panel. `overscroll-behavior: contain` v panelu.

## 4. Co musí zůstat (neporušit)
1. **Žádná změna simulace** (`projekt_menza.py`), dat, významu a hodnot metrik, ani statistických výsledků ve `vysledky/`.
2. **Stávající ID prvků** (`space-canvas`, `space-play`, `space-time`, `space-speed`, `space-day`, `space-trays`, `space-balk`, `space-cashier-1…5`, `space-cashier-3s`, `space-wave-staggered`, `space-wave-simultaneous`, `space-building`, `space-whole`, `space-entrance`, `space-detail`, `space-top`, `space-yaw`, `space-pitch`, `space-zoom`, `space-phase`, `space-clock`, `space-mean` atd.) – testy na nich stojí. Pokud ID měníš, uprav testy a řekni proč.
3. **Zástupné značky generátoru** (`<!--MENZA_DATA-->`, `/*MENZA_SPACE_ENGINE*/`, `/*MENZA_CAMPUS_ENGINE*/`, `<!--MENZA_FLOORPLAN-->`) a vazba šablona → `export_prubehy.py` → `generate_previews.py`. Generované `menza-3d.html` a `*-preview.html` **needituj ručně**.
4. **Fragment < 1 MB**, žádné externí závislosti, žádné `fetch`, systémový font.
5. **Světlý i tmavý režim** včetně přepnutí za běhu, `prefers-reduced-motion`, ukládání stavu přes `window.openai.widgetState` (verze uloženého stavu je nyní 4; nové volby UI přidávej zpětně kompatibilně).
6. **Tokeny `--mx-*`** a hostitelské proměnné (`--background`, `--foreground`, `--font-size-base`, …) s fallbacky. Nové barvy a rozměry jen jako tokeny.
7. **Štítek „ILUSTRAČNÍ PARAMETRY – nejsou naměřená data"** zůstává viditelný (může být kompaktní, ale vždy na očích, i při sbaleném panelu).
8. **Přístupnost:** klávesnice (Tab pořadí: pohledy → přehrávač → panel), `:focus-visible`, cíle ≥ 44 px, `aria-live` pro souhrn metrik jen při změně varianty/pauze, záložky podle ARIA tabs pattern, panel jako `complementary`/`dialog` podle režimu, `Esc` zavře překryv.
9. **Kamera** (tažení, Shift + tažení / pravé tlačítko = posun, kolečko = zoom ke kurzoru, posuvníky) a **animované přechody mezi pohledy** zůstávají. Scéna nesmí „dýchat" při otáčení.
10. Texty česky s diakritikou, věcně.

## 5. Čeho se vyvarovat
- Překrývání klíčových částí scény panely (fronta na schodech a výdej musí zůstat vidět při výchozím pohledu s panelem otevřeným; scéna se při otevření panelu **posune/přepočítá**, ne jen zakryje).
- HUD, který zakrývá popisky scény. Popisky scény mají vlastní kolizní kontrolu v `spatial_scene.js`; nesmí se kolidovat s HUD (rezervuj okraje, případně předej kameře „safe area").
- Vícenásobné vnořené scrollování, modální dialogy pro běžné ovládání, drobné ovládací prvky pod 44 px.
- Přidávání funkcí mimo rozvržení. Nové knihovny.
- Generický dashboardový vzhled (dlaždice všude, gradienty). Drž se tokenů a neutrálního technicko-editorského směru z `viz/REDESIGN.md`.

## 6. Postup práce
0. **Skilly (pokud jsou dostupné).** Na začátku načti `frontend-design:frontend-design` (volba rozvržení a hierarchie). Po kroku 2 (wireframe) spusť `design:design-critique` nad „před" snímky a nad svým návrhem. Na konci spusť `design:accessibility-review` (kontrast, klávesnice, cíle dotyku, ARIA tabs) a opravené nálezy zapiš do reportu. Skilly jen pomáhají s návrhem a kontrolou. Nepřepisují omezení z této specifikace.
1. **Audit stavu (jen čtení).** Přečti `viz/menza-3d-template.html` (HTML, CSS, JS), `viz/REDESIGN.md`, `viz/qa_browser.cjs`, `viz/test_spatial_ui.cjs`. Zmapuj, které části DOM se přesouvají a které JS funkce na nich závisí (`syncView`, `syncPresentation`, `restore`, `save`, `resize`). Pořiď „před" snímky pomocí `viz/qa_views.cjs` a `viz/qa_browser.cjs` do `viz/qa/rozvrh-pred/`.
2. **Wireframe a návrh.** Nakresli ASCII wireframe pro 1100 × 700, 736 × 900, 390 × 800 a 320 × 640. Popiš stavy panelu (otevřený / sbalený / překryv) a co se ukládá. Shrň to do deseti řádků. Pokud se zásadně liší od sekce 3, zeptej se; jinak pokračuj.
3. **Implementace po krocích**, každý končí regenerací a testy:
   a. kostra `app-shell` (grid: scéna / dock / panel) a výška přes container queries; `resize()` počítá z výšky kontejneru, ne z `width*.72`;
   b. přesun přepínače pohledů a HUD přes scénu; úprava kamery o „safe area" (okraj, který zabírají panely), aby se scéna při otevřeném panelu vycentrovala do volné části;
   c. dock s přehrávačem a mini grafem front;
   d. pravý panel se záložkami (Výsledky / Scénář / Podklady), sbalení, ukládání stavu;
   e. telefon: bottom sheet se dvěma stavy a přilepený přehrávač;
   f. dolaďování mezer, kontrastu HUD, animací (150–300 ms, bez animace při `reduced-motion`).
4. **Úpravy jen ve zdrojích** (`menza-3d-template.html`, `spatial_scene.js`, případně `standalone-template.html`), pak:
   `.venv/bin/python viz/export_prubehy.py` a `.venv/bin/python viz/generate_previews.py`.
5. **Testy.** Uprav existující testy podle nového DOM (nepřepisuj jejich smysl) a doplň:
   - žádný svislý scroll dokumentu při 1100 × 700, 736 × 900, 390 × 800, 320 × 640 (`document.documentElement.scrollHeight <= innerHeight`), v obou tématech;
   - při otevřeném i sbaleném panelu je scéna ≥ 60 % plochy a přehrávač je celý v obrazovce;
   - při 320 px je dosažitelné vše (záložky, pokladny, den, přehrávač) bez horizontálního přetečení;
   - zavření/otevření panelu a přepnutí záložky klávesnicí; obnova uložené záložky a stavu panelu;
   - `node viz/test_spatial.cjs`, `node viz/test_spatial_ui.cjs`, `node viz/test_replay.cjs`, `.venv/bin/python -m unittest`, a prohlížečové `MENZA_NO_STREAMS=1 node viz/qa_browser.cjs …` (320 a 736) musí projít. Kontroly kontrastu a 44px cílů v `qa_browser.cjs` zachovej.
6. **Snímky „po"** do `viz/qa/rozvrh-po/`: 1100 × 700, 736 × 900, 390 × 800, 320 × 640 × světlý/tmavý × (panel otevřený, sbalený, záložky Výsledky/Scénář/Podklady).
7. **Report:** tabulka před/po, seznam změněných souborů, co jsi vědomě neudělal. Uveď, co jsi **nemohl ověřit** (např. skutečné chování v hostitelském chatu, který výšku kontejneru nastavuje sám).

## 7. Kritéria přijetí
- Při žádné ze čtyř velikostí se stránka **nescrolluje svisle**; scéna a přehrávač jsou vždy v obrazovce.
- Při změně pokladen, rozvrhu nebo dne vidím **změnu ve scéně i ve výsledcích zároveň**, bez scrollu.
- Živá čísla (čas, fronty, odmítnuto) jsou vidět přímo ve scéně při přehrávání.
- Panel jde sbalit a scéna se přizpůsobí; na telefonu funguje bottom sheet.
- Všechny testy projdou, fragment < 1 MB, 0 chyb JS, 0 horizontálního přetečení, žádný viditelný chybový pruh.
- Světlý i tmavý režim vypadá záměrně; ovládání je dosažitelné klávesnicí.

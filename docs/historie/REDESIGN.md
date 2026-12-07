> **Historický dokument — není zdroj pravdy.** Zachovává zadání nebo plán z doby vzniku; cesty a příkazy v něm mohou být zastaralé. Aktuální stav: [ARCHITEKTURA.md](../ARCHITEKTURA.md), [PRACOVNI_POSTUP.md](../PRACOVNI_POSTUP.md).

# Redesign vizualizace MENDELU X

> **Stav k 10. 11. 2026:** udržovaná je pouze 3D verze (viz `README.md`, `PLAN_3D_MENZA.md`). Zmínky o 2D níže jsou historické. Postup vznikl ještě před doplněním architektonického okolí (`campus_scene.js`), počty stavů a velikosti zde odpovídají tehdejšímu stavu.

## Směr

- **A — technicko-editorský:** velká scéna, neutrální povrchy, čitelné hodnoty,
  soustředěná datová barva, úsporné ovládání.
- **B — provozní panel:** výraznější stavové bloky, silnější oddělení panelů,
  hustší sada ukazatelů.

Zvolen A, v souladu s doporučením zadání. Prioritu má porozumění toku lidí.
Barevnost slouží stavům osob; prostor a typografie oddělují ostatní informace.
Ověřitelné simulované hodnoty zůstávají oddělené od ilustračního prostorového zobrazení.

## Audit před úpravou

Odkazy níže míří na uložené původní zdroje. Skutečné snímky generovaných obalů
jsou v `qa/pred/`: 320, 480, 736, 1100 px, obě témata; 3D výdejna, schody a 2D.
Prohlížečový obal přidává 16 px okraj, takže při viewportu 320 px má fragment 288 px.

| Nález | Zdroj před úpravou | Dopad |
|---|---|---|
| Čtyři velká nastavení před hlavní scénou | `qa/pred/menza-3d-template.html:25` | Scéna ztrácí prioritu |
| Průměr a P95 až v drobném řádku pod přehrávačem | `qa/pred/menza-3d-template.html:37` | Výsledek je obtížně rozpoznatelný |
| Metriky a hlavička používají téměř stejnou typografickou váhu | `qa/pred/menza-3d-template.html:23` | Chybí hierarchie |
| Výchozí pole bez společných tokenů | `qa/pred/menza-3d-template.html:2` | Nekonzistentní odstupy a velikosti |
| Kamera počítá obalové kvádry s velkou rezervou | `qa/pred/spatial_scene.js:105` | Na telefonu vznikají prázdné okraje |
| Podlahy a stěny odlišuje jen malá tonální změna | `qa/pred/spatial_scene.js:129` | Nízká čitelnost v tmavém tématu |
| Popisky mají jen lokální posun dolů, žádnou vodicí čáru | `qa/pred/spatial_scene.js:275` | Nejasná vazba na objekty a riziko kolizí |
| 2D vstup a odchod jsou v prostoru mezi sekcemi | `qa/pred/menza-floorplan-template.html:118` | Slabá návaznost a kolize s pokladnami |
| 2D stanoviště mají téměř totožné značky | `qa/pred/menza-floorplan-template.html:111` | Výdej a platba se obtížně rozlišují |
| Graf front má jen globální legendu a nemá detail hodnoty | `qa/pred/menza-floorplan-template.html:133` | Obtížnější odečítání a přístupnost |

Původní ovládání používá skutečné `<button>`, `<select>` a `<input>` uvnitř
iframe; jejich absence v HTML vnějšího obalu není závada sémantiky fragmentu.

## Rozhodnutí o metrikách

Čáry 3 a 5 **minut** patří k čekání, nikoli do grafu počtu **osob** ve frontě.
Civilní hodiny i otevírací doba zůstávají zachované; relativní mm:ss bude
označeno jako čas od otevření, nikoli jako skutečná minuta probíhající výuky.

## Ověření a výsledky

Hotové náhledy:

- [Prostorová simulace](menza-3d-preview.html)
- [2D schéma a graf front](menza-2d-preview.html)

### Před / po

| Oblast | Před | Po |
|---|---|---|
| Hierarchie | Nastavení nad scénou, čísla v drobných řádcích | Scéna a přehrávání, metriky, scénář, rozbalitelné podklady |
| Vizuální jazyk | Nesjednocené mezery a formuláře | Společné tokeny, systémové písmo, pět typografických velikostí, neutrální povrchy |
| Pokladny a rozvrh | Dva selecty | Tlačítkové skupiny s viditelnou volbou a skutečnou klikací plochou celé buňky |
| Metriky | Průměr/P95 v textu | Čitelné karty, jednotky, cíl vyjádřený také textem; oddělení celého běhu a aktuálního času |
| 2D tok | Volně položené popisky a nejasné přechody | Čtyři očíslované oblasti, pevné kotvy popisků, směrové šipky, rozlišení pultu a terminálu |
| 3D telefon | Rezerva nad prázdným obalovým kvádrem, vysoký prázdný pás | Kamera přizpůsobená sledovanému obsahu a kratší výřez na telefonu |
| Tmavá scéna | Slabě rozlišené plochy | Odlišené podlahy, hrany stupňů, stíny zařízení, výraznější značky osob |
| Popisky 3D | Volné obdélníky, jednoduchý posun | Vodicí čára a kotevní bod, hledání nekolidující polohy, omezení na tři popisky v malém výřezu |
| Stavy osob | Převážně barva | Kruh / čtverec / trojúhelník / kosočtverec; prázdný střed pro právě obsluhované |
| Graf front | Samostatná legenda, bez odečtu při ukázání | Přímé popisky s vodítky, slabší mřížka, detail pod grafem při pohybu a dotyku |
| Pohyb | Skok mezi pohledy | Přechod kamery a hodnot 240 ms, omezení pohybu podle uživatelské preference |
| Offline náhled | Tři požadavky na CDN při otevření | Nula externích požadavků |

Srovnávací snímky ze skutečného prohlížeče:

| Pohled | Před | Po |
|---|---|---|
| Celý 3D náhled, 736 px, tmavý | [před](qa/pred/3d-entrance-736-dark-page.png) | [po](qa/po/3d-entrance-736-dark-page.png) |
| Schody, 320 px, tmavý | [před](qa/pred/3d-entrance-320-dark.png) | [po](qa/po/3d-entrance-320-dark.png) |
| Výdejna, 736 px, světlý | [před](qa/pred/3d-detail-736-light.png) | [po](qa/po/3d-detail-736-light.png) |
| Celý 2D náhled, 736 px, světlý | [před](qa/pred/2d-scene-736-light-page.png) | [po](qa/po/2d-scene-736-light-page.png) |
| 2D schéma, 320 px, světlý | [před](qa/pred/2d-scene-320-light.png) | [po](qa/po/2d-scene-320-light.png) |

Adresáře obsahují všechny čtyři šířky × obě témata × tři pohledy, navíc celé
stránky. Výchozí volby jsou zachované: 3D má 2 pokladny a čas 11:24, 2D má
3 pokladny a čas 11:20. Rozdílná čísla mezi těmito dvěma výchozími pohledy tedy
nejsou důsledkem redesignu. Pro srovnání je nutné nastavit stejný scénář i čas.

### Tokeny a pohyb

Tokeny jsou na začátku obou šablon. `--mx-bg`, `--mx-ink`, `--mx-muted`,
`--mx-border`, `--mx-surface`, `--mx-scene` oddělují povrchy a text.
`--mx-series-1…4` navazují na hostitelské série; `--mx-wait`, `--mx-line`,
`--mx-cash`, `--mx-lost`, `--mx-done` popisují jejich použití. Při čtení
průhledných barev se zohledňuje barva podkladu. Jas se případně upraví pro
kontrast; význam se opírá i o tvar a text.

Mezery odpovídají 4/8/12/16/24 px při základním písmu 14 px a škálují s hostem.
Typografie má pět velikostí: 12/14/16/24/28 px při tomto základu. Rádiusy jsou
8 a 12 px; trvání 180/240 ms, easing `cubic-bezier(.2,.7,.2,1)`.
Číselné přechody a kamera používají 240 ms. Při `prefers-reduced-motion`
se dekorativní přechody vypnou; vlastní přehrávání zůstává dostupné.
Posuny osob po zaplacení používají mírně oddělené dráhy, aby se značky neslévaly.

### Kontroly funkčnosti a shody dat

| Kontrola | Výsledek |
|---|---|
| `.venv/bin/python -m unittest -v` | 24 testů prošlo, soubor testů nebyl upraven |
| `node viz/test_replay.cjs` | 672 stavů, přehrávání, přepínání, časová osa a obnova voleb |
| `node viz/test_spatial_ui.cjs` | 480 stavů UI, přehrávání/pauza/restart, opožděná potvrzení widgetState a kamera |
| `node viz/test_spatial.cjs` | 240 stavů, bilance a FIFO; 168 projekcí včetně pohybu kamery bez kolizí popisků |
| Prohlížeč | 16 kombinací: 320/480/736/1100 px × světlý/tmavý × 2D/3D; bez chyb JS a horizontálního přetečení |
| Ovládání v prohlížeči | Volba scénáře klávesnicí, play/pauza, posuvník, páteční zavření, změna tématu, reduced motion, obnova uloženého stavu po reloadu |
| Simulace, konfigurace a výsledky | Kontrolní součty 7 chráněných souborů jsou shodné s výchozím stavem |
| Data vizualizace | Všech 48 průběhů a jejich metriky mají stejný SHA-256 normalizovaného JSON |
| Maxima front v kartách | Odvozena z událostí; všech 48 variant porovnáno s plnou přesností SimPy bez rozdílu |
| Velikost fragmentů | 3D 781 678 B; 2D 763 543 B; oba pod 1 MB |

Při obnově stavu se ověřuje přesná shoda uloženého `cas_min`. Hodnota nativního
posuvníku navíc respektuje původní krok 0,05 min; test proto připouští jeho
zaokrouhlení. Data ani tento krok se neměnily.

### Audit přístupnosti

Prahy vycházejí z [WCAG 2.1 – kontrast textu](https://www.w3.org/WAI/WCAG21/Understanding/contrast-minimum.html)
a [kontrastu netextových prvků](https://www.w3.org/WAI/WCAG21/Understanding/non-text-contrast.html).
Požadavek zadání na cíle 44 × 44 px odpovídá ve WCAG 2.1 kritériu
[2.5.5 na úrovni AAA](https://www.w3.org/WAI/WCAG21/Understanding/target-size.html);
byl kontrolován navíc k uvedeným bodům AA.

| Bod | Kontrola / oprava |
|---|---|
| Text, 1.4.3 | Nejnižší naměřený kontrast kontrolovaných textů 4,89 : 1 |
| Datové značky, 1.4.11 | Nejnižší kontrast kontrolovaných sérií proti scéně a reprezentativnímu stupni 3,55 : 1 |
| Použití barvy, 1.4.1 | Tvary, plný/prázdný střed, texty; graf navíc plná/přerušovaná čára |
| Klávesnice, 2.1.1 | Nativní tlačítka, pole, checkbox a range; alternativou myši a dotyku v grafu je posuvník |
| Viditelný fokus, 2.4.7 | Kontrastní obrys 2 px, ověřen po aktivaci tlačítka klávesnicí |
| Přizpůsobení, 1.4.10 | Bez vodorovného přetečení na všech čtyřech šířkách, včetně 288px obsahu při viewportu 320 px |
| Jméno a role, 4.1.2 | Tlačítka mají `aria-pressed`, skupiny popisek, pole odpovídající label; jazyk fragmentu je `cs` |
| Textové alternativy, 1.1.1 | Canvas a SVG mají shrnutí; počty i stavy jsou také textově přístupné |
| Stavové zprávy, 4.1.3 | `aria-live` jen při změně scénáře, pozastavení či změně času; ne každý animační snímek |
| Velikost cílů | Všechny viditelné ovládací cíle minimálně 44 × 44 px; checkbox přes celou obsluhující label |
| Omezení pohybu | Přepnutí preference za běhu ověřeno, přehrávání funguje i při omezeném pohybu |

Po první kontrole byly rozšířeny skutečné klikací plochy čísel pokladen,
které měly jen 27–30 px navzdory větší vizuální buňce. Po opravě všechny prošly.
Kontrola barvocitu zahrnuje [deuteranopii](qa/po/3d-detail-736-deuteranopia.png)
a [protanopii](qa/po/3d-detail-736-protanopia.png) emulované prohlížečem.
Audit se vztahuje k uvedeným bodům a Chrome; samostatný test NVDA/VoiceOver neproběhl.
Podrobná měření jsou v [browser-report.json](qa/po/browser-report.json).

### Postup po vrstvách

1. Tokeny a typografie: regenerace, kontroly obou přehrávačů.
2. Ovládání a metriky: regenerace, kontroly přehrávačů, skutečné náhledy
   736 px v obou tématech (`qa/vrstva-b/`).
3. 2D scéna a graf: regenerace, kontrola 672 stavů.
4. 3D scéna: regenerace, prostorové a UI testy, snímky 320 px v obou tématech
   (`qa/vrstva-d/`).
5. Pohyb: přechody kamery, čísel a osob; ověření omezeného pohybu.
6. Přístupnost: kontrast, skutečné klikací plochy, klávesnice, obnova stavu;
   finální matice a snímky `qa/po/`.

### Změněné soubory

- `menza-3d-template.html`: tokeny, hierarchie, ovládání, metriky, kontrast a kamera.
- `menza-floorplan-template.html`: stejný vizuální jazyk, 2D rozložení, graf a detail hodnot.
- `spatial_scene.js`: výřez, plochy, hrany, značky, vodítka, kolize a interpolace kamery.
- `test_spatial.cjs`: doplněna implementace `stroke()` v kreslicí testovací náhradě
  a kontroly kolizí v průběhu animace.
- `test_spatial_ui.cjs`: doplněno `stroke()` v náhradě canvas kontextu; původní
  kontrolované interakce zůstaly zachované. Nebylo potřeba měnit ID ovládání.
- `qa_browser.cjs`: nový prohlížečový audit a reprodukovatelné screenshoty.
- `generate_previews.py`: nový generátor offline náhledových obalů.
- `REDESIGN.md`, snímky a měření v `qa/`: tento report a důkazy kontroly.
- `menza.html`, `menza-3d.html` a tři `*-preview.html`: pouze znovu vygenerované výstupy.

### Co zůstalo záměrně beze změny

- `projekt_menza.py`, `konfigurace.json`, `export_prubehy.py`, `replay_data.js`,
  modelové testy a statistické výsledky. Redesign nemění obsluhu ani časy událostí.
- Půdorys a význam prostorových předpokladů; vizualizace není novým měřením budovy.
- Otevírací doba Po–Čt/Pá a předpoklad dokončení obsluhy přijatých osob.
- Nevyužívaná historická šablona `menza-template.html`.
- Do grafu počtu lidí nebyly vloženy minuty 3/5. Cíl je textově vyjádřen u čekání.
- Není přidána běhová knihovna, webfont ani síťové načítání. Standardní původní
  obal obsahoval tři CDN skripty, proto vznikl malý pomocný **generátor**:
  odstraní nepoužité externí skripty v paměti ještě před zápisem náhledu.
  Nejde o ruční editaci generovaných HTML ani úpravu exportéru dat.

### Obnovení náhledů a kontrol

```sh
.venv/bin/python viz/export_prubehy.py
.venv/bin/python viz/generate_previews.py
node viz/test_replay.cjs
node viz/test_spatial.cjs
node viz/test_spatial_ui.cjs
.venv/bin/python -m unittest -v
node viz/qa_browser.cjs po
```

Obal poskytuje lokálně dostupný `visualize/.../scripts/render.py`; jeho cestu
lze změnit přes `MENZA_VISUALIZE_RENDERER`. QA používá již přítomný Puppeteer
a Chrome, nikoli nově instalované závislosti projektu. Cesty lze nastavit
přes `MENZA_PUPPETEER` a `MENZA_CHROME`. Hotové náhledy jsou samostatné offline
HTML se sandbox iframe a ukládáním stavu.

## Navazující změna modelu: samostatná stanoviště (10. 11. 2026)

Po dokončení původního redesignu byl podle upřesnění uživatele rozšířen i
statistický model: samostatné tácy, pět nezaměnitelných jídel, volitelný salát
a pití. Přepínač 1–4 míst na tácy vybírá 192 předpočítaných průběhů místo
původních 48. Časy jsou sdílené mezi variantami pokladen a zabalené pomocí
gzip/base64; rozbalení je lokální bez síťových závislostí. Původní tvrzení
o neměnnosti modelu se vztahuje pouze k samotnému vizuálnímu redesignu.

Návštěvnost současně vychází z doložené populace a výslovně označených odhadů,
časů bloků podle uživatele a fronty od 10:55. Nová validace zahrnuje
jednotlivé zdroje, samostatné fronty, obsluhu až od 11:00 a uložení volby táců.

Ověření nové verze: 36 testů Pythonu, M/M/1, M/M/2 a M/M/4 v toleranci,
1 860 hlavních běhů se zachováním počtu osob a součtem pěti složek čekání.
Kontroly přehrávače pokrývají 3 456 stavů 2D, 1 920 prostorových stavů a
2 688 stavů UI 3D. Testy byly přizpůsobeny novému formátu událostí,
asynchronnímu rozbalení, samostatným kapacitám a přepínači počtu míst na tácy.

`qa/stanoviste_final/browser-report.json`: 16 kombinací šířek
320/480/736/1100 px, dvou témat a dvou pohledů bez chyb JavaScriptu,
externích požadavků a vodorovného přetečení. Ověřeny kontrasty, cíle 44 px,
klávesnice, přehrání/pauza, přechod přes zavření, změna tématu a obnovení volby
počtu táců. Při vizuální kontrole byla odstraněna kolize popisků mezi řadami
jídel v úzkém 2D pohledu; finální snímky zahrnují i dvě místa na tácy.

## Přestavba rozvržení: aplikace místo dlouhé stránky (10. 11. 2026)

Zadání: `PROMPT_LAYOUT.md`. Mění se jen **umístění, seskupení a chování** prvků; simulace,
data, hodnoty metrik a statistické výsledky ne (kontrolní součty chráněných souborů shodné).
Snímky: `qa/rozvrh-pred/` (původní jednosloupcová stránka), `qa/rozvrh-po/` (nové rozvržení,
4 velikosti × světlý/tmavý × panel otevřený/sbalený × tři záložky), `qa/rozvrh-po/layout-report.json`.

### Návrh (wireframy)

```
1100 × 700  (kontejner ≥ 900 px, panel pevný, sbalitelný)
┌──────────────────────────────────────────────────┬───────────────┐
│ [X] Výdejna X     [Budova|Schody|Výdejna|Řez|Shora]│ Výsledky│Scénář│Podkl.│
│ ILUSTRAČNÍ PARAMETRY — nejsou naměřená data      │ Průměr P95 Odm. (mimo Výsl.)│
│ ┌HUD──────────────────────────────┐              ├───────────────┤
│ │Čas 10:55 Tácy 0 Schody 0 K plat.│  SCÉNA       │ karty 2 × 3   │
│ └─────────────────────────────────┘ (celá výška) │ rozpad čekání │
│ [legenda]                                     [›]│ (scroll jen   │
├──────────────────────────────────────────────────┤  uvnitř panelu)│
│ ▶ 10:55:00 ┌ mini graf front ┐ [3 min/s ▾]       │               │
│            └ časová osa ━━●━━┘                   │               │
└──────────────────────────────────────────────────┴───────────────┘
736 × 900  (600–900 px)         390 × 800 / 320 × 640  (< 600 px)
scéna přes celou šířku;          ┌────────────────────┐ scéna ~72–79 %
panel = překryv zprava (dialog,  │ Výdejna X + štítek │
Esc zavře), scéna se vystředí    │ [Budova Schody …]  │
do volné části                   │        SCÉNA       │
                                 │ HUD (dole)         │
                                 ├────────────────────┤
                                 │ ▶ čas  fáze        │ přilepený přehrávač
                                 │ ━━●━━━━━ [3 min/s] │
                                 ├────────────────────┤
                                 │ Průměr P95 Odm. [▴]│ sheet sbalený (64 px)
                                 └────────────────────┘ rozbalený: záložky, 46 % výšky
```

Deset řádků:

1. Kořen `#menza-spatial` je kontejner (`container: mx/size`); rozvržení řídí container queries, ne okno.
2. Výška: v chatu `clamp(520px, 78vh, 820px)` (hostitel může přepsat `--mx-height`), samostatně `100dvh`.
3. `.mx-app` je mřížka scéna / dock / panel; režim (`docked`, `overlay`, `sheet`) čte JS z CSS proměnné `--mx-mode`, prahy tedy nejsou ve dvou kopiích.
4. Scéna vyplní plochu; přepínač pohledů, štítek, HUD a legenda jsou překryvy s poloprůhledným pozadím.
5. Kamera dostává „bezpečnou oblast" (horní lišta, spodní HUD, překryvný panel); obsah se vystředí do volné části, popisky mají rezervované obdélníky.
6. Dock (přehrávač) je vždy v obrazovce; mini graf front sdílí osu s časovou osou a zobrazí se od šířky docku 680 px.
7. Panel: záložky Výsledky / Scénář / Podklady (ARIA tabs, šipky, Home, End), tlačítko na hraně panelu, `overscroll-behavior: contain`.
8. Klíčové výsledky (průměr, P95, odmítnuto) jsou vidět vždy mimo záložku Výsledky, takže změnu scénáře vidět ve scéně i ve výsledcích bez scrollu.
9. Telefon: panel je spodní list o dvou stavech; rozbalený zmenší scénu (přepočítá se) a skryje pohledy a HUD, štítek zůstává.
10. Do `widgetState` přibylo zpětně kompatibilní `privateContent.ui = {tab, panel}` (verze zůstává 4; `panel: null` = výchozí podle režimu).

### Před / po

| Měření | Před | Po |
|---|---|---|
| Výška dokumentu 1100 / 736 / 320 px (světlý) | 2112 / 2022 / 2542 px | = výška okna (700 / 900 / 640), bez svislého scrollu |
| Scéna a přehrávač současně v obrazovce | ne | ano, ve všech stavech |
| Podíl scény, panel otevřený / sbalený (1100 × 700) | n/a | 61,4 % / 87,7 % plochy okna |
| Podíl scény, 736 × 900 (překryv) | n/a | 90,4 % |
| Podíl scény, telefon sbalený (390 × 800 / 320 × 640) | n/a | 79,2 % / 71,9 % |
| Podíl scény, telefon rozbalený | n/a | 41,2 % / 35,9 % (list má 46 % výšky) |
| Změna pokladen → výsledek | až po scrollu | klíčová čísla v panelu, scéna a HUD zároveň |
| Velikost fragmentu | 637 501 B | 659 829 B |

### Testy

| Kontrola | Výsledek |
|---|---|
| `node viz/test_spatial_ui.cjs` | OK; doplněny záložky, klávesy, panel, Esc v překryvu, obnova a zpětná kompatibilita `ui`, bezpečná oblast kamery |
| `node viz/test_spatial.cjs` | OK; doplněna kontrola, že popisky zůstanou ve volné části a mimo rezervy |
| `node viz/test_replay.cjs`, `.venv/bin/python -m unittest` | OK (36 testů), beze změny |
| `MENZA_NO_STREAMS=1 node viz/qa_browser.cjs` | 320, 480, 736, 1100 px × 2 témata: 0 chyb JS, 0 přetečení; kontrast a 44px cíle se nově ověřují ve všech třech záložkách |
| `node viz/qa_layout.cjs rozvrh-po` (nový) | 4 velikosti × 2 témata: žádný svislý ani vodorovný scroll, podíl scény, přehrávač v obrazovce, dosažitelnost všech ovladačů (včetně pokladen, dne a přehrávače při 320 px), pořadí Tab, klávesnice, Esc, obnova panelu a záložky po reloadu |

### Změněné soubory

`menza-3d-template.html` (rozvržení, CSS, JS), `spatial_scene.js` (bezpečná oblast, rezervy popisků),
`standalone-template.html` (bez okrajů, chybový pruh jako překryv), `test_spatial_ui.cjs`,
`test_spatial.cjs`, `qa_browser.cjs` (ovládání v záložkách), `qa_layout.cjs` (nový), tento soubor.
Generované `menza-3d.html` a `*-preview.html` jsou jen znovu vygenerované.

### Vědomě neuděláno

- **Dotyková gesta na scéně** (jeden prst otáčí, dva přibližují). Hrozí kolize s posunem stránky hostitele; kamera na dotyku zůstává na posuvnících v záložce Podklady.
- Přepínač pohledů na telefonu je posuvná řada, ne menu „Pohled ▾".
- Mini graf není ovladač (neposouvá čas); posun času zůstává na časové ose.
- Popisek „MENDELU · simulace provozu" je jen pro čtečky v nadpisu; vizuálně byl odstraněn.
- Rozbalený list na telefonu nesplňuje „scéna ≥ 60 %"; scéna se zmenší na 36–41 %, přepočítá se a zůstane viditelná.

### Neověřeno

- Skutečné chování v hostitelském chatu: výšku kontejneru tam nastavuje hostitel. Pokud hostitel výšku iframe odvozuje z obsahu a zároveň ji používá pro `vh`, hodnota `78vh` může klesnout na spodní mez 520 px. Rezerva 92 px vpravo nahoře (ovládání hostitele) je převzata z původní šablony, ne měřená.
- Čtečky obrazovky (NVDA, VoiceOver): ARIA tabs a role panelu (`complementary` / `dialog`) jsou ověřeny jen strukturou a klávesnicí.
- Safari a Firefox: použity container queries a `cqh`/`cqw`; ověřeno pouze v Chrome.

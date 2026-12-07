> **Historický dokument — není zdroj pravdy.** Zachovává zadání nebo plán z doby vzniku; cesty a příkazy v něm mohou být zastaralé. Aktuální stav: [ARCHITEKTURA.md](../ARCHITEKTURA.md), [PRACOVNI_POSTUP.md](../PRACOVNI_POSTUP.md).

# Plán dalšího rozvoje 3D menzy MENDELU X

Stav k 10. 11. 2026. Předávací poznámky pro pokračování po přerušení práce.

## Aktualizace: dokončeno po přerušení

- Samostatný náhled se vykresluje; prohlížečový test (Chromium, 320 a 736 px, obě témata,
  bez `DecompressionStream` a `MessageChannel`) projde bez chyb JS a přetečení.
  Snímky: `viz/qa/budova-x/`, `viz/qa/budova-x-mobil/`. Přímo v otevřeném tabu uživatele
  to ověřeno není.
- Opraveno: viditelný pruh „Simulaci se nepodařilo spustit: ResizeObserver loop…“.
  Šlo o neškodné upozornění prohlížeče hlášené jako chyba (`standalone_state.js`).
  `qa_browser.cjs` nově kontroluje, že pruh není vidět.
- `test_spatial.cjs` nově načítá `campus_scene.js`, ověřuje geometrii a díly okolí
  a projekce režimů Budova X a Menza v řezu (kolize popisků, obě témata, 320/736 px,
  přechody kamery). Ověřeno záměrným rozbitím.
- Obnova uložených voleb: starý pohled „celá jídelna“ (verze 1–2) se převede na řez s okolím;
  pokryto v `test_spatial_ui.cjs`.
- README přepsáno na jedinou 3D verzi, `viz/REDESIGN.md` označeno jako historické.
- Otevřené (kosmetika): úzký záběr budovy při 320 px je malý a popisky těsné;
  proporce fasády a lamel podle fotografií nebyly laděny; výkon na slabším zařízení neměřen.


## Co chce uživatel

Udržovat už jen **3D vizualizaci**, která bude zasazená do skutečné budovy X
a jejího okolí. Má působit jako pěkný prostorový model skutečného místa a zároveň
umožnit sledovat simulaci uvnitř. Historickou 2D verzi dále nerozvíjet;
její soubory zatím nemažeme.

Před tím uživatel hlásil, že hotový 3D náhled zůstává úplně prázdný. Nestačí
mu znovu poslat stejný odkaz: je nutné dokončit ověření opraveného náhledu.

## Zamýšlený výsledek

- **Budova X:** celkový pohled na organický obvod patra, prosklené přízemí,
  dřevěné svislé lamely, vstup a přiměřené okolí.
- **Menza v řezu:** stejná budova s odkrytou střechou a přední fasádou;
  uvnitř jsou jídelna, výdej, pokladny a lidé ze simulace.
- Zachovat přiblížení **Schody a fronta**, **Výdejna** a pohled **Shora**.
- Dodat materiály, stíny, terén, pěší předprostor a zeleň. Jejich podrobnosti
  bez podkladů označit jako přibližnou rekonstrukci.
- Zachovat přehrávání, pauzu, časovou osu, kameru, světlý/tmavý režim,
  mobilní zobrazení a uložení nastavení.
- Architektonická vrstva nesmí měnit časy, kapacity ani statistické výsledky SimPy.

## Podklady a jejich přesnost

1. [Mapa MENDELU](https://mm.mendelu.cz/mapwidget?selectedBuilding=465899&selectedFloor=479934&selectedPlace=479958).
   Geometrie podlaží je v `data/mendelu_x_floorplan.json`.
   Budova 465899, podlaží 479934, výdejna 479958, jídelna 479961,
   vstupní schodiště 479935 a předsíň 479936. Mapový obvod podlaží má ID 480060.
2. Výkres gastrotechnologie 101 a stavební podklady jsou popsány v
   [data/PODKLADY_MENDELU_X.md](data/PODKLADY_MENDELU_X.md).
   Jde o projektovou dokumentaci, nikoli ověřené zaměření současného provozu.
3. Uživatel dodal fotografie exteriéru i interiéru: skleněné přízemí,
   organické patro s dřevěnými lamelami, zelené gastroostrůvky,
   šedá podlaha, oranžové a zelené židle, sloupy a velká okna.
4. [Arch.Design – pavilony M a X](https://www.archdesign.cz/projekty/skolstvi/mendlova-univerzita-brne-biotechnologicky-pavilon-m-x/)
   uvádí realizaci 2011–2013 a koncepci Atelieru Chlup.
5. [OKF – konstrukce a opláštění](https://www.okf.cz/projekty/obcanske-stavby/mendelova-univerzita-x-m-q-z/)
   výslovně uvádí dřevěné vertikální lamely pavilonu X.

Obvod patra a polohy místností lze opřít o mapu. Přesné výšky, přízemí,
rozteč lamel, střešní detaily, sklon okolního terénu, stromy a cesty zatím
nejsou zaměřené. Model proto neprezentovat jako přesný digitální dvojník.

## Co už je rozpracované v souborech

**Pozor: poslední architektonická úprava je vygenerovaná, ale dosud není
vizuálně zkontrolovaná ani otestovaná. Neoznačovat ji za dokončenou.**

| Soubor | Aktuální změna |
|---|---|
| `viz/campus_scene.js` | Nová prezentační vrstva: terén, cesty, zeleň, přízemí, fasáda, lamely, střecha, lavičky a orientační pylon. |
| `viz/spatial_scene.js` | Rozšířený záběr kamery; vykreslení okolí a pláště; řez skrývá přední část fasády; v zavřeném exteriéru se osoby nekreslí. |
| `viz/menza-3d-template.html` | Tlačítko Budova X, Menza v řezu, materiálové barvy a popis přesnosti; výchozí pohled je řez s okolím; uložená kamera má verzi 3. |
| `viz/export_prubehy.py` | Projekce mapových tvarů, zjednodušený obvod, místnosti zázemí a vložení architektonické vrstvy. Generuje už pouze 3D. |
| `viz/generate_previews.py` | Generuje pouze 3D náhled a jeho alias; samostatná stránka bez iframe, data rozbalí Python. |
| `viz/standalone-template.html` | Nová přímá offline stránka s viditelným hlášením chyby. |
| `viz/standalone_state.js` | Lokální uložení voleb bez komunikace s rodičovským rámcem. |
| `viz/qa_browser.cjs` | Začal přechod na kontrolu pouze 3D, včetně nových pohledů. Je třeba dokončit a spustit. |

Poslední export doběhl úspěšně: **192 průběhů**, fragment `menza-3d.html`
má **631 267 B**. Samostatný náhled je větší, protože obsahuje rozbalená data;
limit pod 1 MB platí pro fragment v chatu.

Generované HTML neupravovat ručně. Upravit zdroje a znovu spustit generátory.

## Oprava prázdného náhledu

Původní náhled vkládal celou aplikaci přes `iframe` a `srcdoc` a rozbaloval gzip
v prohlížeči. Nový samostatný náhled obsahuje aplikaci přímo v dokumentu
a už rozbalená data. Zachovává offline provoz, omezení síťových požadavků
a ukládání nastavení. Případná chyba JavaScriptu má viditelné hlášení.

Před přidáním architektonického okolí prošly čtyři kontroly nového přímého
náhledu v Chromium při šířce 736 px, ve dvou tématech a dvou tehdejších verzích.
Test úmyslně vypnul `DecompressionStream` i `MessageChannel`; přehrávání a
obnova nastavení fungovaly. Report: `viz/qa/standalone/browser-report.json`.
Byla ověřena také přesná shoda dat původního fragmentu a samostatné stránky.

To ještě nedokazuje příčinu prázdné stránky v uživatelově prohlížeči.
Přímá kontrola jeho místního souboru nástrojem CUA skončila hláškou
`Blocked browser navigation by Browser Use URL policy`. CUA část byla uzavřena.
Při pokračování nepředstírat, že byla oprava ověřena přímo v jeho otevřeném tabu.

## Další postup podle priority

1. **Zkontrolovat aktuální náhled a opravit případné chyby.** Ověřit viditelný
   model, funkční přehrávání a rozbalení celé aplikace bez iframe.
2. **Posoudit skutečný vzhled nového okolí.** Pořídit snímky Budova X,
   Menza v řezu, Schody a fronta, Výdejna a Shora; prohlédnout alespoň mobil
   320 px a desktop 736 px v obou tématech.
3. Doladit proporce fasády, sklo, lamely a návaznost schodů na terén podle
   fotografií. Ověřit, že řez neukrývá lidi, pulty ani schodiště, že střecha
   funguje v celkovém pohledu a že popisky nekolidují.
4. Zkontrolovat výkon po přidání geometrie. Prostředí nesmí způsobovat
   trhané přehrávání. Podle potřeby zjednodušit vzdálené detaily.
5. Upravit prostorové testy pro `campus_scene.js` a nové režimy kamery.
   Samotné `require('./spatial_scene.js')` v testu novou globální vrstvu
   automaticky nenačte; je nutné ji zahrnout, jinak testy okolí neprověřují.
6. Ověřit obnovení starých voleb kamery. Uložený starší pohled může překrýt
   nový výchozí řez; tlačítka musí vždy umožnit přechod do nových režimů.
7. Dokončit přechod dokumentace na jedinou udržovanou 3D verzi. Aktualizovat
   README, `viz/REDESIGN.md` a podklady; 2D označit jako historické.
8. Předat jediný jasný odkaz na hotový 3D náhled. Pokud je už otevřený starý
   soubor, upozornit na obnovení stránky. Šablona není uživatelský náhled.

## Příkazy pro pokračování

Pracovní adresář: `/Users/mch/skola/sem3/MS/projekt`.
Používat Python z `.venv`, systémový Python nemá SimPy.

```bash
.venv/bin/python viz/export_prubehy.py
.venv/bin/python viz/generate_previews.py
node viz/test_spatial.cjs
node viz/test_spatial_ui.cjs
MENZA_NO_STREAMS=1 node viz/qa_browser.cjs budova-x 736
node viz/qa_browser.cjs budova-x-mobil 320
```

Testy je třeba nejdřív přizpůsobit novým režimům. Prohlížečový test používá
lokální Puppeteer a Chromium, cesty lze nastavit přes `MENZA_PUPPETEER`
a `MENZA_CHROME`. Jeho spuštění může vyžadovat oprávnění mimo sandbox.

Hlavní náhled: [viz/menza-3d-preview.html](viz/menza-3d-preview.html).
Alias stejného náhledu: `viz/menza-preview.html`.
Zdroj vkládaný do chatu: `viz/menza-3d.html`.

## Co zachovat ze simulace

- Tok: tác → právě jedno z pěti různých jídel → volitelně salát → volitelně
  pití → společná FIFO fronta k pokladnám.
- 1–4 samostatná místa na tácy, každé s vlastní FIFO frontou; příchozí volí
  nejméně obsazené místo. Dvě fronty znamenají dvě skutečné současné obsluhy.
- Pravděpodobnost pití 1/2 a salátu 1/3, nezávislé volby podle návrhu uživatele.
- Fronta vzniká od 10:55; obsluha začíná v 11:00. Po–Čt otevřeno do 15:00,
  v pátek do 13:30. Po zavření nepřicházejí další lidé; dokončení přijatých
  osob je předpoklad modelu.
- Viditelné označení odhadů. Oblíbenost jídel, doby odběru a podíly návštěvnosti
  nejsou naměřená data. Populační rešerše je v `data/NAVSTEVNOST_MENDELU.md`.
- Statistické výsledky 62 variant × 30 opakování jsou ve `vysledky/`;
  architektonický redesign není důvod je přepočítávat.
- Před poslední architektonickou úpravou prošlo 36 testů Pythonu a ověření
  M/M/1, M/M/2, M/M/4. Nová geometrie vyžaduje vlastní vizuální kontrolu.

Při použití skillu visualize po kompaktaci znovu přečíst celý jeho `SKILL.md`.
Pokračovat od rozpracovaných souborů, nezačínat projekt znovu.

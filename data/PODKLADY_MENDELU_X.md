# Doložené podklady pro výdejnu MENDELU X

Rešerše: 10. 11. 2026. Dokumenty byly získány z veřejného profilu zadavatele.
Projektové výkresy popisují návrh; nebyla nalezena veřejná dokumentace skutečného
provedení ani aktuální provozní měření.

## Plány a jejich původ

| Podklad | Datum a obsah | Místní kopie |
|---|---|---|
| [Gastrotechnologie – Dispozice, výkres 101](https://zakazky.mendelu.cz/document_58853/1843fcaa138ea2b4a49300f042aefcec-a1i_priloha-c-7-gastrotechnologie-dispozice-pdf) | ProKitchen, 04/2022, DPS, A1, 1:50 | [PDF](podklady/gastrotechnologie-dispozice-101.pdf) · [náhled](podklady/gastrotechnologie-dispozice-101.png) |
| [Gastrotechnologie – Technická zpráva 001](https://zakazky.mendelu.cz/document_58852/8e342c23716b1d6f948061c02ae358da-a1i_priloha-c-6-gastrotechnologie-technicka-zprava-pdf) | 04/2022, popis jednotlivých výdejních úseků | [PDF](podklady/gastrotechnologie-technicka-zprava-001.pdf) |
| [Stavební projektová dokumentace – archiv](https://zakazky.mendelu.cz/document_58854/d2411e30c7ddeaf508d10ad1c6be6e62-a1i_priloha-c-8-projektova-dokumentace-zip) | MENHIR projekt, výkres 201, 08/2022: nový stav 2NP | [Půdorys 2NP](podklady/pudorys-2np-novy-stav-201.pdf) |
| [Zakázka P23V00000158](https://zakazky.mendelu.cz/contract_display_6352.html) | Vyhlášena 2023, smlouva 30. 4. 2024; uvedené plnění ukončeno v roce 2024 | Odkazy a kontrolní součty v `podklady/zdroje.json` |
| [Mapa MENDELU](https://mm.mendelu.cz/mapwidget?selectedBuilding=465899&selectedFloor=479934&selectedPlace=479958) | Obrysy výdejny a jídelny, bez provozních dat | `viz/data/mendelu_x_floorplan.json` (vizualizace) |
| [Ortofoto České republiky – ČÚZK](https://geoportal.cuzk.cz/) (WMS) | Letecký snímek okolí budovy X, staženo 11. 11. 2026; podklad terénu ve 3D scéně. Ortofoto © ČÚZK, produkt pod CC BY 4.0 (podmínky samotné služby WMS jsou nejednoznačné – před veřejným šířením ověřit) | `viz/data/ortofoto_x.jpg`, popis a kontrolní součet `ortofoto_x.json` (vizualizace) |
| Ruční anotace stromů na ortofotu (autor projektu, 3. 12. 2026) | Polohy a rozměry 15 korun stromů v pixelech `ortofoto_x.jpg`; určují stromy ve 3D scéně. Nejde o měření ani automatickou detekci. | `viz/data/stromy_x.json` (vizualizace) |
| [ZABAGED, DMR 5G, DMP 1G, DMP z korelace – ČÚZK](https://ags.cuzk.gov.cz/arcgis2/rest/services) (ArcGIS REST) | Půdorysy okolních budov, výškopis terénu a povrchu v okolí X, staženo 11. 11. 2026; z nich je odvozen 3D model okolních budov a stromů. ZABAGED, DMR 5G a DMP 1G jsou podle ČÚZK od 1. 7. 2023 otevřená data CC BY 4.0, u DMP z korelace a u samotných služeb licenci před veřejným šířením ověřit | `viz/data/`: rastry `okoli_x.npz`, půdorysy `okoli_x_zabaged.json`, popis a kontrolní součty `okoli_x.json` (vizualizace) |

## Co z podkladů plyne

Výkres 101 ukazuje podél kuchyně hlavní výdej, samostatné ostrovy se saláty
a dezerty, minutky, nápoje a podavač táců/příborů. Pokladní moduly mají označení
252 a 253: v tomto projektu jsou **dva**. Jejich počet neprokazuje aktuální počet
otevřených pracovišť. Varianty s více pokladnami jsou návrhy rozšíření, jejichž
instalace a provozní průchodnost nebyly ověřeny.

Technická zpráva popisuje samoobslužný výdej a obsluhované minutky na počkání.
Pět sekcí hlavních jídel znamená vybavení pultu, nikoli pět nezávislých serverů.
Uvedených 800 jídel je projektový parametr, ne naměřená poptávka za naše
dvouhodinové okno. 320 míst znamená sezení, nikoli kapacitu výdejní linky.

[Zpráva MENDELU o udržitelnosti 2024, str. 29](https://strategie.mendelu.cz/wcd/w-rek-okrit/zpravy-o-udrzitelnosti/zprava_o_udrzitelnosti_mendelu_2024.pdf)
potvrzuje samoobslužný provoz od září 2024, cenu podle gramáže a doplňkové bary.
[Aktuální stránka výdejny](https://skm.mendelu.cz/stravovani/stravovaci-zarizeni/28003-vydejna-jidel-v-arealu-univerzity-objekt-x)
uvádí 320 míst a provoz Po–Čt 11–15, Pá 11–13:30. Dvouhodinová simulace je
vybrané špičkové okno 11:00–13:00; nepředstavuje celou otevírací dobu.
Přehrávání umožňuje zvolit Po–Čt nebo Pá a sleduje celou otevírací dobu.
Časy ověřené 10. 11. 2026 jsou v `konfigurace.json`; po zavření se nepřijímají
nové osoby. Doběhnutí obsluhy již přijatých osob a pokračování ilustrační
intenzity pozadí od 13:00 do zavření jsou předpoklady modelu.

## Dopad na simulaci

- Výdejní zdroj představuje celou fázi výběru. Dvanáct míst je nadále předpoklad,
  nikoli počet odečtený z výkresu. Model neodlišuje objednávku minutek od bufetu.
- `payment_time` měří celý pobyt u pokladny: manipulaci s tácem, případné vážení
  a zaúčtování i platbu. Samotný dotyk kartou by tento čas podhodnotil.
- Jedna společná FIFO fronta před pokladnami je modelový předpoklad. Z výkresu
  nelze zjistit skutečnou disciplínu front a volbu jednotlivých pokladen.
- `viz/dist/menza-3d.html` začíná variantou se dvěma pokladnami. Statistické výsledky
  a původní základní varianta se třemi pokladnami zůstávají ilustrační experiment.
- Výdej, pokladny a návaznost na jídelnu jsou rozmístěny podle výkresu. Souřadnice
  jsou přibližně zarovnány na mapu, nikoli geodeticky zaměřeny. Půdorysy zařízení
  a modelové pěší pozice jsou ve `viz/data/mendelu_x_layout.json`.
- Pohyb ve scéně obchází pulty, ale jeho rychlost ani délka nezvyšují čekání
  v SimPy. Jde o přehrávání událostí. Chybí vzájemné kolize osob, blokování uliček,
  obsazenost stolů a návrat nádobí. Velké fronty se zobrazují částečně s přesným
  počtem osob mimo kresbu; limit kreslení nemění výsledky.

### Fronta na schodech

Uživatel 10. 11. 2026 doplnil kvalitativní pozorování, že se často čeká na schodech.
Nejde o změřenou četnost, kapacitu ani dobu čekání. Do prostorové prezentace je
proto zahrnuto vstupní schodiště z mapy (479935) a předsíň (479936). Poloha dveří
vychází z objektu 479990. Ramena, výšky, počty stupňů, průběh fronty a rozestupy
zůstávají schematické; konfigurace je ve `viz/data/mendelu_x_layout.json`.

Vstupní FIFO fronta nyní pokračuje přes předsíň na podestu a dolů po schodech.
Ukazatel „na schodech“ počítá osoby přiřazené na stupně obou ramen, bez podest;
je podmnožinou počtu čekajících k výdeji. Počet závisí na zvolené kreslené trase
a rozestupech. Není novou statistickou metrikou skutečného provozu. Zobrazené
osoby stojí ve výšce konkrétního stupně. Překročení konce kreslené trasy se
zobrazuje jako další lidé mimo kresbu; nepřidává odmítnutí ani nový obslužný uzel.
Čekání na schodišti se již započítává do stávajícího čekání před výdejem.

## Co ověřit při návštěvě

1. Otevřené pokladny, vážení a samostatné versus společné fronty.
2. Směr vstupu do výdejny a výstupu po zaplacení. Výkres ukazuje přechody mezi
   výdejnou a jídelnou, ale neposkytuje pozorování reálného pohybu lidí.
3. Časy výběru i celého odbavení u pokladny a počet souběžně vybírajících.
4. Podíl minutek a jejich samostatné čekání. Pokud je významný, doplnit samostatný
   obslužný uzel a směrování; nevytvářet jeho parametry z fotografií.
5. Zda prostor omezuje frontu a blokuje výdej; pak rozšířit model o kapacitu
   meziskladu/fronty a blokování. Nynější neomezená fronta toto nevystihuje.

Do doplnění těchto údajů nelze z výsledků doporučit skutečný personální stav menzy.

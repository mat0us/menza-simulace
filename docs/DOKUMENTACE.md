# Samoobslužná menza: kapacita pokladen v obědové špičce

**Pracovní dokumentace MS. Populace je doložená statistikou MENDELU 2025.
Intenzity příchodů a obsluhy jsou odhady; výsledky jsou výstupy simulace.**

Zkoumaný provoz: výdejna MENDELU v objektu X, Zemědělská 1665/1, Brno.
Údaje k doplnění: autor, akademický rok,
zdroj rozvrhu a data měření. Žádný z těchto údajů není nahrazen vymyšleným měřením.

## 1. Úvod a cíl

Cílem je určit, jaký počet pokladen v obědové špičce zajistí průměrné čekání
nejvýše 5 minut, případně přísnější cíl 3 minuty. Současně se zkoumá, zda čekání
vzniká především před výdejní linkou, nebo před pokladnami, a jak jej ovlivní
rozložení konců výuky. Další experimenty porovnávají samoobslužnou pokladnu,
kapacitu linky, pomalejší platbu a nejisté vstupní parametry.

Systém je modelován diskrétní stochastickou simulací v Pythonu/SimPy. Závěry
z nynějšího běhu dokazují chování modelu při zadaných předpokladech. Teprve
měření umožní hodnotit jeho věrnost skutečné menze.

## 2. Popis systému

Tok strávníka:

```text
výukové vlny + průběžné příchody
              |
       rozhodnutí o vstupu ----> odmítnutí při dlouhé frontě
              |
  fronta venku (schody) na volné místo v L-liště, max. K osob s tácem
  (místo se uvolní za posledním pultem)
              |
  1–4 samostatná místa na tácy (každé vlastní FIFO)
              |
  jeden proud u pultů, nikdo nepředbíhá toho před sebou:
  volba právě jednoho z pěti různých jídel (pravděpodobnosti 35/25/20/10/10 %)
     salát s pravděpodobností 1/3 (jinak přeskočit)
     pití s pravděpodobností 1/2 (jinak přeskočit)
              |
    společná FIFO fronta k pokladnám
              |
 c běžných + s samoobslužných pokladen (paralelně)
              |
         dokončená návštěva
```

Dvě místa na tácy umožňují skutečnou současnou obsluhu dvou lidí. Příchozí
volí frontu s nejmenším součtem čekajících a obsluhovaných; při shodě první
místo, později frontu nemění. Každé jídlo má odlišnou nabídku: volná kapacita
jiného okna nepomůže osobě čekající na zvolené jídlo. Pravděpodobnosti salátu
a pití jsou nezávislé; nejde o mechanické směrování každého druhého či třetího
člověka. Pořadí jídlo–salát–pití je zjednodušení.

Přechod mezi stupni je okamžitý. Popis skutečného provozu (pozorování uživatele):
tác se posouvá po ploše před pulty, do tvaru L se vejde zhruba 20–25 osob s tácem
a další čekají před tácy. Model proto drží **místo v L-liště**: žetonový zdroj
o kapacitě `rail_capacity` (výchozí 22, střed odhadu), který osoba získá před
převzetím tácu a vrátí, až opustí linku za posledním pultem. Do linky tak nevstoupí
víc osob s tácem, než kolik se jich tam vejde, a čekání se tvoří před tácy.
Fronta k pokladnám je samostatná a linku neblokuje (neměřený předpoklad); časy v lince
proto nezávisí na počtu pokladen.

U pultů platí **pravidlo bez předbíhání** (`pass_through`). Pozice 0–4 jsou jídla,
5 salát, 6 pití, 7 výstup z linky. Osoba smí k pultu na pozici *p* teprve tehdy, když
ten před ní už je na pozici alespoň *p*. Dva lidé u různých pultů se tedy obsluhují
souběžně, jen pokud ten vzadu chce pult dříve; kdo chce pult dál, čeká. Výstup z linky
probíhá ve stejném pořadí, v jakém osoby opustily tácy. Hotová osoba, kterou před
sebou zdržuje někdo pomalejší, se do čekání počítá jako „výstup z linky“.
Vypnutím `pass_through` se vrátí dřívější nezávislá okna (scénář `independent_windows`).

Při vstupu se rozhoduje podle **počtu osob čekajících před linkou** (na místo v L-liště
a na tác), bez právě obsluhovaných. Je-li nutné čekat a tento počet dosáhl prahu, osoba odejde.
Práh 0 umožňuje pouze okamžitou obsluhu, vypnutí prahu libovolně dlouhé fronty.
Před otevřením se započítávají všichni čekající. Přidání druhého odběrného místa
samo o sobě nenásobí tento práh. Po vstupu do obsluhy už člověk neodchází.

Pro běžné pokladny lze použít pracovní označení G/G/c, ale toto označení samo
nevystihuje závislosti a časovou proměnlivost příchodů. Příchody k pokladnám
navíc vznikají výstupem z linky. Hlavní model proto nepoužívá analytický vzorec
pro čekání. Po přidání samoobsluhy jsou obslužné uzly navíc různorodé.

Pokladny jsou tokeny v `simpy.Store`, takže všechny sdílejí jednu FIFO frontu.
Volný token určuje konkrétní pokladnu a její typ. Při více volných pokladnách
se použije nejdéle neobsazená; při počáteční shodě rozhoduje pořadí tokenů.
Osoby mohou využít oba typy pokladen. Funkce zdrojů a ukládání objektů odpovídá
[dokumentaci SimPy](https://simpy.readthedocs.io/en/latest/topical_guides/resources.html).

## 3. Data a parametry

Kompletní rozvrh a číselné sčítání návštěv zatím nejsou k dispozici.
Uživatel popsal konce dvouhodinových bloků PEF a tvorbu fronty kolem 10:55.
Ověřené populační údaje a přijímací statistiky jsou v [rešerši návštěvnosti](../data/NAVSTEVNOST_MENDELU.md). Prázdné šablony
a plán sběru dat jsou v [data/README.md](../data/README.md). Je třeba doplnit zejména
příchody v intervalech, doby obsluhy, otevřené kapacity, fronty a odmítání.
Uživatel doplnil fotografie, [oficiální stránku výdejny X](https://skm.mendelu.cz/stravovani/stravovaci-zarizeni/28003-vydejna-jidel-v-arealu-univerzity-objekt-x)
a [mapu MENDELU](https://mm.mendelu.cz/mapwidget?selectedBuilding=465899&selectedFloor=479934&selectedPlace=479958).
Oficiální stránka uvádí 320 míst k sezení; to není počet současně obsluhovaných
u výdeje ani počet pokladen. Fotografie zachycují zelené výdejní ostrůvky a
váhu u pokladny. Skutečné doby obsluhy, počet otevřených pokladen a rozvrh
okolní výuky stále chybí. Parametry se proto z fotografií neodhadují.

Z veřejného mapového rozhraní byly 10. 11. 2026 převzaty geometrie podlaží
479934 v budově 465899, včetně výdejny 479958 a jídelny 479961. Zdroj a
geometrie bez kontaktních údajů jsou uloženy ve `viz/data/mendelu_x_floorplan.json` (součást vizualizace).
Prostorová vizualizace kombinuje tento obrys s dohledaným výkresem gastrotechnologie
101 (04/2022, součást zakázky realizované v roce 2024) a stavebním půdorysem 2NP.
Výkres má dva pokladní moduly, hlavní výdej podél kuchyně a samostatné bary.
Podklady, původ souborů a důsledky pro model shrnuje
[rešerše MENDELU X](../data/PODKLADY_MENDELU_X.md).
Jde o projektovou dispozici, nikoli potvrzené současné uspořádání. Fronty a trasy
jsou schematické; pohyb obchází pulty pouze při přehrávání a nemění časy SimPy.
Varianta se 3–5 pokladnami představuje hypotetické rozšíření.

Podle doplněného pozorování uživatele fronta zasahuje také na schody. Prostorové
přehrávání proto vede vstupní fronty přes předsíň na společně kreslené schodiště (mapové
objekty 479936 a 479935). Výšky a počty stupňů jsou schematické. Údaj o počtu
osob na stupních je podmnožina vstupní fronty odvozená z její kreslené trasy;
nemění statistický model, dobu čekání ani odmítání.

Model nyní rozlišuje tácy, pět jídel, salát a pití. Skutečná oblíbenost jídel,
počet míst na tácy a jednotlivé doby obsluhy zatím nejsou změřené. Pět jídel
vychází z popisu uživatele; jména Jídlo 1–5 jsou zástupná. Doba platby zahrnuje
vážení a zaúčtování. Společná FIFO fronta u pokladen vyžaduje kontrolu pozorováním.
Další odběrná místa na tácy ve vizualizaci jsou hypotetický návrh, nikoli zaměřená
současná dispozice. Model nezachycuje blokování uliček ani doplňování táců.

Výchozí parametry oddělují doložené údaje, zkušenost uživatele a pracovní odhady:

| Parametr | Hodnota nebo rozdělení | Původ |
|---|---|---|
| Otevírací doba | Po–Čt 11:00–15:00; Pá 11:00–13:30 | SKM MENDELU |
| Populace AF/LDF/PEF | 6 687 prezenčních studií, rok 2025 | Oficiální tabulky; nejde o unikátní osoby |
| Přítomnost / volba X | 35 % / 25 % z přítomných | Pracovní odhad |
| Osob na studium | 1; bez korekce souběžných studií | Pracovní odhad |
| Okno příchodů experimentu | 10:55–13:30; obsluha od 11:00 | Zkušenost uživatele + volba okna |
| Konce výuky | 10:50, 12:50, 14:50 | Uživatelův popis bloků PEF; ne kompletní rozvrh fakult |
| Podíly studentských návštěv | 35 % / 10 % / 2 % vlny; 53 % průběžně | Pracovní odhad |
| Střední velikosti vln | 204,7894 / 58,5113 / 11,7023 | Výpočet z populace a odhadů; Poissonovy počty |
| Společný přesun / rozptýlení | U(5,7) / U(0,3) min | Pracovní odhad |
| Průběžné příchody | 1,4921 osoby/min včetně 0,2 mimo hlavní populaci | Výpočet z odhadů; Poissonův proces |
| Účast vlny v náhodném scénáři | 0,85 | Pracovní odhad |
| Odběr tácu | U(8;14) s | Pracovní odhad |
| Odběr jednoho jídla / běžná platba | U(24;48) / U(18;36) s | Pracovní odhad |
| Volba jídel 1–5 | 35 / 25 / 20 / 10 / 10 % | Pracovní odhad |
| Salát / pití | Pravděpodobnost 1/3 / 1/2, nezávisle | Návrh uživatele |
| Odběr salátu / pití | U(12;30) / U(6;15) s | Pracovní odhad |
| Samoobslužná platba | U(0,3;0,7) min | Pracovní odhad |
| Kapacita / práh odmítnutí | 1 tác, 1 u každého z pěti jídel, 1 salát, 1 pití, 3 pokladny / 80 čekajících před linkou | Pracovní odhad |
| Kapacita L-linky | 22 osob s tácem (rozmezí „20–25“) | Odhad uživatele, neměřeno |
| Předbíhání u pultů | nelze (jeden proud) | Odhad uživatele, neměřeno |
| Opakování | 30 na variantu | Zadání |

Rozdělení nejsou fitována na data. Vstupy jsou v `konfigurace.json`; populační
režim neumožňuje zároveň ručně zadat velikosti skupin a pozadí. Přijímací
statistiky slouží jako kontext, nepřičítají se ke stávající populaci.

Nula modelu je 11:00. Simulace začíná v −5 min. Před otevřením se místa u linky
ani pokladny neobsazují; FIFO fronta se začne obsluhovat až v čase 0.
Práh odmítání platí i před otevřením a zahrnuje všechny čekající.
Průměr čekání obsahuje předotevírací dobu, využití se měří od otevření.

V celodenní animaci běží příchody do 15:00 nebo do 13:30 v pátek. Kratší den
nezesiluje pozadí ani nepřesouvá vlnu po 14:50. Kohorta se filtruje podle původního
rozvrhu a teprve poté přesouvá při experimentu „naráz“, takže oba rozvrhy mají
stejné osoby. Přijatí strávníci se doobslouží i po konci okna; jde o provozní
předpoklad. Mimořádné změny a svátky nejsou zahrnuty. Animace zaokrouhluje
časy dolů na 0,01 min, statistiky se počítají z plné přesnosti.

## 4. Model a metoda vyhodnocení

### Příchody

Každá skupina má náhodnou velikost, společné zpoždění a individuální rozptyl
příchodů. V hlavních řízených scénářích se účastní všechny skupiny v daném okně:
dvě pro špičku a pátek, tři pro celý den Po–Čt.
Scénář `random_waves` navíc náhodně vybírá jejich účast. Počet aktivních skupin
je tedy náhodný (0 až 2 ve špičce, 0 až 3 v celém dni Po–Čt); aktivní znamená alespoň jednu příchozí osobu.

Pozadí je generováno exponenciálními intervaly mezi příchody. Intenzita může být
po částech konstantní. „Naráz“ posouvá konce výuky vybrané kohorty na −10. minutu (10:50), ale
ponechává společná i individuální zpoždění. Pro skutečně okamžitou dávku lze
obě zpoždění nastavit na nulovou konstantu.

Pro každé opakování se předem generují příchody a doby obsluhy. Náhodné proudy
pro skupiny, pozadí a jednotlivé doby jsou oddělené. Přidání pokladny nebo
odmítnutí osoby tak neposune náhodné vstupy ostatních. Párové srovnání změny
rozvrhu zachovává stejné osoby a doby obsluhy a mění pouze plánované časy vln.
U změny intenzity se mění počty a časy osob, takže jde o společné náhodné proudy,
nikoli o totožný soubor příchozích.

### Metriky

Pro každou obslouženou osobu se ukládá příchod, začátky a konce navštívených
stanovišť a odchod. Čekání je

\[
t_f=w_{\mathrm{tác}}+w_{\mathrm{jídlo}}+w_{\mathrm{salát}}+w_{\mathrm{pití}}+w_{\mathrm{pokladna}}.
\]

Vynechané stanoviště přispívá nulou. Doby samotné obsluhy se nezapočítávají.
Průměr každé složky se počítá přes všechny obsloužené, a proto se jejich
průměry sčítají na celkové čekání. Čekání na tác zahrnuje dobu před otevřením.
Ukládá se průměr a P95 celkového čekání, maxima všech front a využití každého
stanoviště. `max_tray_queue` a `max_food_queue` jsou maxima součtu příslušných
front; pět jídel má navíc samostatné metriky front a využití.

Využití zdroje s kapacitou K v okně délky T je

\[
S=\frac{1}{KT}\int_0^T B(t)\,dt,
\]

kde B(t) je počet obsazených míst. Integrál se získá součtem délek intervalů
obsluhy oříznutých na sledované okno. Maxima front se počítají z intervalů
pozitivního čekání; současné začátky a konce se sloučí. Měření tedy není závislé
na volbě časového kroku. Tento přístup navazuje na událostní sledování
popsané v [dokumentaci monitoringu SimPy](https://simpy.readthedocs.io/en/latest/topical_guides/monitoring.html).

Po konci vstupního okna nové osoby nepřicházejí, ale obsluha pokračuje do
vyprázdnění. Tím z výsledků nevypadnou nejdéle čekající. Využití je měřeno
pouze v původním okně, čekání a maxima front i během vyprázdnění.

### Agregace

Z každé metriky vznikne 30 hodnot, jedna za opakování. Uvádí se jejich průměr
a oboustranný 95% Studentův interval

\[
\bar{x}\;\pm\;t_{0{,}975;29}\frac{s}{\sqrt{30}}.
\]

Kvantil se počítá přes [SciPy `stats.t`](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.t.html).
Intervaly představují simulační nejistotu při pevných parametrech, nikoli
nejistotu vstupů ani interval pro čekání jednotlivého člověka. Percentily se
nejprve počítají v jednotlivých opakováních. Opakování bez obsloužených osob
má nedefinované čekání, nikoli nulu; počet platných běhů se ukládá do `*_n`.

Pro účinek změny se používají rozdíly se stejným seedem. Jejich interval
spolehlivosti se počítá přímo z párových rozdílů. Intervaly nejsou upravené
na vícenásobné porovnávání a netvoří společnou 95% záruku pro všechny varianty.
Za konzervativní splnění cíle čekání se považuje horní mez intervalu pod limitem.

## 5. Experimenty

| Skupina | Varianty |
|---|---|
| Počet pokladen a rozvrh | 1–5 pokladen, rozložené konce výuky a naráz |
| Čistý vliv rozvrhu | 2, 3 a 4 pokladny, oba rozvrhy, vypnuté odmítání |
| Kapacita jídel | Celkem 5, 10 a 15 míst: 1, 2 či 3 osoby u každého z pěti jídel |
| Tácy | 1–4 samostatná místa × 2, 3 a 4 pokladny × s odmítáním i bez něj |
| Samoobsluha | Jedna dodatečná samoobslužná pokladna ke 2, 3 a 4 běžným |
| Dvojnásobná platba | 1–5 pokladen, dvojnásobné doby platby |
| Citlivost poptávky | Násobky 0,5; 0,8; 1,2; 1,5 pro skupiny i pozadí |
| Citlivost výběru jídla | Násobek 0,75 a 1,25 |
| Citlivost odmítání | Prahy 20, 40, 80 a bez odmítání |
| Náhodné skupiny | Náhodná účast každé plánované skupiny |
| L-linka | Kapacita 15, 30 a bez limitu; varianta bez pravidla „nepředbíhat“ |

Počet variant a opakování i parametry každého scénáře jsou v `vysledky/scenare.json` a v záhlaví
[VYSLEDKY.md](../vysledky/VYSLEDKY.md) (nejsou zde opsané, aby nezastaraly). Některé rodiny záměrně obsahují
stejnou výchozí variantu, aby měly vlastní referenční bod.

## 6. Výsledky a podmíněný závěr

Úplná tabulka, intervaly spolehlivosti a automatický závěr jsou v [VYSLEDKY.md](../vysledky/VYSLEDKY.md); soubor se
generuje při každém běhu. **Čísla výsledků se do této zprávy neopisují**, aby nemohla zastarat; při odevzdání je
vlož z `VYSLEDKY.md` spolu s datem běhu a hashem z `vysledky/reprodukovatelnost.json`.

Vyhodnocená síť je místo v L-liště → tác → jídlo → salát → pití → pokladna. Starší model s nezávislými okny
(bez kapacity linky) neplatí; jeho hodnoty jsou jen ve srovnávací variantě `independent_windows`.

Kvalitativní závěry pro aktuální model (hodnoty hledej v uvedených scénářích tabulky):

- **Úzkým místem je linka, nikoli pokladny.** Od dvou pokladen se čekání prakticky nemění
  (`staggered_c1` … `staggered_c5`); samoobslužná pokladna ani dvojnásobná doba platby výsledek nemění
  (`self_c3_s1`, `payment_x2_c3`).
- **Nejcitlivější vstupy** jsou doba u pultu (`line_time_x0.75`, `line_time_x1.25`) a práh odmítnutí
  (`balk_20`, `balk_40`), ne počet pokladen. Podíl odmítnutých musí být vždy čten spolu s čekáním:
  nejde o provozní doporučení, pokud odmítne velký podíl zájemců.
- **Kapacita L-linky přesouvá čekání, ne jeho součet** (`rail_15`, `rail_30`, `rail_none`): mění se rozdělení mezi
  čekání před tácy a u pultů. Druhé místo na tácy zkracuje čekání jen málo (`trays_2_c3`).
- **Rozložení konců výuky** snižuje čekání (porovnání `staggered_no_balk_c3` a `simultaneous_no_balk_c3` při vypnutém
  odmítání, které porovnává stejnou celou poptávku).
- Rozdíl proti modelu s nezávislými okny (`independent_windows`) vzniká výhradně u pultů a před tácy.

Tyto závěry jsou přímým důsledkem dvou neměřených předpokladů: kapacity L-linky (odhad 20–25 osob) a zákazu
předbíhání. Rozhodující bude pozorování: jak dlouho člověk stojí u pultu, zda lze stojícího obejít a kolik lidí
skutečně projde linkou za minutu. Celodenní animace zahrnuje i odpoledne a první seed; její průměr se proto
liší od 30 opakování špičky.

Grafy: [tácy a složky čekání](../vysledky/tacy_a_stanoviste.png),
[využití jednotlivých míst](../vysledky/vyuziti_stanovist.png),
[čekání podle pokladen](../vysledky/cekani_podle_pokladen.png),
[rozvrhy](../vysledky/vlny_vs_naraz.png).

## 7. Ověření správnosti

Deterministické kontroly ověřují zachování počtu osob, prázdný systém, jednoho
strávníka, známé čekání v malé sériové síti, FIFO, heterogenní pokladny,
odmítací práh včetně nuly, nulové doby, velké kapacity, přetížení, vyprázdnění
a přesné oříznutí využití. Kontrolují také reprodukovatelnost, shodu osob při
posunu vln, nulovou intenzitu pozadí, náhodnou účast skupin a intervaly
spolehlivosti. Sada testů (`python -m menza test`) obsahuje také testy fronty před otevřením,
FIFO přes 11:00, populačních podkladů a shodné kohorty obou rozvrhů při zavření.
Další testy ověřují nezaměnitelnost jídel, zvýšení kapacity tácy, přeskočení
doplňků, součet složek čekání, zachování celkového prahu a shodné volby jídel
při změně počtu pokladen a táců. Nové testy ověřují, že v L-liště nikdy není více osob než kapacita,
že nikdo nepředběhne předchozího při výstupu, souběžnou obsluhu u dřívějšího pultu,
zdržení u pozdějšího pultu a započtení fronty o místo do prahu odmítnutí.

Samostatně se používá stejný model pokladen jako M/M/c: nulová doba u linky,
Poissonovy příchody, exponenciální doba platby, neomezená fronta a vypnuté
odmítání. Při \(\rho=\lambda/(c\mu)<1\) je teoretická střední doba čekání
\(W_q=C(c,\lambda/\mu)/(c\mu-\lambda)\), kde C je Erlangova pravděpodobnost
čekání. Stabilitu a Erlangův vztah popisuje
[výukový materiál NPTEL](https://archive.nptel.ac.in/content/storage2/courses/117103017/module3/lec2/1.html).

Ověření používá využití 0,7, střední dobu platby 0,5 min, 500 min zahřívání
a 5 000 min měření, 30 opakování pro každé c. Předem nastavená kontrolní
tolerance je maximum z 5 % teoretického čekání a čtyř standardních chyb.

Výsledky ověření (teorie, simulace, interval a odchylka pro M/M/1, M/M/2 a M/M/4) jsou v generovaném
[OVERENI.md](../vysledky/OVERENI.md); číslo se sem neopisuje.

Stav `OK` / `CHYBA` u každého modelu uvádí `OVERENI.md`. Tento test ověřuje implementaci, nikoli
správnost předpokladů o skutečném provozu menzy.

## 8. Diskuse omezení a další práce

Největším omezením jsou chybějící měřená data. Dva krátké úseky pozorování
navíc nemusí reprezentovat celé obědové období ani jiné dny. Velikost vln,
účast, doba přesunu a pravidlo odmítání budou zatíženy nejistotou. Intervaly
ze 30 opakování tuto nejistotu parametrů nezahrnují.

Model předpokládá nezávislé doby výběru a platby, stejnou způsobilost osob
používat samoobsluhu a žádné poruchy. Není modelován prostor mezi stupni,
doplňování jídla, možnost obejít stojícího ani odchody po vstupu. Fronta u pokladen
linku neblokuje. Řazení bez předbíhání je zjednodušení
skutečného pohybu; pravidlo je v `pass_through` vypínatelné.
Počet míst u jídel znamená současné obsluhy rovnoměrně rozdělené mezi pět
odlišných nabídek. Jejich popularita a stejná distribuce času odběru jsou
odhady; dlouhé čekání u jednoho jídla v modelu nezmění volbu zákazníka. Tyto předpoklady je nutné
porovnat s pozorováním.

Průměrné využití přes 150 minut může být nízké i při krátkém přetížení.
Celé obědové okno je konečný experiment; počáteční prázdný stav je součástí
předpokladů, nikoli odstraněný zahřívací úsek. Pro již rozběhnutý provoz je
třeba začít simulaci dříve a samostatně vymezit měřicí okno.

Dalším krokem je doplnit data, obhájit rozdělení, zopakovat všechny varianty
a stanovit přijatelný podíl odmítnutých. Případné provozní doporučení by mělo
zohlednit také 95. percentil čekání, personální a pořizovací náklady a společné
nepříznivé změny parametrů. Současná citlivostní analýza mění jeden faktor
po druhém a takové společné změny netestuje.

# Výsledky simulace menzy

**ODHAD NÁVŠTĚVNOSTI — populace dle VZČ 2025, podíly a obsluha ilustrační.**
Výsledky níže vznikly spuštěním přiloženého modelu. Nejsou převzaté z ilustrační tabulky zadání.

Každá varianta: 30 opakování; seedy 20261110 až 20261139.
Den: Po–Čt; otevřeno 11:00–15:00. Experiment sleduje příchody 10:55–13:30.
Čekání je součet všech front na tácy, zvolené jídlo, případný salát a pití a pokladnu, pouze u obsloužených. Doby obsluhy se do něj nezapočítávají.
Zahrnuje i čekání před otevřením; výdej a platba nesmí začít před časem 0. Při odmítání před otevřením se do prahu počítají všichni čekající.
Využití se vztahuje k oknu [0, 150) min, čekání a maxima front zahrnují i vyprázdnění.

## Podmíněný závěr

Doporučení je platné pouze pro zadané předpoklady. Pro skutečnou menzu je nutné nahradit ilustrační vstupy měřením.
Za konzervativní splnění cíle považujeme horní mez intervalu průměrného čekání pod limitem.
Bez zadaného přijatelného podílu odmítnutých jde pouze o doporučení podle čekání.

Populační podklad: 6687 prezenčních studií AF/LDF/PEF, rok 2025. Nejde o počet unikátních osob.
Pouze počty prezenčních studií jsou doložené. Podíly jsou pracovní odhady, ne měření: 1 osoba/studium (bez korekce souběhů), 35 % v areálu, 25 % z nich volí X. Z očekávaných návštěv 35 % po 10:50, 10 % po 12:50, 2 % po 14:50 a 53 % průběžně během referenčních 240 min. Dalších 0,2 osoby/min reprezentuje zaměstnance a jiné součásti bez dvojího přičtení studentů AF/LDF/PEF. Pátek zkracuje stejné intenzity, podíl po 14:50 se nepřesouvá. Konce dvouhodinových bloků a největší nápor v 11:00 vycházejí ze zkušenosti uživatele, ne z kompletního rozvrhu všech fakult.
Očekávané velikosti vln před výběrem časového okna: 204.79, 58.51, 11.70. Průběžné příchody: 1.492 osoby/min.
Podklady a přesné rozlišení dat a odhadů: [Návštěvnost MENDELU](../data/NAVSTEVNOST_MENDELU.md).

- Rozložená výuka, cíl 5 min: žádná z testovaných kapacit nesplnila konzervativní kritérium.
- Rozložená výuka, cíl 3 min: žádná z testovaných kapacit nesplnila konzervativní kritérium.
- Výuka naráz, cíl 5 min: žádná z testovaných kapacit nesplnila konzervativní kritérium.
- Výuka naráz, cíl 3 min: žádná z testovaných kapacit nesplnila konzervativní kritérium.

### Tácy a jednotlivá jídla

Uživatel: pět míst nabízí různá jídla, 50 % lidí si vezme pití a třetina salát; 2 fronty znamenají 2 samostatná odběrná místa na tácy. Pracovní odhady: oblíbenost jídel 35/25/20/10/10 %, odběr tácu 8–14 s, jídlo 24–48 s, salát 12–30 s, pití 6–15 s; kapacity 1 osoba u každého jídla, 1 u salátu a 1 u pití. Každý volí právě jedno jídlo; volby salátu a pití jsou nezávislé. Pořadí jídlo–salát–pití a neomezené mezifronty jsou zjednodušení. Fronta na tácy se volí podle nejmenšího počtu čekajících a obsluhovaných, poté se nemění. Současný skutečný počet odběrných míst na tácy není změřen.

Největší složka průměrného čekání ve výchozím běhu: **Tácy**. Procento navštěvujících doplňky je pravděpodobnost, takže nemusí v každém běhu vyjít přesně 1/2 a 1/3.
Čekání u doplňků se průměruje přes všechny obsloužené (při vynechání je nula). Součet složek proto odpovídá celkovému čekání.

| Varianta | Tácy [min] | Jídlo [min] | Salát [min] | Pití [min] | Výstup [min] | Pokladna [min] | Celkem [min] | Odmítnuto [%] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| trays_1_c2 | 8.40 [7.98; 8.82] | 5.54 [5.37; 5.71] | 0.04 [0.04; 0.04] | 0.05 [0.05; 0.06] | 0.06 [0.06; 0.07] | 0.03 [0.03; 0.04] | 14.13 [13.58; 14.68] | 26.45 [25.55; 27.36] |
| trays_1_c2_no_balk | 43.92 [41.89; 45.95] | 7.44 [7.38; 7.50] | 0.05 [0.04; 0.05] | 0.06 [0.06; 0.06] | 0.07 [0.06; 0.07] | 0.04 [0.04; 0.04] | 51.57 [49.54; 53.60] | 0.00 [0.00; 0.00] |
| trays_1_c3 | 8.40 [7.98; 8.82] | 5.54 [5.37; 5.71] | 0.04 [0.04; 0.04] | 0.05 [0.05; 0.06] | 0.06 [0.06; 0.07] | 0.00 [0.00; 0.00] | 14.10 [13.55; 14.65] | 26.45 [25.55; 27.36] |
| trays_1_c3_no_balk | 43.92 [41.89; 45.95] | 7.44 [7.38; 7.50] | 0.05 [0.04; 0.05] | 0.06 [0.06; 0.06] | 0.07 [0.06; 0.07] | 0.00 [0.00; 0.00] | 51.53 [49.50; 53.57] | 0.00 [0.00; 0.00] |
| trays_1_c4 | 8.40 [7.98; 8.82] | 5.54 [5.37; 5.71] | 0.04 [0.04; 0.04] | 0.05 [0.05; 0.06] | 0.06 [0.06; 0.07] | 0.00 [0.00; 0.00] | 14.10 [13.55; 14.64] | 26.45 [25.55; 27.36] |
| trays_1_c4_no_balk | 43.92 [41.89; 45.95] | 7.44 [7.38; 7.50] | 0.05 [0.04; 0.05] | 0.06 [0.06; 0.06] | 0.07 [0.06; 0.07] | 0.00 [0.00; 0.00] | 51.53 [49.50; 53.56] | 0.00 [0.00; 0.00] |
| trays_2_c2 | 8.05 [7.64; 8.47] | 5.75 [5.60; 5.90] | 0.04 [0.04; 0.04] | 0.05 [0.05; 0.06] | 0.06 [0.06; 0.06] | 0.04 [0.03; 0.04] | 13.99 [13.46; 14.51] | 26.43 [25.54; 27.33] |
| trays_2_c2_no_balk | 43.89 [41.91; 45.87] | 7.57 [7.51; 7.63] | 0.05 [0.04; 0.05] | 0.06 [0.05; 0.06] | 0.06 [0.06; 0.07] | 0.04 [0.04; 0.04] | 51.67 [49.69; 53.64] | 0.00 [0.00; 0.00] |
| trays_2_c3 | 8.05 [7.64; 8.47] | 5.75 [5.60; 5.90] | 0.04 [0.04; 0.04] | 0.05 [0.05; 0.06] | 0.06 [0.06; 0.06] | 0.00 [0.00; 0.00] | 13.96 [13.43; 14.48] | 26.43 [25.54; 27.33] |
| trays_2_c3_no_balk | 43.89 [41.91; 45.87] | 7.57 [7.51; 7.63] | 0.05 [0.04; 0.05] | 0.06 [0.05; 0.06] | 0.06 [0.06; 0.07] | 0.00 [0.00; 0.00] | 51.63 [49.66; 53.61] | 0.00 [0.00; 0.00] |
| trays_2_c4 | 8.05 [7.64; 8.47] | 5.75 [5.60; 5.90] | 0.04 [0.04; 0.04] | 0.05 [0.05; 0.06] | 0.06 [0.06; 0.06] | 0.00 [0.00; 0.00] | 13.95 [13.43; 14.48] | 26.43 [25.54; 27.33] |
| trays_2_c4_no_balk | 43.89 [41.91; 45.87] | 7.57 [7.51; 7.63] | 0.05 [0.04; 0.05] | 0.06 [0.05; 0.06] | 0.06 [0.06; 0.07] | 0.00 [0.00; 0.00] | 51.63 [49.65; 53.61] | 0.00 [0.00; 0.00] |
| trays_3_c2 | 7.99 [7.58; 8.40] | 5.80 [5.64; 5.96] | 0.04 [0.04; 0.04] | 0.05 [0.05; 0.06] | 0.06 [0.06; 0.06] | 0.04 [0.03; 0.04] | 13.98 [13.46; 14.50] | 26.43 [25.54; 27.33] |
| trays_3_c2_no_balk | 43.86 [41.71; 46.02] | 7.60 [7.54; 7.65] | 0.05 [0.04; 0.05] | 0.06 [0.06; 0.06] | 0.06 [0.06; 0.07] | 0.04 [0.04; 0.04] | 51.67 [49.50; 53.83] | 0.00 [0.00; 0.00] |
| trays_3_c3 | 7.99 [7.58; 8.40] | 5.80 [5.64; 5.96] | 0.04 [0.04; 0.04] | 0.05 [0.05; 0.06] | 0.06 [0.06; 0.06] | 0.00 [0.00; 0.00] | 13.95 [13.43; 14.47] | 26.43 [25.54; 27.33] |
| trays_3_c3_no_balk | 43.86 [41.71; 46.02] | 7.60 [7.54; 7.65] | 0.05 [0.04; 0.05] | 0.06 [0.06; 0.06] | 0.06 [0.06; 0.07] | 0.00 [0.00; 0.00] | 51.63 [49.47; 53.79] | 0.00 [0.00; 0.00] |
| trays_3_c4 | 7.99 [7.58; 8.40] | 5.80 [5.64; 5.96] | 0.04 [0.04; 0.04] | 0.05 [0.05; 0.06] | 0.06 [0.06; 0.06] | 0.00 [0.00; 0.00] | 13.95 [13.43; 14.47] | 26.43 [25.54; 27.33] |
| trays_3_c4_no_balk | 43.86 [41.71; 46.02] | 7.60 [7.54; 7.65] | 0.05 [0.04; 0.05] | 0.06 [0.06; 0.06] | 0.06 [0.06; 0.07] | 0.00 [0.00; 0.00] | 51.63 [49.46; 53.79] | 0.00 [0.00; 0.00] |
| trays_4_c2 | 7.91 [7.51; 8.31] | 5.79 [5.65; 5.94] | 0.04 [0.04; 0.04] | 0.05 [0.05; 0.06] | 0.06 [0.06; 0.06] | 0.04 [0.03; 0.04] | 13.89 [13.39; 14.39] | 26.43 [25.54; 27.33] |
| trays_4_c2_no_balk | 43.79 [41.65; 45.92] | 7.60 [7.54; 7.66] | 0.05 [0.04; 0.05] | 0.06 [0.06; 0.06] | 0.06 [0.06; 0.07] | 0.04 [0.04; 0.04] | 51.60 [49.46; 53.74] | 0.00 [0.00; 0.00] |
| trays_4_c3 | 7.91 [7.51; 8.31] | 5.79 [5.65; 5.94] | 0.04 [0.04; 0.04] | 0.05 [0.05; 0.06] | 0.06 [0.06; 0.06] | 0.00 [0.00; 0.00] | 13.86 [13.36; 14.36] | 26.43 [25.54; 27.33] |
| trays_4_c3_no_balk | 43.79 [41.65; 45.92] | 7.60 [7.54; 7.66] | 0.05 [0.04; 0.05] | 0.06 [0.06; 0.06] | 0.06 [0.06; 0.07] | 0.00 [0.00; 0.00] | 51.56 [49.42; 53.71] | 0.00 [0.00; 0.00] |
| trays_4_c4 | 7.91 [7.51; 8.31] | 5.79 [5.65; 5.94] | 0.04 [0.04; 0.04] | 0.05 [0.05; 0.06] | 0.06 [0.06; 0.06] | 0.00 [0.00; 0.00] | 13.86 [13.36; 14.36] | 26.43 [25.54; 27.33] |
| trays_4_c4_no_balk | 43.79 [41.65; 45.92] | 7.60 [7.54; 7.66] | 0.05 [0.04; 0.05] | 0.06 [0.06; 0.06] | 0.06 [0.06; 0.07] | 0.00 [0.00; 0.00] | 51.56 [49.42; 53.70] | 0.00 [0.00; 0.00] |

Při více místech na tácy se nemění celkový práh odmítnutí. Rozdělení front samo o sobě nesmí násobit počet přijatých lidí před otevřením. Rychlejší vstup může přesunout čekání ke zvolenému jídlu; model jeho frontu nezaměňuje s ostatními jídly.

![Čekání podle počtu míst na tácy](tacy_a_stanoviste.png)

![Využití stanovišť](vyuziti_stanovist.png)

### L-linka s omezenou kapacitou a řazení bez předbíhání

Po převzetí tácu zůstává osoba v L-liště, dokud neopustí linku za posledním pultem. Před tácy čeká venku (schody). Výchozí kapacita je 22 osob (odhad uživatele „20–25“, neměřeno), u pultů nikdo nepředběhne toho před sebou. Varianta `independent_windows` ruší jen předbíhací pravidlo a slouží jako srovnání s dřívějším modelem nezávislých oken.

| Varianta | Kapacita linky | Bez předbíhání | Před tácy [min] | U pultů [min] | Výstup [min] | Pokladna [min] | Celkem [min] | Odmítnuto [%] |
|---|---:|:---:|---:|---:|---:|---:|---:|---:|
| staggered_c3 | 22 | ano | 8.40 [7.98; 8.82] | 5.64 | 0.06 [0.06; 0.07] | 0.00 [0.00; 0.00] | 14.10 [13.55; 14.65] | 26.45 [25.55; 27.36] |
| rail_15 | 15 | ano | 10.18 [9.71; 10.65] | 3.85 | 0.06 [0.06; 0.07] | 0.00 [0.00; 0.00] | 14.10 [13.55; 14.65] | 26.45 [25.55; 27.36] |
| rail_30 | 30 | ano | 6.72 [6.36; 7.08] | 7.32 | 0.06 [0.06; 0.07] | 0.00 [0.00; 0.00] | 14.10 [13.55; 14.65] | 26.45 [25.55; 27.36] |
| rail_none | bez limitu | ano | 3.96 [3.81; 4.10] | 10.08 | 0.06 [0.06; 0.07] | 0.00 [0.00; 0.00] | 14.10 [13.55; 14.65] | 26.45 [25.55; 27.36] |
| independent_windows | 22 | ne | 3.96 [3.81; 4.10] | 0.69 | 0.00 [0.00; 0.00] | 0.03 [0.03; 0.03] | 4.67 [4.49; 4.85] | 26.45 [25.55; 27.36] |

Kapacita linky určuje, kde se čeká (před tácy nebo u pultů); o celkovém čekání rozhoduje sloupec Celkem. Sloupec „U pultů“ je součet čekání na jídlo, salát a pití (bez intervalu).


Ve výchozí variantě (počet pokladen 3, 5 míst u linky) připadá na čekání před linkou 14.10 min a před pokladnou 0.00 min. Větší část čekání vzniká před linkou.
Úzké místo posuzujte i změnou kapacity v tabulce; průměrné využití za celé okno může skrýt krátkou špičku.

### Kapacita, samoobsluha a citlivost

Změny vůči výchozí variantě, případně vůči stejnému počtu běžných pokladen. U odmítání se mění složení obsloužené skupiny; pokles průměrného čekání proto nemusí znamenat lepší službu.

- `staggered_c4` oproti `staggered_c3`: změna čekání -0.00 [-0.00; -0.00] min; odmítnuto 26.45% příchozích.
- `line_5` oproti `staggered_c3`: změna čekání +0.00 [+0.00; +0.00] min; odmítnuto 26.45% příchozích.
- `line_10` oproti `staggered_c3`: změna čekání -4.16 [-4.51; -3.81] min; odmítnuto 26.45% příchozích.
- `line_15` oproti `staggered_c3`: změna čekání -4.53 [-4.92; -4.14] min; odmítnuto 26.45% příchozích.
- `self_c2_s1` oproti `staggered_c2`: změna čekání -0.03 [-0.03; -0.03] min; odmítnuto 26.45% příchozích.
- `self_c3_s1` oproti `staggered_c3`: změna čekání -0.00 [-0.00; -0.00] min; odmítnuto 26.45% příchozích.
- `self_c4_s1` oproti `staggered_c4`: změna čekání -0.00 [-0.00; -0.00] min; odmítnuto 26.45% příchozích.
- `payment_x2_c3` oproti `staggered_c3`: změna čekání +0.07 [+0.06; +0.07] min; odmítnuto 26.45% příchozích.
- `demand_x0.5` oproti `staggered_c3`: změna čekání -3.47 [-4.09; -2.86] min; odmítnuto 10.01% příchozích.
- `demand_x0.8` oproti `staggered_c3`: změna čekání -2.39 [-2.77; -2.01] min; odmítnuto 22.53% příchozích.
- `demand_x1.2` oproti `staggered_c3`: změna čekání +3.59 [+2.87; +4.31] min; odmítnuto 29.19% příchozích.
- `demand_x1.5` oproti `staggered_c3`: změna čekání +12.54 [+11.66; +13.42] min; odmítnuto 37.32% příchozích.
- `line_time_x0.75` oproti `staggered_c3`: změna čekání -4.92 [-5.23; -4.61] min; odmítnuto 26.45% příchozích.
- `line_time_x1.25` oproti `staggered_c3`: změna čekání +9.78 [+8.66; +10.89] min; odmítnuto 26.46% příchozích.
- `balk_20` oproti `staggered_c3`: změna čekání -10.85 [-11.38; -10.31] min; odmítnuto 44.37% příchozích.
- `balk_40` oproti `staggered_c3`: změna čekání -6.80 [-7.24; -6.35] min; odmítnuto 36.19% příchozích.
- `balk_80` oproti `staggered_c3`: změna čekání +0.00 [+0.00; +0.00] min; odmítnuto 26.45% příchozích.
- `balk_None` oproti `staggered_c3`: změna čekání +37.43 [+35.56; +39.31] min; odmítnuto 0.00% příchozích.
- `random_waves` oproti `staggered_c3`: změna čekání -1.65 [-2.78; -0.51] min; odmítnuto 21.82% příchozích.
- `rail_15` oproti `staggered_c3`: změna čekání +0.00 [-0.00; +0.00] min; odmítnuto 26.45% příchozích.
- `rail_30` oproti `staggered_c3`: změna čekání +0.00 [+0.00; +0.00] min; odmítnuto 26.45% příchozích.
- `rail_none` oproti `staggered_c3`: změna čekání -0.00 [-0.00; +0.00] min; odmítnuto 26.45% příchozích.
- `independent_windows` oproti `staggered_c3`: změna čekání -9.43 [-9.95; -8.91] min; odmítnuto 26.45% příchozích.

### Párové účinky rozložení výuky

Rozdíl = rozložená výuka − výuka naráz. Záporná hodnota znamená kratší čekání po rozložení.

- `simultaneous_c1` → `staggered_c1`: **2.83 min** [2.44; 3.23].
- `simultaneous_c2` → `staggered_c2`: **2.38 min** [2.01; 2.75].
- `simultaneous_c3` → `staggered_c3`: **2.37 min** [2.01; 2.74].
- `simultaneous_c4` → `staggered_c4`: **2.37 min** [2.01; 2.74].
- `simultaneous_c5` → `staggered_c5`: **2.37 min** [2.01; 2.74].
- `simultaneous_no_balk_c2` → `staggered_no_balk_c2`: **-14.87 min** [-15.61; -14.14].
- `simultaneous_no_balk_c3` → `staggered_no_balk_c3`: **-14.87 min** [-15.61; -14.14].
- `simultaneous_no_balk_c4` → `staggered_no_balk_c4`: **-14.87 min** [-15.61; -14.14].

## Všechny varianty

Každá buňka obsahuje průměr přes opakování [95% interval spolehlivosti]. P95 je průměr percentilů jednotlivých opakování, nikoli percentil sloučených osob.
Interval vyjadřuje simulační nejistotu při pevných parametrech, nikoli nejistotu odhadu parametrů z měření. Studentovy intervaly nejsou ořezané na fyzikální meze. Prázdná metrika znamená, že nebyla definována.

| Varianta | Čekání [min] | P95 [min] | Max. fronta tácy | Max. fronta pokladny | Využití jídel [%] | Využití pokladen [%] | Odmítnutí [osoby] |
|---|---:|---:|---:|---:|---:|---:|---:|
| staggered_c1 | 18.11 [17.29; 18.93] | 34.42 [33.90; 34.94] | 80.00 [80.00; 80.00] | 21.57 [19.94; 23.19] | 26.40 [25.93; 26.86] | 94.90 [93.44; 96.36] | 129.10 [123.54; 134.66] |
| staggered_c2 | 14.13 [13.58; 14.68] | 31.06 [30.37; 31.74] | 80.00 [80.00; 80.00] | 2.57 [2.35; 2.78] | 26.40 [25.93; 26.86] | 49.15 [48.24; 50.06] | 129.10 [123.54; 134.66] |
| staggered_c3 | 14.10 [13.55; 14.65] | 31.00 [30.32; 31.69] | 80.00 [80.00; 80.00] | 1.47 [1.28; 1.66] | 26.40 [25.93; 26.86] | 32.78 [32.17; 33.38] | 129.10 [123.54; 134.66] |
| staggered_c4 | 14.10 [13.55; 14.64] | 31.00 [30.31; 31.69] | 80.00 [80.00; 80.00] | 0.47 [0.28; 0.66] | 26.40 [25.93; 26.86] | 24.58 [24.13; 25.04] | 129.10 [123.54; 134.66] |
| staggered_c5 | 14.10 [13.55; 14.64] | 31.00 [30.31; 31.69] | 80.00 [80.00; 80.00] | 0.00 [0.00; 0.00] | 26.40 [25.93; 26.86] | 19.67 [19.30; 20.03] | 129.10 [123.54; 134.66] |
| staggered_no_balk_c2 | 51.57 [49.54; 53.60] | 81.38 [79.07; 83.68] | 209.10 [203.54; 214.66] | 2.87 [2.65; 3.08] | 29.54 [29.29; 29.78] | 54.94 [54.44; 55.44] | 0.00 [0.00; 0.00] |
| staggered_no_balk_c3 | 51.53 [49.50; 53.57] | 81.35 [79.05; 83.66] | 209.10 [203.54; 214.66] | 1.80 [1.59; 2.01] | 29.54 [29.29; 29.78] | 36.64 [36.30; 36.97] | 0.00 [0.00; 0.00] |
| staggered_no_balk_c4 | 51.53 [49.50; 53.56] | 81.35 [79.05; 83.65] | 209.10 [203.54; 214.66] | 0.80 [0.59; 1.01] | 29.54 [29.29; 29.78] | 27.48 [27.23; 27.73] | 0.00 [0.00; 0.00] |
| simultaneous_c1 | 15.27 [14.40; 16.14] | 35.14 [34.68; 35.59] | 80.00 [80.00; 80.00] | 21.40 [19.29; 23.51] | 23.83 [23.36; 24.30] | 89.00 [87.16; 90.84] | 188.17 [182.53; 193.81] |
| simultaneous_c2 | 11.75 [11.14; 12.36] | 31.65 [30.94; 32.36] | 80.00 [80.00; 80.00] | 2.47 [2.25; 2.68] | 23.83 [23.36; 24.30] | 44.62 [43.70; 45.55] | 188.17 [182.53; 193.81] |
| simultaneous_c3 | 11.72 [11.11; 12.33] | 31.62 [30.90; 32.33] | 80.00 [80.00; 80.00] | 1.37 [1.18; 1.55] | 23.83 [23.36; 24.30] | 29.75 [29.13; 30.37] | 188.17 [182.53; 193.81] |
| simultaneous_c4 | 11.72 [11.11; 12.33] | 31.62 [30.90; 32.33] | 80.00 [80.00; 80.00] | 0.37 [0.18; 0.55] | 23.83 [23.36; 24.30] | 22.31 [21.85; 22.78] | 188.17 [182.53; 193.81] |
| simultaneous_c5 | 11.72 [11.11; 12.33] | 31.62 [30.90; 32.33] | 80.00 [80.00; 80.00] | 0.00 [0.00; 0.00] | 23.83 [23.36; 24.30] | 17.85 [17.48; 18.22] | 188.17 [182.53; 193.81] |
| simultaneous_no_balk_c2 | 66.44 [64.38; 68.51] | 105.60 [102.99; 108.21] | 268.17 [262.53; 273.81] | 3.00 [2.83; 3.17] | 29.53 [29.28; 29.77] | 54.91 [54.34; 55.48] | 0.00 [0.00; 0.00] |
| simultaneous_no_balk_c3 | 66.41 [64.34; 68.47] | 105.56 [102.96; 108.16] | 268.17 [262.53; 273.81] | 1.80 [1.62; 1.98] | 29.53 [29.28; 29.77] | 36.62 [36.24; 37.00] | 0.00 [0.00; 0.00] |
| simultaneous_no_balk_c4 | 66.40 [64.34; 68.47] | 105.56 [102.96; 108.16] | 268.17 [262.53; 273.81] | 0.77 [0.58; 0.95] | 29.53 [29.28; 29.77] | 27.46 [27.18; 27.75] | 0.00 [0.00; 0.00] |
| line_5 | 14.10 [13.55; 14.65] | 31.00 [30.32; 31.69] | 80.00 [80.00; 80.00] | 1.47 [1.28; 1.66] | 26.40 [25.93; 26.86] | 32.78 [32.17; 33.38] | 129.10 [123.54; 134.66] |
| line_10 | 9.94 [9.62; 10.26] | 25.48 [25.03; 25.93] | 80.00 [80.00; 80.00] | 2.33 [2.09; 2.58] | 13.84 [13.60; 14.09] | 34.40 [33.76; 35.03] | 129.10 [123.54; 134.66] |
| line_15 | 9.57 [9.27; 9.88] | 24.90 [24.44; 25.36] | 80.00 [80.00; 80.00] | 2.63 [2.30; 2.97] | 9.28 [9.11; 9.44] | 34.56 [33.91; 35.20] | 129.10 [123.54; 134.66] |
| self_c2_s1 | 14.10 [13.55; 14.65] | 31.01 [30.32; 31.69] | 80.00 [80.00; 80.00] | 1.50 [1.31; 1.69] | 26.40 [25.93; 26.86] | 33.93 [33.30; 34.56] | 129.10 [123.54; 134.66] |
| self_c3_s1 | 14.10 [13.55; 14.64] | 31.00 [30.31; 31.69] | 80.00 [80.00; 80.00] | 0.60 [0.41; 0.79] | 26.40 [25.93; 26.86] | 25.22 [24.77; 25.66] | 129.10 [123.54; 134.66] |
| self_c4_s1 | 14.10 [13.55; 14.64] | 31.00 [30.31; 31.69] | 80.00 [80.00; 80.00] | 0.00 [0.00; 0.00] | 26.40 [25.93; 26.86] | 20.11 [19.76; 20.47] | 129.10 [123.54; 134.66] |
| payment_x2_c1 | 95.41 [92.47; 98.35] | 168.41 [162.73; 174.08] | 80.00 [80.00; 80.00] | 178.43 [172.42; 184.45] | 26.40 [25.93; 26.86] | 99.31 [99.26; 99.36] | 129.10 [123.54; 134.66] |
| payment_x2_c2 | 18.02 [17.20; 18.84] | 34.34 [33.82; 34.85] | 80.00 [80.00; 80.00] | 21.53 [19.90; 23.17] | 26.40 [25.93; 26.86] | 94.80 [93.34; 96.25] | 129.10 [123.54; 134.66] |
| payment_x2_c3 | 14.17 [13.62; 14.71] | 31.09 [30.41; 31.78] | 80.00 [80.00; 80.00] | 3.13 [2.92; 3.35] | 26.40 [25.93; 26.86] | 65.40 [64.20; 66.61] | 129.10 [123.54; 134.66] |
| payment_x2_c4 | 14.10 [13.56; 14.65] | 31.02 [30.34; 31.71] | 80.00 [80.00; 80.00] | 2.00 [1.78; 2.22] | 26.40 [25.93; 26.86] | 49.07 [48.16; 49.98] | 129.10 [123.54; 134.66] |
| payment_x2_c5 | 14.10 [13.55; 14.64] | 31.00 [30.32; 31.69] | 80.00 [80.00; 80.00] | 0.97 [0.76; 1.17] | 26.40 [25.93; 26.86] | 39.26 [38.53; 39.98] | 129.10 [123.54; 134.66] |
| demand_x0.5 | 10.63 [10.27; 10.99] | 30.62 [29.99; 31.25] | 80.00 [80.00; 80.00] | 1.33 [1.13; 1.54] | 17.43 [17.03; 17.83] | 21.71 [21.19; 22.23] | 24.70 [20.98; 28.42] |
| demand_x0.8 | 11.71 [11.29; 12.13] | 30.68 [30.05; 31.31] | 80.00 [80.00; 80.00] | 1.40 [1.21; 1.59] | 23.50 [23.08; 23.92] | 29.22 [28.66; 29.79] | 87.70 [82.76; 92.64] |
| demand_x1.2 | 17.69 [16.60; 18.78] | 32.15 [31.20; 33.10] | 80.00 [80.00; 80.00] | 1.67 [1.46; 1.87] | 28.94 [28.60; 29.28] | 36.00 [35.53; 36.47] | 170.63 [164.81; 176.45] |
| demand_x1.5 | 26.64 [25.56; 27.71] | 38.48 [37.69; 39.28] | 80.00 [80.00; 80.00] | 1.83 [1.66; 2.01] | 29.58 [29.39; 29.77] | 36.78 [36.51; 37.05] | 273.17 [262.63; 283.70] |
| line_time_x0.75 | 9.18 [8.84; 9.51] | 24.50 [24.06; 24.94] | 80.00 [80.00; 80.00] | 1.90 [1.67; 2.13] | 21.01 [20.63; 21.38] | 34.83 [34.20; 35.46] | 129.10 [123.54; 134.66] |
| line_time_x1.25 | 23.87 [22.37; 25.38] | 39.43 [38.10; 40.76] | 80.00 [80.00; 80.00] | 1.27 [1.10; 1.43] | 30.08 [29.81; 30.35] | 29.88 [29.57; 30.20] | 129.13 [123.58; 134.69] |
| balk_20 | 3.25 [3.10; 3.40] | 10.72 [10.38; 11.07] | 20.00 [20.00; 20.00] | 1.27 [1.10; 1.43] | 21.31 [20.84; 21.77] | 26.58 [25.96; 27.20] | 216.30 [210.63; 221.97] |
| balk_40 | 7.30 [7.09; 7.52] | 18.60 [18.17; 19.04] | 40.00 [40.00; 40.00] | 1.33 [1.15; 1.51] | 23.15 [22.69; 23.61] | 28.80 [28.17; 29.43] | 176.50 [170.97; 182.03] |
| balk_80 | 14.10 [13.55; 14.65] | 31.00 [30.32; 31.69] | 80.00 [80.00; 80.00] | 1.47 [1.28; 1.66] | 26.40 [25.93; 26.86] | 32.78 [32.17; 33.38] | 129.10 [123.54; 134.66] |
| balk_None | 51.53 [49.50; 53.57] | 81.35 [79.05; 83.66] | 209.10 [203.54; 214.66] | 1.80 [1.59; 2.01] | 29.54 [29.29; 29.78] | 36.64 [36.30; 36.97] | 0.00 [0.00; 0.00] |
| random_waves | 12.45 [11.08; 13.83] | 28.99 [27.26; 30.72] | 73.33 [67.99; 78.68] | 1.40 [1.21; 1.59] | 24.94 [23.69; 26.19] | 30.96 [29.43; 32.49] | 106.47 [85.76; 127.18] |
| rail_15 | 14.10 [13.55; 14.65] | 31.00 [30.32; 31.69] | 80.00 [80.00; 80.00] | 1.47 [1.28; 1.66] | 26.40 [25.93; 26.86] | 32.78 [32.17; 33.38] | 129.10 [123.54; 134.66] |
| rail_30 | 14.10 [13.55; 14.65] | 31.00 [30.32; 31.69] | 80.00 [80.00; 80.00] | 1.47 [1.28; 1.66] | 26.40 [25.93; 26.86] | 32.78 [32.17; 33.38] | 129.10 [123.54; 134.66] |
| rail_none | 14.10 [13.55; 14.65] | 31.00 [30.32; 31.69] | 80.00 [80.00; 80.00] | 1.47 [1.28; 1.66] | 26.40 [25.93; 26.86] | 32.78 [32.17; 33.38] | 129.10 [123.54; 134.66] |
| independent_windows | 4.67 [4.49; 4.85] | 16.06 [15.66; 16.46] | 80.00 [80.00; 80.00] | 3.43 [3.13; 3.74] | 28.62 [28.09; 29.15] | 35.71 [35.05; 36.37] | 129.10 [123.54; 134.66] |
| trays_1_c2 | 14.13 [13.58; 14.68] | 31.06 [30.37; 31.74] | 80.00 [80.00; 80.00] | 2.57 [2.35; 2.78] | 26.40 [25.93; 26.86] | 49.15 [48.24; 50.06] | 129.10 [123.54; 134.66] |
| trays_1_c2_no_balk | 51.57 [49.54; 53.60] | 81.38 [79.07; 83.68] | 209.10 [203.54; 214.66] | 2.87 [2.65; 3.08] | 29.54 [29.29; 29.78] | 54.94 [54.44; 55.44] | 0.00 [0.00; 0.00] |
| trays_1_c3 | 14.10 [13.55; 14.65] | 31.00 [30.32; 31.69] | 80.00 [80.00; 80.00] | 1.47 [1.28; 1.66] | 26.40 [25.93; 26.86] | 32.78 [32.17; 33.38] | 129.10 [123.54; 134.66] |
| trays_1_c3_no_balk | 51.53 [49.50; 53.57] | 81.35 [79.05; 83.66] | 209.10 [203.54; 214.66] | 1.80 [1.59; 2.01] | 29.54 [29.29; 29.78] | 36.64 [36.30; 36.97] | 0.00 [0.00; 0.00] |
| trays_1_c4 | 14.10 [13.55; 14.64] | 31.00 [30.31; 31.69] | 80.00 [80.00; 80.00] | 0.47 [0.28; 0.66] | 26.40 [25.93; 26.86] | 24.58 [24.13; 25.04] | 129.10 [123.54; 134.66] |
| trays_1_c4_no_balk | 51.53 [49.50; 53.56] | 81.35 [79.05; 83.65] | 209.10 [203.54; 214.66] | 0.80 [0.59; 1.01] | 29.54 [29.29; 29.78] | 27.48 [27.23; 27.73] | 0.00 [0.00; 0.00] |
| trays_2_c2 | 13.99 [13.46; 14.51] | 30.94 [30.28; 31.59] | 80.00 [80.00; 80.00] | 2.63 [2.40; 2.86] | 26.45 [25.98; 26.92] | 49.25 [48.34; 50.16] | 129.00 [123.49; 134.51] |
| trays_2_c2_no_balk | 51.67 [49.69; 53.64] | 81.44 [79.20; 83.68] | 209.00 [203.49; 214.51] | 2.83 [2.61; 3.05] | 29.48 [29.26; 29.70] | 54.83 [54.35; 55.30] | 0.00 [0.00; 0.00] |
| trays_2_c3 | 13.96 [13.43; 14.48] | 30.88 [30.23; 31.53] | 80.00 [80.00; 80.00] | 1.50 [1.29; 1.71] | 26.45 [25.98; 26.92] | 32.84 [32.23; 33.44] | 129.00 [123.49; 134.51] |
| trays_2_c3_no_balk | 51.63 [49.66; 53.61] | 81.41 [79.17; 83.66] | 209.00 [203.49; 214.51] | 1.73 [1.52; 1.95] | 29.48 [29.26; 29.70] | 36.55 [36.24; 36.87] | 0.00 [0.00; 0.00] |
| trays_2_c4 | 13.95 [13.43; 14.48] | 30.87 [30.22; 31.53] | 80.00 [80.00; 80.00] | 0.50 [0.29; 0.71] | 26.45 [25.98; 26.92] | 24.63 [24.18; 25.08] | 129.00 [123.49; 134.51] |
| trays_2_c4_no_balk | 51.63 [49.65; 53.61] | 81.41 [79.17; 83.66] | 209.00 [203.49; 214.51] | 0.73 [0.52; 0.95] | 29.48 [29.26; 29.70] | 27.42 [27.18; 27.65] | 0.00 [0.00; 0.00] |
| trays_3_c2 | 13.98 [13.46; 14.50] | 30.70 [30.02; 31.37] | 80.00 [80.00; 80.00] | 2.57 [2.35; 2.78] | 26.45 [25.99; 26.91] | 49.19 [48.29; 50.09] | 129.00 [123.49; 134.51] |
| trays_3_c2_no_balk | 51.67 [49.50; 53.83] | 81.51 [79.14; 83.88] | 209.00 [203.49; 214.51] | 2.83 [2.61; 3.05] | 29.47 [29.25; 29.69] | 54.83 [54.39; 55.27] | 0.00 [0.00; 0.00] |
| trays_3_c3 | 13.95 [13.43; 14.47] | 30.64 [29.97; 31.32] | 80.00 [80.00; 80.00] | 1.57 [1.35; 1.78] | 26.45 [25.99; 26.91] | 32.80 [32.20; 33.40] | 129.00 [123.49; 134.51] |
| trays_3_c3_no_balk | 51.63 [49.47; 53.79] | 81.49 [79.12; 83.86] | 209.00 [203.49; 214.51] | 1.77 [1.55; 1.98] | 29.47 [29.25; 29.69] | 36.56 [36.26; 36.85] | 0.00 [0.00; 0.00] |
| trays_3_c4 | 13.95 [13.43; 14.47] | 30.63 [29.95; 31.31] | 80.00 [80.00; 80.00] | 0.57 [0.35; 0.78] | 26.45 [25.99; 26.91] | 24.60 [24.15; 25.05] | 129.00 [123.49; 134.51] |
| trays_3_c4_no_balk | 51.63 [49.46; 53.79] | 81.49 [79.11; 83.86] | 209.00 [203.49; 214.51] | 0.77 [0.55; 0.98] | 29.47 [29.25; 29.69] | 27.42 [27.19; 27.64] | 0.00 [0.00; 0.00] |
| trays_4_c2 | 13.89 [13.39; 14.39] | 30.66 [29.99; 31.33] | 80.00 [80.00; 80.00] | 2.63 [2.43; 2.84] | 26.48 [25.99; 26.97] | 49.30 [48.35; 50.25] | 129.00 [123.49; 134.51] |
| trays_4_c2_no_balk | 51.60 [49.46; 53.74] | 81.43 [79.02; 83.84] | 209.00 [203.49; 214.51] | 2.97 [2.72; 3.22] | 29.47 [29.25; 29.69] | 54.84 [54.33; 55.34] | 0.00 [0.00; 0.00] |
| trays_4_c3 | 13.86 [13.36; 14.36] | 30.61 [29.93; 31.29] | 80.00 [80.00; 80.00] | 1.57 [1.35; 1.78] | 26.48 [25.99; 26.97] | 32.87 [32.24; 33.50] | 129.00 [123.49; 134.51] |
| trays_4_c3_no_balk | 51.56 [49.42; 53.71] | 81.40 [78.99; 83.81] | 209.00 [203.49; 214.51] | 1.87 [1.61; 2.12] | 29.47 [29.25; 29.69] | 36.57 [36.23; 36.90] | 0.00 [0.00; 0.00] |
| trays_4_c4 | 13.86 [13.36; 14.36] | 30.60 [29.91; 31.28] | 80.00 [80.00; 80.00] | 0.57 [0.35; 0.78] | 26.48 [25.99; 26.97] | 24.65 [24.18; 25.13] | 129.00 [123.49; 134.51] |
| trays_4_c4_no_balk | 51.56 [49.42; 53.70] | 81.40 [78.99; 83.81] | 209.00 [203.49; 214.51] | 0.87 [0.61; 1.12] | 29.47 [29.25; 29.69] | 27.42 [27.17; 27.68] | 0.00 [0.00; 0.00] |

## Grafy

![Čekání a odmítání](cekani_podle_pokladen.png)

![Vlny proti souběhu](vlny_vs_naraz.png)

![Využití zdrojů](vyuziti_zdroju.png)

## Podklady a omezení

- Podrobná data: `souhrn.csv`, `opakovani.csv`, `parova_porovnani.csv` a `scenare.json`.
- `priklad_stravnici.csv` obsahuje auditní stopu prvního opakování výchozí varianty.
- Rozdíl čekání při odmítání porovnává různé skupiny obsloužených. Pro čistý vliv rozvrhu slouží scénáře `no_balk`.
- Linka je jeden proud: u pultů nikdo nepředběhne toho před sebou (`pass_through`) a v L-liště je nejvýše `rail_capacity` osob s tácem; místo se uvolní, až osoba opustí linku; fronta k pokladnám je samostatná. Obě pravidla jsou odhady, ne měření. Model nepočítá doplňování táců ani možnost obejít stojícího. Volba jídla se po příchodu nemění.
- `line_places` je celková současná kapacita u pěti jídel, rozdělená rovnoměrně mezi okna. Varianty 10 a 15 míst jsou hypotetické rozšíření každého jídla na 2 či 3 osoby současně.
- `max_line_queue` je ve variantě se stanovišti součet front na tácy; `mean_line_wait` zahrnuje všechny fronty před pokladnou. Čekání před tácy zahrnuje i čekání na místo v L-liště. `exit` je čekání hotového strávníka, dokud ho předchozí osoba nepustí z linky. Podrobné veličiny jsou v CSV pod názvy `tray`, `food`, `salad`, `drink`, `exit`.
- Samoobslužnou pokladnu může použít každý; poruchy, asistence a výpadky se nemodelují.
- Systém je prázdný na začátku příchodového okna, při otevření už může být fronta. Hlavní experiment se nezahřívá.
- Náhodné počty skupin se testují scénářem `random_waves`; hlavní porovnání podmiňuje účast všech plánovaných skupin.
- Citlivostní scénáře mění vždy jeden faktor; nejde o úplný faktorový experiment ani záruku pro souběh nepříznivých změn.

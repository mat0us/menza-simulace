"""SimPy model: linka, tácy, pulty, pokladny, odmítání. Nezná grafy ani soubory.

Jak číst tento soubor (od shora dolů):
  1. Checkout, CheckoutPool  pokladny
  2. CustomerRecord          „deník“ jednoho strávníka: kdy co začal a skončil.
                             Z těchto časů `metrics.py` počítá výsledky.
  3. LineSlot                místo strávníka v řadě u pultů (zákaz předbíhání)
  4. CanteenModel            samotná menza; cesta jednoho strávníka je
                             `network_customer`, rozdělená na kroky

Čas je v minutách: 0 = otevření (11:00), záporné hodnoty = před otevřením (-5 = 10:55).

SimPy v kostce (`yield` = „tady se čeká“):
  yield env.timeout(t)    počkej t minut (obsluha trvá t)
  with res.request() as r:
      yield r             postav se do fronty ke zdroji `res` a čekej, až na tebe
                          přijde řada (po bloku `with` se místo samo uvolní)
  yield from krok()       proveď jiný krok, který sám může čekat
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable

import simpy

from .config import Scenario, ServiceNetwork
from .inputs import CustomerInput


# === 1. Pokladny ===

@dataclass(frozen=True)
class Checkout:
    checkout_id: str    # Např. "cashier_1" nebo "self_1".
    kind: str           # "regular" = obsluhuje pokladní, "self" = samoobslužná.


class CheckoutPool:
    """Společná FIFO fronta, pokladny jako tokeny v simpy.Store.

    Store.get čeká ve FIFO frontě. Nejdelší dobu volná pokladna obslouží dalšího
    strávníka. U stejných pokladen je to ekvivalent Resource(capacity=c).
    Token zároveň určuje vlastní dobu obsluhy samoobslužné pokladny.

    Jak to funguje: pokladny leží jako „žetony“ ve skladu. Kdo chce platit, žeton
    vezme (`get`); když žádný není, čeká ve společné frontě. Po zaplacení ho vrátí
    (`put`).
    """

    def __init__(self, env: simpy.Environment, cashiers: int, self_checkouts: int):
        if (cashiers < 0 or self_checkouts < 0 or cashiers + self_checkouts < 1):
            raise ValueError("Alespoň jedna pokladna musí být otevřená.")

        self.available = simpy.Store(env, capacity=cashiers + self_checkouts)
        regular = [Checkout(f"cashier_{i + 1}", "regular") for i in range(cashiers)]
        self_service = [Checkout(f"self_{i + 1}", "self") for i in range(self_checkouts)]
        self.checkouts = regular + self_service
        # Na začátku jsou všechny pokladny volné.
        self.available.items.extend(self.checkouts)


# === 2. Deník strávníka ===

@dataclass
class CustomerRecord:
    """Deník jednoho strávníka.

    Čas je `None`, dokud se daná událost nestala (nebo ji strávník vynechal,
    např. salát). Názvy polí i jejich pořadí jsou sloupce v CSV, neměnit.
    """
    customer_id: str
    source: str                           # z jaké vlny / příchodů pochází
    arrival: float                        # kdy přišel
    status: str = "in_system"             # "served" / "balked" (odešel bez oběda)
    line_start: float | None = None       # začal brát tác (první obsluha)
    line_end: float | None = None         # opustil linku, jde platit
    checkout_start: float | None = None   # začal platit
    departure: float | None = None        # zaplatil a odešel
    checkout_id: str | None = None        # u které pokladny platil
    checkout_kind: str | None = None      # "regular" nebo "self" (samoobsluha)
    tray_id: int | None = None            # u kterého místa na tácy stál
    tray_end: float | None = None         # tác má
    food_index: int | None = None         # které ze 5 jídel chce (0 až 4)
    food_start: float | None = None       # začátek / konec obsluhy u jídla
    food_end: float | None = None
    salad_start: float | None = None      # totéž u salátu (None = nebral si ho)
    salad_end: float | None = None
    drink_start: float | None = None      # totéž u pití (None = nebral si ho)
    drink_end: float | None = None

    # Čekání = čas strávený ve frontě, ne při vlastní obsluze. Součet všech složek
    # je `total_wait`, tedy číslo, které se průměruje ve výsledcích.

    @property
    def line_wait(self) -> float:
        """Čekání před pokladnou.

        Součet: před tácy + u jídla + u salátu + u pití + na výstup z linky.
        """
        return (
            float(self.line_start - self.arrival)
            + self.food_wait
            + self.salad_wait
            + self.drink_wait
            + self.exit_wait
        )

    @property
    def exit_wait(self) -> float:
        """Hotov u posledního pultu, ale nesmí předběhnout toho před sebou."""
        service_ends = (self.food_end, self.salad_end, self.drink_end)
        ends = [end for end in service_ends if end is not None]
        if not ends or self.line_end is None:
            return 0.0
        return float(self.line_end - max(ends))

    @property
    def tray_wait(self) -> float:
        """Čekání před tácy (i venku na místo v L-liště a před otevřením)."""
        if self.tray_id is None:
            return 0.0
        return float(self.line_start - self.arrival)

    @property
    def food_wait(self) -> float:
        """Čekání u pultu s jídlem (od převzetí tácu do začátku obsluhy)."""
        if self.food_start is None:
            return 0.0
        return self.food_start - self.tray_end

    @property
    def salad_wait(self) -> float:
        """Čekání u salátu (0, když si ho strávník nevzal)."""
        if self.salad_start is None:
            return 0.0
        return self.salad_start - self.food_end

    @property
    def drink_wait(self) -> float:
        """Čekání u pití (0, když si ho strávník nevzal)."""
        if self.drink_start is None:
            return 0.0
        # Pití následuje po salátu; kdo salát nebral, jde k pití rovnou od jídla.
        if self.salad_end is not None:
            arrived_at_drink = self.salad_end
        else:
            arrived_at_drink = self.food_end
        return self.drink_start - arrived_at_drink

    @property
    def checkout_wait(self) -> float:
        """Čekání na volnou pokladnu."""
        return float(self.checkout_start - self.line_end)

    @property
    def total_wait(self) -> float:
        """Celkové čekání: před pokladnou + na pokladnu."""
        return self.line_wait + self.checkout_wait

# === 3. Místo v řadě (zákaz předbíhání) ===

@dataclass
class LineSlot:
    """Poloha strávníka v jednom proudu kolem pultů (pořadí bez předbíhání).

    Pozice 0..n-1 jsou jídla, n salát, n+1 nápoje, n+2 výstup z linky. Kdo je
    vepředu, má pozici >= vlastní; po výstupu je pozice nekonečná.

    Každý strávník odkazuje na toho, kdo šel těsně před ním (`prev`), takže vzniká
    řetěz.
    """
    prev: "LineSlot | None"   # strávník těsně přede mnou (None = jsem první)
    changed: simpy.Event      # signál „posunul jsem se“; čekají na něj lidé za mnou
    pos: float = -1.0         # kde jsem: -1 = ještě u žádného pultu


# === 4. Menza ===

class CanteenModel:
    """Menza: zdroje s frontami a cesta strávníka. Odehraje se metodou `run`.

    Co v menze je (všechno jsou `simpy.Resource` s vlastní FIFO frontou):
        trays    místa na odběr táců (každé obslouží jednoho člověka naráz)
        rail     L-lišta: nejvýše `rail_capacity` lidí s tácem uvnitř (None = neomezeno)
        food     5 pultů s jídlem; `line_places` míst se rovnoměrně dělí mezi ně
        salad    pult se salátem
        drink    pult s pitím
        pool     pokladny, společná fronta (viz `CheckoutPool`)
    `line` je jednoduchá společná linka. Používá ji jen model bez sítě výdeje
    (kontrola M/M/c ve `validation.py`). Výsledek běhu je seznam `records`.
    """

    def __init__(self, scenario: Scenario, arrival_start: float = 0.0, network: ServiceNetwork | None = None):
        if not math.isfinite(arrival_start) or arrival_start > 0:
            raise ValueError(
                "Začátek simulace musí být konečný a nejpozději při otevření.")
        # Simulační hodiny.
        self.env = simpy.Environment(initial_time=arrival_start)
        self.arrival_start = arrival_start
        self.scenario = scenario
        self.line = simpy.Resource(self.env, capacity=scenario.line_places)
        self.pool = CheckoutPool(self.env, scenario.cashiers, scenario.self_checkouts)
        self.records: list[CustomerRecord] = []
        self.network = network
        if network is not None:
            self._build_service_network(network)
        self._prepare_opening()

    def _build_service_network(self, network: ServiceNetwork) -> None:
        """Postaví tácy, L-lištu a pulty (jen když je zadaná síť výdeje)."""
        scenario = self.scenario
        food_count = len(network.food_names)

        if scenario.line_places % food_count or scenario.line_places < food_count:
            raise ValueError("Kapacita jídel musí být kladným násobkem počtu oken.")
        
        # Odběr táců: každé místo obslouží jednoho člověka naráz.
        self.trays = [simpy.Resource(self.env, 1)
                      for _ in range(scenario.tray_stations)]
        
        # L-lišta: nejvýše `rail_capacity` lidí s tácem uvnitř; None = bez omezení.
        if scenario.rail_capacity is not None:
            self.rail = simpy.Resource(self.env, scenario.rail_capacity)
        else:
            self.rail = None
        # Poslední člověk v řadě u pultů (na něj se napojí další).
        self.line_tail: LineSlot | None = None
        # Pět pultů s jídlem. `line_places` (celkem míst u pultů) se mezi ně dělí
        # rovnoměrně: 5 míst = 1 u každého jídla, 10 = 2 u každého.
        # S L-lištou (22) to nesouvisí.
        places_per_food = scenario.line_places // food_count
        self.food = [simpy.Resource(self.env, places_per_food)
                     for _ in range(food_count)]
        self.salad = simpy.Resource(self.env, network.salad_places)
        self.drink = simpy.Resource(self.env, network.drink_places)

    def _prepare_opening(self) -> None:
        """Před otevřením nikdo neobsluhuje: lidé čekají na událost `opened`."""
        # Kolik lidí právě čeká před zavřenými dveřmi.
        self.before_opening = 0
        # Kladná kapacita čeká na otevření, ale před 11:00 ji nikdo neobsadí.
        # `opened` = „dveře se otevřely“; čekají na ni všichni, kdo přišli dřív.
        self.opened = self.env.event()
        if self.arrival_start == 0:
            self.opened.succeed()
        else:
            self.env.process(self.open_at_zero())

    def open_at_zero(self):
        """Počká do času 0 (11:00) a „odemkne dveře“, tím probudí všechny čekající."""
        yield self.env.timeout(-self.env.now)
        self.opened.succeed()

    # --- Běh simulace ---

    def run(self, entries: Iterable[CustomerInput],
            horizon: float) -> list[CustomerRecord]:
        """Odehraje celý den a vrátí deníky všech strávníků."""
        entries = sorted(entries, key=lambda e: (e.arrival, e.customer_id))
        self._check_entries(entries, horizon)
        self.env.process(self.arrivals(entries))
        # Běží, dokud neodejde poslední člověk; čekání se nikde neořízne.
        self.env.run()
        self._check_finished(entries)
        return self.records

    def arrivals(self, entries: list[CustomerInput]):
        """Pouští strávníky do menzy: každého v jeho čase příchodu spustí."""
        for entry in entries:
            yield self.env.timeout(entry.arrival - self.env.now)
            self.env.process(self.customer(entry))

    def _check_entries(self, entries: list[CustomerInput], horizon: float) -> None:
        """Kontrola vstupů před během: unikátní ID, příchody v okně, rozumné doby."""
        unique_ids = {entry.customer_id for entry in entries}
        if len(unique_ids) != len(entries):
            raise ValueError("Identifikátory strávníků musí být jedinečné.")
        for entry in entries:
            in_window = self.arrival_start <= entry.arrival < horizon
            if not math.isfinite(entry.arrival) or not in_window:
                raise ValueError("Příchod mimo pozorovací okno; prodlužte horizont.")
            durations = (
                entry.line_duration, entry.tray_duration,
                entry.salad_duration, entry.drink_duration,
                entry.payment_duration, entry.self_payment_duration,
            )
            if any(not math.isfinite(x) or x < 0 for x in durations):
                raise ValueError("Doby obsluhy musí být konečné a nezáporné.")
            if self.network is not None:
                food = entry.food_index
                valid = isinstance(food, int) and 0 <= food < len(self.food)
                if not valid:
                    raise ValueError("Neznámá volba jídla.")

    def _check_finished(self, entries: list[CustomerInput]) -> None:
        """Kontrola po běhu: všichni obslouženi či odmítnuti, všechny zdroje volné."""
        assert len(self.records) == len(entries)
        assert all(record.status in {"served", "balked"} for record in self.records)
        assert self.line.count == 0 and not self.line.queue
        assert len(self.pool.available.items) == len(self.pool.checkouts)
        if self.network is not None:
            resources = (*self.trays, *self.food, self.salad, self.drink)
            assert all(res.count == 0 and not res.queue for res in resources)
            assert self.rail is None or (self.rail.count == 0 and not self.rail.queue)

    # --- Cesta jednoho strávníka ---

    def customer(self, entry: CustomerInput):
        """Vstup strávníka: vybere cestu podle toho, zda je zadaná síť výdeje."""
        if self.network is not None:
            yield from self.network_customer(entry)
        else:
            yield from self.simple_customer(entry)

    def network_customer(self, entry: CustomerInput):
        """Místo v L-liště, tác, jedno jídlo, volitelně salát a nápoj, pokladna.

        Fronta před tácy stojí venku (schody); do linky se vejde nejvýše
        `rail_capacity` osob s tácem. Místo se uvolní, až osoba opustí linku
        (fronta k pokladnám je samostatná). U pultů nikdo nepředběhne toho před
        sebou (`pass_through`). Salát a nápoj jsou nezávislé volby; kdo je nechce,
        zdroj přeskočí.

        Kroky (každý je níže jako samostatná metoda):
          1. odmítnutí        2. čekání před otevřením     3. místo v L-liště
          4. tác              5. pulty                     6. odchod z linky
          7. pokladna
        """
        record = CustomerRecord(entry.customer_id, entry.source, self.env.now,
                                food_index=entry.food_index)
        self.records.append(record)

        # 1. Venku čeká moc lidí: odchází bez oběda (rozhoduje se jen jednou, hned).
        if self._would_balk():
            record.status = "balked"
            return
        # 2. Před otevřením čekám u dveří.
        yield from self._wait_for_opening()
        # 3. Místo v L-liště.
        seat = yield from self._enter_rail()
        # 4. Tác.
        yield from self._take_tray(entry, record)
        # 5. Pulty: jídlo, volitelně salát a pití.
        slot = yield from self._walk_counters(entry, record)
        # 6. Odchod z linky; za posledním pultem se místo v L-liště uvolní.
        self._leave_line(slot, record)
        if seat is not None:
            self.rail.release(seat)
        # 7. Pokladna.
        yield from self._pay(entry, record)

    # Kroky cesty strávníka (v pořadí, v jakém se provádějí).

    def _tray_load(self, tray_index: int) -> int:
        """Kolik lidí je u daného místa na tácy (obsluhovaní + čekající)."""
        tray = self.trays[tray_index]
        return tray.count + len(tray.queue)

    def _least_loaded_tray(self) -> int:
        """Číslo nejméně zaplněného místa na tácy."""
        return min(range(len(self.trays)), key=self._tray_load)

    def _waiting_outside(self) -> int:
        """Kolik lidí čeká venku: na místo v L-liště, u táců a před otevřením.

        Počítají se jen čekající, ne ti, které už někdo obsluhuje.
        """
        waiting_for_rail = 0
        if self.rail is not None:
            waiting_for_rail = len(self.rail.queue)
        waiting_for_trays = sum(len(tray.queue) for tray in self.trays)
        return waiting_for_rail + waiting_for_trays + self.before_opening

    def _would_balk(self) -> bool:
        """1. Odejde strávník bez oběda?

        Ano, pokud by musel čekat a venku už čeká `balk_limit` lidí (nebo víc).
        """
        outside = self._waiting_outside()
        tray = self.trays[self._least_loaded_tray()]
        rail_full = self.rail is not None and self.rail.count >= self.rail.capacity
        would_wait = (self.env.now < 0 or outside > 0 or rail_full
                      or tray.count >= tray.capacity)
        limit = self.scenario.balk_limit
        return would_wait and limit is not None and outside >= limit

    def _wait_for_opening(self):
        """2. Před otevřením čekám u dveří; po otevření jdu v původním pořadí (FIFO)."""
        if self.env.now < 0 or self.before_opening:
            self.before_opening += 1
            yield self.opened
            self.before_opening -= 1

    def _enter_rail(self):
        """3. Místo v L-liště (jeden z `rail_capacity` „žetonů“); než je volné, čekám.

        Vrací žeton (None, když L-lišta není omezená); vrátí se při odchodu z linky.
        """
        seat = self.rail.request() if self.rail is not None else None
        if seat is not None:
            yield seat
        return seat

    def _take_tray(self, entry: CustomerInput, record: CustomerRecord):
        """4. Tác: stoupnu si k nejméně zaplněnému místu a vezmu tác."""
        # Volí se znovu: za dobu čekání na místo v L-liště se fronty změnily.
        tray_id = self._least_loaded_tray()
        record.tray_id = tray_id
        with self.trays[tray_id].request() as request:
            yield request
            # První obsluha = vyzvednutí tácu.
            record.line_start = self.env.now
            yield self.env.timeout(entry.tray_duration)
            record.tray_end = self.env.now

    def _walk_counters(self, entry: CustomerInput, record: CustomerRecord):
        """5. Pulty bez předbíhání: jídlo, volitelně salát a pití, nakonec výstup.

        Vrací `LineSlot` strávníka (jeho místo v řadě).
        """
        food_count = len(self.food)
        # Pozice v řadě: pulty s jídlem 0..4, pak salát, pití a výstup z linky.
        salad_position = food_count
        drink_position = food_count + 1
        exit_position = food_count + 2

        # Zařadím se za posledního v řadě.
        slot = LineSlot(self.line_tail, self.env.event())
        self.line_tail = slot
        yield from self.visit(slot, entry.food_index, self.food[entry.food_index],
                              entry.line_duration, record, "food")
        if entry.takes_salad:
            yield from self.visit(slot, salad_position, self.salad,
                                  entry.salad_duration, record, "salad")
        if entry.takes_drink:
            yield from self.visit(slot, drink_position, self.drink,
                                  entry.drink_duration, record, "drink")
        # Výstup z linky ve stejném pořadí, v jakém osoby přišly.
        yield from self.move_to(slot, exit_position)
        return slot

    def _leave_line(self, slot: LineSlot, record: CustomerRecord) -> None:
        """6. Odcházím z linky: nikoho za sebou už neblokuji a jdu k pokladnám."""
        slot.pos = math.inf
        self._wake_followers(slot)
        # Příchod ke společné frontě pokladen.
        record.line_end = self.env.now

    def _pay(self, entry: CustomerInput, record: CustomerRecord):
        """7. Pokladna: společná fronta, vezmu volnou pokladnu, zaplatím a vrátím ji."""
        env = self.env
        checkout = yield self.pool.available.get()
        record.checkout_start = env.now
        record.checkout_id = checkout.checkout_id
        record.checkout_kind = checkout.kind
        if checkout.kind == "self":
            duration = entry.self_payment_duration
        else:
            duration = entry.payment_duration
        yield env.timeout(duration)
        record.departure, record.status = env.now, "served"
        yield self.pool.available.put(checkout)

    # --- Pulty a zákaz předbíhání ---

    def visit(self, slot: LineSlot, target: int, resource: simpy.Resource,
              duration: float, record: CustomerRecord, name: str):
        """Návštěva jednoho pultu: nejdřív smím dojít (`move_to`), pak čekám na volné
        místo a obsluha trvá `duration`.

        Do deníku se zapíše `<name>_start` a `<name>_end` (např. food_start, food_end).
        """
        yield from self.move_to(slot, target)
        with resource.request() as request:
            # Čekám ve frontě u pultu.
            yield request
            setattr(record, f"{name}_start", self.env.now)
            # Obsluha.
            yield self.env.timeout(duration)
            setattr(record, f"{name}_end", self.env.now)

    def move_to(self, slot: LineSlot, target: int):
        """Postup k pultu `target`; nelze předběhnout osobu před sebou.

        Pravidlo: k pultu číslo `target` smím, až ten přede mnou stojí u pultu
        `target` nebo dál. Kdo chce pult dřívější než ten před ním, projde hned;
        kdo chce pozdější, čeká, dokud ten před ním nepostoupí.
        Vypíná se volbou `pass_through = False`.
        """
        if self.scenario.pass_through:
            while slot.prev is not None and slot.prev.pos < target:
                # Čekám, až se ten přede mnou posune.
                yield slot.prev.changed
            if slot.prev is not None and slot.prev.pos == math.inf:
                # Řetěz se nesmí donekonečna držet v paměti.
                slot.prev = None
        if target > slot.pos:
            slot.pos = target
            self._wake_followers(slot)

    def _wake_followers(self, slot: LineSlot) -> None:
        """Dá vědět lidem za mnou, že jsem se posunul (`succeed` je probudí),
        a připraví novou událost pro můj příští posun."""
        event, slot.changed = slot.changed, self.env.event()
        event.succeed()

    # --- Jednoduchý model bez sítě výdeje ---

    def simple_customer(self, entry: CustomerInput):
        """Zjednodušená cesta: jedna společná linka a pokladna (bez táců a pultů).

        Používá se, když není zadaná síť výdeje, hlavně pro kontrolu M/M/c ve
        `validation.py`. Hlavní experimenty používají `network_customer`.
        """
        env = self.env
        record = CustomerRecord(entry.customer_id, entry.source, env.now)
        self.records.append(record)
        # Práh 0 znamená zákaz čekání, nikoliv odmítnutí i při volné lince.
        queue_size = len(self.line.queue) + self.before_opening
        would_wait = (env.now < 0 or self.line.count >= self.line.capacity
                      or queue_size > 0)
        limit = self.scenario.balk_limit
        if would_wait and limit is not None and queue_size >= limit:
            record.status = "balked"
            return
        yield from self._wait_for_opening()
        with self.line.request() as request:
            # Čekám na volné místo v lince.
            yield request
            record.line_start = env.now
            # Vlastní obsluha.
            yield env.timeout(entry.line_duration)
            record.line_end = env.now
        yield from self._pay(entry, record)

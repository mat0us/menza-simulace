"""SimPy model: linka, tácy, pulty, pokladny, odmítání. Nezná grafy ani soubory."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable

import simpy

from .config import Scenario, ServiceNetwork
from .inputs import CustomerInput


@dataclass(frozen=True)
class Checkout:
    checkout_id: str
    kind: str


class CheckoutPool:
    """Společná FIFO fronta, pokladny jako tokeny v simpy.Store.

    Store.get čeká ve FIFO frontě. Nejdelší dobu volná pokladna obslouží dalšího
    strávníka. U stejných pokladen je to ekvivalent Resource(capacity=c).
    Token zároveň určuje vlastní dobu obsluhy samoobslužné pokladny.
    """

    def __init__(self, env: simpy.Environment, cashiers: int, self_checkouts: int):
        if cashiers < 0 or self_checkouts < 0 or cashiers + self_checkouts < 1:
            raise ValueError("Alespoň jedna pokladna musí být otevřená.")
        self.available = simpy.Store(env, capacity=cashiers + self_checkouts)
        self.checkouts = [Checkout(f"cashier_{i + 1}", "regular") for i in range(cashiers)]
        self.checkouts += [Checkout(f"self_{i + 1}", "self") for i in range(self_checkouts)]
        self.available.items.extend(self.checkouts)


@dataclass
class CustomerRecord:
    customer_id: str
    source: str
    arrival: float
    status: str = "in_system"
    line_start: float | None = None
    line_end: float | None = None
    checkout_start: float | None = None
    departure: float | None = None
    checkout_id: str | None = None
    checkout_kind: str | None = None
    tray_id: int | None = None
    tray_end: float | None = None
    food_index: int | None = None
    food_start: float | None = None
    food_end: float | None = None
    salad_start: float | None = None
    salad_end: float | None = None
    drink_start: float | None = None
    drink_end: float | None = None

    @property
    def line_wait(self) -> float:
        return (float(self.line_start - self.arrival) + self.food_wait + self.salad_wait + self.drink_wait
                + self.exit_wait)

    @property
    def exit_wait(self) -> float:
        """Hotov u posledního pultu, ale nesmí předběhnout toho před sebou."""
        ends = [e for e in (self.food_end, self.salad_end, self.drink_end) if e is not None]
        return float(self.line_end - max(ends)) if ends and self.line_end is not None else 0.0

    @property
    def tray_wait(self) -> float:
        return float(self.line_start - self.arrival) if self.tray_id is not None else 0.0

    @property
    def food_wait(self) -> float:
        return self.food_start - self.tray_end if self.food_start is not None else 0.0

    @property
    def salad_wait(self) -> float:
        return self.salad_start - self.food_end if self.salad_start is not None else 0.0

    @property
    def drink_wait(self) -> float:
        return self.drink_start - (self.salad_end if self.salad_end is not None else self.food_end) if self.drink_start is not None else 0.0

    @property
    def checkout_wait(self) -> float:
        return float(self.checkout_start - self.line_end)

    @property
    def total_wait(self) -> float:
        return self.line_wait + self.checkout_wait


@dataclass
class LineSlot:
    """Poloha strávníka v jednom proudu kolem pultů (pořadí bez předbíhání).

    Pozice 0..n-1 jsou jídla, n salát, n+1 nápoje, n+2 výstup z linky. Kdo je
    vepředu, má pozici >= vlastní; po výstupu je pozice nekonečná.
    """
    prev: "LineSlot | None"
    changed: simpy.Event
    pos: float = -1.0


class CanteenModel:
    def __init__(self, scenario: Scenario, arrival_start: float = 0.0, network: ServiceNetwork | None = None):
        if not math.isfinite(arrival_start) or arrival_start > 0:
            raise ValueError("Začátek simulace musí být konečný a nejpozději při otevření.")
        self.env = simpy.Environment(initial_time=arrival_start)
        self.arrival_start = arrival_start
        self.scenario = scenario
        self.line = simpy.Resource(self.env, capacity=scenario.line_places)
        self.pool = CheckoutPool(self.env, scenario.cashiers, scenario.self_checkouts)
        self.records: list[CustomerRecord] = []
        self.network = network
        if network is not None:
            n = len(network.food_names)
            if scenario.line_places % n or scenario.line_places < n:
                raise ValueError("Kapacita jídel musí být kladným násobkem počtu oken.")
            self.trays = [simpy.Resource(self.env, 1) for _ in range(scenario.tray_stations)]
            self.rail = (simpy.Resource(self.env, scenario.rail_capacity)
                         if scenario.rail_capacity is not None else None)
            self.line_tail: LineSlot | None = None
            self.food = [simpy.Resource(self.env, scenario.line_places // n) for _ in range(n)]
            self.salad = simpy.Resource(self.env, network.salad_places)
            self.drink = simpy.Resource(self.env, network.drink_places)
        self.before_opening = 0
        # Kladná kapacita čeká na otevření, ale před 11:00 ji nikdo neobsadí.
        self.opened = self.env.event()
        if arrival_start == 0:
            self.opened.succeed()
        else:
            self.env.process(self.open_at_zero())

    def open_at_zero(self):
        yield self.env.timeout(-self.env.now)
        self.opened.succeed()

    def customer(self, entry: CustomerInput):
        if self.network is not None:
            yield from self.network_customer(entry)
            return
        env, scenario = self.env, self.scenario
        record = CustomerRecord(entry.customer_id, entry.source, env.now)
        self.records.append(record)
        # Práh 0 znamená zákaz čekání, nikoliv odmítnutí i při volné lince.
        queue_size = len(self.line.queue) + self.before_opening
        would_wait = env.now < 0 or self.line.count >= self.line.capacity or queue_size > 0
        if would_wait and scenario.balk_limit is not None and queue_size >= scenario.balk_limit:
            record.status = "balked"
            return
        if env.now < 0 or self.before_opening:
            self.before_opening += 1
            yield self.opened  # FIFO callbacks zachovají pořadí před otevřením.
            self.before_opening -= 1
        with self.line.request() as request:
            yield request
            record.line_start = env.now
            yield env.timeout(entry.line_duration)
            record.line_end = env.now
        checkout = yield self.pool.available.get()
        record.checkout_start = env.now
        record.checkout_id, record.checkout_kind = checkout.checkout_id, checkout.kind
        duration = entry.self_payment_duration if checkout.kind == "self" else entry.payment_duration
        yield env.timeout(duration)
        record.departure = env.now
        record.status = "served"
        yield self.pool.available.put(checkout)

    def move_to(self, slot: LineSlot, target: int):
        """Postup k pultu `target`; nelze předběhnout osobu před sebou."""
        if self.scenario.pass_through:
            while slot.prev is not None and slot.prev.pos < target:
                yield slot.prev.changed
            if slot.prev is not None and slot.prev.pos == math.inf:
                slot.prev = None  # Řetěz se nesmí donekonečna držet v paměti.
        if target > slot.pos:
            slot.pos = target
            event, slot.changed = slot.changed, self.env.event()
            event.succeed()

    def visit(self, slot: LineSlot, target: int, resource: simpy.Resource, duration: float,
              record: CustomerRecord, name: str):
        yield from self.move_to(slot, target)
        with resource.request() as request:
            yield request
            setattr(record, f"{name}_start", self.env.now)
            yield self.env.timeout(duration)
            setattr(record, f"{name}_end", self.env.now)

    def network_customer(self, entry: CustomerInput):
        """Místo v L-liště, tác, jedno jídlo, volitelně salát a nápoj, pokladna.

        Fronta před tácy stojí venku (schody); do linky se vejde nejvýše
        `rail_capacity` osob s tácem. Místo se uvolní, až osoba opustí linku (fronta k pokladnám je samostatná).
        U pultů nikdo nepředběhne toho před sebou (`pass_through`). Salát a
        nápoj jsou nezávislé volby; kdo je nechce, zdroj přeskočí.
        """
        env, scenario, n = self.env, self.scenario, len(self.food)
        record = CustomerRecord(entry.customer_id, entry.source, env.now, food_index=entry.food_index)
        self.records.append(record)

        def load(i: int) -> int:
            return self.trays[i].count + len(self.trays[i].queue)

        tray_id = min(range(len(self.trays)), key=load)
        tray = self.trays[tray_id]
        outside = (len(self.rail.queue) if self.rail else 0) + sum(len(r.queue) for r in self.trays) + self.before_opening
        rail_full = self.rail is not None and self.rail.count >= self.rail.capacity
        would_wait = env.now < 0 or outside > 0 or rail_full or tray.count >= tray.capacity
        if would_wait and scenario.balk_limit is not None and outside >= scenario.balk_limit:
            record.status = "balked"
            return
        if env.now < 0 or self.before_opening:
            self.before_opening += 1
            yield self.opened
            self.before_opening -= 1
        seat = self.rail.request() if self.rail else None
        if seat is not None:
            yield seat
        record.tray_id = tray_id = min(range(len(self.trays)), key=load)
        with self.trays[tray_id].request() as request:
            yield request
            record.line_start = env.now  # První obsluha = vyzvednutí tácu.
            yield env.timeout(entry.tray_duration)
            record.tray_end = env.now
        slot = LineSlot(self.line_tail, env.event())
        self.line_tail = slot
        yield from self.visit(slot, entry.food_index, self.food[entry.food_index], entry.line_duration, record, "food")
        if entry.takes_salad:
            yield from self.visit(slot, n, self.salad, entry.salad_duration, record, "salad")
        if entry.takes_drink:
            yield from self.visit(slot, n + 1, self.drink, entry.drink_duration, record, "drink")
        yield from self.move_to(slot, n + 2)  # Výstup z linky ve stejném pořadí, v jakém osoby přišly.
        slot.pos = math.inf
        event, slot.changed = slot.changed, env.event()
        event.succeed()
        record.line_end = env.now  # Příchod ke společné frontě pokladen.
        if seat is not None:
            self.rail.release(seat)  # Za posledním pultem osoba z L-lišty odchází.
        checkout = yield self.pool.available.get()
        record.checkout_start = env.now
        record.checkout_id, record.checkout_kind = checkout.checkout_id, checkout.kind
        yield env.timeout(entry.self_payment_duration if checkout.kind == "self" else entry.payment_duration)
        record.departure, record.status = env.now, "served"
        yield self.pool.available.put(checkout)

    def arrivals(self, entries: list[CustomerInput]):
        for entry in entries:
            yield self.env.timeout(entry.arrival - self.env.now)
            self.env.process(self.customer(entry))

    def run(self, entries: Iterable[CustomerInput], horizon: float) -> list[CustomerRecord]:
        entries = sorted(entries, key=lambda entry: (entry.arrival, entry.customer_id))
        if len({entry.customer_id for entry in entries}) != len(entries):
            raise ValueError("Identifikátory strávníků musí být jedinečné.")
        for entry in entries:
            if not math.isfinite(entry.arrival) or not self.arrival_start <= entry.arrival < horizon:
                raise ValueError("Příchod mimo pozorovací okno; prodlužte horizont.")
            if any(not math.isfinite(x) or x < 0 for x in (
                    entry.line_duration, entry.payment_duration, entry.self_payment_duration,
                    entry.tray_duration, entry.salad_duration, entry.drink_duration)):
                raise ValueError("Doby obsluhy musí být konečné a nezáporné.")
            if self.network and (not isinstance(entry.food_index, int) or not 0 <= entry.food_index < len(self.food)):
                raise ValueError("Neznámá volba jídla.")
        self.env.process(self.arrivals(entries))
        self.env.run()  # Úplné vyprázdnění; žádné pravostranné cenzorování čekání.
        assert len(self.records) == len(entries)
        assert all(record.status in {"served", "balked"} for record in self.records)
        assert self.line.count == 0 and not self.line.queue
        assert len(self.pool.available.items) == len(self.pool.checkouts)
        if self.network:
            assert all(r.count == 0 and not r.queue for r in (*self.trays, *self.food, self.salad, self.drink))
            assert self.rail is None or (self.rail.count == 0 and not self.rail.queue)
        return self.records

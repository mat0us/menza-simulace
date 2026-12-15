"""Deterministické kontroly modelu; statistické ověření M/M/c spouští `python -m menza validate`."""
import math
import json
import tempfile
import unittest
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from menza.config import BackgroundPeriod, Scenario, SimulationConfig, Wave, clock_time, load_config
from menza.distributions import Distribution
from menza.experiments import build_scenarios
from menza.inputs import CustomerInput, generate_inputs
from menza.metrics import confidence_interval, maximum_queue, occupied_time, summarize_run
from menza.model import CanteenModel
from menza.outputs import write_json
from menza.validation import erlang_c_wait


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.config = SimulationConfig()
        self.scenario = Scenario("test", "test", 1, 1, None)

    def people(self, count, arrival=0.0, line=1.0, payment=2.0, self_payment=0.5):
        return [CustomerInput(f"person_{i:03d}", "test", arrival, line, payment, self_payment)
                for i in range(count)]

    def run_model(self, entries, scenario=None, horizon=120.0):
        scenario = scenario or self.scenario
        records = CanteenModel(scenario).run(entries, horizon)
        metrics = summarize_run(records, replace(self.config, horizon=horizon), scenario)
        return records, metrics

    def test_no_arrivals(self):
        records, metrics = self.run_model([])
        self.assertEqual(records, [])
        self.assertEqual(metrics["arrivals"], 0)
        self.assertEqual(metrics["line_utilization"], 0)
        self.assertTrue(math.isnan(metrics["mean_wait"]))

    def test_one_customer_no_wait_and_exact_utilization(self):
        records, metrics = self.run_model(self.people(1), horizon=10)
        self.assertEqual(records[0].departure, 3)
        self.assertEqual(metrics["mean_wait"], 0)
        self.assertAlmostEqual(metrics["line_utilization"], 0.1)
        self.assertAlmostEqual(metrics["checkout_utilization"], 0.2)

    def test_two_serial_stations_and_fifo(self):
        records, metrics = self.run_model(self.people(3))
        self.assertEqual([r.line_start for r in records], [0, 1, 2])
        self.assertEqual([r.checkout_start for r in records], [1, 3, 5])
        self.assertEqual([r.total_wait for r in records], [0, 2, 4])
        self.assertEqual(metrics["mean_wait"], 2)
        self.assertEqual(metrics["max_line_queue"], 2)
        self.assertEqual(metrics["max_checkout_queue"], 1)

    def test_balking_threshold_and_conservation(self):
        records, metrics = self.run_model(self.people(5), replace(self.scenario, balk_limit=1))
        self.assertEqual([r.status for r in records], ["served", "served", "balked", "balked", "balked"])
        self.assertEqual(metrics["arrivals"], metrics["served"] + metrics["balked"])
        self.assertEqual(metrics["max_line_queue"], 1)

    def test_zero_threshold_accepts_idle_capacity(self):
        _, metrics = self.run_model(self.people(5), replace(self.scenario, line_places=2, balk_limit=0))
        self.assertEqual(metrics["served"], 2)
        self.assertEqual(metrics["balked"], 3)
        self.assertEqual(metrics["max_line_queue"], 0)

    def test_high_capacity_removes_wait(self):
        _, metrics = self.run_model(self.people(20), replace(self.scenario, cashiers=20, line_places=20))
        self.assertEqual(metrics["mean_wait"], 0)
        self.assertEqual(metrics["max_checkout_queue"], 0)
        self.assertEqual(metrics["max_line_queue"], 0)

    def test_zero_service_does_not_create_phantom_queues(self):
        _, metrics = self.run_model(self.people(20, line=0, payment=0))
        self.assertEqual(metrics["mean_wait"], 0)
        self.assertEqual(metrics["max_line_queue"], 0)
        self.assertEqual(metrics["max_checkout_queue"], 0)

    def test_overload_is_drained_and_window_utilization_is_clipped(self):
        records, metrics = self.run_model(self.people(3, line=0, payment=10), horizon=1)
        self.assertEqual([r.departure for r in records], [10, 20, 30])
        self.assertEqual(metrics["drain_time"], 29)
        self.assertEqual(metrics["in_system_at_close"], 3)
        self.assertEqual(metrics["checkout_utilization"], 1)
        self.assertEqual(metrics["mean_wait"], 10)

    def test_self_checkout_uses_own_service_time_and_shared_fifo(self):
        scenario = replace(self.scenario, line_places=4, self_checkouts=1)
        records, metrics = self.run_model(self.people(4, line=0, payment=4, self_payment=1), scenario, horizon=10)
        self.assertEqual([r.checkout_start for r in records], [0, 0, 1, 2])
        self.assertEqual([r.departure for r in records], [4, 1, 2, 3])
        self.assertEqual([r.checkout_kind for r in records], ["regular", "self", "self", "self"])
        self.assertAlmostEqual(metrics["regular_utilization"], 0.4)
        self.assertAlmostEqual(metrics["self_utilization"], 0.3)

    def test_more_cashiers_and_slower_payments(self):
        entries = self.people(30, line=0, payment=1)
        _, one = self.run_model(entries)
        _, two = self.run_model(entries, replace(self.scenario, cashiers=2))
        _, slow = self.run_model([replace(entry, payment_duration=2) for entry in entries])
        self.assertLess(two["mean_wait"], one["mean_wait"])
        self.assertGreater(slow["mean_wait"], one["mean_wait"])

    def test_invalid_customer_input(self):
        for entry in (replace(self.people(1)[0], arrival=120),
                      replace(self.people(1)[0], payment_duration=-1),
                      replace(self.people(1)[0], line_duration=math.nan)):
            with self.assertRaises(ValueError):
                self.run_model([entry])
        with self.assertRaises(ValueError):
            self.run_model([self.people(1)[0]] * 2)

    def test_preopening_wait_fifo_and_open_time_utilization(self):
        entries = [replace(self.people(1, line=2, payment=1)[0], customer_id=str(i), arrival=at)
                   for i, at in enumerate((-5, -2, 0))]
        records = CanteenModel(self.scenario, -5).run(entries, 10)
        self.assertEqual([r.line_start for r in records], [0, 2, 4])
        self.assertEqual([r.departure for r in records], [3, 5, 7])
        metrics = summarize_run(records, replace(self.config, arrival_start=-5, horizon=10), self.scenario)
        self.assertEqual(metrics['arrivals'], 3)
        self.assertAlmostEqual(metrics['mean_wait'], 13 / 3)
        self.assertAlmostEqual(metrics['line_utilization'], 0.6)
        self.assertAlmostEqual(metrics['checkout_utilization'], 0.3)

    def test_preopening_balking_counts_every_waiter(self):
        scenario = replace(self.scenario, line_places=12, balk_limit=2)
        records = CanteenModel(scenario, -5).run(self.people(4, arrival=-1), 10)
        self.assertEqual([r.status for r in records], ['served', 'served', 'balked', 'balked'])
        self.assertTrue(all(r.line_start == 0 for r in records if r.status == 'served'))
        scenario = replace(scenario, balk_limit=0)
        entries = [replace(self.people(1)[0], arrival=-1), replace(self.people(1)[0], customer_id='at_open')]
        records = CanteenModel(scenario, -5).run(entries, 10)
        self.assertEqual([r.status for r in records], ['balked', 'served'])

    def test_exact_interval_arithmetic(self):
        self.assertEqual(occupied_time([(0, 4), (2, 7)], 3, 5), 3)
        self.assertEqual(maximum_queue([(0, 1), (1, 2), (1, 1)]), 1)
        self.assertEqual(maximum_queue([(0, 2), (1, 3)]), 2)


class InputAndStatisticsTests(unittest.TestCase):
    def setUp(self):
        self.config = SimulationConfig()
        self.scenario = Scenario("test", "test", 3, 12, 80)

    def test_reproducibility_and_common_inputs(self):
        a, _ = generate_inputs(self.config, self.scenario, 123)
        b, _ = generate_inputs(self.config, replace(self.scenario, cashiers=5, balk_limit=0), 123)
        self.assertEqual(a, b)
        self.assertNotEqual(a, generate_inputs(self.config, self.scenario, 124)[0])

    def test_opening_hours_bound_full_day_and_keep_peak_comparable(self):
        for day, close, duration in (("mon_thu", "15:00", 240), ("friday", "13:30", 150)):
            config = self.config.for_day(day, full_day=True)
            self.assertEqual(config.horizon, duration)
            self.assertEqual(clock_time(config.opening_period.open_minute), "11:00")
            self.assertEqual(clock_time(config.opening_period.close_minute), close)
            entries, _ = generate_inputs(config, self.scenario, 123)
            self.assertTrue(all(0 <= r.arrival < duration for r in entries))
            self.assertTrue(any(r.arrival > 120 for r in entries))
            peak = self.config.for_day(day)
            self.assertEqual(peak.horizon, 120)
            self.assertEqual(generate_inputs(peak, self.scenario, 123),
                             generate_inputs(self.config, self.scenario, 123))

    def test_late_inputs_and_invalid_opening_hours_are_rejected(self):
        friday = self.config.for_day("friday", full_day=True)
        for config in (replace(friday, horizon=151), replace(friday, operating_day="saturday"),
                       replace(friday, opening_hours=()),
                       replace(friday, opening_hours=(replace(friday.opening_period, close_minute=600),))):
            with self.assertRaises(ValueError):
                generate_inputs(config, self.scenario, 123)
        for at in (-0.01, 150, 151):
            with self.assertRaises(ValueError):
                CanteenModel(self.scenario).run([CustomerInput("late", "test", at, 1, 1, 1)], friday.horizon)

    def test_wave_crossing_close_is_filtered_before_comparison(self):
        config = replace(self.config.for_day('friday', full_day=True), waves=(Wave(145, 100, 1),))
        a, _ = generate_inputs(config, self.scenario, 123)
        b, _ = generate_inputs(config, replace(self.scenario, wave_pattern='simultaneous'), 123)
        self.assertTrue(all(r.arrival < 150 for r in a))
        self.assertEqual({r.customer_id for r in a}, {r.customer_id for r in b})

    def test_population_data_units_and_derived_demand(self):
        config = load_config(Path('konfigurace.json'))
        source = json.loads(Path('data/mendelu_populace.json').read_text())
        verified = {r['code']: r['full_time_studies_2025'] for r in source['faculties']}
        self.assertEqual(config.population_demand.full_time_studies,
                         {key: verified[key] for key in ('AF', 'LDF', 'PEF')})
        self.assertEqual(sum(config.population_demand.full_time_studies.values()), 6687)
        self.assertAlmostEqual(sum(config.wave_means), 6687 * .35 * .25 * .47)
        self.assertAlmostEqual(config.background_periods[0].rate_per_minute, 6687 * .35 * .25 * .53 / 240 + .2)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'config.json'
            write_json(path, asdict(config))
            self.assertEqual(config, load_config(path))

    def test_actual_profile_preopening_and_closure_preserve_paired_people(self):
        config = load_config(Path('konfigurace.json'))
        for day, count in (('mon_thu', 3), ('friday', 2)):
            full = config.for_day(day, full_day=True)
            a, active = generate_inputs(full, self.scenario, 123)
            b, _ = generate_inputs(full, replace(self.scenario, wave_pattern='simultaneous'), 123)
            self.assertEqual(active, count)
            self.assertTrue(any(-5 <= r.arrival < 0 for r in a))
            self.assertTrue(all(-5 <= r.arrival < full.horizon for r in a))
            by_id = {r.customer_id: r for r in b}
            self.assertEqual({r.customer_id for r in a}, set(by_id))
            for r in a:
                self.assertEqual(replace(r, arrival=by_id[r.customer_id].arrival), by_id[r.customer_id])
            scenario = replace(self.scenario, line_places=config.line_places)
            records = CanteenModel(scenario, -5, config.service_network).run(a, full.horizon)
            metrics = summarize_run(records, full, scenario)
            self.assertEqual(metrics['arrivals'], len(a))
            self.assertEqual(metrics['arrivals'], metrics['served'] + metrics['balked'])
            self.assertTrue(all(r.line_start >= 0 for r in records if r.status == 'served'))
        self.assertEqual(generate_inputs(config.for_day('mon_thu'), self.scenario, 123),
                         generate_inputs(config.for_day('friday'), self.scenario, 123))

    def test_invalid_population_shares_and_empty_demand(self):
        config = load_config(Path('konfigurace.json'))
        for demand in (replace(config.population_demand, campus_presence=1.1),
                       replace(config.population_demand, continuous_share=.8),
                       replace(config.population_demand, wave_shares=(.47,)),
                       replace(config.population_demand, day_factors={})):
            with self.assertRaises(ValueError):
                replace(config, population_demand=demand).validate()
        config = replace(config, population_demand=replace(config.population_demand, canteen_share=0,
                                                           external_rate_per_minute=0))
        self.assertEqual(generate_inputs(config, self.scenario, 123), ([], 0))

    def test_friday_close_finishes_only_admitted_customers(self):
        config = self.config.for_day("friday", full_day=True)
        scenario = replace(self.scenario, cashiers=1)
        entries = [CustomerInput(str(i), "test", 149.9, 0, 2, 2) for i in range(3)]
        records = CanteenModel(scenario).run(entries, config.horizon)
        metrics = summarize_run(records, config, scenario)
        self.assertEqual(metrics["in_system_at_close"], 3)
        self.assertEqual(metrics["arrivals"], metrics["served"] + metrics["balked"])
        self.assertAlmostEqual(metrics["drain_time"], 5.9)
        self.assertEqual([r.departure for r in records], [151.9, 153.9, 155.9])
        self.assertAlmostEqual(metrics["checkout_utilization"], 0.1 / 150)

    def test_shifting_waves_preserves_every_customer_and_service(self):
        a, _ = generate_inputs(self.config, self.scenario, 123)
        b, _ = generate_inputs(self.config, replace(self.scenario, wave_pattern="simultaneous"), 123)
        a, b = ({r.customer_id: r for r in group} for group in (a, b))
        self.assertEqual(a.keys(), b.keys())
        for key in a:
            self.assertEqual(replace(a[key], arrival=b[key].arrival), b[key])
            if a[key].source.startswith("background"):
                self.assertEqual(a[key].arrival, b[key].arrival)

    def test_random_waves_and_background_zero(self):
        config = replace(self.config, waves=(Wave(15, 120, 0),), background=())
        entries, waves = generate_inputs(config, replace(self.scenario, random_waves=True), 123)
        self.assertEqual((entries, waves), ([], 0))
        self.assertEqual(generate_inputs(config, self.scenario, 123)[1], 1)
        config = replace(config, waves=(), background=(BackgroundPeriod(120, 0),))
        self.assertEqual(generate_inputs(config, self.scenario, 123), ([], 0))

    def test_piecewise_background(self):
        config = replace(self.config, waves=(), background=(BackgroundPeriod(60, 0), BackgroundPeriod(120, 5)))
        entries, _ = generate_inputs(config, self.scenario, 123)
        self.assertTrue(entries)
        self.assertTrue(all(60 <= r.arrival < 120 for r in entries))

    def test_multiplier_only_changes_selected_duration(self):
        a, _ = generate_inputs(self.config, self.scenario, 123)
        b, _ = generate_inputs(self.config, replace(self.scenario, payment_factor=2), 123)
        for first, second in zip(a, b):
            self.assertEqual(first.arrival, second.arrival)
            self.assertEqual(first.line_duration, second.line_duration)
            self.assertEqual(first.payment_duration * 2, second.payment_duration)
            self.assertEqual(first.self_payment_duration * 2, second.self_payment_duration)

    def test_student_interval_against_known_value(self):
        ci = confidence_interval([1, 2, 3, 4, 5])
        self.assertAlmostEqual(ci["mean"], 3)
        self.assertAlmostEqual(ci["low"], 1.03675684, places=7)
        self.assertAlmostEqual(ci["high"], 4.96324316, places=7)
        self.assertTrue(math.isnan(confidence_interval([])["mean"]))
        self.assertTrue(math.isnan(confidence_interval([1])["low"]))
        self.assertEqual(confidence_interval([0] * 30)["high"], 0)

    def test_erlang_formula_reduces_to_mm1(self):
        self.assertAlmostEqual(erlang_c_wait(1, 2, 1), 0.5)
        self.assertEqual(erlang_c_wait(0, 2, 3), 0)
        with self.assertRaises(ValueError):
            erlang_c_wait(4, 2, 2)

    def test_configuration_roundtrip_and_invalid_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            write_json(path, asdict(self.config))
            self.assertEqual(json.loads(json.dumps(asdict(load_config(path)))), json.loads(path.read_text()))
        for config in (replace(self.config, line_places=0), replace(self.config, balk_limit=-1),
                       replace(self.config, horizon=10), replace(self.config, replications=1),
                       replace(self.config, wave_delay=Distribution("exponential", (1,))),
                       replace(self.config, payment_time=Distribution("uniform", (2, 1)))):
            with self.assertRaises(ValueError):
                config.validate()

    def test_distribution_support_and_experiment_coverage(self):
        for distribution in (Distribution("constant", (2,)), Distribution("uniform", (1, 3)),
                             Distribution("exponential", (1,)), Distribution("lognormal", (1, 0.4)),
                             Distribution("empirical", (0.1, 0.5, 1))):
            distribution.validate()
            self.assertTrue(np.all(distribution.sample(np.random.default_rng(1), 100) >= 0))
        scenarios = build_scenarios(self.config)
        self.assertEqual(len({s.name for s in scenarios}), len(scenarios))
        self.assertEqual({s.cashiers for s in scenarios if s.family == "cashiers"}, {1, 2, 3, 4, 5})
        self.assertTrue(any(s.self_checkouts for s in scenarios))
        self.assertTrue(any(s.random_waves for s in scenarios))


class ServiceNetworkTests(unittest.TestCase):
    def setUp(self):
        self.config = load_config(Path('konfigurace.json'))
        self.network = self.config.service_network
        self.scenario = Scenario('network', 'test', 5, 5, None, tray_stations=2)

    def entry(self, key, food=0, **kwargs):
        return replace(CustomerInput(key, 'test', 0, 3, 0, 0, food_index=food), **kwargs)

    def run_network(self, entries, scenario=None, start=0):
        scenario = scenario or self.scenario
        records = CanteenModel(scenario, start, self.network).run(entries, 30)
        return records, summarize_run(records, replace(self.config, horizon=30, arrival_start=start), scenario)

    def test_food_windows_are_not_interchangeable(self):
        same, same_stats = self.run_network([self.entry('a'), self.entry('b')])
        different, different_stats = self.run_network([self.entry('a'), self.entry('b', food=1)])
        self.assertEqual([r.food_start for r in same], [0, 3])
        self.assertEqual([r.food_start for r in different], [0, 0])
        self.assertEqual(same_stats['mean_food_wait'], 1.5)
        self.assertEqual(different_stats['mean_food_wait'], 0)

    def test_second_tray_point_increases_real_capacity(self):
        people = [self.entry('a', tray_duration=2, line_duration=0), self.entry('b', food=1, tray_duration=2, line_duration=0)]
        _, one = self.run_network(people, replace(self.scenario, tray_stations=1))
        _, two = self.run_network(people)
        self.assertEqual(one['mean_tray_wait'], 1)
        self.assertEqual(two['mean_tray_wait'], 0)
        self.assertEqual(one['served'], two['served'])

    def test_optional_visits_skip_resources_and_wait_components_add(self):
        people = [self.entry(str(i), food=i, line_duration=0, takes_salad=True, takes_drink=True,
                             salad_duration=2, drink_duration=3) for i in range(3)]
        records, stats = self.run_network(people)
        self.assertEqual([r.salad_start for r in records], [0, 2, 4])
        self.assertEqual([r.drink_start for r in records], [2, 5, 8])
        self.assertEqual(stats['salad_visits'], 3)
        self.assertEqual(stats['drink_visits'], 3)
        self.assertAlmostEqual(stats['mean_wait'], sum(stats['mean_'+k+'_wait'] for k in ('tray', 'food', 'salad', 'drink', 'checkout')))
        records, stats = self.run_network([self.entry('skip', takes_salad=False, takes_drink=False)])
        self.assertIsNone(records[0].salad_start)
        self.assertIsNone(records[0].drink_start)
        self.assertEqual(stats['salad_utilization'], 0)

    def test_preopening_fifo_per_tray_and_no_early_service(self):
        people = [self.entry(str(i), arrival=-1, tray_duration=1, line_duration=0) for i in range(4)]
        people += [self.entry('at_open', tray_duration=1, line_duration=0)]
        records, stats = self.run_network(people, start=-5)
        self.assertEqual([r.tray_id for r in records[:4]], [0, 1, 0, 1])
        self.assertEqual([r.line_start for r in records], [0, 0, 1, 1, 2])
        self.assertEqual(stats['arrivals'], 5)
        self.assertEqual(stats['served'], 5)

    def test_preopening_balk_limit_is_total_across_tray_queues(self):
        people = [self.entry(str(i), arrival=-1) for i in range(10)]
        for trays in (1, 2, 4):
            records, stats = self.run_network(people, replace(self.scenario, tray_stations=trays, balk_limit=3), start=-5)
            self.assertEqual(stats['served'], 3)
            self.assertEqual(stats['balked'], 7)
            self.assertEqual(stats['max_tray_queue'], 3)

    def test_choices_reproducible_and_probability_endpoints(self):
        a, _ = generate_inputs(self.config, self.scenario, 123)
        b, _ = generate_inputs(self.config, replace(self.scenario, tray_stations=4, cashiers=1), 123)
        self.assertEqual(a, b)
        forced = replace(self.config, service_network=replace(self.network, salad_probability=1, drink_probability=0))
        people, _ = generate_inputs(forced, self.scenario, 123)
        self.assertTrue(people)
        self.assertTrue(all(r.takes_salad and not r.takes_drink for r in people))
        self.assertTrue(all(0 <= r.food_index < 5 for r in people))


class RailLineTests(unittest.TestCase):
    """L-lišta s omezenou kapacitou a řazení bez předbíhání u pultů."""

    def setUp(self):
        self.config = load_config(Path('konfigurace.json'))
        self.network = self.config.service_network
        self.scenario = Scenario('rail', 'test', 5, 5, None, tray_stations=2)

    def entry(self, key, food=0, **kwargs):
        return replace(CustomerInput(key, 'test', 0, 3, 0, 0, food_index=food, tray_duration=0), **kwargs)

    def run_network(self, entries, scenario=None):
        scenario = scenario or self.scenario
        records = CanteenModel(scenario, 0, self.network).run(entries, 30)
        return records, summarize_run(records, replace(self.config, horizon=30), scenario)

    def test_rail_capacity_holds_people_outside_until_someone_leaves_the_line(self):
        people = [self.entry(str(i), food=i) for i in range(5)]
        records, _ = self.run_network(people, replace(self.scenario, rail_capacity=2))
        self.assertEqual([r.line_start for r in records], [0, 0, 3, 3, 6])
        self.assertEqual(max(r.tray_wait for r in records), 6)

    def test_rail_never_exceeds_capacity_in_full_scenario(self):
        scenario = Scenario('full', 'test', 3, 5, 80, tray_stations=1, rail_capacity=22, pass_through=True)
        entries, _ = generate_inputs(self.config, scenario, 20261110)
        records = CanteenModel(scenario, self.config.arrival_start, self.network).run(entries, self.config.horizon)
        served = [r for r in records if r.status == 'served']
        self.assertGreater(len(served), 200)
        events = sorted([(r.line_start, 1) for r in served] + [(r.line_end, -1) for r in served],
                        key=lambda e: (e[0], e[1]))  # na stejném čase nejdřív odchod
        inside = peak = 0
        for _, step in events:
            inside += step
            peak = max(peak, inside)
        self.assertEqual(peak, 22)
        self.assertGreater(max(r.tray_wait for r in served), 1)

    def test_pass_through_blocks_later_counter_behind_slow_person(self):
        slow, fast = self.entry('a_slow', food=1, line_duration=5), self.entry('b_fast', food=3, line_duration=1)
        free, _ = self.run_network([slow, fast], replace(self.scenario, pass_through=False))
        blocked, _ = self.run_network([slow, fast], replace(self.scenario, pass_through=True))
        self.assertEqual(free[1].food_start, 0)
        self.assertEqual(blocked[1].food_start, 5)
        self.assertEqual(blocked[1].food_wait, 5)

    def test_pass_through_allows_parallel_service_at_earlier_counter(self):
        records, _ = self.run_network([self.entry('a', food=3, line_duration=5), self.entry('b', food=1, line_duration=1)],
                                      replace(self.scenario, pass_through=True))
        self.assertEqual([r.food_start for r in records], [0, 0])

    def test_pass_through_exit_keeps_order_and_counts_wait(self):
        slow, fast = self.entry('a_slow', food=1, line_duration=5), self.entry('b_fast', food=0, line_duration=1)
        records, _ = self.run_network([slow, fast], replace(self.scenario, pass_through=True))
        self.assertEqual([r.line_end for r in records], [5, 5])
        self.assertEqual(records[1].exit_wait, 4)
        self.assertEqual(records[1].line_wait, 4)
        free, _ = self.run_network([slow, fast], replace(self.scenario, pass_through=False))
        self.assertEqual(free[1].line_end, 1)

    def test_exit_order_follows_order_of_leaving_trays(self):
        scenario = Scenario('full', 'test', 3, 5, 80, tray_stations=2, rail_capacity=25, pass_through=True)
        entries, _ = generate_inputs(self.config, scenario, 77)
        records = [r for r in CanteenModel(scenario, self.config.arrival_start, self.network).run(
            entries, self.config.horizon) if r.status == 'served']
        records.sort(key=lambda r: r.tray_end)
        latest_exit = -1.0
        for tray_end in sorted({r.tray_end for r in records}):
            group = [r for r in records if r.tray_end == tray_end]
            self.assertGreaterEqual(min(r.line_end for r in group), latest_exit)
            latest_exit = max(latest_exit, max(r.line_end for r in group))

    def test_balking_counts_people_waiting_for_a_place_on_the_rail(self):
        records, stats = self.run_network([self.entry(str(i)) for i in range(6)],
                                          replace(self.scenario, rail_capacity=1, balk_limit=2, tray_stations=1))
        self.assertEqual((stats['served'], stats['balked']), (3, 3))

    def test_invalid_capacity_is_rejected(self):
        with self.assertRaises(ValueError):
            Scenario('bad', 'test', 1, 5, None, rail_capacity=0)
        with self.assertRaises(ValueError):
            replace(self.config, rail_capacity=0).validate()
        with self.assertRaises(ValueError):
            replace(self.config, rail_options=(15, -3)).validate()


if __name__ == "__main__":
    unittest.main()

"""Progression and sprite invariants that protect earned forms and animation anchors."""
from __future__ import annotations

import datetime as dt
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from readme import data, flightlog, fox, tama


def history(active=1000, per_day=25, idle=1):
    start = dt.date(2023, 1, 1)
    days = {(start + dt.timedelta(days=k)).isoformat(): per_day if k < active else 0
            for k in range(active + idle)}
    return dict(login='example', created_at='2023-01-01T00:00:00Z', days=days,
                totals=dict(commits=active*per_day, prs=0, issues=0, reviews=0, private=0),
                stars=0, followers=0, repos=1, languages={}, events=[])


def state(snapshot):
    last = dt.date.fromisoformat(max(snapshot['days']))
    return data.derive(snapshot, dt.datetime.combine(last, dt.time(4), tzinfo=dt.timezone.utc))


class EvolutionTests(unittest.TestCase):
    def test_each_form_needs_both_lifetime_gates(self):
        for k in range(1, len(data.STAGES)):
            sparks, days = data.STAGES[k][1], data.EVOLUTION_DAYS[k]
            with self.subTest(form=k):
                self.assertEqual(data.stage_for(sparks, days), k)
                self.assertLess(data.stage_for(sparks-1, 10000), k)
                self.assertLess(data.stage_for(1000000, days-1), k)

    def test_earned_form_survives_calendar_rollover_and_inactivity(self):
        snapshot = history()
        earned = state(snapshot)
        self.assertEqual(earned['stage'], len(data.STAGES)-1)
        self.assertGreater(earned['sparks'], earned['year_sparks'])
        last = dt.date.fromisoformat(max(snapshot['days']))
        snapshot['days'].update({(last+dt.timedelta(days=k)).isoformat(): 0 for k in range(1,401)})
        later = state(snapshot)
        self.assertEqual(later['stage'], earned['stage'])
        self.assertEqual(later['sparks'], earned['sparks'])
        self.assertEqual(later['active_days'], earned['active_days'])
        self.assertTrue(tama.needs(later)['dormant'])

    def test_final_form_fits_in_one_year(self):
        # one contribution-day at a time, 5 a day on 5 days a week, reaches the last form inside 365 days
        self.assertLessEqual(data.EVOLUTION_DAYS[-1], 365 * 5 // 7)
        self.assertLessEqual(data.STAGES[-1][1], data.EVOLUTION_DAYS[-1] * 8)

    def test_growth_waits_for_the_slower_gate(self):
        self.assertEqual(data.evolution_progress(1000000, 0), 0)
        self.assertEqual(data.evolution_progress(0, 10000), 0)
        self.assertAlmostEqual(data.evolution_progress(125, 15), .5)
        self.assertEqual(data.evolution_progress(1800, 225), 1)
        values = [flightlog._f(n, d) for n,d in [(0,0),(125,15),(250,30),(600,75),(1100,130),(1800,225)]]
        self.assertEqual(values, sorted(values))
        self.assertEqual((values[0], values[-1]), (0,1))

    def test_new_account_can_render_without_activity(self):
        empty = state(history(active=0,idle=1))
        self.assertEqual(empty['stage'],0)
        for render in (tama.render, flightlog.render):
            ET.fromstring(render(empty,'dark'))


class SpriteTests(unittest.TestCase):
    def test_all_views_share_a_safe_anchor_in_every_sway_and_blink(self):
        for stage in range(len(data.STAGES)):
            w,h = fox.size(stage)
            for view in ('front','right','back','left'):
                for sway in (-3,0,3):
                    for blink in (False,True):
                        with self.subTest(stage=stage,view=view,sway=sway,blink=blink):
                            pixels = fox.pixels(stage,view,blink,sway)
                            self.assertTrue(pixels)
                            self.assertTrue(all(0 <= x < w and 0 <= y < h for x,y in pixels))

    def test_every_form_renders_in_both_themes(self):
        base = state(history())
        for stage, (name, sparks) in enumerate(data.STAGES):
            s = dict(base,stage=stage,stage_name=name,sparks=sparks,active_days=data.EVOLUTION_DAYS[stage],
                     next_need=data.STAGES[stage+1][1] if stage+1<len(data.STAGES) else None,
                     next_days=data.EVOLUTION_DAYS[stage+1] if stage+1<len(data.STAGES) else None)
            for theme in ('light','dark'):
                for night,idle in ((False,0),(True,0),(False,8)):
                    with self.subTest(stage=stage,theme=theme,night=night,idle=idle):
                        svg = tama.render(dict(s,night=night,idle=idle),theme)
                        ET.fromstring(svg)
                ET.fromstring(flightlog.render(s,theme))


if __name__ == '__main__':
    unittest.main()

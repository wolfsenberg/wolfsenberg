"""Persistent decisions, safe memory updates and physically anchored locomotion."""
from __future__ import annotations

import copy
import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from readme import behavior, mind, wolf


def state(hour=12, **overrides):
    now=dt.datetime(2026,12,5,hour,tzinfo=dt.timezone(dt.timedelta(hours=8)))
    s=dict(now=now,local=now,data={"login":"example"},sparks=1026,stage=2,
           stage_name="guardian",idle=0,today_count=3,night=hour>=22 or hour<6)
    s.update(overrides)
    return s


class MemoryTests(unittest.TestCase):
    def test_repeated_build_is_idempotent_and_does_not_mutate_memory(self):
        previous=mind.advance(None,state())
        before=copy.deepcopy(previous)
        again=mind.advance(previous,state())
        self.assertEqual(again,before)
        self.assertEqual(previous,before)
        self.assertIsNot(again,previous)

    def test_new_activity_is_remembered_after_reload(self):
        previous=mind.advance(None,state())
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"memory.json"
            mind.save(path,previous)
            next_memory=mind.advance(mind.load(path),state(13,sparks=1030))
            self.assertEqual(next_memory["ticks"],2)
            self.assertEqual(next_memory["trust"],previous["trust"]+1)
            self.assertEqual(len(next_memory["journal"]),2)
            self.assertIn("new work",next_memory["journal"][-1]["text"])

    def test_evolution_has_priority_over_an_ordinary_world_note(self):
        previous=mind.advance(None,state(stage=1,stage_name="spirit"))
        later=mind.advance(previous,state(13))
        self.assertIn("guardian",later["journal"][-1]["text"])

    def test_quiet_period_keeps_history_and_does_not_fabricate_hourly_visits(self):
        first=mind.advance(None,state())
        later=state()
        later["now"]+=dt.timedelta(days=30)
        later.update(night=True,idle=30,today_count=0)
        memory=mind.advance(first,later)
        self.assertEqual(memory["ticks"],2)
        self.assertEqual(memory["journal"][0],first["journal"][0])
        self.assertEqual(memory["mood"],"sleepy")
        self.assertEqual(sum(memory["visits"].values()),2)

    def test_daytime_rest_recovers_energy(self):
        tired=mind.advance(None,state())
        tired.update(energy=10,mood="sleepy")
        later=mind.advance(tired,state(13))
        self.assertGreater(later["energy"],tired["energy"])

    def test_journal_is_bounded_and_every_routine_returns_home(self):
        memory=None
        for k in range(40):
            s=state()
            s["now"]+=dt.timedelta(hours=k)
            memory=mind.advance(memory,s)
            cues=mind.routine(memory)
            self.assertEqual(cues[0][2],0)
            self.assertEqual(cues[-1][3],0)
            for previous,next_cue in zip(cues,cues[1:]):
                self.assertEqual(previous[3],next_cue[2])
            self.assertTrue(all(cue[0] in wolf.ACTIONS for cue in cues))
        self.assertEqual(len(memory["journal"]),12)
        self.assertTrue(10<=memory["energy"]<=100)

    def test_damaged_memory_is_rejected_without_overwriting_it(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"memory.json"
            broken='{"version":99}'
            path.write_text(broken,encoding="utf-8")
            with self.assertRaises(ValueError):
                mind.load(path)
            self.assertEqual(path.read_text(encoding="utf-8"),broken)


class LocomotionTests(unittest.TestCase):
    def test_stance_foot_is_planted_as_torso_moves_forward(self):
        stride,stance=8,.625
        contact=[]
        for phase in (.05,.15,.25,.35,.45,.55):
            relative,lift=wolf.foot(phase,stride,stance)
            torso=phase*stride/stance
            contact.append(relative+torso)
            self.assertEqual(lift,0)
        self.assertLess(max(contact)-min(contact),1e-8)
        self.assertGreater(wolf.foot(.8,stride,stance)[1],0)

    def test_walking_changes_legs_and_sleep_is_a_different_silhouette(self):
        self.assertNotEqual(wolf.frame(1,"walk",0),wolf.frame(1,"walk",3))
        self.assertNotEqual(wolf.frame(1,"alert",0),wolf.frame(1,"curl",0))

    def test_every_mood_keeps_a_front_view_and_turns_into_profile(self):
        for mood in mind.GOALS:
            memory=dict(mind.advance(None,state()),mood=mood)
            cues=mind.routine(memory)
            self.assertEqual(cues[0][0],"front")
            self.assertIn("turn_out",[cue[0] for cue in cues])
            self.assertIn("turn_in",[cue[0] for cue in cues])
        self.assertNotEqual(wolf.frame(3,"front",0),wolf.frame(3,"alert",0))
        # A turn really changes the geometry, rather than fading between two images.
        self.assertNotEqual(wolf.frame(3,"turn_out",wolf.FRAMES//2),wolf.frame(3,"front",0))
        self.assertNotEqual(wolf.frame(3,"turn_out",wolf.FRAMES//2),wolf.frame(3,"alert",0))

    def test_timeline_has_continuous_travel_and_gradual_starts_and_stops(self):
        memory=mind.advance(None,state())
        samples,duration=behavior.timeline(memory,2)
        self.assertEqual(samples[-1][0],duration)
        self.assertEqual(samples[0][2],samples[-1][2])
        for a,b in zip(samples,samples[1:]):
            self.assertGreater(b[0],a[0])
            self.assertLessEqual(b[0]-a[0],behavior.SAMPLE+1e-8)
            self.assertLess(abs(b[2]-a[2]),3)
        self.assertLess(behavior.progress(.05),.01)
        self.assertGreater(behavior.progress(.95),.99)
        self.assertTrue(any(key[0]=="pivot" for _,key,_ in samples))

    def test_mirror_preserves_the_common_ground_anchor(self):
        right=wolf.frame(1,"walk",3)
        left=wolf.frame(1,"walk",3,True)
        self.assertEqual(left,{(140-x,y):c for (x,y),c in right.items()})
        self.assertEqual(max(y for x,y in left),116)

    def test_all_poses_and_travel_fit_the_chamber_in_every_form(self):
        for stage in range(5):
            scale=behavior.scale_for(stage)
            x0,y0,x1,y1=wolf.bounds(stage)
            self.assertGreaterEqual(254+(x0-70)*scale-42,43)
            self.assertLessEqual(254+(x1-70)*scale+42,465)
            self.assertGreaterEqual(512+(y0-116)*scale,138)
            self.assertLessEqual(512+(y1-116)*scale,538)


if __name__=="__main__":
    unittest.main()

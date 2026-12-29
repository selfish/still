import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from rehearsal.clock import Clock, play, read_plan


class Bench(unittest.TestCase):
    def test_isolation(self):
        for address in ('127.0.0.1','example.org','8.8.8.8','169.254.169.254','10.1.2.3:81'):
            with self.assertRaises(ValueError):
                Clock(address)
        clock = Mock()
        clock.check.return_value = 'other'
        with self.assertRaisesRegex(ValueError, 'mismatch'):
            play([], clock, 'target')
        clock.request.assert_not_called()

    def test_bad_plans(self):
        frame = dict(start=1,end=4,text='HI',rgb=[1]*10+[0]*246)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'replay.json'
            for change in (dict(start=2),dict(start=4,end=4),dict(start=5, end=121),
                           dict(start=4,end=7,hold=True),dict(start=4,end=7,rgb=[0]*256),
                           dict(start=4,end=7,text='BAD!')):
                path.write_text(json.dumps(dict(version=1,frames=[frame,frame | change])))
                with self.assertRaises(ValueError):
                    read_plan(path)

    def test_fail_closed(self):
        clock = Mock()
        clock.check.return_value = 'target'
        frames = [dict(start=i,end=i+1,text='HI',rgb=[1]*10+[0]*246) for i in range(2)]
        with patch('rehearsal.clock.wait'), self.assertRaisesRegex(ValueError, 'not confirmed'):
            play(frames, clock, 'target')
        self.assertEqual([c.args[0] for c in clock.request.call_args_list], ['notify','screen'])
        data = clock.request.call_args_list[0].args[1]
        self.assertFalse(data['stack'] or data['hold'] or data['wakeup'])
        self.assertEqual(data['duration'],1)

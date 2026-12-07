#!/usr/bin/env python
# -*- coding: utf-8 -*-
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from validate_docs import anchors, markdown, parameters

class ValidationTests(unittest.TestCase):
    def test_anchors(self):
        self.assertEqual(anchors('## Łączność\n## Łączność'), {'łączność', 'łączność-1'})
    def test_fences(self):
        self.assertEqual(markdown('## A\n~~~sh\n# ignored\n~~~')[0], '## A')
        self.assertEqual(markdown('~~~\nunfinished')[1], '~~~')
    def test_parameter(self):
        row = '### `key`\n\n**Fallback:** `0` · **Example:** `1` · **Range / type:** int · **ENV:** `FOD_KEY`'
        self.assertEqual(parameters(row), [('key', '0', '1', 'int', 'FOD_KEY')])

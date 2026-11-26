"""Tests for assets/source_check.py. Run from the repo root: python3 -m unittest

The transcripts and texts are made up in a temporary folder.
"""

import importlib.util
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, 'cowork', 'teach-from-source', 'assets', 'source_check.py')
spec = importlib.util.spec_from_file_location('source_check', PATH)
sc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sc)


def ts(sec):
    return '%02d:%02d:%02d.000' % (sec // 3600, sec % 3600 // 60, sec % 60)


def vtt(ranges):
    out = ['WEBVTT', '']
    for i, (a, b) in enumerate(ranges):
        out += [ts(a) + ' --> ' + ts(b), 'line %d' % i, '']
    return '\n'.join(out)


def srt(ranges):
    out = []
    for i, (a, b) in enumerate(ranges):
        out += [str(i + 1), ts(a).replace('.', ',') + ' --> ' + ts(b).replace('.', ','), 'line %d' % i, '']
    return '\n'.join(out)


def run(*argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = sc.main(list(argv))
    return code, buf.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def write(self, name, text):
        p = os.path.join(self.tmp.name, name)
        with open(p, 'w', encoding='utf-8') as f:
            f.write(text)
        return p


class TranscriptTests(Base):
    WHOLE = [(i * 10, i * 10 + 10) for i in range(126)]   # 0 to 1260 s = 21:00

    def test_whole_vtt_is_complete(self):
        p = self.write('a.vtt', vtt(self.WHOLE))
        code, out = run('transcript', p, '--duration', '21:05')
        self.assertEqual(code, 0, out)
        self.assertIn('VERDICT: complete', out)

    def test_whole_srt_is_complete(self):
        p = self.write('a.srt', srt(self.WHOLE))
        code, _ = run('transcript', p, '--duration', '1265')
        self.assertEqual(code, 0)

    def test_cut_transcript_is_partial(self):
        p = self.write('a.vtt', vtt(self.WHOLE[:80]))          # stops at 13:20 of 21:05
        code, out = run('transcript', p, '--duration', '21:05')
        self.assertEqual(code, 1, out)
        self.assertIn('VERDICT: partial', out)

    def test_gap_in_the_middle_is_partial(self):
        cut = self.WHOLE[:40] + self.WHOLE[100:]               # 600 s missing in the middle
        p = self.write('a.vtt', vtt(cut))
        code, out = run('transcript', p, '--duration', '21:05')
        self.assertEqual(code, 1, out)
        self.assertIn('gap', out)

    def test_no_duration_is_unverified(self):
        p = self.write('a.vtt', vtt(self.WHOLE))
        code, out = run('transcript', p)
        self.assertEqual(code, 2)
        self.assertIn('VERDICT: unverified', out)

    def test_file_without_cues_is_partial(self):
        p = self.write('a.vtt', 'WEBVTT\n')
        code, _ = run('transcript', p, '--duration', '60')
        self.assertEqual(code, 1)

    def test_short_video_uses_the_30_second_limit(self):
        p = self.write('a.vtt', vtt([(0, 100), (100, 200)]))
        self.assertEqual(run('transcript', p, '--duration', '225')[0], 0)    # 25 s missing
        self.assertEqual(run('transcript', p, '--duration', '250')[0], 1)    # 50 s missing

    def test_long_video_uses_2_percent(self):
        p = self.write('a.vtt', vtt([(i * 10, i * 10 + 10) for i in range(267)]))   # ends at 2670 s
        self.assertEqual(run('transcript', p, '--duration', '2700')[0], 0)    # 30 s missing
        self.assertEqual(run('transcript', p, '--duration', '2750')[0], 1)    # 80 s missing, limit 55 s

    def test_seconds_parser(self):
        self.assertEqual(sc.seconds('90'), 90)
        self.assertEqual(sc.seconds('1:30'), 90)
        self.assertEqual(sc.seconds('1:02:03'), 3723)


class TextTests(Base):
    BODY = ('This is a sentence. ' * 300).strip()

    def test_whole_text_with_expected_length_is_complete(self):
        p = self.write('a.md', self.BODY)
        code, out = run('text', p, '--words', '1200')
        self.assertEqual(code, 0, out)

    def test_text_cut_in_a_sentence_is_partial(self):
        p = self.write('a.md', self.BODY + ' The next section starts with the READ')
        code, out = run('text', p, '--words', '1200')
        self.assertEqual(code, 1, out)
        self.assertIn('middle of a sentence', out)

    def test_cut_marker_is_partial(self):
        p = self.write('a.md', self.BODY + ' Read more')
        self.assertEqual(run('text', p)[0], 1)

    def test_short_text_against_expected_length_is_partial(self):
        p = self.write('a.md', 'A short text. ' * 100)         # 300 words
        code, out = run('text', p, '--words', '3000')
        self.assertEqual(code, 1, out)
        self.assertIn('85', out)

    def test_whole_looking_text_without_expected_length_is_unverified(self):
        p = self.write('a.md', self.BODY)
        code, out = run('text', p)
        self.assertEqual(code, 2)
        self.assertIn('VERDICT: unverified', out)

    def test_empty_file_is_partial(self):
        p = self.write('a.md', '')
        self.assertEqual(run('text', p)[0], 1)

    def test_text_that_ends_in_a_link_is_not_a_cut(self):
        p = self.write('a.md', self.BODY + '\n\nOriginal post: https://x.com/a/status/1')
        self.assertEqual(run('text', p, '--words', '1200')[0], 0)

    def test_text_that_ends_in_a_heading_or_list_is_not_a_cut(self):
        p = self.write('a.md', self.BODY + '\n\n- last point')
        self.assertEqual(run('text', p, '--words', '1200')[0], 0)


class Refs(unittest.TestCase):
    SELF = 'https://example.com/this-post'

    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def write(self, text):
        p = os.path.join(self.dir, 'a.md')
        with open(p, 'w', encoding='utf-8') as f:
            f.write(text)
        return p

    def rows(self, text, self_url=None):
        p = self.write(text)
        buf = io.StringIO()
        with redirect_stdout(buf):
            rows = sc.refs(p, self_url)
        return rows

    def cls(self, rows):
        return {url: c for c, url, _a, _x in rows}

    def test_finds_markdown_html_and_bare_links(self):
        rows = self.rows('See [guide](https://a.example/g) and <a href="https://b.example/p">paper</a> and https://c.example/r today.')
        self.assertEqual(sorted(u for _c, u, _a, _x in rows),
                         ['https://a.example/g', 'https://b.example/p', 'https://c.example/r'])

    def test_a_link_is_listed_once_and_tracking_is_removed(self):
        rows = self.rows('[x](https://a.example/g?utm_source=x#top) and https://a.example/g and https://a.example/g/')
        self.assertEqual([u for _c, u, _a, _x in rows], ['https://a.example/g'])

    def test_relied_on_context_is_guessed(self):
        rows = self.rows('The full guide is in [part 2](https://a.example/g2).')
        self.assertEqual(self.cls(rows)['https://a.example/g2'], 'relied-on')

    def test_share_signup_profile_and_self_are_ignored(self):
        rows = self.rows('https://twitter.com/intent/tweet?text=hi https://x.com/poteto https://example.com/subscribe ' + self.SELF,
                         self.SELF)
        self.assertEqual(set(self.cls(rows).values()), {'ignore'})

    def test_context_does_not_come_from_the_line_above(self):
        rows = self.rows('For the numbers, see the benchmark.\n\nSome background: [history](https://en.wikipedia.org/wiki/X)')
        self.assertEqual(self.cls(rows)['https://en.wikipedia.org/wiki/X'], 'context')

    def test_background_link_is_context_even_near_a_relied_on_word(self):
        rows = self.rows('Details are in [part 2](https://a.example/g2). Some background: [a history](https://a.example/h).')
        c = self.cls(rows)
        self.assertEqual(c['https://a.example/g2'], 'relied-on')
        self.assertEqual(c['https://a.example/h'], 'context')

    def test_plain_mention_is_context(self):
        rows = self.rows('We met at https://a.example/conf last year.')
        self.assertEqual(self.cls(rows)['https://a.example/conf'], 'context')

    def test_no_links_gives_an_empty_list(self):
        self.assertEqual(self.rows('No links here.'), [])

    def test_cli_always_exits_0(self):
        p = self.write('See [x](https://a.example/g).')
        code, out = run('refs', p)
        self.assertEqual(code, 0)
        self.assertIn('references: 1', out)


class BuildsMatch(unittest.TestCase):
    def test_both_builds_have_the_same_checker(self):
        other = os.path.join(ROOT, 'claude-code', 'teach-from-source', 'assets', 'source_check.py')
        with open(PATH, 'rb') as a, open(other, 'rb') as b:
            self.assertEqual(a.read(), b.read())


if __name__ == '__main__':
    unittest.main()

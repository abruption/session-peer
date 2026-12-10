#!/usr/bin/env python3
"""Compare full and bounded discovery on owned synthetic homes, never production.

Reports Python materialized row counts and tracemalloc peak, not SQLite's
internal working memory or process RSS. Timings include validation and merge.
Each repeat alternates baseline/bounded order; OS caches are not flushed.
"""
import argparse
import contextlib
import gc
import json
from pathlib import Path
import sqlite3
import statistics
import sys
import tempfile
import time
import tracemalloc
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import session_peer as peer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--homes', type=int, default=3)
    parser.add_argument('--rows', type=int, default=50000, help='rows per home')
    parser.add_argument('--limit', type=int, default=peer.CODEX_SOURCE_MAX_ROWS)
    parser.add_argument('--repeat', type=int, default=3)
    parser.add_argument('--indexed', action='store_true')
    options = parser.parse_args()
    if min(options.homes, options.rows, options.repeat, options.limit) < 1 or options.limit > peer.CODEX_SOURCE_MAX_ROWS:
        parser.error('positive dimensions and a source limit <=20000 are required')
    with tempfile.TemporaryDirectory(prefix='codex-list-benchmark-') as temporary:
        root = Path(temporary).resolve()
        candidates = []
        for index in range(options.homes):
            home = root / str(index)
            home.mkdir()
            db = home / 'state_5.sqlite'
            with contextlib.closing(sqlite3.connect(db)) as connection:
                connection.execute('CREATE TABLE threads(id TEXT, title TEXT, cwd TEXT, updated_at INTEGER, archived INTEGER, rollout_path TEXT)')
                connection.executemany('INSERT INTO threads VALUES(?,?,?,?,?,?)',
                    ((f'thread-{row:08}', 'synthetic title', '/fixture', row // 3, 0, '/unused')
                     for row in range(options.rows)))
                if options.indexed:
                    connection.execute('CREATE INDEX listing_order ON threads(updated_at DESC, id COLLATE BINARY ASC)')
                connection.commit()
            candidates.append({'codexHome': str(home), 'stateDb': str(db), 'sources': ['fixture'], 'required': True})
        measurements = {}
        original = peer.discover_codex
        expected = None
        with mock.patch.object(peer, 'codex_listing_candidates', return_value=(candidates, [])), \
             mock.patch.object(peer, '_check_codex_discovery_storage'):
            samples_by_mode = {'baseline': [], 'bounded': []}
            run_order = []
            for iteration in range(options.repeat):
                modes = [('baseline', None), ('bounded', options.limit)]
                if iteration % 2:
                    modes.reverse()
                for mode, limit in modes:
                    run_order.append(mode)
                    count = 0
                    def measured(args):
                        nonlocal count
                        rows = original(args)
                        count += len(rows)
                        return rows
                    gc.collect()
                    tracemalloc.start()
                    started = time.perf_counter()
                    with mock.patch.object(peer, 'discover_codex', side_effect=measured):
                        result = peer.collect_codex_listing(argparse.Namespace(all=False, codex_source_limit=limit))
                    elapsed = time.perf_counter() - started
                    peak = tracemalloc.get_traced_memory()[1]
                    tracemalloc.stop()
                    identities = [(row['updatedAt'], row['codexHome'], row['id']) for row in result['sessions']]
                    if mode == 'baseline':
                        expected = identities[:options.limit + 1]
                    elif identities != expected:
                        raise AssertionError('bounded ordering differs from baseline prefix')
                    samples_by_mode[mode].append({'materializedRows': count, 'returnedRows': len(identities),
                                    'pythonPeakBytes': peak, 'seconds': elapsed,
                                    'truncated': result['discovery'].get('truncated', False)})
                    del result, identities
            for mode, samples in samples_by_mode.items():
                measurements[mode] = {key: statistics.median(sample[key] for sample in samples)
                                      for key in ('materializedRows', 'returnedRows', 'pythonPeakBytes', 'seconds')}
                measurements[mode]['truncated'] = samples[-1]['truncated']
        print(json.dumps({'fixture': vars(options), 'runOrder': run_order, 'orderMatchesBaseline': True, 'measurements': measurements}, indent=2))


if __name__ == '__main__':
    main()

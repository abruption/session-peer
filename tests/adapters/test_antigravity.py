"""Opt-in bridge protocol and adapter regressions; no model calls."""
import argparse
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import uuid
from unittest import mock

import session_peer as p

THREAD = '3e92e583-6749-44ee-9339-7ac7d9c229d5'
GEN = '14177079-4d64-4256-a4b4-37bb1e87e0e9'
INFO = {'id': THREAD, 'generation': GEN, 'ownerPid': 12, 'ownerStart': 'born',
        'antigravityHome': '/fixture', '_key': 'a' * 32}


class Protocol(unittest.TestCase):
    def setUp(self):
        patch = mock.patch.object(p, 'agy_owner_live', return_value=True)
        patch.start(); self.addCleanup(patch.stop)
        self.bridge = p.AgyBridge(INFO, Path('/fixture/bin/agentapi'), 2)

    def req(self, **changes):
        return {'op': 'send', 'generation': GEN, 'target': THREAD,
                'requestId': str(uuid.uuid4()), 'text': 'hello\n한국어', **changes}

    def test_uncertain_owner_never_reports_ready_or_submits(self):
        with mock.patch.object(p, 'agy_owner_live', return_value=None), \
             mock.patch.object(p.subprocess, 'run') as run:
            for request in ({'op': 'status', 'generation': GEN}, self.req()):
                with self.assertRaisesRegex(p.AdapterError, 'owner_unverifiable'):
                    self.bridge.handle(request)
            run.assert_not_called()
            self.assertFalse(self.bridge.seen)

    def test_submission_dedup_and_conflict(self):
        req = self.req()
        with mock.patch.object(p.subprocess, 'run', return_value=argparse.Namespace(returncode=0)) as run:
            result = self.bridge.handle(req)
            self.assertEqual(result['status'], 'submitted')
            self.assertFalse(result['consumptionConfirmed'])
            self.assertTrue(self.bridge.handle(req)['duplicateSuppressed'])
            with self.assertRaisesRegex(p.AdapterError, 'request_id_conflict'):
                self.bridge.handle({**req, 'text': 'changed'})
            self.assertEqual(run.call_count, 1)
            self.assertEqual(run.call_args.args[0], [
                str(Path('/fixture/bin/agentapi')), 'send-message', '--title=session-peer', '--', THREAD, req['text']])
            self.assertEqual(run.call_args.args[0][-1], req['text'])
            self.assertEqual(run.call_args.kwargs['stdout'], subprocess.DEVNULL)

    def test_dash_bodies_are_native_positionals(self):
        # Assert the exact native argv contract. Python argparse is not agentapi
        # and treats a second '--' differently across supported Python versions.
        # Actual native parsing is verified by the opt-in agy_wire_probe fixture.
        for text in ('hello', '-x', '--help', '- item', '--', '- first\n-- second\n한국어'):
            bridge = p.AgyBridge(INFO, Path('/fixture/bin/agentapi'), 2)
            with self.subTest(text=text), \
                 mock.patch.object(p.subprocess, 'run', return_value=argparse.Namespace(returncode=0)) as run:
                result = bridge.handle(self.req(text=text))
                self.assertTrue(result['submitted'])
                run.assert_called_once()
                self.assertEqual(run.call_args.args[0], [str(bridge.api), 'send-message',
                                                        '--title=session-peer', '--', THREAD, text])

    def test_timeout_and_nonzero_remain_unknown_without_retry(self):
        for outcome in (subprocess.TimeoutExpired('api', 15), argparse.Namespace(returncode=1)):
            bridge = p.AgyBridge(INFO, Path('/api'), 2); req = self.req()
            with mock.patch.object(p.subprocess, 'run', side_effect=outcome if isinstance(outcome, Exception) else None,
                                   return_value=outcome) as run:
                result = bridge.handle(req)
                self.assertEqual(result['status'], 'unknown')
                self.assertFalse(result['retryAllowed'])
                bridge.handle(req)
                self.assertEqual(run.call_count, 1)

    def test_native_launch_failure_is_cached_without_retry(self):
        req = self.req()
        with mock.patch.object(p.subprocess, 'run', side_effect=OSError('fixture launch failure')) as run:
            result = self.bridge.handle(req)
            duplicate = self.bridge.handle(req)
        self.assertFalse(result['ok'])
        self.assertEqual(result['status'], 'unknown')
        self.assertFalse(result['retryAllowed'])
        self.assertFalse(result['consumptionConfirmed'])
        self.assertNotIn('nativeExitCode', result)
        self.assertEqual(duplicate, {**result, 'duplicateSuppressed': True})
        run.assert_called_once()

    def test_utf8_byte_limit_not_character_limit(self):
        # 10,922 Korean code points plus two ASCII bytes exactly fill 32 KiB.
        text = '한' * 10922 + 'ab'
        self.assertEqual(len(text.encode('utf-8')), p.AGY_MAX_BYTES)
        with mock.patch.object(p.subprocess, 'run', return_value=argparse.Namespace(returncode=0)) as run:
            result = self.bridge.handle(self.req(text=text))
            self.assertTrue(result['submitted'])
            self.assertEqual(run.call_args.args[0][-1], text)
            with self.assertRaisesRegex(p.AdapterError, 'invalid_message'):
                self.bridge.handle(self.req(text=text + 'x'))
            self.assertEqual(run.call_count, 1)

    def test_invalid_requests_do_not_invoke_native(self):
        with mock.patch.object(p.subprocess, 'run') as run:
            for req in (self.req(generation=str(uuid.uuid4())), self.req(target=str(uuid.uuid4())),
                        self.req(text=''), self.req(text='x'*32769), self.req(text='a\0b'),
                        self.req(requestId='../escape'), self.req(extra=True)):
                with self.subTest(req=list(req)), self.assertRaises(p.AdapterError):
                    self.bridge.handle(req)
            run.assert_not_called()

    def test_owner_death_and_request_limit(self):
        with mock.patch.object(p, 'agy_owner_live', return_value=False):
            with self.assertRaisesRegex(p.AdapterError, 'owner_not_live'):
                self.bridge.handle(self.req())
        with mock.patch.object(p.subprocess, 'run', return_value=argparse.Namespace(returncode=0)):
            self.bridge.handle(self.req()); self.bridge.handle(self.req())
            with self.assertRaisesRegex(p.AdapterError, 'request_limit'):
                self.bridge.handle(self.req())

    def test_fragmented_utf8_frame(self):
        a,b=socket.socketpair();self.addCleanup(a.close);self.addCleanup(b.close)
        data=json.dumps({'text':'안녕'},ensure_ascii=False).encode()+b'\n'
        def write():
            for ch in data:b.sendall(bytes([ch]))
        t=threading.Thread(target=write);t.start()
        self.assertEqual(p.agy_read_frame(a),{'text':'안녕'});t.join()

    def test_frame_size_invalid_and_incomplete(self):
        for data in (b'[]\n',b'bad\n',b'{}\ntrailing',b'{'):
            with contextlib.ExitStack() as stack:
                a,b=socket.socketpair();stack.callback(a.close);stack.callback(b.close)
                b.sendall(data);b.shutdown(socket.SHUT_WR)
                with self.assertRaises(p.AdapterError):p.agy_read_frame(a)
        a,b=socket.socketpair();self.addCleanup(a.close);self.addCleanup(b.close)
        t=threading.Thread(target=lambda:b.sendall(b'x'*(p.AGY_FRAME_BYTES+1)))
        t.start()
        with self.assertRaisesRegex(p.AdapterError,'frame_too_large'):p.agy_read_frame(a)
        t.join(timeout=2)
        self.assertFalse(t.is_alive())


class Adapter(unittest.TestCase):
    def setUp(self):
        self.args=p.build_parser().parse_args(['send','--to','antigravity:'+THREAD,'--no-from','--no-reply-to','-m','hello'])
        self.adapter=p.AntigravityAdapter();self.ctx=p.ExecutionContext('local',self.args)

    def test_missing_ambiguous_and_stale_registration(self):
        for rows,code in (([],'not_registered'),([INFO,INFO],'ambiguous_home')):
            with mock.patch.object(p,'agy_registrations',return_value=rows),self.assertRaisesRegex(p.AdapterError,code):
                self.adapter.submit(self.ctx,'hi')
        self.args.antigravity_generation=str(uuid.uuid4())
        with mock.patch.object(p,'agy_registrations',return_value=[INFO]),self.assertRaisesRegex(p.AdapterError,'stale_generation'):
            self.adapter.submit(self.ctx,'hi')

    def test_dry_run_and_connection_loss(self):
        with mock.patch.object(p,'agy_registrations',return_value=[INFO]),mock.patch.object(p,'agy_rpc',side_effect=OSError) as rpc:
            self.args.dry_run=True
            self.assertEqual(self.adapter.submit(self.ctx,'hi')['status'],'dry_run');rpc.assert_not_called()
            self.args.dry_run=False
            result=self.adapter.submit(self.ctx,'hi');self.assertEqual(result['status'],'unknown')
            self.assertFalse(result['retryAllowed']);self.assertEqual(rpc.call_count,1)

    def test_dash_bodies_agree_for_dry_run_and_real_send(self):
        for text in ('-x', '--help', '- item', '--', '- first\n-- second\n한국어'):
            for dry_run in (True, False):
                bridge = p.AgyBridge(INFO, Path('/fixture/bin/agentapi'), 2)
                out = io.StringIO()
                with self.subTest(text=text, dry_run=dry_run), \
                     mock.patch.object(p, 'agy_registrations', return_value=[INFO]), \
                     mock.patch.object(p, 'agy_owner_live', return_value=True), \
                     mock.patch.object(p, 'agy_rpc', side_effect=lambda info, req: bridge.handle(req)) as rpc, \
                     mock.patch.object(p.subprocess, 'run', return_value=argparse.Namespace(returncode=0)) as run, \
                     contextlib.redirect_stdout(out):
                    argv = ['send', '--to', 'antigravity:' + THREAD, '--message=' + text,
                            '--no-from', '--no-reply-to', '--json']
                    code = p.main(argv + (['--dry-run'] if dry_run else []))
                self.assertEqual(code, 0)
                self.assertEqual(json.loads(out.getvalue())['submitted'], not dry_run)
                if dry_run:
                    rpc.assert_not_called(); run.assert_not_called()
                else:
                    self.assertEqual(run.call_args.args[0], [str(Path('/fixture/bin/agentapi')), 'send-message',
                                                            '--title=session-peer', '--', THREAD,
                                                            p.peer_delivery_message(text, 'antigravity')])

    def test_invalid_bodies_agree_for_dry_run_and_real_send(self):
        for text in ('', ' \n', 'x\0y', '한' * 10923):
            for dry_run in (True, False):
                out = io.StringIO()
                with self.subTest(text=text[:10], dry_run=dry_run), \
                     mock.patch.object(p, 'agy_registrations', side_effect=AssertionError('registration before body validation')) as registrations, \
                     mock.patch.object(p, 'agy_rpc') as rpc, \
                     mock.patch.object(p.subprocess, 'run') as run, contextlib.redirect_stdout(out):
                    argv = ['send', '--to', 'antigravity:' + THREAD, '--message=' + text,
                            '--no-from', '--no-reply-to', '--json']
                    code = p.main(argv + (['--dry-run'] if dry_run else []))
                self.assertEqual(code, 1)
                result = json.loads(out.getvalue())
                self.assertFalse(result['ok'])
                self.assertEqual(result['error'], 'Antigravity: invalid_message' if text.strip() else 'refusing to send an empty message')
                if text.strip():
                    self.assertEqual(result['reason'], 'invalid_message')
                registrations.assert_not_called()
                rpc.assert_not_called(); run.assert_not_called()

    def test_explicit_id_requires_pinned_generation_and_wake_refused(self):
        self.args.request_id=str(uuid.uuid4())
        with self.assertRaisesRegex(p.AdapterError,'request_id_requires_generation'):self.adapter.validate_send(self.args)
        self.args.antigravity_generation=GEN;self.adapter.validate_send(self.args)
        self.args.wake=True
        with self.assertRaises(p.CcPeerError):self.adapter.validate_send(self.args)

    def test_remote_options_and_reply_uri(self):
        self.args.antigravity_home='/path with spaces';self.args.antigravity_generation=GEN;self.args.request_id=str(uuid.uuid4())
        options=self.adapter.remote_options(self.args)
        self.assertEqual(options[:2],['--antigravity-home','/path with spaces'])
        uri=p.reply_address({'agent':'antigravity','id':THREAD},local=True)
        self.assertEqual(p.parse_reply_address(uri)['target'],'antigravity:'+THREAD)

    @unittest.skipUnless(os.name == "posix", "Unix ownership")
    def test_pid_reuse_fails_closed(self):
        with mock.patch.object(p,'agy_process',return_value={'pid':12,'uid':os.getuid(),'comm':'agy','start':'different'}),mock.patch.object(p,'agy_has_presence') as presence:
            self.assertFalse(p.agy_owner_live(INFO));presence.assert_not_called()

    @unittest.skipUnless(os.name == "posix", "Unix ownership")
    def test_unsafe_runtime_permissions_and_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);file=root/'x';file.write_text('');file.chmod(0o644)
            with self.assertRaises(p.AdapterError):p.agy_private(file)
            file.chmod(0o600);p.agy_private(file)
            link=root/'link';link.symlink_to(file)
            with self.assertRaises(p.AdapterError):p.agy_private(link)

    def test_unregistered_list_and_doctor_are_optional(self):
        with mock.patch.object(p,'agy_registrations',return_value=[]):
            self.assertEqual(self.adapter.list(self.ctx)['sessions'],[])
            self.assertEqual(self.adapter.diagnose(self.ctx)['status'],'disabled')

    def test_process_start_identity_uses_stable_locale(self):
        completed = argparse.Namespace(returncode=0, stdout='Sat Sep 19 12:00:00 2026\n')
        with mock.patch.object(p.subprocess, 'run', return_value=completed) as run:
            self.assertEqual(p._process_start_time(12), 'Sat Sep 19 12:00:00 2026')
        self.assertEqual(run.call_args.kwargs['env']['LC_ALL'], 'C')


@unittest.skipUnless(os.name=='posix','Unix bridge')
class Lifecycle(unittest.TestCase):
    def test_timeout_before_startup_publishes_no_registration(self):
        with tempfile.TemporaryDirectory(prefix='sp-owner-', dir='/tmp') as directory:
            root = Path(directory)
            errors = io.StringIO()
            output = io.StringIO()
            with mock.patch.object(p, 'agy_root', return_value=root), \
                    mock.patch.object(p, 'agy_process', side_effect=subprocess.TimeoutExpired('ps', 3)), \
                    contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
                code = p.main(['antigravity-bridge', 'serve', '--thread', THREAD])
            self.assertNotEqual(code, 0)
            self.assertIn('owner_unverifiable', errors.getvalue())
            self.assertFalse(output.getvalue())
            self.assertFalse(list(root.iterdir()))

    def test_uncertain_registration_only_permits_stopping_its_generation(self):
        with tempfile.TemporaryDirectory(prefix='sp-stop-', dir='/tmp') as directory:
            root = Path(directory)
            args = p.build_parser().parse_args(['antigravity-bridge', 'stop', '--thread', THREAD,
                                                '--antigravity-home', directory])
            key = hashlib.sha256((str(root.resolve()) + '\0' + THREAD).encode()).hexdigest()[:32]
            path = root / (key + '.json')
            path.write_text(json.dumps({**INFO, 'schemaVersion': 1, 'antigravityHome': str(root.resolve())}))
            path.chmod(0o600)
            with mock.patch.object(p, 'agy_root', return_value=root), \
                    mock.patch.object(p, 'agy_owner_live', return_value=None), \
                    mock.patch.object(p, 'agy_rpc', return_value={'stopped': True}) as rpc, \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(p.agy_registrations(args), [])
                rpc.assert_not_called()
                self.assertEqual(p.cmd_agy_bridge(args), 0)
                rpc.assert_called_once()
                self.assertEqual(rpc.call_args.args[1], {'op': 'stop', 'generation': GEN})
                for error in (FileNotFoundError(), ConnectionRefusedError()):
                    rpc.side_effect = error
                    with self.assertRaisesRegex(p.AdapterError, 'not_registered'):
                        p.cmd_agy_bridge(args)
                    self.assertTrue(path.exists())
                rpc.side_effect = None
                rpc.return_value = {'ok': False, 'reason': 'stale_generation'}
                with self.assertRaisesRegex(p.AdapterError, 'stop_refused'):
                    p.cmd_agy_bridge(args)

    def test_macos_presence_uses_numeric_names_and_preserves_uncertainty(self):
        process = {'pid': 12, 'uid': os.getuid(), 'comm': 'agy', 'start': 'born'}
        path = Path(INFO['antigravityHome']) / 'presence' / (THREAD + '.lock')
        with mock.patch.object(p.sys, 'platform', 'darwin'), \
             mock.patch.object(p, 'agy_process', return_value=process), \
             mock.patch.object(p, '_lsof_executable', return_value='/usr/sbin/lsof'), \
             mock.patch.object(p.subprocess, 'run') as run:
            run.return_value = subprocess.CompletedProcess([], 0, 'p12\nn' + str(path) + '\n')
            self.assertTrue(p.agy_owner_live(INFO))
            self.assertEqual(run.call_args.args[0], ['/usr/sbin/lsof', '-nP', '-a', '-p', '12', '-Fn'])
            self.assertEqual(run.call_args.kwargs['timeout'], 3)
            run.return_value = subprocess.CompletedProcess([], 0, 'n/other\n')
            self.assertIs(p.agy_owner_live(INFO), False)
            run.return_value = subprocess.CompletedProcess([], 1, '')
            self.assertIsNone(p.agy_owner_live(INFO))
            run.side_effect = subprocess.TimeoutExpired('lsof', 3)
            self.assertIsNone(p.agy_owner_live(INFO))

    def test_both_macos_process_lookups_can_time_out(self):
        row = subprocess.CompletedProcess([], 0, '1 123 /bin/agy\n', '')
        timeout = subprocess.TimeoutExpired('ps', 3)
        with mock.patch.object(p.sys, 'platform', 'darwin'), \
             mock.patch.object(p, 'agy_has_presence') as presence:
            for observations in ([timeout], [row, timeout]):
                with mock.patch.object(p.subprocess, 'run', side_effect=observations):
                    self.assertIsNone(p.agy_owner_live(INFO))
            for stdout, stderr, expected in (('', '', False), ('', 'error', None), ('bad', '', None)):
                observation = subprocess.CompletedProcess([], 1, stdout, stderr)
                with mock.patch.object(p.subprocess, 'run', return_value=observation):
                    self.assertIs(p.agy_owner_live(INFO), expected)
            presence.assert_not_called()

    def test_serve_refuses_an_unverified_request_and_propagates_owner_exit(self):
        with tempfile.TemporaryDirectory(prefix='sp-rpc-', dir='/tmp') as directory:
            home = Path(directory)
            (home / 'bin').mkdir()
            (home / 'bin/agentapi').touch(mode=0o700)
            for observations, operations, expected in (
                    ([True, False], ['status'], 'owner_not_live'),
                    ([None, None], ['status', 'stop'], 'owner_unverifiable')):
                requests = [{'op': op, 'generation': GEN} for op in operations]
                errors = io.StringIO()
                with self.subTest(observations=observations), \
                     mock.patch.object(p, 'agy_root', return_value=home), \
                     mock.patch.object(p, 'agy_owner', return_value={'pid': 12, 'start': 'born'}), \
                     mock.patch.object(p, 'agy_owner_live', side_effect=observations) as live, \
                     mock.patch.object(p.uuid, 'uuid4', return_value=GEN), \
                     mock.patch.object(p.socket.socket, 'accept', return_value=(mock.MagicMock(), None)), \
                     mock.patch.object(p, 'agy_peer_uid', return_value=os.getuid()), \
                     mock.patch.object(p, 'agy_read_frame', side_effect=requests), \
                     mock.patch.object(p, 'agy_write_frame') as write, \
                     contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(errors):
                    code = p.main(['antigravity-bridge', 'serve', '--thread', THREAD,
                                   '--antigravity-home', directory])
                    refused = write.call_args_list[0].args[1]
                    self.assertEqual(refused['reason'], expected)
                    self.assertFalse(refused['submitted'])
                    self.assertFalse(refused['retryAllowed'])
                    self.assertEqual(live.call_count, 2)
                    if operations[-1] == 'stop':
                        self.assertEqual(code, 0)
                        self.assertEqual(write.call_args.args[1], {'stopped': True})
                    else:
                        self.assertNotEqual(code, 0)
                        self.assertIn(expected, errors.getvalue())
                    self.assertFalse(list(home.glob('*.sock')))
                    self.assertFalse(list(home.glob('*.json')))

    def test_exited_owner_is_definitively_gone(self):
        with subprocess.Popen([sys.executable, '-c', 'pass']) as owner:
            self.assertEqual(owner.wait(timeout=10), 0)
            self.assertIs(p.agy_owner_live({**INFO, 'ownerPid': owner.pid}), False)

    def test_serve_distinguishes_uncertainty_recovery_death_and_ttl(self):
        with tempfile.TemporaryDirectory(prefix='sp-probe-', dir='/tmp') as directory:
            home = Path(directory)
            api = home / 'bin/agentapi'
            api.parent.mkdir()
            api.touch(mode=0o700)
            command = ['antigravity-bridge', 'serve', '--thread', THREAD,
                       '--antigravity-home', directory, '--ttl', '10']
            for observations, reason in (([None, None, None], 'owner_unverifiable'),
                                         ([False], 'owner_not_live'),
                                         ([None, None, True, None, None, True], None)):
                clock = mock.Mock()
                clock.monotonic.return_value = 0
                pending = iter(observations)
                def probe(info):
                    try:
                        return next(pending)
                    except StopIteration:
                        clock.monotonic.return_value = 10
                        return None
                errors = io.StringIO()
                with self.subTest(observations=observations), \
                     mock.patch.object(p, 'agy_root', return_value=home), \
                     mock.patch.object(p, 'agy_owner', return_value={'pid': 12, 'start': 'born'}), \
                     mock.patch.object(p, 'agy_owner_live', side_effect=probe) as live, \
                     mock.patch.object(p, 'time', clock), \
                     mock.patch.object(p.socket.socket, 'accept', side_effect=socket.timeout), \
                     contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(errors):
                    code = p.main(command)
                    self.assertEqual(live.call_count, len(observations) + (reason is None))
                    if reason:
                        self.assertNotEqual(code, 0)
                        self.assertIn(reason, errors.getvalue())
                    else:
                        self.assertEqual(code, 0, errors.getvalue())
                    self.assertFalse(list(home.glob('*.sock')))
                    self.assertFalse(list(home.glob('*.json')))

    def test_real_socket_signal_cleanup_and_stale_restart(self):
        with tempfile.TemporaryDirectory(prefix='sp85-', dir='/tmp') as d:
            root=Path(d);home=root/'home';runtime=root/'run';runtime.mkdir(mode=0o700)
            (home/'bin').mkdir(parents=True);api=home/'bin/agentapi'
            api.write_text('#!/bin/sh\nexit 0\n');api.chmod(0o700)
            script='''import argparse, pathlib, session_peer as p
p.agy_root=lambda create=False:pathlib.Path(RUNTIME)
p.agy_owner=lambda home,thread:{'pid':123,'start':'fixture'}
p.agy_owner_live=lambda info:True
p.cmd_agy_bridge(argparse.Namespace(action='serve',thread=THREAD,antigravity_home=HOME,ttl=20,max_requests=3))
'''.replace('RUNTIME',repr(str(runtime))).replace('THREAD',repr(THREAD)).replace('HOME',repr(str(home)))
            previous_generation = None
            lock_inode = None
            for shutdown_signal in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
                proc=subprocess.Popen([sys.executable,'-u','-c',script],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,cwd=Path(p.__file__).parent)
                try:
                    import selectors
                    sel=selectors.DefaultSelector();sel.register(proc.stdout,selectors.EVENT_READ)
                    self.assertTrue(sel.select(5));sel.close()
                    ready=json.loads(proc.stdout.readline());self.assertTrue(ready['ready'])
                    regpath=next(runtime.glob('*.json'));info=json.loads(regpath.read_text());info['_key']=regpath.stem
                    self.assertEqual(ready['generation'], info['generation'])
                    if previous_generation is not None:
                        self.assertNotEqual(info['generation'], previous_generation)
                    previous_generation = info['generation']
                    lockpath = runtime / (info['_key'] + '.lock')
                    if lock_inode is not None:
                        self.assertEqual(lockpath.stat().st_ino, lock_inode)
                    lock_inode = lockpath.stat().st_ino
                    with mock.patch.object(p,'agy_root',return_value=runtime):
                        self.assertTrue(p.agy_rpc(info,{'op':'status','generation':info['generation']})['ready'])
                        req={'op':'send','generation':info['generation'],'target':THREAD,'requestId':str(uuid.uuid4()),'text':'fixture'}
                        self.assertEqual(p.agy_rpc(info,req)['status'],'submitted')
                    proc.send_signal(shutdown_signal);self.assertEqual(proc.wait(timeout=5),0)
                    self.assertFalse(list(runtime.glob('*.sock')));self.assertFalse(list(runtime.glob('*.json')))
                    self.assertTrue(lockpath.is_file())
                    self.assertEqual(lockpath.stat().st_ino, lock_inode)
                    # Simulate residue from an uncatchable termination.
                    sock=runtime/(info['_key']+'.sock');sock.touch();regpath.write_text('{}')
                finally:
                    if proc.poll() is None:proc.kill();proc.wait()
                    proc.stdout.close();proc.stderr.close()

class IntegrationContracts(unittest.TestCase):
    def test_remote_unknown_and_refusal_keep_structured_evidence(self):
        for status in ('unknown', 'refused'):
            result={'schemaVersion':1,'command':'send','agent':'antigravity','ok':False,
                    'status':status,'requestId':str(uuid.uuid4()),'retryAllowed':False,
                    'reason':'native_outcome_unknown'}
            with mock.patch.object(p,'ssh_user_metadata',return_value={}),mock.patch.object(p.subprocess,'run',return_value=argparse.Namespace(returncode=1,stdout=json.dumps(result),stderr='')):
                self.assertEqual(p.run_remote('host',['send','--to','antigravity:'+THREAD],[]),result)

    def test_sender_requires_unique_registered_ancestor(self):
        with mock.patch.object(p,'agy_registrations',return_value=[INFO]),mock.patch.object(p.os,'getppid',return_value=12):
            self.assertEqual(p.agy_sender()['target'],'antigravity:'+THREAD)
        with mock.patch.object(p,'agy_registrations',return_value=[INFO,INFO]),mock.patch.object(p.os,'getppid',return_value=12):
            self.assertIsNone(p.agy_sender())

    def test_mcp_does_not_discover_unapproved_third_agent(self):
        import asyncio
        import session_peer_mcp as m
        adapter=m.Adapter({'local':{'agents':['claude','codex'],'capabilities':['list'],'codexHome':'/fixture'}})
        adapter.invoke=mock.AsyncMock(side_effect=[{'ok':True,'sessions':[{'agent':'claude'}],'discovery':{'claude':{'status':'ok'}}},{'ok':True,'sessions':[{'agent':'codex'}],'discovery':{'codex':{'status':'ok'}}}])
        result=asyncio.run(adapter.list_sessions())
        self.assertEqual([x['agent'] for x in result['sessions']],['claude','codex'])
        self.assertEqual([call.args[0][-1] for call in adapter.invoke.call_args_list],['claude','codex'])
        with self.assertRaises(m.PolicyError):asyncio.run(adapter.send_message('local','antigravity:'+THREAD,'hi'))

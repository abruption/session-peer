"""Ordinary MCP capture contracts using local synthetic output helpers only."""
import asyncio
import json
import os
import subprocess
import sys
import threading
import unittest
from unittest.mock import AsyncMock, Mock, patch

import session_peer_mcp as peer


class CLICapture(unittest.IsolatedAsyncioTestCase):
    def implementations(self):
        # Exercise the Windows stream implementation on every host as well as
        # native Windows CI. POSIX group ownership requires a POSIX host.
        return ([peer.invoke_posix] if os.name == 'posix' else []) + [peer.invoke_windows]

    async def test_normal_output_and_large_stdin(self):
        message = '가' * 100000
        for invoke in self.implementations():
            with self.subTest(implementation=invoke.__name__):
                out, code = await invoke([sys.executable, '-c',
                    'import json,sys; data=sys.stdin.buffer.read(); '
                    'print(json.dumps({"ok":True,"size":len(data)})); '
                    'sys.stderr.write("ordinary warning")'], message, timeout=5)
                self.assertEqual(code, 0)
                self.assertEqual(json.loads(out), {'ok': True, 'size': len(message.encode())})
                for script, expected_code in [('print("{\\"ok\\":true}")', 0),
                        ('import sys; print("{\\"ok\\":false}"); sys.exit(3)', 3)]:
                    out, code = await invoke([sys.executable, '-c', script], None, timeout=5)
                    self.assertEqual(code, expected_code)
                    self.assertEqual(peer.Adapter.decode(out, code)['ok'], code == 0)

    async def test_stdout_and_stderr_exact_boundary_and_overflow(self):
        for invoke in self.implementations():
            for stream in ('stdout', 'stderr'):
                for extra in (0, 1):
                    with self.subTest(implementation=invoke.__name__, stream=stream, extra=extra):
                        # A valid JSON prefix must never become overflow success.
                        script = ('import sys; sys.stdout.buffer.write(b\'{"ok":true}\'); '
                                  f'sys.{stream}.buffer.write(b" " * {64 - (11 if stream == "stdout" else 0) + extra})')
                        with patch.object(peer, 'CLI_STDOUT_BYTES', 64), patch.object(peer, 'CLI_STDERR_BYTES', 64):
                            if extra:
                                with self.assertRaises(peer.CLIOutputLimit):
                                    await invoke([sys.executable, '-c', script], None, timeout=5)
                            else:
                                out, code = await invoke([sys.executable, '-c', script], None, timeout=5)
                                self.assertEqual(peer.Adapter.decode(out, code), {'ok': True})

    async def test_timeout_and_repeated_cancellation_reap_child(self):
        for invoke in self.implementations():
            for cancel in (False, True):
                children = []
                spawned = asyncio.Event()
                original_popen = subprocess.Popen
                original_async_spawn = asyncio.create_subprocess_exec

                def spawn(*args, **kwargs):
                    child = original_popen(*args, **kwargs)
                    if args[0][0] == sys.executable:
                        children.append(child)
                        spawned.set()
                    return child

                async def spawn_async(*args, **kwargs):
                    child = await original_async_spawn(*args, **kwargs)
                    children.append(child)
                    spawned.set()
                    return child

                cleanup_started = asyncio.Event()
                thread_release = threading.Event()
                async_release = asyncio.Event()
                loop = asyncio.get_running_loop()
                if not cancel:
                    thread_release.set()
                    async_release.set()

                if invoke is peer.invoke_posix:
                    original_cleanup = peer.core.stop_codex_wake

                    def gated_cleanup(process, grace):
                        loop.call_soon_threadsafe(cleanup_started.set)
                        try:
                            if not thread_release.wait(5):
                                raise AssertionError('cleanup release was not observed')
                        finally:
                            original_cleanup(process, grace)

                    cleanup_patch = patch.object(peer.core, 'stop_codex_wake', side_effect=gated_cleanup)
                else:
                    original_cleanup = peer._stop_windows_cli

                    async def gated_cleanup(process):
                        cleanup_started.set()
                        try:
                            await asyncio.wait_for(async_release.wait(), 5)
                        finally:
                            await original_cleanup(process)

                    cleanup_patch = patch.object(peer, '_stop_windows_cli', side_effect=gated_cleanup)

                # Windows' Proactor constructs its own Popen subclass; record
                # the supported asyncio Process result rather than patch Popen.
                patcher = (patch.object(subprocess, 'Popen', side_effect=spawn)
                           if invoke is peer.invoke_posix else
                           patch.object(asyncio, 'create_subprocess_exec', side_effect=spawn_async))
                with self.subTest(implementation=invoke.__name__, cancel=cancel), patcher, cleanup_patch:
                    task = asyncio.create_task(invoke([sys.executable, '-c',
                        'import time; time.sleep(30)'], 'x' * (1024 * 1024), timeout=0.1 if not cancel else 30))
                    try:
                        await asyncio.wait_for(spawned.wait(), 5)
                        if cancel:
                            task.cancel()
                            await asyncio.wait_for(cleanup_started.wait(), 5)
                            task.cancel()
                            await asyncio.sleep(0)
                            thread_release.set()
                            async_release.set()
                        with self.assertRaises(asyncio.CancelledError if cancel else asyncio.TimeoutError):
                            await asyncio.wait_for(task, 5)
                        self.assertEqual(len(children), 1)
                        self.assertIsNotNone(children[0].returncode)
                    finally:
                        thread_release.set()
                        async_release.set()
                        if not task.done():
                            task.cancel()
                        await asyncio.gather(task, return_exceptions=True)

    async def test_cancellation_at_collection_completion_cannot_return_success(self):
        original = peer._cli_tasks
        loop = asyncio.get_running_loop()
        for invoke in self.implementations():
            with self.subTest(implementation=invoke.__name__):
                def completing(*args, **kwargs):
                    tasks, io, exceeded, collect = original(*args, **kwargs)
                    invocation = asyncio.current_task()

                    async def cancel_at_completion(timeout):
                        stdout = await collect(timeout)
                        # On old wait_for implementations this cancellation is
                        # delivered with the separate collection task done.
                        loop.call_soon(invocation.cancel)
                        return stdout

                    return tasks, io, exceeded, cancel_at_completion

                with patch.object(peer, '_cli_tasks', side_effect=completing):
                    task = asyncio.create_task(invoke(
                        [sys.executable, '-c', 'print("ordinary")'], None, timeout=5))
                    with self.assertRaises(asyncio.CancelledError):
                        await task

    async def test_adapter_maps_overflow_without_decoding_or_retry(self):
        adapter = peer.Adapter({})
        implementation = 'invoke_posix' if os.name == 'posix' else 'invoke_windows'
        for error, reason in [(peer.CLIOutputLimit(), 'cli_output_limit'),
                              (asyncio.TimeoutError(), 'outcome_unknown')]:
            with patch.object(peer, implementation, AsyncMock(side_effect=error)) as invoke, \
                    patch.object(adapter, 'decode') as decode:
                result = await adapter.invoke(['send'], 'ordinary message')
                self.assertFalse(result['ok'])
                self.assertEqual(result['reason'], reason)
                self.assertIn('do not automatically retry', result['error'])
                invoke.assert_awaited_once()
                decode.assert_not_called()

    @unittest.skipUnless(os.name == 'posix', 'POSIX cleanup ownership')
    async def test_owned_readers_need_no_inherited_eof_after_cleanup(self):
        # Model a pipe whose EOF is outside the wrapper's control, without
        # creating external sessions or leaving helper descendants behind.
        original = peer._read_cli_pipe
        pending = []

        async def delayed(stream, *args, **kwargs):
            await original(stream, *args, **kwargs)
            pending.append(asyncio.current_task())
            await asyncio.Future()

        with patch.object(peer, '_read_cli_pipe', side_effect=delayed):
            with self.assertRaises(asyncio.TimeoutError):
                await asyncio.wait_for(peer.invoke_posix([sys.executable, '-c', 'print("ordinary")'],
                                                        None, timeout=.1), 3)
        self.assertTrue(pending)
        self.assertTrue(all(task.done() for task in pending))

    @unittest.skipUnless(os.name == 'posix', 'POSIX wake grace')
    async def test_overflow_preserves_wake_grace_and_cleanup_drains(self):
        original = peer.core.stop_codex_wake
        calls = []

        def cleanup(process, grace):
            calls.append(grace)
            original(process, .01)

        with patch.object(peer, 'CLI_STDOUT_BYTES', 64), \
                patch.object(peer.core, 'stop_codex_wake', side_effect=cleanup):
            with self.assertRaises(peer.CLIOutputLimit):
                await peer.invoke_posix([sys.executable, '-c',
                    'import sys; sys.stdout.write("x" * 10000); sys.stdout.flush()', '--wake'], None)
        self.assertEqual(calls, [peer.WAKE_CLI_CLEANUP_GRACE])

    async def test_cleanup_failure_cannot_replace_repeated_cancellation(self):
        tasks = [asyncio.create_task(asyncio.sleep(30)) for _ in range(3)]
        io = asyncio.gather(*tasks)
        exceeded = asyncio.create_task(asyncio.sleep(30))

        cleanup_started = asyncio.Event()
        release = asyncio.Event()

        async def fail_cleanup():
            cleanup_started.set()
            await release.wait()
            raise OSError('synthetic cleanup failure')

        cleanup = asyncio.create_task(fail_cleanup())
        task = asyncio.create_task(peer._finish_cli_cleanup(cleanup, tasks, io, exceeded, False))
        try:
            await cleanup_started.wait()
            task.cancel()
            await asyncio.sleep(0)
            task.cancel()
            await asyncio.sleep(0)
            release.set()
            with self.assertRaises(asyncio.CancelledError):
                await task
        finally:
            release.set()
            await asyncio.gather(task, return_exceptions=True)
        self.assertTrue(cleanup.done())
        self.assertTrue(all(item.done() for item in tasks))
        self.assertTrue(exceeded.done())

    async def test_capture_failure_survives_cleanup_failure_but_success_does_not(self):
        for invoke in self.implementations():
            for mode in ('overflow', 'timeout', 'normal'):
                with self.subTest(implementation=invoke.__name__, mode=mode):
                    if invoke is peer.invoke_posix:
                        original = peer.core.stop_codex_wake

                        def fail_cleanup(process, grace):
                            original(process, .01)
                            raise OSError('synthetic cleanup failure')

                        patcher = patch.object(peer.core, 'stop_codex_wake', side_effect=fail_cleanup)
                    else:
                        original = peer._stop_windows_cli

                        async def fail_cleanup(process):
                            await original(process)
                            raise OSError('synthetic cleanup failure')

                        patcher = patch.object(peer, '_stop_windows_cli', side_effect=fail_cleanup)
                    script = {'overflow': 'print("x" * 10000)',
                              'timeout': 'import time; time.sleep(30)',
                              'normal': 'print("ordinary")'}[mode]
                    expected = {'overflow': peer.CLIOutputLimit,
                                'timeout': asyncio.TimeoutError, 'normal': OSError}[mode]
                    with patcher, patch.object(peer, 'CLI_STDOUT_BYTES', 64):
                        with self.assertRaises(expected):
                            await invoke([sys.executable, '-c', script], None,
                                         timeout=.1 if mode == 'timeout' else 5)

    async def test_windows_process_exit_races_keep_bounded_waits_and_close_pipes(self):
        for stage in ('terminate', 'kill'):
            with self.subTest(stage=stage):
                process = Mock()
                process.returncode = None
                process.wait = AsyncMock(side_effect=([None] if stage == 'terminate' else
                                                      [asyncio.TimeoutError(), None]))
                getattr(process, stage).side_effect = ProcessLookupError
                await peer._stop_windows_cli(process)
                process.terminate.assert_called_once()
                self.assertEqual(process.wait.await_count, 1 if stage == 'terminate' else 2)
                if stage == 'kill':
                    process.kill.assert_called_once()
                process._transport.close.assert_called_once()

    async def test_windows_cleanup_escalation_and_transport_closure(self):
        class Transport:
            closed = False
            def close(self):
                self.closed = True

        class Process:
            returncode = None
            _transport = Transport()
            terminate = Mock()
            kill = Mock()
            wait = AsyncMock(side_effect=asyncio.TimeoutError)

        process = Process()
        with self.assertRaises(asyncio.TimeoutError):
            await peer._stop_windows_cli(process)
        process.terminate.assert_called_once()
        process.kill.assert_called_once()
        self.assertTrue(process._transport.closed)

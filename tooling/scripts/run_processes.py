from __future__ import annotations

import argparse
import asyncio
import os
import shlex
import signal
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ProcessSpec:
    name: str
    cwd: Path
    command: tuple[str, ...]


def parse_process_spec(value: str, *, repo_root: Path) -> ProcessSpec:
    try:
        name, relative_cwd, raw_command = value.split("::", 2)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "Process must use NAME::WORKDIR::COMMAND format."
        ) from exc

    cwd = (repo_root / relative_cwd).resolve()
    command = tuple(shlex.split(raw_command))
    if not name.strip() or not cwd.is_dir() or not command:
        raise argparse.ArgumentTypeError(f"Invalid process specification: {value}")
    return ProcessSpec(name=name.strip(), cwd=cwd, command=command)


async def stop_processes(
    processes: list[tuple[ProcessSpec, asyncio.subprocess.Process]],
) -> None:
    for _, process in processes:
        if process.returncode is None:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass

    try:
        await asyncio.wait_for(
            asyncio.gather(*(process.wait() for _, process in processes)),
            timeout=5,
        )
    except asyncio.TimeoutError:
        for _, process in processes:
            if process.returncode is None:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        await asyncio.gather(*(process.wait() for _, process in processes))


async def run(specs: list[ProcessSpec]) -> int:
    processes: list[tuple[ProcessSpec, asyncio.subprocess.Process]] = []
    try:
        for spec in specs:
            print(f"[run] starting {spec.name}: {' '.join(spec.command)}", flush=True)
            process = await asyncio.create_subprocess_exec(
                *spec.command,
                cwd=spec.cwd,
                start_new_session=True,
            )
            processes.append((spec, process))

        loop = asyncio.get_running_loop()
        stop_signal = loop.create_future()
        for handled_signal in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(
                handled_signal,
                lambda value=handled_signal: (
                    stop_signal.set_result(value) if not stop_signal.done() else None
                ),
            )

        wait_tasks = {
            asyncio.create_task(process.wait()): spec for spec, process in processes
        }
        signal_task = asyncio.ensure_future(stop_signal)
        try:
            done, _ = await asyncio.wait(
                [*wait_tasks, signal_task],
                return_when=asyncio.FIRST_COMPLETED,
            )
            if signal_task in done:
                return 128 + int(signal_task.result())

            completed_task = next(task for task in done if task in wait_tasks)
            spec = wait_tasks[completed_task]
            exit_code = completed_task.result()
            print(f"[run] {spec.name} exited with status {exit_code}.", flush=True)
            return exit_code if exit_code != 0 else 1
        finally:
            for task in wait_tasks:
                if not task.done():
                    task.cancel()
            if not signal_task.done():
                signal_task.cancel()
    finally:
        await stop_processes(processes)


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Run and supervise repository services.")
    parser.add_argument("--process", action="append", required=True)
    args = parser.parse_args()
    specs = [parse_process_spec(value, repo_root=repo_root) for value in args.process]
    return asyncio.run(run(specs))


if __name__ == "__main__":
    raise SystemExit(main())

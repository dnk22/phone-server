"""Read-only CPU/RSS sampler for explicitly selected Master processes (macOS/Linux)."""
import argparse
import json
import statistics
import subprocess
import time


def sample(pid):
    raw = subprocess.check_output(["ps", "-p", str(pid), "-o", "lstart=", "-o", "%cpu=", "-o", "rss="],
                                  text=True, timeout=5).strip()
    started, cpu, rss = raw.rsplit(maxsplit=2)
    return started, float(cpu), int(rss)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--process", action="append", required=True, metavar="LABEL=PID")
    parser.add_argument("--seconds", type=int, default=60)
    parser.add_argument("--interval", type=int, default=5)
    args = parser.parse_args()
    if not 1 <= args.interval <= args.seconds <= 86400:
        parser.error("Require 1 <= interval <= seconds <= 86400")
    processes = {}
    for item in args.process:
        label, sep, pid = item.partition("=")
        if not sep or not label.isidentifier() or label in processes or not pid.isdecimal() or int(pid) <= 0:
            parser.error("Expected unique LABEL=positive_PID")
        processes[label] = int(pid)
    if len(set(processes.values())) != len(processes):
        parser.error("A PID must not be counted twice")
    samples = {label: [] for label in processes}
    identities = {}
    deadline = time.monotonic() + args.seconds
    while True:
        for label, pid in processes.items():
            started, cpu, rss = sample(pid)
            if identities.setdefault(label, started) != started:
                raise SystemExit("PID changed during sampling; no result accepted")
            samples[label].append((cpu, rss))
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        time.sleep(min(args.interval, remaining))
    print(json.dumps({label: {"samples": len(rows), "cpu_percent_mean": round(statistics.mean(r[0] for r in rows), 2),
                              "cpu_percent_peak": max(r[0] for r in rows),
                              "rss_kib_mean": round(statistics.mean(r[1] for r in rows), 2),
                              "rss_kib_peak": max(r[1] for r in rows)}
                      for label, rows in samples.items()}, indent=2))


if __name__ == "__main__":
    main()

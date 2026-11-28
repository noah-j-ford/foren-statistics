import pstats
import pandas as pd

import json, time
from contextlib import contextmanager
from pathlib import Path
from tqdm import tqdm
from config import TIMINGS_PATH

TIMINGS = Path(TIMINGS_PATH)
STAGE_NAMES = ['Cleaning raw results...', 
               'Parsing results...', 
               'Getting competitor stats...',
               'Getting school stats...',             # N/A progress
               'Getting tournament stats...',         # N/A progress
               'Parsing raw sections...', 
               'Attaching sections to entries...',
               'Creating sections by judge...',
               'Getting stats by judge...',
               'Simulating head-to-heads...', 
               'Creating elo sections by room...',
               'Running full Elo simulations...', 
               'Creating the depth chart...',         # N/A progress
               ]

OVERALL_TOTAL = 1000

class StageHandle:
    def __init__(self, parent, inner, weight, total):
        self.parent, self.inner, self.weight, self.total = parent, inner, weight, total
        self.credited = 0.0

    def update(self, n=1):
        self.inner.update(n)
        if self.total:
            amount = min(self.weight * n / self.total,
                         self.weight - self.credited)   # never exceed the stage's share
            if amount > 0:
                self.credited += amount
                self.parent.bar.update(amount)
                
    def wrap(self, iterable, total=None):
        total = total or (len(iterable) if hasattr(iterable, '__len__') else None)
        if total:
            self.total = total
            self.inner.total = total
            self.inner.refresh()
        for item in iterable:
            yield item
            self.update()


class Stages:
    current = None   # the active StageHandle, if any

    def __init__(self, names):
        last = json.loads(TIMINGS.read_text()) if TIMINGS.exists() else {}
        default = OVERALL_TOTAL / len(last) if last else 1.0
        self.weights = {n: last.get(n, default) for n in names}
        self.base = 0.0          # summed weight of completed stages
        self.new = {}
        self.bar = tqdm(total=OVERALL_TOTAL, position=0, desc='Overall',
                        bar_format='{desc} {percentage:3.0f}%|{bar}| {elapsed}<{remaining}')

    @contextmanager
    def stage(self, name, total=None):
        w = self.weights[name]
        inner = tqdm(total=total, position=1, leave=False, desc=name, unit='it')
        handle = StageHandle(self, inner, w, total)
        Stages.current = handle
        t0 = time.perf_counter()
        try:
            yield handle
        finally:
            Stages.current = None
            inner.close()
        self.new[name] = time.perf_counter() - t0
        self.base += w
        self.bar.n = self.base          # snap to exact value, fixing float drift
        self.bar.refresh()

    def save(self):
        total = sum(self.new.values())
        for name, t in self.new.items():
            self.new[name] = max(1, round((t / total) * OVERALL_TOTAL))
        TIMINGS.write_text(json.dumps(self.new))
        self.bar.n = OVERALL_TOTAL
        self.bar.refresh()
        self.bar.close()
        

def progress(iterable, total=None):
    """Wrap a loop's iterable in the active stage's bar.
    Returns the iterable unchanged when no stage is active (notebooks, tests)."""
    if Stages.current is None:
        return iterable
    return Stages.current.wrap(iterable, total)


def get_profiler_stats():
    # command prompt: python -m cProfile -o run_11_26_26.prof main.py
    profile_path = r"C:\Users\noahj\Desktop\Forensics\Code\foren-statistics\run_11_27_26.prof"
    
    p = pstats.Stats(profile_path).sort_stats("cumulative")
    rows = []
    for (filename, line, func_name), (cc, nc, tt, ct, callers) in p.stats.items():
        rows.append({
            "filename": filename,
            "line": line,
            "function": func_name,
            "primitive_calls": cc,
            "total_calls": nc,
            "tottime": tt,
            "percall_tot": tt / nc if nc else 0,
            "cumtime": ct,
            "percall_cum": ct / cc if cc else 0,
        })
    
    df = pd.DataFrame(rows).sort_values(by="cumtime", ascending=False)
    
    df.to_excel("Profile Times.xlsx", index=False)
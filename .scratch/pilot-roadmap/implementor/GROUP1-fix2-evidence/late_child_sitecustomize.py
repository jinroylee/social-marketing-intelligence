import os
if os.environ.get('G1_LATE_FIRST_TICK'):
    import time
    from smi_runtime.runtime import LocalRuntime
    _tick, _late = LocalRuntime.tick, [float(os.environ['G1_LATE_FIRST_TICK'])]

    def tick(self, *args, **kwargs):
        if _late:
            time.sleep(_late.pop())
        return _tick(self, *args, **kwargs)
    LocalRuntime.tick = tick

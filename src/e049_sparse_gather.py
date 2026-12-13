"""Optional sparse partition gather; no replacement of native runtime."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from src.partition_reference import policy

def gather(items, partitions, workers, fn):
    policy((partitions,workers))
    # Only nonempty slices, same stride and reverse submission as original.
    batches=[items[i::partitions] for i in range(min(len(items),partitions))]
    if workers==1 or len(batches)<=1:
        return [row for batch in reversed(batches) for row in fn(batch)]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs=[pool.submit(fn,batch) for batch in reversed(batches)]
        return [row for job in as_completed(jobs) for row in job.result()]

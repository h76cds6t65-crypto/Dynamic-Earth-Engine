"""M168 bounded same-capture viewport batching; no new physics authority."""
from src.committed_map_candidate import views
from src.natural import need

def observe(c,identity,head,requests,*,batched=True):
    need(type(requests) is tuple,'requests')
    # An empty batch still validates the capture, as does the sequential path.
    if batched or not requests:return views(c,identity,head,requests)
    return [views(c,identity,head,(r,))[0] for r in requests]

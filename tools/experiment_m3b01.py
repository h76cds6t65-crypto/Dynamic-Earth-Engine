import json,tempfile,pathlib,time,statistics
from src import editor_branch as ed,m0_v19 as rt
from src.m0 import digest

def run():
    with tempfile.TemporaryDirectory() as tmp:
        root=pathlib.Path(tmp);w=rt.World(root/'parent.db')
        try:
            for i in range(1,5):
                s=w.snapshot();w.execute('coordinator',rt.command('step'+str(i),s['version'],'step',to=i*250000000),s['generation'])
            parent=w.verify();raw=(root/'parent.db').read_bytes();b=ed.fork(w,root/'edited.db',2)
            try:
                meta=b.metadata();before=b.snapshot();p=ed.intent(meta,'rise',before['version'],'sea_level',500);preview=b.preview(p);assert b.snapshot()==before;rise=b.commit(p);assert rise==preview and b.commit(p)==rise
                s=b.snapshot();down=b.commit(ed.intent(meta,'fall',s['version'],'sea_level',0));s=b.snapshot();step=b.commit(ed.intent(meta,'advance',s['version'],'step',750000000));end=b.verify();ps=[ed.intent(meta,'p'+str(i),end['version'],'sea_level',i*50) for i in range(8)]
                reference=lambda:[b.preview(p) for p in ps];optimized=lambda:b.preview_many(ps);assert reference()==optimized()
                timings=[]
                for i in range(5):
                    row={}
                    for name,fn in ([('reference',reference),('optimized',optimized)] if i%2==0 else [('optimized',optimized),('reference',reference)]):
                        start=time.perf_counter_ns();out=fn();row[name+'_ns']=time.perf_counter_ns()-start;row[name+'_hash']=digest(out)
                    assert row['reference_hash']==row['optimized_hash'];timings.append(row)
                b.close();b=ed.Branch(root/'edited.db');assert b.verify()==end
                assert w.verify()==parent and (root/'parent.db').read_bytes()==raw
                med={k:statistics.median(r[k] for r in timings) for k in ('reference_ns','optimized_ns')}
                return dict(parent_version=parent['version'],parent_tick=parent['tick'],fork_version=meta['fork_version'],fork_tick=meta['fork_tick'],branch_version=end['version'],branch_tick=end['tick'],parent_bytes_unchanged=True,reopen_equal=True,duplicate_equal=True,rise=rise['source_sink'],fall=down['source_sink'],step_provenance=step['provenance'],timings=timings,medians=med,improvement=1-med['optimized_ns']/med['reference_ns'])
            finally:b.close()
        finally:w.close()
if __name__=='__main__': print(json.dumps(run(),indent=2))

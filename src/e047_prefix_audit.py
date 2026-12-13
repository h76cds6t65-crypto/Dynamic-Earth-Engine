"""Pure evidence-prefix totals, not a simulation or a persistent authority."""
def reference(vectors):
    return [tuple(sum(row[j] for row in vectors[:i]) for j in range(len(vectors[0])))
            for i in range(1,len(vectors)+1)] if vectors else []

def running(vectors):
    if not vectors:return []
    sums=[0]*len(vectors[0]); out=[]
    for row in vectors:
        if len(row)!=len(sums):raise ValueError('vector width')
        for j,x in enumerate(row):sums[j]+=x
        out.append(tuple(sums))
    return out

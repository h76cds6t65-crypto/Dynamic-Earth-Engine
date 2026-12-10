"""Diagnostic side-by-side from actual mesh; no invented terrain."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap,Normalize
from mpl_toolkits.mplot3d.art3d import Poly3DCollection


def load(path):
    v=[]; f=[]; n=[]
    for line in Path(path).read_text().splitlines():
        if line.startswith('v '): v.append(tuple(map(float,line.split()[1:])))
        if line.startswith('vn '): n.append(tuple(map(float,line.split()[1:])))
        if line.startswith('f '): f.append(tuple(int(i.split('/')[0])-1 for i in line.split()[1:]))
    v=np.array(v)/1000; f=np.array(f); tri=v[f]; cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    if not n:
        n=np.zeros_like(v)
        for k in range(3): np.add.at(n,f[:,k],cross)
        n/=np.linalg.norm(n,axis=1)[:,None]
    normal=np.array(n)[f].mean(axis=1); normal/=np.linalg.norm(normal,axis=1)[:,None]
    return tri,normal


def render():
    paths=['evidence/M0R64-landscape.obj','evidence/M0R65-landscape.obj']; cmap=LinearSegmentedColormap.from_list('height',['#456078','#849895','#aab78a','#648267','#b0a38d','#ece4d5']); norm=Normalize(-.2,1.25)
    sun=np.array([-.5,-.4,.75]); sun/=np.linalg.norm(sun)
    fig=plt.figure(figsize=(12,6),dpi=160,facecolor='#f6f6f3')
    for i,(path,title) in enumerate(zip(paths,['GEO01 baseline','GEO02 constrained candidate'])):
        tri,n=load(path); colors=cmap(norm(tri[:,:,2].mean(axis=1))); colors[:,:3]*=(.58+.42*np.maximum(n@sun,0))[:,None]
        ax=fig.add_subplot(1,2,i+1,projection='3d',facecolor='#f6f6f3'); ax.add_collection3d(Poly3DCollection(tri,facecolors=colors,edgecolors='none')); ax.set(xlim=(0,8),ylim=(-8,0),zlim=(-.2,1.3),xlabel='x (km)',ylabel='y (km)',zlabel='Height (km)',title=title); ax.set_box_aspect((8,8,1.5)); ax.view_init(35,-65)
    fig.suptitle('GEO02 | same synthetic terrain, same shading and scale',fontsize=16); fig.text(.5,.055,'4,096 display triangles each; elevation colors only. No physical change.',ha='center'); fig.subplots_adjust(left=.02,right=.94,bottom=.12,top=.9,wspace=.03); fig.savefig('evidence/M0R65-landscape-preview.png'); plt.close(fig)

if __name__=='__main__': render()

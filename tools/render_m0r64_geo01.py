"""Diagnostic plot of the actual exported mesh, no physical changes."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LightSource, LinearSegmentedColormap, Normalize
from mpl_toolkits.mplot3d.art3d import Poly3DCollection


def render():
    v=[]; f=[]
    for line in Path('evidence/M0R64-landscape.obj').read_text().splitlines():
        if line.startswith('v '): v.append(tuple(map(float,line.split()[1:])))
        if line.startswith('f '): f.append(tuple(int(i)-1 for i in line.split()[1:]))
    v=np.array(v)/1000; f=np.array(f); tri=v[f]; h=tri[:,:,2].mean(axis=1)
    cmap=LinearSegmentedColormap.from_list('height',['#456078','#849895','#aab78a','#648267','#b0a38d','#ece4d5'])
    norm=Normalize(v[:,2].min(),v[:,2].max()); colors=cmap(norm(h))
    normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); normal/=np.linalg.norm(normal,axis=1)[:,None]
    sun=np.array([-.5,-.4,.75]);sun/=np.linalg.norm(sun); colors[:,:3]*=(.58+.42*np.maximum(normal@sun,0))[:,None]
    fig=plt.figure(figsize=(10,6.5),dpi=160,facecolor='#f6f6f3'); ax=fig.add_subplot(111,projection='3d',facecolor='#f6f6f3')
    ax.add_collection3d(Poly3DCollection(tri,facecolors=colors,edgecolors='none',linewidths=0)); ax.set_xlim(0,8);ax.set_ylim(-8,0);ax.set_zlim(-.2,1.3);ax.set_box_aspect((8,8,1.5));ax.view_init(35,-65);ax.set_xlabel('Local x (km)');ax.set_ylabel('Local y (km)');ax.set_zticks([0,.6,1.2]);ax.set_zlabel('Height (km)',labelpad=8); ax.set_title('GEO01 | synthetic elevation mesh',pad=15,fontsize=17)
    fig.text(.5,.04,'32 × 32 source cells • 4,096 display triangles • 1:1 geometric scale\nElevation colors only; no water, vegetation or real DEM.',ha='center',fontsize=10)
    fig.subplots_adjust(left=.03,right=.86,bottom=.13,top=.91);fig.savefig('evidence/M0R64-landscape-preview.png');plt.close(fig)

if __name__=='__main__': render()

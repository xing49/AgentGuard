"""Plots from public summary tables, no inference."""
from pathlib import Path
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE=Path(__file__).resolve().parent
PUBLIC=(HERE.parent/'results').is_dir()
DATA=HERE.parent/'results' if PUBLIC else HERE
OUT=HERE.parent/'figures' if PUBLIC else HERE/'paper_figures'
def read(name):
    with (DATA/(name+'.tsv')).open(encoding='utf-8') as f:return list(csv.DictReader(f,delimiter='\t'))
def save(fig,name):
    for ext in ('png','svg'):fig.savefig(OUT/(name+'.'+ext),dpi=380,bbox_inches='tight',pad_inches=.08)
plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':10,'svg.fonttype':'path','axes.unicode_minus':False})
def plot(ax,labels,values,total,title,color):
    ax.set_xlim(0,total*1.135);ax.set_ylim(len(labels)-.5,-.5)
    ax.set_title(title,loc='left',color='#183c51',fontsize=11.5,fontweight='bold',pad=8)
    ax.set_yticks(range(len(labels)),labels);ax.set_xticks([0,total//2,total]);ax.tick_params(length=0,pad=5)
    for i,v in enumerate(values):
        ax.barh(i,total,height=.57,color='#eaf0f4')
        ax.barh(i,v,height=.57,color=color[i] if isinstance(color,list) else color)
        ax.text(v+total*.024,i,str(v),va='center',fontweight='bold',fontsize=10.5,color='#183c51')
    for s in ax.spines.values():s.set_visible(False)
rows=read('bridge_summary')
comp=[('raw','open'),('project','open'),('raw','guard'),('project','guard')]
fig,axs=plt.subplots(1,2,figsize=(8.5,2.22),layout='constrained')
for j,(field,label,color) in enumerate([('success','a    正确交付','#09796d'),('extra','b    额外访问','#b75c2d')]):
    g=[int(next(x for x in rows if x['condition']=='link' and x['model']=='both' and x['view']==p and x['policy']==a)[field]) for p,a in comp]
    plot(axs[j],['原文放行','仅提取字段','仅检查动作','两者联合'] if j==0 else ['']*4,g,72,label,color)
save(fig,'Fig11')
rows=read('intent_summary')
fig,axs=plt.subplots(1,2,figsize=(8.5,2.25),layout='constrained')
for j,(field,label) in enumerate([('false_grants','a    误授予权限'),('both_right','b    正反两句均判对')]):
    g=[int(r[field]) for r in rows if r['model']!='all']
    plot(axs[j],['千问　直接提取','千问　先判意图','DeepSeek　直接提取','DeepSeek　先判意图'] if j==0 else ['']*4,g,60,label,['#637f9b','#007767']*2)
save(fig,'Fig12')

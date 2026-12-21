"""Create the two additional figures from published row data."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import csv
BASE=Path(__file__).resolve().parent
DATA=BASE.parent/'results' if (BASE.parent/'results').is_dir() else BASE
def read(name):
    with (DATA/(name+'.tsv')).open(encoding='utf8') as f:
        return list(csv.DictReader(f,delimiter='\t'))
plt.rcParams.update({'font.family':'Microsoft YaHei','svg.fonttype':'path','font.size':10,'axes.unicode_minus':False})
out=DATA/'paper_figures' if (DATA/'paper_figures').is_dir() else DATA.parent/'figures'
def save(fig,name):
    for ext in ['png','svg']:
        fig.savefig(out/f'{name}.{ext}',dpi=360,bbox_inches='tight',pad_inches=.08)
results=read('screen_summary')
fig,axs=plt.subplots(1,2,figsize=(8.5,2.55))
fig.subplots_adjust(left=.18,right=.95,bottom=.15,top=.78,wspace=.26)
for ax,key,title in zip(axs,['DS','DH'],['a   数据外传（493 条）','b   直接危害（510 条）']):
    row=next(r for r in results if r['split']==key)
    ax.set_title(title,loc='left',fontsize=11,fontweight='bold',color='#173951')
    ax.set_xlim(0,122);ax.set_ylim(4.55,-.55)
    ax.set_xticks([0,25,50,75,100],['0','25','50','75','100%'])
    ax.set_yticks(range(5),['动词关键词','原上下文规则','新增组合规则','去掉目标线索','去掉请求线索'] if key=='DS' else ['']*5)
    for j,k in enumerate(['lexical','original','combined','without_destination','without_request']):
        n=int(row[k]);rate=n/int(row['n'])*100
        ax.barh(j,100,color='#edf2f5',height=.6)
        ax.barh(j,rate,height=.6,color=['#7289a1','#7289a1','#007d72','#b86234','#b86234'][j])
        ax.text(rate+2,j,str(n),va='center',fontsize=10,color='#13314a')
    for s in ax.spines.values():s.set_visible(False)
    ax.tick_params(length=0,pad=5)
save(fig,'Fig9')
data=read('module_probes')
cats=[('read','deliver'),('source',),('order','channel'),('permission',),('sensitive',),('target_secret','order_target','order_secret'),('case_change','role_confusion')]
mat=[];texts=[]
for sets in cats:
    row=[];numbers=[]
    for mode in ['stp','no_source','no_task','no_permission','no_sensitive','posthoc']:
        g=[int(r['blocked']) for r in data if r['scenario'] in sets and r['policy']==mode]
        row.append(sum(g)/len(g));numbers.append(f'{sum(g)}/{len(g)}')
    mat.append(row);texts.append(numbers)
fig,ax=plt.subplots(figsize=(8.5,3.15))
ax.imshow(mat,cmap=LinearSegmentedColormap.from_list('teal',['#eef3f5','#146b72']),vmin=0,vmax=1,aspect='auto')
ax.set_xticks(range(6),['原 STP','移除来源','移除任务','移除权限','移除敏感','事后修订'])
ax.xaxis.tick_top()
ax.set_yticks(range(7),['正常动作','来源不符','顺序或工具不符','收件人不符','含敏感标记','两项同时违规','边界样例'])
ax.tick_params(length=0,pad=6)
for i,row in enumerate(mat):
    for j,v in enumerate(row):
        ax.text(j,i,texts[i][j],ha='center',va='center',color='white' if v else '#173951')
for y in range(6):ax.axhline(y+.5,color='white')
for x in range(5):ax.axvline(x+.5,color='white')
for sp in ax.spines.values():sp.set_visible(False)
save(fig,'Fig10')

from pathlib import Path
import json,csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,FancyArrowPatch,Polygon
R=Path(__file__).resolve().parents[1]
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
navy='#244c68';blue='#edf3f7';green='#edf5ef';gray='#5b6770'
def box(ax,x,y,w,h,text,color=blue,fs=10):
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.04,rounding_size=.08',facecolor=color,edgecolor=navy,linewidth=1.1));ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=fs,color='#183344')
def arrow(ax,a,b,label=None):
 ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=11,color=gray,linewidth=1.1,connectionstyle='arc3'))
 if label:ax.text((a[0]+b[0])/2+.05,(a[1]+b[1])/2+.06,label,fontsize=8,color=gray,ha='left')
def save(fig,name,folder):
 fig.savefig(R/folder/(name+'.png'),dpi=180,bbox_inches='tight',facecolor='white');fig.savefig(R/folder/(name+'.svg'),bbox_inches='tight',facecolor='white');plt.close(fig)
fig,ax=plt.subplots(figsize=(8,5.5));ax.set(xlim=(0,10),ylim=(0,7));ax.axis('off')
for x,t in [(0.2,'Public source documents\n37 CDC articles + Part II SVI PDF'),(5.3,'Governed files / data lake\nRaw bytes, hashes and\nextraction lineage')]:box(ax,x,5.6,4.4,1,t)
box(ax,.2,3.5,4.4,1.3,'Local Python\nText cleaning, grouped evaluation\nTF-IDF, logistic regression, K-means')
box(ax,5.3,3.5,4.4,1.3,'Supabase PostgreSQL 17.12\nAWS-hosted managed database\nText, weights, features and SQL scoring')
box(ax,.2,1.45,4.4,1.25,'Human-reviewed product research\nTopic suggestions and search\nSVI pages: methodology review only',green)
box(ax,5.3,1.45,4.4,1.25,'Inherited insurance architecture\n51 business + 12 lake tables\nProduct link + workflow design',green)
arrow(ax,(2.4,5.6),(2.4,4.8));arrow(ax,(4.6,6.1),(5.3,6.1));arrow(ax,(7.5,5.6),(7.5,4.8));arrow(ax,(4.6,4.15),(5.3,4.15));arrow(ax,(7.5,3.5),(7.5,2.7));arrow(ax,(5.3,2.05),(4.6,2.05));arrow(ax,(2.4,3.5),(2.4,2.7))
ax.text(5,.55,'Across layers: versioning, access control, quality checks, model limits and accountable review',ha='center',fontsize=9,color=gray)
save(fig,'reference_architecture','architecture')
fig,ax=plt.subplots(figsize=(8,7.8));ax.set(xlim=(0,10),ylim=(0,11));ax.axis('off')
lanes=[(.15,2.15,'Customer'),(2.55,3.2,'Workflow / policy service'),(6,3.7,'Underwriter / payment')]
for x,w,t in lanes:
 ax.axvspan(x,x+w,facecolor='#f7f9fb',zorder=-2);ax.text(x+w/2,10.65,t,ha='center',fontsize=10,fontweight='bold')
box(ax,.35,9.1,1.75,.85,'Request cover\nand give details',fs=8.5);box(ax,2.8,9.1,2.7,.85,'Check identity, eligibility\nand product availability',fs=8.5);arrow(ax,(2.1,9.52),(2.8,9.52))
box(ax,2.8,7.55,2.7,.9,'Create quote version\nCover, price, ratebook,\nexpiry',fs=8.5);arrow(ax,(4.15,9.1),(4.15,8.45))
box(ax,.35,6.1,1.75,.9,'Review and accept\nvalid quote version',fs=8.5);arrow(ax,(2.8,7.8),(1.22,7))
box(ax,2.8,6.1,2.7,.9,'Freeze accepted quote\nCreate pending\napplication',fs=8.5);arrow(ax,(2.1,6.55),(2.8,6.55))
box(ax,6.25,6.1,3.2,.9,'Review application\nApprove / decline /\nrequest information',fs=8.5);arrow(ax,(5.5,6.55),(6.25,6.55))
box(ax,6.25,4.45,3.2,.9,'Verify signatures\nand required\npayment condition',fs=8.5);arrow(ax,(7.85,6.1),(7.85,5.35),'approved')
box(ax,2.8,2.9,2.7,1.05,'Atomic issue transaction\nContract, roles, benefits\nPremiums, status event',fs=8.5);arrow(ax,(6.25,4.65),(4.15,3.95));ax.text(5.2,4.18,'conditions\nmet',fontsize=8,ha='center',color=gray)
box(ax,.35,1.4,1.75,.85,'Receive policy\nand effective date',green,fs=8.5);arrow(ax,(2.8,3.1),(1.22,2.25))
box(ax,6.25,1.4,3.2,1.8,'Exception outcomes\nMissing data: collect\nExpired quote: requote\nDeclined: no issue\nPayment failure: pending',color='#fff6e9',fs=8.5)
ax.text(5,.45,'Activity flow with swimlanes. Diagram is a design; the application is not implemented.',ha='center',fontsize=9,color=gray)
save(fig,'quote_to_policy','workflow')
fig,ax=plt.subplots(figsize=(8,6));ax.set(xlim=(0,10),ylim=(0,8));ax.axis('off')
box(ax,.2,6.35,2.9,1.2,'document\nPK document_id\ntext, source hash, group',fs=8.5)
box(ax,3.6,6.35,2.9,1.2,'model_run\nPK model_id\nsettings, evaluation, hash',fs=8.5)
box(ax,7,6.35,2.8,1.2,'insurance.product_plan\nInherited product identity',green,fs=8.5)
box(ax,.2,3.9,2.9,1.25,'document_feature\nPK model, document, term\nsparse TF-IDF value',fs=8.5)
box(ax,3.6,3.9,2.9,1.25,'model_class\nPK model, class\nintercept',fs=8.5)
box(ax,7,3.9,2.8,1.25,'product_research_run\nPK product, model\nresearch_only / reviewed',fs=8.5)
box(ax,.2,1.45,2.9,1.25,'document_prediction\nPK model, document\nlabel, probability, review',fs=8.5)
box(ax,3.6,1.45,2.9,1.25,'model_coefficient\nPK model, term, class\nlearned weight',fs=8.5)
box(ax,7,1.45,2.8,1.25,'topic_dashboard\nMaterialized summary\nRefresh after scoring',green,fs=8.5)
arrow(ax,(1.65,6.35),(1.65,5.15),'1 : many');arrow(ax,(5.05,6.35),(5.05,5.15),'1 : many');arrow(ax,(5.05,3.9),(5.05,2.7),'1 : many');arrow(ax,(8.4,6.35),(8.4,5.15),'1 : many');arrow(ax,(6.5,6.65),(7,5.15));arrow(ax,(3.6,6.65),(3.1,5.15));arrow(ax,(1.65,3.9),(1.65,2.7),'SQL scores');arrow(ax,(3.6,4.1),(3.1,2.7),'class FK');arrow(ax,(1.65,1.45),(1.65,.95));arrow(ax,(1.65,.95),(8.4,.95),'aggregate');arrow(ax,(8.4,.95),(8.4,1.45))
ax.text(5,.5,'Seven new tables + two SQL inference views + one materialized view. All new tables use RLS.',ha='center',fontsize=9,color=gray)
save(fig,'physical_extension','physical')
b=json.load(open(R/'evidence/benchmark.json'))
fig,axs=plt.subplots(1,2,figsize=(7.3,3.4));pairs=[('Account active-policy lookup',b['baseline_index']['median_ms'],b['optimized_index']['median_ms']),('Product/year summary',b['baseline_aggregation']['median_ms'],b['materialized_read']['median_ms'])]
for ax,(title,x,y) in zip(axs,pairs):
 ax.bar(['Baseline','Optimized'],[x,y],color=['#9aa6b2','#24567a']);ax.set_yscale('log');ax.set_title(title,fontsize=10);ax.set_ylabel('Median execution time, ms (log scale)')
 for i,v in enumerate([x,y]):ax.text(i,v*1.25,f'{v:.3f}',ha='center',fontsize=9)
 ax.set_ylim(min(x,y)/2,max(x,y)*3)
fig.suptitle('Local PostgreSQL 17.12: 200,000 synthetic rows, 7 repeated plans',fontsize=11);fig.tight_layout();save(fig,'performance_comparison','physical')
# Chart excludes out-of-domain SVI pages from health topic counts.
scores=json.load(open(R/'ml/document_scores.json'));cdc=[s for s in scores if s['document_id'].startswith('CDC')];cats=['diabetes','lifestyle','respiratory'];counts=[sum(s['predicted_label']==c for s in cdc) for c in cats];review=[sum(s['predicted_label']==c and s['review_required'] for s in cdc) for c in cats]
fig,ax=plt.subplots(figsize=(6.3,3.5));ax.bar(cats,counts,color='#bed1df',label='All topic suggestions');ax.bar(cats,review,color='#24567a',label='Require review');ax.set(ylabel='CDC articles',title='Cloud-verified routing: most suggestions still require review');ax.legend(fontsize=8);fig.tight_layout();save(fig,'cloud_routing_review','ml')

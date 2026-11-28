"""Static and interactive aggregate charts; no participant identifiers exported."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import plotly.express as px


def save(fig, path):
    try:
        fig.tight_layout()
        fig.savefig(path, dpi=150, bbox_inches='tight')
    finally:
        plt.close(fig)


def heatmap(corr,path):
    fig,ax=plt.subplots(figsize=(10,8))
    image=ax.imshow(corr.to_numpy(),vmin=-1,vmax=1,cmap='coolwarm')
    ax.set_xticks(range(len(corr)),corr.columns,rotation=65,ha='right',fontsize=8)
    ax.set_yticks(range(len(corr)),corr.index,fontsize=8)
    fig.colorbar(image,ax=ax,label='Spearman rho')
    ax.set_title('Exploratory pairwise Spearman correlations')
    save(fig,path)


def sports_charts(tables,folder):
    t=tables['team_summary']; fig,ax=plt.subplots(figsize=(7,4))
    ax.bar(t.team,t.fatigue_coverage_pct); ax.set_ylim(0,100)
    ax.set_ylabel('Reported fatigue slots (%)'); ax.set_title('Fatigue reporting coverage by team')
    save(fig,folder/'fatigue_coverage.png')
    t=tables['fatigue_distribution'].dropna(subset=['fatigue'])
    fig,ax=plt.subplots(figsize=(7,4))
    for name,g in t.groupby('team'):
        if g.slots.sum(): ax.plot(g.fatigue,g.slots/g.slots.sum()*100,marker='o',label=name)
    ax.set(xlabel='Reported fatigue score (original scale)',ylabel='Share of reported scores (%)',title='Fatigue score distribution')
    if ax.lines: ax.legend()
    save(fig,folder/'fatigue_distribution.png')
    t=tables['monthly_trends']
    fig=px.line(t,x='month',y='mean_reported_fatigue',color='team',markers=True,
        hover_data=['fatigue_reports','fatigue_coverage_pct'],title='Monthly mean reported fatigue (not adjusted for reporting coverage)')
    fig.write_html(folder/'fatigue_trends.html',include_plotlyjs=True)
    heatmap(tables['spearman_correlations'],folder/'correlations.png')


def health_charts(tables,folder):
    t=tables['condition_by_age']; t=t[t.condition=='coronary_heart_disease_history']
    fig,ax=plt.subplots(figsize=(8,4)); ax.bar(t.age_group,t.unweighted_sample_pct)
    ax.set(xlabel='Age group (years)',ylabel='Yes among known answers (%)',title='Self-reported coronary heart disease: unweighted adult sample')
    for i,row in enumerate(t.itertuples()):
        if np.isfinite(row.unweighted_sample_pct): ax.annotate(f'n={row.known_n}',(i,row.unweighted_sample_pct),xytext=(0,4),textcoords='offset points',ha='center')
    ax.set_ylim(bottom=0); ax.margins(y=.2)
    save(fig,folder/'chd_by_age.png')
    heatmap(tables['spearman_correlations'],folder/'correlations.png')


def who_charts(tables,folder):
    t=tables['trends']; dimensions=['dimension_1_type','dimension_1','dimension_2_type','dimension_2']
    for i,(indicator,g) in enumerate(t.groupby('indicator_code'),1):
        g=g.copy(); g['dimension']=g[dimensions].astype(str).agg(' | '.join,axis=1)
        g=g.sort_values(['country_code','dimension','year'])
        fig=px.line(g,x='year',y='prevalence',color='country_code',facet_col='dimension',facet_col_wrap=3,
            hover_data=['lower_bound','upper_bound'],title=f'{indicator}: prevalence by exact source dimension',height=max(450,300*((g.dimension.nunique()+2)//3)))
        fig.update_yaxes(range=[0,100]); fig.for_each_annotation(lambda a:a.update(text=a.text.replace('dimension=','')))
        fig.write_html(folder/f'indicator_{i}_trends.html',include_plotlyjs=True)

"""Explicit estimands; no imputation or causal claims."""
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, norm
from src.eda.analysis import who_tables, numeric_frame

SEED = 360
BOOTSTRAPS = 4000


def wilson(yes, n, confidence=.95):
    """Independent-binomial reference interval, not a complex-survey interval."""
    if not 0 < confidence < 1 or not 0 <= yes <= n or n <= 0:
        raise ValueError('Invalid binomial counts or confidence')
    z = norm.ppf((1+confidence)/2)
    p = yes/n
    den = 1+z*z/n
    mid = (p+z*z/(2*n))/den
    half = z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return max(0.,mid-half), min(1.,mid+half)


def boot_difference(a,b,seed=SEED,draws=BOOTSTRAPS):
    """Resample athletes within each of the two observed teams."""
    a,b = np.asarray(a,float),np.asarray(b,float)
    if min(len(a),len(b))<2 or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError('Need at least two finite athlete summaries per team')
    rng=np.random.default_rng(seed)
    sims=rng.choice(a,(draws,len(a)),replace=True).mean(axis=1)-rng.choice(b,(draws,len(b)),replace=True).mean(axis=1)
    lo,hi=np.quantile(sims,[.025,.975])
    return float(a.mean()-b.mean()),float(lo),float(hi)


def within_slope(df,x,y='fatigue',seed=SEED,draws=BOOTSTRAPS):
    """OLS slope after athlete demeaning; bootstrap whole athlete clusters.
    Continuous-score working model, descriptive; no adjustment for calendar effects.
    """
    z=df[['athlete_id',x,y]].dropna().copy()
    z=z.groupby('athlete_id').filter(lambda a:len(a)>=2)
    if z.empty: raise ValueError(f'No repeated complete observations for {x}')
    z['xc']=z[x]-z.groupby('athlete_id')[x].transform('mean')
    z['yc']=z[y]-z.groupby('athlete_id')[y].transform('mean')
    z['xx']=z.xc**2; z['xy']=z.xc*z.yc
    g=z.groupby('athlete_id').agg(xx=('xx','sum'),xy=('xy','sum'),n=('xx','size'))
    g=g[g.xx>0]
    if len(g)<2: raise ValueError(f'Insufficient variable athlete clusters for {x}')
    xx,xy=g.xx.to_numpy(),g.xy.to_numpy()
    rng=np.random.default_rng(seed)
    i=rng.integers(0,len(g),size=(draws,len(g)))
    sims=xy[i].sum(axis=1)/xx[i].sum(axis=1)
    lo,hi=np.quantile(sims,[.025,.975])
    return {'predictor':x,'outcome':y,'slope':xy.sum()/xx.sum(),'lower_95':lo,'upper_95':hi,'athletes':len(g),'paired_rows':int(g.n.sum()),'bootstrap_draws':draws}


def previous_day(df, col):
    """Match calendar day t-1, never previous available observation."""
    prior=df[['athlete_id','date',col]].copy()
    prior['date']=prior.date+pd.Timedelta(days=1)
    prior=prior.rename(columns={col:'previous_day_'+col})
    return df.merge(prior,on=['athlete_id','date'],how='left',validate='one_to_one')


def sports(df):
    df=df.copy(); df['date']=pd.to_datetime(df.date,errors='raise')
    if df[['date','athlete_id','team']].isna().any().any() or df.duplicated(['date','athlete_id']).any(): raise ValueError('Invalid athlete-day keys')
    if (df.groupby('athlete_id').team.nunique()!=1).any(): raise ValueError('Athlete belongs to multiple teams')
    df[['fatigue','sleep_duration','daily_load']]=numeric_frame(df,['fatigue','sleep_duration','daily_load'])
    a=df.groupby(['team','athlete_id']).fatigue.agg(['size','count','mean']).reset_index()
    a['coverage']=a['count']/a['size']
    teams=sorted(a.team.unique())
    if len(teams)!=2: raise ValueError('Two observed teams required')
    comparisons=[]
    for metric in ['coverage','mean']:
        v=[a.loc[a.team.eq(t),metric].dropna().to_numpy() for t in teams]
        est,lo,hi=boot_difference(*v)
        scale=100 if metric=='coverage' else 1
        comparisons.append(dict(metric='athlete_coverage_percentage_points' if metric=='coverage' else 'athlete_mean_fatigue_score',team_1=teams[0],team_2=teams[1],n_1=len(v[0]),n_2=len(v[1]),mean_1=v[0].mean()*scale,mean_2=v[1].mean()*scale,difference=est*scale,lower_95=lo*scale,upper_95=hi*scale,bootstrap_draws=BOOTSTRAPS))
    df=previous_day(df,'daily_load')
    # Per 100 recorded load units makes the coefficient readable.
    df['previous_day_load_per_100']=df.previous_day_daily_load/100
    slopes=[]
    for x in ['sleep_duration','previous_day_load_per_100']:
        slopes.append(within_slope(df,x))
    return {'team_cluster_bootstrap':pd.DataFrame(comparisons),'within_athlete_slopes':pd.DataFrame(slopes)}


def cdc(df):
    df=df.copy()
    if df.SEQN.isna().any() or df.SEQN.duplicated().any(): raise ValueError('Invalid CDC keys')
    df['age_years']=pd.to_numeric(df.age_years,errors='raise')
    d=df.loc[df.age_years.ge(20)].copy()
    key='coronary_heart_disease_history'
    d[key]=pd.to_numeric(d[key],errors='raise')
    if not d[key].dropna().isin([0,1]).all(): raise ValueError('Invalid CHD history code')
    d['age_group']=pd.cut(d.age_years,[20,40,60,np.inf],right=False,labels=['20–39','40–59','60+'])
    rows=[]
    for age,g in d.groupby('age_group',observed=True):
        n=int(g[key].count()); yes=int(g[key].eq(1).sum())
        if n==0: raise ValueError('No known CHD responses in age group')
        lo,hi=wilson(yes,n)
        rows.append(dict(age_group=str(age),known_n=n,yes_n=yes,no_n=n-yes,unknown_n=len(g)-n,sample_pct=yes/n*100,wilson_lower_pct=lo*100,wilson_upper_pct=hi*100))
    tab=pd.DataFrame(rows)
    observed=tab[['yes_n','no_n']].to_numpy()
    if observed.shape!=(3,2) or (observed.sum(axis=0)==0).any(): raise ValueError('Need all three age groups and both outcomes')
    chi,p,dof,expected=chi2_contingency(observed,correction=False)
    adequate=bool((expected>=5).all())
    result=pd.DataFrame([dict(hypothesis='CHD history independent of age group (naive sample reference)',chi_square=chi,p_value=p if adequate else np.nan,degrees_of_freedom=dof,cramers_v=np.sqrt(chi/(observed.sum()*min(observed.shape[0]-1,observed.shape[1]-1))),n=int(observed.sum()),minimum_expected=float(expected.min()),expected_counts_adequate=adequate,design_adjusted=False)])
    exp=pd.DataFrame(expected,columns=['expected_yes','expected_no']); exp.insert(0,'age_group',tab.age_group)
    return {'chd_age_wilson_reference':tab,'chd_age_chi_square_reference':result,'chd_age_expected_counts':exp}


def who(df):
    t=who_tables(df)['trends']
    dims=['indicator_code','country_code','dimension_1_type','dimension_1','dimension_2_type','dimension_2']
    rows=[]
    for k,g in t.groupby(dims,dropna=False):
        g=g.sort_values('year'); a,b=g.iloc[0],g.iloc[-1]
        rows.append(dict(zip(dims,k))|dict(first_year=int(a.year),last_year=int(b.year),first_estimate=a.prevalence,last_estimate=b.prevalence,first_lower=a.lower_bound,first_upper=a.upper_bound,last_lower=b.lower_bound,last_upper=b.upper_bound,change_percentage_points=b.prevalence-a.prevalence,observations=len(g)))
    return {'endpoint_changes_by_exact_dimension':pd.DataFrame(rows)}

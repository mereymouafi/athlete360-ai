import os
import json
from pathlib import Path
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title='Athlete360 AI', page_icon='⚽', layout='wide')
st.markdown("""<style>
.block-container {padding-top: 2rem; max-width: 1440px;}
[data-testid="stMetric"] {background:#14243a; border:1px solid #29415b; border-radius:12px; padding:16px;}
[data-testid="stSidebar"] {border-right:1px solid #29415b;}
h1,h2,h3 {letter-spacing:-0.025em;}
</style>""", unsafe_allow_html=True)
st.sidebar.title('⚽ Athlete360 AI')
st.sidebar.caption('SPORTS INTELLIGENCE | RESEARCH')
st.sidebar.divider()
st.title('Athlete360 AI')
st.caption('Sports performance analytics / Public health / Predictive machine learning')
BASE=os.getenv('ATHLETE360_API_URL','http://127.0.0.1:8000')
@st.cache_data(ttl=30)
def get(path, params=None):
    r=requests.get(BASE+path,params=params,timeout=15)
    r.raise_for_status()
    return r.json()

page=st.sidebar.radio('Explore',['Project overview','Sports analytics','Cardiovascular health','WHO trends','Fatigue prediction','Model evaluation','Optimization & explainability'])
st.sidebar.divider()
st.sidebar.caption('Local portfolio • Independent data sources • Research only')
st.caption('Local research prototype — no clinical or injury-risk decisions.')

def chart(fig):
    fig.update_layout(template='plotly_dark', paper_bgcolor='#0c1625', plot_bgcolor='#0c1625', margin=dict(l=20,r=20,t=55,b=35), font=dict(color='#e2e8f0'))
    st.plotly_chart(fig, width='stretch')

def optimization():
    root=Path(os.getenv('ATHLETE360_OPTIMIZATION_DIR','reports/serving/optimization'))
    st.header('Model optimization & explainability')
    st.caption('Optuna · chronological cross-validation · training-only weighting · SHAP · MLflow')
    path=root/'optimization_summary.json'
    if not path.is_file():
        st.info('Copy the aggregate Phase 9 results to reports/serving/optimization. See UI_SETUP.md.')
        return
    summary=json.loads(path.read_text(encoding='utf-8'))
    df=pd.DataFrame(summary['validation']).sort_values('objective')
    winner=summary['winner']; ref=df.loc[df.model==winner].iloc[0]
    a,b,c,d=st.columns(4)
    a.metric('Selected model',winner.replace('original_random_forest','Random Forest'))
    b.metric('Validation MAE',f"{ref.MAE:.3f}")
    c.metric('Balanced MAE',f"{ref.balanced_MAE:.3f}")
    d.metric('Macro F1',f"{ref.macro_F1:.3f}")
    st.caption('Selection: 75% MAE + 25% balanced MAE; lower is better. Balanced MAE averages error equally across observed scores.')
    metric=st.selectbox('Compare models by',['objective','MAE','balanced_MAE','RMSE','macro_F1','rounded_accuracy','recall_1','recall_5'])
    ordered=df.sort_values(metric,ascending=metric in ['macro_F1','rounded_accuracy','recall_1','recall_5'])
    fig=go.Figure(go.Bar(x=ordered[metric],y=ordered.model,orientation='h',marker_color=['#2dd4bf' if m==winner else '#647ea3' for m in ordered.model],text=ordered[metric].round(4),textposition='auto'))
    fig.update_layout(title=f'Exploratory validation comparison — {metric}',xaxis_title=metric,yaxis_title=None)
    chart(fig)
    st.dataframe(df.round(4),hide_index=True,width='stretch')
    st.info('The original Random Forest retained the best combined objective in this run. XGBoost improved balanced MAE and Macro F1, but increased overall MAE. Rare-score recognition remains weak.' if winner=='original_random_forest' else 'The selected model minimizes the predefined combined validation objective; this is exploratory evidence, not independent confirmation.')
    st.subheader('Feature contributions')
    fp=root/'feature_importance.csv'
    if fp.is_file():
        importance=pd.read_csv(fp).nlargest(15,'MAE_increase').sort_values('MAE_increase')
        if not importance.empty:
            chart(px.bar(importance,x='MAE_increase',y='feature',orientation='h',title='Permutation importance — MAE increase',color_discrete_sequence=['#2dd4bf']))
    if (root/'shap_importance.png').is_file():
        st.image(str(root/'shap_importance.png'),caption='Approximate mean absolute SHAP values (8 validation examples, 16 background rows).',width='stretch')
    st.caption('Importance describes predictive model behavior, not causal effects. The small SHAP sample is exploratory.')
    for note in summary.get('limitations',[]): st.caption(note)
    st.caption('Phase 9 did not reopen the test dataset. Previous test and validation results were inspected; no independent improvement claim.')
try:
    if page=='Project overview':
        st.header('Performance intelligence, from data to prediction')
        st.write('A reproducible portfolio project exploring athlete wellness, population health and next-day fatigue forecasting. The three datasets remain separate; only SoccerMon is used for fatigue prediction.')
        a,b,c,d=st.columns(4)
        a.metric('Warehouse records','48,331')
        b.metric('Athletes','50')
        c.metric('Model features','113')
        d.metric('Test MAE','0.373')
        st.caption('Fixed documented results from the original experiment; not live warehouse counts.')
        st.subheader('Data sources')
        for col,(name,desc,url) in zip(st.columns(3),[
            ('SoccerMon','Longitudinal football athlete wellness and training load.','https://zenodo.org/records/10033832'),
            ('CDC NHANES','Cross-sectional US health survey, 2017–2018.','https://wwwn.cdc.gov/nchs/nhanes/search/DataPage.aspx?Cycle=2017-2018'),
            ('WHO GHO','Country-level obesity and inactivity indicators.','https://www.who.int/data/gho/info/gho-odata-api')]):
            with col:
                st.subheader(name); st.write(desc); st.markdown(f'[Source documentation]({url})')
        st.subheader('Architecture')
        st.code('Public sources → Python ETL → PostgreSQL → EDA / statistics\nSoccerMon → temporal features → ML / Optuna / SHAP\nPostgreSQL + model → FastAPI → Streamlit',language=None)
        st.subheader('Key finding')
        st.write('Random Forest was retained after comparing advanced candidates on a predefined combined validation objective. It achieved 0.373 MAE and 69.13% rounded accuracy on the original retrospective test. Rare fatigue scores were not reliably recognized.')
        st.warning('Research prototype. Missing outcomes and shared athletes across splits limit generalization; no clinical or injury-risk decisions.')
    elif page=='Sports analytics':
        st.header('Sports performance analytics')
        df=pd.DataFrame(get('/sports/monthly'))
        teams=st.multiselect('Team',sorted(df.team.unique()),default=sorted(df.team.unique()))
        months=sorted(df.month.unique())
        start,end=st.select_slider('Period',options=months,value=(months[0],months[-1]))
        df=df[df.team.isin(teams)&df.month.between(start,end)].copy()
        df['coverage']=100*df.reported/df.slots
        a,b,c=st.columns(3)
        a.metric('Athlete-day slots',f'{df.slots.sum():,}')
        b.metric('Reported fatigue',f'{df.reported.sum():,}')
        c.metric('Reporting coverage',f'{100*df.reported.sum()/df.slots.sum():.1f}%' if df.slots.sum() else 'N/A')
        chart(px.line(df,x='month',y='mean_fatigue',color='team',color_discrete_sequence=['#2dd4bf','#60a5fa'],markers=True,title='Mean reported fatigue'))
        chart(px.line(df,x='month',y='coverage',color='team',color_discrete_sequence=['#2dd4bf','#60a5fa'],title='Reporting coverage (%)'))
        chart(px.line(df,x='month',y='mean_recorded_load',color='team',color_discrete_sequence=['#2dd4bf','#60a5fa'],title='Mean recorded training load'))
        st.caption('Slots are not confirmed active roster days; zero load is not necessarily rest.')
    elif page=='Cardiovascular health':
        st.header('Cardiovascular health')
        df=pd.DataFrame(get('/health/chd-by-age'))
        df['sample_percent']=100*df.yes/df.known.where(df.known>0)
        chart(px.bar(df,x='age_group',y='sample_percent',hover_data=['known','yes'],title='Self-reported CHD by age group — unweighted sample %'))
        st.dataframe(df,hide_index=True)
        st.caption('Adults 20+ with known response. Descriptive only; no survey weights, national prevalence or future risk estimates.')
    elif page=='WHO trends':
        st.header('Global health trends')
        label=st.selectbox('Indicator',['Adult obesity','Physical inactivity'])
        code={'Adult obesity':'NCD_BMI_30A','Physical inactivity':'NCD_PAA'}[label]
        df=pd.DataFrame(get('/who/series',{'indicator':code}))
        dims=['dimension_1_type','dimension_1','dimension_2_type','dimension_2']
        df['series']=df[dims].fillna('missing').astype(str).agg(' | '.join,axis=1)
        series=st.selectbox('Exact source dimensions',sorted(df.series.unique()))
        df=df[df.series==series]
        countries=sorted(df.country_code.unique())
        chosen=st.multiselect('Countries',countries,default=countries)
        df=df[df.country_code.isin(chosen)]
        fig=go.Figure()
        for country,g in df.groupby('country_code'):
            g=g.sort_values('year')
            fig.add_trace(go.Scatter(x=g.year,y=g.prevalence,name=country,mode='lines+markers',error_y=dict(type='data',symmetric=False,array=g.upper_bound-g.prevalence,arrayminus=g.prevalence-g.lower_bound)))
        fig.update_layout(title=label,yaxis_title='Estimated prevalence (%)',xaxis_title='Year')
        chart(fig)
        st.caption('Original WHO dimensions and bounds, not pooled estimates. Bounds are not uncertainty in change.')
    elif page=='Fatigue prediction':
        st.header('Next-day fatigue prediction')
        model=get('/model'); st.write('Active model:',model['name']); st.write('Features:',model['feature_count'])
        st.warning('Historical validation replay only. No individual identifiers or observed targets are displayed. Not a live prediction or clinical alert.')
        count=get('/replay/count')['rows']
        if count:
            row=st.number_input('Replay row (zero-based)',min_value=0,max_value=count-1,value=0,step=1)
            if st.button('Predict next-day fatigue'):
                p=get(f'/replay/{row}')
                st.metric('Estimated fatigue score (1–5)',f"{p['predicted_score']:.2f}")
                st.write('Rounded score:',p['rounded_score']); st.caption(p['warning'])
    elif page=='Optimization & explainability':
        optimization()
    else:
        st.header('Model evaluation')
        path=Path(os.getenv('ATHLETE360_METRICS_PATH','reports/serving/ml_summary.json'))
        if path.is_file():
            summary=json.loads(path.read_text(encoding='utf-8'))
            st.write('Evaluation model:',summary.get('winner'))
            st.write('Selection metric:',summary.get('selection_metric'))
            st.subheader('Validation results')
            st.dataframe(pd.DataFrame(summary.get('validation',[])),hide_index=True)
            if summary.get('test'):
                st.subheader('Original retrospective test results')
                st.dataframe(pd.DataFrame(summary['test']),hide_index=True)
            for note in summary.get('limitations',[]): st.caption(note)
        else: st.info('Copy your matching ML summary into reports/serving/ml_summary.json.')
        st.caption('The optimized model has not been evaluated on independent unseen data. Rare scores were difficult for the baseline.')
except (requests.RequestException,ValueError,KeyError,IndexError,TypeError,OSError,AttributeError) as exc:
    st.error('This page is unavailable. Confirm the API is running, warehouse loaded, and private model/report paths configured.')

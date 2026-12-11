from data_source import load_season, refresh, url, CUTOFF
import pandas as pd
import plotly.express as px
import streamlit as st
from analysis import metrics
from model import fit, FEATURES

st.set_page_config(page_title="Fantasy Football Analytics",layout="wide")
st.markdown("""<style>
.block-container{padding-top:3.2rem;padding-bottom:2rem;max-width:1550px}
[data-testid="stSidebarUserContent"]{padding-top:2rem}
h1,h2,h3{letter-spacing:-.035em}
[data-testid="stMetricValue"]{font-weight:750}
[data-testid="stMetricDelta"]{font-size:15px}
[data-testid="stHeader"]{background:transparent}
</style>""",unsafe_allow_html=True)
TEAL, GOLD='#40e3c4','#ffbb60'
@st.cache_resource(max_entries=3, show_spinner=False)
def trained_model(prior, now):
    return fit(prior, now)

try:
    with st.spinner('Loading weekly player stats from nflverse...'):
        prior, previous_info = load_season(2025)
        now, current_info = load_season(2026)
except RuntimeError as error:
    st.error(str(error))
    st.button('Retry downloads', on_click=refresh)
    st.stop()
sources = [(2025,prior,previous_info),(2026,now,current_info)]
for season, _, info in sources:
    if info['source']=='Local CSV':
        st.warning(f"Using {season}.csv because the nflverse download failed validation or could not be reached ({info['reason']}).")
model, stats = trained_model(prior,now)
usage={'RB':'carries','WR':'targets','TE':'targets','QB':'attempts'}
with st.sidebar:
    st.markdown('### :primary[Fantasy Football]')
    st.caption('NFL regular season / Full PPR')
    year=st.radio('Season through Week 13',[2026,2025],horizontal=True)
    pos=st.selectbox('Position',list(usage))
    window=st.slider('Recent games',2,5,3)
    minimum=st.slider('Minimum games',max(3,window+1),12,6)
    d=now if year==2026 else prior[prior.week<=13]
    z=metrics(d,window,minimum).query('position==@pos').sort_values('player')
    team=st.selectbox('Latest team',['All teams']+sorted(z.team.unique()))
    if team!='All teams':
        z=z[z.team==team]
    if z.empty:
        st.warning('Lower the game minimum.')
        st.stop()
    ids=list(z.index)
    def select(label,default,options):
        idx=next((j for j,i in enumerate(options) if z.loc[i,'player']==default),0)
        return st.selectbox(label,options,index=idx,format_func=lambda i:f"{z.loc[i,'player']} ({z.loc[i,'team']})")
    first=select('Player A','Blake Corum',ids)
    pair=[first]
    if len(ids)>1:
        pair.append(select('Player B','Kyren Williams',[i for i in ids if i!=first]))
    st.caption('Latest team filters players. All their games count, including earlier teams.')
    st.markdown('#### Data sources')
    for season, _, info in sources:
        st.caption(f"{season} / {info['source']}  "+chr(10)+(info['fetched'] or 'Bundled snapshot'))
    st.button('Refresh data', on_click=refresh, help='Request both files again and reset the shared download cache.')
u=usage[pos]
unit='pass attempts' if pos=='QB' else u
st.markdown(f'**:primary[{year} NFL]   /   WEEKS 1 TO 13   /   {pos}   /   {len(z)} PLAYERS**')
st.title('Fantasy Football Analytics')
compare,board,history,lab=st.tabs(['Head to head','Trend board','Year over year','Breakout model'])
def plot(fig,height=320):
    fig.update_layout(height=height,margin=dict(t=24,b=48,l=65,r=24),font=dict(size=15,color='#e7f0ff'),
        paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',legend=dict(orientation='h',title='',y=1.04,x=0))
    fig.update_yaxes(gridcolor='#233851',zerolinecolor='#627791')
    fig.update_xaxes(gridcolor='#233851',zerolinecolor='#627791')
    st.plotly_chart(fig,theme=None,width='stretch',config={'displayModeBar':False})
with compare:
    for col,i,color in zip(st.columns(len(pair)),pair,['primary','orange']):
        r=z.loc[i]
        with col:
            st.markdown(f'### :{color}[{r.player}]')
            st.caption(f'{r.team}  /  {r.games} games  /  Last record in Week {r.week}')
            a,b,c=st.columns(3)
            a.metric('Season PPR',f'{r.ppr:.1f}')
            b.metric(f'Last {window} PPR',f'{r.recent_ppr:.1f}',f'{r.change_ppr:+.1f} pts')
            c.metric('Recent '+unit,f'{r["recent_"+u]:.1f}',f'{r["change_"+u]:+.1f} vs season')
    st.caption('All averages are per recorded game. Changes compare the recent games with the full season to date.')
    measure=st.radio('Weekly measure',['PPR points',unit.capitalize(),'Targets' if u!='targets' else 'Carries'],horizontal=True,label_visibility='collapsed')
    field={'PPR points':'ppr',unit.capitalize():u,'Targets':'targets','Carries':'carries'}[measure]
    records=d[d.player_id.isin(pair)]
    fig=px.line(records,x='week',y=field,color='player',markers=True,hover_data=['opponent_team'],
        category_orders={'player':z.loc[pair,'player'].tolist()},color_discrete_sequence=[TEAL,GOLD],labels={'week':'NFL week',field:measure})
    fig.update_traces(line_width=3,marker_size=9)
    fig.update_xaxes(dtick=1,range=[0.7,13.3])
    fig.update_yaxes(rangemode='tozero')
    plot(fig)
    st.caption('Dots mark recorded games. Lines connect observations across skipped weeks.')
    st.markdown('#### Consistency and touchdown dependence')
    st.dataframe(z.loc[pair,['player','sd','td_share','carries','targets','attempts']].rename(columns={'player':'Player','sd':'PPR std. dev.','td_share':'TD share (%)','carries':'Carries/game','targets':'Targets/game','attempts':'Pass attempts/game'}).round(2),hide_index=True,width='stretch')
    st.caption('Lower standard deviation means less week-to-week variation. TD share divides passing (4), rushing and receiving (6) touchdown points by total season PPR. Negative plays can push it above 100%. Blank for nonpositive totals.')
    with st.expander('Weekly game log'):
        st.dataframe(records[['player','week','team','opponent_team','ppr','carries','targets','attempts','rushing_tds','receiving_tds','passing_tds']],hide_index=True)
with board:
    st.subheader('Who gained or lost opportunities?')
    st.caption(f'Each dot compares the last {window} recorded games with season averages. Upper right means more {unit} and more points. Lower left means both fell.')
    z=z.copy()
    z['Trend']='Mixed or flat'
    for sign,label in [(1,'Both up'),(-1,'Both down')]:
        z.loc[(sign*z.change_ppr>1e-8)&(sign*z['change_'+u]>1e-8),'Trend']=label
    fig=px.scatter(z,x='change_'+u,y='change_ppr',color='Trend',hover_name='player',hover_data=['team','week','games'],color_discrete_map={'Both up':TEAL,'Both down':GOLD,'Mixed or flat':'#98aeca'},labels={'change_'+u:'Change in '+unit+' per game','change_ppr':'Change in PPR per game'})
    fig.update_traces(marker_size=12)
    plot(fig,340)
    view=st.radio('Show',['Everyone','Both up','Both down'],horizontal=True)
    rank=z if view=='Everyone' else z[z.Trend==view]
    table=rank.sort_values('change_ppr',ascending=view=='Both down')[['player','team','games','week','ppr','recent_ppr','change_ppr','change_'+u,'Trend']].round(2)
    table.columns=['Player','Team','Games','Last week','Season PPR','Recent PPR','PPR change',unit.capitalize()+' change','Trend']
    st.dataframe(table,hide_index=True,width='stretch')
    st.download_button('Download rankings',table.to_csv(index=False),f'{year}_{pos}_trends.csv')
with history:
    st.subheader('Same players through Week 13')
    st.caption('The selected season determines eligibility. This comparison includes every recorded game through Week 13 in each year.')
    both=pd.concat([prior[prior.week<=13],now])
    years=both[both.player_id.isin(pair)].groupby(['player_id','season']).agg(Player=('player','last'),Games=('week','size'),PPR=('ppr','mean'),Workload=(u,'mean')).reset_index()
    years['season']=years.season.astype(str)
    if len(years)<2*len(pair):
        st.info('One or more players have no matching records in the other season.')
    f=px.bar(years,x='season',y='Workload',color='Player',barmode='group',text_auto='.1f',category_orders={'season':['2025','2026'],'Player':z.loc[pair,'player'].tolist()},color_discrete_sequence=[TEAL,GOLD],labels={'Workload':unit.capitalize()+' per game','season':'Season'})
    plot(f)
    st.dataframe(years[['Player','season','Games','PPR','Workload']].rename(columns={'season':'Season','PPR':'PPR/game','Workload':unit.capitalize()+'/game'}).round(2),hide_index=True,width='stretch')
with lab:
    st.subheader('Can recent workload predict a breakout?')
    st.write('For this experiment, a running back breaks out if his next three recorded games average at least 3 PPR points above his season average at the time.')
    st.caption('Fixed experiment across all teams. Six games minimum and a three-game window, independent of sidebar settings.')
    a,b,c=st.columns(3)
    a.metric('2025 training windows',stats['train'])
    b.metric('2026 test windows',stats['test'])
    c.metric('Observed breakouts',stats['hits'])
    st.write(f"Ranking AUC was **{stats['auc']:.3f}**. A random ranking scores 0.500. Probability error (Brier score, lower is better) was **{stats['brier']:.4f}** versus **{stats['baseline']:.4f}** for the fixed 2025 rate of {stats['rate']:.1%}.")
    st.warning('The historical rate gave slightly better probability estimates. Treat these scores as exploratory.')
    if year==2026 and pos=='RB':
        sample=metrics(now,3,6)
        for i in pair:
            if i in sample.index:
                p=model.predict_proba(sample.loc[[i],FEATURES])[0,1]
                st.write(f"**{sample.loc[i,'player']}** scored {p:.1%} after Week {sample.loc[i,'week']}.")
            else:
                st.write(z.loc[i,'player']+' needs six games for a score.')
    else:
        st.info('Choose 2026 and RB for selected player scores.')
    st.caption('Logistic regression uses season PPR, carries, targets, their recent changes and PPR standard deviation. Training uses 2025 regular season data. Testing ends at Week 13 of 2026. Windows overlap and require three later appearances for evaluation. Injuries and matchups are outside the model.')
with st.expander('Source and preparation'):
    st.write('[nflverse Player Summary Stats](https://github.com/nflverse/nflverse-data/releases/tag/stats_player)')
    for season, rows, info in sources:
        description = (f"{info['raw']:,} rows and {info['fields']} fields before filtering" if info['raw'] else "Local filtered snapshot")
        st.markdown(f"**[{season} weekly CSV]({url(season)})**  {description}. Through Week {CUTOFF[season]}, the four positions have {len(rows):,} records for {rows.player_id.nunique():,} players.")
    st.caption('The comparison uses Week 13 for both years. Model training includes all 18 regular season weeks of 2025. Downloads are cached for 24 hours. Local fallback retries on the first interaction after five minutes.')
    st.write('Python and pandas validate numeric fields, identifiers and unique player weeks, then sort by player and week. PPR gives one point per reception. A missing row does not establish whether a player appeared, so only recorded rows count.')

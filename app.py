from data_source import load_season, refresh, url, SCHEDULE
import pandas as pd
import plotly.express as px
import streamlit as st
from analysis import metrics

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
usage={'RB':'carries','WR':'targets','TE':'targets','QB':'attempts'}
with st.sidebar:
    st.markdown('### :primary[Fantasy Football]')
    st.caption('NFL regular season / Full PPR')
    latest = int(min(now.week.max(), prior.week.max()))
    choice = st.selectbox('Through week', ['Latest complete week'] + list(range(latest, 5, -1)),
                          format_func=lambda value: f'Latest complete week ({latest})' if isinstance(value,str) else f'Week {value}')
    end = latest if isinstance(choice,str) else choice
    year=st.radio('Season',[2026,2025],horizontal=True)
    now = now[now.week<=end]
    prior = prior[prior.week<=end]
    pos=st.selectbox('Position',list(usage))
    window=st.slider('Recent games',2,5,3)
    minimum=st.slider('Minimum games',max(3,window+1),12,6)
    d=now if year==2026 else prior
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
st.markdown(f'**:primary[{year} NFL]   /   WEEKS 1 TO {end}   /   {pos}   /   {len(z)} PLAYERS**')
st.title('Fantasy Football Analytics')
compare,board,history,prep=st.tabs(['Head to head','Trend board','Year over year','Data preparation'])
def plot(fig,height=320):
    fig.update_layout(height=height,margin=dict(t=24,b=48,l=65,r=24),font=dict(size=15,color='#e7f0ff'),
        paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',legend=dict(orientation='h',title='',y=1.04,x=0))
    fig.update_yaxes(gridcolor='#233851',zerolinecolor='#627791')
    fig.update_xaxes(gridcolor='#233851',zerolinecolor='#627791')
    st.plotly_chart(fig,theme=None,width='stretch',config={'displayModeBar':False})
def number(value):
    return f'{value:.1f}' if pd.notna(value) else 'N/A'
def delta(value, label):
    return f'{value:+.1f} {label}' if pd.notna(value) else None
with compare:
    for col,i,color in zip(st.columns(len(pair)),pair,['primary','orange']):
        r=z.loc[i]
        with col:
            st.markdown(f'### :{color}[{r.player}]')
            st.caption(f'{r.team}  /  {r.games} games  /  Last record in Week {r.week}')
            a,b,c=st.columns(3)
            a.metric('Season PPR',number(r.ppr))
            b.metric(f'Last {window} PPR',number(r.recent_ppr),delta(r.change_ppr,'pts'))
            c.metric('Recent '+unit,number(r['recent_'+u]),delta(r['change_'+u],'vs season'))
    st.caption('All averages are per recorded game. Changes compare the recent games with the full season to date.')
    measure=st.radio('Weekly measure',['PPR points',unit.capitalize(),'Targets' if u!='targets' else 'Carries'],horizontal=True,label_visibility='collapsed')
    field={'PPR points':'ppr',unit.capitalize():u,'Targets':'targets','Carries':'carries'}[measure]
    records=d[d.player_id.isin(pair)]
    fig=px.line(records,x='week',y=field,color='player',markers=True,hover_data=['opponent_team'],
        category_orders={'player':z.loc[pair,'player'].tolist()},color_discrete_sequence=[TEAL,GOLD],labels={'week':'NFL week',field:measure})
    fig.update_traces(line_width=3,marker_size=9)
    fig.update_xaxes(dtick=1,range=[0.7,end+0.3])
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
    z.loc[z[['change_ppr','change_'+u]].isna().any(axis=1),'Trend']='Incomplete'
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
    st.subheader(f'Same players through Week {end}')
    st.caption(f'The selected season determines eligibility. Both years include recorded games through Week {end}.')
    both=pd.concat([prior,now])
    years=both[both.player_id.isin(pair)].groupby(['player_id','season']).agg(Player=('player','last'),Games=('week','size'),PPR=('ppr',lambda x:x.mean(skipna=False)),Workload=(u,lambda x:x.mean(skipna=False))).reset_index()
    years['season']=years.season.astype(str)
    if len(years)<2*len(pair):
        st.info('One or more players have no matching records in the other season.')
    f=px.bar(years,x='season',y='Workload',color='Player',barmode='group',text_auto='.1f',category_orders={'season':['2025','2026'],'Player':z.loc[pair,'player'].tolist()},color_discrete_sequence=[TEAL,GOLD],labels={'Workload':unit.capitalize()+' per game','season':'Season'})
    plot(f)
    st.dataframe(years[['Player','season','Games','PPR','Workload']].rename(columns={'season':'Season','PPR':'PPR/game','Workload':unit.capitalize()+'/game'}).round(2),hide_index=True,width='stretch')
with prep:
    full, info = next((r,i) for y,r,i in sources if y==year)
    audit = info['audit']
    st.subheader(f'{year} data preparation')
    st.caption(f"Input from {info['source']}  /  [nflverse weekly player stats]({url(year)})  /  One record per player per week")
    a,b,c,e=st.columns(4)
    a.metric('Input rows',f"{audit['input']:,}")
    b.metric('Input columns',audit['variables'])
    c.metric('Rows with any blank',f"{audit['any_na']:,}")
    e.metric('Fields used',len(full.columns))
    st.markdown('#### Which records count?')
    st.write(f"Through Week {end}, **{len(d):,} player weeks** cover **{d.player_id.nunique():,} players** at QB, RB, WR and TE in the regular season. "
             f"**{len(metrics(d,window,minimum)):,} players** meet the {minimum}-game minimum before position and team filters.")
    st.markdown('#### Quality checks')
    st.caption('Checks cover all regular season weeks in the input at these four positions. Blanks in unused columns do not disqualify a player.')
    a,b,c,e=st.columns(4)
    a.metric('Repeated copies',audit['Repeated copy']+audit.get('Merged duplicate',0))
    b.metric('Conflicting rows',audit.get('Conflicting player week',0))
    c.metric('Labels filled',audit['opponents']+audit['names'])
    e.metric('Unknown stat values',sum(audit['unknown'].values()))
    st.write('I trim text, standardize team and position codes, convert statistics to numbers and check each player ID and week. I keep valid extremes, including negative PPR scores. Unknown statistics stay blank and only the affected measures are unavailable.')
    with st.expander('Review fields and record counts'):
        st.write('Fields after renaming: '+', '.join(full.columns))
        st.write(f"Rows in scope before cleaning: {audit['scope']:,}. Rows through the last complete week: {len(full):,}.")
        st.dataframe(pd.DataFrame([{'Check':k,'Rows':audit.get(k,0)} for k in
            ['Invalid week or missing player ID','Unverified matchup','Missing team or opponent','Repeated copy','Merged duplicate','Conflicting player week','Beyond last complete week']]),hide_index=True)
        st.dataframe(pd.DataFrame(list(audit['unknown'].items()),columns=['Statistic','Unknown values']),hide_index=True)
        st.write('I combine duplicate records only when the known values agree. I use a consistent name for the same ID or show the ID. A missing opponent can be filled from the schedule.')
        if full.attrs['review']:
            st.download_button('Download rows for review',full.attrs['review'],f'{year}_review.csv')
        st.download_button('Download selected weeks',d.to_csv(index=False),f'{year}_through_{end}.csv')
    st.caption(f'Live downloads use the [nflverse schedule]({SCHEDULE}) to check scores and team coverage. Both seasons use the same end week. Downloads are cached for one hour. Local backups contain only the selected fields and positions.')

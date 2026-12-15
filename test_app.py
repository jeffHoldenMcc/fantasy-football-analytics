from streamlit.testing.v1 import AppTest
from pathlib import Path
from analysis import metrics
import pandas as pd

def test_demo():
    path=Path(__file__).parent
    d=pd.read_csv(path/'2026.csv')
    d=d[d.week<=13]
    assert len(d)==4327
    z=metrics(d,3,6)
    assert len(z)==373
    rb=z[z.position=='RB']
    assert rb.loc[rb.change_ppr.idxmax(),'player']=='Blake Corum'
    assert rb.loc[rb.change_ppr.idxmin(),'player']=='Kyren Williams'
    assert abs(rb.loc[rb.player=='Blake Corum','recent_ppr'].item()-20.8)<1e-8
    app=AppTest.from_file(str(path/'app.py'),default_timeout=90).run()
    assert not app.exception
    assert [t.label for t in app.tabs] == ['Head to head','Trend board','Year over year','Data preparation']
    assert app.selectbox[0].value=='Latest complete week'
    app.selectbox[0].set_value(13).run()
    assert not app.exception and app.selectbox[0].value==13
    for pos in ['QB','WR','TE','RB']:
        app.selectbox[1].set_value(pos).run()
        assert not app.exception
    app.slider[0].set_value(5).run()
    assert not app.exception
    app.sidebar.radio[0].set_value(2025).run()
    assert not app.exception
    app.selectbox[2].set_value('LA').run()
    assert not app.exception
    print('Checks passed')
if __name__=='__main__':
    test_demo()

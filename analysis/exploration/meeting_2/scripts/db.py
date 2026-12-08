import json
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
def eng(db=None):
    c=json.load(open(Path(__file__).resolve().parents[4] / 'sql_cred.json'))
    return create_engine(URL.create('mysql+pymysql',username=c['user'],password=c['passwd'],host=c['server'],database=db),hide_parameters=True)

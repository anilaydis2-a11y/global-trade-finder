import unittest
from unittest.mock import patch
import pandas as pd
from trade import *
class TradeTests(unittest.TestCase):
    def test_hs(self):
        self.assertEqual(hs6('0101.21.00.00.00'),'010121')
        with self.assertRaises(ValueError): hs6('123')
    def test_filter_and_pairs(self):
        r=dict(date='2025-01-01',hs='010121',origin='TR',destination='RO',exporter='A',importer='B',source='TEST',record_id='1',value_usd=100,net_kg=10)
        d=normalize(pd.DataFrame([r,r,dict(r,record_id='2',net_kg=None,value_usd=900)]))
        self.assertEqual(len(d),2); self.assertEqual(len(filter_shipments(d,'010121','TR','RO',[2025])),2)
        self.assertEqual(pairs(d).iloc[0].usd_per_kg,10)
        self.assertTrue(excel({'Test':d}).startswith(b'PK'))
    @patch('trade.requests.get')
    def test_market(self,get):
        get.return_value.json.return_value={'data':[{'period':2025,'primaryValue':200,'netWgt':20}]}
        self.assertEqual(market('010121',792,642,[2025]).iloc[0].usd_per_kg,10)
        self.assertEqual(get.call_args.kwargs['params']['reporterCode'],792)
    def test_empty(self): self.assertTrue(normalize(pd.DataFrame(columns=COLS)).empty)
if __name__=='__main__': unittest.main()

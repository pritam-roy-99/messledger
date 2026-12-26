import tempfile, threading, unittest, urllib.request, json
from messledger.web import make_server
from messledger.service import Ledger
class WebTests(unittest.TestCase):
    def test_loopback_state_and_csrf(self):
        with tempfile.TemporaryDirectory() as path:
            s=make_server(Ledger(path),0); t=threading.Thread(target=s.serve_forever,daemon=True); t.start()
            try:
                url=f"http://127.0.0.1:{s.server_port}"
                self.assertIn(b"MessLedger",urllib.request.urlopen(url).read())
                self.assertEqual(json.load(urllib.request.urlopen(url+"/api/state"))["bills"],[])
                with self.assertRaises(urllib.error.HTTPError) as e:
                    urllib.request.urlopen(urllib.request.Request(url+"/api/zero",data=b'{}'))
                self.assertEqual(e.exception.code,403)
            finally: s.shutdown(); s.server_close(); t.join()

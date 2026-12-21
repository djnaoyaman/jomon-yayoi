"""Regression tests for re-generating an existing page's security hashes."""
import base64, hashlib, html, unittest
from site_security import refresh_inline_hashes

class ScriptHashTests(unittest.TestCase):
    def test_change_only_hash(self):
        old = "default-src 'self'; script-src 'self' 'sha256-OLD=' https://www.googletagmanager.com; style-src 'self' 'unsafe-inline'"
        text = '<meta http-equiv="Content-Security-Policy" content="'+html.escape(old,quote=True)+'"><script type="application/ld+json">{"name":"縄文"}</script><script src="local.js"></script>'
        result=refresh_inline_hashes(text)
        expected=base64.b64encode(hashlib.sha256('{"name":"縄文"}'.encode()).digest()).decode()
        self.assertEqual(result,text.replace('sha256-OLD=','sha256-'+expected))
        self.assertEqual(refresh_inline_hashes(result),result)
    def test_new_page_without_policy(self):
        text='<html><head></head><body>new</body></html>'
        self.assertEqual(refresh_inline_hashes(text),text)
    def test_refuse_unsafe_existing_script_policy(self):
        text='<meta http-equiv="Content-Security-Policy" content="script-src &#x27;self&#x27; &#x27;unsafe-inline&#x27;">'
        with self.assertRaises(ValueError):refresh_inline_hashes(text)

if __name__ == '__main__': unittest.main()

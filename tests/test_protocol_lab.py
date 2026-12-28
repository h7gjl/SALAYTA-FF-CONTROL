import base64, json, unittest
from protocol_lab import decode_hex, ProtobufDecodeError
from crypto_lab import inspect_jwt

class ProtocolLabTests(unittest.TestCase):
    def test_varint(self):
        self.assertEqual(decode_hex("089601")[0]["value"],150)
    def test_length_delimited(self):
        self.assertEqual(decode_hex("120568656c6c6f")[0]["utf8_preview"],"hello")
    def test_bad_hex(self):
        with self.assertRaises(ProtobufDecodeError): decode_hex("zz")
    def test_jwt_is_not_verified(self):
        enc=lambda x:base64.urlsafe_b64encode(json.dumps(x).encode()).decode().rstrip("=")
        token=enc({"alg":"none"})+"."+enc({"sub":"demo"})+"."
        result=inspect_jwt(token)
        self.assertEqual(result["payload"]["sub"],"demo")
        self.assertFalse(result["verified"])

if __name__=="__main__": unittest.main()

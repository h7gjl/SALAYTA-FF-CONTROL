import unittest
from protocol_lab import decode_protobuf_wire, decode_jwt

class ProtocolLabTests(unittest.TestCase):
    def test_varint_field(self):
        self.assertEqual(decode_protobuf_wire("089601")[0]["value"],150)
    def test_length_delimited(self):
        item=decode_protobuf_wire("120568656c6c6f")[0]
        self.assertEqual(item["utf8"],"hello")
    def test_bad_hex(self):
        with self.assertRaises(ValueError): decode_protobuf_wire("zz")
    def test_jwt_shape(self):
        import base64, json
        enc=lambda x:base64.urlsafe_b64encode(json.dumps(x).encode()).decode().rstrip("=")
        token=enc({"alg":"none"})+"."+enc({"sub":"demo"})+"."
        self.assertEqual(decode_jwt(token)["payload"]["sub"],"demo")

if __name__=="__main__": unittest.main()

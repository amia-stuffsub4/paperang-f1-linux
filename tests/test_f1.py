import struct
import unittest
from unittest.mock import patch

from PIL import Image
import discovery
import printer
from raster import raster, frame


class DriverTests(unittest.TestCase):
    def test_models(self):
        for name in ["Paperang_F1", "Paperang F1 Series (demo)"]:
            self.assertTrue(discovery.is_f1(name))
        for name in ["Paperang F1S", "Paperang F10", "Paperang F2"]:
            self.assertFalse(discovery.is_f1(name))

    def test_manual_address(self):
        self.assertEqual(discovery.find_devices("192.0.2.1")[0][0], "192.0.2.1")
        with self.assertRaises(ValueError):
            discovery.find_devices("invalid")

    def test_wire_format(self):
        self.assertEqual(frame(25).hex(), "a5010500051901000039cb63a65a")
        for color in [0, 255]:
            data = raster(Image.new("L", (2592, 80), color))
            self.assertTrue(data.startswith(frame(25)))
            self.assertTrue(data.endswith(frame(26)))
            offset = 0
            while offset < len(data):
                size = struct.unpack_from("<H", data, offset + 2)[0] + 9
                self.assertEqual(data[offset:offset+size],
                                 frame(data[offset+5], data[offset+9:offset+size-5]))
                offset += size
            self.assertEqual(offset, len(data))

    @patch("printer.post")
    def test_wrong_model(self, post):
        post.return_value = b"Other printer"
        with self.assertRaises(ValueError):
            printer.send("example", b"demo")
        self.assertEqual(post.call_count, 1)

    @patch("printer.time.sleep")
    @patch("printer.post")
    def test_job(self, post, sleep):
        ready = b"PP F1 Series" + printer.attr(35, "printer-state", 3)
        jid = printer.attr(33, "job-id", 7)
        held = jid + printer.attr(35, "job-state", 4)
        post.side_effect = [ready, held, held, jid + printer.attr(35, "job-state", 9)]
        self.assertIn("完成", printer.send("example", b"demo"))
        self.assertEqual([c.args[1] for c in post.call_args_list], [11, 5, 6, 9])

    @patch("printer.post")
    def test_no_retry(self, post):
        post.side_effect = [b"PP F1 Series" + printer.attr(35, "printer-state", 3),
                            printer.attr(33, "job-id", 1) + printer.attr(35, "job-state", 4),
                            TimeoutError()]
        with self.assertRaises(TimeoutError):
            printer.send("example", b"demo")
        self.assertEqual(post.call_count, 3)

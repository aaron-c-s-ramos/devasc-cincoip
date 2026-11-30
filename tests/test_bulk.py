"""Tests of cincoip/bulk.py. The tests write files to a temporary folder."""

import os
import shutil
import tempfile
import unittest

from cincoip import bulk


class ParseLinesTests(unittest.TestCase):

    def test_one_address_on_each_line(self):
        self.assertEqual(
            bulk.parse_lines(["8.8.8.8\n", "1.1.1.1\n"]), ["8.8.8.8", "1.1.1.1"]
        )

    def test_commas_spaces_and_semicolons_separate_addresses(self):
        self.assertEqual(
            bulk.parse_lines(["8.8.8.8, 1.1.1.1;9.9.9.9   2001:db8::1"]),
            ["8.8.8.8", "1.1.1.1", "9.9.9.9", "2001:db8::1"],
        )

    def test_comments_and_empty_lines_are_ignored(self):
        lines = ["# Branch office routers\n", "\n", "8.8.8.8  # Google DNS\n", "   \n"]
        self.assertEqual(bulk.parse_lines(lines), ["8.8.8.8"])

    def test_duplicate_addresses_are_removed(self):
        lines = ["2001:DB8::1", "2001:db8:0:0::1", "8.8.8.8", "8.8.8.8"]
        self.assertEqual(bulk.parse_lines(lines), ["2001:DB8::1", "8.8.8.8"])

    def test_invalid_text_stays_in_the_list(self):
        # The application shows an error message for this text.
        self.assertEqual(
            bulk.parse_lines(["999.1.1.1", "8.8.8.8"]), ["999.1.1.1", "8.8.8.8"]
        )


class ReadAddressesTests(unittest.TestCase):

    def setUp(self):
        self.folder = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.folder)

    def write(self, name, text, encoding="utf-8"):
        path = os.path.join(self.folder, name)
        with open(path, "w", encoding=encoding) as handle:
            handle.write(text)
        return path

    def test_file_with_addresses(self):
        path = self.write("a.txt", "8.8.8.8\n1.1.1.1\n")
        self.assertEqual(bulk.read_addresses(path), ["8.8.8.8", "1.1.1.1"])

    def test_file_with_byte_order_mark(self):
        path = self.write("bom.txt", "8.8.8.8\n", encoding="utf-8-sig")
        self.assertEqual(bulk.read_addresses(path), ["8.8.8.8"])

    def test_empty_file_raises_value_error(self):
        path = self.write("empty.txt", "# no addresses\n\n")
        with self.assertRaises(ValueError):
            bulk.read_addresses(path)

    def test_too_many_addresses_raises_value_error(self):
        path = self.write("many.txt", "\n".join("10.0.0.%d" % n for n in range(1, 6)))
        with self.assertRaises(ValueError) as context:
            bulk.read_addresses(path, limit=4)
        self.assertIn("contains 5 addresses", str(context.exception))

    def test_missing_file_raises_os_error(self):
        with self.assertRaises(OSError):
            bulk.read_addresses(os.path.join(self.folder, "missing.txt"))


if __name__ == "__main__":
    unittest.main()

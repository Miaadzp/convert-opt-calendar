import unittest
from fastapi import HTTPException

from app.main import normalize_dropbox_url


class DropboxUrlValidationTests(unittest.TestCase):
    def test_shared_link_is_converted_to_download_link(self):
        result = normalize_dropbox_url("https://www.dropbox.com/s/example/photo.jpg?dl=0")
        self.assertTrue(result.startswith("https://www.dropbox.com/s/example/photo.jpg?"))
        self.assertIn("dl=1", result)

    def test_non_dropbox_host_is_rejected(self):
        with self.assertRaises(HTTPException):
            normalize_dropbox_url("https://example.com/photo.jpg")

    def test_non_https_link_is_rejected(self):
        with self.assertRaises(HTTPException):
            normalize_dropbox_url("http://www.dropbox.com/photo.jpg")

    def test_nonstandard_port_is_rejected(self):
        with self.assertRaises(HTTPException):
            normalize_dropbox_url("https://www.dropbox.com:8443/photo.jpg")


if __name__ == "__main__":
    unittest.main()

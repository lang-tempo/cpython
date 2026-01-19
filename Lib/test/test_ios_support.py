import unittest
from unittest import mock
from test import support

# Import the module under test. It's already in the path when running via regrtest.
import _ios_support

class TestIOSSupport(unittest.TestCase):
    def test_get_platform_ios_no_objc(self):
        with mock.patch("_ios_support.objc", None):
            with mock.patch("sys.implementation._multiarch", "arm64-ios"):
                self.assertIsNone(_ios_support.get_platform_ios())

    def test_get_platform_ios_simulator(self):
        # We need to mock objc and its methods
        mock_objc = mock.Mock()
        mock_objc.objc_getClass.return_value = 1
        mock_objc.sel_registerName.return_value = 2

        # mock_objc.objc_msgSend.side_effect is used multiple times
        mock_objc.objc_msgSend.side_effect = [
            10, # device
            20, # systemVersion
            30, # systemName
            40, # model
            b"iOS", # system
            b"15.0", # release
            b"iPhone" # model
        ]

        # We also need to mock c_void_p and c_char_p if they are missing in the environment
        # as the module uses them from its own namespace.
        with mock.patch("_ios_support.objc", mock_objc):
            with mock.patch("_ios_support.c_void_p", "c_void_p", create=True):
                with mock.patch("_ios_support.c_char_p", "c_char_p", create=True):
                    with mock.patch("sys.implementation._multiarch", "x86_64-ios-simulator"):
                        result = _ios_support.get_platform_ios()
                        self.assertEqual(result, ("iOS", "15.0", "iPhone", True))

    def test_get_platform_ios_device(self):
        mock_objc = mock.Mock()
        mock_objc.objc_getClass.return_value = 1
        mock_objc.sel_registerName.return_value = 2
        mock_objc.objc_msgSend.side_effect = [
            10, # device
            20, # systemVersion
            30, # systemName
            40, # model
            b"iOS", # system
            b"15.0", # release
            b"iPhone" # model
        ]

        with mock.patch("_ios_support.objc", mock_objc):
            with mock.patch("_ios_support.c_void_p", "c_void_p", create=True):
                with mock.patch("_ios_support.c_char_p", "c_char_p", create=True):
                    with mock.patch("sys.implementation._multiarch", "arm64-ios"):
                        result = _ios_support.get_platform_ios()
                        self.assertEqual(result, ("iOS", "15.0", "iPhone", False))

if __name__ == "__main__":
    unittest.main()

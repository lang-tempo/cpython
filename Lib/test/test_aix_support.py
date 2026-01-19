import unittest
from unittest import mock
from test import support
import _aix_support

class TestAIXSupport(unittest.TestCase):
    def test_aix_vrtl(self):
        # _aix_vrtl takes the last character of the version string as the first element of the list
        self.assertEqual(_aix_support._aix_vrtl("7.1.4.34"), [7, 1, 4])
        self.assertEqual(_aix_support._aix_vrtl("6.1.0.0"), [6, 1, 0])
        self.assertEqual(_aix_support._aix_vrtl("1.2.3.4"), [1, 2, 3])

    def test_aix_tag(self):
        with mock.patch("sys.maxsize", 2**31 - 1):
            self.assertEqual(_aix_support._aix_tag([6, 1, 7], 1415), "aix-6107-1415-32")
        with mock.patch("sys.maxsize", 2**63 - 1):
            self.assertEqual(_aix_support._aix_tag([6, 1, 7], 1415), "aix-6107-1415-64")
        # Default build date
        with mock.patch("sys.maxsize", 2**63 - 1):
            self.assertEqual(_aix_support._aix_tag([7, 1, 0], 0), "aix-7100-9988-64")

    @mock.patch("subprocess.check_output")
    def test_aix_bos_rte(self, mock_check_output):
        mock_check_output.return_value = b"something:something:7.1.4.34:something:something:something:1806"
        vrmf, bd = _aix_support._aix_bos_rte()
        self.assertEqual(vrmf, "7.1.4.34")
        self.assertEqual(bd, 1806)

        # No build date
        mock_check_output.return_value = b"something:something:7.1.4.34:something:something:something:"
        vrmf, bd = _aix_support._aix_bos_rte()
        self.assertEqual(bd, 9988)

    @mock.patch("_aix_support._aix_bos_rte")
    @mock.patch("sys.maxsize", 2**63 - 1)
    def test_aix_platform(self, mock_bos_rte):
        mock_bos_rte.return_value = ("7.1.4.34", 1806)
        self.assertEqual(_aix_support.aix_platform(), "aix-7104-1806-64")

    @mock.patch("sysconfig.get_config_var")
    def test_aix_bgt(self, mock_get_config_var):
        mock_get_config_var.return_value = "powerpc-ibm-aix7.1.4.0"
        self.assertEqual(_aix_support._aix_bgt(), [7, 1, 4])

        mock_get_config_var.return_value = None
        with self.assertRaises(ValueError):
            _aix_support._aix_bgt()

    @mock.patch("sysconfig.get_config_var")
    @mock.patch("_aix_support._aix_bgt")
    @mock.patch("sys.maxsize", 2**63 - 1)
    def test_aix_buildtag(self, mock_aix_bgt, mock_get_config_var):
        mock_aix_bgt.return_value = [7, 1, 4]
        mock_get_config_var.return_value = "1806"
        self.assertEqual(_aix_support.aix_buildtag(), "aix-7104-1806-64")

        mock_get_config_var.return_value = "invalid"
        with self.assertRaises(ValueError):
            _aix_support.aix_buildtag()

if __name__ == "__main__":
    unittest.main()

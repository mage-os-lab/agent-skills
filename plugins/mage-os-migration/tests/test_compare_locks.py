"""Run with: python3 -m unittest discover plugins/mage-os-migration/tests"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "skills/mage-os-migration/scripts"))
from compare_locks import compare  # noqa: E402


def package(version, kind="magento2-module", **extra):
    return {"version": version, "type": kind, **extra}


class CompareTest(unittest.TestCase):
    def test_compare(self):
        before = {
            "magento/module-catalog": package("1"),
            "magento/magento2-base": package("1", "magento2-component"),
            "magento/framework": package("1", "magento2-library"),
            "paypal/module-braintree": package("4.8.0"),
            "acme/module-kept": package("1.0.0"),
            "acme/module-moved": package("1.0.0"),
            "psr/log": package("2", "library"),
        }
        after = {
            "mage-os/module-catalog": package("4", replace={"magento/module-catalog": "1"}),
            "mage-os/magento2-base": package("4", "magento2-component"),
            "mage-os/renamed-framework": package("4", "magento2-library", replace={"Magento/Framework": "1"}),
            "mage-os/module-rma": package("2"),
            "acme/interceptors": package("1", "library", autoload={"files": ["registration.php"]}),
            "acme/polyfill": package("1", "library", autoload={"files": ["bootstrap.php"]}),
            "acme/module-kept": package("1.0.0"),
            "acme/module-moved": package("1.1.0"),
        }
        self.assertEqual(compare(before, after), {
            "removed": {"paypal/module-braintree": "4.8.0"},
            "added": {"acme/interceptors": "1", "mage-os/module-rma": "2"},
            "changed_third_party": {"acme/module-moved": ["1.0.0", "1.1.0"]},
        })


if __name__ == "__main__":
    unittest.main()

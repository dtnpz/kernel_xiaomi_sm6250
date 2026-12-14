import unittest
from pn553 import review


class NfcRecords(unittest.TestCase):
    def setUp(self):
        self.inputs = dict(
            config="".join("DEFAULT_" + key + "_ROUTE=0x00\n" for key in
                           ("AID", "ISODEP", "OFFHOST", "NFCF", "SYS_CODE")),
            init="""service vendor.nfc_hal_service /vendor/bin/hw/vendor.nxp.hardware.nfc@1.2-service
    interface android.hardware.nfc@1.2::INfc default
    interface vendor.nxp.hardware.nfc@1.1::INqNfc default""",
            service_contexts="mi_nfc u:object_r:nfc_service:s0",
            manifest="""<manifest>
              <hal format="hidl"><name>android.hardware.nfc</name>
                <transport>hwbinder</transport><fqname>@1.2::INfc/default</fqname></hal>
              <hal format="hidl"><name>vendor.nxp.hardware.nfc</name>
                <transport>hwbinder</transport><version>1.1</version>
                <interface><name>INqNfc</name><instance>default</instance></interface>
              </hal></manifest>""",
            executable_type="hal_nfc_default_exec", chip_id=0x51,
            native_abis={"libnfc-nci-pn553.so": "AArch64", "libnqnfc_nci_jni.so": "AArch64"})

    def test_reference(self):
        self.assertEqual(review(**self.inputs), [])

    def test_drift(self):
        for change in (dict(config=self.inputs["config"] + "DEFAULT_AID_ROUTE=2"),
                       dict(config=""), dict(init=self.inputs["init"].replace(
                           "    interface vendor.", "service unrelated /example\n    interface vendor.")),
                       dict(service_contexts=""), dict(manifest="<manifest/>"),
                       dict(executable_type="hal_allocator_default_exec"),
                       dict(chip_id=None), dict(native_abis={})):
            with self.subTest(change=change):
                self.assertTrue(review(**(self.inputs | change)))


if __name__ == "__main__":
    unittest.main()

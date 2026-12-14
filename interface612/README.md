# K07 • Independent module interface review

The [K06 build](https://github.com/dtnpz/kernel_xiaomi_sm6250/actions/runs/49214633686) logged generic config f0d8bf45cfd13e684314ba0debc4b6e82fa9183f79972873a872b3f83325b696 and vendor config d9d621ca055e2597d3f6817e4c50e28eb5a3ea8621950b70015a9d69508aac79. The fragment explicitly redefined COMMON_CLK_QCOM, QCOM_COMMAND_DB, QCOM_RPMH, PINCTRL_MSM, SPMI_MSM_PMIC_ARB, MFD_SPMI_PMIC, PINCTRL_QCOM_SPMI_PMIC, PHY_QCOM_QMP, SCSI_UFS_QCOM and ARM_SMMU to modules. This is only merge output. Kconfig can select additional options.

For a subsequent authorized GitHub build, retain two independent complete output directories for the same locked ACK, architecture and toolchain. Preserve unstripped modules and both symbol tables until the comparison finishes. Record the exact source, compiler, config hashes, approved KMI list revision and the set of deployed vendor modules. No transfer to a device.

Run compare.py with four positional inputs in this order.

1. Generic output directory.
2. Vendor output directory.
3. Reviewed flat ARM64 KMI list with one approved symbol per line. Do not derive it from Module.symvers or grant exceptions to get a passing result.
4. Complete vendor module manifest with one relative .ko path per line, including vendor peers. Exclude generic modules. Reconcile the list with the intended package independently.

Use llvm-nm, modinfo and kmod modprobe --show-modversions for offline file inspection only. The checker reports effective config differences and all changed export records. Review CRC, namespace, provider and export class differences alongside the config changes. Attribute a particular change to an option only after isolating it in a controlled rebuild. Unversioned or weak imports, release differences and ambiguous ownership require review. Check generic module delivery, signatures, load order and ABI type layout separately.

No independent comparison has been run yet. The first K06 job retained hashes and a module graph, not two complete output trees. The checker cannot prove source provenance, completeness of external input lists, loadability or boot.

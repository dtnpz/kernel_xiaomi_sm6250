# D03.3 isolated graph check

Use a disposable GitHub runner workspace with the pinned ACK in common and the existing GKI configuration in out. Copy the original Joyeuse DTS to a separate test target. The source and production DTB stay unchanged. Emit symbols for fdtget.

```sh
set -eu
q=common/arch/arm64/boot/dts/qcom
test ! -e "$q/sm7125-xiaomi-joyeuse-graph.dts"
cat "$q/sm7125-xiaomi-joyeuse.dts" display612/tianma-test.dtsi > "$q/sm7125-xiaomi-joyeuse-graph.dts"
make -C common O="$PWD/out" ARCH=arm64 LLVM=1 DTC_FLAGS=-@ qcom/sm7125-xiaomi-joyeuse-graph.dtb
python3 -B display612/check_graph.py out/arch/arm64/boot/dts/qcom/sm7125-xiaomi-joyeuse-graph.dtb
```

Reject an enabled host or panel, a missing endpoint, a reversed lane map or a one-way link. This checks topology only. Electrical integration remains blocked by [the supply review](TIANMA.md). Do not package the test DTB.

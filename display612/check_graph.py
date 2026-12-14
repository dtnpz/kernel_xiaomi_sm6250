# SPDX-License-Identifier: GPL-2.0-only
"""Check the isolated D03.3 compiled DTB. No device access."""
from subprocess import check_output
from sys import argv


def verify(dtb):
    def read(node, prop, kind="s"):
        return check_output(["fdtget", "-t", kind, dtb, node, prop], text=True).strip()

    def require(ok, detail):
        if not ok:
            raise SystemExit("D03.3 mismatch " + detail)

    host = read("/__symbols__", "mdss_dsi0")
    out = read("/__symbols__", "mdss_dsi0_out")
    sink = read("/__symbols__", "joyeuse_tianma_in")
    panel = host + "/panel@0"
    require(out == host + "/ports/port@1/endpoint", out)
    require(sink == panel + "/port/endpoint", sink)
    require(read(panel, "compatible") == "tianma,nt36675", panel)
    require(read(panel, "reg", "u") == "0", "DSI channel")
    for node in (host, panel):
        require(read(node, "status") == "disabled", node)
    require(read(out, "data-lanes", "u") == "0 1 2 3", "lane map")
    for node, peer in ((out, sink), (sink, out)):
        handle = int(read(peer, "phandle", "u"))
        require(0 < handle < 0xffffffff, peer)
        require(read(node, "remote-endpoint", "u") == str(handle), node)
    print("D03.3 disabled endpoint graph verified. No hardware acceptance.")


if __name__ == "__main__":
    verify(argv[1])

"""G04 offline checks for sanitized, non-secure linear Venus buffer records."""


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def validate_format(*, direction, codec, width, height, fps, bitrate, raw,
                    stride_bytes, scanlines, uv_offset, sizeimage, capacity):
    """One linear buffer with contiguous Y and interleaved chroma planes."""
    require(direction in ("decode", "encode") and codec in ("avc", "hevc"),
            "unknown component")
    for n in (width, height, fps, bitrate, stride_bytes, scanlines, uv_offset,
              sizeimage, capacity):
        require(type(n) is int and n > 0, "expected positive integer")
    require(min(width, height) >= 96 and min(width, height) <= 2160
            and max(width, height) <= 4096 and not (width % 2 or height % 2),
            "frame dimensions")
    blocks = ((width + 15) // 16) * ((height + 15) // 16)
    require(fps <= 240 and blocks * fps <= 979200, "throughput")
    cap = 120000000 if (direction, codec) == ("encode", "hevc") else 100000000
    require(bitrate <= cap, "bitrate")
    require(raw == "NV12" or (raw == "P010" and direction == "decode"
                              and codec == "hevc"), "unsupported linear path")
    sample_bytes = 2 if raw == "P010" else 1
    require(stride_bytes >= width * sample_bytes and stride_bytes % (2 * sample_bytes) == 0,
            "invalid stride")
    require(scanlines >= height and scanlines % 2 == 0, "invalid luma height")
    require(uv_offset >= stride_bytes * scanlines and uv_offset % (2 * sample_bytes) == 0,
            "invalid chroma start")
    require(capacity >= sizeimage >= uv_offset + stride_bytes * (height // 2),
            "short allocation or driver size")


def validate_session(events):
    """Check one allocation history. Tokens identify buffer lifetimes, not FDs."""
    live = {}
    started = stopped = False
    frames = 0
    for event, token in events:
        if event == "start":
            require(not started and token is None, "unexpected start")
            started = True
            continue
        require(started and not stopped, "outside session")
        if event == "stop":
            require(not live and token is None, "outstanding buffers")
            stopped = True
            continue
        require(type(token) is int and token >= 0, "invalid token")
        state = live.get(token)
        if event == "allocate":
            require(state is None, "duplicate allocation")
            live[token] = "available"
        elif event == "queue":
            require(state == "available", "queue before release")
            live[token] = "pending"
        elif event == "fence_done":
            require(state == "pending", "unexpected fence")
            live[token] = "available"
            frames += 1
        elif event == "free":
            require(state == "available", "invalid free or pending fence")
            del live[token]
        else:
            raise ValueError("unexpected event or allocator failure")
    require(stopped and frames > 0, "incomplete session")

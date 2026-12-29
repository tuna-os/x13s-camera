# ThinkPad X13s camera: root cause and fix

Tested on kerala (X13s), December 2026.

## Two bugs

### 1. The first capture hard resets the machine
The camss device tree node requires no performance level, so the camera does
not raise the MMCX power rail. Nothing is logged. Requiring the nominal level
(256) fixes it; SVS L1 (192) fails with -5.
Seen on 7.3.11 and next-20261229.

### 2. The camera works only once per boot
`titan_top_gdsc status stuck at 'off'`, then `-110` or `-22`.

Commit e7b59e1d06fb (VFE 690 support, v6.18) made the VFE code scale
`camnoc_axi` on SC8280XP too. Its clock source uses `clk_rcg2_ops`, so it
stays on a PLL after power off.

| 7.3.11 clock driver | CFG_RCGR 0xc174 after close | 5 reopens |
|---|---|---|
| stock | 0x207 (PLL0) | all fail |
| patched | 0x000 (XO) | all pass |

Found by bisection: v6.17 passes, v6.18 fails. Mainline (7.5 window) hides it
since b3c9799138d8; 6.18 to 7.4 do not have that commit.

## Patches

- `patches/clk/`   one patch, park camnoc_axi_clk_src (bug 2)
- `patches/camss/` binding and device tree, require nominal level (bug 1)

Based on next-20261229. checkpatch, dt_binding_check and dtbs_check are clean.
On linux-next the clock patch is not needed for the symptom (see above), and
the camera was tested there with and without it.

Branches on karnataka, in ~/.cache/ksrc/linux: x13s-camcc, x13s-camss.

## Sending them

1. Read the patches and be able to explain them. The kernel requires this.
2. Set up git send-email (for Gmail: smtp.gmail.com, port 587, an app password).
3. `./send.sh --dry-run`, then `./send.sh`. This adds your Signed-off-by.

## Open points reviewers may raise

- A fixed nominal level instead of an OPP table that scales with clock rate.
- Other RCGs in camcc-sc8280xp still use clk_rcg2_ops; only camnoc_axi was tested.

## On kerala

Default boot entry: `camfix2.conf` (7.3.11 plus both fixes).
Stock kernel: pick "postmarketOS" in the boot menu, or
`sudo bootctl set-default pmos.conf`.

## Colour tuning (`ov5675.yaml`)

Install: `sudo cp ov5675.yaml /usr/share/libcamera/ipa/softisp/ov5675.yaml`, then
`systemctl --user restart wireplumber`. Needs libcamera 0.8 or newer.

The colour matrix is the full-strength ColorChecker solution from
[tihonove/x13s-camera-tuning](https://github.com/tihonove/x13s-camera-tuning)
(CC0). Benchmark: the book cover of Fisher-Price "Whose Hat Is That?" held
still in front of the camera, compared with its published cover image
(Open Library, ISBN 0887434371) after a perspective alignment. Colour error
in CIELAB dE, 11 flat patches, brightness normalised, repeat captures agree to
0.1:

| Matrix | dE | saturation vs cover |
|---|---|---|
| none | 38.5 | 0.27 |
| half strength + warmth (the original file) | 33.8 | 0.40 |
| **full strength (this file)** | **29.2** | 0.50 |
| fitted on the book | 29.0 | 0.51 |

Skin tones are unchanged by the stronger matrix (dE 7). A matrix fitted on the
book comes out almost identical to the ColorChecker one.

Not changed, on purpose:
- libcamera 0.8 ignores `Adjust` (contrast, gamma, saturation) in the tuning
  file; it needs the patched libcamera from the repo above.
- `Agc: relativeLuminanceTarget` works but brightens by clipping: 0.20 gives
  dE 27.4 with 2.6% of pixels clipped (0.3% at the default), 0.25 clips 8%.

What is left: saturation is still half of the cover's, lightness is
compressed, and blues are shifted about 35 degrees towards cyan. A 3x3 matrix
can't fix that. The glossy film on the book also adds glare, so some of it is
the benchmark itself.

`benchmark/` holds the scripts (`hom.py` aligns, `cmp3.py` scores). They expect
raw captures from `cam --file` and the cover image.

import unittest
from kernel.build import parts, guard, overlay
from tools.verify import verify


def frame(w, scale=1):
    h = w * 16 // 9
    s = f"Physical size: {w}x{h}\nPhysical density: {w*410//1080}\n{w}\n{h}\nwidth={w}, height={h}, res: {w}x{h} fps: 60 sw421dp\n"
    for i in (0, 1):
        x = i * w // 2
        y = x + w // 2
        s += f"| 0 | GPU_TARGET | Comp-{i+1} | - | 0 | {w} x {h} | RGBA | {x//scale} 0 {y//scale} {h//scale} | {x} 0 {y} {h} | 0 |\n"
    return s


class Display(unittest.TestCase):
    def test_full(self):
        for w in [1080, 2160]:
            verify(frame(w), w)

    def test_quarter(self):
        with self.assertRaisesRegex(ValueError, "crop"):
            verify(frame(2160, 2), 2160)

    def test_density(self):
        with self.assertRaisesRegex(ValueError, "density"):
            verify(frame(2160).replace("820", "410"), 2160)

    def test_sleep(self):
        with self.assertRaisesRegex(ValueError, "wake"):
            verify(
                frame(2160).replace(
                    "res: 2160x3840", "enable_fro_dependent_features: false"
                ),
                2160,
            )

    def test_no_layers(self):
        with self.assertRaises(ValueError):
            verify(frame(1080).split("|")[0], 1080)

    def test_reject_unknown_images(self):
        for fn in [parts, guard, overlay]:
            with self.assertRaises(ValueError):
                fn(b"unsupported")

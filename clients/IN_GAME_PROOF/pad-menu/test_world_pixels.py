import unittest
from PIL import Image
from world_pixels import check_frames


class Pixels(unittest.TestCase):
    def test_capture_controls(self):
        gradient = Image.linear_gradient('L').resize((160, 90))
        frames = [Image.merge('RGB', (gradient, gradient.point(lambda x: min(255, x + i)), gradient))
                  for i in (36, 56, 76)]
        self.assertEqual(len(check_frames(frames)), 3)
        with self.assertRaisesRegex(ValueError, 'static'):
            check_frames([frames[0]] * 3)
        hud = gradient.convert('RGB')
        hud.paste('blue', (0, 0, 160, 10))
        broken = frames[1].copy()
        broken.paste('magenta', (60, 36, 80, 56))
        for bad in [gradient.convert('RGB'), hud, broken,
                    Image.new('RGB', (160, 90), 'white'), Image.new('RGB', (160, 90), 'black')]:
            with self.assertRaisesRegex(ValueError, 'color_coverage'):
                check_frames([frames[0], bad, frames[2]])


if __name__ == '__main__':
    unittest.main()

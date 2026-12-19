"""Aggregate only. A screen sanity check, not proof of shader or texture identity."""
from PIL import ImageChops


def profile(image):
    if image.size != (160, 90) or image.mode != 'RGB':
        raise ValueError('unexpected_world_capture')
    colored = white = black = pink = 0
    tiles = [0] * 12
    data = image.get_flattened_data() if hasattr(image, 'get_flattened_data') else image.getdata()
    for i, (r, g, b) in enumerate(data):
        hi, lo = max(r, g, b), min(r, g, b)
        white += lo >= 242
        black += hi <= 12
        if min(r, b) >= 200 and g < 65:
            pink += 1
        elif hi >= 48 and hi - lo >= 28:
            colored += 1
            tiles[(i // 160 // 30) * 4 + i % 160 // 40] += 1
    return dict(colored=colored, white=white, black=black, pink=pink,
                color_tiles=sum(n >= 120 for n in tiles),
                color_rows=sum(max(tiles[i:i+4]) >= 120 for i in (0, 4, 8)),
                levels=sum(n > 0 for n in image.convert('L').histogram()))


def check_frames(frames):
    if len(frames) != 3:
        raise ValueError('world_sample_count')
    rows = [profile(im) for im in frames]
    for i, row in enumerate(rows):
        print('RAFT_FRAME_PROFILE', i, *('%s=%d' % pair for pair in row.items()), flush=True)
    if any(r['pink'] >= 144 or r['black'] + r['white'] >= 11520 or
           r['colored'] < 1440 or r['color_tiles'] < 4 or r['color_rows'] < 2 or
           r['levels'] < 32 for r in rows):
        raise ValueError('world_color_coverage')
    changes = [sum(ImageChops.difference(a, b).convert('L').histogram()[8:])
               for a, b in zip(frames, frames[1:])]
    print('RAFT_FRAME_CHANGES', *changes, flush=True)
    if max(changes) < 72:
        raise ValueError('world_static_capture')
    return rows

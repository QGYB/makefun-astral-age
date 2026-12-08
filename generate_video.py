"""The Meridian Gate. Original procedural picture and sound."""
import argparse
import math
from pathlib import Path
import subprocess
import tempfile
import time
import wave

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

W, H, FPS = 720, 1280, 24
SHOT = 180
TAU = math.tau
BICUBIC = Image.Resampling.BICUBIC
GOLD = (255, 213, 142)
ICE = (142, 249, 255)
PINK = (255, 120, 213)
ROOT = Path(__file__).resolve().parent


def space(index):
    rng = np.random.default_rng(900 + index)
    y, x = np.mgrid[0:1:640j, 0:1:360j].astype('float32')
    noise = np.zeros_like(x)
    for size, weight in [(5, .48), (10, .26), (21, .14), (43, .08), (91, .04)]:
        grid = rng.integers(0, 256, (size * 2, size), dtype=np.uint8)
        noise += weight * np.asarray(Image.fromarray(grid).resize((360, 640), BICUBIC)) / 255
    slope = [.52, -.63, .78, -.41, .12, .37, -.23, .52][index]
    ribbon = y - (.40 + slope * (x - .5) + .08 * np.sin(x * 6 + index))
    core = np.exp(-((ribbon + (noise - .45) * .44) / .14) ** 2)
    cloud = core * np.clip((noise - .19) * 2.1, 0, 1) ** 1.35
    fringe = np.exp(-((ribbon - .11) / .23) ** 2) * noise
    blend = (.5 + .5 * np.sin(x * 5 - y * 7 + index * 1.1))[..., None]
    warm = np.array([193, 48, 135]) if index != 6 else np.array([211, 83, 131])
    cool = np.array([29, 146, 174])
    color = warm * blend + cool * (1 - blend)
    vein = cloud * np.maximum(0, np.sin(ribbon * 57 + noise * 23)) ** 5
    rgb = (np.array([7, 7, 23]) + cloud[..., None] * color
           + fringe[..., None] * np.array([32, 13, 56])
           + vein[..., None] * np.array([81, 57, 36]))
    sky = Image.fromarray(np.uint8(np.clip(rgb, 0, 255))).resize((W, H), BICUBIC)
    d = ImageDraw.Draw(sky)
    for _ in range(680):
        sx, sy = int(rng.integers(W)), int(rng.integers(H))
        v = int(70 + 177 * rng.random() ** 2)
        tint = (v, int(v * .91), min(255, v + 25))
        d.point((sx, sy), tint)
        if v > 226:
            d.ellipse((sx - 1, sy - 1, sx + 1, sy + 1), fill=tint)
    for _ in range(19):
        sx, sy = int(rng.integers(16, W - 16)), int(rng.integers(16, H - 16))
        flare(d, sx, sy, int(rng.integers(4, 15)), ICE if rng.random() > .5 else GOLD)
    return sky


def flare(draw, x, y, radius, color):
    dim = tuple(int(c * .55) for c in color)
    draw.line((x - radius, y, x + radius, y), fill=dim)
    draw.line((x, y - radius * 1.6, x, y + radius * 1.6), fill=dim)
    draw.ellipse((x - 1.5, y - 1.5, x + 1.5, y + 1.5), fill=color)


def glow(image, layer, radius=9):
    light = Image.new('RGB', layer.size)
    light.paste(layer, (0, 0), layer)
    bloom = light.filter(ImageFilter.GaussianBlur(radius))
    image.paste(ImageChops.add(image, ImageChops.add(bloom, bloom)), (0, 0))
    image.paste(layer, (0, 0), layer)


def metal(width, height, phase=0):
    stops = np.array([0, .13, .23, .38, .47, .50, .54, .64, .81, .91, 1])
    colors = np.array([(12, 12, 35), (63, 66, 123), (217, 252, 255),
                       (103, 155, 181), (28, 36, 72), (10, 9, 24),
                       (246, 211, 167), (134, 76, 125), (22, 15, 46),
                       (70, 76, 140), (162, 224, 234)])
    y, x = np.mgrid[0:1:complex(height), 0:1:complex(width)]
    field = np.clip(y + .10 * (x - .5) + .08 * np.sin(x * 3 + phase), 0, 1)
    return Image.fromarray(np.uint8(np.stack(
        [np.interp(field, stops, colors[:, c]) for c in range(3)], axis=-1)))


def sphere(radius, phase=0):
    size = radius * 2 + 1
    y, x = np.mgrid[-1:1:complex(size), -1:1:complex(size)]
    r = x*x + y*y
    z = np.sqrt(np.maximum(0, 1-r))
    env = np.uint8(np.clip((.5 + y*.47 + z*.17) * 255, 0, 255))
    palette = np.asarray(metal(1, 256, phase))[:, 0]
    shade = np.clip(.63 + .4 * z - .23 * x, .3, 1)
    rgb = palette[env] * shade[..., None] + (r.clip(0, 1)**13)[..., None]*31
    rgba = np.dstack((np.uint8(rgb.clip(0, 255)), np.uint8((r <= 1)*255)))
    return Image.fromarray(rgba)


def planet():
    layer = Image.new('RGBA', (W, H))
    center = (440, 365)
    rings = Image.new('RGBA', (690, 240))
    d = ImageDraw.Draw(rings)
    for i in range(42):
        if i in (9, 10, 29, 30, 31):
            continue
        tint = (180 + i % 5 * 13, 129 + i % 7 * 13, 160 + i % 6 * 15,
                100 + i % 5 * 28)
        d.ellipse((20+i*3, 38+i, 670-i*3, 202-i), outline=tint, width=2)
    rings = rings.rotate(22, BICUBIC, expand=True)
    pos = (center[0]-rings.width//2, center[1]-rings.height//2)
    layer.paste(rings, pos, rings)
    globe = sphere(184)
    layer.paste(globe, (center[0]-184, center[1]-184), globe)
    mask = rings.getchannel('A')
    ImageDraw.Draw(mask).polygon([(0, 0), (rings.width, 0),
                                  (rings.width, 100), (0, rings.height-100)], fill=0)
    layer.paste(rings, pos, mask)
    return layer


def traveller(image, center, scale, pose, step=0):
    x, y = center

    def points(vertices):
        return [(x + a * scale, y + b * scale) for a, b in vertices]

    d = ImageDraw.Draw(image)
    sway = math.sin(step) * 13
    cloak = [(-28, 104), (-56, 125), (-77, 191), (-91, 286),
             (-126+sway, 425), (-80, 410), (-35, 432), (15, 418),
             (62, 429), (104+sway, 411), (79, 294), (70, 197),
             (53, 137), (25, 110)]
    hood = [(-38, 123), (-52, 88), (-43, 48), (-27, 19), (-4, 0),
            (23, 12), (42, 41), (53, 79), (42, 116), (21, 136), (-17, 138)]
    if pose == 'walk':
        for side in (-1, 1):
            offset = side * math.sin(step) * 30
            d.polygon(points([(side*22-13, 370), (side*31+offset, 477),
                              (side*31+offset+23, 486), (side*31+offset-15, 489),
                              (side*22-30, 408)]), fill=(10, 10, 25),
                      outline=(93, 118, 152))
    d.polygon(points(cloak), fill=(15, 13, 34))
    for fold, color in [
        ([(-52, 145), (-40, 235), (-81, 408), (-34, 429), (-13, 253)], (24, 20, 48)),
        ([(20, 139), (49, 180), (61, 300), (96+sway, 409), (62, 425)], (32, 24, 51)),
        ([(-24, 161), (-12, 272), (-36, 413), (11, 401), (19, 274)], (9, 10, 25)),
    ]:
        d.polygon(points(fold), fill=color)
    d.line(points(cloak[:6]), fill=(119, 190, 216), width=max(2, int(scale*3)))
    d.line(points(cloak[9:]), fill=(203, 126, 144), width=max(2, int(scale*3)))
    d.polygon(points(hood), fill=(24, 20, 44))
    d.line(points(hood[:6]), fill=ICE, width=max(2, int(scale*3)))
    d.line(points(hood[5:]), fill=(158, 108, 151), width=max(2, int(scale*3)))
    if pose == 'rear' or pose == 'walk':
        d.line(points([(-4, 8), (-8, 48), (-4, 94), (5, 125)]),
               fill=(84, 65, 106), width=max(1, int(scale)))
        d.line(points([(-58, 137), (-26, 154), (9, 160), (56, 145)]),
               fill=(138, 94, 123), width=max(1, int(scale*2)))
        return
    d.polygon(points([(-25, 106), (-23, 67), (3, 40), (26, 48), (43, 81),
                      (29, 108), (12, 126), (-12, 121)]), fill=(5, 6, 19))
    d.line(points([(-23, 67), (3, 40), (26, 48), (43, 81)]),
           fill=(143, 112, 151), width=max(1, int(scale*2)))
    for side in (-1, 1):
        arm = [(side*51, 154), (side*62, 217), (side*38, 243),
               (side*17, 215), (side*30, 201), (side*37, 214), (side*36, 174)]
        d.polygon(points(arm), fill=(34, 24, 49), outline=(155, 102, 130),
                  width=max(1, int(scale)))
        d.line(points([(side*37, 227), (side*22, 222), (side*9, 204)]),
               fill=GOLD, width=max(1, int(scale*2)))


def sigil(radius, phase, small=False):
    size = radius * 2 + 46
    layer = Image.new('RGBA', (size, size))
    d = ImageDraw.Draw(layer)
    c = size / 2

    def p(r, angle):
        return c + r*math.cos(angle), c + r*math.sin(angle)

    for factor, color, width in [(1, GOLD, 3), (.95, ICE, 1), (.79, GOLD, 2),
                                 (.68, ICE, 2), (.37, GOLD, 2)]:
        r = radius * factor
        d.ellipse((c-r, c-r, c+r, c+r), outline=color, width=width)
    for i in range(48):
        a = TAU*i/48 + phase
        d.line((p(radius*.96, a), p(radius*(1.07 if i % 4 == 0 else 1.025), a)),
               fill=GOLD if i % 4 == 0 else ICE, width=2 if i % 4 == 0 else 1)
    n = 6 if small else 12
    for i in range(n):
        a = TAU*i/n + phase
        r = radius*.87
        v = radius*.058
        glyph = [p(r-v, a-.025), p(r+v, a-.025), p(r+v*.65, a+.034),
                 p(r-v*.15, a+.018), p(r-v, a+.040)]
        d.line(glyph, fill=GOLD, width=2)
        if i % 3:
            d.line((p(r-v*.58, a-.048), p(r-v*.58, a+.025)), fill=ICE, width=2)
    ends = [p(radius*.66, phase+i*TAU/8) for i in range(8)]
    for i in range(8):
        d.line((ends[i], ends[(i+2) % 8]), fill=(123, 190, 220, 150), width=1)
        flare(d, *ends[i], 4 if small else 9, ICE)
    flare(d, c, c, radius*.25, GOLD)
    return layer


def light_at(image, layer, position, radius=9):
    x, y = position
    image_size = (W, H)
    canvas = Image.new('RGBA', image_size)
    canvas.paste(layer, (int(x-layer.width/2), int(y-layer.height/2)))
    glow(image, canvas, radius)


def mesh(image, faces, center, scale, phase):
    projected = []
    c, s = math.cos(phase), math.sin(phase)
    for face in faces:
        rotated = []
        for x, y, z in face:
            u, v = c*x + s*z, -s*x + c*z
            rotated.append((u, y*.94-v*.34, y*.34+v*.94))
        points = [(center[0]+scale*x/(1-z*.18), center[1]+scale*y/(1-z*.18))
                  for x, y, z in rotated]
        projected.append((sum(v[2] for v in rotated)/len(rotated), points))
    for depth, points in sorted(projected):
        left = max(0, math.floor(min(p[0] for p in points)))
        top = max(0, math.floor(min(p[1] for p in points)))
        right = min(W, math.ceil(max(p[0] for p in points))+1)
        bottom = min(H, math.ceil(max(p[1] for p in points))+1)
        if right <= left or bottom <= top:
            continue
        mask = Image.new('L', (right-left, bottom-top))
        ImageDraw.Draw(mask).polygon([(x-left, y-top) for x, y in points], fill=255)
        facet = metal(*mask.size, phase + depth*7)
        image.paste(facet, (left, top), mask)
        edge = ICE if depth > .2 else (116, 113, 177)
        ImageDraw.Draw(image).line(points + points[:1], fill=edge, width=1)


def icosahedron():
    phi = (1 + math.sqrt(5)) / 2
    vertices = [(0, a, b*phi) for a in (-1, 1) for b in (-1, 1)]
    vertices += [(b, c, a) for a, b, c in vertices[:4]]
    vertices += [(c, a, b) for a, b, c in vertices[:4]]
    from itertools import combinations
    return [face for face in combinations(vertices, 3)
            if all(abs(math.dist(a, b)-2) < .01 for a, b in combinations(face, 2))]


def horizon(image, level, color, grid=False):
    layer = Image.new('RGBA', (W, H))
    d = ImageDraw.Draw(layer)
    for dy in range(-92, 111):
        alpha = int(142*math.exp(-abs(dy)/23))
        d.line((0, level+dy, W, level+dy), fill=(*color, alpha))
    d.line((0, level, W, level), fill=(*GOLD, 240), width=2)
    if grid:
        for i in range(-9, 10):
            d.line((360, level, 360+i*146, H), fill=(93, 117, 173, 110))
        for k in range(1, 13):
            y = level + k*k*2
            d.line((0, y, W, y), fill=(185, 100, 169, 125))
    image.paste(layer, (0, 0), layer)


ICO = icosahedron()
PYRAMID = [[a, b, (0, -1.35, 0)] for a, b in zip(
    [(-1, .65, -1), (1, .65, -1), (1, .65, 1), (-1, .65, 1)],
    [(1, .65, -1), (1, .65, 1), (-1, .65, 1), (-1, .65, -1)])]


class Scene:
    def __init__(self, index):
        self.index = index
        self.sky = space(0 if index == 7 else index)
        self.planet = planet() if index in (0, 7) else None
        self.spheres = {r: sphere(r, r) for r in (29, 52, 86)} if index == 6 else {}
        self.streaks = np.random.default_rng(417).random((215, 3))

    def frame(self, t):
        j = self.index
        inset = 12 + 18*t
        dx = math.sin(t*3+j)*9
        sky = self.sky.transform((W, H), Image.Transform.EXTENT,
                                 (inset+dx, inset, W-inset+dx, H-inset), BICUBIC)
        if j in (0, 7):
            sky.paste(self.planet, (int(-11*t), int(8*t)), self.planet)
            horizon(sky, 1045, (200, 100, 149))
            d = ImageDraw.Draw(sky)
            d.polygon([(0, 1140), (104, 1110), (207, 1128), (360, 1080),
                       (508, 1111), (720, 1065), (720, H), (0, H)],
                      fill=(8, 9, 25))
            d.line([(0, 1140), (104, 1110), (207, 1128), (360, 1080),
                    (508, 1111), (720, 1065)], fill=(145, 93, 132), width=2)
            if j == 0:
                traveller(sky, (338, 660-17*t), 1.21, 'rear', t*4)
                for x, y, r in [(141, 276, 18), (583, 590, 12), (207, 520, 8)]:
                    flare(d, x, y, r, GOLD)
            else:
                traveller(sky, (338, 615-14*t), 1.44, 'front', t*4)
                light_at(sky, sigil(53, t*1.8, True), (338, 901-14*t))
        elif j == 1:
            d = ImageDraw.Draw(sky)
            for i in range(5):
                d.ellipse((55+i*12, 551+i*8, 665-i*12, 751-i*8),
                          outline=(130+i*20, 123+i*17, 194+i*9), width=2)
            mesh(sky, ICO, (360, 599+28*math.sin(t*TAU)), 139, t*TAU+.42)
            for x, y, r in [(93, 655, 20), (615, 601, 16), (530, 350, 12)]:
                flare(d, x, y, r, ICE)
        elif j == 2:
            light_at(sky, sigil(239, t*1.05), (360, 526))
            d = ImageDraw.Draw(sky)
            hand = [(357, H), (353, 1075), (305, 1006), (289, 949),
                    (291, 922), (303, 930), (326, 976), (332, 864),
                    (340, 815), (350, 811), (353, 823), (351, 932),
                    (368, 880), (379, 879), (384, 888), (375, 948),
                    (398, 913), (408, 914), (412, 926), (397, 974),
                    (418, 956), (429, 963), (420, 983), (391, 1039), (435, H)]
            hand = [(x+8*math.sin(t*4)*(H-y)/(H-800), y) for x, y in hand]
            d.polygon(hand, fill=(16, 13, 34), outline=(222, 156, 161), width=2)
            d.line((348, 1067, 395, 1053), fill=GOLD, width=3)
        elif j == 3:
            horizon(sky, 956, (150, 91, 181))
            rays = Image.new('RGBA', (W, H))
            rd = ImageDraw.Draw(rays)
            for i in range(14):
                x = (i-3)*77 + 31*math.sin(t*3+i)
                rd.polygon([(360, 902), (x, 94), (x+25, 94)],
                           fill=(139, 218, 247, 26+i%3*8))
            sky.paste(rays, (0, 0), rays)
            y = 21*math.sin(t*TAU)
            d = ImageDraw.Draw(sky)
            d.ellipse((212, 922, 510, 985), outline=ICE, width=2)
            for poly, phase in [
                ([(242, 425+y), (413, 366+y), (413, 860+y), (242, 895+y)], 0),
                ([(413, 366+y), (483, 415+y), (483, 817+y), (413, 860+y)], 2),
                ([(242, 425+y), (304, 449+y), (483, 415+y), (413, 366+y)], 4),
            ]:
                box = (math.floor(min(x for x, _ in poly)), math.floor(min(y for _, y in poly)),
                       math.ceil(max(x for x, _ in poly))+1, math.ceil(max(y for _, y in poly))+1)
                mask = Image.new('L', (box[2]-box[0], box[3]-box[1]))
                ImageDraw.Draw(mask).polygon([(x-box[0], y-box[1]) for x, y in poly], fill=255)
                sky.paste(metal(*mask.size, phase+t*3), box[:2], mask)
                d.line(poly + poly[:1], fill=ICE, width=2)
            flare(d, 413, 366+y, 24, GOLD)
        elif j == 4:
            cx, cy = 360, 567
            d = ImageDraw.Draw(sky)
            for a, offset, v in self.streaks:
                angle = a*TAU
                z = ((offset+t*1.6) % 1)**1.8
                direction = (math.cos(angle)*650, math.sin(angle)*870)
                tail = z*(.76-v*.23)
                d.line((cx+direction[0]*tail, cy+direction[1]*tail,
                        cx+direction[0]*z, cy+direction[1]*z),
                       fill=(int(86+v*155), int(103+v*145), 249), width=1+int(v*3))
            light_at(sky, sigil(121+int(12*t), -t*1.8), (cx, cy))
            horizon(sky, 1035, (136, 103, 208), True)
            traveller(sky, (359+12*math.sin(t*8), 719-39*t), .85-.10*t,
                      'walk', t*TAU*5)
        elif j == 5:
            light_at(sky, sigil(275, -t*.85), (360, 447))
            traveller(sky, (360, 386-18*t), 2.27, 'front', t*3)
            light_at(sky, sigil(76+int(3*math.sin(t*TAU)), t*2.8, True),
                     (360, 837-18*t))
        else:
            horizon(sky, 922, (255, 148, 170), True)
            d = ImageDraw.Draw(sky)
            for i in range(19):
                x = 22+i*38
                height = 46+((i*73) % 135)
                d.polygon([(x-20, 922), (x+3, 922-height), (x+31, 922)],
                          fill=(30, 30, 64), outline=(146, 140, 191))
            for i, (x, y, scale) in enumerate([(124, 729, 68), (579, 691, 83),
                                               (353, 501, 157), (323, 278, 36)]):
                mesh(sky, PYRAMID, (x, y+16*math.sin(t*TAU+i)), scale, t*3+i)
            for i, (x, y, r) in enumerate([(133, 391, 52), (551, 367, 29), (435, 760, 86)]):
                orb = self.spheres[r]
                pos = (x-r, y-r+int(17*math.sin(t*TAU+i)))
                sky.paste(orb, pos, orb)
                flare(d, pos[0]+r//2, pos[1]+r//2, 16, ICE)
        return sky


def soundtrack(path):
    rate = 44100
    t = np.arange(rate*60, dtype=np.float32) / rate
    mix = np.zeros((t.size, 2), dtype=np.float32)
    chords = [(48, 55, 59, 62, 64), (45, 52, 55, 59, 60),
              (41, 48, 52, 55, 57), (43, 50, 53, 57, 60)]
    for i, chord in enumerate(chords):
        first = max(0, (i*15-2)*rate)
        last = min(t.size, (i*15+18)*rate)
        local = t[first:last] - i*15
        attack = np.clip((local+2)/4, 0, 1)
        release = np.clip((18-local)/5, 0, 1)
        env = np.sin(attack*math.pi/2)**2 * np.sin(release*math.pi/2)**2
        for voice, note in enumerate(chord):
            freq = 440 * 2**((note-69)/12)
            phase = TAU*freq*local
            for channel, detune in enumerate((-.0018, .0018)):
                angle = phase*(1+detune)
                triangle = 2/np.pi*np.arcsin(np.sin(angle))
                mix[first:last, channel] += env * (
                    .025*np.sin(phase) + .018*triangle
                    + .006*np.sin(angle*2+.4*voice))
                if voice == 0:
                    mix[first:last, channel] += .058*env*np.sin(phase*.5)
        for beat, note in [(2, chord[-2]+24), (7, chord[-1]+24), (11, chord[1]+24)]:
            age = local-beat
            pulse = np.clip(age/.12, 0, 1) * np.exp(-np.maximum(age, 0)*.85)
            angle = TAU*440*2**((note-69)/12)*age
            for channel in range(2):
                mix[first:last, channel] += .026*pulse*np.sin(angle+channel*.3)
    mix *= (np.clip(t/2, 0, 1) * np.clip((60-t)/4, 0, 1))[:, None]
    with wave.open(str(path), 'wb') as wav:
        wav.setparams((2, 2, rate, 0, 'NONE', 'not compressed'))
        wav.writeframes(np.asarray(mix.clip(-1, 1)*32767, dtype='<i2').tobytes())


def render():
    with tempfile.TemporaryDirectory(prefix='meridian-') as scratch:
        audio = Path(scratch) / 'pad.wav'
        soundtrack(audio)
        command = ['/usr/bin/ffmpeg', '-hide_banner', '-loglevel', 'error', '-y',
                   '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                   '-r', str(FPS), '-i', '-', '-i', str(audio), '-c:v', 'libx264',
                   '-threads', '4', '-preset', 'veryfast', '-crf', '20',
                   '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                   '-movflags', '+faststart', str(ROOT / 'video.mp4')]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            try:
                for index in range(8):
                    start = time.perf_counter()
                    scene = Scene(index)
                    for frame in range(SHOT):
                        encoder.stdin.write(scene.frame(frame/SHOT).tobytes())
                    print(f'Shot {index+1}/8 in {time.perf_counter()-start:.1f}s', flush=True)
            finally:
                encoder.stdin.close()
            if encoder.wait():
                raise SystemExit('ffmpeg encoding failed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test-frame', type=Path)
    args = parser.parse_args()
    if args.test_frame:
        start = time.perf_counter()
        Scene(0).frame(.5).save(args.test_frame)
        print(f'Opening frame in {time.perf_counter()-start:.3f}s')
    else:
        render()


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""
Display a GNU Make profile as bars on a timeline

"""

import pygame
import pygame.gfxdraw as draw
from random import randint
from pygame import Rect
from profile import Profile
from collections import deque
import sys
import pygame.locals
import pygame.colordict
import pygame.font
import re

white = (255, 255, 255)
black = (0, 0, 0)

print("FONTS: ", pygame.font.get_fonts())

class TargetType:
    index = 0
    cache = {}
    classes = []
    shortname_re = re.compile(".*/([^/]+)$")
    font = None

    def __init__(self, pattern: re.Pattern, description: str, colour: str):
        self.pattern = re.compile(pattern)
        self.description = description
        self.colour = pygame.colordict.THECOLORS[colour]

    @classmethod
    def lookup(cls, target: str):
        if target in cls.cache:
            return cls.cache[target]
        if cls.font is None:
            cls.font = pygame.font.SysFont("nimbussansnarrow", 26)
        #print(f"looking up {target=}")
        for t in cls.classes:
            #print(f"trying {t.description}")
            if t.pattern.match(target) is not None:
                #print(f"match {t.description}")
                m = cls.shortname_re.match(target)
                if m:
                    #print(f"groups {m.groups()}")
                    shortname_text = m.groups()[-1]
                else:
                    shortname_text = target[-10:]

                #print(f"font render {shortname_text=}")
                shortname = cls.font.render(shortname_text, True, white)
                cls.cache[target] = t, shortname
                return t, shortname


TargetType.classes = [
    TargetType(r".*\.h$", "generated C header", "yellow"),
    TargetType(r".*\.c$", "generated C source", "slateblue"),
    TargetType(r".*\.o$", "compiled object file", "tomato"),
    TargetType(r"^make$", "make", "wheat"),
    TargetType(r".*", "unknown", "green"),
]

class Target:
    def __init__(self, name, rect):
        self.name = name
        self.rect = rect


def draw_profile(screen, profile):

    cpus = len(profile.notional_cpus)
    delta_t = 0
    delta_y = 0

    def rescale():
        nonlocal delta_t, delta_y
        delta_t = float(screen_rect[2]) / (end_time - start_time)
        if cpus < 4:
            delta_y = screen_rect[3] / 4
        else:
            delta_y = screen_rect[3] / cpus

    start_time, end_time = yield
    rescale()

    while True:
        view_targets = deque()
        for cpu_idx in range(0, cpus):
            y1 = cpu_idx * delta_y + 10
            height = delta_y - 20
            targets = profile.notional_cpus[cpu_idx]
            for t_idx in range(0, len(targets)):
                t = targets[t_idx]
                target_start = t[0]
                target_end = t[0] + t[1]

                # visibility check
                if target_end < start_time or target_start > end_time:
                    continue

                # Clipping
                if target_start < start_time:
                    target_start = start_time
                if target_end > end_time:
                    target_end = end_time

                reltime = target_start - start_time
                x1 = reltime * delta_t
                width = (target_end - target_start) * delta_t
                r = Rect(x1, y1, width, height)
                target_type, shortname = TargetType.lookup(t[2])
                pygame.draw.rect(screen, target_type.colour, r, width=3)

                tr = shortname.get_rect()
                tr.topleft = x1+2, y1+2
                screen.blit(shortname, tr)

                view_targets.append(Target(t[2], r))
        start_time, end_time = yield view_targets
        rescale()


def log_key(event):
    key = pygame.key.name(event.key)
    print(f"{event.key=}  {key=}  down")


def viewer_loop(pr: Profile, screen, screen_rect):
    running = True
    uptodate = False
    # Define the "viewport"
    start_time, end_time = pr.start_time, pr.end_time
    zoom = 0.0
    acceleration = 2.0
    delta_t = 0.0

    lines = draw_profile(screen, pr)

    view_targets = next(lines)  # start the generator

    while running:
        # poll for events
        # pygame.QUIT event means the user clicked X to close your window
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.locals.K_UP:
                    zoom += 0.05
                elif event.key == pygame.locals.K_DOWN:
                    zoom += -0.05
                elif event.key == pygame.locals.K_LEFT:
                    delta_t = -0.01
                elif event.key == pygame.locals.K_RIGHT:
                    delta_t = 0.01
            elif event.type == pygame.KEYUP:
                if event.key == pygame.locals.K_UP:
                    zoom = 0.0
                elif event.key == pygame.locals.K_DOWN:
                    zoom = 0.0
                elif event.key == pygame.locals.K_LEFT:
                    delta_t = 0.0
                elif event.key == pygame.locals.K_RIGHT:
                    delta_t = 0.0
                elif event.key == pygame.locals.K_ESCAPE:
                    sys.exit(0)
            elif event.type == pygame.MOUSEWHEEL:
                if event.y > 0:
                    if zoom < 0.0:
                        zoom = 0.05
                    else:
                        zoom = 0.0
                elif event.y < 0:
                    if zoom > 0.0:
                        zoom = -0.05
                    else:
                        zoom = 0.0


            elif event.type == pygame.MOUSEBUTTONUP:
                for tgt in view_targets:
                    if tgt.rect.collidepoint(event.pos):
                        print(tgt.name)
                        

        if zoom != 0.0:
            #print(f"{zoom=} {start_time=} {end_time=} ")
            uptodate = False
            start_time += zoom
            end_time -= zoom
            #print(f"postzoom {start_time=} {end_time=} ")

        if delta_t != 0.0:
            uptodate = False
            start_time += delta_t
            end_time += delta_t

        if not uptodate:
            # fill the screen with a color to wipe away anything from last frame
            screen.fill("black")

            view_targets = lines.send((start_time, end_time))

            # RENDER YOUR GAME HERE

            # flip() the display to put your work on screen
            pygame.display.flip()

            clock.tick(240)  # limits FPS to 60

            uptodate = True


if __name__ == "__main__":
    # pygame setup
    pygame.init()
    screen_rect = [0, 0, 2000, 1000]
    screen = pygame.display.set_mode((screen_rect[2], screen_rect[3]))
    clock = pygame.time.Clock()
    pr = Profile.from_file(sys.argv[1])

    viewer_loop(pr, screen, screen_rect)

    pygame.quit()

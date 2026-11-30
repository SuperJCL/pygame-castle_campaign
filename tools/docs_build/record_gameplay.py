"""Record the two short gameplay clips of the presentation from the real game (commit bc75e51).

    .venv\\Scripts\\python.exe tools\\docs_build\\record_gameplay.py [--out-dir docs/presentation/media]

Use the game's own Python (Pygame 2.6.1; the project's .venv), not the docs_build one. Needs
ffmpeg with libx264 on PATH (or set FFMPEG to its path).

The frozen game (main.Game) runs on a hidden display and is driven only through its own input:
key presses go through Game.handle_event with the window's key repeat (main.open_window: the first
repeat after 250 ms, then one every 40 ms) and mouse clicks through Game.handle_click. Every game
frame is updated and drawn exactly as main.main() does (events, update, draw; 60 frames a second);
every second frame is kept, so the clips play at the game's real speed at 30 frames per second.
They are encoded as H.264 without sound. Nothing in a battle is changed by hand.

  attack_clip.mp4         Slide 1. The two-player 3 v 3 battle of screenshot 04: the LEFT Gunner
                          aims with W/S and D (Shift for steps of 5), fires with F, and the shell
                          lands on the RIGHT team. Its first frame must equal 04_battle_3v3.png.
  triple_volley_clip.mp4  Slide 4. The moves of screenshots 07 to 09, then the LEFT Gunner's Triple
                          Volley (the TRIPLE VOLLEY button), from the run to the cannon until the
                          turn has passed. It must contain the frame of 09_multi_shell_triple_volley.png.

The aim of the attack clip is the strongest hit on a RIGHT character found by trying aims on copies
of the battle (ai.imagine, as the computer opponent does), preferring the smallest change of aim.
Exit code 1 if a check fails; the clips are written only if both checks pass.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
import pygame  # noqa: E402
import main  # noqa: E402
from ai import imagine, team_hp  # noqa: E402
from characters import Archer, Bombardier, Engineer, Gunner, Knight, Medic  # noqa: E402

SHOTS = ROOT / "docs" / "final_screenshots"
REPEAT_DELAY_MS, REPEAT_INTERVAL_MS = 250, 40    # main.open_window: pygame.key.set_repeat(250, 40)
FRAME_MS = 1000 / main.FPS


class Recorder:
    """Feeds the kept frames to ffmpeg (H.264, yuv420p, no audio, reproducible settings)."""

    def __init__(self, screen, path):
        self.screen, self.path, self.frames, self.kept = screen, path, 0, 0
        ffmpeg = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
        if not ffmpeg:
            sys.exit("ffmpeg not found: install it or set FFMPEG")
        width, height = screen.get_size()
        self.process = subprocess.Popen(
            [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
             "-s", f"{width}x{height}", "-r", str(main.FPS // 2), "-i", "-", "-an", "-c:v", "libx264",
             "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1",
             "-threads", "1", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:v", "+bitexact",
             "-movflags", "+faststart", str(path)],
            stdin=subprocess.PIPE)

    def frame(self, game):
        game.draw()
        if self.frames % 2 == 0:
            self.process.stdin.write(pygame.image.tobytes(self.screen, "RGB"))
            self.kept += 1
        self.frames += 1

    def close(self):
        self.process.stdin.close()
        if self.process.wait() != 0:
            sys.exit(f"ffmpeg failed for {self.path}")
        return self.kept / (main.FPS // 2)


def key(kind, code, shift=False):
    mod = pygame.KMOD_LSHIFT if shift else 0
    return pygame.event.Event(kind, key=code, mod=mod, unicode="", scancode=0)


def step(game, recorder, events=()):
    """One frame of main.main(): events, update, draw."""
    for event in events:
        game.handle_event(event)
    game.update()
    recorder.frame(game)


def hold(game, recorder, code, presses, shift=False):
    """Hold a key until it has sent `presses` KEYDOWNs with the window's key repeat, then release."""
    times = [0] + [REPEAT_DELAY_MS + i * REPEAT_INTERVAL_MS for i in range(presses - 1)]
    frame = 0
    while times:
        now = frame * FRAME_MS
        due = [t for t in times if t <= now]
        times = [t for t in times if t > now]
        step(game, recorder, [key(pygame.KEYDOWN, code, shift) for _ in due])
        frame += 1
    step(game, recorder, [key(pygame.KEYUP, code, shift)])


def wait(game, recorder, frames):
    for _ in range(frames):
        step(game, recorder)


def until(game, condition, recorder=None, limit=3000):
    for _ in range(limit):
        if condition():
            return True
        if recorder is None:
            game.update()
        else:
            step(game, recorder)
    raise RuntimeError("condition not reached")


def click(game, rect):
    game.handle_click(pygame.Rect(rect).center)
    game.update()


def name(game, side, role, text):
    click(game, game.rename_rects()[(side, role)])
    game.handle_event(pygame.event.Event(pygame.TEXTINPUT, text=text))
    game.handle_event(key(pygame.KEYDOWN, pygame.K_RETURN))
    game.handle_event(key(pygame.KEYUP, pygame.K_RETURN))


def idle(game):
    return not game.cannon_run.is_busy() and game.battle.can_fire()


def same_as(screen, png):
    """True if the screen shows exactly the pixels of a committed screenshot."""
    picture = pygame.image.load(str(png)).convert()
    return pygame.image.tobytes(picture, "RGB") == pygame.image.tobytes(screen, "RGB")


def battle_of_screenshot_04(screen):
    """The set-up of screenshot 04 in the report's screenshot script (seed 5, two players)."""
    game = main.Game(screen, ai_seed=5)
    click(game, game.mode_buttons["pvp"].rect)
    for side, roles in (("left", (Gunner, Archer, Medic)), ("right", (Knight, Bombardier, Engineer))):
        for role in roles:
            click(game, game.card_rects[(side, role)])
    name(game, "left", Gunner, "Volley")
    name(game, "right", Bombardier, "Boom")
    for button in (game.start_button, game.confirm_button, game.confirm_button):
        click(game, button.rect)
    game.update()
    return game


def best_aim(battle, slot, min_turn=8):
    """The aim of the strongest hit on a RIGHT character that turns the cannon by at least
    `min_turn` degrees (so the aiming can be seen), preferring the smallest change of aim."""
    cannon = battle.cannons[battle.active_side]
    before = team_hp(battle.teams["right"])
    found = []
    for angle in range(30, 76):
        if abs(angle - cannon.angle) < min_turn:
            continue
        for power in range(40, 101):
            trial, _ = imagine(battle, slot, "attack", angle, power)
            damage = before - team_hp(trial.teams["right"])
            if damage > 0:
                found.append((-damage, abs(angle - cannon.angle) + abs(power - cannon.power), angle, power))
    if not found:
        raise RuntimeError("no aim hits a RIGHT character")
    _, _, angle, power = min(found)
    return angle, power, -min(found)[0]


def aim_with_keys(game, recorder, angle, power):
    """Turn the LEFT cannon with its keys (two players: W/S angle, D/A power): the angle one
    degree at a time, the power in steps of 5 with Shift, then single steps."""
    keys = main.PVP_KEYS["left"]
    cannon = game.battle.cannons["left"]
    for target, get, up, down, shift in ((angle, lambda: cannon.angle, keys["up"], keys["down"], False),
                                         (power, lambda: cannon.power, keys["more"], keys["less"], True)):
        change = target - get()
        code = up if change > 0 else down
        if shift and abs(change) >= 5:
            hold(game, recorder, code, abs(change) // 5, shift=True)
            wait(game, recorder, 12)
        if abs(change) % 5 or (not shift and change):
            hold(game, recorder, code, abs(change) if not shift else abs(change) % 5)
            wait(game, recorder, 12)
        if get() != target:
            raise RuntimeError(f"aim not reached: {get()} instead of {target}")


def record_attack(screen, path):
    game = battle_of_screenshot_04(screen)
    recorder = Recorder(screen, path)
    recorder.frame(game)                               # the state of screenshot 04
    first_ok = same_as(screen, SHOTS / "04_battle_3v3.png")
    angle, power, damage = best_aim(game.battle, 0)
    wait(game, recorder, 45)
    aim_with_keys(game, recorder, angle, power)
    wait(game, recorder, 24)
    step(game, recorder, [key(pygame.KEYDOWN, pygame.K_f)])
    step(game, recorder, [key(pygame.KEYUP, pygame.K_f)])
    until(game, lambda: idle(game) and game.battle.active_side == "right", recorder)
    wait(game, recorder, 90)                           # the damage numbers rise and fade
    seconds = recorder.close()
    return {"clip": path.name, "seconds": round(seconds, 2), "aim": (angle, power), "damage": damage,
            "first frame = 04_battle_3v3.png": first_ok}


def record_triple_volley(screen, path):
    game = battle_of_screenshot_04(screen)
    # The moves before screenshot 09 in the report's screenshot script, played without recording.
    game.select_actor(1)                               # LEFT Archer: Power Shot at 57 / 85
    cannon = game.battle.cannons["left"]
    cannon.adjust_angle(57 - cannon.angle)
    cannon.adjust_power(85 - cannon.power)
    game.do_action("special")
    until(game, lambda: idle(game) and game.battle.active_side == "right")
    game.select_actor(0)                               # RIGHT Knight: Defend
    game.do_action("defend")
    until(game, lambda: idle(game) and game.battle.active_side == "left")
    # The screenshot script fired in the frame the turn came back, so the clip starts there too
    # (any earlier frame would shift the fading numbers of the previous moves): key 1 chooses the
    # Gunner and the TRIPLE VOLLEY button fires; the Gunner then runs to the cannon.
    game.handle_event(key(pygame.KEYDOWN, pygame.K_1))
    game.handle_event(key(pygame.KEYUP, pygame.K_1))
    game.handle_click(pygame.Rect(game.action_buttons["special"].rect).center)
    recorder = Recorder(screen, path)
    recorder.frame(game)
    matched = None
    while not (idle(game) and game.battle.active_side == "right"):
        step(game, recorder)
        shells = game.battle.projectiles
        if matched is None and len(shells) == 3 and shells[0].steps > 45:
            # The screenshot script saved the first state with three shells past step 45. The
            # recorder has just drawn that state; compare without writing another frame.
            matched = same_as(screen, SHOTS / "09_multi_shell_triple_volley.png")
    wait(game, recorder, 60)
    seconds = recorder.close()
    return {"clip": path.name, "seconds": round(seconds, 2),
            "contains 09_multi_shell_triple_volley.png": matched}


def main_():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out-dir", default=str(ROOT / "docs" / "presentation" / "media"))
    options = parser.parse_args()
    screen = main.open_window()
    with tempfile.TemporaryDirectory(prefix="castle-clips-") as work:
        work = Path(work)
        results = [record_attack(screen, work / "attack_clip.mp4"),
                   record_triple_volley(screen, work / "triple_volley_clip.mp4")]
        for result in results:
            print(result)
        if not all(all(v for k, v in r.items() if k.endswith(".png")) for r in results):
            print("NOT WRITTEN: a recorded frame differs from its committed screenshot")
            return 1
        out = Path(options.out_dir)
        out.mkdir(parents=True, exist_ok=True)
        for result in results:
            shutil.copyfile(work / result["clip"], out / result["clip"])
            print("written:", out / result["clip"])
    pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main_())

"""The run to the cannon: an attacking character runs to its team's cannon, fires and runs back.

A visual effect only. For an attack (ATTACK, or a special that fires) main.py doesn't fire at
once; a CannonRun goes through four states:

    IDLE -> RUN_TO_CANNON -> FIRE -> RETURN_TO_SLOT -> IDLE

step() returns True on exactly one frame, when the character reaches the cannon; main.py fires
the real shot then (Battle.perform_action()), so it is fired once, as it is drawn leaving the cannon.

A CannonRun never touches the Battle: every character stays in its slot there, so hit boxes,
damage and turns never depend on where the runner is drawn, and the turn still ends when the shot
lands. While a run is going, main.py ignores combat input and the computer waits.

Standard library only (no Pygame), so it can be tested without a window.
"""
from battle import CANNON_PIVOT, direction

IDLE = "idle"
RUN_TO_CANNON = "run to cannon"
FIRE = "fire"
RETURN_TO_SLOT = "return to slot"

# Frame counts at 60 FPS, the same frames the Battle moves a shot in.
RUN_FRAMES = 20         # 1/3 s from the slot to the cannon
FIRE_FRAMES = 12        # 1/5 s of firing pose and muzzle flash
RETURN_FRAMES = 20      # 1/3 s back to the slot
# The firing spot is this far behind the cannon's pivot: in the gap between the cover (it
# ends at x 300 on the left) and the cannon's wheel (it starts at x 332).
FIRING_OFFSET = 24


def firing_x(side):
    """Centre x of the spot where `side`'s characters stand to fire their cannon."""
    return CANNON_PIVOT[side][0] - direction(side) * FIRING_OFFSET


def fires_the_cannon(character, action):
    """True if `action` fires the cannon: every Attack, and a special with SPECIAL_SHELLS > 0."""
    return action == "attack" or (action == "special" and character.SPECIAL_SHELLS > 0)


class PendingShot:
    """An attack waiting for its character to reach the cannon, with the aim chosen at that moment."""

    def __init__(self, side, actor_index, action, angle, power, plan=None):
        self.side = side
        self.actor_index = actor_index
        self.action = action
        self.angle = angle
        self.power = power
        self.plan = plan


class CannonRun:
    """Where the attacking character is drawn during its run; it only counts frames."""

    def __init__(self):
        self.cancel()

    def cancel(self):
        """Stop at once and drop the pending shot; a shot already fired stays with the Battle."""
        self.state = IDLE
        self.shot = None
        self.frame = 0           # frames spent in the current state
        self.slot_x = None       # where the runner starts and ends (its slot's centre x)
        self.cannon_x = None     # where it fires (firing_x)

    def is_busy(self):
        return self.state != IDLE

    def start(self, shot, slot_x):
        """Start the run of `shot`'s character (a PendingShot) from its slot at centre x `slot_x`."""
        if self.is_busy():
            raise RuntimeError("a character is already running to the cannon")
        self.state = RUN_TO_CANNON
        self.shot = shot
        self.frame = 0
        self.slot_x = slot_x
        self.cannon_x = firing_x(shot.side)

    def step(self):
        """Advance one frame. Returns True only on the frame the character reaches the cannon."""
        if self.state == IDLE:
            return False
        self.frame += 1
        if self.state == RUN_TO_CANNON and self.frame == RUN_FRAMES:
            self.state, self.frame = FIRE, 0
            return True
        if self.state == FIRE and self.frame == FIRE_FRAMES:
            self.state, self.frame = RETURN_TO_SLOT, 0
        elif self.state == RETURN_TO_SLOT and self.frame == RETURN_FRAMES:
            self.cancel()        # back in its slot
        return False

    def moves(self, side, index):
        """True if the character in slot `index` of `side` is the runner (drawn at actor_x())."""
        return self.is_busy() and (self.shot.side, self.shot.actor_index) == (side, index)

    def actor_x(self):
        """The runner's centre x now: an even-speed line between its slot and the firing spot."""
        if self.state == RUN_TO_CANNON:
            return self.slot_x + (self.cannon_x - self.slot_x) * self.frame / RUN_FRAMES
        if self.state == FIRE:
            return self.cannon_x
        if self.state == RETURN_TO_SLOT:
            return self.cannon_x + (self.slot_x - self.cannon_x) * self.frame / RETURN_FRAMES
        return self.slot_x

    def facing(self):
        """+1 to face right, -1 left: toward the cannon, and back toward the slot while returning."""
        toward_cannon = direction(self.shot.side)
        return -toward_cannon if self.state == RETURN_TO_SLOT else toward_cannon

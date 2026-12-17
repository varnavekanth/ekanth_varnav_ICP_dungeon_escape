# import the pygame module as pg so that we can use it within our code
import pygame as pg

# settings of the screen
WIDTH = 800
HEIGHT = 1024
TITLE = "Dungeon Escape"
TILESIZE = 32
FPS = 30
FONT_NAME = "VT323-Regular.ttf"

# colors
BGCOLOR = (70, 70, 70)
WHITE   = (255, 255, 255)
BLACK   = (0, 0, 0)
GRAY    = (128, 128, 128)
DARK_GRAY = (169, 169, 169)
SILVER  = (192, 192, 192)
RED     = (255, 0, 0)
MAROON  = (128, 0, 0)
ORANGE  = (255, 165, 0)
YELLOW  = (255, 255, 0)
GOLD    = (255, 215, 0)
OLIVE   = (128, 128, 0)
LIME    = (50, 205, 50)
GREEN   = (0, 255, 0)
DARK_GREEN = (0, 100, 0)
TEAL    = (0, 128, 128)
CYAN    = (0, 255, 255)
SKY_BLUE = (135, 206, 235)
BLUE    = (0, 0, 255)
NAVY    = (0, 0, 128)
PURPLE  = (128, 0, 128)
VIOLET  = (238, 130, 238)
MAGENTA = (255, 0, 255)
PINK    = (255, 192, 203)
BROWN   = (139, 69, 19)
BEIGE   = (245, 245, 220)

# colors used to identify each player
PLAYER1_COLOR = (210, 70, 70)
PLAYER2_COLOR = (50, 155, 80)

# player settings
PLAYER_GRAV = 2.3
PLAYER_FALL_GRAV = 3
PLAYER_HIT_RECT = pg.Rect(0,0, TILESIZE-5, TILESIZE-5)
PLAYER_JUMP = 24
PLAYER_MAX_SPEED = 8

# maximum downward velocity
PLAYER_MAX_FALL_SPEED = 32

# jump forgiveness settings (in milliseconds)
COYOTE_TIME = 100
JUMP_BUFFER_TIME = 100

# ground movement settings
PLAYER_GROUND_ACC = 2
PLAYER_GROUND_BRAKE = 3
PLAYER_GROUND_REVERSE = 4

# air movement settings
PLAYER_AIR_ACC = 1.2
PLAYER_AIR_BRAKE = 0.6
PLAYER_AIR_REVERSE = 2

# maximum movement along either axis before checking collisions
MAX_COLLISION_STEP = 4

# additional collision hitboxes
PLAYER_DAMAGE_RECT = pg.Rect(0, 0, 25, 25)
PORTAL_HIT_RECT = pg.Rect(0, 0, 20, 28)

# spike hitbox settings
SPIKE_HITBOX_DEPTH = 8
SPIKE_HITBOX_MARGIN = 2
SPIKE_SAFE_CLEARANCE = 4

# player health settings
PLAYER_MAX_HEALTH = 3

# heart display settings
HEART_HUD_SIZE_SINGLE = (22, 20)
HEART_HUD_SIZE_MULTI = (18, 16)
HEART_RESULTS_SIZE = (24, 22)
HEART_SPACING = 6

# spike damage and slowdown settings
SPIKE_IMPACT_DELAY = 100
SPIKE_SLOWDOWN_DURATION = 1500
SPIKE_SPEED_MULTIPLIER = 0.5
SPIKE_ACC_MULTIPLIER = 0.5

# spike damage animation settings
DAMAGE_FLASH_INTERVAL = 125
DAMAGE_FLASH_COUNT = 3

# colors used for the different damage effects
DAMAGE_TINT = (190, 125, 65)
SLOWDOWN_TINT = (135, 135, 135)
STATUE_TINT = (55, 55, 55)
INCOMPLETE_COLOR = (188, 133, 85)

# strength of each tint
DAMAGE_TINT_STRENGTH = 0.6
SLOWDOWN_TINT_STRENGTH = 0.6
STATUE_TINT_STRENGTH = 0.85

# spike tiles and their positions on the sprite sheet
SPIKE_TYPES = {
    '^': (0, "bottom"),
    '>': (32, "left"),
    'v': (64, "top"),
    '<': (96, "right"),
    '2': (128, "bottom_left"),
    '3': (160, "bottom_right"),
    '4': (192, "top_left"),
    '5': (224, "top_right")
}

# display collision hitboxes for testing
SHOW_HITBOXES = False

# animation settings
PLAYER_ANIMATION_FPS = 4
PLAYER_IDLE_DELAY = 500
COIN_ANIMATION_FPS = 3
PORTAL_ANIMATION_FPS = 4

# time required to activate an exit portal (in milliseconds)
PORTAL_ACTIVATION_TIME = 2000

# portal activation visual settings
PORTAL_MAX_BRIGHTNESS = 45
PORTAL_PROGRESS_HOLD = 750
PORTAL_PROGRESS_FADE = 500

# portal progress bar settings
PORTAL_BAR_WIDTH = TILESIZE
PORTAL_BAR_HEIGHT = 5
PORTAL_BAR_GAP = 2
PORTAL_BAR_BORDER = 1
PORTAL_BAR_BACKGROUND = (25, 25, 25)

# chance of a wall being mossy
MOSS_CHANCE = 20

# percentage by which the custom menu background is darkened
MENU_DARKNESS = 35

# scoring settings
BASE_SCORE = 100000
TIME_OFFSET = 20
COIN_MULTIPLIER = 0.05

# penalties for incomplete players
INCOMPLETE_TIME_PENALTY = 10
INCOMPLETE_SCORE_PENALTY = 0.05

# milestone animation settings
TIMER_MILESTONE = 30
COIN_MILESTONE = 10
FLASH_INTERVAL = 175
FLASH_COUNT = 3
TIMER_FLASH_COLOR = ORANGE

# level completion transition settings (in milliseconds)
COMPLETION_DELAY = 1500
IRIS_DURATION = 1600
IRIS_HOLD = 700
IRIS_FADE = 500

# completion screen animation settings (in milliseconds)
RESULTS_INTRO_DELAY = 500
RESULTS_ANIMATION_INTERVAL = 800
SKIP_INTERVAL = 500

# tutorial text settings
TUTORIAL_MESSAGES = {
    1: f"STAY IN THE EXIT PORTAL FOR {PORTAL_ACTIVATION_TIME / 1000:g} SECONDS!",
    3: "COLLECT COINS TO BOOST YOUR SCORE!",
    4: "FINISH QUICKLY TO EARN A HIGHER SCORE!",
    5: "SPIKES COST HEARTS AND SLOW YOU DOWN!"
}

TUTORIAL_DELAY = 2000
TUTORIAL_FADE_DURATION = 400
TUTORIAL_FONT_SIZE = 32
TUTORIAL_Y = 336
# vertical position of each level's tutorial message
TUTORIAL_POSITIONS = {
    1: 352,
    3: 272,
    4: 208,
    5: 288
}
TUTORIAL_COLOR = WHITE

# levels at which HUD features are introduced
COINS_UNLOCK_LEVEL = 3
HEARTS_UNLOCK_LEVEL = 5

# level settings
LEVEL_FOLDER = "levels"
LEVEL_COUNT = 20
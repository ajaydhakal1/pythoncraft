# pythoncraft/settings.py

# Window settings
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
WINDOW_TITLE = "PythonCraft - Minecraft Clone"
FPS_CAP = 60

# World generation
SEED = 12345
CHUNK_SIZE_X = 16
CHUNK_SIZE_Y = 256
CHUNK_SIZE_Z = 16
RENDER_DISTANCE = 4  # Start small for initial testing (radius in chunks)

# Physics & Player
GRAVITY = -25.0
PLAYER_SPEED = 5.0
PLAYER_SPRINT_SPEED = 8.0
PLAYER_JUMP_FORCE = 8.0
PLAYER_HEIGHT = 1.62
PLAYER_RADIUS = 0.3

# Texture/Texture Atlas settings
TEXTURE_ATLAS_SIZE = 16  # Assuming 16x16 grid of textures, each 16x16 pixels
TEXTURE_SIZE = 16

MAX_HEALTH = 10

# Block face indices for mesh builder (Right, Left, Top, Bottom, Front, Back)
# Used for normal calculation and face culling
FACES = [
    (1, 0, 0),   # RIGHT
    (-1, 0, 0),  # LEFT
    (0, 1, 0),   # TOP
    (0, -1, 0),  # BOTTOM
    (0, 0, 1),   # FRONT
    (0, 0, -1)   # BACK
]
